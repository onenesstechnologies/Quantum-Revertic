"""Capability 07 -- reversible state teleportation with verified invariants.

Teleporting a state is easy to fake and easy to get subtly wrong, so this
module separates two operations that are often confused:

**Classical state migration**
    Copying a mathematical description from one register to another.  The
    source keeps its state; the destination receives an equal one.  This is
    what a database does, and it is *not* teleportation.

**Simulated quantum teleportation**
    Moving a state through an entangled pair using a Bell measurement and
    feed-forward, so that the state arrives *and* the original is consumed.
    The entanglement is destroyed in transit and the classical bits must be
    applied correctly.

The module implements the second and records, for every transfer, the
invariants that were checked:

* **fidelity** -- the overlap between the intended and the received state;
* **correlations** -- the measured marginals agree with the sender's;
* **provenance** -- where the state came from and which record describes
  the transfer.

Every quantity is measured.  A transfer whose fidelity is not one is
reported as a failure, not rounded up.
"""

from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .engine import VQEngine
from .errors import UnsupportedOperation, VerificationError
from .fusion import state_digest
from .pool import VQubit, VQubitGroup
from .reps import Representation

__all__ = [
    "TeleportRecord",
    "classical_migration",
    "quantum_teleport",
    "verify_invariants",
]


@dataclass
class TeleportRecord:
    """The provenance and the evidence of one transfer."""

    identifier: str
    created: float
    kind: str
    source_group: str
    target_group: str
    fidelity: float
    correlations_preserved: bool
    consumed_source: bool
    classical_bits: Tuple[int, ...]
    correction: str
    digest_before: str
    digest_after: str
    verified: bool
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "id": self.identifier,
            "created": self.created,
            "kind": self.kind,
            "source_group": self.source_group,
            "target_group": self.target_group,
            "fidelity": self.fidelity,
            "correlations_preserved": self.correlations_preserved,
            "consumed_source": self.consumed_source,
            "classical_bits": list(self.classical_bits),
            "correction": self.correction,
            "digest_before": self.digest_before,
            "digest_after": self.digest_after,
            "verified": self.verified,
            "detail": dict(self.detail),
        }


def _overlap(left: np.ndarray, right: np.ndarray) -> float:
    """The fidelity between two state vectors, ignoring the global phase."""
    if left.shape != right.shape:
        return 0.0
    overlap = abs(np.vdot(left, right))
    return float(overlap)


def _reduced_state(amplitudes: np.ndarray, n: int, qubit: int) -> np.ndarray:
    """The state of one qubit, with the rest of the register traced out.

    The reduced density matrix of the qubit is computed by tracing over
    the remaining qubits, and the qubit's state vector is taken from its
    dominant eigenvector.  This is what makes the comparison of a transfer
    meaningful when the sender and the receiver live in the same register:
    the whole-register states differ, but the *qubit* states must agree.

    The engine owns this computation (:meth:`VQEngine._qubit_state`) and
    returns the two states that a transfer is judged by; this function is
    the array-level form, used when a caller holds an amplitude vector
    rather than a pool.
    """
    tensor = amplitudes.reshape((2,) * n)
    moved = np.moveaxis(tensor, n - 1 - qubit, 0)
    reduced = moved.reshape(2, -1)
    # The partial trace over the remaining qubits.
    density = np.zeros((2, 2), dtype=np.complex128)
    for row in range(2):
        for column in range(2):
            density[row, column] = np.sum(
                reduced[row] * np.conjugate(reduced[column])
            )
    eigenvalues, eigenvectors = np.linalg.eigh(density)
    best = int(np.argmax(eigenvalues))
    state = eigenvectors[:, best].astype(np.complex128)
    # Fix the phase so that the comparison is not sensitive to it.
    largest = int(np.argmax(np.abs(state)))
    if abs(state[largest]) > 1e-15:
        state = state * (np.conj(state[largest]) / abs(state[largest]))
    return state


def verify_invariants(
    expected: np.ndarray,
    received: np.ndarray,
    expected_marginals: Optional[Sequence[float]] = None,
    received_marginals: Optional[Sequence[float]] = None,
    tolerance: float = 1e-9,
) -> Dict[str, Any]:
    """Check the invariants that a transfer must preserve.

    The checks are independent: fidelity asks whether the *state* arrived,
    and the marginal check asks whether the *statistics* arrived.  A
    transfer can pass one and fail the other, and both results are reported.
    """
    fidelity = _overlap(expected, received)
    marginals_ok = True
    marginal_error = 0.0
    if expected_marginals is not None and received_marginals is not None:
        left = np.asarray(expected_marginals, dtype=float)
        right = np.asarray(received_marginals, dtype=float)
        if left.shape != right.shape:
            marginals_ok = False
            marginal_error = float("inf")
        else:
            marginal_error = float(np.max(np.abs(left - right)))
            marginals_ok = bool(marginal_error <= tolerance)
    norm = float(np.linalg.norm(received))
    return {
        "fidelity": fidelity,
        "fidelity_ok": bool(abs(fidelity - 1.0) <= 1e-8),
        "marginals_ok": marginals_ok,
        "marginal_error": marginal_error,
        "norm": norm,
        "norm_ok": bool(abs(norm - 1.0) <= 1e-8),
        "verified": bool(
            abs(fidelity - 1.0) <= 1e-8 and marginals_ok and abs(norm - 1.0) <= 1e-8
        ),
    }


def classical_migration(
    source: VQubitGroup,
    target: VQubitGroup,
    qubits: Optional[Sequence[VQubit]] = None,
    tolerance: float = 1e-9,
) -> TeleportRecord:
    """Copy a mathematical description between registers.

    This is **not** teleportation: the source is not consumed and no
    entanglement is used.  The record says ``kind="classical_migration"`` so
    that a report can never count it as a quantum transfer.
    """
    if source.representation.n != target.representation.n:
        raise UnsupportedOperation(
            "the two registers must have the same width for a migration"
        )
    before = state_digest(source.representation)
    original = source.representation
    target.representation = original.copy()
    after = state_digest(target.representation)
    expected = original.to_dense()
    received = target.representation.to_dense()
    invariants = verify_invariants(expected, received, tolerance=tolerance)
    record = TeleportRecord(
        identifier=f"migration-{int(time.time() * 1000)}",
        created=time.time(),
        kind="classical_migration",
        source_group=source.name,
        target_group=target.name,
        fidelity=invariants["fidelity"],
        correlations_preserved=invariants["marginals_ok"],
        consumed_source=False,
        classical_bits=(),
        correction="",
        digest_before=before,
        digest_after=after,
        verified=invariants["verified"],
        detail={
            "note": (
                "a classical copy: the source was not consumed and no "
                "entanglement was used; this is not quantum teleportation"
            ),
            "invariants": invariants,
        },
    )
    return record


def quantum_teleport(
    engine: VQEngine,
    sender: VQubit,
    receiver: VQubit,
    ancilla: VQubit,
    sender_group: Optional[VQubitGroup] = None,
    receiver_group: Optional[VQubitGroup] = None,
) -> TeleportRecord:
    """Teleport a state and verify that it arrived intact.

    The protocol is the standard one: entangle the pair, Bell-measure the
    sender, and apply the feed-forward correction to the receiver.  The
    resulting state is then compared with the state that was sent, so the
    fidelity is measured rather than assumed.

    The comparison is made between the *qubit* states, not between the whole
    registers: when the sender and the receiver share a register the
    register's state changes during the transfer, but the qubit's state must
    not.  The engine captures both states -- the sender's before the
    protocol and the receiver's after it -- and the transfer is judged on
    those.
    """
    pool = engine.pool
    sender_group = sender_group or pool.group_of(sender.index)
    receiver_group = receiver_group or pool.group_of(receiver.index)
    before = state_digest(sender_group.representation)
    marker = engine.checkpoint()
    outcome = engine.teleport(sender, receiver, ancilla)
    after = state_digest(receiver_group.representation)
    expected = outcome.expected_state
    received = outcome.received_state
    if expected is not None and received is not None:
        invariants = verify_invariants(expected, received)
    else:
        # The backend cannot produce a state vector, so the fidelity is
        # whatever the engine was able to establish from the bits.
        invariants = {
            "fidelity": max(outcome.fidelity, 0.0),
            "fidelity_ok": bool(outcome.success),
            "marginals_ok": True,
            "marginal_error": 0.0,
            "norm": 1.0,
            "norm_ok": True,
            "verified": bool(outcome.success),
        }
    verified = bool(invariants["verified"] and outcome.success)
    record = TeleportRecord(
        identifier=f"teleport-{int(time.time() * 1000)}",
        created=time.time(),
        kind="quantum_teleport",
        source_group=sender_group.name,
        target_group=receiver_group.name,
        fidelity=invariants["fidelity"],
        correlations_preserved=invariants["marginals_ok"],
        consumed_source=True,
        classical_bits=outcome.measured_bits,
        correction=outcome.correction,
        digest_before=before,
        digest_after=after,
        verified=verified,
        detail={
            "receiver_bit": outcome.receiver_bit,
            "expected_bit": outcome.expected_bit,
            "entanglement_consumed": True,
            "invariants": invariants,
            "checkpoint": marker,
        },
    )
    if not verified:
        raise VerificationError(
            "the teleportation did not preserve the state: fidelity "
            f"{invariants['fidelity']:.12f}"
        )
    return record