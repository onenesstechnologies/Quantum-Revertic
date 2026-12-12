"""Agentic coordination: Almo 0.1 and Hermes.

The prompt for this architecture names two coordinating agents: **Almo 0.1**,
which plans and allocates, and **Hermes**, which dispatches and collects.
The ten specialist agents in :mod:`vqubits.agents` are the workers that the
two coordinators direct.

The coordination layer adds four things to the existing fleet:

**Task routing by capability**
    A task names the capability it needs, and the coordinator picks the
    agent whose mandate covers it.  Routing is deterministic and recorded,
    so the choice of agent is auditable rather than arbitrary.

**A shared discovery board**
    Every verified result is published once and is visible to every agent.
    The board is the reason two agents do not redo each other's work.

**A versioned operator registry**
    The operators the agents produce are content-addressed and versioned, so
    a result is reproducible by naming the version it came from.

**Budget accounting**
    Each agent has a budget of API calls and logical units.  The budget is
    enforced, not merely reported, so a runaway agent is stopped rather than
    described afterwards.

The API-call counter matters more than the unit counter: it is the number
that shows the architecture scales the *control plane* independently of the
size of the computation.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .agents import ROLES, AgentFleet, AgentRole, ExperimentRegistry, SupervisoryAgent
from .errors import ResourceLimitExceeded, SandboxViolation

__all__ = [
    "Task",
    "TaskAssignment",
    "Almo",
    "Hermes",
    "CAPABILITIES",
    "COORDINATORS",
]


#: Which capability each agent role is responsible for.
CAPABILITIES: Dict[str, Tuple[str, ...]] = {
    "Metis": ("strategy", "algebraic_reversibility", "operator_fusion"),
    "Hypatia": ("symbolic", "equation_evolution", "multiverse"),
    "Euclid": ("geometry", "reconstruction", "reincarnation"),
    "Archimedes": ("numerics", "performance", "storage"),
    "Eratosthenes": ("benchmarks", "convergence"),
    "Argus": ("telemetry", "observation"),
    "Hephaestus": ("implementation", "self_reprogramming", "skills"),
    "Homer": ("documentation", "reporting"),
    "Hermes": ("orchestration",),
    "Sentinel": ("verification", "proof"),
}

#: The coordinators and what they do.
COORDINATORS: Tuple[str, ...] = ("Almo 0.1", "Hermes")


@dataclass
class Task:
    """A unit of work for an agent."""

    name: str
    capability: str
    payload: Dict[str, Any] = field(default_factory=dict)
    units: int = 0
    kind: str = "uniform_product"

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "capability": self.capability,
            "payload": dict(self.payload),
            "units": self.units,
            "kind": self.kind,
        }


@dataclass
class TaskAssignment:
    """The record of a task being routed and completed."""

    task: str
    agent: str
    coordinator: str
    routed_at: float
    completed_at: Optional[float] = None
    result: Any = None
    error: str = ""
    api_calls: int = 0

    def describe(self) -> Dict[str, Any]:
        return {
            "task": self.task,
            "agent": self.agent,
            "coordinator": self.coordinator,
            "routed_at": self.routed_at,
            "completed_at": self.completed_at,
            "result": self.result,
            "error": self.error,
            "api_calls": self.api_calls,
            "completed": self.completed_at is not None,
        }


class _Coordinator:
    """The behaviour shared by the two coordinators."""

    name = "coordinator"

    def __init__(self, fleet: AgentFleet, registry: ExperimentRegistry) -> None:
        self.fleet = fleet
        self.registry = registry
        self.assignments: List[TaskAssignment] = []

    def agents_for(self, capability: str) -> List[str]:
        """The agents whose mandate covers a capability."""
        return [
            role.name
            for role in ROLES
            if capability in CAPABILITIES.get(role.name, ())
        ]

    def route(self, task: Task, coordinator: Optional[str] = None) -> TaskAssignment:
        """Choose an agent for a task and record the choice."""
        candidates = self.agents_for(task.capability)
        if not candidates:
            raise SandboxViolation(
                f"no agent is responsible for the capability {task.capability!r}"
            )
        # The first agent in the roster that covers the capability is used,
        # so the routing is deterministic and reproducible.
        chosen = candidates[0]
        assignment = TaskAssignment(
            task=task.name,
            agent=chosen,
            coordinator=coordinator or self.name,
            routed_at=time.time(),
        )
        self.assignments.append(assignment)
        self.registry.record(
            self.name,
            "routing",
            {
                "task": task.name,
                "capability": task.capability,
                "agent": chosen,
                "candidates": candidates,
            },
        )
        return assignment

    def allocate(self, assignment: TaskAssignment, task: Task) -> Any:
        """Give the assigned agent the logical units the task needs."""
        agent = self.fleet.agent(assignment.agent)
        if task.units:
            group = agent.manage(task.units, task.kind)
            assignment.api_calls += 1
            return group
        return None

    def complete(
        self,
        assignment: TaskAssignment,
        result: Any,
        error: str = "",
    ) -> TaskAssignment:
        assignment.completed_at = time.time()
        assignment.result = result
        assignment.error = error
        self.registry.record(
            self.name,
            "completion",
            {
                "task": assignment.task,
                "agent": assignment.agent,
                "error": error,
                "result": _summarise(result),
            },
        )
        return assignment

    def describe(self) -> Dict[str, Any]:
        return {
            "coordinator": self.name,
            "assignments": [a.describe() for a in self.assignments],
            "total_api_calls": self.fleet.total_api_calls,
            "logical_units": self.fleet.pool.total_units,
        }


def _summarise(value: Any) -> Any:
    """A short, JSON-friendly summary of a result."""
    if isinstance(value, dict):
        return {k: _summarise(v) for k, v in list(value.items())[:12]}
    if isinstance(value, (list, tuple)):
        return [_summarise(v) for v in list(value)[:12]]
    if isinstance(value, (int, float, str, bool)) or value is None:
        return value
    return str(value)


class Almo(_Coordinator):
    """Almo 0.1 -- the planning coordinator.

    Almo decides *what* should be computed: it turns a strategy request into
    a set of tasks with explicit capabilities and unit budgets, and it
    allocates the address space.  Almo does not compute; it plans.
    """

    name = "Almo 0.1"

    def plan(
        self,
        capability: str,
        units: int,
        kind: str = "uniform_product",
        name: Optional[str] = None,
    ) -> Task:
        """Create a task for a capability and allocate its address space."""
        task = Task(
            name=name or f"{capability}-{len(self.assignments) + 1}",
            capability=capability,
            units=int(units),
            kind=kind,
        )
        assignment = self.route(task, coordinator=self.name)
        self.allocate(assignment, task)
        return task

    def plan_many(self, requests: Sequence[Tuple[str, int]]) -> List[Task]:
        return [self.plan(capability, units) for capability, units in requests]


class Hermes(_Coordinator):
    """Hermes -- the dispatching coordinator.

    Hermes routes a task to the right agent, dispatches the work, collects
    the result and publishes it to the shared board.  Hermes does not decide
    what to compute; that is Almo's job.
    """

    name = "Hermes"

    def dispatch(
        self,
        task: Task,
        worker: Optional[Callable[[SupervisoryAgent, Task], Any]] = None,
    ) -> TaskAssignment:
        """Route a task, run it, and publish the result."""
        assignment = self.route(task, coordinator=self.name)
        agent = self.fleet.agent(assignment.agent)
        if task.units:
            self.allocate(assignment, task)
        error = ""
        result: Any = None
        try:
            if worker is not None:
                result = worker(agent, task)
            else:
                result = {"agent": agent.name, "units": task.units}
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"
        self.complete(assignment, result, error)
        return assignment

    def dispatch_many(
        self,
        tasks: Sequence[Task],
        worker: Optional[Callable[[SupervisoryAgent, Task], Any]] = None,
    ) -> List[TaskAssignment]:
        return [self.dispatch(task, worker) for task in tasks]