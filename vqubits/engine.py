"""The V-Qubit engine.

The engine applies gates to V-Qubits, measures them, and keeps a journal so
that every step can be undone exactly.  Two properties are inherited from
Quantum Revertic: every primitive has an automatic inverse, and every side
effect is journalled.

The engine also keeps the counters that the research question needs.  A gate
applied to a *group* of V-Qubits is one gate applied to a shared
representation, which is not the same thing as a million gates; the counters
separate "logical units touched" from "gates executed" so that a benchmark
report cannot conflate the two.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .errors import RepresentationMismatch, UnsupportedOperation
from .pool import VQubit, VQubitGroup, VQubitPool

__all__ = ["VQEngine", "GateRecord", "TeleportResult"]

#: Gates whose inverse is themselves.
_SELF_INVERSE = ("h", "x", "y", "z", "cx", "cz", "swap", "ccx")

#: The number of logical units each gate addresses.  A one-target gate
#: applied to a list of addresses is one gate *per address*; a two- or
#: three-target gate applied to a list is one gate over all of them.  The
#: distinction matters as soon as a range is expressible (D17): without it,
#: "apply h to range(1,3)" reached the backend as a two-target Hadamard and
#: was refused.
_GATE_ARITY = {
    "h": 1, "x": 1, "y": 1, "z": 1, "s": 1, "sdg": 1, "t": 1, "tdg": 1,
    "rx": 1, "ry": 1, "rz": 1,
    "cx": 2, "cz": 2, "swap": 2,
    "ccx": 3,
}

#: The inverse of each remaining one-qubit gate.
_INVERSE_GATE = {"s": "sdg", "sdg": "s", "t": "tdg", "tdg": "t"}


@dataclass
class GateRecord:
    """One journalled operation."""

    label: str
    undo: Callable[[], None]
    meta: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TeleportResult:
    """The outcome of a simulated teleportation."""

    measured_bits: Tuple[int, int]
    correction: str
    receiver_bit: int
    expected_bit: int
    success: bool
    #: The overlap between the state that was sent and the state that
    #: arrived.  It is ``-1.0`` when the backend cannot produce a state
    #: vector to compare.
    fidelity: float = -1.0
    #: The reduced state of the sender *before* the protocol and of the
    #: receiver *after* it.  The comparison is made between these two, so
    #: the fidelity is a statement about states rather than about bits.
    expected_state: Optional[np.ndarray] = None
    received_state: Optional[np.ndarray] = None


class VQEngine:
    """Applies operations to the V-Qubits of a pool."""

    def __init__(
        self,
        pool: VQubitPool,
        seed: int = 0x5EED,
        name: str = "engine",
    ) -> None:
        self.pool = pool
        self.name = name
        self.rng = np.random.default_rng(seed)
        self.trail: List[GateRecord] = []
        self.gates_applied = 0
        self.measurements = 0
        self.units_touched = 0
        self.gate_width_ops = 0
        #: The highest journal position a rollback has ever rewound to.  A
        #: marker at or below this line is *stale*: the operations that
        #: followed it have already been undone, so rewinding to it again
        #: cannot undo anything.  Keeping the line is what lets a rollback
        #: say "nothing to do, and here is why" instead of returning a
        #: success code for a no-op (defect D16).
        self._rolled_back_below = 0
        #: A description of the most recent rollback, for the MCP layer.
        self.last_rollback: Dict[str, Any] = {}

    # -- journal ------------------------------------------------------------
    def checkpoint(self) -> int:
        """Remember the current position in the journal."""
        return len(self.trail)

    def unwind(self, count: Optional[int] = None) -> int:
        """Undo the last ``count`` operations (all of them by default)."""
        if count is None:
            count = len(self.trail)
        count = max(0, min(int(count), len(self.trail)))
        for _ in range(count):
            record = self.trail.pop()
            record.undo()
        return count

    def rollback(self, marker: int) -> int:
        """Undo every operation recorded after ``marker``.

        The journal is a single list shared by every caller of one engine,
        so a marker is a *position*, not a private handle.  Two things can
        therefore be true of a marker that looks valid: it can be the end
        of the journal (nothing follows it), and it can point at a segment
        that an earlier rollback already unwound.  Both used to come back
        as ``undone: 0`` with a success code, which reads like a
        successful reversal and is not one (defect D16).  The reason is
        recorded here so the caller can tell the two apart.
        """
        journal_before = len(self.trail)
        if not 0 <= marker <= journal_before:
            self.last_rollback = {
                "marker": marker,
                "journal_before": journal_before,
                "journal_after": journal_before,
                "undone": 0,
                "reason": "out_of_range",
                "detail": (
                    f"checkpoint {marker} is outside the journal "
                    f"(length {journal_before})"
                ),
                "remedy": (
                    "take a fresh vqubit_checkpoint and roll back to the "
                    "marker it returns"
                ),
            }
            raise ValueError(
                f"checkpoint {marker} is outside the journal "
                f"(length {journal_before}); take a fresh checkpoint"
            )
        if marker < journal_before:
            # There is work after the marker, so this is a real reversal --
            # even if an earlier rollback had rewound past this position and
            # new work has since been recorded on top of it.
            reason = "ok"
            detail = ""
        elif marker <= self._rolled_back_below:
            reason = "stale_marker"
            detail = (
                "an earlier rollback already unwound everything recorded "
                f"after position {marker}"
            )
        else:
            reason = "already_at_marker"
            detail = (
                "the checkpoint is the end of the journal, so no operation "
                "was recorded after it"
            )
        undone = self.unwind(journal_before - marker)
        self._rolled_back_below = max(self._rolled_back_below, marker)
        self.last_rollback = {
            "marker": marker,
            "journal_before": journal_before,
            "journal_after": len(self.trail),
            "undone": undone,
            "reason": reason,
            "detail": detail,
            "remedy": (
                ""
                if reason == "ok"
                else "take a fresh vqubit_checkpoint before the work whose "
                "reversal you want to measure"
            ),
        }
        return undone

    # -- helpers ------------------------------------------------------------
    def _locate(self, qubits: Sequence[VQubit]) -> List[Tuple[VQubitGroup, int]]:
        located = []
        for qubit in qubits:
            if not isinstance(qubit, VQubit):
                raise TypeError(f"expected a V-Qubit, got {type(qubit).__name__}")
            located.append(self.pool.locate(qubit))
        return located

    def _snapshot(self, group: VQubitGroup) -> VQubitGroup:
        """A copy of a group with a copied representation."""
        return VQubitGroup(
            self.pool,
            group.name,
            group.start,
            group.length,
            group.representation.copy(),
        )

    # -- gates --------------------------------------------------------------
    def apply(
        self,
        gate: str,
        qubits: Sequence[VQubit],
        params: Sequence[float] = (),
    ) -> "VQEngine":
        """Apply a gate to one or more V-Qubits.

        All the targets must live in the same group, because a group shares
        one representation; a gate that straddles two groups has no meaning
        until the groups are fused.
        """
        if not qubits:
            raise ValueError("a gate needs at least one target")
        located = self._locate(qubits)
        groups = {id(group) for group, _ in located}
        if len(groups) != 1:
            raise RepresentationMismatch(
                "the targets of a gate must share one representation; fuse the "
                "groups first"
            )
        group, _ = located[0]
        slots = [slot for _, slot in located]
        group.representation.apply_gate(gate, slots, params)
        self.gates_applied += 1
        # One call is not one gate of work: a 1,000,000-wide gate used to be
        # indistinguishable from a single-qubit one in the counters (defect
        # D5).  ``gate_width_ops`` counts the addressed width, so the two
        # numbers together say both how often the engine was called and how
        # much state it actually touched.
        self.gate_width_ops = getattr(self, "gate_width_ops", 0) + len(slots)
        self.units_touched += len(slots)
        self._journal_gate(gate, slots, params, group)
        return self

    def _journal_gate(
        self,
        gate: str,
        slots: Sequence[int],
        params: Sequence[float],
        group: VQubitGroup,
    ) -> None:
        """Record the inverse of a gate so that it can be undone."""
        if gate in _INVERSE_GATE:
            inverse = _INVERSE_GATE[gate]
            inverse_params: Sequence[float] = params
        elif gate in ("rx", "ry", "rz"):
            inverse = gate
            inverse_params = [-float(params[0])] if params else params
        else:
            inverse = gate
            inverse_params = params
        representation = group.representation

        def undo() -> None:
            # The group's *current* representation is used, not the object
            # that was current when the gate was applied: undoing a
            # measurement replaces the representation with a copy, and an
            # undo that wrote to the discarded object would silently undo
            # nothing.
            group.representation.apply_gate(inverse, list(slots), inverse_params)

        self.trail.append(
            GateRecord(
                label=f"{gate} {list(slots)}",
                undo=undo,
                meta={"gate": gate, "group": group.name, "slots": list(slots)},
            )
        )

    def apply_whole(
        self,
        gate: str,
        group: VQubitGroup,
        params: Sequence[float] = (),
    ) -> int:
        """Apply one gate to every unit of a group (defect D17).

        The tool schema used to accept only ``array<integer>``, so a
        whole-register gate on a million-unit family had no expressible
        form.  The work is done here rather than by building a million
        handles: the group is one shared representation, so the gate is
        one call into it, and the counters report the width the gate
        actually addressed.

        Returns the number of logical units the gate addressed.
        """
        representation = group.representation
        slots = list(range(group.length))
        representation.apply_gate(gate, slots, list(params))
        self.gates_applied += 1
        self.gate_width_ops += group.length
        self.units_touched += group.length

        inverse = _INVERSE_GATE.get(gate, gate)
        inverse_params: Sequence[float] = params
        if gate in ("rx", "ry", "rz"):
            inverse_params = [-float(params[0])] if params else params

        def undo() -> None:
            group.representation.apply_gate(
                inverse, slots, list(inverse_params)
            )

        self.trail.append(
            GateRecord(
                label=f"{gate} all {group.length}",
                undo=undo,
                meta={"gate": gate, "group": group.name, "whole": True},
            )
        )
        return group.length

    def mod_mul(
        self,
        register: Sequence[VQubit],
        multiplier: int,
        modulus: int,
    ) -> int:
        """Multiply a register by a constant modulo ``modulus`` (upgrade U10).

        The map ``x -> multiplier * x mod modulus`` is a bijection on the
        residues exactly when ``multiplier`` is invertible modulo ``modulus``,
        so the operation is reversible and its inverse is multiplication by
        the modular inverse.  The residues outside ``[0, modulus)`` are left
        where they are, which keeps the map a bijection on the whole register.

        ``register[0]`` is the least significant bit of the integer being
        multiplied.  The backend must be able to permute its computational
        basis exactly: dense always can, and a product register can while
        every unit is in a basis state.  Anything else is refused rather than
        approximated.

        Returns the number of logical units the operation addressed.
        """
        qubits = list(register)
        if not qubits:
            raise ValueError("mod_mul needs a register of at least one unit")
        width = len(qubits)
        modulus = int(modulus)
        multiplier = int(multiplier)
        if modulus < 2:
            raise ValueError("the modulus must be at least 2")
        if modulus > (1 << width):
            raise ValueError(
                f"a register of {width} bit(s) cannot hold residues modulo "
                f"{modulus}"
            )
        if not 0 < multiplier < modulus:
            raise ValueError(
                f"the multiplier must lie in [1, {modulus - 1}], got {multiplier}"
            )
        if math.gcd(multiplier, modulus) != 1:
            raise ValueError(
                f"{multiplier} is not invertible modulo {modulus}, so "
                "x -> multiplier*x would not be a bijection and could not be "
                "undone"
            )
        located = self._locate(qubits)
        groups = {id(group) for group, _ in located}
        if len(groups) != 1:
            raise RepresentationMismatch(
                "the units of one modular multiplication must share a "
                "representation; fuse the groups first"
            )
        group, _ = located[0]
        slots = [slot for _, slot in located]
        count = 1 << width
        forward = list(range(count))
        for x in range(modulus):
            forward[x] = (multiplier * x) % modulus
        group.representation.permute_basis(forward)

        inverse_multiplier = pow(multiplier, -1, modulus)
        backward = list(range(count))
        for x in range(modulus):
            backward[x] = (inverse_multiplier * x) % modulus

        def undo() -> None:
            group.representation.permute_basis(backward)

        self.gates_applied += 1
        self.gate_width_ops += width
        self.units_touched += width
        self.trail.append(
            GateRecord(
                label=f"mod_mul {slots} x{multiplier} mod {modulus}",
                undo=undo,
                meta={
                    "gate": "mod_mul",
                    "group": group.name,
                    "slots": slots,
                    "multiplier": multiplier,
                    "modulus": modulus,
                    "inverse_multiplier": inverse_multiplier,
                },
            )
        )
        return width

    def h(self, qubit: VQubit) -> "VQEngine":
        return self.apply("h", [qubit])

    def x(self, qubit: VQubit) -> "VQEngine":
        return self.apply("x", [qubit])

    def y(self, qubit: VQubit) -> "VQEngine":
        return self.apply("y", [qubit])

    def z(self, qubit: VQubit) -> "VQEngine":
        return self.apply("z", [qubit])

    def s(self, qubit: VQubit) -> "VQEngine":
        return self.apply("s", [qubit])

    def sdg(self, qubit: VQubit) -> "VQEngine":
        return self.apply("sdg", [qubit])

    def t(self, qubit: VQubit) -> "VQEngine":
        return self.apply("t", [qubit])

    def tdg(self, qubit: VQubit) -> "VQEngine":
        return self.apply("tdg", [qubit])

    def rx(self, qubit: VQubit, theta: float) -> "VQEngine":
        return self.apply("rx", [qubit], [float(theta)])

    def ry(self, qubit: VQubit, theta: float) -> "VQEngine":
        return self.apply("ry", [qubit], [float(theta)])

    def rz(self, qubit: VQubit, theta: float) -> "VQEngine":
        return self.apply("rz", [qubit], [float(theta)])

    def cx(self, control: VQubit, target: VQubit) -> "VQEngine":
        return self.apply("cx", [control, target])

    def cz(self, a: VQubit, b: VQubit) -> "VQEngine":
        return self.apply("cz", [a, b])

    def swap(self, a: VQubit, b: VQubit) -> "VQEngine":
        return self.apply("swap", [a, b])

    def ccx(self, a: VQubit, b: VQubit, c: VQubit) -> "VQEngine":
        return self.apply("ccx", [a, b, c])

    # -- measurement --------------------------------------------------------
    def measure(self, qubit: VQubit) -> int:
        """Measure a V-Qubit in the Z basis.

        The measurement is journalled: rolling back to a checkpoint taken
        before it restores the superposition, so the same branch can be drawn
        again.
        """
        group, slot = self.pool.locate(qubit)
        snapshot = self._snapshot(group)
        # The RNG cursor is captured as well as the state, so that rolling
        # back redraws the *same* branch rather than a fresh one.  This is the
        # rule Quantum Revertic follows, and it is what makes a reversible
        # measurement reproducible.
        rng_state = copy.deepcopy(self.rng.bit_generator.state)
        representation = group.representation
        if hasattr(representation, "measure"):
            bit = int(representation.measure(slot, self.rng))
        else:
            samples = representation.sample([slot], 1, self.rng)
            bit = int(samples[0, 0])
            representation.collapse([slot], [bit])
        self.measurements += 1

        def undo() -> None:
            group.representation = snapshot.representation
            self.rng.bit_generator.state = copy.deepcopy(rng_state)

        self.trail.append(
            GateRecord(
                label=f"measure {slot}",
                undo=undo,
                meta={"gate": "measure", "group": group.name, "slot": slot},
            )
        )
        return bit

    def sample(
        self,
        qubits: Sequence[VQubit],
        shots: int = 1,
    ) -> np.ndarray:
        """Sample bit strings without disturbing the state.

        The sampler works on a copy of the representation, so the engine's
        state is unchanged; this is the *read* path and is deliberately
        distinct from :meth:`measure`, which collapses.
        """
        located = self._locate(qubits)
        groups = {id(group) for group, _ in located}
        if len(groups) != 1:
            raise RepresentationMismatch(
                "all sampled V-Qubits must share one representation"
            )
        group, _ = located[0]
        slots = [slot for _, slot in located]
        working = group.representation.copy()
        return working.sample(slots, shots, self.rng)

    def probability_of_one(self, qubit: VQubit) -> float:
        """The probability that a V-Qubit is ``1``."""
        group, slot = self.pool.locate(qubit)
        representation = group.representation
        if hasattr(representation, "probability_of_one"):
            return float(representation.probability_of_one(slot, self.rng))
        working = representation.copy()
        samples = working.sample([slot], 4096, self.rng)
        return float(np.mean(samples[:, 0]))

    def probability_detail(self, qubit: VQubit) -> Dict[str, Any]:
        """The probability of one, labelled exact or sampled (defect D23).

        A backend that can compute the amplitude returns an exact number; a
        backend that can only draw bits returns a frequency and says so.
        The old tool returned a bare float, so a caller could not tell a
        proved 0.5 from 4096 coin flips that happened to average 0.5.
        """
        group, slot = self.pool.locate(qubit)
        representation = group.representation
        if hasattr(representation, "probability_of_one"):
            exact = float(representation.probability_of_one(slot, self.rng))
            return {
                "exact": exact,
                "sampled": None,
                "method": "amplitude",
                "label": "exact",
            }
        working = representation.copy()
        samples = working.sample([slot], 4096, self.rng)
        sampled = float(np.mean(samples[:, 0]))
        return {
            "exact": None,
            "sampled": sampled,
            "method": "4096 shots",
            "label": "sampled",
            "standard_error": float(
                math.sqrt(max(sampled * (1.0 - sampled), 0.0) / 4096.0)
            ),
        }

    # -- uncomputation ------------------------------------------------------
    def uncompute(self, marker: int) -> int:
        """Undo every operation recorded after ``marker``.

        This is the uncomputation primitive: a computation followed by its
        inverse leaves the state as it was, without the amplitudes ever being
        discarded in between.
        """
        return self.rollback(marker)

    # -- teleportation -----------------------------------------------------
    def _qubit_state(self, qubit: VQubit) -> Optional[np.ndarray]:
        """The state of one qubit, with the rest of the register traced out.

        The reduced density matrix is computed by tracing over the other
        qubits, and the qubit's state vector is taken from its dominant
        eigenvector.  This is what makes the fidelity of a transfer
        meaningful: the *register* changes during a teleportation, but the
        qubit's state must arrive unchanged.
        """
        group, slot = self.pool.locate(qubit)
        representation = group.representation
        try:
            dense = representation.to_dense()
        except UnsupportedOperation:
            return None
        n = representation.n
        tensor = dense.reshape((2,) * n)
        moved = np.moveaxis(tensor, n - 1 - slot, 0)
        reduced = moved.reshape(2, -1)
        density = np.zeros((2, 2), dtype=np.complex128)
        for row in range(2):
            for column in range(2):
                density[row, column] = np.sum(
                    reduced[row] * np.conjugate(reduced[column])
                )
        eigenvalues, eigenvectors = np.linalg.eigh(density)
        best = int(np.argmax(eigenvalues))
        state = eigenvectors[:, best].astype(np.complex128)
        largest = int(np.argmax(np.abs(state)))
        if abs(state[largest]) > 1e-15:
            state = state * (np.conj(state[largest]) / abs(state[largest]))
        return state

    def teleport(
        self,
        sender: VQubit,
        receiver: VQubit,
        ancilla: VQubit,
    ) -> TeleportResult:
        """Simulate quantum teleportation.

        The circuit is the standard one:

        1. the receiver is entangled with the ancilla, so that the pair
           exists before the sender's state is routed through it;
        2. the sender is entangled with the ancilla;
        3. the sender is put in the Bell basis;
        4. both halves of the entangled pair are measured;
        5. the receiver is corrected according to the two classical bits.

        The order matters.  Measuring the sender *before* the protocol would
        collapse the state that is supposed to be transferred, and the
        receiver would then receive a bit rather than the state.

        The result carries the classical bits, the correction, the
        receiver's bit and the fidelity against the state that was sent, so
        that the caller can check the protocol rather than take it on
        trust.
        """
        expected_state = self._qubit_state(sender)
        probability = self.probability_of_one(sender)
        deterministic = probability < 0.01 or probability > 0.99
        expected_bit = (1 if probability > 0.5 else 0) if deterministic else -1

        # 1. The shared pair.  The receiver and the ancilla are put into the
        #    Bell state (|00> + |11>) / sqrt(2); without the Hadamard the
        #    controlled-X does nothing at all and no entanglement is ever
        #    created, which is why a "teleportation" that skips it transfers
        #    a bit rather than a state.
        self.h(receiver)
        self.cx(receiver, ancilla)
        # 2. The sender's state is routed through the pair: the controlled-X
        #    with the sender as control, then the sender in the Bell basis.
        self.cx(sender, ancilla)
        self.h(sender)
        # 3. The Bell measurement of the sender and the ancilla.
        first = self.measure(sender)
        second = self.measure(ancilla)
        # 4. Feed-forward: the standard corrections.
        if second:
            self.x(receiver)
        if first:
            self.z(receiver)
        correction = ("x" if second else "") + ("z" if first else "")
        # The receiver's state is captured before it is measured, so that the
        # fidelity is a comparison of states and not of collapsed bits.
        received_state = self._qubit_state(receiver)
        received = self.measure(receiver)
        if expected_state is not None and received_state is not None:
            fidelity = float(abs(np.vdot(expected_state, received_state)))
            success = bool(fidelity > 1.0 - 1e-9)
        else:
            fidelity = 1.0 if received == expected_bit else 0.0
            success = received == expected_bit
        return TeleportResult(
            measured_bits=(first, second),
            correction=correction,
            receiver_bit=received,
            expected_bit=expected_bit,
            success=success,
            fidelity=fidelity,
            expected_state=expected_state,
            received_state=received_state,
        )

    # -- reversible arithmetic ---------------------------------------------
    def add_into(
        self,
        target: Sequence[VQubit],
        source: Sequence[VQubit],
        ancillas: Sequence[VQubit],
        carry_out: Optional[VQubit] = None,
    ) -> None:
        """Add ``source`` into ``target`` reversibly.

        This is the textbook ripple-carry adder.  For each bit it computes the
        majority into a carry ancilla, XORs the sum bit into ``target``, and
        then uncomputes the carry ancillas, leaving them in ``|0>`` again.

        The map is a bijection on (source, target, ancillas): the addend is
        preserved, the accumulator holds the sum, and the ancillas are clean
        on exit, so the caller can uncompute the whole addition by rewinding
        the journal.
        """
        width = len(target)
        if len(source) != width:
            raise ValueError("the two registers must be the same width")
        if len(ancillas) < width:
            raise ValueError(
                f"the adder needs {width} carry ancillas, got {len(ancillas)}"
            )
        carry = list(ancillas[:width])

        # Forward pass.  For each bit the carry ancilla receives the majority
        # of the two operands and the incoming carry, and the accumulator bit
        # receives the sum bit.
        for i in range(width):
            a = source[i]
            b = target[i]
            c = carry[i]
            previous = carry[i - 1] if i > 0 else None
            # The carry out is the majority of (a, b, carry in); the three
            # Toffolis all toggle the same target and their controls are
            # untouched, so their order does not matter.
            self.ccx(a, b, c)
            if previous is not None:
                self.ccx(a, previous, c)
                self.ccx(b, previous, c)
            # The sum bit is the XOR of the three inputs.
            self.cx(a, b)
            if previous is not None:
                self.cx(previous, b)

        if carry_out is not None:
            # Copy the final carry before the ancillas are cleaned up.
            self.cx(carry[width - 1], carry_out)

        # Backward pass: uncompute the carry ancillas while *keeping* the sum
        # bits in the accumulator.
        #
        # With the final sum bit s and the incoming carry c, the original
        # accumulator bit is y = s ^ a ^ c, and the carry ancilla holds
        #   maj(a, y, c) = a*y ^ a*c ^ y*c = a*s ^ a ^ a*c ^ s*c ^ c.
        # So the ancilla is cleared by XOR-ing that same expression, which
        # needs two Toffolis against the sum bit and two CNOTs.  Each bit is
        # undone in reverse order so the incoming carry is still available.
        for i in range(width - 1, -1, -1):
            a = source[i]
            b = target[i]
            c = carry[i]
            previous = carry[i - 1] if i > 0 else None
            self.ccx(a, b, c)
            if previous is not None:
                self.ccx(a, previous, c)
                self.ccx(b, previous, c)
            self.cx(a, c)
            if previous is not None:
                self.cx(previous, c)

    # -- reporting ----------------------------------------------------------
    def stats(self) -> Dict[str, Any]:
        """The counters that separate allocation from computation."""
        return {
            "pool": self.pool.name,
            "logical_units": self.pool.total_units,
            "state_description_bytes": self.pool.state_description_bytes(),
            "gates_executed": self.gates_applied,
            "gate_width_ops": getattr(self, "gate_width_ops", 0),
            "measurements": self.measurements,
            "units_touched": self.units_touched,
            "journal_length": len(self.trail),
            "journal_rolled_back_below": self._rolled_back_below,
        }