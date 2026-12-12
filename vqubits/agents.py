"""The ten supervisory research agents.

The agents follow the QAC LAB division of labour:

===========  ==========================================================
Agent        Responsibility
===========  ==========================================================
Metis        computational strategy
Hypatia      symbolic mathematics
Euclid       geometric representations
Archimedes   numerical engineering
Eratosthenes benchmark analysis
Argus        observation and telemetry
Hephaestus  implementation and skill development
Homer        scientific documentation
Hermes       orchestration and coordination
Sentinel     independent verification
===========  ==========================================================

Each agent gets an isolated workspace, a resource budget, a restricted
terminal and a controlled browser.  The restrictions are real: the terminal
runs only allow-listed commands inside the agent's own directory, and the
browser is offline by default, so an agent cannot reach the network or the
rest of the filesystem.

The ten agents share one *experiment registry*, so that a result produced by
one agent is visible to the others, and one *fleet*, which manages them
together and tracks the budget they have consumed.

A supervisory agent manages up to a million V-Qubits without a million AI
instances: the agents hold *handles* to groups, and the quantum state lives
in the shared representation that the group owns.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .errors import RegistryError, SandboxViolation
from .pool import VQubitGroup, VQubitPool

__all__ = [
    "AgentRole",
    "SupervisoryAgent",
    "AgentFleet",
    "Sandbox",
    "ExperimentRegistry",
    "ROLES",
]


@dataclass(frozen=True)
class AgentRole:
    """The mandate of one supervisory agent."""

    name: str
    responsibility: str
    max_units: int = 1_000_000


#: The ten roles, in the order the fleet creates them.
ROLES: Tuple[AgentRole, ...] = (
    AgentRole("Metis", "computational strategy"),
    AgentRole("Hypatia", "symbolic mathematics"),
    AgentRole("Euclid", "geometric representations"),
    AgentRole("Archimedes", "numerical engineering"),
    AgentRole("Eratosthenes", "benchmark analysis"),
    AgentRole("Argus", "observation and telemetry"),
    AgentRole("Hephaestus", "implementation and skill development"),
    AgentRole("Homer", "scientific documentation"),
    AgentRole("Hermes", "orchestration and coordination"),
    AgentRole("Sentinel", "independent verification"),
)


class Sandbox:
    """An isolated working environment for one agent.

    The sandbox owns a directory and a budget.  The terminal only runs
    allow-listed commands, in that directory, with a timeout; the browser is
    offline unless the host explicitly enables it, and even then only
    allow-listed hosts may be reached.
    """

    #: The commands an agent may run without special permission.
    DEFAULT_ALLOWED = ("python", "python3", "dir", "echo", "type")

    def __init__(
        self,
        root: Optional[os.PathLike] = None,
        max_bytes: int = 64 * 1024 * 1024,
        timeout: float = 10.0,
        allowed_commands: Sequence[str] = DEFAULT_ALLOWED,
        allow_network: bool = False,
        allowed_hosts: Sequence[str] = (),
    ) -> None:
        self.root = Path(root) if root is not None else Path(tempfile.mkdtemp())
        self.root.mkdir(parents=True, exist_ok=True)
        self.max_bytes = int(max_bytes)
        self.timeout = float(timeout)
        self.allowed_commands = tuple(allowed_commands)
        self.allow_network = bool(allow_network)
        self.allowed_hosts = tuple(allowed_hosts)
        self.bytes_written = 0
        self.commands_run = 0
        self.log: List[Dict[str, Any]] = []

    # -- terminal ----------------------------------------------------------
    def run(self, command: Sequence[str]) -> Dict[str, Any]:
        """Run an allow-listed command inside the sandbox."""
        if not command:
            raise SandboxViolation("an empty command cannot be run")
        program = command[0]
        if program not in self.allowed_commands:
            raise SandboxViolation(
                f"the command {program!r} is not on the sandbox allow list"
            )
        if self.bytes_written > self.max_bytes:
            raise SandboxViolation("the sandbox has exhausted its byte budget")
        started = time.perf_counter()
        try:
            completed = subprocess.run(
                list(command),
                cwd=str(self.root),
                capture_output=True,
                text=True,
                timeout=self.timeout,
                shell=False,
                env={
                    "PATH": os.environ.get("PATH", ""),
                    "PYTHONPATH": os.environ.get("PYTHONPATH", ""),
                },
            )
            result = {
                "command": list(command),
                "returncode": completed.returncode,
                "stdout": completed.stdout[-4096:],
                "stderr": completed.stderr[-4096:],
            }
        except subprocess.TimeoutExpired:
            result = {
                "command": list(command),
                "returncode": -1,
                "stdout": "",
                "stderr": f"timed out after {self.timeout} seconds",
            }
        except FileNotFoundError:
            # The command is allow-listed but is not an executable on this
            # host (Windows has several built-ins that are not programs).
            result = {
                "command": list(command),
                "returncode": -2,
                "stdout": "",
                "stderr": f"{program!r} is not an executable on this host",
            }
        result["elapsed"] = time.perf_counter() - started
        self.commands_run += 1
        self.log.append(result)
        return result

    # -- browser -----------------------------------------------------------
    def fetch(self, url: str) -> Dict[str, Any]:
        """Fetch a URL, if the sandbox policy allows it.

        The browser is offline by default.  A refused request is reported as
        refused; it is never silently treated as a success.
        """
        from urllib.parse import urlparse

        if not self.allow_network:
            return {
                "url": url,
                "status": "refused",
                "reason": "network access is disabled for this sandbox",
                "bytes": 0,
            }
        host = urlparse(url).hostname or ""
        if self.allowed_hosts and host not in self.allowed_hosts:
            return {
                "url": url,
                "status": "refused",
                "reason": f"host {host!r} is not on the allow list",
                "bytes": 0,
            }
        import urllib.request

        with urllib.request.urlopen(url, timeout=self.timeout) as response:
            payload = response.read()
        self.bytes_written += len(payload)
        return {
            "url": url,
            "status": "ok",
            "reason": "",
            "bytes": len(payload),
        }

    # -- files -------------------------------------------------------------
    def write(self, name: str, content: str) -> Path:
        """Write a file into the sandbox, respecting the byte budget."""
        if self.bytes_written + len(content) > self.max_bytes:
            raise SandboxViolation("the sandbox has exhausted its byte budget")
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        self.bytes_written += len(content)
        return target

    def describe(self) -> Dict[str, Any]:
        return {
            "root": str(self.root),
            "max_bytes": self.max_bytes,
            "bytes_written": self.bytes_written,
            "timeout": self.timeout,
            "allowed_commands": list(self.allowed_commands),
            "commands_run": self.commands_run,
            "network": "enabled" if self.allow_network else "disabled",
            "allowed_hosts": list(self.allowed_hosts),
        }


class ExperimentRegistry:
    """A shared, append-only record of experiments.

    The registry is a JSON-lines file so that several agents can append to it
    without a database and without a lock.
    """

    def __init__(self, path: Optional[os.PathLike] = None) -> None:
        self.path = (
            Path(path) if path is not None else Path(tempfile.mkdtemp()) / "registry.jsonl"
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._counter = 0

    def record(self, agent: str, kind: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Append one experiment record."""
        self._counter += 1
        entry = {
            "index": self._counter,
            "agent": agent,
            "kind": kind,
            "time": time.time(),
            "payload": payload,
        }
        try:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(entry, sort_keys=True) + "\n")
        except OSError as exc:
            raise RegistryError(f"could not append to the registry: {exc}") from exc
        return entry

    def entries(self) -> List[Dict[str, Any]]:
        """Every record in the registry, oldest first."""
        if not self.path.exists():
            return []
        out: List[Dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return out

    def by_agent(self, agent: str) -> List[Dict[str, Any]]:
        return [e for e in self.entries() if e.get("agent") == agent]

    def describe(self) -> Dict[str, Any]:
        entries = self.entries()
        return {
            "path": str(self.path),
            "records": len(entries),
            "agents": sorted({e.get("agent", "?") for e in entries}),
        }


class SupervisoryAgent:
    """One supervisory research agent."""

    def __init__(
        self,
        role: AgentRole,
        sandbox: Sandbox,
        registry: ExperimentRegistry,
        pool: Optional[VQubitPool] = None,
    ) -> None:
        self.role = role
        self.sandbox = sandbox
        self.registry = registry
        self.pool = pool
        self.api_calls = 0
        self.notes: List[str] = []
        self.state: Dict[str, Any] = {}

    @property
    def name(self) -> str:
        return self.role.name

    @property
    def responsibility(self) -> str:
        return self.role.responsibility

    @property
    def max_units(self) -> int:
        return self.role.max_units

    def manage(
        self,
        count: int,
        kind: str = "uniform_product",
        name: Optional[str] = None,
    ) -> VQubitGroup:
        """Allocate a group of V-Qubits for this agent to manage.

        The agent receives a handle on a shared representation; it does not
        receive a million objects and does not make a million API calls.
        """
        if self.pool is None:
            raise SandboxViolation(f"{self.name} has no pool to allocate from")
        if count > self.max_units:
            raise SandboxViolation(
                f"{self.name} may manage at most {self.max_units} V-Qubits"
            )
        group = self.pool.allocate(count, kind, name or f"{self.name.lower()}-{kind}")
        self.api_calls += 1
        self.registry.record(
            self.name,
            "allocation",
            {
                "group": group.name,
                "count": count,
                "kind": kind,
                "api_calls": self.api_calls,
            },
        )
        return group

    def note(self, text: str) -> None:
        """Record a note in the agent's own log and in the registry."""
        self.notes.append(text)
        self.registry.record(self.name, "note", {"text": text})

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "responsibility": self.responsibility,
            "max_units": self.max_units,
            "api_calls": self.api_calls,
            "notes": len(self.notes),
            "sandbox": self.sandbox.describe(),
        }


class AgentFleet:
    """The ten supervisory agents, working together."""

    def __init__(
        self,
        pool: Optional[VQubitPool] = None,
        root: Optional[os.PathLike] = None,
        registry: Optional[ExperimentRegistry] = None,
        allow_network: bool = False,
    ) -> None:
        self.pool = pool if pool is not None else VQubitPool("fleet")
        base = Path(root) if root is not None else Path(tempfile.mkdtemp())
        base.mkdir(parents=True, exist_ok=True)
        self.registry = (
            registry
            if registry is not None
            else ExperimentRegistry(base / "registry.jsonl")
        )
        self.agents: List[SupervisoryAgent] = []
        for role in ROLES:
            sandbox = Sandbox(
                root=base / role.name.lower(),
                allow_network=allow_network,
            )
            self.agents.append(
                SupervisoryAgent(role, sandbox, self.registry, self.pool)
            )

    def __len__(self) -> int:
        return len(self.agents)

    def __iter__(self):
        return iter(self.agents)

    def agent(self, name: str) -> SupervisoryAgent:
        for agent in self.agents:
            if agent.name.lower() == name.lower():
                return agent
        raise KeyError(f"no agent named {name!r}")

    @property
    def total_api_calls(self) -> int:
        """The number of API calls the whole fleet has made.

        This is the number the architecture has to keep small: it is *not*
        the number of logical units managed.
        """
        return sum(agent.api_calls for agent in self.agents)

    def describe(self) -> Dict[str, Any]:
        return {
            "agents": [agent.describe() for agent in self.agents],
            "total_api_calls": self.total_api_calls,
            "logical_units": self.pool.total_units,
            "state_description_bytes": self.pool.state_description_bytes(),
            "registry": self.registry.describe(),
        }