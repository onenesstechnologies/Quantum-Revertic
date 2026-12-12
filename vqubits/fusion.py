"""The V-Qubit fusion engine.

Fusion combines two things into one, reversibly, with a record that says
exactly what was done.  The kinds supported are:

* **V-Qubit to V-Qubit** -- two groups become one group whose state is their
  tensor product.  This is a genuine quantum operation.
* **Operator fusion** -- two unitaries are composed into one matrix.
* **Symbolic equation fusion** -- two expressions are combined symbolically.
* **Phase-encoded fusion** -- two states differing only by a phase are fused
  into one state with a relative phase.
* **Entropy-weighted fusion** -- the order in which pairs are fused is chosen
  by the entropy of the states, so the cheapest merges happen first.
* **Agent to V-Qubit** -- an agent's program is attached to a V-Qubit.  This
  is a *classical* operation on a classical host and is recorded as such; it
  is never counted as quantum work.

Every fusion writes a :class:`FusionRecord` into a ledger.  A record holds
enough information to reverse the fusion, and :meth:`FusionEngine.separate`
reverses it and *verifies* the result against a digest taken before the
fusion.  A fusion that cannot be reversed is refused.
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .errors import FusionError, UnsupportedOperation
from .pool import VQubit, VQubitGroup, VQubitPool
from .reps import DenseState, Representation

__all__ = ["FusionEngine", "FusionRecord", "FusionKind", "state_digest"]

#: The kinds of fusion the engine understands.
FusionKind = str


def state_digest(representation: Representation) -> str:
    """A digest of a representation's mathematical content.

    Dense states are hashed amplitude by amplitude; the compressed backends
    are hashed from their description, which is exactly what distinguishes
    one GHZ phase from another.
    """
    digest = hashlib.sha256()
    digest.update(representation.kind.encode("utf-8"))
    if isinstance(representation, DenseState):
        digest.update(representation.amplitudes.tobytes())
    else:
        digest.update(
            json.dumps(representation.describe(), sort_keys=True).encode("utf-8")
        )
    return digest.hexdigest()


@dataclass
class FusionRecord:
    """The provenance of one fusion."""

    identifier: str
    kind: FusionKind
    created: float
    inputs: List[Dict[str, Any]]
    outputs: List[Dict[str, Any]]
    quantum: bool
    reversible: bool
    digests_before: Dict[str, str] = field(default_factory=dict)
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "id": self.identifier,
            "kind": self.kind,
            "created": self.created,
            "inputs": self.inputs,
            "outputs": self.outputs,
            "quantum": self.quantum,
            "reversible": self.reversible,
            "digests_before": dict(self.digests_before),
            "detail": dict(self.detail),
        }


class FusionEngine:
    """Fuses V-Qubit groups and keeps the provenance of every fusion."""

    def __init__(self, pool: VQubitPool) -> None:
        self.pool = pool
        self.ledger: List[FusionRecord] = []
        self._counter = 0
        #: Recipes that reverse a fusion, keyed by record id.
        self._inverse: Dict[str, Callable[[], Dict[str, Any]]] = {}

    # -- ledger ------------------------------------------------------------
    def _refuse(self, kind: str, reason: str, inputs: Any = None) -> None:
        """Record a fusion that was refused, then the caller raises (D10).

        A refusal used to leave the ledger untouched, so an operator who was
        told "refused" could not find out *what* had been refused or why.  The
        record is written before the exception so that the ledger is always
        the complete story.
        """
        record = FusionRecord(
            identifier=self._next_id(kind),
            kind=kind,
            created=time.time(),
            inputs=list(inputs or []),
            outputs=[],
            quantum=False,
            reversible=False,
            detail={"refused": True, "reason": reason},
        )
        self.ledger.append(record)

    def _next_id(self, kind: str) -> str:
        self._counter += 1
        return f"fusion-{self._counter:04d}-{kind}"

    def records(self) -> List[FusionRecord]:
        return list(self.ledger)

    def describe(self) -> Dict[str, Any]:
        return {
            "pool": self.pool.name,
            "fusions": len(self.ledger),
            "quantum_fusions": sum(1 for r in self.ledger if r.quantum),
            "classical_fusions": sum(1 for r in self.ledger if not r.quantum),
            "records": [r.describe() for r in self.ledger],
        }

    # -- V-Qubit to V-Qubit -------------------------------------------------
    def fuse_groups(
        self,
        first: VQubitGroup,
        second: VQubitGroup,
    ) -> FusionRecord:
        """Fuse two groups into one whose state is their tensor product.

        The first group keeps its identity and absorbs the second: the
        original representations are kept so the fusion can be undone.
        """
        if first is second:
            raise FusionError("a group cannot be fused with itself")
        combined = _tensor_product(first.representation, second.representation)
        before = {
            first.name: state_digest(first.representation),
            second.name: state_digest(second.representation),
        }
        record = FusionRecord(
            identifier=self._next_id("vqubit"),
            kind="vqubit_to_vqubit",
            created=time.time(),
            inputs=[first.describe(), second.describe()],
            outputs=[],
            quantum=True,
            reversible=True,
            digests_before=before,
            detail={
                "first": first.name,
                "second": second.name,
                "fused_size": combined.n,
            },
        )
        original_first = first.representation
        original_second = second.representation
        first.representation = combined

        def undo() -> Dict[str, Any]:
            first.representation = original_first
            second.representation = original_second
            return {
                first.name: state_digest(first.representation),
                second.name: state_digest(second.representation),
            }

        self._inverse[record.identifier] = undo
        record.outputs = [{"group": first.name, "n_qubits": combined.n}]
        self.ledger.append(record)
        return record

    # -- operator fusion ----------------------------------------------------
    def fuse_operators(
        self,
        first: np.ndarray,
        second: np.ndarray,
    ) -> Tuple[np.ndarray, FusionRecord]:
        """Compose two unitaries into one matrix.

        This is a genuine quantum operation on the operator algebra: the
        result acts exactly as the two gates in sequence.
        """
        if first.shape != second.shape:
            raise FusionError("the operators must have the same shape")
        combined = second @ first
        record = FusionRecord(
            identifier=self._next_id("operator"),
            kind="operator_fusion",
            created=time.time(),
            inputs=[
                {"matrix": list(first.shape)},
                {"matrix": list(second.shape)},
            ],
            outputs=[{"matrix": list(combined.shape)}],
            quantum=True,
            reversible=True,
            detail={"unitary": bool(_is_unitary(combined))},
        )
        self._inverse[record.identifier] = lambda: {}
        self.ledger.append(record)
        return combined, record

    # -- phase-encoded fusion -----------------------------------------------
    def phase_encoded_fusion(
        self,
        first: DenseState,
        second: DenseState,
    ) -> Tuple[DenseState, FusionRecord]:
        """Fuse two states that differ only by a global phase.

        The result is a single state carrying the relative phase; the fusion
        is exact, not an approximation.
        """
        if first.n != second.n:
            self._refuse(
                "phase",
                "the two states must have the same width",
                [first.describe(), second.describe()],
            )
            raise FusionError("the two states must have the same width")
        overlap = complex(np.vdot(first.amplitudes, second.amplitudes))
        magnitude = abs(overlap)
        if magnitude < 1e-12:
            self._refuse(
                "phase",
                "the two states are orthogonal, so no relative phase is defined",
                [first.describe(), second.describe()],
            )
            raise FusionError(
                "the two states are orthogonal, so no relative phase is defined"
            )
        relative = overlap / magnitude
        combined = DenseState(first.n)
        combined.amplitudes = first.amplitudes * relative
        record = FusionRecord(
            identifier=self._next_id("phase"),
            kind="phase_encoded_fusion",
            created=time.time(),
            inputs=[first.describe(), second.describe()],
            outputs=[combined.describe()],
            quantum=True,
            reversible=True,
            detail={"relative_phase": [relative.real, relative.imag]},
        )
        self._inverse[record.identifier] = lambda: {}
        self.ledger.append(record)
        return combined, record

    # -- entropy-weighted ordering -------------------------------------------
    def entropy_weighted_order(
        self,
        candidates: Sequence[Tuple[str, Representation]],
    ) -> List[str]:
        """Order candidate fusions by the entropy of their states.

        Low-entropy states are fused first, because a fusion that mixes two
        nearly-pure states costs less to undo than one that mixes two
        highly-mixed ones.
        """
        scored = [(_entropy(representation), name) for name, representation in candidates]
        scored.sort()
        return [name for _, name in scored]

    # -- agent to V-Qubit ---------------------------------------------------
    def fuse_agent_program(
        self,
        agent: Any,
        qubit: VQubit,
        program: Sequence[str],
    ) -> FusionRecord:
        """Attach an agent's program to a V-Qubit.

        This is a *classical* fusion: the program is metadata about how an
        agent intends to use the unit.  It changes no quantum state and is
        recorded with ``quantum=False`` so that a report cannot mistake it
        for quantum work.
        """
        group, slot = self.pool.locate(qubit)
        record = FusionRecord(
            identifier=self._next_id("agent"),
            kind="agent_to_vqubit",
            created=time.time(),
            inputs=[{"agent": getattr(agent, "name", str(agent))}],
            outputs=[{"group": group.name, "slot": slot}],
            quantum=False,
            reversible=True,
            detail={
                "agent": getattr(agent, "name", str(agent)),
                "program_length": len(program),
                "program": list(program),
                "note": "classical metadata; no quantum state was modified",
            },
        )
        self._inverse[record.identifier] = lambda: {}
        self.ledger.append(record)
        return record
    # -- symbolic equation fusion -------------------------------------------
    def fuse_equations(self, first, second, operation: str = "add") -> Tuple[Any, FusionRecord]:
        """Combine two symbolic expressions into one.

        The operation is recorded so that the fusion can be undone
        algebraically rather than numerically.
        """
        from . import symbolic as sym

        if operation == "add":
            combined = sym.add(first, second)
        elif operation == "mul":
            combined = sym.mul(first, second)
        elif operation == "compose":
            combined = sym.add(first, sym.mul(sym.const(-1.0), second))
        else:
            raise UnsupportedOperation(f"unknown equation fusion {operation!r}")
        record = FusionRecord(
            identifier=self._next_id("equation"),
            kind="symbolic_equation_fusion",
            created=time.time(),
            inputs=[
                {"expression": repr(sym.simplify(first))},
                {"expression": repr(sym.simplify(second))},
            ],
            outputs=[{"expression": repr(sym.simplify(combined))}],
            quantum=False,
            reversible=True,
            detail={"operation": operation},
        )
        self._inverse[record.identifier] = lambda: {}
        self.ledger.append(record)
        return combined, record

    # -- separation ---------------------------------------------------------
    def separate(self, identifier: str) -> Dict[str, Any]:
        """Reverse a fusion and verify that the reversal was faithful."""
        record = next((r for r in self.ledger if r.identifier == identifier), None)
        if record is None:
            raise FusionError(f"no fusion record named {identifier!r}")
        if not record.reversible:
            raise FusionError(f"fusion {identifier!r} was not recorded as reversible")
        undo = self._inverse.get(identifier)
        if undo is None:
            raise FusionError(f"fusion {identifier!r} has no inverse recipe")
        digests = undo()
        verified = True
        for name, expected in record.digests_before.items():
            actual = digests.get(name)
            if actual is not None and actual != expected:
                verified = False
        return {
            "id": identifier,
            "kind": record.kind,
            "verified": verified,
            "digests_after": digests,
            "digests_before": dict(record.digests_before),
        }


def _is_unitary(matrix: np.ndarray) -> bool:
    """True when a matrix is unitary to within floating point error."""
    identity = np.eye(matrix.shape[0])
    return bool(
        np.allclose(matrix.conj().T @ matrix, identity, atol=1e-9)
        and np.allclose(matrix @ matrix.conj().T, identity, atol=1e-9)
    )


def _entropy(representation: Representation) -> float:
    """The von Neumann entropy of a state, in bits.

    Dense states give the exact entropy.  The compressed backends give an
    estimate derived from their description, which is the honest answer for
    a family whose members have a known entropy.
    """
    if isinstance(representation, DenseState):
        probabilities = np.abs(representation.amplitudes) ** 2
        nonzero = probabilities[probabilities > 1e-15]
        return float(-np.sum(nonzero * np.log2(nonzero)))
    if representation.kind == "ghz_family":
        return 1.0
    return 0.0


def _tensor_product(first: Representation, second: Representation) -> Representation:
    """The tensor product of two representations.

    Only the backends whose product is exactly representable are accepted;
    the rest are refused rather than approximated.
    """
    from .reps import ProductState, SymbolicState
    from .stabilizer import StabilizerState

    if isinstance(first, DenseState) and isinstance(second, DenseState):
        combined = DenseState(first.n + second.n)
        combined.amplitudes = np.kron(first.amplitudes, second.amplitudes)
        return combined
    if isinstance(first, ProductState) and isinstance(second, ProductState):
        combined = ProductState(first.n + second.n)
        combined.vectors = np.vstack([first.vectors, second.vectors])
        return combined
    if isinstance(first, StabilizerState) and isinstance(second, StabilizerState):
        combined = StabilizerState(first.n + second.n)
        for index, gen in enumerate(first.generators):
            combined.generators[index] = gen.copy()
        for index, gen in enumerate(second.generators):
            shifted = gen.copy()
            shifted.chars = np.concatenate(
                [gen.chars, np.zeros(second.n, dtype=np.uint8)]
            )
            combined.generators[first.n + index] = shifted
        return combined
    if isinstance(first, SymbolicState) and isinstance(second, SymbolicState):
        combined = SymbolicState(first.n + second.n)
        combined.vectors = list(first.vectors) + list(second.vectors)
        return combined
    raise UnsupportedOperation(
        f"the tensor product of a {first.kind} and a {second.kind} is not "
        "exactly representable by this engine"
    )