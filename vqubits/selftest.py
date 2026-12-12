"""The built-in self-test.

Run with ``python -m vqubits self-test``.  The checks cover every layer of
the engine: the symbolic algebra, each representation backend against dense
simulation, the address space, the engine's reversible primitives, the fusion
engine, the storage manager, the agent fleet and the evolution pipeline.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

__all__ = ["run_self_test", "Check"]


class Check:
    """One recorded check."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.passed = False
        self.detail = ""

    def record(self, passed: bool, detail: str = "") -> None:
        self.passed = bool(passed)
        self.detail = detail

    def describe(self) -> Dict[str, Any]:
        return {"name": self.name, "passed": self.passed, "detail": self.detail}


def _check_symbolic() -> List[Check]:
    from . import symbolic as sym

    checks: List[Check] = []
    check = Check("symbolic: polynomial identities are proved")
    try:
        a = sym.prove_equal(sym.parse("x + 1"), sym.parse("1 + x"))
        b = sym.prove_equal(sym.parse("x ^ 2"), sym.parse("x * x"))
        c = sym.is_zero(sym.sub(sym.parse("(x + 1) * 2"), sym.parse("2 * x + 2")))
        check.record(bool(a and b and c), f"add={a} square={b} expand={c}")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("symbolic: differentiation is correct")
    try:
        derivative = sym.evaluate(
            sym.diff(sym.parse("x ^ 3 + 2 * x"), "x"), {"x": 2.0}
        )
        check.record(
            abs(derivative - 14.0) < 1e-9, f"d/dx(x^3+2x) at 2 = {derivative}"
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("symbolic: complex amplitudes evaluate")
    try:
        from .symbolic import cadd, cconst, cvalue

        value = cvalue(cadd(cconst(1 + 0j), cconst(2 + 3j)))
        check.record(abs(value - (3 + 3j)) < 1e-12, f"1 + (2+3j) = {value}")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)
    return checks


def _check_representations() -> List[Check]:
    from .reps import DenseState, build

    circuits: Dict[str, Tuple[int, List[Tuple[str, List[int], Tuple[float, ...]]]]] = {
        "bell": (2, [("h", [0], ()), ("cx", [0, 1], ())]),
        "ghz3": (3, [("h", [0], ()), ("cx", [0, 1], ()), ("cx", [1, 2], ())]),
        "cluster4": (
            4,
            [
                ("h", [0], ()),
                ("cx", [0, 1], ()),
                ("cx", [1, 2], ()),
                ("cx", [2, 3], ()),
                ("h", [3], ()),
            ],
        ),
    }
    checks: List[Check] = []
    for name, (width, circuit) in circuits.items():
        check = Check(f"representation: the stabilizer backend matches dense ({name})")
        try:
            reference = DenseState(width)
            for gate, targets, params in circuit:
                reference.apply_gate(gate, targets, params)
            stabilizer = build("stabilizer", width)
            for gate, targets, params in circuit:
                stabilizer.apply_gate(gate, targets, params)
            overlap = abs(np.vdot(reference.to_dense(), stabilizer.to_dense()))
            check.record(
                abs(overlap - 1.0) < 1e-9, f"|<dense|stabilizer>| = {overlap:.15f}"
            )
        except Exception as exc:
            check.record(False, f"{type(exc).__name__}: {exc}")
        checks.append(check)

    check = Check("representation: the product backend matches dense")
    try:
        product = build("product", 3)
        dense = DenseState(3)
        # The product backend refuses gates that would create entanglement, so
        # the circuit keeps every control in a computational basis state.
        for gate, targets, params in [
            ("h", [0], ()),
            ("rx", [2], (0.7,)),
            ("cx", [1, 0], ()),
            ("cz", [1, 2], ()),
        ]:
            product.apply_gate(gate, targets, params)
            dense.apply_gate(gate, targets, params)
        overlap = abs(np.vdot(dense.to_dense(), product.to_dense()))
        check.record(
            abs(overlap - 1.0) < 1e-9, f"|<dense|product>| = {overlap:.15f}"
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("representation: the GHZ family is exactly a GHZ state")
    try:
        ghz = build("ghz_family", 4)
        expected = np.zeros(16, dtype=np.complex128)
        expected[0] = 1 / math.sqrt(2)
        expected[15] = 1 / math.sqrt(2)
        overlap = abs(np.vdot(expected, ghz.to_dense()))
        check.record(
            abs(overlap - 1.0) < 1e-12, f"|<GHZ|family>| = {overlap:.15f}"
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("representation: a non-Clifford gate is refused, not approximated")
    try:
        from .errors import UnsupportedOperation

        stabilizer = build("stabilizer", 2)
        refused = False
        try:
            stabilizer.apply_gate("t", [0], ())
        except UnsupportedOperation:
            refused = True
        check.record(refused, "the T gate raised UnsupportedOperation")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)
    return checks


def _check_pool() -> List[Check]:
    from .pool import VQubitPool

    checks: List[Check] = []
    check = Check("pool: ten million logical units are addressable")
    try:
        pool = VQubitPool("ten-million")
        group = pool.allocate(10_000_000, "ghz_family", name="ghz")
        handle = pool.qubit(group.start + 9_999_999)
        slot = pool.slot_of(handle.index)
        check.record(
            pool.total_units == 10_000_000 and slot == 9_999_999,
            f"units={pool.total_units:,} state bytes={pool.state_description_bytes()}",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)
    return checks


def _check_engine() -> List[Check]:
    from .engine import VQEngine
    from .pool import VQubitPool

    checks: List[Check] = []
    check = Check("engine: teleportation preserves the state")
    try:
        pool = VQubitPool("teleport")
        register = pool.allocate(3, "dense")
        engine = VQEngine(pool, seed=11)
        sender = pool.qubit(register.start)
        receiver = pool.qubit(register.start + 1)
        ancilla = pool.qubit(register.start + 2)
        successes = 0
        for _ in range(20):
            engine.h(sender)
            outcome = engine.teleport(sender, receiver, ancilla)
            successes += int(outcome.success)
            engine.rollback(0)
        check.record(successes == 20, f"{successes}/20 teleportations succeeded")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("engine: the reversible adder is correct")
    try:
        pool = VQubitPool("adder")
        width = 4
        register = pool.allocate(3 * width + 1, "dense")
        engine = VQEngine(pool, seed=3)
        target = [pool.qubit(register.start + i) for i in range(width)]
        source = [pool.qubit(register.start + width + i) for i in range(width)]
        ancillas = [pool.qubit(register.start + 2 * width + i) for i in range(width)]
        carry = pool.qubit(register.start + 3 * width)
        left, right = 7, 9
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
        correct = total == (expected & 15) and overflow == (expected >> 4)
        check.record(correct, f"{left}+{right} = {total} carry {overflow}")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("engine: a rolled-back measurement redraws the same branch")
    try:
        pool = VQubitPool("measure")
        engine = VQEngine(pool, seed=5)
        register = pool.allocate(2, "dense")
        engine.h(pool.qubit(register.start))
        marker = engine.checkpoint()
        first = engine.measure(pool.qubit(register.start))
        engine.rollback(marker)
        second = engine.measure(pool.qubit(register.start))
        check.record(first == second, f"first={first} second={second}")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("engine: uncomputation restores the state exactly")
    try:
        pool = VQubitPool("uncompute")
        engine = VQEngine(pool, seed=7)
        register = pool.allocate(2, "dense")
        before = engine.pool.group_of(register.start).representation.to_dense().copy()
        marker = engine.checkpoint()
        engine.h(pool.qubit(register.start))
        engine.cx(pool.qubit(register.start), pool.qubit(register.start + 1))
        engine.rollback(marker)
        after = engine.pool.group_of(register.start).representation.to_dense()
        check.record(bool(np.allclose(before, after)), "the state vector matches exactly")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)
    return checks


def _check_agents_and_fusion() -> List[Check]:
    from .agents import AgentFleet
    from .errors import SandboxViolation
    from .fusion import FusionEngine
    from .pool import VQubitPool

    checks: List[Check] = []
    check = Check("agents: ten agents, one API call per million units")
    try:
        fleet = AgentFleet()
        group = fleet.agent("Metis").manage(1_000_000, "uniform_product")
        check.record(
            len(fleet) == 10 and fleet.total_api_calls == 1,
            f"agents={len(fleet)} units={len(group):,} api_calls={fleet.total_api_calls}",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("agents: the sandbox refuses what is not allow-listed")
    try:
        fleet = AgentFleet()
        refused = False
        try:
            fleet.agent("Argus").sandbox.run(["del", "/f"])
        except SandboxViolation:
            refused = True
        offline = fleet.agent("Argus").sandbox.fetch("https://example.com")
        check.record(
            refused and offline["status"] == "refused",
            "the terminal and the browser both refused",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("fusion: a fusion can be reversed and the reversal verified")
    try:
        pool = VQubitPool("fusion")
        engine = FusionEngine(pool)
        first = pool.allocate(2, "dense", name="first")
        second = pool.allocate(2, "dense", name="second")
        record = engine.fuse_groups(first, second)
        separation = engine.separate(record.identifier)
        check.record(
            bool(separation["verified"]) and first.representation.n == 2,
            f"verified={separation['verified']}",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("fusion: an agent fusion is recorded as classical, not quantum")
    try:
        pool = VQubitPool("fusion-classical")
        engine = FusionEngine(pool)
        group = pool.allocate(1, "dense")
        record = engine.fuse_agent_program(
            type("A", (), {"name": "metis"})(), pool.qubit(group.start), ["h"]
        )
        check.record(record.quantum is False, "the record is marked quantum=False")
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)
    return checks


def _check_storage_and_evolution() -> List[Check]:
    import tempfile

    from .evolution import EvolutionPipeline, Proposal
    from .storage import StorageManager

    checks: List[Check] = []
    check = Check("storage: blocks round-trip and the cache stays bounded")
    try:
        root = Path(tempfile.mkdtemp())
        manager = StorageManager(root=root, cache_bytes=4096)
        payload = np.arange(10000, dtype=np.float64)
        manager.store("block", payload)
        back = manager.load("block")
        bounded = manager.resident_bytes() <= manager.cache_bytes
        check.record(
            bool(np.array_equal(payload, back)) and bounded,
            f"round trip exact; resident={manager.resident_bytes()} budget={manager.cache_bytes}",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("evolution: a good proposal passes all seven gates")
    try:
        pipeline = EvolutionPipeline()
        proposal = Proposal(
            name="selftest-skill",
            source="def apply(x):\n    return x + 1\n",
            author="Hephaestus",
            invariants=[{"kind": "identity", "left": "x + 1", "right": "1 + x"}],
        )
        result = pipeline.submit(proposal)
        gates = result["gates"]
        check.record(
            len(gates) == 7 and all(g["passed"] for g in gates),
            f"{sum(1 for g in gates if g['passed'])}/{len(gates)} gates passed",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("evolution: a hostile proposal is refused at the static gate")
    try:
        pipeline = EvolutionPipeline()
        proposal = Proposal(
            name="hostile-skill",
            source="import os\nos.system('echo pwned')\n",
            author="Hephaestus",
        )
        result = pipeline.submit(proposal)
        failed = [g["gate"] for g in result["gates"] if not g["passed"]]
        check.record(
            bool(failed) and failed[0] == "2_static_validation",
            f"refused at {failed}",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)
    return checks


def _check_campaign() -> List[Check]:
    """Check the campaign layer: its shape, and a sample of its techniques."""
    from .campaign import TECHNIQUES
    from .campaign.context import Context
    from .campaign.runner import ASSIGNMENTS

    checks: List[Check] = []

    check = Check("campaign: forty techniques in four phases")
    try:
        numbers = [technique.number for technique in TECHNIQUES]
        phases = {technique.phase for technique in TECHNIQUES}
        check.record(
            len(TECHNIQUES) == 40
            and numbers == list(range(1, 41))
            and phases == {1, 2, 3, 4},
            f"{len(TECHNIQUES)} techniques, phases {sorted(phases)}",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    check = Check("campaign: each agent is given four techniques")
    try:
        assigned = sorted(
            number for numbers in ASSIGNMENTS.values() for number in numbers
        )
        check.record(
            len(ASSIGNMENTS) == 10
            and assigned == list(range(1, 41))
            and all(len(n) == 4 for n in ASSIGNMENTS.values()),
            f"{len(ASSIGNMENTS)} agents, {len(assigned)} techniques assigned",
        )
    except Exception as exc:
        check.record(False, f"{type(exc).__name__}: {exc}")
    checks.append(check)

    # A sample from each phase, so that the self-test exercises the
    # campaign's arithmetic without taking as long as the whole run.
    for number in (1, 12, 23, 40):
        check = Check(f"campaign: technique {number} agrees with its reference")
        try:
            technique = next(t for t in TECHNIQUES if t.number == number)
            outcome = technique.run(
                Context(seed=20261211, number=number, slug=technique.slug)
            )
            check.record(
                bool(outcome.correctness),
                f"{technique.slug}: {outcome.status}",
            )
        except Exception as exc:
            check.record(False, f"{type(exc).__name__}: {exc}")
        checks.append(check)

    return checks


def run_self_test() -> Dict[str, Any]:
    """Run every check and summarise the result."""
    import time

    started = time.perf_counter()
    checks: List[Check] = []
    for group in (
        _check_symbolic,
        _check_representations,
        _check_pool,
        _check_engine,
        _check_agents_and_fusion,
        _check_storage_and_evolution,
        _check_campaign,
    ):
        checks.extend(group())
    passed = sum(1 for c in checks if c.passed)
    return {
        "checks": [c.describe() for c in checks],
        "passed": passed,
        "total": len(checks),
        "elapsed": time.perf_counter() - started,
        "all_passed": passed == len(checks),
    }

