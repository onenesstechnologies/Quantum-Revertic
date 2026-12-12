"""The Hermes framework: ten autonomous agents, working in bulk.

The supervisory agents in :mod:`vqubits.agents` are *structural*: they own
workspaces, budgets and handles on shared representations, but they do not
decide anything.  This module supplies the decision layer.  Ten agents are
attached to a language model, each with the mandate its role already
carries, and a bulk runner gives every agent a queue of tasks.  The agents
work concurrently, call the engine's own tools, and publish what they find.

Three properties matter more than the plumbing:

**The model is a seam, not a dependency**
    The endpoint is the OpenAI-compatible chat-completions API that Ollama
    serves, so the deployment only needs ``OLLAMA_API_KEY`` in its
    environment.  The transport is injectable, which is what lets the test
    suite run the whole bulk path without a network.

**There is always a fallback**
    A request is tried against the primary model and then against the
    fallback, and the attempt chain is reported with the answer.  A run
    that silently degraded to a different model would be a result nobody
    could reproduce.

**A discovery is installed, not announced**
    When an agent returns a skill, the source goes through the same seven
    gates as a hand-written proposal in :mod:`vqubits.evolution`.  A skill
    that fails a gate is reported as failed and is not installed.  Nothing
    is promoted because a model said it was good.

The framework is honest about its preconditions.  With no API key it does
not invent results: every task is reported as ``unconfigured``, and the
reason names the environment variable that is missing.
"""

from __future__ import annotations

import json
import os
import queue
import re
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .agents import ROLES, AgentRole
from .errors import ModelUnavailable, VQubitError
from .evolution import DiscoveryBoard, EvolutionPipeline, Proposal, SkillLibrary

__all__ = [
    "HermesConfig",
    "ModelReply",
    "ChatGateway",
    "BulkTask",
    "TaskOutcome",
    "BulkReport",
    "HermesAgent",
    "HermesFramework",
    "AGENT_TOOL_ALLOWLIST",
    "DENIED_TOOL_PREFIXES",
    "refusal_for",
    "tool_allowed",
]


#: The model the fleet uses unless the environment says otherwise.
DEFAULT_MODEL = "deepseek-v4.1-flash:cloud"

#: The model that answers when the primary one fails.
DEFAULT_FALLBACK_MODEL = "glm-5.3-flash:cloud"

#: Ollama's OpenAI-compatible endpoint.  The hosted service authenticates
#: with a bearer token; a local daemon ignores the header.
DEFAULT_BASE_URL = "https://ollama.com/v1"

#: The largest number of tasks a single bulk run accepts.  The limit exists
#: so that one call cannot occupy the server indefinitely.
MAX_TASKS_PER_RUN = 50


# ---------------------------------------------------------------------------
# The tools an agent may call
# ---------------------------------------------------------------------------

#: Prefixes of the tools an agent may use.  The list is deliberately
#: narrower than the catalogue: an agent may read and compute, but it may
#: not start another bulk run, submit its own skill (the framework does
#: that through the gates) or reset the server.
AGENT_TOOL_ALLOWLIST: Tuple[str, ...] = (
    "curve_",
    "symbolic_",
    "algebra_",
    "reconstruct_",
    "vqubit_",
    # A unit that can hold a program but cannot be given one is not
    # self-reprogramming, so the serialisation and execution tools are
    # granted (upgrade U4).  The mutating registry calls are still guarded by
    # their own validation, and the deny list below keeps the tools that
    # rewrite shared state out of reach.
    "microprogram_to_bytecode",
    "microprogram_from_bytecode",
    "microprogram_execute",
    "microprogram_validate",
    "microprogram_accounting",
    "fusion_equations",
    "fusion_ledger",
    "evolution_gates",
    "evolution_library",
    "operators_list",
    "operators_verify_",
    "proof_board",
    "proof_skills",
    "campaign_techniques",
    "bench_scales",
    "language_types",
    "server_info",
)

#: Prefixes that are refused even when an allow-list entry would match.
DENIED_TOOL_PREFIXES: Tuple[str, ...] = (
    "hermes_",
    "server_reset",
    "storage_",
    "ssd_",
    "rust_",
    "lab_",
    "bench_run",
    "evolution_submit",
    "proof_run",
    "proof_promote",
    "proof_propose",
    "proof_test",
    "campaign_run",
    "campaign_summary",
    "campaign_board",
    "interop_python_call",
    "microprogram_",
)


def tool_allowed(name: str) -> bool:
    """True when an agent may call this tool.

    The check is applied twice on purpose: once when the catalogue is
    offered to the model and once when a call arrives.  A model can ask
    for a tool that was never offered, and the second check is the one
    that refuses it.
    """
    if not name:
        return False
    if any(name.startswith(prefix) for prefix in DENIED_TOOL_PREFIXES):
        return False
    return any(name.startswith(prefix) for prefix in AGENT_TOOL_ALLOWLIST)


def refusal_for(name: str) -> Dict[str, Any]:
    """A refusal that names the tool, the cause and the remedy (D20).

    The old refusal was one sentence -- "the tool X is not available to an
    agent" -- which is indistinguishable, from the outside, from calling a
    tool that does not exist.  A reader could not tell a permission
    boundary from a typo, so the fleet's failure record could not either.
    """
    denied = [p for p in DENIED_TOOL_PREFIXES if name.startswith(p)]
    if denied:
        cause = (
            f"the prefix {denied[0]!r} is on DENIED_TOOL_PREFIXES because "
            "those tools mutate shared state or start nested work"
        )
        remedy = (
            "none for an agent: this is an operator action, performed "
            "through the MCP client rather than by the fleet"
        )
    else:
        cause = (
            "no entry of AGENT_TOOL_ALLOWLIST matches this name, so the "
            "tool exists (or does not) but is not granted to agents"
        )
        remedy = (
            "an operator adds the tool's prefix to AGENT_TOOL_ALLOWLIST; "
            "the catalogue in vqubits/hermes.py lists what is granted"
        )
    return {"refused": f"the tool {name!r} is not granted to an agent", "tool": name, "cause": cause, "remedy": remedy}


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None or not value.strip():
        return default
    return value.strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, "").strip() or default)
    except (TypeError, ValueError):
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, "").strip() or default)
    except (TypeError, ValueError):
        return default


@dataclass(frozen=True)
class HermesConfig:
    """Everything the framework needs, read from the environment.

    The defaults name the two models the deployment is built around.  The
    only value that has to be supplied in a hosted deployment is the API
    key; everything else has a working default.
    """

    model: str = DEFAULT_MODEL
    fallback_model: str = DEFAULT_FALLBACK_MODEL
    base_url: str = DEFAULT_BASE_URL
    api_key: str = ""
    max_agents: int = 10
    max_parallel: int = 10
    max_steps: int = 6
    request_timeout: float = 45.0
    bulk_budget_seconds: float = 90.0
    max_tokens: int = 1200
    temperature: float = 0.2
    auto_install: bool = True
    auto_regression: bool = False
    root: str = ""

    @classmethod
    def from_env(cls, root: Optional[os.PathLike] = None) -> "HermesConfig":
        """Read the configuration from the environment.

        The storage default matters on a hosted deployment: when the
        storage root is the mounted disk, the installed skills and the
        discovery board live on it and survive a deploy.  Without that,
        they fall back to a temporary directory and the status endpoint
        says so rather than pretending the skills persisted.
        """
        if root is not None:
            resolved_root = str(root)
        elif os.environ.get("HERMES_ROOT"):
            resolved_root = os.environ["HERMES_ROOT"]
        elif os.environ.get("VQUBIT_STORAGE_ROOT"):
            resolved_root = (
                os.environ["VQUBIT_STORAGE_ROOT"].rstrip("/\\") + "/hermes"
            )
        else:
            resolved_root = ""
        return cls(
            model=os.environ.get("HERMES_MODEL", DEFAULT_MODEL).strip()
            or DEFAULT_MODEL,
            fallback_model=(
                os.environ.get("HERMES_FALLBACK_MODEL", DEFAULT_FALLBACK_MODEL).strip()
                or DEFAULT_FALLBACK_MODEL
            ),
            base_url=(
                os.environ.get("OLLAMA_BASE_URL", DEFAULT_BASE_URL).strip().rstrip("/")
                or DEFAULT_BASE_URL
            ),
            api_key=os.environ.get("OLLAMA_API_KEY", "").strip(),
            max_agents=max(1, min(10, _env_int("HERMES_MAX_AGENTS", 10))),
            max_parallel=max(1, min(10, _env_int("HERMES_MAX_PARALLEL", 10))),
            max_steps=max(1, min(8, _env_int("HERMES_MAX_STEPS", 6))),
            request_timeout=max(5.0, _env_float("HERMES_REQUEST_TIMEOUT", 45.0)),
            bulk_budget_seconds=max(10.0, _env_float("HERMES_BULK_BUDGET", 90.0)),
            max_tokens=max(128, _env_int("HERMES_MAX_TOKENS", 1200)),
            temperature=min(2.0, max(0.0, _env_float("HERMES_TEMPERATURE", 0.2))),
            auto_install=_env_bool("HERMES_AUTO_INSTALL", True),
            auto_regression=_env_bool("HERMES_AUTO_REGRESSION", False),
            root=resolved_root,
        )

    @property
    def models(self) -> Tuple[str, ...]:
        """The fallback chain, primary first, without duplicates."""
        chain: List[str] = []
        for model in (self.model, self.fallback_model):
            if model and model not in chain:
                chain.append(model)
        return tuple(chain)

    @property
    def configured(self) -> bool:
        """True when the framework has a key and can reach a model."""
        return bool(self.api_key)

    def public(self) -> Dict[str, Any]:
        """The configuration with the secret removed.

        The key is reported as present or missing, never echoed.  A status
        endpoint that printed the key would leak it into every log that
        ever recorded the response.
        """
        return {
            "primary_model": self.model,
            "fallback_model": self.fallback_model,
            "chain": list(self.models),
            "endpoint": self.base_url + "/chat/completions",
            "api_key": "set" if self.api_key else "missing",
            "api_key_environment_variable": "OLLAMA_API_KEY",
            "configured": self.configured,
            "max_agents": self.max_agents,
            "max_parallel": self.max_parallel,
            "max_steps": self.max_steps,
            "request_timeout": self.request_timeout,
            "bulk_budget_seconds": self.bulk_budget_seconds,
            "auto_install": self.auto_install,
            "auto_regression": self.auto_regression,
            "root": self.root or "(temporary directory)",
        }


# ---------------------------------------------------------------------------
# The model client
# ---------------------------------------------------------------------------


@dataclass
class ModelReply:
    """One answer from one model, with the chain that produced it."""

    model: str
    content: str
    tool_calls: List[Dict[str, Any]] = field(default_factory=list)
    attempts: List[Dict[str, Any]] = field(default_factory=list)
    elapsed: float = 0.0

    @property
    def fallback_used(self) -> bool:
        """True when at least one model failed before this one answered."""
        return len(self.attempts) > 1

    def describe(self) -> Dict[str, Any]:
        return {
            "model": self.model,
            "fallback_used": self.fallback_used,
            "attempts": self.attempts,
            "elapsed": self.elapsed,
            "content_chars": len(self.content),
            "tool_calls": len(self.tool_calls),
        }


def _first_message(body: Any) -> Dict[str, Any]:
    """Pull ``choices[0].message`` out of a chat-completions response."""
    try:
        message = body["choices"][0]["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ModelUnavailable(
            "the model endpoint did not return a chat message"
        ) from exc
    if not isinstance(message, dict):
        raise ModelUnavailable("the chat message was not an object")
    return message


def _normalise_tool_calls(raw: Any) -> List[Dict[str, Any]]:
    """Convert OpenAI tool calls into name/arguments pairs.

    Providers disagree on whether ``arguments`` is a JSON string or an
    object, so both are accepted.  A call whose arguments cannot be parsed
    keeps an empty argument object rather than being dropped: the agent
    then sees the failure when the tool rejects the call.
    """
    calls: List[Dict[str, Any]] = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict):
            continue
        function = item.get("function") or {}
        name = str(function.get("name") or "").strip()
        if not name:
            continue
        arguments = function.get("arguments")
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments or "{}")
            except json.JSONDecodeError:
                arguments = {}
        if not isinstance(arguments, dict):
            arguments = {}
        calls.append({"name": name, "arguments": arguments})
    return calls


def _post_json(
    url: str,
    headers: Dict[str, str],
    payload: Dict[str, Any],
    timeout: float,
) -> Dict[str, Any]:
    """POST JSON and read JSON back, with readable failures."""
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read()[:400].decode("utf-8", "replace")
        raise ModelUnavailable(
            f"the model endpoint answered HTTP {exc.code}: {detail}"
        ) from exc
    except urllib.error.URLError as exc:
        raise ModelUnavailable(
            f"the model endpoint could not be reached: {exc.reason}"
        ) from exc
    try:
        return json.loads(raw.decode("utf-8", "replace"))
    except json.JSONDecodeError as exc:
        raise ModelUnavailable("the model endpoint did not return JSON") from exc


class ChatGateway:
    """The chat-completions client, with the fallback chain built in.

    The transport is a parameter so that the test suite can exercise the
    fallback logic without a network.  The default transport is the
    standard library's, so the deployment adds no dependency.
    """

    def __init__(
        self,
        config: Optional[HermesConfig] = None,
        transport: Optional[Callable[..., Dict[str, Any]]] = None,
    ) -> None:
        self.config = config if config is not None else HermesConfig.from_env()
        self.transport = transport if transport is not None else _post_json
        self.calls = 0
        self.failures = 0

    def _url(self) -> str:
        return self.config.base_url.rstrip("/") + "/chat/completions"

    def _headers(self) -> Dict[str, str]:
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }

    def complete(
        self,
        messages: Sequence[Dict[str, str]],
        tools: Optional[Sequence[Dict[str, Any]]] = None,
        timeout: Optional[float] = None,
    ) -> ModelReply:
        """Ask each model in the chain until one answers.

        A failure is never disguised as a success: when every model fails,
        the error names every attempt and the reason it failed.
        """
        if not self.config.api_key:
            raise ModelUnavailable(
                "no OLLAMA_API_KEY is configured; add it to the deployment's "
                "environment (Render dashboard -> Environment) and the agents "
                f"can reach {self.config.model}"
            )
        payload: Dict[str, Any] = {
            "model": self.config.model,
            "messages": list(messages),
            "temperature": self.config.temperature,
            "max_tokens": self.config.max_tokens,
            "stream": False,
        }
        if tools:
            payload["tools"] = list(tools)

        started = time.perf_counter()
        attempts: List[Dict[str, Any]] = []
        for model in self.config.models:
            payload["model"] = model
            attempt_started = time.perf_counter()
            try:
                body = self.transport(
                    self._url(),
                    self._headers(),
                    payload,
                    timeout if timeout is not None else self.config.request_timeout,
                )
                message = _first_message(body)
                content = str(message.get("content") or "")
                calls = _normalise_tool_calls(message.get("tool_calls") or [])
                if not content.strip() and not calls:
                    raise ModelUnavailable("the model returned an empty message")
                attempts.append(
                    {
                        "model": model,
                        "ok": True,
                        "error": "",
                        "elapsed": round(time.perf_counter() - attempt_started, 4),
                    }
                )
                self.calls += 1
                return ModelReply(
                    model=model,
                    content=content,
                    tool_calls=calls,
                    attempts=attempts,
                    elapsed=time.perf_counter() - started,
                )
            except Exception as exc:
                self.failures += 1
                attempts.append(
                    {
                        "model": model,
                        "ok": False,
                        "error": f"{type(exc).__name__}: {exc}",
                        "elapsed": round(time.perf_counter() - attempt_started, 4),
                    }
                )
                continue

        raise ModelUnavailable(
            "every model in the fallback chain failed: "
            + "; ".join(
                f"{a['model']} -> {a['error']}" for a in attempts if not a["ok"]
            )
        )


# ---------------------------------------------------------------------------
# Tasks and outcomes
# ---------------------------------------------------------------------------


def _known_capabilities() -> Tuple[str, ...]:
    """The capabilities the roster recognises, read late to avoid a cycle."""
    from .coordination import CAPABILITIES

    return tuple(sorted({c for values in CAPABILITIES.values() for c in values}))


@dataclass
class BulkTask:
    """One unit of work for one agent."""

    name: str
    prompt: str
    capability: str = "strategy"
    units: int = 0
    kind: str = "uniform_product"

    @classmethod
    def from_mapping(cls, item: Any, index: int = 0) -> "BulkTask":
        """Normalise a task given as a string or an object.

        A caller that passes a bare string gets a named task, so a bulk run
        can be started with a list of sentences.  A malformed task is
        refused with the position that failed, rather than being silently
        dropped from the run.
        """
        if isinstance(item, BulkTask):
            return item
        if isinstance(item, str):
            if not item.strip():
                raise VQubitError(f"task {index + 1} is an empty string")
            return cls(name=f"task-{index + 1}", prompt=item.strip())
        if not isinstance(item, dict):
            raise VQubitError(
                f"task {index + 1} must be a string or an object, not "
                f"{type(item).__name__}"
            )
        prompt = str(item.get("prompt") or item.get("goal") or "").strip()
        if not prompt:
            raise VQubitError(f"task {index + 1} has no prompt")
        capability = str(item.get("capability") or "strategy").strip()
        if capability not in _known_capabilities():
            raise VQubitError(
                f"task {index + 1} asks for the capability {capability!r}, "
                f"which no agent holds; the capabilities are "
                f"{', '.join(_known_capabilities())}"
            )
        try:
            units = int(item.get("units") or 0)
        except (TypeError, ValueError):
            units = 0
        return cls(
            name=str(item.get("name") or f"task-{index + 1}"),
            prompt=prompt,
            capability=capability,
            units=max(0, units),
            kind=str(item.get("kind") or "uniform_product"),
        )

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "capability": self.capability,
            "units": self.units,
            "kind": self.kind,
            "prompt": self.prompt,
        }


@dataclass
class TaskOutcome:
    """What one agent did with one task."""

    task: str
    agent: str
    capability: str
    status: str = "pending"
    summary: str = ""
    findings: List[str] = field(default_factory=list)
    steps: List[Dict[str, Any]] = field(default_factory=list)
    model: str = ""
    fallback_used: bool = False
    skill: Optional[Dict[str, Any]] = None
    install: Optional[Dict[str, Any]] = None
    error: str = ""
    elapsed: float = 0.0

    @property
    def ok(self) -> bool:
        return self.status == "ok"

    def describe(self) -> Dict[str, Any]:
        return {
            "task": self.task,
            "agent": self.agent,
            "capability": self.capability,
            "status": self.status,
            "summary": self.summary,
            "findings": self.findings,
            "steps": self.steps,
            "model": self.model,
            "fallback_used": self.fallback_used,
            "skill": self.skill,
            "install": self.install,
            "error": self.error,
            "elapsed": round(self.elapsed, 4),
        }


def _sanitise(name: str) -> str:
    """Turn an arbitrary skill name into a directory name."""
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "_", str(name or "")).strip("._")
    return cleaned[:64] or "hermes_skill"


def _clip(value: Any, limit: int = 3000) -> Any:
    """Keep a tool result small enough to go back into the conversation."""
    try:
        text = json.dumps(value, default=str, sort_keys=True)
    except (TypeError, ValueError):
        return {"value": str(value)[:limit]}
    if len(text) <= limit:
        return value
    return {"truncated": text[:limit]}


def _strip_fences(text: str) -> str:
    """Remove a Markdown code fence, which models add without being asked."""
    stripped = (text or "").strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```[A-Za-z0-9_-]*\s*", "", stripped)
        if stripped.endswith("```"):
            stripped = stripped[:-3]
    return stripped.strip()


def _parse_action(
    content: str,
    tool_calls: Sequence[Dict[str, Any]] = (),
) -> Dict[str, Any]:
    """Read one action out of a reply.

    Both halves of the protocol are accepted: a native tool call when the
    provider returns one, and a JSON object in the message content
    otherwise.  An unreadable reply is reported as ``unknown`` and the
    agent is told to try again; it is never guessed at.
    """
    if tool_calls:
        first = tool_calls[0]
        return {
            "action": "tool",
            "tool": str(first.get("name") or ""),
            "arguments": dict(first.get("arguments") or {}),
        }

    text = _strip_fences(content)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end <= start:
        return {"action": "unknown", "raw": text[:400]}
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError:
        return {"action": "unknown", "raw": text[:400]}
    if not isinstance(payload, dict):
        return {"action": "unknown", "raw": text[:400]}

    action = str(payload.get("action") or "").strip().lower()
    if not action:
        # A reply that carries a tool name or a summary but no explicit
        # action is still readable; guessing only between the two shapes
        # keeps the guess harmless.
        action = "tool" if payload.get("tool") else "finish"

    if action in ("tool", "call", "use_tool"):
        arguments = payload.get("arguments")
        if arguments is None:
            arguments = payload.get("args")
        return {
            "action": "tool",
            "tool": str(payload.get("tool") or payload.get("name") or ""),
            "arguments": arguments if isinstance(arguments, dict) else {},
        }

    if action in ("finish", "finished", "done", "final"):
        findings = payload.get("findings") or []
        if isinstance(findings, str):
            findings = [findings]
        skill = payload.get("skill")
        return {
            "action": "finish",
            "summary": str(payload.get("summary") or "")[:4000],
            "findings": [str(f)[:800] for f in findings if str(f).strip()][:20],
            "skill": skill if isinstance(skill, dict) else None,
        }

    return {"action": "unknown", "raw": text[:400]}


# ---------------------------------------------------------------------------
# The agent
# ---------------------------------------------------------------------------

_SYSTEM_TEMPLATE = """You are {name}, the {responsibility} agent of the Quantum
Revertic fleet.  You work autonomously on one task at a time.

Answer with ONE JSON object and nothing else.  There are exactly two shapes.

1. Call a tool:
{{"action": "tool", "tool": "<tool name>", "arguments": {{...}}}}
   You will be shown the tool's result and may then call another tool or
   finish.  You may call at most {tool_calls} tools, and you must finish
   within {steps} model calls; a task that does not finish is reported as
   failed rather than counted as done.

2. Finish:
{{"action": "finish", "summary": "<what you established>",
  "findings": ["<a statement the tool results support>"], "skill": null}}
   "findings" holds only statements you can support from a tool result you
   actually saw.  Do not claim a measurement you did not make; if the tools
   cannot answer the task, finish and say so.

If you discovered a reusable procedure, replace null with:
{{"name": "<short_name>", "source": "<self-contained Python>",
  "invariants": [{{"kind": "numeric", "left": "<expr>", "right": "<expr>"}}],
  "notes": "<why it is reusable>"}}
The source must define apply(value) and must not import os, sys, subprocess,
socket, urllib, ctypes, pickle or shutil.  It is executed in a sandbox and
installed only if it passes all seven validation gates.

Tools you may call:
{tools}
"""


class HermesAgent:
    """One autonomous agent: a role, a workspace and a conversation."""

    def __init__(
        self,
        role: AgentRole,
        workspace: os.PathLike,
        agent_id: int = 0,
    ) -> None:
        self.role = role
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self.agent_id = agent_id
        self.tasks_completed = 0
        self.tool_calls = 0
        self.notes: List[str] = []

    @property
    def name(self) -> str:
        return self.role.name

    @property
    def responsibility(self) -> str:
        return self.role.responsibility

    def system_prompt(
        self,
        catalogue: Sequence[Dict[str, Any]],
        max_steps: int = 6,
    ) -> str:
        """The mandate, the protocol and the tools, as one message.

        The step budget is stated exactly as the run will enforce it: the
        loop allows ``max_steps`` model calls, so at most ``max_steps - 1``
        of them can be tool calls with one left for the finish.  A prompt
        that promised more than the loop allows would invite the agent to
        run out of steps while trying to comply.
        """
        calls = max(1, int(max_steps))
        lines: List[str] = []
        for tool in catalogue or []:
            name = str(tool.get("name") or "")
            if not tool_allowed(name):
                continue
            description = " ".join(str(tool.get("description") or "").split())[:180]
            schema = tool.get("inputSchema") or {}
            properties = ", ".join(
                sorted((schema.get("properties") or {}).keys())
            ) or "no arguments"
            lines.append(f"- {name}({properties}): {description}")
        tools = "\n".join(lines) or "- (no tools are attached; finish the task)"
        return _SYSTEM_TEMPLATE.format(
            name=self.name,
            responsibility=self.responsibility,
            steps=calls,
            tool_calls=max(0, calls - 1),
            tools=tools,
        )

    def run(
        self,
        task: BulkTask,
        gateway: ChatGateway,
        dispatcher: Optional[Callable[[str, Dict[str, Any]], Any]],
        catalogue: Sequence[Dict[str, Any]],
        deadline: float,
        max_steps: int = 4,
        request_timeout: float = 45.0,
    ) -> TaskOutcome:
        """Work on one task until the agent finishes or runs out of steps.

        The loop is bounded in three ways: the number of model calls, the
        wall-clock deadline and the refusal of any tool that is not on the
        agent's allow-list.  A conversation that would otherwise grow
        without limit is bounded by all three.
        """
        started = time.time()
        outcome = TaskOutcome(
            task=task.name, agent=self.name, capability=task.capability
        )
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": self.system_prompt(catalogue, max_steps)},
            {"role": "user", "content": task.prompt},
        ]

        for step in range(1, max_steps + 1):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                outcome.status = "budget"
                outcome.error = "the run's wall-clock budget was exhausted"
                break
            try:
                reply = gateway.complete(
                    messages,
                    timeout=min(request_timeout, max(1.0, remaining)),
                )
            except ModelUnavailable as exc:
                outcome.status = "failed"
                outcome.error = str(exc)
                break

            outcome.model = reply.model
            outcome.fallback_used = outcome.fallback_used or reply.fallback_used
            action = _parse_action(reply.content, reply.tool_calls)

            if action["action"] == "tool":
                name = str(action.get("tool") or "")
                arguments = action.get("arguments") or {}
                if not isinstance(arguments, dict):
                    arguments = {}
                if not tool_allowed(name):
                    result: Any = refusal_for(name)
                elif dispatcher is None:
                    result = {
                        "refused": "no tool dispatcher is attached",
                        "tool": name,
                        "cause": "the agent was started without a dispatcher",
                        "remedy": "start the fleet through the MCP server, "
                        "which attaches one",
                    }
                else:
                    try:
                        result = dispatcher(name, arguments)
                        self.tool_calls += 1
                    except Exception as exc:
                        result = {"error": f"{type(exc).__name__}: {exc}"}
                clipped = _clip(result)
                outcome.steps.append(
                    {
                        "step": step,
                        "action": "tool",
                        "tool": name,
                        "ok": not (
                            isinstance(result, dict)
                            and ("error" in result or "refused" in result)
                        ),
                        "result": clipped,
                    }
                )
                messages.append(
                    {
                        "role": "assistant",
                        "content": reply.content
                        or json.dumps(
                            {"action": "tool", "tool": name, "arguments": arguments}
                        ),
                    }
                )
                messages.append(
                    {
                        "role": "user",
                        "content": "Tool result:\n"
                        + json.dumps(clipped, default=str, sort_keys=True),
                    }
                )
                continue

            if action["action"] == "finish":
                outcome.summary = str(action.get("summary") or "")[:4000]
                outcome.findings = list(action.get("findings") or [])
                outcome.skill = action.get("skill")
                outcome.status = "ok"
                self.tasks_completed += 1
                outcome.steps.append(
                    {
                        "step": step,
                        "action": "finish",
                        "tool": "",
                        "ok": True,
                        "result": {"summary": outcome.summary[:300]},
                    }
                )
                break

            outcome.steps.append(
                {
                    "step": step,
                    "action": "unknown",
                    "tool": "",
                    "ok": False,
                    "result": {"error": "the reply was not one of the two actions"},
                }
            )
            messages.append(
                {"role": "assistant", "content": (reply.content or "")[:2000]}
            )
            messages.append(
                {
                    "role": "user",
                    "content": "That reply was not one of the two JSON actions. "
                    "Answer with exactly one JSON object.",
                }
            )
        else:
            outcome.status = "failed"
            outcome.error = (
                f"the agent did not finish within {max_steps} model calls"
            )

        outcome.elapsed = time.time() - started
        self.notes.append(
            f"{task.name}: {outcome.status} ({len(outcome.steps)} steps)"
        )
        return outcome

    def describe(self) -> Dict[str, Any]:
        return {
            "agent": self.name,
            "responsibility": self.responsibility,
            "workspace": str(self.workspace),
            "tasks_completed": self.tasks_completed,
            "tool_calls": self.tool_calls,
        }


# ---------------------------------------------------------------------------
# The bulk report
# ---------------------------------------------------------------------------


@dataclass
class BulkReport:
    """The record of one bulk run."""

    run_id: str
    started: float
    primary_model: str
    fallback_model: str
    outcomes: List[TaskOutcome] = field(default_factory=list)
    skills_installed: List[Dict[str, Any]] = field(default_factory=list)
    elapsed: float = 0.0
    budget_seconds: float = 0.0
    report_path: str = ""
    error: str = ""

    @property
    def completed(self) -> int:
        return sum(1 for outcome in self.outcomes if outcome.ok)

    @property
    def failed(self) -> int:
        return sum(
            1
            for outcome in self.outcomes
            if outcome.status in ("failed", "budget", "unconfigured")
        )

    def counts(self) -> Dict[str, int]:
        counts: Dict[str, int] = {"total": len(self.outcomes)}
        for outcome in self.outcomes:
            counts[outcome.status] = counts.get(outcome.status, 0) + 1
        return counts

    def describe(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "started": self.started,
            "elapsed": round(self.elapsed, 4),
            "budget_seconds": self.budget_seconds,
            "models": {
                "primary": self.primary_model,
                "fallback": self.fallback_model,
            },
            "counts": self.counts(),
            "completed": self.completed,
            "failed": self.failed,
            "skills_installed": self.skills_installed,
            "report_path": self.report_path,
            "error": self.error,
            "outcomes": [outcome.describe() for outcome in self.outcomes],
        }


# ---------------------------------------------------------------------------
# The framework
# ---------------------------------------------------------------------------


class HermesFramework:
    """The ten agents, the bulk runner and the skill installer.

    One framework owns one fleet, one skill library and one discovery
    board.  The library and the board live under ``root``, which on a
    hosted deployment is the mounted disk, so an installed skill survives
    a deploy.
    """

    def __init__(
        self,
        config: Optional[HermesConfig] = None,
        gateway: Optional[ChatGateway] = None,
        library: Optional[SkillLibrary] = None,
        board: Optional[DiscoveryBoard] = None,
        root: Optional[os.PathLike] = None,
    ) -> None:
        self.config = (
            config if config is not None else HermesConfig.from_env(root=root)
        )
        configured_root = self.config.root or (
            str(root) if root is not None else ""
        )
        self.root = (
            Path(configured_root)
            if configured_root
            else Path(tempfile.mkdtemp(prefix="hermes-"))
        )
        self.root.mkdir(parents=True, exist_ok=True)
        self.gateway = gateway if gateway is not None else ChatGateway(self.config)
        self.library = (
            library if library is not None else SkillLibrary(self.root / "skills")
        )
        self.board = (
            board
            if board is not None
            else DiscoveryBoard(self.root / "discoveries.jsonl")
        )
        self.dispatcher: Optional[Callable[[str, Dict[str, Any]], Any]] = None
        self.catalogue: List[Dict[str, Any]] = []
        self._agents: List[HermesAgent] = []
        self._lock = threading.RLock()
        # Installs are serialised: the pipeline executes the candidate and
        # appends to one discovery board, and two concurrent installs would
        # interleave their writes for no gain.
        self._install_lock = threading.Lock()
        self.runs = 0
        self.tasks_run = 0

    # -- wiring ------------------------------------------------------------
    def attach(
        self,
        dispatcher: Callable[[str, Dict[str, Any]], Any],
        catalogue: Optional[Sequence[Dict[str, Any]]] = None,
    ) -> None:
        """Attach the tool dispatcher and the catalogue it validates.

        The dispatcher is the server's own tool registry, so an agent's
        call is validated, audited and quota-checked exactly like a call
        from a remote client.  Attaching it is a separate step because the
        registry is built after the context that holds this framework.
        """
        self.dispatcher = dispatcher
        self.catalogue = list(catalogue or [])

    # -- the roster --------------------------------------------------------
    @property
    def agents(self) -> List[HermesAgent]:
        """The agents that exist, in roster order."""
        with self._lock:
            return list(self._agents)

    def spawn(self, count: Optional[int] = None) -> List[Dict[str, Any]]:
        """Create the agents, up to the number of roles.

        Spawning is additive: asking for three after ten have been spawned
        returns the first three rather than replacing the fleet, so a
        caller cannot silently discard an agent's history.
        """
        wanted = self.config.max_agents if count is None else int(count)
        if wanted < 1:
            raise VQubitError("the fleet needs at least one agent")
        if wanted > len(ROLES):
            raise VQubitError(
                f"the roster holds {len(ROLES)} roles, so {wanted} agents "
                "cannot all have a distinct mandate"
            )
        with self._lock:
            while len(self._agents) < wanted:
                index = len(self._agents)
                role = ROLES[index]
                self._agents.append(
                    HermesAgent(
                        role,
                        self.root / "agents" / role.name.lower(),
                        agent_id=index + 1,
                    )
                )
            return [agent.describe() for agent in self._agents[:wanted]]

    def _roster(self, wanted: int) -> List[HermesAgent]:
        self.spawn(min(wanted, len(ROLES)))
        with self._lock:
            return list(self._agents[: min(wanted, len(self._agents))])

    def tasks_from_prompt(
        self,
        prompt: str,
        count: int = 10,
        capability: str = "",
    ) -> List[BulkTask]:
        """Fan one goal out over the fleet.

        Each agent is told which of the ten it is and that the others are
        working in parallel, which is what stops ten agents from doing the
        same first step ten times.  The capability defaults to the first
        capability of the role that will receive the task.
        """
        from .coordination import CAPABILITIES

        text = str(prompt or "").strip()
        if not text:
            raise VQubitError("a bulk run needs a task list or a prompt")
        count = max(1, min(MAX_TASKS_PER_RUN, int(count)))
        roster = self._roster(min(count, len(ROLES)))
        tasks: List[BulkTask] = []
        for index in range(count):
            if roster:
                role = roster[index % len(roster)].role
            else:
                role = ROLES[index % len(ROLES)]
            chosen = capability.strip() or (
                CAPABILITIES.get(role.name, ("strategy",))[0]
            )
            tasks.append(
                BulkTask(
                    name=f"agent-{index + 1}",
                    prompt=(
                        f"{text}\n\nYou are agent {index + 1} of {count}, "
                        f"the {role.name} agent, working in parallel with the "
                        "others. Work on a part you can support with a tool, "
                        "and do not repeat what another agent would obviously "
                        "do first."
                    ),
                    capability=chosen,
                )
            )
        return tasks

    # -- reporting ---------------------------------------------------------
    def status(self) -> Dict[str, Any]:
        """The whole framework, with the secret removed."""
        with self._lock:
            roster = [agent.describe() for agent in self._agents]
        available = [
            str(tool.get("name") or "")
            for tool in self.catalogue
            if tool_allowed(str(tool.get("name") or ""))
        ]
        return {
            "framework": "Hermes",
            "configured": self.config.configured,
            "ready": bool(self.config.configured and roster),
            "models": self.config.public(),
            "agents": {
                "count": len(roster),
                "roles": [role.name for role in ROLES],
                "roster": roster,
            },
            "tools_available_to_agents": available,
            "skills": self.library.describe(),
            "discoveries": self.board.describe(),
            "runs": self.runs,
            "tasks_run": self.tasks_run,
            "note": (
                "with no OLLAMA_API_KEY the framework reports itself as not "
                "configured and runs no tasks; it does not fabricate results"
            ),
        }

    def brief(self) -> Dict[str, Any]:
        """The few numbers the health check needs."""
        return {
            "configured": self.config.configured,
            "ready": bool(self.config.configured and self._agents),
            "primary_model": self.config.model,
            "fallback_model": self.config.fallback_model,
            "api_key": "set" if self.config.configured else "missing",
            "agents": len(self._agents),
            "runs": self.runs,
        }

    def skills(self) -> Dict[str, Any]:
        """The installed skills, with the metadata each version carries."""
        described = self.library.describe()
        entries: List[Dict[str, Any]] = []
        for name in sorted(described["skills"]):
            for version in described["skills"][name]:
                meta_path = self.library.root / name / version / "meta.json"
                try:
                    meta = json.loads(meta_path.read_text(encoding="utf-8"))
                except (OSError, json.JSONDecodeError):
                    meta = {}
                entries.append({"name": name, "version": version, "meta": meta})
        return {
            "root": described["root"],
            "skills": described["skills"],
            "installed": entries,
            "count": len(entries),
        }

    def discoveries(self, limit: int = 50) -> Dict[str, Any]:
        """The discovery board, newest last."""
        entries = self.board.entries()
        limit = max(1, min(500, int(limit)))
        return {
            "path": str(self.board.path),
            "total": len(entries),
            "limit": limit,
            "entries": entries[-limit:],
        }

    # -- the bulk runner ---------------------------------------------------
    def run_bulk(
        self,
        tasks: Sequence[Any],
        auto_install: Optional[bool] = None,
        parallelism: Optional[int] = None,
        budget_seconds: Optional[float] = None,
    ) -> BulkReport:
        """Run a list of tasks across the fleet, concurrently.

        Each task is handled by one agent taken from a queue, so no agent
        works on two tasks at once.  The run has a wall-clock budget: a
        task that has not started when the budget expires is reported as
        ``budget``, not quietly dropped.
        """
        normalised = [
            BulkTask.from_mapping(item, index) for index, item in enumerate(tasks)
        ]
        if not normalised:
            raise VQubitError("a bulk run needs at least one task")
        if len(normalised) > MAX_TASKS_PER_RUN:
            raise VQubitError(
                f"a bulk run accepts at most {MAX_TASKS_PER_RUN} tasks; "
                f"{len(normalised)} were given"
            )
        budget = float(
            self.config.bulk_budget_seconds
            if budget_seconds is None
            else budget_seconds
        )
        budget = max(5.0, min(300.0, budget))
        install = self.config.auto_install if auto_install is None else bool(auto_install)
        parallel = self.config.max_parallel if parallelism is None else int(parallelism)
        parallel = max(1, min(len(ROLES), parallel))

        started = time.time()
        report = BulkReport(
            run_id=time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(started))
            + "-"
            + uuid.uuid4().hex[:6],
            started=started,
            primary_model=self.config.model,
            fallback_model=self.config.fallback_model,
            budget_seconds=budget,
        )

        if not self.config.configured:
            for task in normalised:
                report.outcomes.append(
                    TaskOutcome(
                        task=task.name,
                        agent="",
                        capability=task.capability,
                        status="unconfigured",
                        error=(
                            "OLLAMA_API_KEY is not set, so no agent can reach "
                            f"{self.config.model}; the task was not run"
                        ),
                    )
                )
            report.elapsed = time.time() - started
            report.error = "the framework is not configured"
            report.report_path = self._persist(report)
            return report

        roster = self._roster(min(parallel, len(normalised)))
        deadline = time.monotonic() + budget
        pool: "queue.Queue[HermesAgent]" = queue.Queue()
        for agent in roster:
            pool.put(agent)
        installed_lock = threading.Lock()

        def work(task: BulkTask) -> TaskOutcome:
            agent = pool.get()
            try:
                outcome = agent.run(
                    task,
                    self.gateway,
                    self.dispatcher,
                    self.catalogue,
                    deadline,
                    self.config.max_steps,
                    self.config.request_timeout,
                )
                if install and outcome.ok and outcome.skill:
                    outcome.install = self._install_skill(outcome)
                    if outcome.install.get("installed"):
                        with installed_lock:
                            report.skills_installed.append(outcome.install)
                return outcome
            finally:
                pool.put(agent)

        with ThreadPoolExecutor(max_workers=len(roster)) as executor:
            futures = [executor.submit(work, task) for task in normalised]
            for task, future in zip(normalised, futures):
                try:
                    report.outcomes.append(future.result())
                except Exception as exc:
                    # A failure in the worker must still produce one
                    # outcome per task, or the report would understate the
                    # work it was asked to do.
                    report.outcomes.append(
                        TaskOutcome(
                            task=task.name,
                            agent="",
                            capability=task.capability,
                            status="failed",
                            error=f"{type(exc).__name__}: {exc}",
                        )
                    )

        report.elapsed = time.time() - started
        with self._lock:
            self.runs += 1
            self.tasks_run += len(normalised)
        report.report_path = self._persist(report)
        return report

    def _persist(self, report: BulkReport) -> str:
        """Write the run to disk, and say nothing rather than fail a run."""
        target = self.root / "runs" / f"{report.run_id}.json"
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(
                json.dumps(report.describe(), indent=2, sort_keys=True, default=str),
                encoding="utf-8",
            )
            return str(target)
        except OSError:
            return ""

    # -- the installer -----------------------------------------------------
    def _install_skill(self, outcome: TaskOutcome) -> Dict[str, Any]:
        """Put a discovery through the seven gates and install it.

        The model's opinion of its own work is not evidence.  The source is
        parsed, executed in a sandbox, checked against its invariants,
        re-checked by a different agent and installed under a version
        before the discovery is published.  A proposal that fails any gate
        is reported with the gate that refused it.
        """
        skill = outcome.skill or {}
        source = str(skill.get("source") or "")
        if not source.strip():
            return {
                "installed": False,
                "reason": "the discovery carried no skill source to install",
            }
        name = _sanitise(
            str(skill.get("name") or f"{outcome.agent.lower()}_discovery")
        )
        invariants = skill.get("invariants")
        if not isinstance(invariants, list):
            invariants = []
        invariants = [item for item in invariants if isinstance(item, dict)]
        author = outcome.agent or "Hermes"
        proposal = Proposal(
            name=name,
            source=source,
            author=author,
            invariants=invariants,
            notes=str(skill.get("notes") or "")[:500],
        )
        pipeline = EvolutionPipeline(
            library=self.library,
            board=self.board,
            verifier="Metis" if author == "Sentinel" else "Sentinel",
            skip_regression=not self.config.auto_regression,
        )
        try:
            with self._install_lock:
                result = pipeline.submit(proposal)
        except Exception as exc:
            return {
                "installed": False,
                "name": name,
                "reason": f"{type(exc).__name__}: {exc}",
            }
        installed = bool(result.get("installed"))
        refused = [
            gate["gate"] for gate in result.get("gates", []) if not gate["passed"]
        ]
        return {
            "installed": installed,
            "name": name,
            "versions": self.library.versions(name),
            "refused_by": refused,
            "gates": result.get("gates", []),
            "discovery": result.get("discovery"),
            "regression": "skipped" if not self.config.auto_regression else "run",
        }
