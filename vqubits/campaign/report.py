"""Turning campaign measurements into a report.

The reporter writes:

* one markdown document per technique, under ``experiments/``;
* the raw measurements, as JSON, so that the numbers can be re-read by
  something other than this code;
* the performance charts, as SVG;
* the index, which is the document a reader starts from.

The charts are written as SVG by hand rather than with a plotting
library.  That keeps the report reproducible on a machine with nothing
but the engine's own dependencies installed, and it keeps the charts in
the repository as text that can be diffed.
"""

from __future__ import annotations

import json
import platform
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from ..report import redact
from .board import DiscoveryBoard
from .runner import CampaignResult
from .charts import _bar_chart, _scatter_chart

__all__ = ["CampaignReporter", "write_campaign"]


class CampaignReporter:
    """Writes the campaign's documents."""

    def __init__(
        self,
        results: Sequence[CampaignResult],
        summary: Dict[str, Any],
        root: Optional[str] = None,
    ) -> None:
        self.results = list(results)
        self.summary = dict(summary)
        self.root = (
            Path(root)
            if root is not None
            else Path("docs") / "campaign"
        )

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def environment() -> Dict[str, Any]:
        """The machine the campaign ran on."""
        info: Dict[str, Any] = {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "machine": platform.machine(),
        }
        try:
            import numpy

            info["numpy"] = numpy.__version__
        except Exception:
            info["numpy"] = None
        for module in ("sympy", "cirq"):
            try:
                imported = __import__(module)
                info[module] = getattr(imported, "__version__", "unknown")
            except Exception:
                info[module] = None
        return info

    @staticmethod
    def _human_bytes(count: int) -> str:
        value = float(int(count))
        for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
            if abs(value) < 1024.0:
                return f"{value:,.1f} {unit}"
            value /= 1024.0
        return f"{value:,.1f} PiB"

    def _experiment_markdown(self, result: CampaignResult) -> str:
        technique = result.technique
        outcome = result.outcome
        lines = [
            f"# {technique.number:02d} -- {technique.title}",
            "",
            f"*Phase {technique.phase}: {technique.phase_name}.*  ",
            f"*Agent: {result.agent}.*",
            "",
            "## Hypothesis",
            "",
            outcome.hypothesis,
            "",
            "## Assumptions and domain",
            "",
            outcome.assumptions,
            "",
            f"**Domain:** {outcome.domain}",
            "",
            "## Implementation",
            "",
            outcome.implementation,
            "",
            "## V-Qubit representation",
            "",
            f"`{outcome.representation}`",
            "",
            "| Counter | Value |",
            "| --- | ---: |",
            f"| Logical units addressed | {outcome.logical_units:,} |",
            f"| Gates executed | {outcome.gates_executed:,} |",
            f"| Measurements executed | {outcome.measurements:,} |",
            f"| Operations completed | {outcome.operations_completed:,} |",
            f"| State description bytes | {result.state_description_bytes:,} |",
            "",
            "## Independent reference",
            "",
            outcome.reference or "(none recorded)",
            "",
            "## Result",
            "",
            f"**Status:** {outcome.status}",
            "",
            f"**Native result:** {outcome.native_result or '(none)'}",
            "",
            f"**Reference result:** {outcome.reference_result}",
            "",
            f"**Correctness:** {outcome.correctness}",
            "",
            "## Measurements",
            "",
            "| Measurement | Value |",
            "| --- | ---: |",
            f"| Execution time | {result.elapsed_seconds:.6f} s |",
            f"| Peak RSS | {self._human_bytes(result.peak_rss_bytes)} |",
            f"| SSD bytes in use | {self._human_bytes(result.ssd_bytes)} |",
            f"| Operations completed | {result.operations_completed:,} |",
            f"| Logical units addressed | {result.logical_units:,} |",
            f"| Gates executed | {result.gates_executed:,} |",
            "",
            "## Computational complexity",
            "",
            outcome.complexity or "(not stated)",
            "",
        ]
        if outcome.failed_hypotheses:
            lines.append("## Failed hypotheses")
            lines.append("")
            for item in outcome.failed_hypotheses:
                lines.append(f"- {item}")
            lines.append("")
        if outcome.limitations:
            lines.append("## Limitations")
            lines.append("")
            for item in outcome.limitations:
                lines.append(f"- {item}")
            lines.append("")
        if result.error:
            lines.append("## Error")
            lines.append("")
            lines.append("```")
            lines.append(result.error)
            lines.append("```")
            lines.append("")
            lines.append("```")
            lines.append(result.traceback)
            lines.append("```")
            lines.append("")
        if outcome.notes:
            lines.append("## Note")
            lines.append("")
            lines.append(outcome.notes)
            lines.append("")
        lines.append("## Raw record")
        lines.append("")
        lines.append("```json")
        lines.append(
            json.dumps(
                redact(outcome.describe()),
                indent=2,
                sort_keys=True,
                default=str,
            )
        )
        lines.append("```")
        lines.append("")
        return "\n".join(lines)

    def _index_markdown(self, board: DiscoveryBoard) -> str:
        summary = self.summary
        lines = [
            "# Quantum Revertic -- the 0.2.0 experimental campaign",
            "",
            "Forty experimental techniques, in four phases, run by ten "
            "supervisory agents with four assignments each.  Every number "
            "below was produced by running the code in this repository; "
            "none of them is an estimate.",
            "",
            "## The result",
            "",
            "| | |",
            "| --- | ---: |",
            f"| Techniques run | {summary['total']} |",
            f"| Agreed with their independent reference | {summary['passed']} |",
            f"| Failed | {summary['failed']} |",
            f"| Raised an error | {summary['errored']} |",
            f"| Operations completed | {summary['total_operations_completed']:,} |",
            f"| Gates executed | {summary['total_gates_executed']:,} |",
            f"| Logical units addressed | {summary['total_logical_units']:,} |",
            f"| Total wall time | {summary['total_elapsed_seconds']:.3f} s |",
            f"| Peak resident memory | {self._human_bytes(summary['peak_rss_bytes'])} |",
            "",
        ]
        storage = summary.get("storage")
        if storage:
            lines.extend(
                [
                    "## Where the storage went",
                    "",
                    f"- **Source:** {storage.get('source')}",
                    f"- **Path:** {storage.get('path', '(the default location)')}",
                ]
            )
            device = storage.get("device")
            if device:
                lines.append(
                    f"- **Device:** {device.get('label')} ({device.get('path')}), "
                    f"{device.get('total_bytes', 0):,} bytes total, "
                    f"external: {device.get('external')}"
                )
            if storage.get("reason"):
                lines.append(f"- **Reason:** {storage['reason']}")
            lines.append("")
        lines.extend(
            [
            "## What this campaign did *not* do",
            "",
            "It did not produce a new mathematical result.  The techniques "
            "confirmed things the architecture already claimed, and the "
            "board records them as **established** rather than as "
            "discoveries.  The campaign's genuine output is the evidence "
            "that the claims hold, the defects it exposed, and the "
            "boundary it found between a proof and a numerical "
            "observation.",
            "",
            "## The techniques",
            "",
            "| # | Technique | Phase | Agent | Status | Correct | Ops | "
            "Time (s) |",
            "| ---: | --- | ---: | --- | --- | :-: | ---: | ---: |",
            ])
        for result in self.results:
            technique = result.technique
            lines.append(
                f"| {technique.number:02d} | [{technique.title}](experiments/"
                f"{technique.number:02d}-{technique.slug}.md) | "
                f"{technique.phase} | {result.agent} | "
                f"{result.outcome.status} | "
                f"{'yes' if result.passed else 'no'} | "
                f"{result.operations_completed:,} | "
                f"{result.elapsed_seconds:.3f} |"
            )
        lines.append("")
        lines.append("## The agents")
        lines.append("")
        lines.append("| Agent | Techniques |")
        lines.append("| --- | --- |")
        for agent, numbers in sorted(summary["by_agent"].items()):
            titles = [
                next(
                    r.technique.title
                    for r in self.results
                    if r.technique.number == number
                )
                for number in numbers
            ]
            lines.append(f"| {agent} | {', '.join(titles)} |")
        lines.append("")
        lines.append("## The phases")
        lines.append("")
        lines.append("| Phase | Name | Passed |")
        lines.append("| ---: | --- | ---: |")
        names = {
            1: "mathematical representation",
            2: "reversibility and reconstruction",
            3: "V-Qubit computational evolution",
            4: "agentic mathematical intelligence",
        }
        for phase, entry in sorted(summary["by_phase"].items(), key=lambda kv: int(kv[0])):
            lines.append(
                f"| {phase} | {names.get(int(phase), '')} | "
                f"{entry['passed']}/{entry['total']} |"
            )
        lines.append("")
        lines.append("## The board")
        lines.append("")
        lines.append(
            "The [discovery board](DISCOVERY_BOARD.md) keeps the categories "
            "apart: what was discovered, what was established, what was only "
            "observed, and what was not settled."
        )
        lines.append("")
        lines.append("## Charts")
        lines.append("")
        lines.append("![Execution time by technique](charts/execution_time.svg)")
        lines.append("")
        lines.append("![Operations by technique](charts/operations.svg)")
        lines.append("")
        lines.append("![Peak memory by technique](charts/peak_memory.svg)")
        lines.append("")
        lines.append(
            "![Description size against logical units](charts/"
            "description_scaling.svg)"
        )
        lines.append("")
        lines.append("## Environment")
        lines.append("")
        lines.append("```json")
        lines.append(json.dumps(self.environment(), indent=2, sort_keys=True))
        lines.append("```")
        lines.append("")
        return "\n".join(lines)

    # -- the single consolidated document ---------------------------------
    @staticmethod
    def _demote(markdown: str) -> str:
        """Push a document's headings down one level."""
        out: List[str] = []
        for line in markdown.splitlines():
            stripped = line.lstrip()
            if stripped.startswith("#"):
                out.append("#" + line)
            else:
                out.append(line)
        return "\n".join(out)

    def _single_markdown(self, board: DiscoveryBoard) -> str:
        """Everything the campaign produced, in one document."""
        summary = self.summary
        lines: List[str] = [
            "# Quantum Revertic -- the 0.2.0 experimental campaign (complete results)",
            "",
            "This is the single consolidated record of the campaign: the "
            "summary, the storage provenance, the discovery board and the "
            "full record of all forty techniques.",
            "",
            "## Summary",
            "",
            "| | |",
            "| --- | ---: |",
            f"| Techniques run | {summary['total']} |",
            f"| Agreed with their independent reference | {summary['passed']} |",
            f"| Failed | {summary['failed']} |",
            f"| Raised an error | {summary['errored']} |",
            f"| Operations completed | {summary['total_operations_completed']:,} |",
            f"| Gates executed | {summary['total_gates_executed']:,} |",
            f"| Logical units addressed | {summary['total_logical_units']:,} |",
            f"| Total wall time | {summary['total_elapsed_seconds']:.3f} s |",
            f"| Peak resident memory | {self._human_bytes(summary['peak_rss_bytes'])} |",
            "",
        ]
        storage = summary.get("storage")
        if storage:
            lines.extend(
                [
                    "## Storage provenance",
                    "",
                    f"- **Source:** {storage.get('source')}",
                    f"- **Path:** {storage.get('path', '(the default location)')}",
                ]
            )
            device = storage.get("device")
            if device:
                lines.append(
                    f"- **Device:** {device.get('label')} ({device.get('path')}), "
                    f"{device.get('total_bytes', 0):,} bytes total, "
                    f"external: {device.get('external')}"
                )
            if storage.get("reason"):
                lines.append(f"- **Reason:** {storage['reason']}")
            lines.append("")
        lines.extend(
            [
                "## Technique index",
                "",
                "| # | Technique | Phase | Agent | Status | Correct | Ops | Time (s) |",
                "| ---: | --- | ---: | --- | --- | :-: | ---: | ---: |",
            ]
        )
        for result in self.results:
            technique = result.technique
            lines.append(
                f"| {technique.number:02d} | {technique.title} | "
                f"{technique.phase} | {result.agent} | "
                f"{result.outcome.status} | "
                f"{'yes' if result.passed else 'no'} | "
                f"{result.operations_completed:,} | "
                f"{result.elapsed_seconds:.3f} |"
            )
        lines.append("")
        lines.append("## The phases")
        lines.append("")
        lines.append("| Phase | Name | Passed |")
        lines.append("| ---: | --- | ---: |")
        names = {
            1: "mathematical representation",
            2: "reversibility and reconstruction",
            3: "V-Qubit computational evolution",
            4: "agentic mathematical intelligence",
        }
        for phase, entry in sorted(summary["by_phase"].items(), key=lambda kv: int(kv[0])):
            lines.append(
                f"| {phase} | {names.get(int(phase), '')} | "
                f"{entry['passed']}/{entry['total']} |"
            )
        lines.append("")
        lines.append("## The agents")
        lines.append("")
        lines.append("| Agent | Techniques |")
        lines.append("| --- | --- |")
        for agent, numbers in sorted(summary["by_agent"].items()):
            titles = [
                next(
                    r.technique.title
                    for r in self.results
                    if r.technique.number == number
                )
                for number in numbers
            ]
            lines.append(f"| {agent} | {', '.join(titles)} |")
        lines.append("")
        lines.append("## Environment")
        lines.append("")
        lines.append("```json")
        lines.append(json.dumps(self.environment(), indent=2, sort_keys=True))
        lines.append("```")
        lines.append("")
        lines.append(self._demote(board.markdown()))
        lines.append("")
        for result in self.results:
            lines.append(self._demote(self._experiment_markdown(result)))
            lines.append("")
        return "\n".join(lines)

    # -- writing -----------------------------------------------------------
    def write(self) -> Dict[str, str]:
        """Write every document and return the paths written."""
        self.root.mkdir(parents=True, exist_ok=True)
        experiments = self.root / "experiments"
        experiments.mkdir(parents=True, exist_ok=True)
        charts = self.root / "charts"
        charts.mkdir(parents=True, exist_ok=True)

        written: Dict[str, str] = {}

        # The experiments, one document each.
        for result in self.results:
            path = experiments / (
                f"{result.technique.number:02d}-{result.technique.slug}.md"
            )
            path.write_text(
                redact(self._experiment_markdown(result)), encoding="utf-8"
            )
            written[f"experiment_{result.technique.number:02d}"] = str(path)

        # The raw measurements.
        # The local account name is redacted everywhere, not only in the
        # results: a published report should say which device was used,
        # not whose it is.
        raw = redact(
            {
                "title": "Quantum Revertic 0.2.0 campaign -- raw measurements",
                "generated": time.time(),
                "environment": self.environment(),
                "summary": self.summary,
                "results": [result.describe() for result in self.results],
            }
        )
        raw_path = self.root / "campaign_benchmarks.json"
        raw_path.write_text(
            json.dumps(raw, indent=2, sort_keys=True, default=str), encoding="utf-8"
        )
        written["benchmarks"] = str(raw_path)

        # The charts.
        labels = [f"{r.technique.number:02d} {r.technique.slug}" for r in self.results]
        (charts / "execution_time.svg").write_text(
            _bar_chart(
                "Wall-clock time per technique (seconds)",
                labels,
                [r.elapsed_seconds for r in self.results],
                unit=" s",
            ),
            encoding="utf-8",
        )
        (charts / "operations.svg").write_text(
            _bar_chart(
                "Operations completed per technique",
                labels,
                [float(r.operations_completed) for r in self.results],
            ),
            encoding="utf-8",
        )
        (charts / "peak_memory.svg").write_text(
            _bar_chart(
                "Peak resident memory per technique (bytes)",
                labels,
                [float(r.peak_rss_bytes) for r in self.results],
            ),
            encoding="utf-8",
        )
        (charts / "description_scaling.svg").write_text(
            _scatter_chart(
                "State description against the number of logical units",
                ["100", "1k", "10k", "100k", "1M", "10M"],
                [100, 1_000, 10_000, 100_000, 1_000_000, 10_000_000],
                [
                    (
                        "compressed family",
                        [64, 64, 64, 64, 64, 64],
                    ),
                    (
                        "dense state (bytes/64)",
                        [
                            2 ** n * 16 / 64.0
                            for n in (7, 10, 14, 17, 20, 24)
                        ],
                    ),
                ],
                x_unit="logical units (log scale)",
                y_unit="description bytes (log scale)",
            ),
            encoding="utf-8",
        )
        written["charts"] = str(charts)

        # The board.
        board = DiscoveryBoard(self.root / "board.jsonl")
        # A report is a snapshot, so the board is emptied first: writing
        # the report twice must not double the file.
        board.reset()
        board.publish_all(board.collect(self.results))
        board_path = self.root / "DISCOVERY_BOARD.md"
        board_path.write_text(redact(board.markdown()), encoding="utf-8")
        written["board"] = str(board_path)
        written["board_jsonl"] = str(board.path)

        # The index.
        index_path = self.root / "README.md"
        index_path.write_text(
            redact(self._index_markdown(board)), encoding="utf-8"
        )
        written["index"] = str(index_path)

        # The single consolidated document: the whole campaign in one file.
        single_path = self.root / "RESULTS.md"
        single_path.write_text(
            redact(self._single_markdown(board)), encoding="utf-8"
        )
        written["results"] = str(single_path)

        return written


def write_campaign(
    results: Sequence[CampaignResult],
    summary: Dict[str, Any],
    root: Optional[str] = None,
) -> Dict[str, str]:
    """Write the whole campaign report and return the paths."""
    return CampaignReporter(results, summary, root).write()

