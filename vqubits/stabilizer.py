"""A stabilizer (Clifford) state backend.

A stabilizer state is described by ``n`` independent commuting generators, each
with eigenvalue ``+1``.  Storing the generators costs ``O(n^2)`` bytes instead
of the ``O(2^n)`` of a state vector, and the representation is *exact* for
Clifford circuits.

How it works
------------

Each generator is stored as a vector of per-qubit Pauli *characters* plus a
phase, so a generator is the operator ``i**phase`` times the tensor product of
its characters.  Two facts make the implementation tractable:

* The symplectic mask of a product is the XOR of the masks of the factors, so
  finding combinations of generators is GF(2) linear algebra over integers.
* The Clifford conjugation signs are derived numerically from the gate
  matrices in :mod:`vqubits.reps` rather than hand-written, so a wrong sign
  cannot hide in a table.

Measurement of ``Z`` on a qubit splits into two cases:

* Some generator anticommutes with ``Z`` there: the outcome is uniformly
  random, and the generator set is rebuilt so that the post-measurement state
  has the observed value.
* No generator anticommutes: the outcome is deterministic, and its value is
  read off the group element proportional to ``Z`` on that qubit.

A non-Clifford gate (for example ``T``) is refused rather than approximated.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .errors import ResourceLimitExceeded, UnsupportedOperation

__all__ = ["StabilizerState", "Generator", "STABILIZER_QUBIT_LIMIT"]

#: Character codes: 0 = I, 1 = X, 2 = Y, 3 = Z.
I, X, Y, Z = 0, 1, 2, 3

#: ``MUL_CHAR[a, b]`` is the character of the Pauli product ``a * b``.
MUL_CHAR = np.array(
    [
        [I, X, Y, Z],
        [X, I, Z, Y],
        [Y, Z, I, X],
        [Z, Y, X, I],
    ],
    dtype=np.uint8,
)

#: ``MUL_PHASE[a, b]`` is the power of ``i`` produced by ``a * b``.
MUL_PHASE = np.array(
    [
        [0, 0, 0, 0],
        [0, 0, 1, 3],
        [0, 3, 0, 1],
        [0, 1, 3, 0],
    ],
    dtype=np.int64,
)

#: Stabilizer tableaux above this many qubits are refused.
STABILIZER_QUBIT_LIMIT = 4096


class Generator:
    """One stabilizer generator.

    The operator is ``i**phase`` times the tensor product of the per-qubit
    Pauli characters.  Every generator of a valid state has eigenvalue ``+1``
    on the state it describes.
    """

    __slots__ = ("chars", "phase")

    def __init__(self, chars: np.ndarray, phase: int = 0) -> None:
        self.chars = chars.astype(np.uint8, copy=True)
        self.phase = int(phase) % 4

    def copy(self) -> "Generator":
        return Generator(self.chars, self.phase)

    def char_at(self, qubit: int) -> int:
        return int(self.chars[qubit])

    def has_x_part(self, qubit: int) -> bool:
        """True when the X component is set (the char is ``X`` or ``Y``).

        A Pauli with an X component on a qubit anticommutes with ``Z`` there.
        """
        return int(self.chars[qubit]) in (X, Y)

    def x_mask(self) -> int:
        """The mask of qubits whose character has an X component."""
        bits = np.zeros(self.chars.size, dtype=np.uint8)
        bits[(self.chars == X) | (self.chars == Y)] = 1
        return int.from_bytes(np.packbits(bits, bitorder="little").tobytes(), "little")

    def z_mask(self) -> int:
        """The mask of qubits whose character has a Z component."""
        bits = np.zeros(self.chars.size, dtype=np.uint8)
        bits[(self.chars == Z) | (self.chars == Y)] = 1
        return int.from_bytes(np.packbits(bits, bitorder="little").tobytes(), "little")

    def __repr__(self) -> str:
        labels = "IXYZ"
        parts = [
            f"{labels[int(c)]}{q}" for q, c in enumerate(self.chars) if int(c) != I
        ]
        body = "".join(parts) or "I"
        return f"i**{self.phase}*{body}" if self.phase else body


def _multiply(a: Generator, b: Generator) -> Generator:
    """The product of two generators, with phases tracked exactly."""
    chars = MUL_CHAR[a.chars, b.chars]
    phase = a.phase + b.phase + int(MUL_PHASE[a.chars, b.chars].sum())
    return Generator(chars, phase % 4)


def _multiply_many(generators: Sequence[Generator], mask: int) -> Generator:
    """The product of the generators selected by the bitmask ``mask``."""
    if mask == 0:
        return Generator(np.zeros(generators[0].chars.size, dtype=np.uint8), 0)
    product = None
    for index, gen in enumerate(generators):
        if (mask >> index) & 1:
            product = gen.copy() if product is None else _multiply(product, gen)
    assert product is not None
    return product


def _layout(x_mask: int, z_mask: int, qubit: int, n: int) -> int:
    """Pack a symplectic pair so that bit 0 is the X part of ``qubit``.

    The measurement of ``Z`` on ``qubit`` commutes with a generator exactly
    when the generator's X part there is unset, so putting that bit first
    makes the elimination below produce exactly the basis we need.
    """
    low = x_mask & ((1 << qubit) - 1)
    high = x_mask >> (qubit + 1)
    x_other = (low << 1) | (high << (qubit + 2))
    return (x_mask & 1) | (x_other << 1) | (z_mask << (n + 1))


def _solve_linear(rows: Sequence[int], target: int) -> Optional[int]:
    """Find a subset of ``rows`` whose XOR equals ``target``.

    Returns the subset as a bitmask over the row indices, or ``None`` when
    the target is not in the span.  This is Gaussian elimination over GF(2)
    with Python integers as the bit vectors.
    """
    pivots: Dict[int, Tuple[int, int]] = {}
    for index, value in enumerate(rows):
        row = value
        combo = 1 << index
        while row:
            position = row.bit_length() - 1
            if position not in pivots:
                pivots[position] = (row, combo)
                break
            prow, pcombo = pivots[position]
            row ^= prow
            combo ^= pcombo
    remainder = target
    combo = 0
    while remainder:
        position = remainder.bit_length() - 1
        if position not in pivots:
            return None
        prow, pcombo = pivots[position]
        remainder ^= prow
        combo ^= pcombo
    return combo


class StabilizerState:
    """A Clifford state described by its stabilizer generators.

    The state is the common ``+1`` eigenstate of the generators.  The
    canonical state ``|0...0>`` has the generators ``Z_0 .. Z_{n-1}``.
    """

    kind = "stabilizer"
    supports_entanglement = True

    def __init__(self, n: int) -> None:
        if n < 1:
            raise ValueError("a stabilizer state needs at least one qubit")
        if n > STABILIZER_QUBIT_LIMIT:
            raise ResourceLimitExceeded(
                f"a stabilizer tableau of {n} qubits is refused; the limit is "
                f"{STABILIZER_QUBIT_LIMIT}"
            )
        self._n = int(n)
        self.generators: List[Generator] = []
        for q in range(self._n):
            chars = np.zeros(self._n, dtype=np.uint8)
            chars[q] = Z
            self.generators.append(Generator(chars, 0))

    # -- introspection -----------------------------------------------------
    @property
    def n(self) -> int:
        return self._n

    def memory_bytes(self) -> int:
        return int(sum(g.chars.nbytes for g in self.generators)) + 64 * len(
            self.generators
        )

    def describe(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "n_qubits": self._n,
            "memory_bytes": self.memory_bytes(),
            "supports_entanglement": True,
            "is_family": False,
            "generators": len(self.generators),
        }

    def copy(self) -> "StabilizerState":
        other = StabilizerState.__new__(StabilizerState)
        other._n = self._n
        other.generators = [g.copy() for g in self.generators]
        return other

    def _check_qubit(self, q: int) -> None:
        if not 0 <= q < self._n:
            raise ValueError(f"qubit {q} out of range for {self._n} qubits")

    # -- gates -------------------------------------------------------------
    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        from .reps import CONJ_1Q, CONJ_2Q

        targets = list(targets)
        if gate in CONJ_1Q:
            if len(targets) != 1:
                raise ValueError(f"the {gate} gate takes one target")
            q = targets[0]
            self._check_qubit(q)
            table = CONJ_1Q[gate]
            for gen in self.generators:
                char = "IXYZ"[gen.char_at(q)]
                new_char, sign = table[char]
                if sign:
                    gen.phase = (gen.phase + 2) % 4
                gen.chars[q] = "IXYZ".index(new_char)
            return
        if gate in CONJ_2Q:
            if len(targets) != 2:
                raise ValueError(f"the {gate} gate takes two targets")
            a, b = targets
            self._check_qubit(a)
            self._check_qubit(b)
            table = CONJ_2Q[gate]
            for gen in self.generators:
                key = ("IXYZ"[gen.char_at(a)], "IXYZ"[gen.char_at(b)])
                new_a, new_b, sign = table[key]
                if sign:
                    gen.phase = (gen.phase + 2) % 4
                gen.chars[a] = "IXYZ".index(new_a)
                gen.chars[b] = "IXYZ".index(new_b)
            return
        if gate in ("rx", "ry", "rz", "t", "tdg"):
            raise UnsupportedOperation(
                f"the {gate} gate is not Clifford and cannot be applied exactly to "
                "a stabilizer state"
            )
        raise UnsupportedOperation(f"the stabilizer backend does not implement {gate!r}")

    # -- measurement -------------------------------------------------------
    def _anticommuting(self, qubit: int) -> bool:
        """True when some generator anticommutes with ``Z`` on ``qubit``."""
        return any(gen.has_x_part(qubit) for gen in self.generators)

    def measure(self, qubit: int, rng: np.random.Generator) -> int:
        """Measure ``qubit`` in the Z basis and collapse the state."""
        self._check_qubit(qubit)
        if self._anticommuting(qubit):
            bit = int(rng.integers(0, 2))
            self._collapse_onto(qubit, bit)
            return bit
        return self._deterministic_value(qubit)

    def _deterministic_value(self, qubit: int) -> int:
        """The definite Z value of ``qubit`` in this state."""
        n = self._n
        rows = []
        for gen in self.generators:
            rows.append(gen.x_mask() | (gen.z_mask() << n))
        combo = _solve_linear(rows, 1 << (n + qubit))
        if combo is None:
            raise UnsupportedOperation(
                "the tableau is not a consistent stabilizer state"
            )
        product = _multiply_many(self.generators, combo)
        # The product is the operator i**phase * Z on `qubit`; it has
        # eigenvalue +1 on the state, so the observed bit follows.
        return 1 if product.phase in (1, 3) else 0

    def _collapse_onto(self, qubit: int, bit: int) -> None:
        """Rebuild the generators for the post-measurement state.

        The post-measurement stabilizer group is generated by the elements of
        the old group that commute with ``Z`` on ``qubit``, together with
        ``(-1)**bit * Z`` itself.
        """
        commute: List[int] = []
        anticommute: List[int] = []
        for index, gen in enumerate(self.generators):
            if gen.has_x_part(qubit):
                anticommute.append(index)
            else:
                commute.append(index)
        if not anticommute:
            raise UnsupportedOperation("the qubit is not in a random eigenstate")
        rebuilt: List[Generator] = [self.generators[i] for i in commute]
        base = anticommute[0]
        for other in anticommute[1:]:
            rebuilt.append(_multiply(self.generators[base], self.generators[other]))
        # The new Z-type generator has eigenvalue +1 exactly when the observed
        # bit is zero.
        chars = np.zeros(self._n, dtype=np.uint8)
        chars[qubit] = Z
        rebuilt.append(Generator(chars, 0 if bit == 0 else 2))
        self.generators = rebuilt

    def probability_of_one(self, qubit: int, rng: np.random.Generator) -> float:
        """The probability that ``qubit`` is ``1`` (0, 1/2 or 1)."""
        if self._anticommuting(qubit):
            return 0.5
        return float(self._deterministic_value(qubit))

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        """Sample bit strings, collapsing a copy of the state for each shot."""
        qs = list(qubits)
        out = np.zeros((shots, len(qs)), dtype=np.uint8)
        for shot in range(shots):
            work = self.copy()
            for position, q in enumerate(qs):
                out[shot, position] = work.measure(q, rng)
        return out

    def collapse(self, qubits: Sequence[int], bits: Sequence[int]) -> None:
        """Project the state onto a measured outcome."""
        for q, bit in zip(list(qubits), list(bits)):
            if self._anticommuting(q):
                self._collapse_onto(q, int(bit))
            else:
                observed = self._deterministic_value(q)
                if observed != int(bit):
                    raise ValueError(
                        f"qubit {q} is deterministically {observed}; it cannot be "
                        f"collapsed to {int(bit)}"
                    )

    def to_dense(self) -> np.ndarray:
        """Materialise the state vector.

        The common ``+1`` eigenstate is obtained by projecting a basis vector
        onto the joint eigenspace.  The overall phase is fixed by the
        convention that the first non-zero amplitude is real and positive.
        """
        if self._n > 12:
            raise UnsupportedOperation(
                "materialising a stabilizer state is only practical for a "
                "handful of qubits"
            )
        size = 1 << self._n
        for seed in range(size):
            vector = np.zeros(size, dtype=np.complex128)
            vector[seed] = 1.0
            for gen in self.generators:
                vector = 0.5 * (vector + _apply_pauli(vector, gen))
            norm = float(np.sqrt(np.sum(np.abs(vector) ** 2)))
            if norm > 1e-9:
                out = vector / norm
                first = int(np.argmax(np.abs(out) > 1e-12))
                if out[first].real < 0 or (
                    abs(out[first].real) < 1e-15 and out[first].imag < 0
                ):
                    out = -out
                return out
        raise UnsupportedOperation(
            "the tableau does not describe a normalisable state"
        )


def _apply_pauli(vector: np.ndarray, gen: Generator) -> np.ndarray:
    """Apply a Pauli operator to a state vector."""
    n = gen.chars.size
    size = vector.size
    indices = np.arange(size)
    phase = np.ones(size, dtype=np.complex128)
    out_index = indices.copy()
    for q in range(n):
        char = int(gen.chars[q])
        if char == I:
            continue
        bit = (indices >> q) & 1
        if char == X:
            out_index = out_index ^ (1 << q)
        elif char == Z:
            phase = phase * np.where(bit == 1, -1.0, 1.0)
        else:  # Y
            out_index = out_index ^ (1 << q)
            phase = phase * np.where(bit == 1, -1j, 1j)
    multiplier = 1j ** gen.phase
    out = np.zeros(size, dtype=np.complex128)
    np.add.at(out, out_index, vector * phase * multiplier)
    return out
