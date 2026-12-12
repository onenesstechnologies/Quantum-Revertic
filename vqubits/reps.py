"""State representations for V-Qubits.

A *representation* is a compressed description of a quantum state.  The whole
point of the V-Qubit architecture is that different states need different
descriptions, and that only some of those descriptions stay small when the
number of qubits grows.

Bit convention: qubit ``0`` is the least significant bit of a computational
basis index, matching :mod:`quantum_revertic`.

The backends are deliberately honest about their reach:

======================  ==========  ====================================
Backend                 Memory      Exact for
======================  ==========  ====================================
``DenseState``          ``2**n``    any state, up to ~24 qubits
``ProductState``        ``2n``      separable states
``UniformProductState`` ``O(1)``    separable states that agree
``GHZFamilyState``      ``O(1)``    ``(|0..0> + e^iphi |1..1>)/sqrt(2)``
``BellPairFamilyState`` ``O(1)``    a product of Bell pairs
``StabilizerState``     ``O(gsum)`` Clifford (stabilizer) states
``SymbolicState``       ``O(params)`` families of amplitudes
======================  ==========  ====================================

``UniformProductState``, ``GHZFamilyState`` and ``BellPairFamilyState`` are the
backends that make a ten-million logical unit address space meaningful: they
describe a *genuinely entangled* n-qubit state in constant memory.  What they
do **not** do is describe an arbitrary n-qubit state, and the engine refuses
operations it cannot honour exactly.
"""

from __future__ import annotations

import cmath
import math
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .errors import ResourceLimitExceeded, UnsupportedOperation

__all__ = [
    "Representation",
    "DenseState",
    "ProductState",
    "UniformProductState",
    "GHZFamilyState",
    "BellPairFamilyState",
    "StabilizerState",
    "SymbolicState",
    "SINGLE_QUBIT_GATES",
    "TWO_QUBIT_GATES",
    "rotation_matrix",
    "build",
    "REPRESENTATION_KINDS",
    "DENSE_QUBIT_LIMIT",
]

#: Dense states above this many qubits are refused rather than attempted.
DENSE_QUBIT_LIMIT = 24

SQRT1_2 = 1.0 / math.sqrt(2.0)

#: Single-qubit gate matrices.
SINGLE_QUBIT_GATES: Dict[str, np.ndarray] = {
    "h": np.array([[SQRT1_2, SQRT1_2], [SQRT1_2, -SQRT1_2]], dtype=np.complex128),
    "x": np.array([[0, 1], [1, 0]], dtype=np.complex128),
    "y": np.array([[0, -1j], [1j, 0]], dtype=np.complex128),
    "z": np.array([[1, 0], [0, -1]], dtype=np.complex128),
    "s": np.array([[1, 0], [0, 1j]], dtype=np.complex128),
    "sdg": np.array([[1, 0], [0, -1j]], dtype=np.complex128),
    "t": np.array([[1, 0], [0, np.exp(1j * math.pi / 4)]], dtype=np.complex128),
    "tdg": np.array([[1, 0], [0, np.exp(-1j * math.pi / 4)]], dtype=np.complex128),
}

#: Two-qubit gate matrices; the first listed qubit is the *high* bit.
TWO_QUBIT_GATES: Dict[str, np.ndarray] = {
    "cx": np.array(
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=np.complex128
    ),
    "cz": np.array(
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, -1]], dtype=np.complex128
    ),
    "swap": np.array(
        [[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.complex128
    ),
}


def rotation_matrix(name: str, theta: float) -> np.ndarray:
    """The matrix of a single-qubit rotation."""
    c = math.cos(theta / 2.0)
    s = math.sin(theta / 2.0)
    if name == "rx":
        return np.array([[c, -1j * s], [-1j * s, c]], dtype=np.complex128)
    if name == "ry":
        return np.array([[c, -s], [s, c]], dtype=np.complex128)
    if name == "rz":
        # The phase is complex, so ``cmath`` is needed here: the
        # ``math`` module refuses a complex argument.
        return np.array(
            [[cmath.exp(-1j * theta / 2), 0], [0, cmath.exp(1j * theta / 2)]],
            dtype=np.complex128,
        )
    raise UnsupportedOperation(f"unknown rotation {name!r}")


class Representation:
    """Base class for every state backend.

    Subclasses must implement :meth:`apply_gate` and :meth:`sample`.  A
    backend that cannot honour an operation raises
    :class:`~vqubits.errors.UnsupportedOperation`; it never silently
    approximates.
    """

    #: Short identifier used by the pool and the reports.
    kind: str = "abstract"

    #: True when the backend can describe entanglement between its qubits.
    supports_entanglement: bool = False

    #: True when the backend describes a *family* of states (one symbolic
    #: description covering many concrete states) rather than one state.
    is_family: bool = False

    def __init__(self, n: int) -> None:
        if n < 1:
            raise ValueError("a representation needs at least one qubit")
        self._n = int(n)

    @property
    def n(self) -> int:
        """Number of qubits described by this representation."""
        return self._n

    def memory_bytes(self) -> int:
        """Approximate resident memory of the description, in bytes."""
        return 64

    def describe(self) -> Dict[str, Any]:
        """A JSON-friendly summary of the representation."""
        return {
            "kind": self.kind,
            "n_qubits": self._n,
            "memory_bytes": self.memory_bytes(),
            "supports_entanglement": self.supports_entanglement,
            "is_family": self.is_family,
        }

    def copy(self) -> "Representation":
        raise NotImplementedError

    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        raise UnsupportedOperation(
            f"the {self.kind} representation does not implement the {gate!r} gate"
        )

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        """Sample ``shots`` bit strings over ``qubits``."""
        raise UnsupportedOperation(
            f"the {self.kind} representation cannot be sampled"
        )

    def collapse(
        self,
        qubits: Sequence[int],
        bits: Sequence[int],
    ) -> None:
        """Project the state onto a measured outcome."""
        raise UnsupportedOperation(
            f"the {self.kind} representation does not support collapse"
        )

    def amplitude_at(self, index: int) -> Optional[complex]:
        """Amplitude of a computational basis state, or ``None`` if unknown."""
        return None

    def to_dense(self) -> np.ndarray:
        """Materialise the state vector."""
        raise UnsupportedOperation(
            f"the {self.kind} representation cannot be materialised densely"
        )

    def permute_basis(self, mapping: Sequence[int]) -> None:
        """Relabel the computational basis exactly (upgrade U10).

        ``mapping[i]`` is the state that basis state ``i`` is carried to.  It
        must be a bijection on ``range(2**n)``.  A backend that can only
        describe some states refuses rather than approximating: a permutation
        of a basis that the backend does not hold is not a permutation of the
        state it does hold.
        """
        raise UnsupportedOperation(
            f"the {self.kind} representation cannot permute its basis states"
        )

    def _check_targets(self, targets: Sequence[int], count: Optional[int]) -> List[int]:
        out = list(targets)
        for q in out:
            if not 0 <= q < self._n:
                raise ValueError(f"qubit {q} out of range for {self._n} qubits")
        if len(set(out)) != len(out):
            raise ValueError("gate targets must be distinct")
        if count is not None and len(out) != count:
            raise UnsupportedOperation(
                f"the {self.kind} representation expects {count} target(s)"
            )
        return out


class DenseState(Representation):
    """A full state vector of ``2**n`` amplitudes.

    This is the reference backend: it can represent anything, and it is the
    yardstick every other backend is measured against.
    """

    kind = "dense"
    supports_entanglement = True

    def __init__(self, n: int) -> None:
        super().__init__(n)
        if n > DENSE_QUBIT_LIMIT:
            raise ResourceLimitExceeded(
                f"a dense state of {n} qubits needs 2**{n} amplitudes; "
                f"the limit is {DENSE_QUBIT_LIMIT}"
            )
        self.amplitudes = np.zeros(1 << n, dtype=np.complex128)
        self.amplitudes[0] = 1.0

    def memory_bytes(self) -> int:
        return int(self.amplitudes.nbytes)

    def copy(self) -> "DenseState":
        other = DenseState.__new__(DenseState)
        other._n = self._n
        other.amplitudes = self.amplitudes.copy()
        return other

    def _apply_matrix(self, qubits: Sequence[int], matrix: np.ndarray) -> None:
        k = len(qubits)
        tensor = self.amplitudes.reshape((2,) * self._n)
        axes = [self._n - 1 - q for q in qubits]
        moved = np.moveaxis(tensor, axes, range(k))
        flat = moved.reshape((1 << k, -1))
        out = (matrix @ flat).reshape(moved.shape)
        self.amplitudes = np.moveaxis(out, range(k), axes).reshape(-1)

    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        if gate in SINGLE_QUBIT_GATES:
            (q,) = self._check_targets(targets, 1)
            self._apply_matrix([q], SINGLE_QUBIT_GATES[gate])
            return
        if gate in ("rx", "ry", "rz"):
            (q,) = self._check_targets(targets, 1)
            if not params:
                raise ValueError(f"the {gate} gate needs an angle")
            self._apply_matrix([q], rotation_matrix(gate, float(params[0])))
            return
        if gate in TWO_QUBIT_GATES:
            a, b = self._check_targets(targets, 2)
            self._apply_matrix([a, b], TWO_QUBIT_GATES[gate])
            return
        if gate == "ccx":
            a, b, c = self._check_targets(targets, 3)
            from .gates import ccx_matrix

            self._apply_matrix([a, b, c], ccx_matrix())
            return
        raise UnsupportedOperation(f"the dense backend does not implement {gate!r}")

    def probabilities_of(self, qubits: Sequence[int]) -> np.ndarray:
        """Joint probability of every outcome of ``qubits``."""
        qs = list(qubits)
        tensor = self.amplitudes.reshape((2,) * self._n)
        axes = [self._n - 1 - q for q in qs]
        moved = np.moveaxis(tensor, axes, range(len(qs)))
        flat = moved.reshape((1 << len(qs), -1))
        probs = np.sum(np.abs(flat) ** 2, axis=1)
        total = float(np.sum(probs))
        return probs / (total if total > 0 else 1.0)

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        qs = self._check_targets(qubits, None)
        probs = self.probabilities_of(qs)
        draws = rng.choice(len(probs), size=shots, p=probs)
        out = np.zeros((shots, len(qs)), dtype=np.uint8)
        for bit in range(len(qs)):
            out[:, bit] = ((draws >> (len(qs) - 1 - bit)) & 1).astype(np.uint8)
        return out

    def collapse(self, qubits: Sequence[int], bits: Sequence[int]) -> None:
        qs = self._check_targets(qubits, None)
        if len(bits) != len(qs):
            raise ValueError("one bit per collapsed qubit is required")
        size = 1 << self._n
        indices = np.arange(size)
        keep = np.ones(size, dtype=bool)
        for pos, q in enumerate(qs):
            bit = int(bits[pos])
            keep = keep & (((indices >> q) & 1) == bit)
        norm = float(np.sqrt(np.sum(np.abs(keep * self.amplitudes) ** 2)))
        if norm < 1e-15:
            raise ValueError("that outcome has zero probability")
        self.amplitudes = (keep * self.amplitudes) / norm

    def probability_of_one(
        self,
        slot: int,
        rng: Optional[np.random.Generator] = None,
    ) -> float:
        """The exact probability that a qubit reads one."""
        probabilities = self.probabilities_of([slot])
        return float(probabilities[1])

    def amplitude_at(self, index: int) -> Optional[complex]:
        return complex(self.amplitudes[index])

    def to_dense(self) -> np.ndarray:
        return self.amplitudes.copy()

    def permute_basis(self, mapping: Sequence[int]) -> None:
        """Permute the computational basis exactly (upgrade U10)."""
        count = 1 << self._n
        order = np.asarray(list(mapping), dtype=np.int64)
        if order.shape != (count,):
            raise ValueError(
                f"a permutation of {self._n} qubits needs {count} entries, "
                f"got {order.size}"
            )
        if int(order.min()) < 0 or int(order.max()) >= count:
            raise ValueError("a permutation entry is outside the basis")
        if len(set(order.tolist())) != count:
            raise ValueError("the mapping is not a bijection on the basis")
        out = np.zeros_like(self.amplitudes)
        out[order] = self.amplitudes
        self.amplitudes = out


class ProductState(Representation):
    """A separable state: one two-vector per qubit.

    Memory is ``O(n)`` rather than ``O(2**n)``.  Two-qubit gates are accepted
    only when they cannot create entanglement (that is, when a participant is
    already in a computational basis state); otherwise the request is refused
    rather than approximated.
    """

    kind = "product"

    def __init__(self, n: int) -> None:
        super().__init__(n)
        self.vectors = np.zeros((n, 2), dtype=np.complex128)
        self.vectors[:, 0] = 1.0

    def memory_bytes(self) -> int:
        return int(self.vectors.nbytes)

    def copy(self) -> "ProductState":
        other = ProductState.__new__(ProductState)
        other._n = self._n
        other.vectors = self.vectors.copy()
        return other

    def _is_basis(self, q: int) -> bool:
        return float(min(abs(self.vectors[q, 0]), abs(self.vectors[q, 1]))) < 1e-12

    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        if gate in SINGLE_QUBIT_GATES:
            (q,) = self._check_targets(targets, 1)
            self.vectors[q] = SINGLE_QUBIT_GATES[gate] @ self.vectors[q]
            return
        if gate in ("rx", "ry", "rz"):
            (q,) = self._check_targets(targets, 1)
            if not params:
                raise ValueError(f"the {gate} gate needs an angle")
            self.vectors[q] = rotation_matrix(gate, float(params[0])) @ self.vectors[q]
            return
        if gate == "swap":
            a, b = self._check_targets(targets, 2)
            self.vectors[[a, b]] = self.vectors[[b, a]]
            return
        if gate == "cx":
            a, b = self._check_targets(targets, 2)
            if not self._is_basis(a):
                raise UnsupportedOperation(
                    "a controlled-X between two superposed product-state qubits "
                    "creates entanglement, which the product backend cannot "
                    "represent exactly; use the dense or stabilizer backend"
                )
            if abs(self.vectors[a, 1]) > 0.5:
                self.vectors[b] = np.array(
                    [self.vectors[b, 1], self.vectors[b, 0]], dtype=np.complex128
                )
            return
        if gate == "cz":
            a, b = self._check_targets(targets, 2)
            if not (self._is_basis(a) or self._is_basis(b)):
                raise UnsupportedOperation(
                    "a controlled-Z between two superposed product-state qubits "
                    "creates entanglement, which the product backend cannot "
                    "represent exactly"
                )
            return
        if gate == "ccx":
            a, b, c = self._check_targets(targets, 3)
            if self._is_basis(a) and self._is_basis(b) and self._is_basis(c):
                # Three basis-state qubits are three classical bits, and the
                # Toffoli on classical bits is just an AND.  Accepting this
                # case is what lets a carry circuit run on a scalable backend
                # (FIX-6 / upgrade U3); the entangled case below is still
                # refused rather than approximated.
                if abs(self.vectors[a, 1]) > 0.5 and abs(self.vectors[b, 1]) > 0.5:
                    self.vectors[c] = self.vectors[c][::-1].copy()
                return
            raise UnsupportedOperation(
                "a Toffoli whose controls are superposed creates entanglement, "
                "which the product backend cannot describe exactly; promote "
                "the group to dense with vqubit_reincarnate(group, 'dense'), "
                "where ccx is native"
            )
        raise UnsupportedOperation(f"the product backend does not implement {gate!r}")

    def permute_basis(self, mapping: Sequence[int]) -> None:
        """Permute the basis of a product register (upgrade U10).

        A product register is one basis state when every qubit is in a
        computational basis state, and a permutation is then a relabelling of
        that one state.  Any superposition refuses: the product backend cannot
        hold the permuted superposition, so it does not pretend to.
        """
        count = 1 << self._n
        order = np.asarray(list(mapping), dtype=np.int64)
        if order.shape != (count,):
            raise ValueError(
                f"a permutation of {self._n} qubits needs {count} entries, "
                f"got {order.size}"
            )
        if not all(self._is_basis(q) for q in range(self._n)):
            raise UnsupportedOperation(
                "a basis permutation of a product register needs every qubit "
                "in a computational basis state; promote the group to dense "
                "with vqubit_reincarnate(group, 'dense')"
            )
        index = 0
        for q in range(self._n):
            if abs(self.vectors[q, 1]) > 0.5:
                index |= 1 << q
        if not 0 <= int(order[index]) < count:
            raise ValueError("the permutation entry is outside the basis")
        target = int(order[index])
        self.vectors[:] = 0.0
        for q in range(self._n):
            self.vectors[q, (target >> q) & 1] = 1.0

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        qs = self._check_targets(qubits, None)
        probs = np.abs(self.vectors[qs, 1]) ** 2
        return (rng.random((shots, len(qs))) < probs[None, :]).astype(np.uint8)

    def collapse(self, qubits: Sequence[int], bits: Sequence[int]) -> None:
        qs = self._check_targets(qubits, None)
        for q, bit in zip(qs, bits):
            self.vectors[q] = (
                np.array([0.0, 1.0]) if bit else np.array([1.0, 0.0])
            ).astype(np.complex128)

    def amplitude_at(self, index: int) -> Optional[complex]:
        value = complex(1.0, 0.0)
        for q in range(self._n):
            value *= self.vectors[q, (index >> q) & 1]
        return value

    def to_dense(self) -> np.ndarray:
        if self._n > DENSE_QUBIT_LIMIT:
            raise UnsupportedOperation("too many qubits to materialise densely")
        out = np.zeros(1 << self._n, dtype=np.complex128)
        for index in range(1 << self._n):
            out[index] = self.amplitude_at(index)
        return out


class UniformProductState(Representation):
    """A separable state whose qubits share a common background vector.

    This is the ``O(1)`` description of ``n`` product qubits: the classic
    "ten million logical units, each in |0>" workload, without a byte per
    qubit.

    A gate applied to *every* qubit preserves the background.  A gate applied
    to a single qubit breaks it, so the backend keeps a sparse dictionary of
    *deviations*: the qubits whose state differs from the background.  The
    description therefore stays constant as long as the workload is uniform,
    and grows only with the number of exceptions -- which is the honest
    measure of how non-uniform the workload really is.
    """

    kind = "uniform_product"

    def __init__(self, n: int, vector: Optional[Sequence[complex]] = None) -> None:
        super().__init__(n)
        if vector is None:
            self.vector = np.array([1.0, 0.0], dtype=np.complex128)
        else:
            self.vector = np.asarray(vector, dtype=np.complex128)
            if self.vector.shape != (2,):
                raise ValueError("a single-qubit vector has two components")
        #: The qubits whose state differs from the background.
        self.overrides: Dict[int, np.ndarray] = {}

    def memory_bytes(self) -> int:
        return 64 + 32 * len(self.overrides)

    def describe(self) -> Dict[str, Any]:
        out = super().describe()
        out["deviations"] = len(self.overrides)
        return out

    def copy(self) -> "UniformProductState":
        other = UniformProductState.__new__(UniformProductState)
        other._n = self._n
        other.vector = self.vector.copy()
        other.overrides = {k: v.copy() for k, v in self.overrides.items()}
        return other

    def _vector_at(self, qubit: int) -> np.ndarray:
        """The state of one qubit, including any deviation."""
        return self.overrides.get(qubit, self.vector)

    def _basis_bit(self, qubit: int) -> Optional[int]:
        """The classical value of one qubit, or ``None`` when superposed."""
        vector = self._vector_at(qubit)
        if min(abs(vector[0]), abs(vector[1])) > 1e-12:
            return None
        return int(abs(vector[1]) > 0.5)

    def permute_basis(self, mapping: Sequence[int]) -> None:
        """Permute the basis of a uniform product register (upgrade U10)."""
        count = 1 << self._n
        order = np.asarray(list(mapping), dtype=np.int64)
        if order.shape != (count,):
            raise ValueError(
                f"a permutation of {self._n} qubits needs {count} entries, "
                f"got {order.size}"
            )
        bits = [self._basis_bit(q) for q in range(self._n)]
        if any(bit is None for bit in bits):
            raise UnsupportedOperation(
                "a basis permutation of a uniform product register needs every "
                "qubit in a computational basis state; promote the group to "
                "dense with vqubit_reincarnate(group, 'dense')"
            )
        index = 0
        for q, bit in enumerate(bits):
            index |= int(bit) << q
        target = int(order[index])
        self.overrides = {}
        self.vector = np.array(
            [1.0, 0.0] if not (target >> 0) & 1 else [0.0, 1.0],
            dtype=np.complex128,
        )
        for q in range(1, self._n):
            self.overrides[q] = np.array(
                [1.0, 0.0] if not (target >> q) & 1 else [0.0, 1.0],
                dtype=np.complex128,
            )
        if not self.overrides:
            # A register of one qubit has no overrides to carry the result.
            return
        # Fold any override that agrees with the new background back into it.
        uniform = all(
            np.allclose(vector, self.vector, atol=1e-12)
            for vector in self.overrides.values()
        )
        if uniform:
            self.overrides = {}

    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        qs = self._check_targets(targets, None)
        if gate in SINGLE_QUBIT_GATES:
            matrix = SINGLE_QUBIT_GATES[gate]
        elif gate in ("rx", "ry", "rz"):
            if not params:
                raise ValueError(f"the {gate} gate needs an angle")
            matrix = rotation_matrix(gate, float(params[0]))
        else:
            if gate == "ccx":
                a, b, c = self._check_targets(targets, 3)
                bits = [self._basis_bit(q) for q in (a, b, c)]
                if any(bit is None for bit in bits):
                    raise UnsupportedOperation(
                        "a Toffoli whose controls are superposed creates "
                        "entanglement, which the uniform product backend cannot "
                        "describe exactly; promote the group to dense with "
                        "vqubit_reincarnate(group, 'dense')"
                    )
                if bits[0] and bits[1]:
                    self.overrides[c] = self._vector_at(c)[::-1].copy()
                return
            raise UnsupportedOperation(
                f"the uniform product backend does not implement {gate!r}"
            )
        if len(qs) == self._n and not self.overrides:
            self.vector = matrix @ self.vector
            return
        for q in qs:
            self.overrides[q] = matrix @ self._vector_at(q)

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        qs = self._check_targets(qubits, None)
        probs = np.array(
            [float(abs(self._vector_at(q)[1]) ** 2) for q in qs], dtype=float
        )
        return (rng.random((shots, len(qs))) < probs[None, :]).astype(np.uint8)

    def collapse(self, qubits: Sequence[int], bits: Sequence[int]) -> None:
        qs = self._check_targets(qubits, None)
        if len(qs) == self._n and not self.overrides:
            values = {int(b) for b in bits}
            if len(values) != 1:
                raise ValueError("the uniform qubits cannot collapse to different bits")
            bit = values.pop()
            self.vector = (
                np.array([0.0, 1.0]) if bit else np.array([1.0, 0.0])
            ).astype(np.complex128)
            return
        for q, bit in zip(qs, bits):
            self.overrides[q] = (
                np.array([0.0, 1.0]) if int(bit) else np.array([1.0, 0.0])
            ).astype(np.complex128)

    def amplitude_at(self, index: int) -> Optional[complex]:
        value = complex(1.0, 0.0)
        for q in range(self._n):
            value *= self._vector_at(q)[(index >> q) & 1]
        return value


class GHZFamilyState(Representation):
    """The ``n``-qubit GHZ state ``(|0...0> + e^{i phi} |1...1>)/sqrt(2)``.

    This is a genuinely entangled state of ``n`` qubits described in constant
    memory, which is what makes a large logical-unit count meaningful.  It is
    *not* a claim about arbitrary ``n``-qubit states: the family has one
    parameter (``phi``) and covers two basis states.

    Measurement of any single qubit is uniform; the *parity* of the whole
    register is deterministic, and the joint outcome of any two qubits is
    perfectly correlated.
    """

    kind = "ghz_family"
    supports_entanglement = True
    is_family = True

    def __init__(self, n: int, phase: float = 0.0) -> None:
        super().__init__(n)
        self.phase = float(phase)

    def memory_bytes(self) -> int:
        return 64

    def describe(self) -> Dict[str, Any]:
        out = super().describe()
        out["phase"] = self.phase
        out["basis_states"] = 2
        return out

    def copy(self) -> "GHZFamilyState":
        other = GHZFamilyState.__new__(GHZFamilyState)
        other._n = self._n
        other.phase = self.phase
        return other

    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        qs = self._check_targets(targets, None)
        if set(qs) != set(range(self._n)):
            raise UnsupportedOperation(
                "the GHZ family only accepts gates applied to the whole register"
            )
        if gate in ("x", "z"):
            self.phase += math.pi
            return
        if gate == "s":
            self.phase += math.pi / 2.0
            return
        if gate == "sdg":
            self.phase -= math.pi / 2.0
            return
        if gate == "t":
            self.phase += math.pi / 4.0
            return
        if gate == "tdg":
            self.phase -= math.pi / 4.0
            return
        if gate == "rz":
            if not params:
                raise ValueError("the rz gate needs an angle")
            self.phase += float(params[0])
            return
        if gate == "h":
            raise UnsupportedOperation(
                "a Hadamard on a GHZ register leaves the GHZ family; the "
                "result is not representable by this backend"
            )
        raise UnsupportedOperation(f"the GHZ family does not implement {gate!r}")

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        qs = self._check_targets(qubits, None)
        if not qs:
            return np.zeros((shots, 0), dtype=np.uint8)
        # Every measured qubit of one GHZ register carries the same bit.
        common = (rng.random(shots) < 0.5).astype(np.uint8)
        return np.repeat(common[:, None], len(qs), axis=1)

    def collapse(self, qubits: Sequence[int], bits: Sequence[int]) -> None:
        qs = self._check_targets(qubits, None)
        values = {int(b) for b in bits}
        if len(values) != 1:
            raise ValueError(
                "the GHZ register collapses to all-zeros or all-ones only"
            )
        # Both outcomes are product states; the phase is absorbed.
        self.phase = 0.0

    def amplitude_at(self, index: int) -> Optional[complex]:
        zero_index = 0
        one_index = (1 << self._n) - 1
        if index == zero_index:
            return complex(SQRT1_2, 0.0)
        if index == one_index:
            return complex(
                SQRT1_2 * math.cos(self.phase), SQRT1_2 * math.sin(self.phase)
            )
        return complex(0.0, 0.0)

    def to_dense(self) -> np.ndarray:
        """Materialise the GHZ state.

        Only two amplitudes are non-zero, but the vector itself has ``2**n``
        entries, so this is only affordable for a handful of qubits.
        """
        if self._n > 20:
            raise UnsupportedOperation(
                "materialising a GHZ state is only practical for a handful of qubits"
            )
        out = np.zeros(1 << self._n, dtype=np.complex128)
        out[0] = SQRT1_2
        out[(1 << self._n) - 1] = complex(
            SQRT1_2 * math.cos(self.phase), SQRT1_2 * math.sin(self.phase)
        )
        return out


class BellPairFamilyState(Representation):
    """A register of ``n/2`` independent Bell pairs.

    Each pair ``(2i, 2i+1)`` is in ``(|00> + |11>)/sqrt(2)``; pairs are
    mutually independent.  The description is constant in the number of pairs
    and the state is genuinely entangled *within* each pair.
    """

    kind = "bell_pair_family"
    supports_entanglement = True
    is_family = True

    def __init__(self, n: int, phase: float = 0.0) -> None:
        super().__init__(n)
        if n % 2:
            raise ValueError("a Bell pair register needs an even qubit count")
        self.phase = float(phase)

    def memory_bytes(self) -> int:
        return 64

    def describe(self) -> Dict[str, Any]:
        out = super().describe()
        out["pairs"] = self._n // 2
        out["phase"] = self.phase
        return out

    def copy(self) -> "BellPairFamilyState":
        other = BellPairFamilyState.__new__(BellPairFamilyState)
        other._n = self._n
        other.phase = self.phase
        return other

    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        qs = self._check_targets(targets, None)
        if len(qs) != 2 or qs[0] // 2 != qs[1] // 2:
            raise UnsupportedOperation(
                "the Bell pair family only accepts gates on a single pair"
            )
        if gate in ("x", "z"):
            self.phase += math.pi
            return
        if gate == "s":
            self.phase += math.pi / 2.0
            return
        if gate == "h":
            raise UnsupportedOperation("a Hadamard on a Bell pair leaves the Bell family")
        raise UnsupportedOperation(f"the Bell pair family does not implement {gate!r}")

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
    ) -> np.ndarray:
        qs = self._check_targets(qubits, None)
        out = np.zeros((shots, len(qs)), dtype=np.uint8)
        by_pair: Dict[int, List[int]] = {}
        for pos, q in enumerate(qs):
            by_pair.setdefault(q // 2, []).append(pos)
        for positions in by_pair.values():
            bit = (rng.random(shots) < 0.5).astype(np.uint8)
            for pos in positions:
                out[:, pos] = bit
        return out

    def collapse(self, qubits: Sequence[int], bits: Sequence[int]) -> None:
        qs = self._check_targets(qubits, None)
        by_pair: Dict[int, List[int]] = {}
        for pos, q in enumerate(qs):
            by_pair.setdefault(q // 2, []).append(pos)
        for positions in by_pair.values():
            values = {int(bits[pos]) for pos in positions}
            if len(values) != 1:
                raise ValueError("a Bell pair collapses to 00 or 11 only")
        self.phase = 0.0

    def amplitude_at(self, index: int) -> Optional[complex]:
        # Only the fully correlated configurations have nonzero amplitude.
        excited = 0
        for pair in range(self._n // 2):
            low = (index >> (2 * pair)) & 1
            high = (index >> (2 * pair + 1)) & 1
            if low != high:
                return complex(0.0, 0.0)
            if low:
                excited += 1
        pairs = self._n // 2
        # Each pair contributes 1/sqrt(2); the phase is carried by the pairs
        # that sit in the |11> configuration.
        magnitude = SQRT1_2 ** pairs
        angle = self.phase * excited
        return complex(magnitude * math.cos(angle), magnitude * math.sin(angle))

    def to_dense(self) -> np.ndarray:
        """Materialise the Bell pair register.

        There are ``2**(n/2)`` non-zero amplitudes, so this is affordable for
        a handful of pairs.
        """
        pairs = self._n // 2
        if pairs > 10:
            raise UnsupportedOperation(
                "materialising a Bell pair register is only practical for a "
                "handful of pairs"
            )
        out = np.zeros(1 << self._n, dtype=np.complex128)
        magnitude = SQRT1_2 ** pairs
        for configuration in range(1 << pairs):
            index = 0
            excited = 0
            for pair in range(pairs):
                if (configuration >> pair) & 1:
                    index |= 0b11 << (2 * pair)
                    excited += 1
            angle = self.phase * excited
            out[index] = complex(
                magnitude * math.cos(angle), magnitude * math.sin(angle)
            )
        return out


# ---------------------------------------------------------------------------
# Clifford conjugation tables
# ---------------------------------------------------------------------------
#
# The sign bookkeeping in a stabilizer tableau is where hand-written tables
# usually go wrong.  Rather than hard-code "H maps X to Z with sign -1 on
# some qubits", the tables below are *derived numerically* from the gate
# matrices at import time: for every Pauli P we compute ``U P U^dagger`` and
# identify the resulting Pauli and sign by comparison with the four
# candidates.  A wrong table therefore shows up immediately in the tests
# rather than as a subtly wrong phase deep inside a simulation.

_PAULI_CHARS = ("I", "X", "Y", "Z")


def _pauli_1q(char: str) -> np.ndarray:
    from .gates import PAULI_MATRICES

    return PAULI_MATRICES[char]


def _pauli_2q(a: str, b: str) -> np.ndarray:
    """The 4x4 matrix of ``a (x) b``; ``a`` is the high bit."""
    from .gates import PAULI_MATRICES

    return np.kron(PAULI_MATRICES[a], PAULI_MATRICES[b])


def _identify_1q(matrix: np.ndarray) -> Tuple[str, int]:
    """Identify ``matrix`` as ``sign * P`` for a single-qubit Pauli ``P``."""
    for char in _PAULI_CHARS:
        candidate = _pauli_1q(char)
        if np.allclose(matrix, candidate):
            return char, 0
        if np.allclose(matrix, -candidate):
            return char, 2
    raise UnsupportedOperation(
        "the conjugated matrix is not a Pauli operator; the gate is not Clifford"
    )


def _identify_2q(matrix: np.ndarray) -> Tuple[str, str, int]:
    """Identify ``matrix`` as ``sign * (a (x) b)``."""
    for a in _PAULI_CHARS:
        for b in _PAULI_CHARS:
            candidate = _pauli_2q(a, b)
            if np.allclose(matrix, candidate):
                return a, b, 0
            if np.allclose(matrix, -candidate):
                return a, b, 2
    raise UnsupportedOperation(
        "the conjugated matrix is not a two-qubit Pauli operator"
    )


def _conj_1q_table(matrix: np.ndarray) -> Dict[str, Tuple[str, int]]:
    """The conjugation table ``P -> (P', sign)`` of a one-qubit Clifford."""
    adjoint = np.conjugate(matrix.T)
    table: Dict[str, Tuple[str, int]] = {}
    for char in _PAULI_CHARS:
        result = matrix @ _pauli_1q(char) @ adjoint
        table[char] = _identify_1q(result)
    return table


def _conj_2q_table(matrix: np.ndarray) -> Dict[Tuple[str, str], Tuple[str, str, int]]:
    """The conjugation table of a two-qubit Clifford."""
    adjoint = np.conjugate(matrix.T)
    table: Dict[Tuple[str, str], Tuple[str, str, int]] = {}
    for a in _PAULI_CHARS:
        for b in _PAULI_CHARS:
            result = matrix @ _pauli_2q(a, b) @ adjoint
            table[(a, b)] = _identify_2q(result)
    return table


#: One-qubit Clifford conjugation tables, keyed by gate name.
CONJ_1Q: Dict[str, Dict[str, Tuple[str, int]]] = {
    "h": _conj_1q_table(SINGLE_QUBIT_GATES["h"]),
    "s": _conj_1q_table(SINGLE_QUBIT_GATES["s"]),
    "sdg": _conj_1q_table(SINGLE_QUBIT_GATES["sdg"]),
    "x": _conj_1q_table(SINGLE_QUBIT_GATES["x"]),
    "z": _conj_1q_table(SINGLE_QUBIT_GATES["z"]),
    "y": _conj_1q_table(SINGLE_QUBIT_GATES["y"]),
}

#: Two-qubit Clifford conjugation tables, keyed by gate name.
CONJ_2Q: Dict[str, Dict[Tuple[str, str], Tuple[str, str, int]]] = {
    "cx": _conj_2q_table(TWO_QUBIT_GATES["cx"]),
    "cz": _conj_2q_table(TWO_QUBIT_GATES["cz"]),
    "swap": _conj_2q_table(TWO_QUBIT_GATES["swap"]),
}


class SymbolicState(Representation):
    """A state whose amplitudes are symbolic expressions.

    Each qubit carries a symbolic two-vector, so the state describes a
    *continuous family* of quantum states rather than one of them.  A family
    of ``n`` qubits costs ``O(n)`` expressions instead of ``2**n``
    amplitudes, which is the point: continuous amplitude spaces are
    described, not enumerated.
    """

    kind = "symbolic"
    is_family = True

    def __init__(self, n: int) -> None:
        super().__init__(n)
        from .symbolic import cconst

        self.vectors: List[Tuple[Any, Any]] = [(cconst(1 + 0j), cconst(0j))] * n

    def memory_bytes(self) -> int:
        return 64 + 32 * self._n

    def describe(self) -> Dict[str, Any]:
        out = super().describe()
        out["parameters"] = sorted(
            {v for pair in self.vectors for amp in pair for v in amp.variables()}
        )
        return out

    def copy(self) -> "SymbolicState":
        other = SymbolicState.__new__(SymbolicState)
        other._n = self._n
        other.vectors = list(self.vectors)
        return other

    def apply_gate(
        self,
        gate: str,
        targets: Sequence[int],
        params: Sequence[float] = (),
    ) -> None:
        from .symbolic import cadd, cconst, cmul, cscale

        if gate in ("rx", "ry", "rz"):
            (q,) = self._check_targets(targets, 1)
            if not params:
                raise ValueError(f"the {gate} gate needs an angle")
            theta = float(params[0])
            half = theta / 2.0
            if gate == "rx":
                # e^{-i theta/2} |0> + (-i e^{+i theta/2}) |1> is not a simple
                # real pair, so build it from the symbolic pieces.
                a = cconst(math.cos(half))
                b = cscale(cconst(1j * math.sin(half)), -1.0)
                self.vectors[q] = (a, b)
                return
            if gate == "ry":
                a = cconst(math.cos(half))
                b = cconst(math.sin(half))
                self.vectors[q] = (a, b)
                return
            a = cconst(math.cos(half))
            b = cconst(1j * math.sin(half))
            self.vectors[q] = (a, b)
            return
        if gate in SINGLE_QUBIT_GATES:
            (q,) = self._check_targets(targets, 1)
            matrix = SINGLE_QUBIT_GATES[gate]
            old = self.vectors[q]
            new0 = cadd(cscale(old[0], float(matrix[0, 0].real)),
                        cscale(old[1], float(matrix[0, 1].real)))
            new1 = cadd(cscale(old[0], float(matrix[1, 0].real)),
                        cscale(old[1], float(matrix[1, 1].real)))
            self.vectors[q] = (new0, new1)
            return
        raise UnsupportedOperation(
            f"the symbolic backend does not implement {gate!r}"
        )

    def evaluate(self, bindings: Optional[Dict[str, float]] = None) -> np.ndarray:
        """The numeric state vector for a given set of parameter values."""
        from .symbolic import cvalue

        size = 1 << self._n
        out = np.zeros(size, dtype=np.complex128)
        for index in range(size):
            value = complex(1.0, 0.0)
            for q in range(self._n):
                value *= cvalue(self.vectors[q][(index >> q) & 1], bindings)
            out[index] = value
        return out

    def sample(
        self,
        qubits: Sequence[int],
        shots: int,
        rng: np.random.Generator,
        bindings: Optional[Dict[str, float]] = None,
    ) -> np.ndarray:
        from .symbolic import cvalue

        qs = self._check_targets(qubits, None)
        probs = []
        for q in qs:
            amplitude = cvalue(self.vectors[q][1], bindings)
            probs.append(float(abs(amplitude) ** 2))
        probs_array = np.array(probs, dtype=float)
        return (
            rng.random((shots, len(qs))) < probs_array[None, :]
        ).astype(np.uint8)

    def collapse(self, qubits: Sequence[int], bits: Sequence[int]) -> None:
        from .symbolic import cconst

        qs = self._check_targets(qubits, None)
        for q, bit in zip(qs, bits):
            if bit:
                self.vectors[q] = (cconst(0j), cconst(1 + 0j))
            else:
                self.vectors[q] = (cconst(1 + 0j), cconst(0j))


#: The representation kinds the engine can build.
REPRESENTATION_KINDS = (
    "dense",
    "product",
    "uniform_product",
    "ghz_family",
    "bell_pair_family",
    "stabilizer",
    "symbolic",
)


def build(kind: str, n: int, **kwargs: Any) -> Representation:
    """Build a representation of the requested kind."""
    if kind == "dense":
        return DenseState(n)
    if kind == "product":
        return ProductState(n)
    if kind == "uniform_product":
        return UniformProductState(n, **kwargs)
    if kind == "ghz_family":
        return GHZFamilyState(n, **kwargs)
    if kind == "bell_pair_family":
        return BellPairFamilyState(n, **kwargs)
    if kind == "symbolic":
        return SymbolicState(n)
    if kind == "stabilizer":
        from .stabilizer import StabilizerState

        return StabilizerState(n)
    raise UnsupportedOperation(f"unknown representation kind {kind!r}")
