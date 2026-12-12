"""Turning benchmark measurements into a reproducible report.

The report is written from measurements, never from expectations.  Every
number in it came from a run on this machine, and the report records the
environment it was produced in so that a later reader can tell whether the
numbers are comparable.
"""

from __future__ import annotations

import json
import os
import platform
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np

from .bench import BenchmarkSuite

__all__ = ["build_report", "write_report", "environment", "redact"]


#: A Windows user directory, whatever the account is called.
#:
#: The home directory is known at run time, but a report can also contain a
#: path built by another account (a temporary directory created by a
#: sandbox, for instance).  The pattern catches those too, so that no
#: account name survives into a published artefact.  The separator is
#: matched greedily, because a path inside an embedded JSON document has
#: its backslashes escaped and therefore doubled.
#: The Windows application-data directory, whatever the account is called.
#:
#: A temporary directory underneath it says nothing about the mathematics, but
#: it does describe the account's private directory tree, and a published
#: artefact is supposed to name the device rather than the account.  The whole
#: chain is replaced by one placeholder.
_WINDOWS_APPDATA = re.compile(
    r"(?i)\bAppData(?:[\\/]+(?:Local|Roaming))?(?:[\\/]+Temp)?"
    r"(?:[\\/]+tmp[A-Za-z0-9_.-]+)?"
)

_WINDOWS_USER = re.compile(r"(?i)([A-Z]:[\\/]+Users[\\/]+)[^\\/\s\"'|,;]+")


def redact(value: Any) -> Any:
    """Replace the local user directory in a path with a placeholder.

    A published report should say *which* device was used, not the name of
    the account that ran the measurement.  The drive letter and the rest of
    the path are kept, because they are the informative part.

    The redaction is applied to the whole payload rather than to one
    field, because a path can turn up anywhere: in an environment
    description, in the storage provenance, or inside an experiment's
    recorded detail.
    """
    home = os.path.expanduser("~")
    if isinstance(value, str):
        text = value
        if home and home != os.sep:
            # The plain form, and the JSON-escaped form of the same path.
            text = text.replace(home, "<home>")
            text = text.replace(home.replace("\\", "\\\\"), "<home>")
        text = _WINDOWS_APPDATA.sub("<profile>", text)
        return _WINDOWS_USER.sub(r"\1<user>", text)
    if isinstance(value, dict):
        return {key: redact(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact(item) for item in value)
    return value

#: The honest statement of what this architecture does and does not claim.
SCOPE_STATEMENT = """\
This report distinguishes two things that are easy to confuse.

**Logical units allocated** is a bookkeeping number.  It says that an
address exists and can be addressed individually.  It says nothing about
whether a quantum state was computed.

**Quantum work performed** is the number of gates executed and measurements
taken, together with the size of the mathematical description that held the
state.

The V-Qubit architecture makes the first number enormous and the second
number small.  That is a real result for *structured* states, and it is not
a result for arbitrary states: the compressed backends describe families
(GHZ, Bell pairs, uniform products, Clifford states), and an arbitrary
n-qubit state is still out of reach.  The dense baseline below shows where
the wall is.
"""


def environment() -> Dict[str, Any]:
    """Describe the machine the measurements were taken on."""
    info: Dict[str, Any] = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "numpy": np.__version__,
    }
    try:
        import psutil

        memory = psutil.virtual_memory()
        info["total_ram_bytes"] = int(memory.total)
        info["available_ram_bytes"] = int(memory.available)
    except Exception:  # pragma: no cover - psutil is optional
        info["total_ram_bytes"] = None
    for module in ("cirq", "qiskit", "sympy"):
        try:
            imported = __import__(module)
            info[module] = getattr(imported, "__version__", "unknown")
        except Exception:
            info[module] = None
    return info


def build_report(
    suite: BenchmarkSuite,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Assemble the report as a JSON-friendly dictionary."""
    rows = [result.describe() for result in suite.results]
    supported = [r for r in suite.results if r.supported]
    curve = [r for r in suite.results if r.workload == "dense_curve"]
    curve_points = [
        {
            "qubits": r.scale,
            "bytes": r.state_description_bytes,
            "seconds": round(r.elapsed_seconds, 6),
        }
        for r in sorted(curve, key=lambda r: r.scale)
    ]
    return {
        "title": "Quantum Revertic V-Qubit benchmark report",
        "generated": time.time(),
        "environment": environment(),
        "scope": SCOPE_STATEMENT,
        "rows": rows,
        "findings": suite.findings(),
        "dense_exponential_curve": curve_points,
        "counts": {
            "rows": len(rows),
            "supported": len(supported),
            "unsupported": len(rows) - len(supported),
            "max_logical_units": max((r.logical_units for r in supported), default=0),
        },
        "extra": extra or {},
    }


def _markdown(report: Dict[str, Any], suite: BenchmarkSuite) -> str:
    lines: List[str] = []
    lines.append("# Quantum Revertic -- V-Qubit benchmark report")
    lines.append("")
    lines.append(
        f"Generated: "
        f"{time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(report['generated']))}"
    )
    env = report["environment"]
    lines.append("")
    lines.append("## Environment")
    lines.append("")
    lines.append("| key | value |")
    lines.append("| --- | --- |")
    for key in (
        "python",
        "platform",
        "machine",
        "numpy",
        "cirq",
        "qiskit",
        "sympy",
        "total_ram_bytes",
    ):
        lines.append(f"| {key} | {env.get(key)} |")
    lines.append("")
    lines.append("## Scope")
    lines.append("")
    lines.append(report["scope"])
    lines.append("")
    lines.append("## Measurements")
    lines.append("")
    lines.append("```")
    lines.append(suite.table())
    lines.append("```")
    lines.append("")
    lines.append(
        "`desc_KiB` is the size of the mathematical description of the state; "
        "`gates` and `meas` are the quantum work actually performed; "
        "`units` is the logical-unit count."
    )
    lines.append("")
    lines.append("## The dense baseline")
    lines.append("")
    lines.append("| qubits | amplitude bytes | seconds |")
    lines.append("| ---: | ---: | ---: |")
    for point in report["dense_exponential_curve"]:
        lines.append(
            f"| {point['qubits']} | {point['bytes']:,} | {point['seconds']:.6f} |"
        )
    lines.append("")
    lines.append("## Findings")
    lines.append("")
    for finding in report["findings"]:
        lines.append(f"- {finding}")
    lines.append("")
    lines.append("## What this does not establish")
    lines.append("")
    for line in (
        "Ten million V-Qubits is an *architectural target*: the address space "
        "holds ten million individually addressable units, and the compressed "
        "backends describe ten-million-qubit *structured* states exactly.",
        "Equivalence to ten million arbitrarily entangled physical qubits is "
        "**not** established and is not claimed.  A generic n-qubit state still "
        "needs 2**n amplitudes; the dense curve above is the measurement of "
        "that wall, not a theoretical argument.",
        "Logical units allocated are never reported as quantum computation.  "
        "The `gates` and `meas` columns are the quantum work.",
        "The stabiliser backend is exact but costs O(n^2) bytes, so it does not "
        "reach ten million qubits; the O(1) backends reach that scale only for "
        "the families they describe.",
    ):
        lines.append(f"- {line}")
    lines.append("")
    return "\n".join(lines)


def write_report(
    suite: BenchmarkSuite,
    directory: Path,
    extra: Optional[Dict[str, Any]] = None,
) -> Dict[str, Path]:
    """Write the report as JSON and Markdown."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    report = redact(build_report(suite, extra))
    json_path = directory / "vqubit_benchmarks.json"
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True), encoding="utf-8")
    md_path = directory / "VQUBIT_BENCHMARK.md"
    md_path.write_text(_markdown(report, suite), encoding="utf-8")
    return {"json": json_path, "markdown": md_path}
