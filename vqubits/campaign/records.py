"""The experimental record that every campaign technique produces.

The brief for the campaign asks for ten things to be recorded for every
experiment.  This module is where those ten things are named, so that a
report cannot quietly omit one of them:

1. the mathematical hypothesis;
2. the mathematical assumptions and the domain;
3. the native Quantum Revertic implementation;
4. the V-Qubit representation used;
5. the independent reference result;
6. the actual operations completed;
7. the peak RAM and SSD consumption;
8. the execution time;
9. the numerical or symbolic correctness;
10. the computational complexity.

Two further fields carry the honesty of the record: ``failed_hypotheses``
and ``limitations``.  A technique that succeeded at everything would be
suspect, and a technique that fails must say so rather than be dropped.

The distinction between *logical units* and *operations completed* is kept
exactly as the rest of the project keeps it.  A technique that allocates a
million V-Qubits and performs one gate has performed one gate; the record
says so.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

__all__ = [
    "Outcome",
    "Technique",
    "TECHNIQUE_FIELDS",
    "STATUS_SUPPORTED",
    "STATUS_REFUTED",
    "STATUS_INCONCLUSIVE",
]


#: The verdicts a technique may reach.
STATUS_SUPPORTED = "supported"
STATUS_REFUTED = "refuted"
STATUS_INCONCLUSIVE = "inconclusive"

#: The ten required fields, in the order the brief lists them.
TECHNIQUE_FIELDS = (
    "hypothesis",
    "assumptions",
    "domain",
    "implementation",
    "representation",
    "reference",
    "operations_completed",
    "peak_rss_bytes",
    "ssd_bytes",
    "elapsed_seconds",
    "correctness",
    "complexity",
)


@dataclass
class Outcome:
    """What one experiment found.

    The constructor takes the ten required fields explicitly so that a
    technique cannot forget one: a missing argument is a ``TypeError`` at
    import time rather than a blank cell in a report.
    """

    # 1 -- the mathematical hypothesis under test.
    hypothesis: str
    # 2 -- the assumptions and the domain.
    assumptions: str
    domain: str
    # 3 -- the native Quantum Revertic implementation.
    implementation: str
    native_result: Any = None
    # 4 -- the V-Qubit representation used.
    representation: str = "none"
    logical_units: int = 0
    gates_executed: int = 0
    measurements: int = 0
    # 5 -- the independent reference result.
    reference: str = ""
    reference_result: Any = None
    # 6 -- the actual operations completed.
    operations_completed: int = 0
    # 7 -- peak RAM and SSD consumption.
    peak_rss_bytes: int = 0
    ssd_bytes: int = 0
    # 8 -- the execution time.
    elapsed_seconds: float = 0.0
    # 9 -- numerical or symbolic correctness.
    correctness: Optional[bool] = None
    accuracy: Optional[float] = None
    # 10 -- the computational complexity.
    complexity: str = ""
    # the honesty of the record.
    status: str = STATUS_INCONCLUSIVE
    failed_hypotheses: List[str] = field(default_factory=list)
    limitations: List[str] = field(default_factory=list)
    notes: str = ""
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        """The record as a JSON-friendly dictionary."""
        return {
            "hypothesis": self.hypothesis,
            "assumptions": self.assumptions,
            "domain": self.domain,
            "implementation": self.implementation,
            "native_result": self.native_result,
            "representation": self.representation,
            "logical_units": self.logical_units,
            "gates_executed": self.gates_executed,
            "measurements": self.measurements,
            "reference": self.reference,
            "reference_result": self.reference_result,
            "operations_completed": self.operations_completed,
            "peak_rss_bytes": self.peak_rss_bytes,
            "ssd_bytes": self.ssd_bytes,
            "elapsed_seconds": round(self.elapsed_seconds, 6),
            "correctness": self.correctness,
            "accuracy": self.accuracy,
            "complexity": self.complexity,
            "status": self.status,
            "failed_hypotheses": list(self.failed_hypotheses),
            "limitations": list(self.limitations),
            "notes": self.notes,
            "detail": dict(self.detail),
        }


@dataclass
class Technique:
    """One experimental technique.

    A technique is a *named hypothesis with a procedure*.  The procedure
    is a callable that receives a context and returns an
    :class:`Outcome`; the framework supplies the context, the agent, the
    seed and the measurement.
    """

    number: int
    slug: str
    title: str
    phase: int
    phase_name: str
    capability: str
    run: Any

    def describe(self) -> Dict[str, Any]:
        return {
            "number": self.number,
            "slug": self.slug,
            "title": self.title,
            "phase": self.phase,
            "phase_name": self.phase_name,
            "capability": self.capability,
        }
