"""Capability 01 -- algebraic reversibility and information-loss analysis.

A transformation is *reversible* when the information it consumes can be
recovered exactly.  For a linear map ``A`` that means ``A`` has full rank; for
a general function it means its Jacobian has no vanishing direction.

This module answers three questions the rest of the engine relies on:

1. Is this operator invertible?
2. If not, *how much* information did it destroy?
3. Can the destroyed part still be reconstructed from what survived?

The answers are computed, never asserted.  A map that loses information is
reported as lossy, with its null space, so a caller can decide whether the
loss is acceptable rather than discovering it later.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

__all__ = [
    "OperatorAnalysis",
    "analyze_matrix",
    "analyze_function",
    "information_loss",
    "reversible_decomposition",
    "is_reversible",
    "RANK_TOLERANCE",
]

#: Singular values below this fraction of the largest are treated as zero.
RANK_TOLERANCE = 1e-10


@dataclass
class OperatorAnalysis:
    """The algebraic verdict on one transformation."""

    name: str
    shape: Tuple[int, ...]
    rank: int
    nullity: int
    invertible: bool
    determinant: float
    singular_values: List[float]
    condition_number: float
    lost_fraction: float
    reversible: bool
    notes: List[str] = field(default_factory=list)

    @property
    def lost_dimensions(self) -> int:
        """How many dimensions of information the map destroys."""
        return self.nullity

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "shape": list(self.shape),
            "rank": self.rank,
            "nullity": self.nullity,
            "lost_dimensions": self.lost_dimensions,
            "invertible": self.invertible,
            "determinant": self.determinant,
            "singular_values": [float(s) for s in self.singular_values],
            "condition_number": self.condition_number,
            "lost_fraction": self.lost_fraction,
            "reversible": self.reversible,
            "notes": list(self.notes),
        }


def _tolerance(singular_values: Sequence[float]) -> float:
    if not len(singular_values):
        return 0.0
    return float(max(singular_values)) * RANK_TOLERANCE


def _condition(singular_values: Sequence[float], tol: float) -> float:
    if not len(singular_values):
        return 0.0
    smallest = float(singular_values[-1])
    if smallest <= tol:
        return float("inf")
    return float(singular_values[0] / smallest)


def analyze_matrix(matrix: Any, name: str = "operator") -> OperatorAnalysis:
    """Analyse a linear map for invertibility and information loss.

    The analysis is exact up to floating point: the rank is read off the
    singular value decomposition, so a map that is merely *nearly* singular is
    reported as singular when its smallest singular value falls below the
    tolerance.
    """
    array = np.asarray(matrix, dtype=float)
    if array.ndim != 2:
        raise ValueError("a matrix analysis needs a two-dimensional array")
    rows, cols = array.shape
    singular = np.linalg.svd(array, compute_uv=False)
    tol = _tolerance(singular)
    rank = int(np.sum(singular > tol))
    nullity = max(0, cols - rank)
    notes: List[str] = []

    if rows != cols:
        # A non-square map is a projection or an embedding; it cannot be a
        # bijection, so it is lossy unless it happens to be injective.
        notes.append(
            "a non-square map is not a bijection; it is "
            + ("injective but not surjective" if nullity == 0 else "lossy")
        )
        return OperatorAnalysis(
            name=name,
            shape=(rows, cols),
            rank=rank,
            nullity=nullity,
            invertible=False,
            determinant=float("nan"),
            singular_values=[float(s) for s in singular],
            condition_number=_condition(singular, tol),
            lost_fraction=(nullity / cols) if cols else 0.0,
            reversible=False,
            notes=notes,
        )

    determinant = float(np.linalg.det(array))
    invertible = nullity == 0
    condition = _condition(singular, tol)
    if not invertible:
        notes.append(
            f"the map has a {nullity}-dimensional null space: {nullity} "
            "dimension(s) of information cannot be recovered from the output"
        )
    elif condition > 1e6:
        notes.append(
            f"the map is invertible but badly conditioned ({condition:.3e}); "
            "the inverse amplifies rounding error"
        )
    return OperatorAnalysis(
        name=name,
        shape=(rows, cols),
        rank=rank,
        nullity=nullity,
        invertible=invertible,
        determinant=determinant,
        singular_values=[float(s) for s in singular],
        condition_number=condition,
        lost_fraction=(nullity / cols) if cols else 0.0,
        reversible=invertible,
        notes=notes,
    )

def _unit(dimension: int, index: int) -> np.ndarray:
    vector = np.zeros(dimension, dtype=float)
    vector[index] = 1.0
    return vector


def analyze_function(
    function: Callable[[Sequence[float]], Sequence[float]],
    dimension: int,
    name: str = "function",
    step: float = 1e-6,
    seed: int = 0,
    points: int = 8,
) -> OperatorAnalysis:
    """Analyse a general function by estimating its Jacobian.

    The Jacobian is estimated at several random points rather than one,
    because a function may be invertible at most points and singular
    elsewhere.  The reported verdict is the *worst* case over the sampled
    points, and the notes say how many of them were singular.

    The estimate is still local: a function can be locally invertible
    everywhere and globally many-to-one (the squaring map is the standard
    example).  The caller is told to treat the result as evidence rather
    than as a proof of global invertibility.
    """
    dimension = int(dimension)
    if dimension < 1:
        raise ValueError("a function analysis needs at least one dimension")
    points = max(1, int(points))
    rng = np.random.default_rng(seed)
    worst: Optional[OperatorAnalysis] = None
    singular_points = 0
    for _ in range(points):
        base = rng.uniform(-1.0, 1.0, size=dimension)
        try:
            centre = np.asarray(function(base), dtype=float)
        except Exception as exc:
            raise ValueError(f"the function could not be evaluated: {exc}") from exc
        if centre.shape != (dimension,):
            raise ValueError(
                "the function must map a dimension-vector to one of the same size"
            )
        jacobian = np.zeros((dimension, dimension), dtype=float)
        for column in range(dimension):
            plus = np.asarray(
                function(base + step * _unit(dimension, column)), dtype=float
            )
            minus = np.asarray(
                function(base - step * _unit(dimension, column)), dtype=float
            )
            jacobian[:, column] = (plus - minus) / (2.0 * step)
        analysis = analyze_matrix(jacobian, name)
        if not analysis.invertible:
            singular_points += 1
        if worst is None or analysis.nullity > worst.nullity:
            worst = analysis
    assert worst is not None
    worst.notes.append(
        f"the Jacobian was estimated at {points} random points by central "
        f"differences; {singular_points} of them were singular, and the "
        "verdict is the worst case over those points"
    )
    worst.notes.append(
        "a function may be locally invertible and globally many-to-one, so "
        "this is evidence about the map rather than a proof of global "
        "invertibility"
    )
    return worst


def information_loss(matrix: Any, name: str = "operator") -> Dict[str, Any]:
    """Describe exactly which directions a map destroys.

    The returned basis spans the null space: any vector in it is mapped to
    zero, so two inputs differing along it produce the same output and the
    difference is gone for good.
    """
    array = np.asarray(matrix, dtype=float)
    if array.ndim != 2:
        raise ValueError("a loss analysis needs a two-dimensional array")
    _, singular, vh = np.linalg.svd(array)
    tol = _tolerance(singular)
    rank = int(np.sum(singular > tol))
    null_space = vh[rank:, :].T
    nullity = int(null_space.shape[1]) if null_space.ndim == 2 else 0
    basis = [
        [float(value) for value in null_space[:, column]]
        for column in range(nullity)
    ]
    columns = array.shape[1]
    return {
        "name": name,
        "rank": rank,
        "nullity": nullity,
        "null_space_basis": basis,
        "lost_fraction": (nullity / columns) if columns else 0.0,
        "recoverable": nullity == 0,
        "note": (
            "every vector in the null space is annihilated; inputs differing "
            "along those directions cannot be told apart by the output"
        ),
    }


def reversible_decomposition(matrix: Any, vector: Any) -> Dict[str, Any]:
    """Recover what can be recovered from a lossy map.

    The Moore-Penrose pseudo-inverse returns the minimum-norm solution.  When
    the map is injective the residual is zero and the recovery is exact; when
    it is not, the residual reports how much of the target was unreachable,
    which is the honest measure of the information that was destroyed.
    """
    array = np.asarray(matrix, dtype=float)
    target = np.asarray(vector, dtype=float)
    u, singular, vh = np.linalg.svd(array)
    tol = _tolerance(singular)
    keep = singular > tol
    projected = u.T @ target
    safe = np.where(keep, singular, 1.0)
    coefficients = np.where(keep, projected / safe, 0.0)
    estimate = vh.T @ coefficients
    residual = array @ estimate - target
    return {
        "estimate": [float(value) for value in estimate],
        "residual_norm": float(np.linalg.norm(residual)),
        "recovered_exactly": bool(np.linalg.norm(residual) < 1e-9),
        "retained_singular_values": [float(s) for s in singular[keep]],
        "discarded_singular_values": [float(s) for s in singular[~keep]],
        "note": (
            "the estimate is the minimum-norm pre-image; it is the unique "
            "answer only when the map is injective"
        ),
    }


def is_reversible(matrix: Any, tolerance: float = RANK_TOLERANCE) -> bool:
    """True when the matrix has full rank and is therefore invertible."""
    array = np.asarray(matrix, dtype=float)
    if array.ndim != 2 or array.shape[0] != array.shape[1]:
        return False
    singular = np.linalg.svd(array, compute_uv=False)
    if not len(singular):
        return False
    return bool(singular[-1] > float(max(singular)) * tolerance)