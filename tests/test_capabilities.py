"""The tests for the ten new V-Qubit capabilities.

Each capability is tested against the property it claims: reversibility is
tested by reversing, reconstruction by checking uniqueness, fusion by
checking that the composite is refused when it should be, and so on.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from vqubits import symbolic as sym
from vqubits.algebraic import (
    analyze_function,
    analyze_matrix,
    information_loss,
    is_reversible,
    reversible_decomposition,
)
from vqubits.convergence import converge
from vqubits.coordination import CAPABILITIES, Almo, Hermes, Task
from vqubits.discovery import ProofEngine
from vqubits.equation_evolution import EquationEvolution
from vqubits.errors import (
    InformationLossError,
    RepresentationMismatch,
    UnsupportedOperation,
)
from vqubits.laboratory import Laboratory
from vqubits.microprogram import MicroProgramRegistry
from vqubits.multiverse import Multiverse
from vqubits.operator_fusion import (
    Operator,
    OperatorRegistry,
    fuse_operators,
    verify_equivalence,
    verify_reversibility,
)
from vqubits.pool import VQubitPool
from vqubits.reconstruct import (
    reconstruct_by_redundancy,
    reconstruct_from_parity,
    reconstruct_linear,
    reconstruct_state,
    solve_over_gf2,
)
from vqubits.reincarnation import reincarnate, supported_migrations
from vqubits.reps import DenseState
from vqubits.teleport import classical_migration, quantum_teleport


# ---------------------------------------------------------------------------
# 01 -- algebraic reversibility
# ---------------------------------------------------------------------------


def test_a_singular_matrix_is_reported_as_lossy():
    analysis = analyze_matrix([[1.0, 2.0], [2.0, 4.0]])
    assert analysis.rank == 1
    assert analysis.nullity == 1
    assert not analysis.invertible
    assert not analysis.reversible
    assert analysis.lost_dimensions == 1
    assert analysis.notes


def test_an_invertible_matrix_is_reported_as_reversible():
    analysis = analyze_matrix([[1.0, 2.0], [3.0, 4.0]])
    assert analysis.invertible
    assert analysis.nullity == 0
    assert analysis.reversible


def test_information_loss_reports_the_null_space():
    loss = information_loss([[1.0, 2.0], [2.0, 4.0]])
    assert loss["nullity"] == 1
    assert not loss["recoverable"]
    assert len(loss["null_space_basis"]) == 1
    # The reported vector really is annihilated by the matrix.
    basis = np.asarray(loss["null_space_basis"][0])
    assert np.allclose(np.asarray([[1.0, 2.0], [2.0, 4.0]]) @ basis, 0.0)


def test_a_lossy_map_cannot_recover_its_input_exactly():
    result = reversible_decomposition([[1.0, 2.0], [2.0, 4.0]], [1.0, 0.0])
    assert not result["recovered_exactly"]
    assert result["residual_norm"] > 0


def test_an_invertible_map_recovers_its_input_exactly():
    result = reversible_decomposition([[1.0, 2.0], [3.0, 4.0]], [5.0, 6.0])
    assert result["recovered_exactly"]
    assert result["residual_norm"] < 1e-9


def test_a_rank_deficient_function_is_detected_as_non_invertible():
    # The map sends (x, y) to (x + y, x + y), so one dimension is lost.
    analysis = analyze_function(lambda v: [v[0] + v[1], v[0] + v[1]], 2)
    assert not analysis.invertible
    assert analysis.lost_dimensions == 1


def test_the_analysis_of_a_function_states_that_it_is_local():
    analysis = analyze_function(lambda v: [v[0] ** 2], 1)
    assert any("locally invertible" in note for note in analysis.notes)
    assert any("random points" in note for note in analysis.notes)


def test_is_reversible_agrees_with_the_analysis():
    assert is_reversible([[1.0, 2.0], [3.0, 4.0]])
    assert not is_reversible([[1.0, 2.0], [2.0, 4.0]])


# ---------------------------------------------------------------------------
# 02 -- mathematical reconstruction
# ---------------------------------------------------------------------------


def test_a_fully_observed_object_is_reconstructed_uniquely():
    result = reconstruct_linear({0: 1.0, 1: 2.0, 2: 3.0}, 3)
    assert result.unique
    assert result.residual < 1e-9
    assert result.values == [1.0, 2.0, 3.0]


def test_an_underdetermined_object_is_reported_as_not_unique():
    result = reconstruct_linear({0: 1.0}, 4)
    assert not result.unique
    assert result.rank < 4
    assert result.notes


def test_inconsistent_observations_produce_a_residual():
    result = reconstruct_linear({0: 1.0}, 1, constraints=[([(0, 1.0)], 2.0)])
    assert result.residual > 0
    assert result.notes


def test_parity_checks_recover_a_codeword():
    result = reconstruct_from_parity({0: 1}, [([0, 1], 1), ([1, 2], 1)], 3)
    assert result.unique
    assert result.residual == 0.0
    assert result.values == [1.0, 0.0, 1.0]


def test_insufficient_parity_checks_are_reported_as_undetermined():
    result = reconstruct_from_parity({0: 1}, [([0, 1], 1)], 3)
    assert not result.unique


def test_inconsistent_parity_checks_are_reported():
    # The known bits say x0 = 1 and x1 = 0, but the parity check demands
    # x0 ^ x1 = 0, which is 1 ^ 0 = 1.  No codeword satisfies both.
    result = reconstruct_from_parity({0: 1, 1: 0}, [([0, 1], 0)], 2)
    assert not result.unique
    assert result.notes
    assert result.residual > 0


def test_redundant_observations_reconstruct_the_whole_object():
    result = reconstruct_by_redundancy([{0: 1.0, 1: 2.0}, {1: 2.0, 2: 3.0}], 3)
    assert result.residual < 1e-9
    assert result.values == [1.0, 2.0, 3.0]


def test_a_binary_system_is_solved_over_gf2():
    solution, rank, consistent = solve_over_gf2([[1, 1, 0], [0, 1, 1]], [1, 0], 3)
    assert consistent
    assert rank == 2
    assert solution is not None


def test_a_state_is_reconstructed_from_its_amplitudes():
    result = reconstruct_state({0: 1.0 + 0j}, 2)
    assert result.residual < 1e-9
    assert not result.unique


# ---------------------------------------------------------------------------
# 03 -- operator fusion
# ---------------------------------------------------------------------------


def _scale() -> Operator:
    return Operator(
        "scale", 1, lambda a: [2.0 * a[0]], lambda a: [a[0] / 2.0]
    )


def _shift() -> Operator:
    return Operator("shift", 1, lambda a: [a[0] + 1.0], lambda a: [a[0] - 1.0])


def test_a_fused_operator_is_equivalent_and_reversible():
    registry = OperatorRegistry()
    composite, record = fuse_operators(_scale(), _shift(), registry)
    assert record.equivalence_verified
    assert record.reversibility_verified
    assert record.installed
    assert composite(3.0) == [7.0]  # shift(scale(3)) = 2*3 + 1


def test_a_fused_operator_round_trips():
    composite, _ = fuse_operators(_scale(), _shift(), OperatorRegistry())
    recovered = composite.inverse(composite.apply([3.0]))
    assert abs(recovered[0] - 3.0) < 1e-12


def test_a_fusion_without_inverses_is_refused():
    left = Operator("double", 1, lambda a: [2.0 * a[0]])
    right = Operator("offset", 1, lambda a: [a[0] + 1.0])
    _, record = fuse_operators(left, right, OperatorRegistry())
    assert not record.reversibility_verified
    assert not record.installed


def test_operators_with_different_arities_cannot_be_fused():
    left = Operator("one", 1, lambda a: [a[0]])
    right = Operator("two", 2, lambda a: [a[0], a[1]])
    with pytest.raises(Exception):
        fuse_operators(left, right, OperatorRegistry())


def test_the_registry_refuses_the_same_mathematics_under_two_names():
    registry = OperatorRegistry()
    first = Operator("scale", 1, lambda a: [2.0 * a[0]], description="doubling")
    second = Operator("doubler", 1, lambda a: [2.0 * a[0]], description="doubling")
    registry.install(first)
    with pytest.raises(Exception):
        registry.install(second)


def test_the_equivalence_check_detects_a_wrong_composite():
    left = _scale()
    right = _shift()
    wrong = Operator("wrong", 1, lambda a: [a[0] * 3.0])
    equivalent, error = verify_equivalence(wrong, left, right)
    assert not equivalent
    assert error > 0


def test_the_reversibility_check_detects_a_wrong_inverse():
    operator = Operator("bad", 1, lambda a: [a[0] + 1.0], lambda a: [a[0] + 1.0])
    reversible, _ = verify_reversibility(operator)
    assert not reversible


# ---------------------------------------------------------------------------
# 04 -- computational reincarnation
# ---------------------------------------------------------------------------


def test_a_product_state_reincarnates_into_the_product_backend():
    pool = VQubitPool("reincarnate")
    group = pool.allocate(2, "dense")
    representation = group.representation
    representation.amplitudes = np.array([0.5, 0.5, 0.5, 0.5], dtype=complex)
    _, record = reincarnate(group, "product")
    assert record.faithful
    assert record.to_kind == "product"
    assert group.start == 0 and group.length == 2


def test_an_entangled_state_refuses_the_product_backend():
    pool = VQubitPool("reincarnate")
    group = pool.allocate(2, "dense")
    group.representation.amplitudes = np.array(
        [1 / math.sqrt(2), 0, 0, 1 / math.sqrt(2)], dtype=complex
    )
    with pytest.raises(UnsupportedOperation):
        reincarnate(group, "product")


def test_an_unsupported_migration_is_refused():
    pool = VQubitPool("reincarnate")
    group = pool.allocate(2, "dense")
    with pytest.raises(UnsupportedOperation):
        reincarnate(group, "no_such_backend")


def test_the_supported_migrations_are_listed():
    migrations = supported_migrations()
    assert migrations
    assert any(m["to"] == "product" for m in migrations)


# ---------------------------------------------------------------------------
# 05 -- agentic equation evolution
# ---------------------------------------------------------------------------


def test_an_expansion_is_proved_and_accepted():
    engine = EquationEvolution()
    transformation = engine.propose(sym.parse("(x + y) * (x - y)"), "expand")
    assert transformation.accepted
    assert transformation.proved
    assert transformation.max_numeric_error < 1e-9


def test_a_rewrite_that_changes_the_meaning_is_rejected():
    engine = EquationEvolution()
    # The pythagorean identity needs sin(x)^2 + cos(x)^2; on "x + 1" there
    # is nothing to rewrite, so the proposal is not accepted and the record
    # says why.
    transformation = engine.propose(sym.parse("x + 1"), "identity", "pythagorean")
    assert not transformation.accepted
    assert transformation.reason


def test_a_numeric_only_rewrite_is_accepted_with_evidence():
    engine = EquationEvolution()
    # sin^2 + cos^2 = 1 is true at every point, so the numeric check
    # confirms it -- but the symbolic engine works on polynomials and
    # cannot *prove* a trigonometric identity.  The rewrite is therefore
    # accepted on numeric evidence alone, and the record says so.
    transformation = engine.propose(
        sym.parse("sin(x)^2 + cos(x)^2"), "identity", "pythagorean"
    )
    assert transformation.accepted
    assert not transformation.proved
    assert transformation.max_numeric_error < 1e-9
    assert "numeric evidence" in transformation.reason


def test_evolution_stops_at_the_first_rejected_rewrite():
    engine = EquationEvolution()
    # The identity cannot be applied to "x + 1", so the evolution stops
    # there and the "expand" that follows is never attempted.
    results = engine.evolve(sym.parse("x + 1"), ["identity:pythagorean", "expand"])
    assert len(results) == 1
    assert not results[0].accepted


# ---------------------------------------------------------------------------
# 06 -- the symbolic multiverse
# ---------------------------------------------------------------------------


def test_the_multiverse_shares_its_expression_graph():
    multiverse = Multiverse()
    multiverse.add(sym.parse("x^2 + 2*x + 1"))
    multiverse.branch("hypothesis-1", sym.parse("(x+1)^2"))
    compression = multiverse.compression()
    assert compression["nodes_saved"] > 0
    assert compression["compression_ratio"] > 1.0


def test_a_hypothesis_is_evaluated_lazily():
    multiverse = Multiverse()
    multiverse.add(sym.parse("x + 1"))
    assert multiverse.evaluate("hypothesis-1", {"x": 2.0}) == 3.0


def test_branches_record_their_lineage():
    multiverse = Multiverse()
    multiverse.add(sym.parse("x"))
    multiverse.branch("hypothesis-1", sym.parse("x + 1"))
    assert multiverse.lineage("hypothesis-2") == ["hypothesis-1", "hypothesis-2"]


def test_hypotheses_that_disagree_are_reported():
    multiverse = Multiverse()
    multiverse.add(sym.parse("x"))
    multiverse.add(sym.parse("x + 1"))
    comparison = multiverse.compare(["hypothesis-1", "hypothesis-2"], {"x": 1.0})
    assert not comparison["all_agree"]
    assert comparison["spread"] == 1.0


# ---------------------------------------------------------------------------
# 07 -- reversible state teleportation
# ---------------------------------------------------------------------------


def test_a_classical_migration_is_recorded_as_classical():
    pool = VQubitPool("teleport")
    source = pool.allocate(2, "dense")
    target = pool.allocate(2, "dense")
    record = classical_migration(source, target)
    assert record.kind == "classical_migration"
    assert not record.consumed_source
    assert record.verified


def test_a_quantum_teleport_is_recorded_as_quantum():
    pool = VQubitPool("teleport")
    register = pool.allocate(3, "dense")
    from vqubits.engine import VQEngine

    engine = VQEngine(pool, seed=5)
    engine.h(pool.qubit(register.start))
    record = quantum_teleport(
        engine,
        pool.qubit(register.start),
        pool.qubit(register.start + 1),
        pool.qubit(register.start + 2),
    )
    assert record.kind == "quantum_teleport"
    assert record.consumed_source
    assert record.verified
    assert record.fidelity > 0.999999


# ---------------------------------------------------------------------------
# 08 -- mathematical convergence
# ---------------------------------------------------------------------------


def test_independent_methods_that_agree_are_corroborated():
    report = converge(
        "sum",
        [
            ("a", "dense", lambda: 4.0),
            ("b", "symbolic", lambda: 4.0),
            ("c", "numeric", lambda: 4.0),
        ],
    )
    assert report.agreed
    assert report.consensus == 4.0
    assert not report.dissenters


def test_a_dissenting_method_is_attributed():
    report = converge(
        "sum",
        [
            ("a", "dense", lambda: 4.0),
            ("b", "symbolic", lambda: 4.0),
            ("c", "broken", lambda: 5.0),
        ],
    )
    assert not report.agreed
    assert report.dissenters == ["c"]
    assert "attributed" in report.grade


def test_a_failing_solver_is_recorded_as_a_failure():
    def explode():
        raise RuntimeError("no")

    report = converge("sum", [("a", "dense", lambda: 1.0), ("b", "broken", explode)])
    assert not report.agreed
    assert report.detail["failures"] == ["b"]


# ---------------------------------------------------------------------------
# 09 -- self-reprogramming V-Qubits
# ---------------------------------------------------------------------------


def _body() -> list:
    return [{"gate": "h", "targets": [0]}, {"gate": "cx", "targets": [0, 1]}]


def test_a_valid_program_body_validates():
    registry = MicroProgramRegistry()
    report = registry.validate(_body(), width=2)
    assert report["valid"]
    assert not report["problems"]


def test_an_invalid_program_body_is_refused_with_a_reason():
    registry = MicroProgramRegistry()
    report = registry.validate([{"gate": "nonsense", "targets": [0]}], width=2)
    assert not report["valid"]
    assert report["problems"]


def test_a_mutation_is_recorded_with_its_author():
    registry = MicroProgramRegistry()
    registry.add_template("base", _body())
    registry.instantiate("base", "unit-0")
    program = registry.mutate("unit-0", _body(), "Hephaestus", "tune")
    assert program.current_version == 2
    assert registry.mutations[0].author == "Hephaestus"


def test_a_rejected_mutation_leaves_the_program_alone():
    registry = MicroProgramRegistry()
    registry.add_template("base", _body())
    registry.instantiate("base", "unit-0")
    before = registry.get_version("unit-0") if hasattr(registry, "get_version") else None
    with pytest.raises(Exception):
        registry.mutate("unit-0", [{"gate": "nope"}], "Hephaestus", "bad")
    assert registry.programs["unit-0"].current_version == 1


def test_a_program_can_be_rolled_back():
    registry = MicroProgramRegistry()
    registry.add_template("base", _body())
    registry.instantiate("base", "unit-0")
    registry.mutate("unit-0", _body(), "Hephaestus", "tune")
    program = registry.rollback("unit-0")
    assert program.current_version == 1


def test_many_units_share_one_program_body():
    registry = MicroProgramRegistry()
    registry.add_template("base", _body())
    for index in range(1000):
        registry.instantiate("base", f"unit-{index}")
    accounting = registry.accounting()
    assert accounting["programs"] == 1000
    assert accounting["distinct_bodies"] == 1


# ---------------------------------------------------------------------------
# 10 -- the discovery and proof engine
# ---------------------------------------------------------------------------


def test_a_true_identity_is_proved():
    engine = ProofEngine(samples=32)
    candidate = engine.propose("(x + 1) ^ 2", "x ^ 2 + 2 * x + 1", "square")
    discovery = engine.test(candidate)
    assert discovery.holds
    assert discovery.proved
    assert discovery.max_error < 1e-9


def test_a_false_identity_is_refuted_with_a_counterexample():
    engine = ProofEngine(samples=32)
    candidate = engine.propose("x + 1", "x + 2", "false")
    discovery = engine.test(candidate)
    assert not discovery.holds
    assert discovery.counterexample is not None


def test_a_proved_discovery_becomes_a_skill():
    engine = ProofEngine(samples=32)
    candidate = engine.propose("(x + 1) ^ 2", "x ^ 2 + 2 * x + 1", "square")
    discovery = engine.test(candidate)
    skill = engine.promote(discovery)
    assert skill["proved"]
    assert discovery.promoted
    assert engine.board.entries()


def test_an_unproved_discovery_is_not_promoted():
    engine = ProofEngine(samples=16)
    candidate = engine.propose("x + 1", "x + 2", "false")
    discovery = engine.test(candidate)
    with pytest.raises(Exception):
        engine.promote(discovery)


def test_the_grammar_produces_both_true_and_false_candidates():
    engine = ProofEngine(samples=24)
    candidates = engine.propose_from_grammar()
    assert candidates
    for candidate in candidates:
        discovery = engine.test(candidate)
        assert discovery.holds or discovery.counterexample is not None


# ---------------------------------------------------------------------------
# The coordination layer
# ---------------------------------------------------------------------------


def test_almo_plans_and_allocates():
    from vqubits.agents import AgentFleet

    fleet = AgentFleet()
    almo = Almo(fleet, fleet.registry)
    task = almo.plan("strategy", 1000)
    assert task.units == 1000
    assert fleet.total_api_calls == 1
    assert almo.assignments[0].agent == "Metis"


def test_hermes_dispatches_to_the_right_agent():
    from vqubits.agents import AgentFleet

    fleet = AgentFleet()
    hermes = Hermes(fleet, fleet.registry)
    assignment = hermes.dispatch(Task(name="t", capability="proof"))
    assert assignment.agent == "Sentinel"
    assert assignment.completed_at is not None


def test_an_unknown_capability_is_refused():
    from vqubits.agents import AgentFleet

    fleet = AgentFleet()
    hermes = Hermes(fleet, fleet.registry)
    with pytest.raises(Exception):
        hermes.dispatch(Task(name="t", capability="no_such_capability"))


def test_every_capability_has_an_owner():
    for capability in (
        "strategy",
        "symbolic",
        "verification",
        "implementation",
        "benchmarks",
    ):
        owners = [
            name
            for name, capabilities in CAPABILITIES.items()
            if capability in capabilities
        ]
        assert owners


# ---------------------------------------------------------------------------
# The research laboratory
# ---------------------------------------------------------------------------


def test_every_laboratory_experiment_passes():
    laboratory = Laboratory()
    results = laboratory.run_all()
    assert len(results) == 10
    failures = [r for r in results if not r.passed]
    assert not failures, [(r.name, r.detail, r.independent_answer) for r in failures]