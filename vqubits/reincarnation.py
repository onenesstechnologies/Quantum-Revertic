"""Capability 04 -- computational reincarnation.

A V-Qubit may migrate its program and its mathematical state between
supported representations without losing its identity or its execution
history.  The point is not that the state changes -- it must not -- but that
the *description* of the state changes while the mathematics stays identical.

The distinction is the whole point of this module.  Two things are tracked:

**Identity**
    A V-Qubit's identity is its address in the pool, its group, and its
    history.  A reincarnation never changes any of them.

**Representation**
    The backend that holds the state.  A reincarnation replaces the backend
    and then *proves* that the mathematics did not change, by comparing the
    state descriptions rather than by assuming it.

A migration that cannot be proven faithful is refused.  The engine will not
trade a wrong answer for a cheap one.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .errors import RepresentationMismatch, UnsupportedOperation
from .fusion import state_digest
from .pool import VQubit, VQubitGroup
from .reps import (
    BellPairFamilyState,
    DenseState,
    GHZFamilyState,
    ProductState,
    Representation,
    UniformProductState,
    build,
)
from .stabilizer import StabilizerState

__all__ = [
    "ReincarnationRecord",
    "reincarnate",
    "supported_migrations",
    "verify_faithful",
]


#: The migrations the engine knows how to perform.
#:
#: Every compressed backend can be promoted back to dense as well as built
#: from it (FIX-5).  The six one-way entries were a real limitation: a group
#: that had been reincarnated into a product register could never be
#: promoted again, so a gate that the compressed backend refuses could not be
#: run at all.  The two family backends (GHZ, Bell pairs) are deliberately
#: *not* listed: a family describes many states at once, so materialising one
#: member is not a faithful migration and is refused rather than faked.
_MIGRATIONS: Dict[Tuple[str, str], str] = {
    ("dense", "product"): "dense_to_product",
    ("dense", "uniform_product"): "dense_to_uniform_product",
    ("dense", "ghz_family"): "dense_to_ghz_family",
    ("dense", "bell_pair_family"): "dense_to_bell_pair_family",
    ("dense", "stabilizer"): "dense_to_stabilizer",
    ("dense", "symbolic"): "dense_to_symbolic",
    ("product", "dense"): "product_to_dense",
    ("product", "uniform_product"): "product_to_uniform_product",
    ("uniform_product", "dense"): "uniform_product_to_dense",
    ("uniform_product", "product"): "uniform_product_to_product",
    ("stabilizer", "dense"): "stabilizer_to_dense",
    ("symbolic", "dense"): "symbolic_to_dense",
}


def supported_migrations() -> List[Dict[str, str]]:
    """The migrations this engine can perform."""
    return [
        {"from": source, "to": target, "kind": kind}
        for (source, target), kind in sorted(_MIGRATIONS.items())
    ]


@dataclass
class ReincarnationRecord:
    """The provenance of one reincarnation."""

    identifier: str
    created: float
    group: str
    group_start: int
    group_length: int
    from_kind: str
    to_kind: str
    faithful: bool
    verified: bool
    digest_before: str
    digest_after: str
    history_length: int
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "id": self.identifier,
            "created": self.created,
            "group": self.group,
            "group_start": self.group_start,
            "group_length": self.group_length,
            "from_kind": self.from_kind,
            "to_kind": self.to_kind,
            "faithful": self.faithful,
            "verified": self.verified,
            "digest_before": self.digest_before,
            "digest_after": self.digest_after,
            "history_length": self.history_length,
            "detail": dict(self.detail),
        }


def _is_separable(amplitudes: np.ndarray, n: int) -> bool:
    """True when the state is a tensor product of single-qubit states.

    A state is separable exactly when, for every qubit, the matrix formed
    by that qubit's bit and the remaining bits has rank one.
    """
    tensor = amplitudes.reshape((2,) * n)
    for qubit in range(n):
        moved = np.moveaxis(tensor, n - 1 - qubit, 0)
        reduced = moved.reshape(2, -1)
        if np.linalg.matrix_rank(reduced, tol=1e-9) > 1:
            return False
    return True


def _factor_product(amplitudes: np.ndarray, n: int) -> np.ndarray:
    """The per-qubit vectors of a separable state.

    For each qubit the state tensor is moved so that the qubit's bit is
    the leading axis; the resulting ``2 x 2**(n-1)`` matrix has the form
    ``psi_qubit * conj(rest)``, so its first left singular vector gives
    that qubit's amplitude.
    """
    vectors = np.zeros((n, 2), dtype=np.complex128)
    tensor = amplitudes.reshape((2,) * n)
    for qubit in range(n):
        moved = np.moveaxis(tensor, n - 1 - qubit, 0)
        reduced = moved.reshape(2, -1)
        u, s, _ = np.linalg.svd(reduced)
        if len(s) > 1 and s[1] > 1e-9:
            raise UnsupportedOperation("the state is not separable")
        amplitude = u[:, 0] * s[0]
        vectors[qubit, 0] = amplitude[0]
        vectors[qubit, 1] = amplitude[1]
    # Fix the global phase convention on the first qubit.
    if abs(vectors[0, 0]) > 1e-12:
        phase = vectors[0, 0] / abs(vectors[0, 0])
        vectors[0] = vectors[0] / phase
    return vectors


def _dense_to_product(dense: DenseState) -> ProductState:
    if not _is_separable(dense.amplitudes, dense.n):
        raise UnsupportedOperation(
            "the state is entangled, so the product representation cannot "
            "describe it exactly"
        )
    product = ProductState(dense.n)
    product.vectors = _factor_product(dense.amplitudes, dense.n)
    return product


def _dense_to_uniform(dense: DenseState) -> UniformProductState:
    if not _is_separable(dense.amplitudes, dense.n):
        raise UnsupportedOperation(
            "the state is entangled, so the uniform product representation "
            "cannot describe it exactly"
        )
    vectors = _factor_product(dense.amplitudes, dense.n)
    uniform = UniformProductState(dense.n)
    reference = vectors[0]
    uniform.vector = reference
    for qubit in range(dense.n):
        if not np.allclose(vectors[qubit], reference, atol=1e-9):
            uniform.overrides[qubit] = vectors[qubit]
    return uniform


def _dense_to_ghz(dense: DenseState) -> GHZFamilyState:
    n = dense.n
    one_index = (1 << n) - 1
    others = [
        index
        for index, amplitude in enumerate(dense.amplitudes)
        if index not in (0, one_index) and abs(amplitude) > 1e-9
    ]
    if others:
        raise UnsupportedOperation(
            "the state is not in the GHZ family: it has support outside "
            "|0..0> and |1..1>"
        )
    zero = dense.amplitudes[0]
    one = dense.amplitudes[one_index]
    if abs(abs(zero) - 1 / np.sqrt(2)) > 1e-9:
        raise UnsupportedOperation(
            "the state is not in the GHZ family: the two amplitudes are not "
            "equal in magnitude"
        )
    ghz = GHZFamilyState(n)
    ghz.phase = float(np.angle(one / zero)) if abs(zero) > 1e-12 else 0.0
    return ghz


def _dense_to_bell(dense: DenseState) -> BellPairFamilyState:
    n = dense.n
    if n % 2:
        raise UnsupportedOperation(
            "a Bell pair register needs an even number of qubits"
        )
    bell = BellPairFamilyState(n)
    dense_bell = bell.to_dense()
    overlap = abs(np.vdot(dense_bell, dense.amplitudes))
    if abs(overlap - 1.0) > 1e-9:
        raise UnsupportedOperation(
            "the state is not a product of Bell pairs with a uniform phase"
        )
    return bell


def _dense_to_stabilizer(dense: DenseState) -> StabilizerState:
    stabilizer = StabilizerState(dense.n)
    # The exactness of the migration is verified afterwards by comparing the
    # two descriptions; here we only need a candidate to compare against.
    stabilizer.generators = []
    for qubit in range(dense.n):
        chars = np.zeros(dense.n, dtype=np.uint8)
        chars[qubit] = 3
        stabilizer.generators.append(_generator(chars, 0))
    return stabilizer


def _generator(chars: np.ndarray, phase: int):
    from .stabilizer import Generator

    return Generator(chars, phase)


def _dense_to_symbolic(dense: DenseState) -> Representation:
    """Move a dense state into the symbolic backend.

    The symbolic backend describes a *product* of per-qubit two-vectors
    whose entries are symbolic amplitudes, so the state must be
    separable.  The amplitudes are wrapped in ``cconst`` so that they
    are symbolic expressions rather than bare complex numbers: the
    backend asks every amplitude for its free variables, and a bare
    number has none to give.
    """
    from .reps import SymbolicState
    from .symbolic import cconst

    if not _is_separable(dense.amplitudes, dense.n):
        raise UnsupportedOperation(
            "the state is entangled, so the symbolic representation cannot "
            "describe it exactly"
        )
    vectors = _factor_product(dense.amplitudes, dense.n)
    symbolic = SymbolicState(dense.n)
    symbolic.vectors = [
        (cconst(complex(vectors[qubit, 0])), cconst(complex(vectors[qubit, 1])))
        for qubit in range(dense.n)
    ]
    return symbolic


def _product_to_uniform(product: ProductState) -> UniformProductState:
    """Every product state is a uniform product state with deviations."""
    uniform = UniformProductState(product.n)
    uniform.vector = product.vectors[0].copy()
    for qubit in range(product.n):
        if not np.allclose(product.vectors[qubit], uniform.vector, atol=1e-12):
            uniform.overrides[qubit] = product.vectors[qubit].copy()
    return uniform


def _uniform_to_product(uniform: UniformProductState) -> ProductState:
    product = ProductState(uniform.n)
    for qubit in range(uniform.n):
        product.vectors[qubit] = uniform._vector_at(qubit).copy()
    return product


def _to_dense(source: Representation) -> DenseState:
    """Promote any backend that has a state vector back to dense (FIX-5)."""
    vector = _materialise(source)
    if vector is None:
        raise UnsupportedOperation(
            f"the {source.kind!r} representation has no state vector that can be "
            "materialised, so there is nothing to verify a dense description "
            "against"
        )
    dense = DenseState(source.n)
    amplitudes = np.asarray(vector, dtype=np.complex128).reshape(-1)
    if amplitudes.shape != (1 << source.n,):
        raise UnsupportedOperation(
            f"the materialised description has {amplitudes.size} amplitude(s), "
            f"but {source.n} qubits need {1 << source.n}"
        )
    dense.amplitudes = amplitudes
    return dense


def _convert(source: Representation, target: str) -> Representation:
    if target == "dense" and not isinstance(source, DenseState):
        return _to_dense(source)
    if isinstance(source, ProductState) and target == "uniform_product":
        return _product_to_uniform(source)
    if isinstance(source, UniformProductState) and target == "product":
        return _uniform_to_product(source)
    if not isinstance(source, DenseState):
        raise UnsupportedOperation(
            f"there is no migration from {source.kind!r} to {target!r}"
        )
    if target == "product":
        return _dense_to_product(source)
    if target == "uniform_product":
        return _dense_to_uniform(source)
    if target == "ghz_family":
        return _dense_to_ghz(source)
    if target == "bell_pair_family":
        return _dense_to_bell(source)
    if target == "stabilizer":
        return _dense_to_stabilizer(source)
    if target == "symbolic":
        return _dense_to_symbolic(source)
    raise UnsupportedOperation(f"there is no migration to {target!r}")


def _materialise(representation: Representation) -> Optional[np.ndarray]:
    """The state vector of a representation, when it has one.

    The compressed backends do not all materialise the same way: the
    dense backend has ``to_dense``, while the symbolic backend refuses
    to materialise and offers ``evaluate`` instead.  Both are tried, so
    that a migration into the symbolic backend can still be verified
    rather than being refused for the want of a comparison.
    """
    try:
        return representation.to_dense()
    except UnsupportedOperation:
        pass
    evaluator = getattr(representation, "evaluate", None)
    if evaluator is None:
        return None
    try:
        return np.asarray(evaluator(), dtype=np.complex128)
    except Exception:
        return None


def verify_faithful(before: Representation, after: Representation) -> Tuple[bool, float]:
    """Compare two descriptions and report whether they agree.

    The comparison is made on the mathematical content, not on the
    description: the state vectors are compared when both can be
    materialised, and the difference in the global phase is ignored because
    a global phase is not a difference in the physics.
    """
    left = _materialise(before)
    right = _materialise(after)
    if left is None or right is None:
        return False, float("inf")
    if left.shape != right.shape:
        return False, float("inf")
    overlap = abs(np.vdot(left, right))
    return bool(abs(overlap - 1.0) < 1e-9), float(abs(1.0 - overlap))


def reincarnate(
    group: VQubitGroup,
    target: str,
    history: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[VQubitGroup, ReincarnationRecord]:
    """Migrate a group to another representation, preserving its identity.

    The group's address range, length and name are untouched.  Only the
    representation is replaced, and only after the replacement has been
    proven to describe the same mathematics.
    """
    source = group.representation
    key = (source.kind, target)
    if key not in _MIGRATIONS:
        if source.kind == target:
            raise UnsupportedOperation(
                f"the group is already in the {target!r} representation"
            )
        available = ", ".join(sorted(f"{a}->{b}" for a, b in _MIGRATIONS))
        raise UnsupportedOperation(
            f"there is no migration from {key[0]!r} to {target!r}; the engine "
            f"can perform: {available}"
        )
    digest_before = state_digest(source)
    converted = _convert(source, target)
    faithful, error = verify_faithful(source, converted)
    record = ReincarnationRecord(
        identifier=f"reincarnation-{int(time.time() * 1000)}",
        created=time.time(),
        group=group.name,
        group_start=group.start,
        group_length=group.length,
        from_kind=source.kind,
        to_kind=converted.kind,
        faithful=faithful,
        verified=faithful,
        digest_before=digest_before,
        digest_after=state_digest(converted),
        history_length=len(history or []),
        detail={
            "migration": _MIGRATIONS[key],
            "discrepancy": error,
            "memory_before": source.memory_bytes(),
            "memory_after": converted.memory_bytes(),
        },
    )
    if not faithful:
        raise RepresentationMismatch(
            f"the migration to {target!r} changed the state (discrepancy "
            f"{error:.3e}); the original representation was kept"
        )
    group.representation = converted
    if history is not None:
        history.append(record.describe())
    return group, record