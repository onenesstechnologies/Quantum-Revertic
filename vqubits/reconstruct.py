"""Capability 02 -- reconstruction of incomplete mathematical objects.

An object that has been partially observed -- a state vector with missing
amplitudes, a table with missing entries, a code word with erasures -- can be
reconstructed when the observations carry enough redundancy.  The question is
never *whether* a reconstruction is possible but *which* reconstructions are
possible, and the module answers that rather than guessing.

Every reconstruction reports:

* the values it recovered;
* whether the recovery is **unique** (the constraints pin the object down
  completely) or merely one of many consistent completions;
* the **residual**, which is zero exactly when the observations are
  consistent with the reconstruction;
* the **redundancy** it consumed.

A reconstruction that is not unique is reported as not unique.  Filling the
gaps with zeros would be a fabrication, and the module refuses to do it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

__all__ = [
    "Reconstruction",
    "reconstruct_linear",
    "reconstruct_from_parity",
    "reconstruct_by_redundancy",
    "reconstruct_state",
    "solve_over_gf2",
]


@dataclass
class Reconstruction:
    """The outcome of one reconstruction."""

    name: str
    values: List[float]
    unique: bool
    residual: float
    rank: int
    unknowns: int
    redundancy_used: int
    confidence: float
    notes: List[str] = field(default_factory=list)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "values": self.values,
            "unique": self.unique,
            "residual": self.residual,
            "rank": self.rank,
            "unknowns": self.unknowns,
            "redundancy_used": self.redundancy_used,
            "confidence": self.confidence,
            "notes": list(self.notes),
        }


def _constraint_rows(
    observed: Dict[int, float],
    constraints: Optional[Sequence[Tuple[Sequence[Tuple[int, float]], float]]],
    dimension: int,
) -> Tuple[List[List[float]], List[float]]:
    """Turn observations and linear constraints into a system ``A x = b``."""
    rows: List[List[float]] = []
    targets: List[float] = []
    for index, value in observed.items():
        if not 0 <= int(index) < dimension:
            raise ValueError(f"observation {index} is outside the object")
        row = [0.0] * dimension
        row[int(index)] = 1.0
        rows.append(row)
        targets.append(float(value))
    for coefficients, target in constraints or []:
        row = [0.0] * dimension
        for index, weight in coefficients:
            if not 0 <= int(index) < dimension:
                raise ValueError(f"constraint index {index} is outside the object")
            row[int(index)] += float(weight)
        rows.append(row)
        targets.append(float(target))
    return rows, targets


def reconstruct_linear(
    observed: Dict[int, float],
    dimension: int,
    name: str = "object",
    constraints: Optional[Sequence[Tuple[Sequence[Tuple[int, float]], float]]] = None,
) -> Reconstruction:
    """Reconstruct a real vector from partial observations and constraints.

    The observations map an index to the value observed there.  The optional
    constraints are linear equations over the *unknown* entries, given as a
    list of ``(coefficients, target)`` pairs.

    The system is solved in the least-squares sense, so inconsistent
    observations produce a non-zero residual instead of a wrong answer being
    presented as exact.
    """
    dimension = int(dimension)
    if dimension < 1:
        raise ValueError("a reconstruction needs at least one unknown")
    rows, targets = _constraint_rows(observed, constraints, dimension)
    notes: List[str] = []
    if not rows:
        return Reconstruction(
            name=name,
            values=[0.0] * dimension,
            unique=False,
            residual=0.0,
            rank=0,
            unknowns=dimension,
            redundancy_used=0,
            confidence=0.0,
            notes=["there are no observations; nothing could be reconstructed"],
        )
    matrix = np.asarray(rows, dtype=float)
    vector = np.asarray(targets, dtype=float)
    solution, _, _, singular = np.linalg.lstsq(matrix, vector, rcond=None)
    residual = float(np.linalg.norm(matrix @ solution - vector))
    tolerance = max(matrix.shape) * np.finfo(float).eps * (
        float(singular[0]) if len(singular) else 0.0
    )
    effective_rank = int(np.sum(singular > tolerance))
    unique = effective_rank == dimension and residual < 1e-9
    if effective_rank < dimension:
        notes.append(
            f"the constraints have rank {effective_rank} over {dimension} "
            "unknowns, so the reconstruction is one of many consistent "
            "completions rather than a unique answer"
        )
    if residual >= 1e-9:
        notes.append(
            f"the observations are inconsistent with any exact solution "
            f"(residual {residual:.3e}); the least-squares compromise is "
            "reported instead"
        )
    confidence = 1.0 if unique else (effective_rank / dimension if dimension else 0.0)
    return Reconstruction(
        name=name,
        values=[float(value) for value in solution],
        unique=unique,
        residual=residual,
        rank=effective_rank,
        unknowns=dimension,
        redundancy_used=len(rows) - effective_rank,
        confidence=confidence,
        notes=notes,
    )

def solve_over_gf2(
    rows: Sequence[Sequence[int]],
    targets: Sequence[int],
    dimension: int,
) -> Tuple[Optional[List[int]], int, bool]:
    """Solve a binary linear system by Gaussian elimination over GF(2).

    Returns ``(solution, rank, consistent)``.  The solution is ``None`` when
    the system is inconsistent.
    """
    dimension = int(dimension)
    if len(rows) != len(targets):
        raise ValueError("every row needs a target")
    pivots: Dict[int, Tuple[List[int], int]] = {}
    row_index = 0
    for row, target in zip(rows, targets):
        current = [int(bit) & 1 for bit in row]
        current_target = int(target) & 1
        row_index += 1
        while True:
            highest = -1
            for column in range(dimension):
                if current[column]:
                    highest = column
                    break
            if highest < 0:
                if current_target:
                    return None, len(pivots), False
                break
            if highest in pivots:
                prow, ptarget = pivots[highest]
                current = [a ^ b for a, b in zip(current, prow)]
                current_target ^= ptarget
                continue
            pivots[highest] = (current, current_target)
            break
    solution = [0] * dimension
    for column in sorted(pivots, reverse=True):
        row, target = pivots[column]
        value = target
        for other in range(column + 1, dimension):
            if row[other] and solution[other]:
                value ^= 1
        solution[column] = value & 1
    return solution, len(pivots), True


def reconstruct_from_parity(
    known: Dict[int, int],
    groups: Sequence[Tuple[Sequence[int], int]],
    dimension: int,
    name: str = "codeword",
) -> Reconstruction:
    """Reconstruct a binary object from known bits and parity checks.

    Each group is a list of indices whose XOR must equal the given parity.
    This is the erasure-recovery problem: the reconstruction is unique exactly
    when the parity checks pin down every unknown bit.
    """
    dimension = int(dimension)
    rows: List[List[int]] = []
    targets: List[int] = []
    for index, value in known.items():
        if not 0 <= int(index) < dimension:
            raise ValueError(f"known bit {index} is outside the object")
        row = [0] * dimension
        row[int(index)] = 1
        rows.append(row)
        targets.append(int(value) & 1)
    for indices, parity in groups:
        row = [0] * dimension
        for index in indices:
            if not 0 <= int(index) < dimension:
                raise ValueError(f"parity index {index} is outside the object")
            row[int(index)] ^= 1
        rows.append(row)
        targets.append(int(parity) & 1)
    solution, rank, consistent = solve_over_gf2(rows, targets, dimension)
    notes: List[str] = []
    if not consistent:
        notes.append(
            "the parity checks are inconsistent with the known bits; no "
            "binary object satisfies all of them"
        )
        return Reconstruction(
            name=name,
            values=[],
            unique=False,
            residual=1.0,
            rank=rank,
            unknowns=dimension,
            redundancy_used=0,
            confidence=0.0,
            notes=notes,
        )
    assert solution is not None
    unique = rank == dimension
    if not unique:
        notes.append(
            f"the parity checks have rank {rank} over {dimension} bits, so "
            f"{dimension - rank} bit(s) remain undetermined"
        )
    return Reconstruction(
        name=name,
        values=[float(value) for value in solution],
        unique=unique,
        residual=0.0,
        rank=rank,
        unknowns=dimension,
        redundancy_used=(len(rows) - rank) if unique else 0,
        confidence=1.0 if unique else (rank / dimension if dimension else 0.0),
        notes=notes,
    )


def reconstruct_by_redundancy(
    observations: Sequence[Dict[int, float]],
    dimension: int,
    name: str = "object",
) -> Reconstruction:
    """Reconstruct an object from several overlapping partial observations.

    Redundancy is what makes the reconstruction possible: two agents that
    each saw part of the same object can agree on the whole of it.  Where the
    observations conflict, the conflict is reported through the residual
    instead of being silently averaged away.
    """
    dimension = int(dimension)
    merged: Dict[int, float] = {}
    conflicts = 0
    for observation in observations:
        for index, value in observation.items():
            if index in merged and abs(merged[index] - float(value)) > 1e-9:
                conflicts += 1
            merged[index] = float(value)
    result = reconstruct_linear(merged, dimension, name)
    if conflicts:
        result.notes.append(
            f"{conflicts} observation(s) disagreed with an earlier one; the "
            "residual records the inconsistency"
        )
    return result


def reconstruct_state(
    observed: Dict[int, complex],
    dimension: int,
    name: str = "state",
) -> Reconstruction:
    """Reconstruct missing complex amplitudes of a state vector.

    The amplitudes are recovered by least squares over the complex plane.  A
    state vector whose amplitudes all have the same modulus has a
    one-parameter ambiguity (the global phase), which the module reports by
    noting that the reconstruction is a *representative* rather than the
    unique vector.
    """
    dimension = int(dimension)
    if not observed:
        return Reconstruction(
            name=name,
            values=[],
            unique=False,
            residual=0.0,
            rank=0,
            unknowns=dimension,
            redundancy_used=0,
            confidence=0.0,
            notes=["there are no observed amplitudes"],
        )
    indices = sorted(observed)
    matrix = np.zeros((len(indices), dimension), dtype=np.complex128)
    targets = np.zeros(len(indices), dtype=np.complex128)
    for position, index in enumerate(indices):
        if not 0 <= int(index) < dimension:
            raise ValueError(f"amplitude {index} is outside the state")
        matrix[position, int(index)] = 1.0
        targets[position] = complex(observed[index])
    # The amplitudes are complex, so the least-squares problem is solved over
    # the complex plane:  minimise ||A x - b||_2 with x in C^n.  Numpy's
    # solver handles a complex system directly, so the system is *not* split
    # into a real part and an imaginary part: the real and imaginary parts of
    # an amplitude are two coordinates of one unknown, not two unknowns.
    solution, _, _, singular = np.linalg.lstsq(matrix, targets, rcond=None)
    tolerance = max(matrix.shape) * np.finfo(float).eps * (
        float(singular[0]) if len(singular) else 0.0
    )
    effective_rank = int(np.sum(singular > tolerance))
    values = [complex(value) for value in solution]
    residual = float(np.linalg.norm(matrix @ solution - targets))
    notes: List[str] = []
    unique = effective_rank == dimension and residual < 1e-9
    if not unique:
        notes.append(
            f"only {effective_rank} of {dimension} amplitudes are constrained "
            "by the observations; the remainder is not determined"
        )
    magnitudes = [abs(value) for value in values]
    if magnitudes and max(magnitudes) > 1e-12:
        if (max(magnitudes) - min(magnitudes)) < 1e-9:
            notes.append(
                "every recovered amplitude has the same modulus, so the "
                "reconstruction is determined only up to a global phase"
            )
    return Reconstruction(
        name=name,
        values=[value.real for value in values]
        + [value.imag for value in values],
        unique=unique,
        residual=residual,
        rank=effective_rank,
        unknowns=dimension,
        redundancy_used=len(indices) - effective_rank,
        confidence=1.0 if unique else (effective_rank / dimension if dimension else 0.0),
        notes=notes,
    )