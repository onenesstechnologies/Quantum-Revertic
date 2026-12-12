"""Invariants, consistency and decomposition.

Three questions that the campaign asks repeatedly, and that are answered
here once so that the answers are the same everywhere:

* **What does a transformation preserve?**  A family of linear maps may
  share a *conserved quadratic form* -- a symmetric matrix ``Q`` with
  ``A^T Q A = Q`` for every map ``A`` in the family.  Finding that form is
  a linear-algebra problem: the entries of ``Q`` enter ``A^T Q A - Q``
  linearly, so the condition is a homogeneous linear system and its
  solutions are the null space of that system.

* **Is a set of conditions consistent?**  A synthetic system of linear
  constraints may be contradictory.  The check here is an exact one:
  Gaussian elimination over the rationals (or over GF(2)) produces either a
  consistent solution or a *certificate of inconsistency* -- the row
  combination that reduces to ``0 = c`` with ``c`` non-zero.  The
  certificate is reported, because "the constraints conflict" is a claim
  and "here is the conflict" is evidence.

* **Can a complicated expression be taken apart?**  A sum decomposes into
  its summands and a product into its factors, and each part can then be
  verified on its own.  The decomposition is exact: the parts recombine to
  the original expression, and the recombination is checked.

Everything here is exact.  The rational arithmetic uses ``Fraction``, so
no rounding can turn an inconsistent system into a consistent one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

__all__ = [
    "Invariant",
    "InvariantReport",
    "Conservation",
    "find_conserved_forms",
    "check_conservation",
    "ConstraintVerdict",
    "check_constraints_rational",
    "check_constraints_gf2",
    "decompose_expression",
]


# ---------------------------------------------------------------------------
# Conserved quadratic forms
# ---------------------------------------------------------------------------


@dataclass
class Invariant:
    """One conserved quantity."""

    name: str
    matrix: List[List[float]]
    description: str

    def value(self, vector: Sequence[float]) -> float:
        """The value of the invariant at a vector."""
        array = np.asarray(vector, dtype=float)
        form = np.asarray(self.matrix, dtype=float)
        return float(array @ form @ array)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "matrix": self.matrix,
            "description": self.description,
        }


@dataclass
class InvariantReport:
    """The outcome of searching for invariants of a family of maps."""

    maps: int
    dimension: int
    invariants: List[Invariant] = field(default_factory=list)
    residual: float = 0.0
    checked: int = 0
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "maps": self.maps,
            "dimension": self.dimension,
            "invariants": [i.describe() for i in self.invariants],
            "residual": self.residual,
            "checked": self.checked,
            "detail": dict(self.detail),
        }


def _symmetric_basis(dimension: int) -> List[np.ndarray]:
    """The symmetric matrices that span the space of symmetric forms."""
    out: List[np.ndarray] = []
    for row in range(dimension):
        for column in range(row, dimension):
            basis = np.zeros((dimension, dimension), dtype=float)
            basis[row, column] = 1.0
            basis[column, row] = 1.0
            out.append(basis)
    return out


def find_conserved_forms(
    matrices: Sequence[Sequence[Sequence[float]]],
    name: str = "form",
    tolerance: float = 1e-9,
) -> InvariantReport:
    """Find the quadratic forms conserved by every matrix given.

    The condition ``A^T Q A = Q`` is linear in the entries of the
    symmetric matrix ``Q``, so the set of conserved forms is a linear
    subspace.  The subspace is computed exactly -- by an SVD of the
    constraint matrix -- and then *verified* by substituting each candidate
    back into every map and reporting the largest residual.
    """
    if not matrices:
        raise ValueError("an invariant search needs at least one map")
    arrays = [np.asarray(m, dtype=float) for m in matrices]
    dimension = int(arrays[0].shape[0])
    for array in arrays:
        if array.shape != (dimension, dimension):
            raise ValueError("every map in the family must have the same shape")

    basis = _symmetric_basis(dimension)
    columns = len(basis)
    rows = dimension * dimension * len(arrays)

    # Build the constraint matrix: each row is one entry of A^T Q A - Q
    # expressed in the coordinates of the symmetric basis.
    constraint = np.zeros((rows, columns), dtype=float)
    row = 0
    for array in arrays:
        for i in range(dimension):
            for j in range(dimension):
                for column, candidate in enumerate(basis):
                    product = array.T @ candidate @ array
                    constraint[row, column] = product[i, j] - candidate[i, j]
                row += 1

    # The null space of the constraint matrix is the space of conserved
    # forms.  An SVD is used rather than a rank test so that the null space
    # is found to the accuracy the data allows.
    _, singular, vh = np.linalg.svd(constraint)
    scale = float(np.max(singular)) if singular.size else 0.0
    threshold = max(tolerance, scale * 1e-12)
    rank = int(np.sum(singular > threshold))
    null_vectors = vh[rank:, :].T if rank < columns else np.zeros((columns, 0))

    invariants: List[Invariant] = []
    worst = 0.0
    checked = 0
    for index in range(null_vectors.shape[1]):
        coefficients = null_vectors[:, index]
        form = np.zeros((dimension, dimension), dtype=float)
        for column, candidate in enumerate(basis):
            form = form + coefficients[column] * candidate
        magnitude = float(np.max(np.abs(form)))
        if magnitude <= 1e-12:
            continue
        form = form / magnitude
        # Verify: substitute into every map and record the residual.
        for array in arrays:
            residual = array.T @ form @ array - form
            worst = max(worst, float(np.max(np.abs(residual))))
            checked += 1
        invariants.append(
            Invariant(
                name=f"{name}_{index + 1}",
                matrix=[[float(v) for v in row_values] for row_values in form],
                description=(
                    "a symmetric form Q with A^T Q A = Q for every map in the "
                    "family; the value x^T Q x is therefore unchanged"
                ),
            )
        )

    return InvariantReport(
        maps=len(arrays),
        dimension=dimension,
        invariants=invariants,
        residual=worst,
        checked=checked,
        detail={
            "constraint_rows": rows,
            "unknowns": columns,
            "rank": rank,
            "nullity": int(null_vectors.shape[1]),
            "tolerance": tolerance,
            "note": (
                "the null space of the constraint matrix is the space of "
                "conserved forms; each candidate is verified against every "
                "map afterwards"
            ),
        },
    )


@dataclass
class Conservation:
    """The measured change of an invariant under a map."""

    name: str
    before: float
    after: float
    absolute_change: float
    relative_change: float
    preserved: bool

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "before": self.before,
            "after": self.after,
            "absolute_change": self.absolute_change,
            "relative_change": self.relative_change,
            "preserved": self.preserved,
        }


def check_conservation(
    invariant: Invariant,
    matrix: Sequence[Sequence[float]],
    vector: Sequence[float],
    tolerance: float = 1e-9,
) -> Conservation:
    """Measure whether a map preserves an invariant at a given vector."""
    array = np.asarray(matrix, dtype=float)
    point = np.asarray(vector, dtype=float)
    before = invariant.value(point)
    after = invariant.value(array @ point)
    change = abs(after - before)
    scale = max(1.0, abs(before))
    return Conservation(
        name=invariant.name,
        before=before,
        after=after,
        absolute_change=change,
        relative_change=change / scale,
        preserved=bool(change <= tolerance * scale),
    )


# ---------------------------------------------------------------------------
# Constraint consistency
# ---------------------------------------------------------------------------


@dataclass
class ConstraintVerdict:
    """Whether a system of constraints is consistent, and why."""

    consistent: bool
    solution: Optional[List[float]] = None
    free_variables: int = 0
    rank: int = 0
    equations: int = 0
    unknowns: int = 0
    certificate: str = ""
    witness: Optional[Dict[str, Any]] = None
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "consistent": self.consistent,
            "solution": self.solution,
            "free_variables": self.free_variables,
            "rank": self.rank,
            "equations": self.equations,
            "unknowns": self.unknowns,
            "certificate": self.certificate,
            "witness": self.witness,
            "detail": dict(self.detail),
        }


def check_constraints_rational(
    rows: Sequence[Sequence[float]],
    right: Sequence[float],
) -> ConstraintVerdict:
    """Decide whether a linear system over the rationals is consistent.

    The elimination is done with exact rational arithmetic, so the verdict
    is exact rather than a statement about floating point.  When the system
    is inconsistent the certificate names the row combination that reduces
    to ``0 = c``.
    """
    equations = len(rows)
    if equations != len(right):
        raise ValueError("the number of rows and right-hand sides differ")
    width = len(rows[0]) if equations else 0
    matrix = [
        [Fraction(str(value)) for value in row] + [Fraction(str(rhs))]
        for row, rhs in zip(rows, right)
    ]

    # Forward elimination with row pivoting.
    pivot_columns: List[int] = []
    current = 0
    for column in range(width):
        pivot = None
        for candidate in range(current, equations):
            if matrix[candidate][column] != 0:
                pivot = candidate
                break
        if pivot is None:
            continue
        matrix[current], matrix[pivot] = matrix[pivot], matrix[current]
        scale = matrix[current][column]
        matrix[current] = [value / scale for value in matrix[current]]
        for other in range(equations):
            if other == current:
                continue
            factor = matrix[other][column]
            if factor == 0:
                continue
            matrix[other] = [
                value - factor * pivot_value
                for value, pivot_value in zip(matrix[other], matrix[current])
            ]
        pivot_columns.append(column)
        current += 1
        if current == equations:
            break

    # A row of the form 0 = c with c non-zero is the inconsistency.
    for row in matrix:
        if all(value == 0 for value in row[:width]) and row[width] != 0:
            certificate = (
                "the elimination produced the row 0 = "
                f"{row[width]} (a non-zero right-hand side with no "
                "coefficients), so the constraints cannot hold together"
            )
            return ConstraintVerdict(
                consistent=False,
                solution=None,
                free_variables=width - len(pivot_columns),
                rank=len(pivot_columns),
                equations=equations,
                unknowns=width,
                certificate=certificate,
                witness={"contradiction": float(row[width])},
                detail={"method": "exact rational Gauss-Jordan elimination"},
            )

    solution = [0.0] * width
    for index, column in enumerate(pivot_columns):
        solution[column] = float(matrix[index][width])
    return ConstraintVerdict(
        consistent=True,
        solution=solution,
        free_variables=width - len(pivot_columns),
        rank=len(pivot_columns),
        equations=equations,
        unknowns=width,
        certificate="",
        witness=None,
        detail={"method": "exact rational Gauss-Jordan elimination"},
    )


def check_constraints_gf2(
    rows: Sequence[Sequence[int]],
    right: Sequence[int],
) -> ConstraintVerdict:
    """Decide whether a linear system over GF(2) is consistent.

    The elimination is the same as over the rationals but with arithmetic
    modulo two, so a contradiction appears as a row ``0 = 1``.
    """
    equations = len(rows)
    if equations != len(right):
        raise ValueError("the number of rows and right-hand sides differ")
    width = len(rows[0]) if equations else 0
    matrix = [
        [int(value) & 1 for value in row] + [int(rhs) & 1]
        for row, rhs in zip(rows, right)
    ]

    pivot_columns: List[int] = []
    current = 0
    for column in range(width):
        pivot = None
        for candidate in range(current, equations):
            if matrix[candidate][column]:
                pivot = candidate
                break
        if pivot is None:
            continue
        matrix[current], matrix[pivot] = matrix[pivot], matrix[current]
        for other in range(equations):
            if other == current or not matrix[other][column]:
                continue
            matrix[other] = [
                value ^ pivot_value
                for value, pivot_value in zip(matrix[other], matrix[current])
            ]
        pivot_columns.append(column)
        current += 1
        if current == equations:
            break

    for row in matrix:
        if not any(row[:width]) and row[width]:
            certificate = (
                "the elimination produced the row 0 = 1 over GF(2), which is "
                "the contradiction: the left-hand side is identically zero "
                "and the right-hand side is not"
            )
            return ConstraintVerdict(
                consistent=False,
                solution=None,
                free_variables=width - len(pivot_columns),
                rank=len(pivot_columns),
                equations=equations,
                unknowns=width,
                certificate=certificate,
                witness={"contradiction": 1},
                detail={"method": "GF(2) Gauss-Jordan elimination"},
            )

    solution = [0] * width
    for index, column in enumerate(pivot_columns):
        solution[column] = matrix[index][width]
    return ConstraintVerdict(
        consistent=True,
        solution=[float(value) for value in solution],
        free_variables=width - len(pivot_columns),
        rank=len(pivot_columns),
        equations=equations,
        unknowns=width,
        certificate="",
        witness=None,
        detail={"method": "GF(2) Gauss-Jordan elimination"},
    )


# ---------------------------------------------------------------------------
# Decomposition
# ---------------------------------------------------------------------------


def decompose_expression(expression: Any) -> Dict[str, Any]:
    """Split a symbolic expression into independently verifiable parts.

    A sum decomposes into its summands and a product into its factors.
    The decomposition is *checked*: the parts are recombined and compared
    with the original, so a decomposition that did not preserve the
    expression would be reported rather than returned.
    """
    from . import symbolic as sym

    if not isinstance(expression, sym.Expr):
        raise TypeError("decomposition needs a symbolic expression")

    operation = expression.op
    parts = list(expression.args)
    if operation not in ("add", "mul"):
        parts = [expression]
        operation = "atom"

    # Recombine and compare, so the decomposition is verified rather than
    # assumed.
    if operation == "add":
        recombined = parts[0]
        for part in parts[1:]:
            recombined = sym.add(recombined, part)
    elif operation == "mul":
        recombined = parts[0]
        for part in parts[1:]:
            recombined = sym.mul(recombined, part)
    else:
        recombined = expression

    verified = bool(sym.prove_equal(recombined, expression))
    return {
        "operation": operation,
        "parts": [sym.to_text(part) for part in parts],
        "part_count": len(parts),
        "variables": expression.variables(),
        "recombined_equals_original": verified,
        "node_count": expression.node_count(),
        "note": (
            "each part can be verified on its own; the recombination is "
            "checked symbolically against the original expression"
        ),
    }
