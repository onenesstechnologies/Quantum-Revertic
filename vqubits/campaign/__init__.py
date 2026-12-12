"""The 0.2.0 experimental campaign.

Forty experimental techniques, in four phases, executed by ten supervisory
agents with four assignments each.  Each technique produces an
:class:`~vqubits.campaign.records.Outcome` that records the hypothesis,
the assumptions, the native implementation, the V-Qubit representation,
the independent reference, the operations completed, the peak RAM and
SSD consumption, the execution time, the correctness and the complexity.

The campaign does not claim breakthroughs.  A technique that confirms
something already known says so; a technique that fails says so and
records the failure; and nothing is promoted to a discovery without an
independent implementation agreeing.
"""

from __future__ import annotations

from typing import Tuple

from .context import Context
from .records import (
    STATUS_INCONCLUSIVE,
    STATUS_REFUTED,
    STATUS_SUPPORTED,
    TECHNIQUE_FIELDS,
    Outcome,
    Technique,
)

__all__ = [
    "Context",
    "Outcome",
    "Technique",
    "TECHNIQUE_FIELDS",
    "STATUS_SUPPORTED",
    "STATUS_REFUTED",
    "STATUS_INCONCLUSIVE",
    "TECHNIQUES",
    "PHASES",
    "all_techniques",
    "techniques_for_phase",
    "technique_by_number",
]


def _phase_groups() -> Tuple[Tuple[Technique, ...], ...]:
    """Load the four phase groups.

    The phases are imported lazily and individually: a phase that fails
    to import must not make the whole campaign unimportable, and the
    phases are developed one at a time.
    """
    from .phase1 import PHASE_ONE

    groups = [PHASE_ONE]
    for name, attribute in (
        ("phase2", "PHASE_TWO"),
        ("phase3", "PHASE_THREE"),
        ("phase4", "PHASE_FOUR"),
    ):
        try:
            module = __import__(f"vqubits.campaign.{name}", fromlist=[attribute])
        except ImportError:
            continue
        group = getattr(module, attribute, None)
        if group:
            groups.append(group)
    return tuple(groups)


def _build() -> Tuple[Tuple[Tuple[Technique, ...], ...], Tuple[Technique, ...]]:
    groups = _phase_groups()
    flat = tuple(technique for group in groups for technique in group)
    return groups, flat


#: The four phases, in order.
PHASES, TECHNIQUES = _build()


def all_techniques() -> Tuple[Technique, ...]:
    """Every technique in the campaign."""
    return TECHNIQUES


def techniques_for_phase(phase: int) -> Tuple[Technique, ...]:
    """The techniques of one phase."""
    for group in PHASES:
        if group and group[0].phase == int(phase):
            return group
    raise KeyError(f"there is no phase {phase}")


def technique_by_number(number: int) -> Technique:
    """One technique, by its number."""
    for technique in TECHNIQUES:
        if technique.number == int(number):
            return technique
    raise KeyError(f"there is no technique {number}")
