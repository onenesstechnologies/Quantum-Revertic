"""Capability 08 -- mathematical convergence.

Several V-Qubit groups may solve the same controlled problem independently,
each in its own representation.  When they agree, the answer is corroborated
by more than one method.  When they disagree, the disagreement is the
interesting result: it means one of the methods is wrong, and the module
exists to *find* that rather than to hide it behind an average.

The comparison is deliberately adversarial:

* each solver runs in its own representation, so the implementations do not
  share code by construction;
* the answers are compared with a stated tolerance, and the observed
  deviation is reported rather than rounded away;
* an inconsistency is *attributed*: the solver whose answer disagrees with
  the consensus is named, so the failure is diagnosable;
* the outcome is graded, so a report can say "corroborated by three of four
  independent methods" and mean it.

The module never resolves a disagreement by fiat.  When the solvers do not
agree, it says so and returns the dissenting answers.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .errors import VerificationError

__all__ = ["SolverResult", "ConvergenceReport", "converge"]


@dataclass
class SolverResult:
    """The answer produced by one independent solver."""

    name: str
    representation: str
    value: Any
    elapsed: float
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "representation": self.representation,
            "value": self.value,
            "elapsed": self.elapsed,
            "detail": dict(self.detail),
        }


@dataclass
class ConvergenceReport:
    """The outcome of comparing several independent answers."""

    problem: str
    results: List[SolverResult]
    agreed: bool
    consensus: Optional[Any]
    tolerance: float
    max_deviation: float
    dissenters: List[str]
    grade: str
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "problem": self.problem,
            "results": [r.describe() for r in self.results],
            "agreed": self.agreed,
            "consensus": self.consensus,
            "tolerance": self.tolerance,
            "max_deviation": self.max_deviation,
            "dissenters": list(self.dissenters),
            "grade": self.grade,
            "detail": dict(self.detail),
        }


def _numeric(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, complex):
        return abs(value)
    if isinstance(value, (list, tuple)) and value:
        try:
            return float(np.max(np.abs(np.asarray(value, dtype=float))))
        except Exception:
            return None
    return None


def converge(
    problem: str,
    solvers: Sequence[Tuple[str, str, Callable[[], Any]]],
    tolerance: float = 1e-9,
) -> ConvergenceReport:
    """Run several independent solvers and compare their answers.

    Each solver is a ``(name, representation, callable)`` triple.  The
    callable is run in isolation, and its answer is compared with the
    others.  Solvers that raise are recorded as failures rather than being
    silently dropped, because a method that crashes is a method that
    disagrees.
    """
    if not solvers:
        raise ValueError("a convergence run needs at least one solver")
    results: List[SolverResult] = []
    for name, representation, callable_ in solvers:
        started = time.perf_counter()
        try:
            value = callable_()
            error = ""
        except Exception as exc:
            value = None
            error = f"{type(exc).__name__}: {exc}"
        elapsed = time.perf_counter() - started
        results.append(
            SolverResult(
                name=name,
                representation=representation,
                value=value,
                elapsed=elapsed,
                detail={"error": error} if error else {},
            )
        )

    # A solver that raised carries an ``error`` key; a solver that succeeded
    # carries no error at all.  Testing for the *presence* of the key (rather
    # than comparing its value) keeps a successful solver with an empty
    # detail dictionary from being discarded.
    usable = [r for r in results if "error" not in r.detail]
    failures = [r.name for r in results if "error" in r.detail]
    numeric = {r.name: _numeric(r.value) for r in usable}
    numeric = {k: v for k, v in numeric.items() if v is not None}

    if len(numeric) < 2:
        report = ConvergenceReport(
            problem=problem,
            results=results,
            agreed=False,
            consensus=None,
            tolerance=tolerance,
            max_deviation=float("inf"),
            dissenters=[r.name for r in results],
            grade="insufficient evidence",
            detail={
                "reason": (
                    "fewer than two solvers produced comparable numeric "
                    "answers, so there is nothing to converge"
                ),
                "failures": failures,
            },
        )
        return report

    values = list(numeric.values())
    consensus = float(np.median(values))
    deviations = {name: abs(value - consensus) for name, value in numeric.items()}
    worst = max(deviations.values())
    dissenters = sorted(
        name for name, deviation in deviations.items() if deviation > tolerance
    )
    agreed = not dissenters and not failures

    if agreed:
        grade = "corroborated by every independent method"
    elif len(dissenters) == 1 and len(usable) >= 3:
        grade = (
            "corroborated by the majority; the dissenting method is "
            "attributed"
        )
    else:
        grade = "inconsistent: the methods do not agree"

    report = ConvergenceReport(
        problem=problem,
        results=results,
        agreed=agreed,
        consensus=consensus,
        tolerance=tolerance,
        max_deviation=float(worst),
        dissenters=dissenters,
        grade=grade,
        detail={
            "deviations": deviations,
            "failures": failures,
            "solvers": len(results),
            "usable": len(usable),
            "note": (
                "the consensus is the median of the independent answers; it "
                "is reported even when the methods disagree"
            ),
        },
    )
    return report