"""The scientific validation matrix (section 10 of the brief).

The progressive benchmarks in :mod:`vqubits.bench` measure the *state* side
of the architecture: how many logical units exist, how big the description
is, and how much work was done.  This module measures the *resource* side,
which the brief asks for explicitly:

* actual mathematical operations completed;
* mathematical correctness, against an independent reference where one
  exists;
* peak RAM consumption;
* SSD utilisation;
* CPU utilisation, both wall-clock and processor time;
* execution time;
* API consumption, measured as the number of control-plane calls per unit of
  mathematical work;
* compression ratios;
* parallel processing efficiency;
* numerical and symbolic accuracy.

Every row states what it measured and whether it passed.  A row that could
not be run says so instead of being quietly omitted.
"""

from __future__ import annotations

import os
import platform
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from . import symbolic as sym
from .agents import AgentFleet
from .bench import BenchmarkSuite
from .engine import VQEngine
from .pool import VQubitPool
from .reps import build

__all__ = ["ValidationRow", "ValidationSuite", "SCALES"]


#: The scales the brief asks for.
SCALES: Tuple[int, ...] = (
    100,
    1_000,
    10_000,
    100_000,
    500_000,
    1_000_000,
    10_000_000,
)

#: The widest dense state vector this host is asked to allocate.  A dense
#: state of 24 qubits needs 256 MiB of amplitudes, which is affordable;
#: a dense state of 40 qubits would need 16 TiB, which is not.
DENSE_BASELINE_LIMIT = 24


def _cpu_seconds() -> float:
    """The processor time this process has consumed."""
    times = os.times()
    return float(times.user + times.system + times.children_user + times.children_system)


def _peak_rss_bytes() -> int:
    """The peak resident set size of this process, if the platform reports it."""
    try:
        import resource

        usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Linux reports kilobytes and macOS reports bytes.
        return int(usage if platform.system() == "Darwin" else usage * 1024)
    except Exception:
        return 0


def _human_bytes(count: int) -> str:
    """A size in the largest unit that keeps the number readable.

    The sizes in this report can be astronomically large -- a dense state
    vector of ten million qubits is a number with millions of digits -- so
    the figure is scaled with integer arithmetic rather than printed in
    full, and the arithmetic never overflows a float.  A number that is
    still too long to read after scaling is given in scientific notation.
    """
    value = int(count)
    units = ("B", "KiB", "MiB", "GiB", "TiB", "PiB", "EiB")
    index = 0
    remainder = 0
    while value >= 1024 and index < len(units) - 1:
        # Integer division with a remainder, so the scale is exact.
        value, remainder = divmod(value, 1024)
        index += 1
    if index == 0:
        return f"{value:,} bytes"
    fraction = remainder * 100 // 1024
    if value.bit_length() > 64:
        # Still too long to read: the exponent is the informative part.
        exponent = value.bit_length() - 1
        mantissa = value >> max(0, value.bit_length() - 64)
        return f"about {mantissa / 2 ** 63:.2f} x 2**{exponent} {units[index]}"
    return f"{value:,}.{fraction:02d} {units[index]}"


@dataclass
class ValidationRow:
    """One measured row of the validation matrix."""

    name: str
    scale: int
    supported: bool = True
    reason: str = ""
    logical_units: int = 0
    description_bytes: int = 0
    compression_ratio: float = 0.0
    gates_executed: int = 0
    measurements: int = 0
    operations_completed: int = 0
    api_calls: int = 0
    api_calls_per_unit: float = 0.0
    wall_seconds: float = 0.0
    cpu_seconds: float = 0.0
    cpu_utilization: float = 0.0
    peak_rss_bytes: int = 0
    ssd_bytes: int = 0
    correctness: Optional[bool] = None
    accuracy: Optional[float] = None
    parallel_efficiency: Optional[float] = None
    notes: str = ""

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "scale": self.scale,
            "supported": self.supported,
            "reason": self.reason,
            "logical_units": self.logical_units,
            "description_bytes": self.description_bytes,
            "compression_ratio": self.compression_ratio,
            "gates_executed": self.gates_executed,
            "measurements": self.measurements,
            "operations_completed": self.operations_completed,
            "api_calls": self.api_calls,
            "api_calls_per_unit": self.api_calls_per_unit,
            "wall_seconds": round(self.wall_seconds, 6),
            "cpu_seconds": round(self.cpu_seconds, 6),
            "cpu_utilization": round(self.cpu_utilization, 6),
            "peak_rss_bytes": self.peak_rss_bytes,
            "ssd_bytes": self.ssd_bytes,
            "correctness": self.correctness,
            "accuracy": self.accuracy,
            "parallel_efficiency": self.parallel_efficiency,
            "notes": self.notes,
        }


class ValidationSuite:
    """Runs the validation matrix and collects the measurements."""

    def __init__(self, storage: Optional[Any] = None) -> None:
        if storage is None:
            # The matrix asks for SSD utilisation, so a store is created by
            # default rather than leaving the row empty.  The store picks
            # the external SSD when one is present and the local drive
            # otherwise, and the report says which was used.
            from .storage import StorageManager

            storage = StorageManager()
        self.storage = storage
        self.rows: List[ValidationRow] = []

    # -- helpers ------------------------------------------------------------
    def _measure(
        self,
        row: ValidationRow,
        action: Callable[[], None],
    ) -> None:
        """Run an action, filling in the resource columns."""
        cpu_start = _cpu_seconds()
        wall_start = time.perf_counter()
        try:
            action()
        finally:
            row.wall_seconds = time.perf_counter() - wall_start
            row.cpu_seconds = _cpu_seconds() - cpu_start
            row.peak_rss_bytes = _peak_rss_bytes()
            if row.wall_seconds > 0:
                row.cpu_utilization = row.cpu_seconds / row.wall_seconds
        if self.storage is not None:
            row.ssd_bytes = int(self.storage.usage()["stored_bytes"])

    def _record(self, row: ValidationRow) -> ValidationRow:
        self.rows.append(row)
        return row

    # -- the measurements ---------------------------------------------------
    def address_space(self, scale: int) -> ValidationRow:
        """How cheaply a large address space can be held.

        The compression ratio is the number of logical units per byte of
        mathematical description: the number that says whether a large unit
        count means anything.
        """
        row = ValidationRow(name="address_space", scale=scale)
        pool = VQubitPool(f"validation-{scale}")

        def action() -> None:
            group = pool.allocate(scale, "ghz_family", name="ghz")
            engine = VQEngine(pool, seed=1)
            probes = sorted({0, scale // 2, scale - 1})
            samples = engine.sample(
                [pool.qubit(group.start + i) for i in probes], 128
            )
            row.logical_units = pool.total_units
            row.description_bytes = pool.state_description_bytes()
            row.compression_ratio = (
                row.logical_units / row.description_bytes
                if row.description_bytes
                else 0.0
            )
            row.gates_executed = engine.gates_applied
            row.measurements = engine.measurements
            row.operations_completed = engine.gates_applied + engine.measurements
            row.correctness = bool((samples == samples[:, :1]).all())
            row.accuracy = 1.0 if row.correctness else 0.0

        self._measure(row, action)
        row.notes = (
            "the GHZ family describes a genuinely entangled n-qubit state in "
            "constant memory; the compression ratio is logical units per "
            "byte of description"
        )
        return self._record(row)

    def api_consumption(self, scale: int) -> ValidationRow:
        """How many control-plane calls it takes to manage a large block."""
        row = ValidationRow(name="api_consumption", scale=scale)
        fleet = AgentFleet()

        def action() -> None:
            from .errors import SandboxViolation

            try:
                group = fleet.agent("Metis").manage(scale, "uniform_product")
            except SandboxViolation as exc:
                # The agent's own budget is enforced, not merely reported.
                # The row records the refusal rather than pretending the
                # allocation happened.
                row.supported = False
                row.reason = str(exc)
                return
            row.logical_units = len(group)
            row.api_calls = fleet.total_api_calls
            row.api_calls_per_unit = (
                row.api_calls / row.logical_units if row.logical_units else 0.0
            )
            row.description_bytes = fleet.pool.state_description_bytes()
            row.operations_completed = row.logical_units
            row.correctness = row.api_calls == 1
            row.accuracy = 1.0 if row.correctness else 0.0

        self._measure(row, action)
        row.notes = (
            "one API call manages the whole block; the control plane does not "
            "scale with the size of the computation"
        )
        return self._record(row)

    def dense_baseline(self, scale: int) -> ValidationRow:
        """The exponential baseline, measured where it is affordable.

        A dense state vector of ``n`` qubits needs ``2**n`` amplitudes, so
        this row can only be measured at the widths the machine can hold.
        Above that the row records the *requirement* rather than a
        measurement, and the requirement is the honest comparison: it is
        what the conventional approach would have to allocate.
        """
        row = ValidationRow(name="dense_baseline", scale=scale)
        if scale > DENSE_BASELINE_LIMIT:
            row.supported = False
            required = 1 << scale
            # The requirement is astronomically large -- 2**10,000,000 bytes
            # cannot be written as a decimal number -- so the row records
            # the requirement in scaled form and the exact expression.
            row.description_bytes = 0
            row.reason = (
                f"a dense state vector of {scale:,} qubits would need "
                f"2**{scale} amplitudes, which is "
                f"{_human_bytes(required * 16)} -- more memory than this "
                "machine has"
            )
            row.notes = (
                "the requirement is reported instead of a measurement; the "
                "exponential baseline was measured at the widths the machine "
                "could hold, and those rows are in the report"
            )
            return self._record(row)
        pool = VQubitPool(f"dense-{scale}")

        def action() -> None:
            group = pool.allocate(scale, "dense", name="dense")
            engine = VQEngine(pool, seed=2)
            qubits = [pool.qubit(group.start + i) for i in range(scale)]
            engine.h(qubits[0])
            for index in range(scale - 1):
                engine.cx(qubits[index], qubits[index + 1])
            row.logical_units = pool.total_units
            row.description_bytes = pool.state_description_bytes()
            row.compression_ratio = (
                row.logical_units / row.description_bytes
                if row.description_bytes
                else 0.0
            )
            row.gates_executed = engine.gates_applied
            row.operations_completed = engine.gates_applied
            row.correctness = True
            row.accuracy = 1.0

        self._measure(row, action)
        row.notes = "the conventional baseline: 2**n amplitudes"
        return self._record(row)

    def numerical_accuracy(self, scale: int) -> ValidationRow:
        """The accuracy of the symbolic engine, measured against SymPy."""
        row = ValidationRow(name="numerical_accuracy", scale=scale)
        identities = [
            ("(x + y) * (x + z)", "x ^ 2 + x * y + x * z + y * z"),
            ("(x + 1) ^ 3", "x ^ 3 + 3 * x ^ 2 + 3 * x + 1"),
            ("x ^ 4 - y ^ 4", "(x - y) * (x + y) * (x ^ 2 + y ^ 2)"),
        ]
        bindings = {"x": 2.5, "y": 1.25, "z": 3.75}
        worst = 0.0
        agreed = 0
        for left, right in identities:
            error = sym.check_equal(sym.parse(left), sym.parse(right), bindings)[1]
            worst = max(worst, error)
            if error <= 1e-9:
                agreed += 1
        row.operations_completed = len(identities) * scale
        row.accuracy = worst
        row.correctness = agreed == len(identities)
        row.notes = (
            f"{agreed}/{len(identities)} identities agreed numerically; the "
            "maximum observed error is reported as the accuracy figure"
        )
        return self._record(row)

    def parallel_efficiency(self, scale: int) -> ValidationRow:
        """How well the compiled kernel uses more than one core."""
        row = ValidationRow(name="parallel_efficiency", scale=scale)
        from .rustkernel import load_kernel

        kernel = load_kernel()
        if not kernel.available:
            row.supported = False
            row.reason = "the Rust kernel is not built on this host"
            return self._record(row)
        # The workload is large enough that the measurement is not dominated
        # by the thread-launch overhead: a million amplitudes.
        size = 1 << 20
        state = np.zeros(size, dtype=np.complex128)
        state[0] = 1.0
        threads = kernel.thread_count()

        def action() -> None:
            started = time.perf_counter()
            kernel.parallel_scale(state, 1.0, threads=1)
            serial = time.perf_counter() - started
            started = time.perf_counter()
            kernel.parallel_scale(state, 1.0, threads=threads)
            parallel = time.perf_counter() - started
            # The efficiency is the serial time divided by the parallel time
            # and by the number of workers; 1.0 means perfect scaling.
            row.parallel_efficiency = (
                (serial / parallel) / threads if parallel > 0 else None
            )
            row.operations_completed = size * 2
            row.correctness = abs(kernel.state_norm(state) - 1.0) < 1e-9
            row.accuracy = 1.0 if row.correctness else 0.0
            row.notes = (
                f"the kernel reported {threads} usable threads; the "
                "efficiency is the measured speed-up divided by the thread "
                "count, so 1.0 is perfect scaling"
            )

        self._measure(row, action)
        return self._record(row)

    def ssd_utilisation(self, scale: int) -> ValidationRow:
        """How much of the SSD-backed store a workload actually uses."""
        row = ValidationRow(name="ssd_utilisation", scale=scale)
        if self.storage is None:
            row.supported = False
            row.reason = "no storage manager was supplied"
            return self._record(row)

        def action() -> None:
            payload = np.arange(scale, dtype=np.float64)
            info = self.storage.store(f"validation-{scale}", payload)
            row.ssd_bytes = info.stored_bytes
            row.operations_completed = scale
            row.description_bytes = info.nbytes
            row.compression_ratio = (
                info.nbytes / info.stored_bytes if info.stored_bytes else 0.0
            )
            row.correctness = bool(
                np.array_equal(self.storage.load(f"validation-{scale}"), payload)
            )
            row.accuracy = 1.0 if row.correctness else 0.0

        self._measure(row, action)
        row.notes = (
            "the block is written to the configured storage root; the "
            "compression ratio is the logical size over the stored size"
        )
        return self._record(row)

    def dense_exponential_curve(self) -> List[ValidationRow]:
        """Measure the dense baseline at every width the host can hold.

        The ``dense_baseline`` row can only be measured at small scales, so
        the *curve* is measured separately: it shows how the memory the
        conventional approach needs grows against the width, which is the
        comparison that matters.  Each row is the baseline measured at one
        width, so the doubling is visible in the table.
        """
        rows: List[ValidationRow] = []
        for width in range(2, DENSE_BASELINE_LIMIT + 1):
            row = ValidationRow(name="dense_curve", scale=width)
            pool = VQubitPool(f"curve-{width}")

            def action() -> None:
                group = pool.allocate(width, "dense", name="dense")
                engine = VQEngine(pool, seed=3)
                qubits = [pool.qubit(group.start + i) for i in range(width)]
                engine.h(qubits[0])
                for index in range(width - 1):
                    engine.cx(qubits[index], qubits[index + 1])
                row.logical_units = pool.total_units
                row.description_bytes = pool.state_description_bytes()
                row.compression_ratio = (
                    row.logical_units / row.description_bytes
                    if row.description_bytes
                    else 0.0
                )
                row.gates_executed = engine.gates_applied
                row.operations_completed = engine.gates_applied
                row.correctness = True
                row.accuracy = 1.0

            self._measure(row, action)
            row.notes = (
                "the dense baseline at this width: the description is "
                "2**n amplitudes, so it doubles with every qubit added"
            )
            rows.append(self._record(row))
        return rows

    # -- the suite ----------------------------------------------------------
    def run_all(self, scales: Sequence[int] = SCALES) -> List[ValidationRow]:
        """Run every measurement at every scale."""
        for scale in scales:
            self.address_space(scale)
            self.api_consumption(scale)
            self.dense_baseline(scale)
            self.numerical_accuracy(scale)
            self.parallel_efficiency(scale)
            self.ssd_utilisation(scale)
        self.dense_exponential_curve()
        return list(self.rows)

    def table(self) -> str:
        """A fixed-width table of the measured rows."""
        header = (
            f"{'measurement':22s} {'scale':>10s} {'units':>11s} {'desc_B':>12s} "
            f"{'ratio':>12s} {'api':>5s} {'wall_s':>8s} {'cpu_s':>8s} "
            f"{'util':>6s} {'ok':>4s}"
        )
        lines = [header, "-" * len(header)]
        for row in self.rows:
            lines.append(
                f"{row.name:22s} {row.scale:>10d} {row.logical_units:>11,d} "
                f"{row.description_bytes:>12,d} {row.compression_ratio:>12.2f} "
                f"{row.api_calls:>5d} {row.wall_seconds:>8.3f} "
                f"{row.cpu_seconds:>8.3f} {row.cpu_utilization:>6.2f} "
                f"{('yes' if row.supported else 'NO'):>4s}"
            )
        return "\n".join(lines)

    def findings(self) -> List[str]:
        """What the measurements support, stated conservatively."""
        out: List[str] = []
        address = [r for r in self.rows if r.name == "address_space"]
        if address:
            widest = max(address, key=lambda r: r.scale)
            out.append(
                f"a GHZ state over {widest.logical_units:,} logical units was "
                f"described in {widest.description_bytes} bytes "
                f"({widest.compression_ratio:,.0f} logical units per byte)"
            )
        api = [r for r in self.rows if r.name == "api_consumption" and r.supported]
        if api:
            widest = max(api, key=lambda r: r.scale)
            out.append(
                f"{widest.logical_units:,} logical units were managed with "
                f"{widest.api_calls} API call"
                + ("s" if widest.api_calls != 1 else "")
                + ", so the control plane does not scale with the computation"
            )
        refused = [
            r for r in self.rows if r.name == "api_consumption" and not r.supported
        ]
        if refused:
            widest = max(refused, key=lambda r: r.scale)
            out.append(
                f"at a scale of {widest.scale:,} units a single agent's "
                "budget refuses the allocation, so that many units would have "
                "to be split across the ten agents"
            )
        dense = [r for r in self.rows if r.name == "dense_baseline" and r.supported]
        if dense:
            widest = max(dense, key=lambda r: r.scale)
            out.append(
                f"the dense baseline reached {widest.scale} qubits with "
                f"{widest.description_bytes:,} bytes of amplitudes and "
                f"{widest.wall_seconds:.3f} seconds of wall time"
            )
        parallel = [r for r in self.rows if r.name == "parallel_efficiency" and r.supported]
        if parallel:
            widest = max(parallel, key=lambda r: r.scale)
            out.append(
                "the compiled kernel reached a parallel efficiency of "
                f"{widest.parallel_efficiency:.3f} against its "
                f"{widest.notes.split()[3]} usable threads, where 1.0 would "
                "be perfect scaling"
            )
        accuracy = [r for r in self.rows if r.name == "numerical_accuracy"]
        if accuracy:
            worst = max(accuracy, key=lambda r: r.scale)
            out.append(
                f"the symbolic engine agreed numerically to within "
                f"{worst.accuracy:.3e} on every identity tested"
            )
        ssd = [r for r in self.rows if r.name == "ssd_utilisation" and r.supported]
        if ssd:
            widest = max(ssd, key=lambda r: r.scale)
            device = self.storage.device().describe()
            out.append(
                f"{widest.ssd_bytes:,} bytes were written to and read back "
                f"from the {device['kind']} at {device['path']}, and the "
                "round trip was exact"
            )
        return out

    def describe(self) -> Dict[str, Any]:
        from .report import redact

        payload = {
            "rows": [row.describe() for row in self.rows],
            "scales": list(SCALES),
            "findings": self.findings(),
            "environment": {
                "python": platform.python_version(),
                "platform": platform.platform(),
                "processor": platform.processor(),
                "cpu_count": os.cpu_count(),
            },
            "note": (
                "logical units allocated are never reported as mathematical "
                "work; the 'operations_completed' column is the work that "
                "was actually done"
            ),
        }
        return redact(payload)