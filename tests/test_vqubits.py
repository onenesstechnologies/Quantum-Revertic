"""The automated test suite for the V-Qubit engine.

Run with ``python -m pytest tests -q`` from the project directory.
"""

from __future__ import annotations

import io
import json
import math

import numpy as np
import pytest

from vqubits import symbolic as sym
from vqubits.agents import ROLES, AgentFleet, Sandbox
from vqubits.bench import BenchmarkSuite
from vqubits.engine import VQEngine
from vqubits.errors import (
    FusionError,
    RepresentationMismatch,
    SandboxViolation,
    UnsupportedOperation,
)
from vqubits.evolution import EvolutionPipeline, Proposal
from vqubits.fusion import FusionEngine
from vqubits.mcp import MCPServer, serve_stdio
from vqubits.pool import VQubitPool
from vqubits.program import Program
from vqubits.reps import DenseState, build
from vqubits.selftest import run_self_test
from vqubits.storage import StorageManager


# ---------------------------------------------------------------------------
# Symbolic mathematics
# ---------------------------------------------------------------------------


def test_polynomial_identities_are_proved():
    assert sym.prove_equal(sym.parse("x + 1"), sym.parse("1 + x"))
    assert sym.prove_equal(sym.parse("x ^ 2"), sym.parse("x * x"))
    assert sym.prove_equal(sym.parse("(x + 1) * (x - 1)"), sym.parse("x ^ 2 - 1"))


def test_distinct_expressions_are_not_proved_equal():
    assert not sym.prove_equal(sym.parse("x + 1"), sym.parse("x + 2"))


def test_differentiation():
    derivative = sym.diff(sym.parse("x ^ 3 + 2 * x"), "x")
    assert abs(sym.evaluate(derivative, {"x": 2.0}) - 14.0) < 1e-9


def test_numeric_agreement_is_measured():
    agree, error = sym.check_equal(sym.parse("sin(x)"), sym.parse("sin(x)"))
    assert agree and error < 1e-12


def test_linear_solver_is_exact():
    solution = sym.solve_linear([[2, 1], [1, 3]], [5, 10])
    assert solution is not None
    assert solution == [1, 3]


def test_complex_amplitudes():
    from vqubits.symbolic import cadd, cconst, cvalue

    value = cvalue(cadd(cconst(1 + 0j), cconst(2 + 3j)))
    assert abs(value - (3 + 3j)) < 1e-12


# ---------------------------------------------------------------------------
# Representations
# ---------------------------------------------------------------------------


CIRCUITS = {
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


@pytest.mark.parametrize("name", sorted(CIRCUITS))
def test_stabilizer_matches_dense(name):
    width, circuit = CIRCUITS[name]
    reference = DenseState(width)
    stabilizer = build("stabilizer", width)
    for gate, targets, params in circuit:
        reference.apply_gate(gate, targets, params)
        stabilizer.apply_gate(gate, targets, params)
    overlap = abs(np.vdot(reference.to_dense(), stabilizer.to_dense()))
    assert abs(overlap - 1.0) < 1e-9


def test_stabilizer_matches_cirq():
    cirq = pytest.importorskip("cirq")
    qubits = cirq.LineQubit.range(3)
    circuit = cirq.Circuit(
        cirq.H(qubits[0]),
        cirq.CNOT(qubits[0], qubits[1]),
        cirq.CNOT(qubits[1], qubits[2]),
    )
    expected = cirq.Simulator(dtype=np.complex128).simulate(circuit).final_state_vector
    state = build("stabilizer", 3)
    for gate, targets, params in [
        ("h", [0], ()),
        ("cx", [0, 1], ()),
        ("cx", [1, 2], ()),
    ]:
        state.apply_gate(gate, targets, params)
    actual = state.to_dense()
    # Cirq is big-endian; the engine is little-endian.
    overlap = abs(np.vdot(expected, actual[::-1]))
    assert abs(overlap - 1.0) < 1e-9


def test_ghz_family_is_exact():
    ghz = build("ghz_family", 4)
    expected = np.zeros(16, dtype=np.complex128)
    expected[0] = 1 / math.sqrt(2)
    expected[15] = 1 / math.sqrt(2)
    assert abs(abs(np.vdot(expected, ghz.to_dense())) - 1.0) < 1e-12


def test_bell_pair_family_is_exact():
    bell = build("bell_pair_family", 4)
    amplitudes = bell.to_dense()
    # Two pairs: the supported indices are 00|00, 11|00, 00|11 and 11|11.
    assert abs(abs(amplitudes[0]) - 0.5) < 1e-12
    assert abs(abs(amplitudes[3]) - 0.5) < 1e-12
    assert abs(abs(amplitudes[15]) - 0.5) < 1e-12
    # A pair in the 01 configuration has no amplitude.
    assert abs(amplitudes[5]) < 1e-12


def test_uniform_product_tracks_deviations():
    uniform = build("uniform_product", 100)
    uniform.apply_gate("h", [0])
    assert len(uniform.overrides) == 1
    assert uniform.memory_bytes() > 64


def test_non_clifford_gate_is_refused():
    state = build("stabilizer", 2)
    with pytest.raises(UnsupportedOperation):
        state.apply_gate("t", [0], ())


def test_entangling_gate_is_refused_by_the_product_backend():
    product = build("product", 2)
    product.apply_gate("h", [0])
    with pytest.raises(UnsupportedOperation):
        product.apply_gate("cx", [0, 1], ())


def test_dense_state_refuses_too_many_qubits():
    from vqubits.errors import ResourceLimitExceeded

    with pytest.raises(ResourceLimitExceeded):
        DenseState(40)


# ---------------------------------------------------------------------------
# The pool
# ---------------------------------------------------------------------------


def test_ten_million_units_are_addressable():
    pool = VQubitPool("big")
    group = pool.allocate(10_000_000, "ghz_family", "ghz")
    assert pool.total_units == 10_000_000
    assert pool.state_description_bytes() < 1024
    handle = pool.qubit(group.start + 9_999_999)
    assert handle.slot == 9_999_999
    assert pool.group_of(handle.index) is group


def test_pool_refuses_more_than_ten_million():
    pool = VQubitPool("big")
    pool.allocate(9_999_999, "ghz_family")
    with pytest.raises(Exception):
        pool.allocate(2, "ghz_family")


def test_handles_compare_by_identity():
    pool = VQubitPool("p")
    pool.allocate(4, "dense")
    assert pool.qubit(0) == pool.qubit(0)
    assert pool.qubit(0) != pool.qubit(1)


# ---------------------------------------------------------------------------
# The engine
# ---------------------------------------------------------------------------


def test_teleportation_succeeds():
    pool = VQubitPool("t")
    register = pool.allocate(3, "dense")
    engine = VQEngine(pool, seed=1)
    sender = pool.qubit(register.start)
    receiver = pool.qubit(register.start + 1)
    ancilla = pool.qubit(register.start + 2)
    for _ in range(10):
        engine.h(sender)
        outcome = engine.teleport(sender, receiver, ancilla)
        assert outcome.success
        engine.rollback(0)


@pytest.mark.parametrize("left,right", [(3, 5), (7, 9), (15, 1), (0, 6)])
def test_reversible_adder_is_correct(left, right):
    width = 4
    pool = VQubitPool("adder")
    register = pool.allocate(3 * width + 1, "dense")
    engine = VQEngine(pool, seed=2)
    target = [pool.qubit(register.start + i) for i in range(width)]
    source = [pool.qubit(register.start + width + i) for i in range(width)]
    ancillas = [pool.qubit(register.start + 2 * width + i) for i in range(width)]
    carry = pool.qubit(register.start + 3 * width)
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
    assert total == (expected & 15)
    assert overflow == (expected >> 4)


def test_measurement_is_reversible():
    pool = VQubitPool("m")
    engine = VQEngine(pool, seed=3)
    register = pool.allocate(2, "dense")
    engine.h(pool.qubit(register.start))
    marker = engine.checkpoint()
    first = engine.measure(pool.qubit(register.start))
    engine.rollback(marker)
    second = engine.measure(pool.qubit(register.start))
    assert first == second


def test_rollback_redraws_the_same_random_branch():
    """A random measurement must be redrawn identically after a rollback.

    The family backends draw their outcome from the engine's generator, so
    rolling back has to restore the generator's cursor as well as the state.
    """
    pool = VQubitPool("r")
    engine = VQEngine(pool, seed=9)
    group = pool.allocate(8, "ghz_family")
    qubit = pool.qubit(group.start)
    marker = engine.checkpoint()
    first = engine.measure(qubit)
    engine.rollback(marker)
    second = engine.measure(qubit)
    assert first == second


def test_uncomputation_restores_the_state():
    pool = VQubitPool("u")
    engine = VQEngine(pool, seed=4)
    register = pool.allocate(2, "dense")
    before = engine.pool.group_of(register.start).representation.to_dense().copy()
    marker = engine.checkpoint()
    engine.h(pool.qubit(register.start))
    engine.cx(pool.qubit(register.start), pool.qubit(register.start + 1))
    engine.rollback(marker)
    after = engine.pool.group_of(register.start).representation.to_dense()
    assert np.allclose(before, after)


def test_a_gate_may_not_straddle_two_groups():
    pool = VQubitPool("g")
    first = pool.allocate(1, "dense")
    second = pool.allocate(1, "dense")
    engine = VQEngine(pool)
    with pytest.raises(RepresentationMismatch):
        engine.cx(pool.qubit(first.start), pool.qubit(second.start))


def test_engine_counters_separate_units_from_work():
    pool = VQubitPool("c")
    engine = VQEngine(pool)
    register = pool.allocate(20, "dense")
    engine.h(pool.qubit(register.start))
    stats = engine.stats()
    assert stats["logical_units"] == 20
    assert stats["gates_executed"] == 1
    assert stats["units_touched"] == 1


# ---------------------------------------------------------------------------
# Fusion
# ---------------------------------------------------------------------------


def test_group_fusion_is_reversible_and_verified():
    pool = VQubitPool("f")
    engine = FusionEngine(pool)
    first = pool.allocate(2, "dense", name="a")
    second = pool.allocate(2, "dense", name="b")
    record = engine.fuse_groups(first, second)
    assert first.representation.n == 4
    separation = engine.separate(record.identifier)
    assert separation["verified"]
    assert first.representation.n == 2


def test_operator_fusion_composes_matrices():
    pool = VQubitPool("f")
    engine = FusionEngine(pool)
    h = np.array([[1, 1], [1, -1]], dtype=complex) / math.sqrt(2)
    x = np.array([[0, 1], [1, 0]], dtype=complex)
    combined, record = engine.fuse_operators(h, x)
    assert np.allclose(combined, x @ h)
    assert record.detail["unitary"]


def test_agent_fusion_is_marked_classical():
    pool = VQubitPool("f")
    engine = FusionEngine(pool)
    group = pool.allocate(1, "dense")
    record = engine.fuse_agent_program(
        type("A", (), {"name": "metis"})(), pool.qubit(group.start), ["h"]
    )
    assert record.quantum is False


def test_orthogonal_states_cannot_be_phase_fused():
    pool = VQubitPool("f")
    engine = FusionEngine(pool)
    first = DenseState(1)
    first.amplitudes = np.array([1.0, 0.0], dtype=complex)
    second = DenseState(1)
    second.amplitudes = np.array([0.0, 1.0], dtype=complex)
    with pytest.raises(FusionError):
        engine.phase_encoded_fusion(first, second)


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------


def test_blocks_round_trip_and_the_cache_stays_bounded(tmp_path):
    manager = StorageManager(root=tmp_path, cache_bytes=4096)
    payload = np.arange(10000, dtype=np.float64)
    manager.store("block", payload)
    assert np.array_equal(payload, manager.load("block"))
    assert manager.resident_bytes() <= manager.cache_bytes


def test_graphs_round_trip(tmp_path):
    manager = StorageManager(root=tmp_path)
    graph = {"kind": "expression", "nodes": list(range(50))}
    manager.store_graph("g", graph)
    assert manager.load_graph("g") == graph


def test_storage_reports_its_device(tmp_path):
    manager = StorageManager(root=tmp_path)
    usage = manager.usage()
    assert "device" in usage
    assert usage["cache_budget_bytes"] == manager.cache_bytes


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------


def test_ten_agents_exist():
    fleet = AgentFleet()
    assert len(fleet) == 10
    assert [role.name for role in ROLES] == [
        "Metis",
        "Hypatia",
        "Euclid",
        "Archimedes",
        "Eratosthenes",
        "Argus",
        "Hephaestus",
        "Homer",
        "Hermes",
        "Sentinel",
    ]


def test_one_api_call_manages_a_million_units():
    fleet = AgentFleet()
    group = fleet.agent("Metis").manage(1_000_000, "uniform_product")
    assert len(group) == 1_000_000
    assert fleet.total_api_calls == 1


def test_the_sandbox_refuses_unlisted_commands():
    sandbox = Sandbox()
    with pytest.raises(SandboxViolation):
        sandbox.run(["del", "/f"])


def test_the_browser_is_offline_by_default():
    sandbox = Sandbox()
    result = sandbox.fetch("https://example.com")
    assert result["status"] == "refused"


def test_the_registry_is_shared():
    fleet = AgentFleet()
    fleet.agent("Homer").note("documented")
    fleet.agent("Argus").note("observed")
    assert len(fleet.registry.entries()) == 2


# ---------------------------------------------------------------------------
# Evolution
# ---------------------------------------------------------------------------


def test_a_good_proposal_passes_every_gate():
    pipeline = EvolutionPipeline()
    proposal = Proposal(
        name="skill",
        source="def apply(x):\n    return x + 1\n",
        author="Hephaestus",
        invariants=[{"kind": "identity", "left": "x + 1", "right": "1 + x"}],
    )
    result = pipeline.submit(proposal)
    assert len(result["gates"]) == 7
    assert all(gate["passed"] for gate in result["gates"])


def test_a_hostile_proposal_is_refused():
    pipeline = EvolutionPipeline()
    proposal = Proposal(
        name="hostile",
        source="import os\nos.system('echo pwned')\n",
        author="Hephaestus",
    )
    result = pipeline.submit(proposal)
    failed = [gate["gate"] for gate in result["gates"] if not gate["passed"]]
    assert failed and failed[0] == "2_static_validation"


def test_the_author_cannot_verify_their_own_proposal():
    pipeline = EvolutionPipeline(verifier="Hephaestus")
    proposal = Proposal(
        name="self",
        source="x = 1\n",
        author="Hephaestus",
        invariants=[{"kind": "always", "value": True}],
    )
    result = pipeline.submit(proposal)
    failed = [gate["gate"] for gate in result["gates"] if not gate["passed"]]
    assert "5_independent_verification" in failed


# ---------------------------------------------------------------------------
# Program transformation
# ---------------------------------------------------------------------------


def test_a_program_has_four_views():
    program = Program("demo")
    program.expression("theta * phi")
    program.gate("h", 0)
    program.gate("cx", 0, 1)
    program.measure(0)
    view = program.view()
    assert view.symbolic["free_symbols"] == ["phi", "theta"]
    assert view.symbolic["gate_counts"] == {"h": 1, "cx": 1}
    assert len(view.graph["nodes"]) == 4
    assert view.reversible["is_reversible"]


def test_a_program_executes_and_traces():
    pool = VQubitPool("p")
    pool.allocate(2, "dense")
    engine = VQEngine(pool, seed=5)
    program = Program("demo")
    program.gate("h", 0)
    program.gate("cx", 0, 1)
    trace = program.execute(engine)
    assert trace[-1].perspective == "summary"
    assert engine.gates_applied == 2


# ---------------------------------------------------------------------------
# The MCP server
# ---------------------------------------------------------------------------


def test_mcp_initialize_and_list():
    server = MCPServer()
    response = server.handle(
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}
    )
    assert response["result"]["serverInfo"]["name"] == "quantum-revertic-vqubits"
    listing = server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = {tool["name"] for tool in listing["result"]["tools"]}
    assert "vqubit_allocate" in names


def test_mcp_tool_call():
    server = MCPServer()
    response = server.handle(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "vqubit_ghz", "arguments": {"count": 8}},
        }
    )
    payload = json.loads(response["result"]["content"][0]["text"])
    assert payload["qubits"] == 8
    assert payload["all_equal"]


def test_mcp_stdio_round_trip():
    source = io.StringIO(
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        + "\n"
        + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        + "\n"
    )
    sink = io.StringIO()
    serve_stdio(source, sink)
    lines = [json.loads(line) for line in sink.getvalue().strip().splitlines()]
    assert len(lines) == 2
    assert lines[0]["result"]["protocolVersion"]
    assert lines[1]["result"]["tools"]


# ---------------------------------------------------------------------------
# The benchmarks and the self-test
# ---------------------------------------------------------------------------


def test_benchmarks_separate_units_from_work():
    suite = BenchmarkSuite()
    suite.ghz_cluster(1000)
    row = suite.results[0]
    assert row.logical_units == 1000
    assert row.state_description_bytes < 1024
    assert row.gates_executed == 0
    assert row.accuracy == 1.0


def test_the_dense_baseline_is_refused_beyond_its_limit():
    suite = BenchmarkSuite()
    suite.dense_reference(100)
    assert suite.results[0].supported is False
    assert "memory" in suite.results[0].reason


def test_the_built_in_self_test_passes():
    report = run_self_test()
    failures = [c for c in report["checks"] if not c["passed"]]
    assert not failures, failures
    assert report["passed"] == report["total"]



# ---------------------------------------------------------------------------
# Regression: n-ary add/mul nodes
# ---------------------------------------------------------------------------
#
# The canonicalisation in ``sym.simplify`` rebuilds a sum of products as a
# single node with *many* operands.  The evaluator and the differentiator
# originally read only the first two, which silently dropped the rest: the
# identity ``(x + y) * (x + z) = x^2 + xy + xz + yz`` evaluated to 14 instead
# of 35 at ``x=2, y=3, z=5``.  These tests pin the behaviour down.


def test_evaluation_sums_every_operand_of_an_nary_add():
    value = sym.evaluate(sym.parse("x + y + z"), {"x": 2.0, "y": 3.0, "z": 5.0})
    assert value == 10.0


def test_evaluation_multiplies_every_factor_of_an_nary_mul():
    value = sym.evaluate(sym.parse("x * y * z"), {"x": 2.0, "y": 3.0, "z": 5.0})
    assert value == 30.0


def test_evaluation_of_a_simplified_polynomial_is_correct():
    bindings = {"x": 2.0, "y": 3.0, "z": 5.0}
    left = sym.evaluate(sym.parse("(x + y) * (x + z)"), bindings)
    right = sym.evaluate(sym.parse("x ^ 2 + x * y + x * z + y * z"), bindings)
    assert left == 35.0
    assert right == 35.0


def test_numeric_check_agrees_with_the_proof():
    bindings = {"x": 2.0, "y": 3.0, "z": 5.0}
    left = sym.parse("(x + y) * (x + z)")
    right = sym.parse("x ^ 2 + x * y + x * z + y * z")
    assert sym.prove_equal(left, right)
    agree, error = sym.check_equal(left, right, bindings)
    assert agree
    assert error < 1e-9


def test_derivative_of_an_nary_product_is_correct():
    derivative = sym.diff(sym.parse("x * y * z"), "y")
    value = sym.evaluate(derivative, {"x": 2.0, "y": 3.0, "z": 5.0})
    assert abs(value - 10.0) < 1e-9


def test_derivative_of_an_nary_sum_is_correct():
    derivative = sym.diff(sym.parse("x ^ 3 + 2 * x + y + z"), "x")
    value = sym.evaluate(derivative, {"x": 2.0, "y": 3.0, "z": 5.0})
    assert abs(value - 14.0) < 1e-9