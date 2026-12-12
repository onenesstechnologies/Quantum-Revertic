"""The tool catalogue for the Quantum Revertic MCP server.

Every tool is a small, documented function with a JSON schema.  The tools
are grouped by the part of the architecture they expose:

======================  ==========================================
Group                   What it covers
======================  ==========================================
``register``            the V-Qubit address space
``gate``                gates, measurement, rollback, arithmetic
``symbolic``            the symbolic algebra
``algebra``             reversibility and information loss
``reconstruct``         recovery of incomplete objects
``fusion``              fusion, separation and the provenance ledger
``operator``            the versioned operator registry
``proof``               the discovery and proof engine
``evolution``           the seven-gate self-programming pipeline
``microprogram``        per-V-Qubit micro-programs
``agent``               the ten supervisory agents and the coordinators
``storage``             the SSD-backed storage manager
``ssd``                 device detection and verification
``bench``               the progressive benchmarks
``lab``                 the mathematical research laboratory
``rust``                the compiled kernel
``language``            the Quantum Revertic language
``interop``             Cirq and SymPy interoperability
``server``              the server's own health and accounting
======================  ==========================================

Every handler returns a JSON-friendly dictionary.  A handler that fails
raises, and the server turns the failure into a structured error rather
than a stack trace on the wire.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import symbolic as sym
from .agents import AgentFleet
from .algebraic import (
    analyze_function,
    analyze_matrix,
    information_loss,
    is_reversible,
    reversible_decomposition,
)
from .coordination import CAPABILITIES, Almo, Hermes, Task
from .convergence import converge
from .discovery import ProofEngine
from .engine import VQEngine
from .errors import VQubitError
from .fusion import FusionEngine
from .hermes import HermesFramework
from .laboratory import Laboratory
from .microprogram import MicroProgramRegistry
from .operator_fusion import Operator, OperatorRegistry, fuse_operators
from .pool import VQubitPool
from .reconstruct import (
    reconstruct_by_redundancy,
    reconstruct_from_parity,
    reconstruct_linear,
    reconstruct_state,
    solve_over_gf2,
)
from .reps import REPRESENTATION_KINDS
from .storage import StorageManager

__all__ = ["ToolContext", "build_tool_table", "TOOL_COUNT"]


@dataclass
class ToolContext:
    """The shared state that the tools operate on."""

    pool: VQubitPool = field(default_factory=lambda: VQubitPool("mcp"))
    engine: VQEngine = field(init=False)
    fusion: FusionEngine = field(init=False)
    operators: OperatorRegistry = field(default_factory=OperatorRegistry)
    fleet: AgentFleet = field(init=False)
    hermes: HermesFramework = field(init=False)
    storage: StorageManager = field(init=False)
    programs: MicroProgramRegistry = field(default_factory=MicroProgramRegistry)
    proofs: ProofEngine = field(default_factory=ProofEngine)
    calls: int = 0

    def __post_init__(self) -> None:
        self.engine = VQEngine(self.pool, seed=17)
        self.fusion = FusionEngine(self.pool)
        self.fleet = AgentFleet(pool=self.pool)
        self.hermes = HermesFramework()
        self.storage = StorageManager()

    def note_call(self) -> int:
        self.calls += 1
        return self.calls

    def describe(self) -> Dict[str, Any]:
        return {
            "pool": self.pool.describe(),
            "engine": self.engine.stats(),
            "operators": self.operators.names(),
            "agents": [agent.name for agent in self.fleet],
            "hermes": self.hermes.brief(),
            "calls": self.calls,
        }


def _schema(
    properties: Optional[Dict[str, Any]] = None,
    required: Optional[Sequence[str]] = None,
) -> Dict[str, Any]:
    return {
        "type": "object",
        "properties": properties or {},
        "required": list(required or []),
        "additionalProperties": False,
    }


def _int(arguments: Dict[str, Any], name: str, default: int) -> int:
    value = arguments.get(name, default)
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _str(arguments: Dict[str, Any], name: str, default: str = "") -> str:
    value = arguments.get(name, default)
    return default if value is None else str(value)


def _float(arguments: Dict[str, Any], name: str, default: float) -> float:
    value = arguments.get(name, default)
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def build_tool_table(context: ToolContext) -> List[Dict[str, Any]]:
    """Build the whole tool table.

    The table is built from a list of descriptions rather than a set of
    decorators, so that the tool list can be inspected, counted and
    documented without running the server.
    """
    tools: List[Dict[str, Any]] = []

    def tool(
        name: str,
        group: str,
        description: str,
        properties: Optional[Dict[str, Any]] = None,
        required: Optional[Sequence[str]] = None,
    ) -> Callable[[Callable[..., Dict[str, Any]]], Callable[..., Dict[str, Any]]]:
        def decorate(handler: Callable[..., Dict[str, Any]]):
            tools.append(
                {
                    "name": name,
                    "group": group,
                    "description": description,
                    "inputSchema": _schema(properties, required),
                    "handler": handler,
                }
            )
            return handler

        return decorate

    # -- registers ---------------------------------------------------------
    @tool(
        "vqubit_allocate",
        "register",
        "Allocate logical V-Qubits backed by one shared representation. "
        "Returns the logical-unit count and the size of the state "
        "description, which are different numbers.",
        {
            "count": {"type": "integer", "minimum": 1},
            "kind": {"type": "string", "enum": list(REPRESENTATION_KINDS)},
            "name": {"type": "string"},
        },
        ["count"],
    )
    def vqubit_allocate(arguments: Dict[str, Any]) -> Dict[str, Any]:
        count = _int(arguments, "count", 1)
        kind = _str(arguments, "kind", "uniform_product")
        group = context.pool.allocate(count, kind, _str(arguments, "name", "") or None)
        return {
            "group": group.name,
            "count": count,
            "kind": kind,
            # The old payload reported the pool-wide counters under names that
            # read like this group's (defect D31): ``count: 4`` beside
            # ``logical_units: 76`` invited the reading that the allocation
            # had 76 units.  Both numbers are reported, and each is labelled
            # with the scope it belongs to.
            "group_logical_units": group.length,
            "group_state_description_bytes": group.representation.memory_bytes(),
            "logical_units": context.pool.total_units,
            "state_description_bytes": context.pool.state_description_bytes(),
            "counter_scope": {
                "group_logical_units": "this allocation",
                "group_state_description_bytes": "this allocation",
                "logical_units": "every group in this session's pool",
                "state_description_bytes": "every group in this session's pool",
            },
        }

    @tool(
        "vqubit_describe",
        "register",
        "Describe the pool, the engine counters and the tool context.",
    )
    def vqubit_describe(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.describe()

    @tool(
        "vqubit_list_groups",
        "register",
        "List every group in the pool with its representation and size.",
    )
    def vqubit_list_groups(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "groups": [group.describe() for group in context.pool.groups],
            "total_units": context.pool.total_units,
        }

    @tool(
        "vqubit_group_of",
        "register",
        "Find the group that holds a given logical address.",
        {"index": {"type": "integer", "minimum": 0}},
        ["index"],
    )
    def vqubit_group_of(arguments: Dict[str, Any]) -> Dict[str, Any]:
        index = _int(arguments, "index", 0)
        group = context.pool.group_of(index)
        return {"group": group.describe(), "slot": context.pool.slot_of(index)}

    @tool(
        "vqubit_address",
        "register",
        "Resolve a group name and a slot into a global logical address.",
        {"group": {"type": "string"}, "slot": {"type": "integer", "minimum": 0}},
        ["group", "slot"],
    )
    def vqubit_address(arguments: Dict[str, Any]) -> Dict[str, Any]:
        name = _str(arguments, "group")
        slot = _int(arguments, "slot", 0)
        for group in context.pool.groups:
            if group.name == name:
                return {"address": group.start + slot, "group": name, "slot": slot}
        raise VQubitError(f"no group named {name!r}")

    @tool(
        "vqubit_pool_stats",
        "register",
        "The pool's accounting: logical units, groups and description bytes.",
    )
    def vqubit_pool_stats(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "name": context.pool.name,
            "logical_units": context.pool.total_units,
            "group_count": context.pool.group_count,
            "state_description_bytes": context.pool.state_description_bytes(),
            "bytes_per_logical_unit": (
                context.pool.state_description_bytes() / context.pool.total_units
                if context.pool.total_units
                else 0.0
            ),
        }

    @tool(
        "vqubit_state_bytes",
        "register",
        "The size of the mathematical description of the pool's states.",
    )
    def vqubit_state_bytes(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "state_description_bytes": context.pool.state_description_bytes(),
            "logical_units": context.pool.total_units,
        }

    @tool(
        "vqubit_reincarnate",
        "register",
        "Migrate a group to another representation, preserving its "
        "identity and proving that the mathematics did not change.",
        {
            "group": {"type": "string"},
            "target": {"type": "string"},
        },
        ["group", "target"],
    )
    def vqubit_reincarnate(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .reincarnation import reincarnate

        name = _str(arguments, "group")
        target = _str(arguments, "target")
        history: List[Dict[str, Any]] = []
        for group in context.pool.groups:
            if group.name == name:
                _, record = reincarnate(group, target, history)
                return record.describe()
        raise VQubitError(f"no group named {name!r}")

    @tool(
        "vqubit_migrations",
        "register",
        "The representation migrations the engine can perform.",
    )
    def vqubit_migrations(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .reincarnation import supported_migrations

        return {"migrations": supported_migrations()}

    # -- gates and reversible execution ------------------------------------
    def _group_target(text: str) -> Any:
        """The group named by ``text``, for a whole-register gate (D17)."""
        matches = [g for g in context.pool.groups if g.name == text]
        if not matches:
            names = sorted({g.name for g in context.pool.groups})
            raise ValueError(
                f"no group named {text!r}; the pool holds {names[:12]}"
                + (" and others" if len(names) > 12 else "")
            )
        if len(matches) > 1:
            raise ValueError(
                f"the name {text!r} is shared by {len(matches)} groups; use "
                'targets: "range(a,b)" with an explicit address instead'
            )
        return matches[0]

    def _expand_targets(arguments: Dict[str, Any]) -> Any:
        """Read ``targets`` in every form the grammar allows (defect D17).

        Returns either a list of addresses or ``("whole", group)``.  The
        schema used to accept only a list of integers, so a whole-register
        gate on a million-unit family had no expressible form at all.

        When a ``group`` is named, the group is resolved first -- an unknown
        name is an error, never a silent fall-through to a global address --
        and integer targets are then read as *slots inside that group*,
        which is what "apply this to unit 3 of group g" can only mean.
        """
        raw = arguments.get("targets")
        named = str(arguments.get("group") or "").strip()
        group = _group_target(named) if named else None

        def _slots(values: List[int]) -> List[int]:
            if group is None:
                return [int(value) for value in values]
            resolved: List[int] = []
            for slot in values:
                slot = int(slot)
                if not 0 <= slot < group.length:
                    raise ValueError(
                        f"the slot {slot} is outside the group {group.name!r}, "
                        f"which holds {group.length} units; when a group is "
                        "named, integer targets are group-local slots"
                    )
                resolved.append(group.start + slot)
            return resolved

        if isinstance(raw, str):
            text = raw.strip()
            lowered = text.lower().replace(" ", "")
            if lowered == "all":
                if group is not None:
                    return ("whole", group)
                groups = context.pool.groups
                if len(groups) == 1:
                    return ("whole", groups[0])
                raise ValueError(
                    '"all" needs a group when the pool holds more than '
                    f'one group ({len(groups)} are allocated); pass '
                    'group: <name>'
                )
            if lowered.startswith("range(") and lowered.endswith(")"):
                body = lowered[len("range("):-1]
                parts = [p for p in body.split(",") if p]
                if len(parts) != 2:
                    raise ValueError(
                        'range targets are written "range(a,b)" with two '
                        f"addresses, got {text!r}"
                    )
                start, stop = int(parts[0]), int(parts[1])
                if stop <= start:
                    raise ValueError(
                        f"the range {text!r} is empty; b must exceed a"
                    )
                return _slots(list(range(start, stop)))
            raise ValueError(
                f'the targets string {text!r} is not understood; use "all" '
                'or "range(a,b)" or a list of addresses'
            )
        if isinstance(raw, list):
            return _slots([int(t) for t in raw])
        raise ValueError(
            "targets must be a list of addresses, \"all\" or \"range(a,b)\""
        )

    @tool(
        "vqubit_apply_gate",
        "gate",
        "Apply a named gate to one or more logical units.  Every gate has "
        "an automatic inverse, so the operation can be rolled back.",
        {
            "gate": {"type": "string"},
            "targets": {
                "description": (
                    "a list of addresses, the string \"all\" with a group, "
                    "or the string \"range(a,b)\""
                )
            },
            "group": {"type": "string"},
            "params": {"type": "array", "items": {"type": "number"}},
        },
        ["gate", "targets"],
    )
    def vqubit_apply_gate(arguments: Dict[str, Any]) -> Dict[str, Any]:
        gate = _str(arguments, "gate")
        params = [float(p) for p in arguments.get("params", [])]
        targets = _expand_targets(arguments)
        if isinstance(targets, tuple) and targets and targets[0] == "whole":
            group = targets[1]
            width = context.engine.apply_whole(gate, group, params)
            return {
                "gate": gate,
                "targets": "all",
                "group": group.name,
                "gate_width_ops": width,
                "engine": context.engine.stats(),
            }
        qubits = [context.pool.qubit(t) for t in targets]
        # A one-target gate applied to several addresses is one gate per
        # address; a two- or three-target gate is one gate over all of them.
        # Without the distinction, "h on range(1,3)" reached the backend as a
        # two-target Hadamard and was refused (D17 follow-on).
        from .engine import _GATE_ARITY

        arity = _GATE_ARITY.get(gate, len(targets) or 1)
        if arity == 1 and len(qubits) > 1:
            for qubit in qubits:
                context.engine.apply(gate, [qubit], params)
        else:
            if len(qubits) != arity:
                raise ValueError(
                    f"the {gate} gate addresses {arity} units, but "
                    f"{len(qubits)} were given"
                )
            context.engine.apply(gate, qubits, params)
        return {
            "gate": gate,
            "targets": targets,
            "gate_width_ops": len(targets),
            "engine": context.engine.stats(),
        }

    @tool(
        "vqubit_measure",
        "gate",
        "Measure one logical unit in the Z basis.  The result includes the "
        "engine counters so the caller can see the work that was done.",
        {"index": {"type": "integer", "minimum": 0}},
        ["index"],
    )
    def vqubit_measure(arguments: Dict[str, Any]) -> Dict[str, Any]:
        index = _int(arguments, "index", 0)
        bit = context.engine.measure(context.pool.qubit(index))
        return {"index": index, "bit": bit, "engine": context.engine.stats()}

    @tool(
        "vqubit_sample",
        "gate",
        "Sample bit strings from the state without disturbing it.",
        {
            "targets": {"type": "array", "items": {"type": "integer"}},
            "shots": {"type": "integer", "minimum": 1},
        },
        ["targets"],
    )
    def vqubit_sample(arguments: Dict[str, Any]) -> Dict[str, Any]:
        targets = [int(t) for t in arguments.get("targets", [])]
        shots = _int(arguments, "shots", 16)
        qubits = [context.pool.qubit(t) for t in targets]
        samples = context.engine.sample(qubits, shots)
        return {
            "targets": targets,
            "shots": shots,
            "samples": samples.tolist(),
            "distinct": len({tuple(row) for row in samples.tolist()}),
        }

    @tool(
        "vqubit_checkpoint",
        "gate",
        "Take a checkpoint in the journal and return its marker.",
    )
    def vqubit_checkpoint(arguments: Dict[str, Any]) -> Dict[str, Any]:
        marker = context.engine.checkpoint()
        return {
            "marker": marker,
            "journal_length": len(context.engine.trail),
            "note": (
                "a marker is a journal position, not a private handle; take "
                "a fresh one for each reversal you intend to measure"
            ),
        }

    @tool(
        "vqubit_rollback",
        "gate",
        "Undo every operation recorded after a checkpoint.  A rolled-back "
        "measurement redraws the same random branch.",
        {"marker": {"type": "integer", "minimum": 0}},
        ["marker"],
    )
    def vqubit_rollback(arguments: Dict[str, Any]) -> Dict[str, Any]:
        marker = _int(arguments, "marker", 0)
        undone = context.engine.rollback(marker)
        report = dict(context.engine.last_rollback)
        report["undone"] = undone
        report["reversed"] = bool(undone)
        report["engine"] = context.engine.stats()
        return report

    @tool(
        "vqubit_pool_reset",
        "pool",
        "Free every allocated unit and return the counters that were freed.  "
        "The session quota is a ceiling on allocated units, so a run that "
        "filled the pool must release it before the next run can allocate.",
    )
    def vqubit_pool_reset(arguments: Dict[str, Any]) -> Dict[str, Any]:
        released = context.pool.reset()
        return {
            "released": released,
            "pool": context.pool.describe(),
            "engine": context.engine.stats(),
        }

    @tool(
        "vqubit_uncompute",
        "gate",
        "Uncompute the work done since a checkpoint: the same operation as "
        "rollback, under the name the architecture uses.",
        {"marker": {"type": "integer", "minimum": 0}},
        ["marker"],
    )
    def vqubit_uncompute(arguments: Dict[str, Any]) -> Dict[str, Any]:
        marker = _int(arguments, "marker", 0)
        undone = context.engine.uncompute(marker)
        return {"uncomputed": undone, "engine": context.engine.stats()}

    @tool(
        "vqubit_stats",
        "gate",
        "The engine counters, which separate logical units from work done.",
    )
    def vqubit_stats(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.engine.stats()

    @tool(
        "vqubit_probability_of_one",
        "gate",
        "The probability that a logical unit measures one.  The answer is "
        "a triple: an exact amplitude when the backend can compute one, a "
        "sampled frequency when it cannot, and the method that produced "
        "whichever is present.",
        {"index": {"type": "integer", "minimum": 0}},
        ["index"],
    )
    def vqubit_probability_of_one(arguments: Dict[str, Any]) -> Dict[str, Any]:
        index = _int(arguments, "index", 0)
        detail = context.engine.probability_detail(context.pool.qubit(index))
        out = {"index": index, "probability_of_one": detail.get("exact")}
        out.update(detail)
        return out

    @tool(
        "vqubit_teleport",
        "gate",
        "Teleport a state through an entangled pair and verify that it "
        "arrived.  The classical bits and the correction are returned.",
        {
            "sender": {"type": "integer", "minimum": 0},
            "receiver": {"type": "integer", "minimum": 0},
            "ancilla": {"type": "integer", "minimum": 0},
        },
        ["sender", "receiver", "ancilla"],
    )
    def vqubit_teleport(arguments: Dict[str, Any]) -> Dict[str, Any]:
        sender = _int(arguments, "sender", 0)
        receiver = _int(arguments, "receiver", 1)
        ancilla = _int(arguments, "ancilla", 2)
        outcome = context.engine.teleport(
            context.pool.qubit(sender),
            context.pool.qubit(receiver),
            context.pool.qubit(ancilla),
        )
        return {
            "measured_bits": list(outcome.measured_bits),
            "correction": outcome.correction,
            "receiver_bit": outcome.receiver_bit,
            "expected_bit": outcome.expected_bit,
            # The engine computed the overlap between the state that was sent
            # and the state that arrived, and the payload used to drop it
            # (defect D30); a teleport that reports only bits cannot tell a
            # state transfer from a lucky coin flip.
            "fidelity": outcome.fidelity,
            "verified": bool(outcome.fidelity >= 1.0 - 1e-9),
            "success": outcome.success,
        }

    @tool(
        "vqubit_migrate_state",
        "gate",
        "Copy a mathematical description between two registers.  This is a "
        "classical migration, not quantum teleportation, and it is recorded "
        "as such.",
        {"source": {"type": "string"}, "target": {"type": "string"}},
        ["source", "target"],
    )
    def vqubit_migrate_state(arguments: Dict[str, Any]) -> Dict[str, Any]:
        from .teleport import classical_migration

        groups = {group.name: group for group in context.pool.groups}
        source = groups[_str(arguments, "source")]
        target = groups[_str(arguments, "target")]
        record = classical_migration(source, target)
        return record.describe()

    @tool(
        "vqubit_add_into",
        "gate",
        "Add one register into another reversibly, leaving the carry "
        "ancillas clean so that the addition can be uncomputed.",
        {
            "target": {"type": "array", "items": {"type": "integer"}},
            "source": {"type": "array", "items": {"type": "integer"}},
            "ancillas": {"type": "array", "items": {"type": "integer"}},
            "carry_out": {"type": "integer"},
        },
        ["target", "source", "ancillas"],
    )
    def vqubit_add_into(arguments: Dict[str, Any]) -> Dict[str, Any]:
        target = [context.pool.qubit(t) for t in arguments.get("target", [])]
        source = [context.pool.qubit(t) for t in arguments.get("source", [])]
        ancillas = [context.pool.qubit(t) for t in arguments.get("ancillas", [])]
        carry = arguments.get("carry_out")
        context.engine.add_into(
            target, source, ancillas, context.pool.qubit(int(carry)) if carry is not None else None
        )
        return {"engine": context.engine.stats()}

    @tool(
        "vqubit_mod_mul",
        "gate",
        "Multiply a register by a constant modulo a modulus, reversibly "
        "(upgrade U10).  x -> multiplier*x mod modulus is a bijection on the "
        "residues when the multiplier is invertible, so the operation has an "
        "exact inverse and the journal can undo it.  register[0] is the least "
        "significant bit.  Every unit must stay in a computational basis "
        "state, or the group must be dense.",
        {
            "targets": {"type": "array", "items": {"type": "integer", "minimum": 0}},
            "multiplier": {"type": "integer", "minimum": 1},
            "modulus": {"type": "integer", "minimum": 2},
        },
        ["targets", "multiplier", "modulus"],
    )
    def vqubit_mod_mul(arguments: Dict[str, Any]) -> Dict[str, Any]:
        raw = arguments.get("targets")
        if not isinstance(raw, list):
            raise VQubitError(
                "targets must be a list of integer addresses, least significant "
                "bit first"
            )
        register = [context.pool.qubit(int(target)) for target in raw]
        multiplier = int(arguments.get("multiplier", 1))
        modulus = int(arguments.get("modulus", 2))
        width = context.engine.mod_mul(register, multiplier, modulus)
        return {
            "register": [int(target) for target in raw],
            "width": width,
            "multiplier": multiplier,
            "modulus": modulus,
            "inverse_multiplier": pow(multiplier, -1, modulus),
            "engine": context.engine.stats(),
        }

    @tool(
        "vqubit_ghz",
        "gate",
        "Build a GHZ state over the requested number of qubits and check "
        "that the qubits share one value.",
        {"count": {"type": "integer", "minimum": 1}},
        ["count"],
    )
    def vqubit_ghz(arguments: Dict[str, Any]) -> Dict[str, Any]:
        count = _int(arguments, "count", 4)
        group = context.pool.allocate(count, "ghz_family", "ghz")
        probes = sorted({0, count // 2, count - 1})
        samples = context.engine.sample(
            [context.pool.qubit(group.start + i) for i in probes], 64
        )
        return {
            "group": group.name,
            "qubits": count,
            "all_equal": bool((samples == samples[:, :1]).all()),
            "state_description_bytes": group.representation.memory_bytes(),
        }

    @tool(
        "vqubit_bell",
        "gate",
        "Build independent Bell pairs and check the within-pair correlation.",
        {"count": {"type": "integer", "minimum": 2}},
        ["count"],
    )
    def vqubit_bell(arguments: Dict[str, Any]) -> Dict[str, Any]:
        count = _int(arguments, "count", 2)
        group = context.pool.allocate(count, "bell_pair_family", "bell")
        samples = context.engine.sample(
            [context.pool.qubit(group.start + i) for i in range(count)], 64
        )
        correlated = True
        for index in range(0, count - 1, 2):
            correlated = correlated and bool(
                (samples[:, index] == samples[:, index + 1]).all()
            )
        return {
            "group": group.name,
            "qubits": count,
            "pairs": count // 2,
            "within_pair_correlation": correlated,
        }

    # The remaining groups live in a second module so that neither file
    # becomes unreadable; the table is assembled in one place.
    from .mcp_tools_extra import extend_table

    extend_table(tool, tools, context)
    return tools