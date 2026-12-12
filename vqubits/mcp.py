"""An MCP server exposing the V-Qubit engine as tools.

The server speaks JSON-RPC 2.0 over stdio, with newline-delimited messages,
which is the shape the Model Context Protocol uses for a local server.  It
implements the three methods a client needs -- ``initialize``,
``tools/list`` and ``tools/call`` -- plus the ``ping`` method.

The tools operate on one shared pool, so a client can allocate units, build
states, measure them and read back the engine's own accounting.  Everything
the tools report is measured, and the tools return the engine's counters
alongside the result so that a caller can see how much work was done.

The server is deliberately dependency-free: it uses only the standard
library, so it can be run with ``python -m vqubits mcp`` anywhere the
package is importable.
"""

from __future__ import annotations

import json
import sys
from typing import Any, Dict, List, Optional, TextIO

from .engine import VQEngine
from .pool import VQubitPool

__all__ = ["MCPServer", "serve_stdio", "PROTOCOL_VERSION"]

#: The MCP protocol revision this server implements.
PROTOCOL_VERSION = "2024-11-05"

from . import __version__ as _package_version

SERVER_INFO = {"name": "quantum-revertic-vqubits", "version": _package_version}


def _schema(properties: Dict[str, Any], required: List[str]) -> Dict[str, Any]:
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


class MCPServer:
    """The V-Qubit MCP server."""

    def __init__(self) -> None:
        self.pool = VQubitPool("mcp")
        self.engine = VQEngine(self.pool, seed=17)
        self.initialized = False

    # -- tool implementations ---------------------------------------------
    def _tool_allocate(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        count = int(arguments.get("count", 1))
        kind = str(arguments.get("kind", "uniform_product"))
        name = arguments.get("name")
        group = self.pool.allocate(count, kind, name)
        return {
            "group": group.name,
            "count": count,
            "kind": kind,
            "logical_units": self.pool.total_units,
            "state_description_bytes": self.pool.state_description_bytes(),
        }

    def _tool_describe(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {"pool": self.pool.describe(), "engine": self.engine.stats()}

    def _tool_ghz(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        count = int(arguments.get("count", 4))
        group = self.pool.allocate(count, "ghz_family", "ghz")
        probes = [0, count // 2, count - 1]
        samples = self.engine.sample(
            [self.pool.qubit(group.start + i) for i in probes], 64
        )
        return {
            "group": group.name,
            "qubits": count,
            "all_equal": bool((samples == samples[:, :1]).all()),
            "state_description_bytes": group.representation.memory_bytes(),
        }

    def _tool_bell(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        count = int(arguments.get("count", 2))
        group = self.pool.allocate(count, "bell_pair_family", "bell")
        samples = self.engine.sample(
            [self.pool.qubit(group.start + i) for i in range(count)], 64
        )
        correlated = True
        for i in range(0, count - 1, 2):
            correlated = correlated and bool((samples[:, i] == samples[:, i + 1]).all())
        return {
            "group": group.name,
            "qubits": count,
            "pairs": count // 2,
            "within_pair_correlation": correlated,
        }

    def _tool_measure(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        index = int(arguments.get("index", 0))
        qubit = self.pool.qubit(index)
        bit = self.engine.measure(qubit)
        return {"index": index, "bit": bit, "engine": self.engine.stats()}

    def _tool_benchmark(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .bench import BenchmarkSuite

        scale = int(arguments.get("scale", 1000))
        suite = BenchmarkSuite()
        suite.ghz_cluster(scale)
        suite.bell_pairs(scale)
        suite.independent_registers(scale)
        return {
            "scale": scale,
            "rows": [row.describe() for row in suite.results],
        }

    # -- the tool table ----------------------------------------------------
    def tools(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": "vqubit_allocate",
                "description": (
                    "Allocate logical V-Qubits backed by one shared "
                    "representation.  Returns the logical-unit count and the "
                    "size of the state description, which are different numbers."
                ),
                "inputSchema": _schema(
                    {
                        "count": {"type": "integer", "minimum": 1},
                        "kind": {
                            "type": "string",
                            "enum": [
                                "dense",
                                "product",
                                "uniform_product",
                                "ghz_family",
                                "bell_pair_family",
                                "stabilizer",
                                "symbolic",
                            ],
                        },
                        "name": {"type": "string"},
                    },
                    ["count"],
                ),
                "handler": self._tool_allocate,
            },
            {
                "name": "vqubit_describe",
                "description": "Describe the pool and the engine counters.",
                "inputSchema": _schema({}, []),
                "handler": self._tool_describe,
            },
            {
                "name": "vqubit_ghz",
                "description": (
                    "Build a GHZ state over the requested number of qubits and "
                    "check that the qubits share one value."
                ),
                "inputSchema": _schema(
                    {"count": {"type": "integer", "minimum": 1}}, ["count"]
                ),
                "handler": self._tool_ghz,
            },
            {
                "name": "vqubit_bell",
                "description": (
                    "Build independent Bell pairs and check the within-pair "
                    "correlation."
                ),
                "inputSchema": _schema(
                    {"count": {"type": "integer", "minimum": 2}}, ["count"]
                ),
                "handler": self._tool_bell,
            },
            {
                "name": "vqubit_measure",
                "description": (
                    "Measure one logical unit in the Z basis.  The result "
                    "includes the engine counters so the caller can see the "
                    "work that was done."
                ),
                "inputSchema": _schema(
                    {"index": {"type": "integer", "minimum": 0}}, ["index"]
                ),
                "handler": self._tool_measure,
            },
            {
                "name": "vqubit_benchmark",
                "description": (
                    "Run the benchmark workloads at one scale and return the "
                    "measurements."
                ),
                "inputSchema": _schema(
                    {"scale": {"type": "integer", "minimum": 1}}, ["scale"]
                ),
                "handler": self._tool_benchmark,
            },
        ]

    # -- the protocol ------------------------------------------------------
    def handle(self, message: Dict[str, Any]) -> Optional[Dict[str, Any]]:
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
                result = {
                    "tools": [
                        {k: v for k, v in tool.items() if k != "handler"}
                        for tool in self.tools()
                    ]
                }
            elif method == "tools/call":
                result = self._call_tool(message.get("params") or {})
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": message_id,
                    "error": {"code": -32601, "message": f"unknown method {method!r}"},
                }
        except Exception as exc:  # pragma: no cover - defensive
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {"code": -32603, "message": f"{type(exc).__name__}: {exc}"},
            }
        if message_id is None:
            return None
        return {"jsonrpc": "2.0", "id": message_id, "result": result}

    def _call_tool(self, params: Dict[str, Any]) -> Dict[str, Any]:
        name = params.get("name")
        arguments = params.get("arguments") or {}
        for tool in self.tools():
            if tool["name"] == name:
                payload = tool["handler"](arguments)
                text = json.dumps(payload, indent=2, sort_keys=True, default=str)
                return {"content": [{"type": "text", "text": text}], "isError": False}
        return {
            "content": [{"type": "text", "text": f"no tool named {name!r}"}],
            "isError": True,
        }


def serve_stdio(
    stdin: Optional[TextIO] = None,
    stdout: Optional[TextIO] = None,
) -> int:
    """Serve the MCP protocol over stdio until the input is closed."""
    source = stdin if stdin is not None else sys.stdin
    sink = stdout if stdout is not None else sys.stdout
    server = MCPServer()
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
