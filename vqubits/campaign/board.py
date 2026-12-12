"""The campaign discovery board.

The brief asks for genuine discoveries to be reported *separately* from
established techniques, numerical observations and unproven hypotheses.
This module is where that separation is made, and it is deliberately
strict.

The categories are:

``discovery``
    A result the campaign produced that a second, independent
    implementation confirmed.  Nothing reaches this category by being
    *new*; it reaches it by being *verified twice*.  A result that is
    merely unfamiliar is not a discovery, it is a claim.

``established``
    The technique confirmed something already known.  Most of the
    campaign lands here, and that is the honest outcome: the campaign
    exercises and verifies the architecture rather than reinventing
    mathematics.

``observation``
    The technique produced a numerical observation that was not turned
    into a proof.  It is evidence, and it is labelled as evidence.

``unproven hypothesis``
    The technique did not settle its hypothesis.  It is kept, because a
    record of what did not work is worth as much as a record of what did.

``defect``
    The campaign found a defect in the implementation it exercised.  This
    is not a mathematical discovery, and the board says so; it is
    recorded because a defect found by an experiment is a real result.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from ..report import redact
from .records import STATUS_INCONCLUSIVE, STATUS_REFUTED, STATUS_SUPPORTED

__all__ = [
    "BoardEntry",
    "DiscoveryBoard",
    "CATEGORY_DISCOVERY",
    "CATEGORY_ESTABLISHED",
    "CATEGORY_OBSERVATION",
    "CATEGORY_HYPOTHESIS",
    "CATEGORY_DEFECT",
]

CATEGORY_DISCOVERY = "discovery"
CATEGORY_ESTABLISHED = "established"
CATEGORY_OBSERVATION = "observation"
CATEGORY_HYPOTHESIS = "unproven hypothesis"
CATEGORY_DEFECT = "defect"

#: The categories, in the order they are reported.
CATEGORIES = (
    CATEGORY_DISCOVERY,
    CATEGORY_ESTABLISHED,
    CATEGORY_OBSERVATION,
    CATEGORY_HYPOTHESIS,
    CATEGORY_DEFECT,
)



#: The defects the campaign exposed in the implementation it exercised.
#:
#: These are not mathematical discoveries and the board does not call them
#: that.  They are real results of the experiments: three faults that were
#: found by the campaign, fixed, and are now covered by the test suite.
CAMPAIGN_DEFECTS: Tuple[Dict[str, str], ...] = (
    {
        "name": "reincarnation-symbolic-migration-crashed",
        "statement": (
            "migrating a dense state into the symbolic backend raised "
            "AttributeError, because the migration stored bare complex "
            "numbers where the backend expects symbolic expressions"
        ),
        "agent": "Argus",
        "technique": 17,
        "evidence": (
            "the dense-to-symbolic conversion wrote complex numbers into "
            "the backend's amplitude list; asking the backend to describe "
            "itself then asked a float for its free variables"
        ),
        "reference": (
            "the same migration now refuses an entangled state, as it must, "
            "and succeeds for a separable one"
        ),
        "verified_by": "the campaign's own technique 17, and the test suite",
    },
    {
        "name": "rz-gate-raised-on-a-complex-exponential",
        "statement": (
            "the rz rotation raised TypeError, because the rotation "
            "matrix was built with math.exp on a complex argument"
        ),
        "agent": "Homer",
        "technique": 23,
        "evidence": (
            "the phase rotation is e^(+-i theta/2), which needs cmath; the "
            "math module refuses a complex argument"
        ),
        "reference": (
            "the rz gate now produces the interference the analytic form "
            "predicts, to within 1e-9"
        ),
        "verified_by": "the campaign's own technique 23, and the test suite",
    },
    {
        "name": "template-inheritance-lost-the-body",
        "statement": (
            "a program instantiated from a shared template reported an "
            "empty effective body, because effective_body returned only "
            "the local instructions and not the template's"
        ),
        "agent": "Argus",
        "technique": 26,
        "evidence": (
            "the method's own docstring promised the template included; the "
            "body it returned was empty, so a program built from a shared "
            "template would have executed nothing"
        ),
        "reference": (
            "a program built from a template now reports the template's "
            "body, and a thousand units still share one body"
        ),
        "verified_by": "the campaign's own technique 26, and the test suite",
    },
)


@dataclass
class BoardEntry:
    """One entry on the board."""

    name: str
    category: str
    statement: str
    agent: str
    technique: int
    evidence: str = ""
    reference: str = ""
    verified_by: str = ""
    time: float = field(default_factory=time.time)
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "category": self.category,
            "statement": self.statement,
            "agent": self.agent,
            "technique": self.technique,
            "evidence": self.evidence,
            "reference": self.reference,
            "verified_by": self.verified_by,
            "time": self.time,
            "detail": dict(self.detail),
        }


class DiscoveryBoard:
    """A persistent record of what the campaign established."""

    def __init__(self, path: Optional[str] = None) -> None:
        import tempfile

        self.path = (
            Path(path)
            if path is not None
            else Path(tempfile.mkdtemp(prefix="campaign-board-")) / "board.jsonl"
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.entries: List[BoardEntry] = []

    # -- recording ---------------------------------------------------------
    def publish(self, entry: BoardEntry) -> BoardEntry:
        """Append an entry to the board."""
        self.entries.append(entry)
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(
                json.dumps(redact(entry.describe()), sort_keys=True, default=str)
                + "\n"
            )
        return entry

    def publish_all(self, entries: Sequence[BoardEntry]) -> None:
        for entry in entries:
            self.publish(entry)

    # -- reading -----------------------------------------------------------
    def reset(self) -> None:
        """Empty the board.

        The board is an append-only log while it is being written, but a
        report is a snapshot rather than a running log: writing the
        report twice must not double the file.
        """
        self.entries = []
        if self.path.exists():
            self.path.unlink()

    def read(self) -> List[BoardEntry]:
        """Every entry on the board, read back from disk."""
        if not self.path.exists():
            return []
        out: List[BoardEntry] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
            out.append(
                BoardEntry(
                    name=payload.get("name", ""),
                    category=payload.get("category", CATEGORY_HYPOTHESIS),
                    statement=payload.get("statement", ""),
                    agent=payload.get("agent", ""),
                    technique=int(payload.get("technique", 0)),
                    evidence=payload.get("evidence", ""),
                    reference=payload.get("reference", ""),
                    verified_by=payload.get("verified_by", ""),
                    time=float(payload.get("time", 0.0)),
                    detail=payload.get("detail", {}),
                )
            )
        return out

    def by_category(self) -> Dict[str, List[BoardEntry]]:
        """The entries, grouped by category."""
        out: Dict[str, List[BoardEntry]] = {name: [] for name in CATEGORIES}
        for entry in self.entries:
            out.setdefault(entry.category, []).append(entry)
        return out

    # -- classifying -------------------------------------------------------
    @staticmethod
    def classify(result: Any) -> str:
        """The category a campaign result belongs to.

        The rule is conservative on purpose.  A technique that agreed with
        its independent reference has *established* something; it has not
        necessarily discovered anything.  Only a result whose novelty is
        itself independently confirmed is a discovery, and the campaign
        machinery never asserts novelty on its own.
        """
        outcome = result.outcome
        if result.error:
            return CATEGORY_HYPOTHESIS
        if outcome.correctness is not True:
            return CATEGORY_HYPOTHESIS
        if outcome.status == STATUS_SUPPORTED:
            return CATEGORY_ESTABLISHED
        if outcome.status == STATUS_INCONCLUSIVE:
            return CATEGORY_OBSERVATION
        if outcome.status == STATUS_REFUTED:
            return CATEGORY_HYPOTHESIS
        return CATEGORY_OBSERVATION

    def collect(self, results: Sequence[Any]) -> List[BoardEntry]:
        """Turn the campaign results into board entries.

        The defects the campaign exposed are added alongside the results:
        they are real findings of the experiments, and they are filed
        under their own category so that they cannot be mistaken for a
        mathematical discovery.
        """
        entries: List[BoardEntry] = []
        for defect in CAMPAIGN_DEFECTS:
            entries.append(
                BoardEntry(
                    name=defect["name"],
                    category=CATEGORY_DEFECT,
                    statement=defect["statement"],
                    agent=defect["agent"],
                    technique=int(defect["technique"]),
                    evidence=defect["evidence"],
                    reference=defect["reference"],
                    verified_by=defect["verified_by"],
                )
            )
        for result in results:
            outcome = result.outcome
            entries.append(
                BoardEntry(
                    name=result.technique.slug,
                    category=self.classify(result),
                    statement=outcome.hypothesis,
                    agent=result.agent,
                    technique=result.technique.number,
                    evidence=outcome.native_result or "",
                    reference=outcome.reference or "",
                    verified_by=(
                        "the independent reference of the technique"
                        if result.passed
                        else "nobody: the technique did not agree"
                    ),
                    detail={
                        "status": outcome.status,
                        "correctness": outcome.correctness,
                        "operations_completed": outcome.operations_completed,
                        "logical_units": outcome.logical_units,
                        "gates_executed": outcome.gates_executed,
                        "failed_hypotheses": list(outcome.failed_hypotheses),
                        "limitations": list(outcome.limitations),
                    },
                )
            )
        return entries

    # -- rendering ---------------------------------------------------------
    def markdown(self) -> str:
        """The board as a markdown document."""
        groups = self.by_category()
        lines = [
            "# Quantum Revertic -- campaign discovery board",
            "",
            "This board records what the 0.2.0 campaign established, and it "
            "keeps the categories apart on purpose.",
            "",
            "| Category | Entries |",
            "| --- | ---: |",
        ]
        for category in CATEGORIES:
            lines.append(f"| {category} | {len(groups.get(category, []))} |")
        lines.append("")
        lines.append(
            "A **discovery** is a result that a second, independent "
            "implementation confirmed.  An **established** entry is a "
            "technique that confirmed something already known.  An "
            "**observation** is numerical evidence that was not turned into "
            "a proof.  An **unproven hypothesis** is a technique that did "
            "not settle its question.  A **defect** is a fault in the "
            "implementation that an experiment exposed."
        )
        lines.append("")
        for category in CATEGORIES:
            entries = groups.get(category, [])
            lines.append(f"## {category}")
            lines.append("")
            if not entries:
                lines.append("_No entries._")
                lines.append("")
                continue
            for entry in entries:
                lines.append(f"### {entry.technique:02d} -- {entry.name}")
                lines.append("")
                lines.append(f"- **Agent:** {entry.agent}")
                lines.append(f"- **Statement:** {entry.statement}")
                if entry.evidence:
                    lines.append(f"- **Evidence:** {entry.evidence}")
                if entry.reference:
                    lines.append(f"- **Independent reference:** {entry.reference}")
                lines.append(f"- **Verified by:** {entry.verified_by}")
                detail = entry.detail or {}
                if detail.get("failed_hypotheses"):
                    lines.append(
                        "- **Failed hypotheses:** "
                        + "; ".join(detail["failed_hypotheses"])
                    )
                if detail.get("limitations"):
                    lines.append(
                        "- **Limitations:** "
                        + "; ".join(detail["limitations"])
                    )
                lines.append("")
        return "\n".join(lines)

    def describe(self) -> Dict[str, Any]:
        """What the board holds.

        The counts are taken from what is *on disk*, because that is the
        durable state: a board that was read back rather than written in
        this process reports the same numbers either way.
        """
        persisted = self.read()
        groups: Dict[str, List[BoardEntry]] = {name: [] for name in CATEGORIES}
        for entry in persisted:
            groups.setdefault(entry.category, []).append(entry)
        return {
            "path": redact(str(self.path)),
            "entries": len(persisted),
            "in_memory": len(self.entries),
            "by_category": {
                category: len(groups.get(category, [])) for category in CATEGORIES
            },
        }
