"""Turning an agent's behaviour into executable mathematics.

An agent's program is expressed once and then viewed from several
perspectives:

* the **symbolic** view shows what the program computes, as expressions;
* the **reversible** view gives a forward function and its inverse;
* the **graph** view shows the dependency structure;
* the **V-Qubit instruction** view is what the engine actually executes.

The instrumented trace records each perspective as the program runs, so an
agent can inspect its own behaviour from more than one angle.

None of this is a claim about physical qubits.  The transformation is a
classical compilation step: an agent's intent becomes mathematics, and the
mathematics can then be executed on whatever representation the engine
selects.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

__all__ = ["Instruction", "Program", "ProgramView", "TraceEntry"]

#: The instruction kinds a program may contain.
KINDS = ("allocate", "gate", "measure", "prepare", "expression", "comment")


@dataclass
class Instruction:
    """One step of a program."""

    kind: str
    targets: Tuple[int, ...] = ()
    params: Tuple[float, ...] = ()
    text: str = ""
    symbol: Optional[str] = None

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"unknown instruction kind {self.kind!r}")
        self.targets = tuple(int(t) for t in self.targets)
        self.params = tuple(float(p) for p in self.params)

    def describe(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "targets": list(self.targets),
            "params": list(self.params),
            "text": self.text,
            "symbol": self.symbol,
        }

    def __repr__(self) -> str:
        return f"{self.kind}({list(self.targets)})"


@dataclass
class TraceEntry:
    """One line of an instrumented execution trace."""

    step: int
    perspective: str
    detail: Dict[str, Any]
    elapsed: float

    def describe(self) -> Dict[str, Any]:
        return {
            "step": self.step,
            "perspective": self.perspective,
            "detail": self.detail,
            "elapsed": self.elapsed,
        }


@dataclass
class ProgramView:
    """The same program seen through different lenses."""

    name: str
    symbolic: Dict[str, Any] = field(default_factory=dict)
    graph: Dict[str, Any] = field(default_factory=dict)
    instructions: List[Dict[str, Any]] = field(default_factory=list)
    reversible: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "symbolic": self.symbolic,
            "graph": self.graph,
            "instructions": self.instructions,
            "reversible": self.reversible,
        }


class Program:
    """A sequence of instructions an agent intends to execute."""

    def __init__(self, name: str = "program") -> None:
        self.name = name
        self.instructions: List[Instruction] = []
        self.metadata: Dict[str, Any] = {}

    # -- construction ------------------------------------------------------
    def add(self, instruction: Instruction) -> "Program":
        self.instructions.append(instruction)
        return self

    def gate(self, name: str, *targets: int, **params: float) -> "Program":
        """Add a gate instruction.

        The gate name is kept in ``text`` so that the instruction view shows
        which gate it is; the parameters are positional.
        """
        return self.add(
            Instruction(
                "gate",
                targets=tuple(targets),
                params=tuple(params.values()),
                text=name,
            )
        )

    def measure(self, *targets: int) -> "Program":
        return self.add(Instruction("measure", targets=tuple(targets)))

    def prepare(self, kind: str, count: int, symbol: Optional[str] = None) -> "Program":
        return self.add(
            Instruction("prepare", targets=(count,), text=kind, symbol=symbol)
        )

    def expression(self, text: str, symbol: Optional[str] = None) -> "Program":
        return self.add(Instruction("expression", text=text, symbol=symbol))

    def comment(self, text: str) -> "Program":
        return self.add(Instruction("comment", text=text))

    # -- views -------------------------------------------------------------
    def instruction_view(self) -> List[Dict[str, Any]]:
        """The V-Qubit instruction view: what the engine will execute."""
        return [i.describe() for i in self.instructions]

    def graph_view(self) -> Dict[str, Any]:
        """The dependency graph of the program.

        Nodes are instructions; an edge records that one instruction's target
        was produced by an earlier one.
        """
        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, Any]] = []
        produced: Dict[int, int] = {}
        for index, instruction in enumerate(self.instructions):
            nodes.append(
                {
                    "id": index,
                    "kind": instruction.kind,
                    "symbol": instruction.symbol,
                    "text": instruction.text,
                }
            )
            for target in instruction.targets:
                if target in produced:
                    edges.append({"from": produced[target], "to": index})
                produced[target] = index
        return {"nodes": nodes, "edges": edges}

    def symbolic_view(self) -> Dict[str, Any]:
        """The symbolic view: what the program computes.

        Expressions are collected and summarised; gates are counted per kind
        so that the cost of the program is visible without executing it.
        """
        expressions: List[str] = []
        gate_counts: Dict[str, int] = {}
        for instruction in self.instructions:
            if instruction.kind == "expression":
                expressions.append(instruction.text)
            elif instruction.kind == "gate":
                key = instruction.text or "gate"
                gate_counts[key] = gate_counts.get(key, 0) + 1
        parameters: List[str] = []
        for text in expressions:
            for name in _identifiers(text):
                if name not in parameters:
                    parameters.append(name)
        return {
            "expressions": expressions,
            "parameters": parameters,
            "gate_counts": gate_counts,
            "total_instructions": len(self.instructions),
            "free_symbols": sorted(set(parameters)),
        }

    def reversible_view(self) -> Dict[str, Any]:
        """The reversible view: the program and its inverse.

        The inverse is derived from the instruction list, using the same rule
        the engine uses: every gate has an automatic inverse and the
        instructions are undone in reverse order.
        """
        from .engine import _INVERSE_GATE

        inverse: List[Instruction] = []
        for instruction in reversed(self.instructions):
            if instruction.kind == "gate":
                name = instruction.text or "gate"
                params = instruction.params
                if name in _INVERSE_GATE:
                    name = _INVERSE_GATE[name]
                elif name in ("rx", "ry", "rz"):
                    params = tuple(-p for p in params)
                inverse.append(
                    Instruction(
                        "gate", targets=instruction.targets, params=params, text=name
                    )
                )
            else:
                inverse.append(instruction)
        return {
            "forward_steps": len(self.instructions),
            "inverse_steps": len(inverse),
            "is_reversible": True,
            "inverse": [i.describe() for i in inverse],
        }

    def view(self) -> ProgramView:
        """All the perspectives at once."""
        return ProgramView(
            name=self.name,
            symbolic=self.symbolic_view(),
            graph=self.graph_view(),
            instructions=self.instruction_view(),
            reversible=self.reversible_view(),
        )

    # -- execution ---------------------------------------------------------
    def execute(self, engine: Any) -> List[TraceEntry]:
        """Run the program against an engine, recording a trace.

        The trace records the instruction, the gate count and the size of the
        state description, so a reader can see the cost as well as the intent.
        """
        trace: List[TraceEntry] = []
        start = time.perf_counter()
        for index, instruction in enumerate(self.instructions):
            step_start = time.perf_counter()
            detail: Dict[str, Any] = {"instruction": instruction.describe()}
            if instruction.kind == "gate":
                name = instruction.text or "gate"
                qubits = [engine.pool.qubit(t) for t in instruction.targets]
                engine.apply(name, qubits, instruction.params)
                detail["gates_executed"] = engine.gates_applied
                detail["state_description_bytes"] = (
                    engine.pool.state_description_bytes()
                )
            elif instruction.kind == "measure":
                qubits = [engine.pool.qubit(t) for t in instruction.targets]
                detail["bits"] = [engine.measure(q) for q in qubits]
            trace.append(
                TraceEntry(
                    step=index,
                    perspective="execution",
                    detail=detail,
                    elapsed=time.perf_counter() - step_start,
                )
            )
        trace.append(
            TraceEntry(
                step=len(self.instructions),
                perspective="summary",
                detail={
                    "elapsed": time.perf_counter() - start,
                    "engine": engine.stats(),
                    "symbolic": self.symbolic_view(),
                },
                elapsed=time.perf_counter() - start,
            )
        )
        return trace

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "metadata": self.metadata,
            "instructions": self.instruction_view(),
        }


def _identifiers(text: str) -> List[str]:
    """The identifiers appearing in a piece of text."""
    out: List[str] = []
    current = ""
    for character in text:
        if character.isalnum() or character == "_":
            current += character
        else:
            if current and not current[0].isdigit():
                out.append(current)
            current = ""
    if current and not current[0].isdigit():
        out.append(current)
    return out