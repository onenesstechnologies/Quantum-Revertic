"""The Quantum Revertic MCP server.

The server speaks the Model Context Protocol over two transports:

* **stdio** -- newline-delimited JSON-RPC, for a local client that starts
  the server as a subprocess.
* **Streamable HTTP** -- a single endpoint that accepts JSON-RPC over
  ``POST`` and keeps a session identifier, for a hosted deployment.

It is implemented directly against the protocol rather than through a
framework, for four reasons that the deployment brief asks for:

**Authentication**
    A bearer token may be required.  The token is read from the
    environment, never from a file inside the repository, and the server
    says in its health output whether authentication is on.  With no token
    configured the server is open, which is what an open-source public
    deployment wants.

**Input validation**
    Every call is validated against the tool's JSON schema before the
    handler runs.  An unknown property is rejected rather than ignored,
    because a silently-ignored argument is a wrong answer waiting to
    happen.

**Resource quotas**
    The server caps the logical units a single call may allocate, the
    number of calls per minute, and the total units the session may hold.

**Execution timeouts**
    Every call runs under a time limit.  A call that exceeds it is
    abandoned and reported as a timeout rather than being allowed to hang
    the server.

**Audit logging**
    Every call is recorded: when it arrived, which tool, how long it took,
    whether it succeeded, and the size of its result.  The log is
    append-only JSON lines.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .errors import AuditError, QuotaExceeded, VQubitError
from .mcp_tools import ToolContext, build_tool_table

# FastAPI is imported at module scope on purpose.  This module uses
# ``from __future__ import annotations``, so the annotations are strings by
# the time FastAPI reads them; FastAPI resolves them against the *module*
# globals, and a function-local import would leave ``Request`` unresolvable
# and turn every request into a 422.
try:  # pragma: no cover - exercised only when FastAPI is installed
    from fastapi import FastAPI, Header, Request, Response
    from fastapi.responses import JSONResponse, StreamingResponse

    FASTAPI_AVAILABLE = True
except Exception:  # pragma: no cover - FastAPI is optional
    FASTAPI_AVAILABLE = False
    FastAPI = None  # type: ignore[assignment]
    Header = None  # type: ignore[assignment]
    Request = Any  # type: ignore[assignment,misc]
    Response = Any  # type: ignore[assignment,misc]
    JSONResponse = None  # type: ignore[assignment]
    StreamingResponse = None  # type: ignore[assignment]

__all__ = [
    "AuditLog",
    "QuotaManager",
    "Authenticator",
    "ToolRegistry",
    "MCPServerCore",
    "serve_stdio",
    "create_app",
    "serve_http",
    "PROTOCOL_VERSION",
    "SERVER_INFO",
]


#: The MCP protocol revision this server implements.
PROTOCOL_VERSION = "2024-11-05"

from . import __version__ as _package_version

SERVER_INFO = {"name": "quantum-revertic-vqubits", "version": _package_version}


# ---------------------------------------------------------------------------
# Audit logging
# ---------------------------------------------------------------------------


class AuditLog:
    """An append-only record of every call the server handled.

    The log is prepared at construction time, and a directory that cannot be
    prepared is not fatal: the log falls back to the system temporary
    directory and says so in :meth:`describe`.  A hosted deployment mounts
    its storage as a volume that the container's own user may not own, and
    a server that refuses to start because of that serves nobody.  The
    fallback is reported rather than hidden, in the same spirit as the
    storage manager reporting that no external SSD was present.

    A write that fails is counted and reported, and it does not replace the
    outcome of the call it was recording: a successful call stays
    successful, and a failing call keeps its own error.
    """

    def __init__(self, path: Optional[os.PathLike] = None) -> None:
        requested = (
            Path(path)
            if path is not None
            else Path(os.environ["VQUBIT_AUDIT_LOG"])
            if os.environ.get("VQUBIT_AUDIT_LOG")
            else None
        )
        if requested is None:
            requested = Path(tempfile.gettempdir()) / "vqubits-mcp-audit.jsonl"
        self.requested_path = requested
        self.fallback_reason = ""
        try:
            requested.parent.mkdir(parents=True, exist_ok=True)
            self.path = requested
        except OSError as exc:
            fallback = Path(tempfile.gettempdir()) / "vqubits-mcp-audit.jsonl"
            try:
                fallback.parent.mkdir(parents=True, exist_ok=True)
            except OSError as fallback_exc:
                # Neither the requested path nor the temporary directory can
                # be prepared.  There is nowhere left to write the log, and a
                # server that claims to audit its calls without being able to
                # write the audit is worse than one that refuses to start.
                raise AuditError(
                    f"the audit log at {requested} could not be prepared ({exc}) "
                    f"and the fallback at {fallback} could not be prepared "
                    f"either ({fallback_exc})"
                ) from fallback_exc
            self.path = fallback
            self.fallback_reason = (
                f"the audit log at {requested} could not be prepared ({exc}); "
                f"entries are written to {fallback} instead"
            )
        self._lock = threading.Lock()
        self.entries: List[Dict[str, Any]] = []
        self.write_failures = 0
        self.last_write_error = ""

    def record(
        self,
        tool: str,
        status: str,
        elapsed: float,
        detail: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Append one audit entry."""
        entry = {
            "time": time.time(),
            "tool": tool,
            "status": status,
            "elapsed": round(elapsed, 6),
            "detail": detail or {},
        }
        with self._lock:
            self.entries.append(entry)
            try:
                with self.path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(entry, sort_keys=True, default=str) + "\n")
            except Exception as exc:
                # The entry is kept in memory and the failure is counted and
                # reported, but the call it records keeps its own outcome: an
                # unwritable log must not turn a successful call into a
                # failure or hide the error of a failing one.  Every
                # exception is caught, not only OSError, because the promise
                # is absolute: the log cannot break the tool.
                self.write_failures += 1
                self.last_write_error = f"{type(exc).__name__}: {exc}"
        return entry

    def recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self.entries[-limit:])

    def describe(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "path": str(self.path),
                "requested_path": str(self.requested_path),
                "fallback_reason": self.fallback_reason,
                "entries": len(self.entries),
                "failures": sum(1 for e in self.entries if e["status"] != "ok"),
                "write_failures": self.write_failures,
                "last_write_error": self.last_write_error,
                "note": (
                    "the log is append-only JSON lines; a write that fails is "
                    "counted here rather than raised, so that an unwritable "
                    "log never replaces the outcome of the call it records"
                ),
            }


# ---------------------------------------------------------------------------
# Quotas
# ---------------------------------------------------------------------------


@dataclass
class QuotaManager:
    """The resource quotas the server enforces.

    The quotas exist because the server is reachable by a remote client: a
    single call that allocated ten million dense qubits would exhaust the
    host's memory and take the server down with it.
    """

    max_units_per_call: int = 1_000_000
    max_total_units: int = 10_000_000
    max_calls_per_minute: int = 600
    max_seconds_per_call: float = 120.0
    max_result_bytes: int = 4 * 1024 * 1024
    _calls: List[float] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def __post_init__(self) -> None:
        # The ceilings are deployment properties, not source properties: a
        # host with the memory for a larger pool raises them through the
        # environment, and the refusal that names the ceiling names the
        # variable that moves it.
        self.max_units_per_call = int(
            os.environ.get("VQUBIT_MAX_UNITS_PER_CALL", self.max_units_per_call)
        )
        self.max_total_units = int(
            os.environ.get("VQUBIT_MAX_TOTAL_UNITS", self.max_total_units)
        )
        self.max_seconds_per_call = float(
            os.environ.get("VQUBIT_MAX_SECONDS_PER_CALL", self.max_seconds_per_call)
        )
        # The refusal for an exhausted rate quota names this variable, and it
        # used to name it without reading it (defect D34): a deployment could
        # set it, get no effect, and be told to set it again.
        self.max_calls_per_minute = int(
            os.environ.get(
                "VQUBIT_MAX_CALLS_PER_MINUTE", self.max_calls_per_minute
            )
        )

    def check_rate(self) -> None:
        """Refuse the call when the per-minute quota is exhausted."""
        with self._lock:
            now = time.time()
            self._calls = [t for t in self._calls if now - t < 60.0]
            if len(self._calls) >= self.max_calls_per_minute:
                raise QuotaExceeded(
                    f"the server accepts {self.max_calls_per_minute} calls per "
                    "minute and that quota is exhausted; wait a minute or "
                    "raise VQUBIT_MAX_CALLS_PER_MINUTE"
                )
            self._calls.append(now)

    def check_units(self, arguments: Dict[str, Any], total_units: int) -> None:
        """Refuse a call that would allocate more units than allowed.

        A refusal names the ceiling, the room that is left, and the call
        that frees it (defect D25).  A bare "quota exceeded" left the
        caller with no way to distinguish a per-call limit from a
        session-wide one, and the session-wide one is released by
        ``vqubit_pool_reset`` rather than by trying again.
        """
        requested = 0
        for key in ("count", "units"):
            value = arguments.get(key)
            if isinstance(value, int):
                requested = max(requested, value)
        if requested > self.max_units_per_call:
            raise QuotaExceeded(
                f"a single call may allocate at most {self.max_units_per_call} "
                f"logical units; {requested} were requested. Raise "
                "VQUBIT_MAX_UNITS_PER_CALL, or allocate the block as several "
                "groups"
            )
        if total_units + requested > self.max_total_units:
            raise QuotaExceeded(
                f"the session already holds {total_units} logical units of a "
                f"{self.max_total_units} unit ceiling, so {requested} more do "
                f"not fit ({max(self.max_total_units - total_units, 0)} are "
                "free). Call vqubit_pool_reset to release the pool, or raise "
                "VQUBIT_MAX_TOTAL_UNITS"
            )

    def describe(self) -> Dict[str, Any]:
        with self._lock:
            now = time.time()
            recent = [t for t in self._calls if now - t < 60.0]
        return {
            "max_units_per_call": self.max_units_per_call,
            "max_total_units": self.max_total_units,
            "max_calls_per_minute": self.max_calls_per_minute,
            "max_seconds_per_call": self.max_seconds_per_call,
            "calls_in_last_minute": len(recent),
        }


# ---------------------------------------------------------------------------
# Authentication
# ---------------------------------------------------------------------------


class Authenticator:
    """Bearer-token authentication, off by default.

    The server is open unless ``VQUBIT_MCP_TOKEN`` is set.  That is the
    right default for an open-source public deployment; a hosted deployment
    sets the variable and gets authentication without a code change.
    """

    def __init__(self, token: Optional[str] = None) -> None:
        if token is None:
            token = os.environ.get("VQUBIT_MCP_TOKEN", "")
        self.token = (token or "").strip()
        self.required = bool(self.token)

    def check(self, supplied: Optional[str]) -> bool:
        """True when the request may proceed."""
        if not self.required:
            return True
        if not supplied:
            return False
        value = supplied.strip()
        if value.lower().startswith("bearer "):
            value = value[7:].strip()
        return value == self.token

    def describe(self) -> Dict[str, Any]:
        return {
            "authentication": "bearer token" if self.required else "open",
            "required": self.required,
            "note": (
                "set VQUBIT_MCP_TOKEN to require a bearer token; without it "
                "the server is open, which suits a public open-source "
                "deployment"
            ),
        }


# ---------------------------------------------------------------------------
# Input validation
# ---------------------------------------------------------------------------


def _type_matches(value: Any, expected: str) -> bool:
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "string":
        return isinstance(value, str)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "array":
        return isinstance(value, list)
    if expected == "object":
        return isinstance(value, dict)
    if expected == "null":
        return value is None
    return True


def validate_arguments(
    schema: Dict[str, Any],
    arguments: Dict[str, Any],
) -> None:
    """Check the arguments against the tool's schema.

    The check is strict: an unexpected property is an error, not
    something to be dropped.  A silently-ignored argument is a wrong
    answer waiting to happen.
    """
    properties = schema.get("properties", {})
    for name in schema.get("required", []):
        if name not in arguments:
            raise ValueError(f"the argument {name!r} is required")
    if schema.get("additionalProperties") is False:
        for name in arguments:
            if name not in properties:
                raise ValueError(f"the argument {name!r} is not accepted by this tool")
    for name, value in arguments.items():
        spec = properties.get(name)
        if not spec:
            continue
        expected = spec.get("type")
        if expected and not _type_matches(value, expected):
            raise ValueError(
                f"the argument {name!r} must be of type {expected}, not "
                f"{type(value).__name__}"
            )
        if "enum" in spec and value not in spec["enum"]:
            raise ValueError(
                f"the argument {name!r} must be one of {spec['enum']}, not {value!r}"
            )
        if "minimum" in spec and isinstance(value, (int, float)):
            if value < spec["minimum"]:
                raise ValueError(
                    f"the argument {name!r} must be at least {spec['minimum']}"
                )


# ---------------------------------------------------------------------------
# The tool registry
# ---------------------------------------------------------------------------


class ToolRegistry:
    """The tools, with validation, quotas, timeouts and auditing."""

    def __init__(
        self,
        context: Optional[ToolContext] = None,
        quotas: Optional[QuotaManager] = None,
        audit: Optional[AuditLog] = None,
        max_sessions: int = 32,
    ) -> None:
        self.context = context if context is not None else ToolContext()
        self.quotas = quotas if quotas is not None else QuotaManager()
        self.audit = audit if audit is not None else AuditLog()
        self.tools: List[Dict[str, Any]] = build_tool_table(self.context)
        self._by_name: Dict[str, Dict[str, Any]] = {t["name"]: t for t in self.tools}
        #: The per-session contexts (defect D26).  A session is a client that
        #: sends an ``Mcp-Session-Id``; it gets its own pool, journal, engine
        #: and counters, so one caller's reset cannot free another caller's
        #: groups and one caller's checkpoint cannot rewind another's work.
        #: The cap keeps a public endpoint from turning every request id into
        #: a resident pool.
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self.max_sessions = int(os.environ.get("VQUBIT_MAX_SESSIONS", max_sessions))
        # The Hermes agents call the server's own tools, which means an
        # agent's call is validated against the same schema, counted against
        # the same quota and written to the same audit log as a call from a
        # remote client.  The catalogue the agents are shown is built from
        # the completed table.
        self.context.hermes.attach(
            self.call,
            [
                {
                    "name": tool["name"],
                    "description": tool["description"],
                    "inputSchema": tool["inputSchema"],
                }
                for tool in self.tools
            ],
        )
        self._executor = ThreadPoolExecutor(max_workers=8)

    def session(
        self, session_id: str = ""
    ) -> Tuple[ToolContext, Dict[str, Dict[str, Any]]]:
        """The context and handler table that belong to one session (D26).

        A session's handlers are built from its own ``ToolContext``, which is
        what makes the isolation real: the handlers close over the context
        they were built from, so a new context without a new table would
        still write to the old pool.
        """
        key = str(session_id or "")
        if not key:
            return self.context, self._by_name
        entry = self._sessions.get(key)
        if entry is not None:
            return entry["context"], entry["tools"]
        if len(self._sessions) >= self.max_sessions:
            raise QuotaExceeded(
                f"the server holds {len(self._sessions)} sessions and the limit "
                f"is {self.max_sessions}; end one with DELETE /mcp or raise "
                "VQUBIT_MAX_SESSIONS"
            )
        context = ToolContext()
        table = build_tool_table(context)
        self._sessions[key] = {
            "context": context,
            "tools": {tool["name"]: tool for tool in table},
        }
        return (
            self._sessions[key]["context"],
            self._sessions[key]["tools"],
        )

    def end_session(self, session_id: str) -> bool:
        """Forget a session and every pool it held."""
        return self._sessions.pop(str(session_id or ""), None) is not None

    def session_count(self) -> int:
        return len(self._sessions)

    def names(self) -> List[str]:
        return [tool["name"] for tool in self.tools]

    def describe(self) -> List[Dict[str, Any]]:
        """The public description of every tool."""
        return [
            {
                "name": tool["name"],
                "group": tool["group"],
                "description": tool["description"],
                "inputSchema": tool["inputSchema"],
            }
            for tool in self.tools
        ]

    def call(
        self,
        name: str,
        arguments: Optional[Dict[str, Any]] = None,
        session_id: str = "",
    ) -> Dict[str, Any]:
        """Run one tool, with every guard applied.

        Every call is audited exactly once, whatever its outcome: success,
        failure, timeout and an unknown tool alike.  The audit entry is
        written from the ``finally`` clause so that a timeout is recorded
        too -- a timeout is precisely the kind of event the log exists to
        capture, and leaving it out would make the log understate the load
        the server was under.

        ``session_id`` selects the session's own pool and journal (D26).  The
        empty session is the server's default context, which is the one the
        Hermes fleet is attached to.
        """
        arguments = dict(arguments or {})
        context, table = self.session(session_id)

        started = time.perf_counter()
        status = "ok"
        detail: Dict[str, Any] = {}
        try:
            # The lookup is inside the audited block on purpose: a call for a
            # tool that does not exist is still a call, and a log that
            # recorded only the successful lookups would understate what the
            # server was asked to do.
            tool = table.get(name)
            if tool is None:
                raise VQubitError(f"no tool named {name!r}")
            self.quotas.check_rate()
            validate_arguments(tool["inputSchema"], arguments)
            self.quotas.check_units(arguments, context.pool.total_units)
            result = self._run_with_timeout(tool["handler"], arguments)
            payload = json.dumps(result, default=str)
            if len(payload) > self.quotas.max_result_bytes:
                raise QuotaExceeded(
                    f"the result is {len(payload)} bytes, which exceeds the "
                    f"{self.quotas.max_result_bytes} byte limit"
                )
            detail["result_bytes"] = len(payload)
        except FutureTimeout:
            status = "timeout"
            detail["error"] = (
                f"the call exceeded its {self.quotas.max_seconds_per_call} second limit"
            )
            raise QuotaExceeded(
                f"the tool {name!r} exceeded its {self.quotas.max_seconds_per_call} "
                "second limit"
            )
        except Exception as exc:
            status = "error"
            detail["error"] = f"{type(exc).__name__}: {exc}"
            raise
        finally:
            # The audit write is contained here.  ``record`` never raises --
            # it counts a failed write and reports it -- and the guard below
            # is the last line of defence: the audit must not replace the
            # outcome of the call it is recording.
            try:
                detail["session"] = session_id
                self.audit.record(name, status, time.perf_counter() - started, detail)
            except Exception:  # pragma: no cover -- defensive
                pass
        context.note_call()
        return result

    def _run_with_timeout(
        self,
        handler: Callable[[Dict[str, Any]], Dict[str, Any]],
        arguments: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Run a handler under the server's time limit."""
        future = self._executor.submit(handler, arguments)
        try:
            return future.result(timeout=self.quotas.max_seconds_per_call)
        except FutureTimeout as exc:
            future.cancel()
            raise FutureTimeout() from exc


# ---------------------------------------------------------------------------
# The protocol
# ---------------------------------------------------------------------------


class MCPServerCore:
    """The protocol logic, independent of the transport."""

    def __init__(
        self,
        registry: Optional[ToolRegistry] = None,
        authenticator: Optional[Authenticator] = None,
    ) -> None:
        self.registry = registry if registry is not None else ToolRegistry()
        self.authenticator = (
            authenticator if authenticator is not None else Authenticator()
        )
        self.initialized = False
        self.session_id = ""

    def handle(
        self, message: Dict[str, Any], session_id: str = ""
    ) -> Optional[Dict[str, Any]]:
        """Handle one JSON-RPC message; ``None`` for notifications."""
        method = message.get("method")
        message_id = message.get("id")
        if method is None:
            return None
        try:
            if method == "initialize":
                self.initialized = True
                result: Any = {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": SERVER_INFO,
                }
            elif method in ("notifications/initialized", "initialized"):
                return None
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": self.registry.describe()}
            elif method == "tools/call":
                params = message.get("params") or {}
                result = self._call_tool(params, session_id)
            elif method == "resources/list":
                result = {"resources": []}
            elif method == "prompts/list":
                result = {"prompts": []}
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": message_id,
                    "error": {
                        "code": -32601,
                        "message": f"unknown method {method!r}",
                    },
                }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {
                    "code": -32603,
                    "message": f"{type(exc).__name__}: {exc}",
                },
            }
        if message_id is None:
            return None
        return {"jsonrpc": "2.0", "id": message_id, "result": result}

    def _call_tool(
        self, params: Dict[str, Any], session_id: str = ""
    ) -> Dict[str, Any]:
        name = params.get("name")
        arguments = params.get("arguments") or {}
        try:
            payload = self.registry.call(str(name), arguments, session_id=session_id)
            text = json.dumps(payload, indent=2, sort_keys=True, default=str)
            return {"content": [{"type": "text", "text": text}], "isError": False}
        except Exception as exc:
            text = json.dumps(
                {"error": f"{type(exc).__name__}: {exc}", "tool": name},
                indent=2,
                sort_keys=True,
            )
            return {"content": [{"type": "text", "text": text}], "isError": True}


def serve_stdio(
    stdin: Optional[Any] = None,
    stdout: Optional[Any] = None,
    authenticator: Optional[Authenticator] = None,
) -> int:
    """Serve the MCP protocol over stdio until the input is closed."""
    source = stdin if stdin is not None else sys.stdin
    sink = stdout if stdout is not None else sys.stdout
    server = MCPServerCore(authenticator=authenticator)
    for line in source:
        line = line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError:
            sink.write(
                json.dumps(
                    {
                        "jsonrpc": "2.0",
                        "id": None,
                        "error": {"code": -32700, "message": "parse error"},
                    }
                )
                + "\n"
            )
            sink.flush()
            continue
        response = server.handle(message)
        if response is not None:
            sink.write(json.dumps(response, default=str) + "\n")
            sink.flush()
    return 0
# ---------------------------------------------------------------------------
# The HTTP transport
# ---------------------------------------------------------------------------


def create_app(
    registry: Optional[ToolRegistry] = None,
    authenticator: Optional[Authenticator] = None,
) -> Any:
    """Build the FastAPI application that serves the MCP endpoint.

    The application exposes:

    * ``POST /mcp``    -- the JSON-RPC endpoint (Streamable HTTP)
    * ``GET  /mcp``    -- the server-to-client event stream
    * ``DELETE /mcp``  -- end a session
    * ``GET  /health`` -- the health check used by the container and by
      Render's health check
    * ``GET  /tools``  -- the tool catalogue as plain JSON, for a reader
      who wants the list without speaking the protocol
    * ``GET  /hermes/status`` -- the autonomous fleet, with the API key
      redacted
    * ``POST /hermes/bulk``   -- run tasks across the fleet and return the
      report, for a caller that would rather use HTTP than the protocol
    """
    if not FASTAPI_AVAILABLE:
        raise RuntimeError(
            "the HTTP transport requires FastAPI; install it with "
            "'pip install fastapi uvicorn'"
        )
    server = MCPServerCore(registry=registry, authenticator=authenticator)
    app = FastAPI(
        title="Quantum Revertic V-Qubit MCP server",
        version=SERVER_INFO["version"],
        description=(
            "Agent-managed virtual qubits, reversible execution, symbolic "
            "proofs, operator fusion and the Quantum Revertic language."
        ),
    )
    app.state.server = server

    def _authorized(authorization: Optional[str]) -> bool:
        return server.authenticator.check(authorization)

    @app.get("/health")
    async def health() -> Dict[str, Any]:
        """The health of the server, used by the container health check.

        The storage root is reported next to the audit log because both can
        silently degrade on a hosted deployment: a disk the container's user
        does not own pushes the storage root and the audit log into a
        temporary directory.  A health check that stayed silent about that
        would let the deployment claim a persistence it does not have.
        """
        return {
            "status": "ok",
            "server": SERVER_INFO,
            "protocol": PROTOCOL_VERSION,
            "authentication": server.authenticator.describe(),
            "quotas": server.registry.quotas.describe(),
            "quota_headroom": {
                "allocated_units": server.registry.context.pool.total_units,
                "remaining_units": max(
                    server.registry.quotas.max_total_units
                    - server.registry.context.pool.total_units,
                    0,
                ),
                "release_with": "vqubit_pool_reset",
            },
            "tools": len(server.registry.tools),
            "sessions": server.registry.session_count(),
            "session_scope": (
                "quota_headroom and storage above describe the default "
                "session; each Mcp-Session-Id has its own pool and journal"
            ),
            "audit": server.registry.audit.describe(),
            "storage": server.registry.context.storage.usage(),
            "hermes": server.registry.context.hermes.brief(),
        }

    @app.get("/tools")
    async def tools() -> Dict[str, Any]:
        """The tool catalogue, as plain JSON."""
        return {
            "count": len(server.registry.tools),
            "tools": server.registry.describe(),
        }

    # -- the autonomous fleet ----------------------------------------------
    @app.get("/hermes/status")
    async def hermes_status(
        authorization: Optional[str] = Header(default=None),
    ) -> Response:
        """The Hermes framework: models, roster, skills and discoveries.

        The API key is reported as set or missing, never echoed.
        """
        if not _authorized(authorization):
            return JSONResponse({"error": "authentication is required"}, status_code=401)
        return JSONResponse(server.registry.context.hermes.status())

    @app.post("/hermes/bulk")
    async def hermes_bulk(
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ) -> Response:
        """Run tasks across the fleet and return the whole report.

        The run happens in a worker thread so that the event loop keeps
        answering health checks while ten agents are waiting on a model.
        The request is bounded by the run's own budget, plus the time the
        report needs to be written.
        """
        if not _authorized(authorization):
            return JSONResponse({"error": "authentication is required"}, status_code=401)
        try:
            body = await request.json()
        except Exception:
            return JSONResponse({"error": "the body is not JSON"}, status_code=400)
        if not isinstance(body, dict):
            return JSONResponse(
                {"error": "the body must be an object"}, status_code=400
            )
        hermes = server.registry.context.hermes
        try:
            budget = float(body.get("budget_seconds") or hermes.config.bulk_budget_seconds)
        except (TypeError, ValueError):
            return JSONResponse(
                {"error": "budget_seconds must be a number"}, status_code=400
            )
        budget = max(5.0, min(300.0, budget))

        def run() -> Dict[str, Any]:
            tasks = body.get("tasks")
            if not tasks:
                tasks = hermes.tasks_from_prompt(
                    str(body.get("prompt") or ""),
                    int(body.get("count") or 10),
                    str(body.get("capability") or ""),
                )
            return hermes.run_bulk(
                tasks,
                auto_install=body.get("auto_install"),
                parallelism=body.get("parallelism"),
                budget_seconds=budget,
            ).describe()

        import asyncio

        loop = asyncio.get_running_loop()
        try:
            report = await asyncio.wait_for(
                loop.run_in_executor(None, run), timeout=budget + 30.0
            )
        except asyncio.TimeoutError:
            return JSONResponse(
                {"error": "the bulk run did not finish within its budget"},
                status_code=504,
            )
        except Exception as exc:
            return JSONResponse(
                {"error": f"{type(exc).__name__}: {exc}"}, status_code=400
            )
        return JSONResponse(report)

    @app.post("/mcp")
    async def mcp_post(
        request: Request,
        authorization: Optional[str] = Header(default=None),
        mcp_session_id: Optional[str] = Header(default=None),
    ) -> Response:
        """The JSON-RPC endpoint."""
        if not _authorized(authorization):
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -32001,
                        "message": "authentication is required for this server",
                    },
                },
                status_code=401,
            )
        try:
            body = await request.json()
        except Exception:
            return JSONResponse(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": "the body is not JSON"},
                },
                status_code=400,
            )
        headers = {}
        session_id = (mcp_session_id or "").strip()
        if not session_id:
            # Every request that does not name a session gets a fresh one, so
            # two clients that both omit the header do not end up sharing a
            # pool (defect D26).
            server.session_id = f"vqubits-{int(time.time() * 1000)}-{os.urandom(3).hex()}"
            session_id = server.session_id
            headers["Mcp-Session-Id"] = session_id
        if isinstance(body, list):
            responses = [
                response
                for response in (server.handle(item, session_id=session_id) for item in body)
                if response is not None
            ]
            payload: Any = responses
        else:
            response = server.handle(body, session_id=session_id)
            payload = response if response is not None else {}
        return JSONResponse(payload, headers=headers)

    @app.get("/mcp")
    async def mcp_get(authorization: Optional[str] = Header(default=None)) -> Response:
        """The server-to-client event stream.

        The server sends no unsolicited messages, so the stream is opened
        and kept open with a periodic comment, which is what keeps the
        connection alive without fabricating traffic.
        """
        if not _authorized(authorization):
            return JSONResponse({"error": "authentication is required"}, status_code=401)

        async def stream():
            import asyncio

            yield ": the Quantum Revertic MCP server is open\n\n"
            while True:
                await asyncio.sleep(15)
                yield ": keep-alive\n\n"

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.delete("/mcp")
    async def mcp_delete(
        authorization: Optional[str] = Header(default=None),
        mcp_session_id: Optional[str] = Header(default=None),
    ) -> Response:
        """End a session.

        A named session is forgotten, which releases its pool and its journal
        (defect D26).  The default session has no id of its own, so the call
        still reports that the request was handled rather than pretending a
        session it never held was closed.
        """
        if not _authorized(authorization):
            return JSONResponse({"error": "authentication is required"}, status_code=401)
        session_id = (mcp_session_id or "").strip()
        ended = server.registry.end_session(session_id) if session_id else False
        server.session_id = ""
        return JSONResponse(
            {"ended": True, "session": session_id, "session_released": ended}
        )

    return app


def serve_http(
    host: str = "127.0.0.1",
    port: int = 8000,
    registry: Optional[ToolRegistry] = None,
    authenticator: Optional[Authenticator] = None,
) -> None:
    """Serve the MCP protocol over Streamable HTTP."""
    import uvicorn

    app = create_app(registry=registry, authenticator=authenticator)
    uvicorn.run(app, host=host, port=port, log_level="info")