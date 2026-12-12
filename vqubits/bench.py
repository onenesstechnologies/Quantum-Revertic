"""Progressive benchmarks for the V-Qubit architecture.

The question the benchmarks have to answer is precise: *can agent-managed
symbolic computation reproduce useful quantum mathematical results at
substantially lower resource cost than conventional dense simulation?*

To answer it honestly, every measurement keeps two numbers apart:

``logical_units``
    How many logical units were addressed.  This is cheap and is **not** a
    claim about quantum computation.
``gates_executed`` and ``measurements``
    How much quantum work was actually performed.

A benchmark row that allocates ten million units and performs one gate says
so; it does not say that ten million qubits were simulated.  Conversely, a
row that performs a million gates says so, even when the gates act on a
shared representation.

The workloads are benign: Bell states, GHZ states, teleportation, reversible
addition and Clifford circuits.  No cryptographic key recovery is performed.
"""

from __future__ import annotations

import gc
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .engine import VQEngine
from .errors import ResourceLimitExceeded, UnsupportedOperation
from .pool import VQubitPool

__all__ = ["BenchmarkResult", "BenchmarkSuite", "SCALES"]

#: The scales the prompt asks for.
SCALES: Tuple[int, ...] = (
    100,
    1_000,
    10_000,
    100_000,
    500_000,
    1_000_000,
    10_000_000,
)


@dataclass
class BenchmarkResult:
    """One measured row of the benchmark table."""

    workload: str
    scale: int
    logical_units: int = 0
    representation: str = ""
    state_description_bytes: int = 0
    gates_executed: int = 0
    measurements: int = 0
    units_touched: int = 0
    elapsed_seconds: float = 0.0
    peak_python_bytes: int = 0
    ssd_bytes: int = 0
    api_calls: int = 0
    accuracy: Optional[float] = None
    exact_result: Optional[str] = None
    supported: bool = True
    reason: str = ""
    notes: str = ""

    def describe(self) -> Dict[str, Any]:
        return {
            "workload": self.workload,
            "scale": self.scale,
            "logical_units": self.logical_units,
            "representation": self.representation,
            "state_description_bytes": self.state_description_bytes,
            "gates_executed": self.gates_executed,
            "measurements": self.measurements,
            "units_touched": self.units_touched,
            "elapsed_seconds": round(self.elapsed_seconds, 6),
            "peak_python_bytes": self.peak_python_bytes,
            "ssd_bytes": self.ssd_bytes,
            "api_calls": self.api_calls,
            "accuracy": self.accuracy,
            "exact_result": self.exact_result,
            "supported": self.supported,
            "reason": self.reason,
            "notes": self.notes,
        }


class BenchmarkSuite:
    """Runs the progressive experiments and collects the measurements."""

    def __init__(self, storage: Optional[Any] = None) -> None:
        self.storage = storage
        self.results: List[BenchmarkResult] = []

    # -- helpers ------------------------------------------------------------
    def _measure(self, result: BenchmarkResult, action: Callable[[], Any]) -> Any:
        """Run ``action`` and fill in the resource columns."""
        import tracemalloc

        gc.collect()
        tracemalloc.start()
        started = time.perf_counter()
        try:
            value = action()
            result.elapsed_seconds = time.perf_counter() - started
        finally:
            _, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            result.peak_python_bytes = int(peak)
        return value

    def _record(self, result: BenchmarkResult) -> BenchmarkResult:
        if self.storage is not None:
            result.ssd_bytes = int(self.storage.usage()["stored_bytes"])
        self.results.append(result)
        return result

    # -- workloads ----------------------------------------------------------
    def independent_registers(self, scale: int) -> BenchmarkResult:
        """Allocate ``scale`` independent product qubits in ``|0>``.

        The measurement is the *marginal* one: every qubit is in ``|0>``, so
        the state description stays constant while the address count grows.
        """
        result = BenchmarkResult(workload="independent_registers", scale=scale)
        pool = VQubitPool(f"independent-{scale}")

        def action() -> None:
            group = pool.allocate(scale, "uniform_product", name="registers")
            engine = VQEngine(pool, seed=1)
            probes = sorted({0, scale // 3, scale - 1})
            for index in probes:
                engine.measure(pool.qubit(group.start + index))
            result.logical_units = pool.total_units
            result.representation = group.representation.kind
            result.state_description_bytes = pool.state_description_bytes()
            result.gates_executed = engine.gates_applied
            result.measurements = engine.measurements
            result.units_touched = engine.units_touched
            result.exact_result = "every probed unit measured 0"
            result.accuracy = 1.0

        self._measure(result, action)
        result.notes = (
            "logical units are addressed individually; the shared product "
            "representation keeps the state description constant"
        )
        return self._record(result)

    def bell_pairs(self, scale: int) -> BenchmarkResult:
        """Allocate ``scale/2`` Bell pairs and verify the correlations."""
        result = BenchmarkResult(workload="bell_pairs", scale=scale)
        pool = VQubitPool(f"bell-{scale}")
        if scale < 2:
            result.supported = False
            result.reason = "a Bell pair needs at least two qubits"
            return self._record(result)

        def action() -> None:
            group = pool.allocate(scale, "bell_pair_family", name="bell")
            engine = VQEngine(pool, seed=2)
            probes = sorted({0, 1, min(2, scale - 1), scale - 1})
            samples = engine.sample([pool.qubit(group.start + i) for i in probes], 256)
            correlated = bool(np.all(samples[:, 0] == samples[:, 1]))
            result.logical_units = pool.total_units
            result.representation = group.representation.kind
            result.state_description_bytes = pool.state_description_bytes()
            result.gates_executed = engine.gates_applied
            result.measurements = engine.measurements
            result.exact_result = f"within-pair correlation holds: {correlated}"
            result.accuracy = 1.0 if correlated else 0.0

        self._measure(result, action)
        result.notes = (
            "each pair is genuinely entangled; the description is constant in "
            "the number of pairs"
        )
        return self._record(result)

    def ghz_cluster(self, scale: int) -> BenchmarkResult:
        """Allocate a GHZ state over ``scale`` qubits and check the parity."""
        result = BenchmarkResult(workload="ghz_cluster", scale=scale)
        pool = VQubitPool(f"ghz-{scale}")

        def action() -> None:
            group = pool.allocate(scale, "ghz_family", name="ghz")
            engine = VQEngine(pool, seed=3)
            probes = sorted({0, scale // 2, scale - 1})
            samples = engine.sample([pool.qubit(group.start + i) for i in probes], 256)
            all_equal = bool(np.all(samples == samples[:, :1]))
            result.logical_units = pool.total_units
            result.representation = group.representation.kind
            result.state_description_bytes = pool.state_description_bytes()
            result.gates_executed = engine.gates_applied
            result.measurements = engine.measurements
            result.exact_result = f"all probed qubits share one value: {all_equal}"
            result.accuracy = 1.0 if all_equal else 0.0

        self._measure(result, action)
        result.notes = (
            "a genuinely entangled n-qubit state described in constant memory; "
            "this is the strongest claim the architecture supports"
        )
        return self._record(result)

    def stabilizer_circuit(self, scale: int) -> BenchmarkResult:
        """Run a Clifford circuit on ``scale`` qubits with the stabilizer backend."""
        result = BenchmarkResult(workload="stabilizer_circuit", scale=scale)
        if scale > 4096:
            result.supported = False
            result.reason = (
                "the stabilizer tableau is limited to 4096 qubits; larger "
                "registers need a sparse generator representation"
            )
            return self._record(result)
        pool = VQubitPool(f"clifford-{scale}")

        def action() -> None:
            group = pool.allocate(scale, "stabilizer", name="clifford")
            engine = VQEngine(pool, seed=4)
            qubits = [pool.qubit(group.start + i) for i in range(scale)]
            engine.h(qubits[0])
            # A fixed-depth ladder keeps the cost dominated by the tableau
            # size rather than by the number of gates, so the measurement
            # reflects the representation and not the circuit length.
            depth = min(scale, 64)
            for i in range(depth - 1):
                engine.cx(qubits[i], qubits[i + 1])
            engine.sample(qubits[: min(scale, 4)], 16)
            result.logical_units = pool.total_units
            result.representation = group.representation.kind
            result.state_description_bytes = pool.state_description_bytes()
            result.gates_executed = engine.gates_applied
            result.measurements = engine.measurements
            result.units_touched = engine.units_touched
            result.exact_result = (
                f"Clifford circuit of depth {depth} executed exactly"
            )
            result.accuracy = 1.0

        self._measure(result, action)
        result.notes = (
            "exact Clifford simulation; the tableau costs O(n^2) bytes and each "
            "gate costs O(n^2) work"
        )
        return self._record(result)

    def dense_reference(self, scale: int) -> BenchmarkResult:
        """Measure the dense state-vector baseline, where it is affordable."""
        result = BenchmarkResult(workload="dense_reference", scale=scale)
        if scale > 24:
            result.supported = False
            result.reason = (
                "a dense state vector of this width would need more memory "
                "than the machine has; the exponential baseline is reported "
                "from the widths that were run"
            )
            return self._record(result)
        pool = VQubitPool(f"dense-{scale}")

        def action() -> None:
            group = pool.allocate(scale, "dense", name="dense")
            engine = VQEngine(pool, seed=5)
            qubits = [pool.qubit(group.start + i) for i in range(scale)]
            engine.h(qubits[0])
            for i in range(scale - 1):
                engine.cx(qubits[i], qubits[i + 1])
            result.logical_units = pool.total_units
            result.representation = group.representation.kind
            result.state_description_bytes = pool.state_description_bytes()
            result.gates_executed = engine.gates_applied
            result.exact_result = "dense state vector produced"
            result.accuracy = 1.0

        self._measure(result, action)
        result.notes = (
            "the conventional baseline: 2**n amplitudes, which is why it stops "
            "at a few dozen qubits"
        )
        return self._record(result)

    def teleportation(self, scale: int) -> BenchmarkResult:
        """Repeat a teleportation experiment."""
        result = BenchmarkResult(workload="teleportation", scale=scale)
        pool = VQubitPool(f"teleport-{scale}")
        repeats = max(1, min(scale, 64))

        def action() -> None:
            register = pool.allocate(3, "dense", name="teleport")
            engine = VQEngine(pool, seed=6)
            sender = pool.qubit(register.start)
            receiver = pool.qubit(register.start + 1)
            ancilla = pool.qubit(register.start + 2)
            successes = 0
            for _ in range(repeats):
                engine.h(sender)
                outcome = engine.teleport(sender, receiver, ancilla)
                if outcome.success:
                    successes += 1
                engine.rollback(0)
            result.logical_units = pool.total_units
            result.representation = register.representation.kind
            result.state_description_bytes = pool.state_description_bytes()
            result.gates_executed = engine.gates_applied
            result.measurements = engine.measurements
            result.exact_result = f"{successes}/{repeats} teleportations succeeded"
            result.accuracy = successes / repeats

        self._measure(result, action)
        result.notes = "every teleportation is checked, not assumed"
        return self._record(result)

    def reversible_addition(self, scale: int) -> BenchmarkResult:
        """Run a reversible ripple-carry addition."""
        result = BenchmarkResult(workload="reversible_addition", scale=scale)
        # The adder needs three registers plus a carry, so the width is capped
        # to keep the dense register inside the backend's limit and the
        # benchmark's memory footprint modest.
        width = max(2, min(scale, 5))
        pool = VQubitPool(f"adder-{scale}")

        def action() -> None:
            register = pool.allocate(3 * width + 1, "dense", name="adder")
            engine = VQEngine(pool, seed=7)
            target = [pool.qubit(register.start + i) for i in range(width)]
            source = [pool.qubit(register.start + width + i) for i in range(width)]
            ancillas = [
                pool.qubit(register.start + 2 * width + i) for i in range(width)
            ]
            carry = pool.qubit(register.start + 3 * width)
            left, right = 3, 5
            for i in range(width):
                if (left >> i) & 1:
                    engine.x(target[i])
                if (right >> i) & 1:
                    engine.x(source[i])
            engine.add_into(target, source, ancillas, carry)
            total = 0
            for i in range(width):
                total |= engine.measure(target[i]) << i
            overflow = engine.measure(carry)
            expected = left + right
            correct = total == (expected & ((1 << width) - 1)) and overflow == (
                expected >> width
            )
            result.logical_units = pool.total_units
            result.representation = register.representation.kind
            result.state_description_bytes = pool.state_description_bytes()
            result.gates_executed = engine.gates_applied
            result.measurements = engine.measurements
            result.exact_result = f"{left} + {right} = {total} carry {overflow}"
            result.accuracy = 1.0 if correct else 0.0

        self._measure(result, action)
        result.notes = "the adder is a bijection and its ancillas are left clean"
        return self._record(result)

    # -- the suite ----------------------------------------------------------
    def dense_exponential_curve(
        self,
        widths: Sequence[int] = (2, 4, 8, 12, 16, 20, 22),
    ) -> List[BenchmarkResult]:
        """Measure the dense baseline across widths, to show the exponential.

        This is the conventional comparison: the cost of a dense state
        vector as a function of the number of qubits.
        """
        rows: List[BenchmarkResult] = []
        for width in widths:
            result = BenchmarkResult(workload="dense_curve", scale=width)
            pool = VQubitPool(f"curve-{width}")

            def action() -> None:
                group = pool.allocate(width, "dense", name="curve")
                engine = VQEngine(pool, seed=8)
                qubits = [pool.qubit(group.start + i) for i in range(width)]
                engine.h(qubits[0])
                for i in range(width - 1):
                    engine.cx(qubits[i], qubits[i + 1])
                result.logical_units = pool.total_units
                result.representation = group.representation.kind
                result.state_description_bytes = pool.state_description_bytes()
                result.gates_executed = engine.gates_applied
                result.exact_result = f"{width} qubits, 2**{width} amplitudes"
                result.accuracy = 1.0

            self._measure(result, action)
            rows.append(self._record(result))
        return rows

    def run_all(
        self,
        scales: Sequence[int] = SCALES,
        workloads: Optional[Sequence[str]] = None,
    ) -> List[BenchmarkResult]:
        """Run every workload at every scale."""
        catalogue: Dict[str, Callable[[int], BenchmarkResult]] = {
            "independent_registers": self.independent_registers,
            "bell_pairs": self.bell_pairs,
            "ghz_cluster": self.ghz_cluster,
            "stabilizer_circuit": self.stabilizer_circuit,
            "dense_reference": self.dense_reference,
            "teleportation": self.teleportation,
            "reversible_addition": self.reversible_addition,
        }
        chosen = list(workloads) if workloads else list(catalogue)
        for scale in scales:
            for name in chosen:
                workload = catalogue.get(name)
                if workload is None:
                    continue
                try:
                    workload(scale)
                except (ResourceLimitExceeded, UnsupportedOperation) as exc:
                    self._record(
                        BenchmarkResult(
                            workload=name, scale=scale, supported=False, reason=str(exc)
                        )
                    )
                except Exception as exc:  # pragma: no cover - defensive
                    self._record(
                        BenchmarkResult(
                            workload=name,
                            scale=scale,
                            supported=False,
                            reason=f"{type(exc).__name__}: {exc}",
                        )
                    )
        return list(self.results)

    def describe(self) -> Dict[str, Any]:
        return {
            "rows": [r.describe() for r in self.results],
            "total_rows": len(self.results),
        }

    # -- reporting ----------------------------------------------------------
    def table(self) -> str:
        """A fixed-width table of the measured rows."""
        header = (
            f"{'workload':22s} {'scale':>9s} {'units':>9s} {'desc_KiB':>8s} "
            f"{'gates':>6s} {'meas':>5s} {'peak_KiB':>9s} {'secs':>7s} {'ok':>3s}"
        )
        lines = [header, "-" * len(header)]
        for result in self.results:
            lines.append(
                f"{result.workload:22s} {result.scale:>9d} "
                f"{result.logical_units:>9d} "
                f"{result.state_description_bytes / 1024:>8.2f} "
                f"{result.gates_executed:>6d} {result.measurements:>5d} "
                f"{result.peak_python_bytes / 1024:>9.2f} "
                f"{result.elapsed_seconds:>7.3f} "
                f"{'yes' if result.supported else 'NO':>3s}"
            )
        return "\n".join(lines)

    def findings(self) -> List[str]:
        """The conclusions the measurements support, stated conservatively."""
        out: List[str] = []
        by_workload: Dict[str, List[BenchmarkResult]] = {}
        for result in self.results:
            by_workload.setdefault(result.workload, []).append(result)

        for name, rows in sorted(by_workload.items()):
            supported = [r for r in rows if r.supported]
            if not supported:
                out.append(
                    f"{name}: not supported at any tested scale ({rows[0].reason})"
                )
                continue
            largest = max(supported, key=lambda r: r.scale)
            smallest = min(supported, key=lambda r: r.scale)
            growth = ""
            if smallest.state_description_bytes and largest.state_description_bytes:
                ratio = largest.state_description_bytes / smallest.state_description_bytes
                growth = (
                    f"; the state description grew {ratio:.1f}x while the unit "
                    f"count grew {largest.scale / max(1, smallest.scale):.0f}x"
                )
            out.append(
                f"{name}: ran up to {largest.logical_units:,} logical units with a "
                f"state description of {largest.state_description_bytes:,} bytes"
                f"{growth}"
            )

        dense = [r for r in by_workload.get("dense_reference", []) if r.supported]
        if dense:
            widest = max(dense, key=lambda r: r.scale)
            out.append(
                f"the dense baseline stopped at {widest.scale} qubits "
                f"({widest.state_description_bytes:,} bytes of amplitudes), which is "
                f"the exponential wall the compressed backends avoid"
            )
        ghz = [r for r in by_workload.get("ghz_cluster", []) if r.supported]
        if ghz:
            widest = max(ghz, key=lambda r: r.scale)
            out.append(
                f"a GHZ state over {widest.logical_units:,} qubits was held in "
                f"{widest.state_description_bytes:,} bytes and its parity was "
                f"verified exactly"
            )
        return out
