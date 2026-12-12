"""The tests for the 0.2.0 experimental campaign.

The campaign's own contract is tested here: forty techniques, four per
agent, every technique carrying the ten required fields, and every
technique agreeing with an independent reference.

The three defects the campaign exposed are pinned down by the regression
tests at the end of this file, so that they cannot come back.
"""

from __future__ import annotations

import json
import math

import numpy as np
import pytest

from vqubits import campaign
from vqubits.campaign.board import (
    CATEGORY_DEFECT,
    CATEGORY_DISCOVERY,
    CATEGORY_ESTABLISHED,
    DiscoveryBoard,
)
from vqubits.campaign.context import Context
from vqubits.campaign.records import TECHNIQUE_FIELDS
from vqubits.campaign.runner import ASSIGNMENTS, CampaignRunner


# ---------------------------------------------------------------------------
# The shape of the campaign
# ---------------------------------------------------------------------------


def test_the_campaign_has_forty_techniques():
    assert len(campaign.TECHNIQUES) == 40


def test_the_techniques_are_numbered_one_to_forty():
    numbers = [technique.number for technique in campaign.TECHNIQUES]
    assert numbers == list(range(1, 41))


def test_the_campaign_has_four_phases_of_ten():
    assert [len(phase) for phase in campaign.PHASES] == [10, 10, 10, 10]


def test_every_technique_can_be_found_by_its_number():
    for technique in campaign.TECHNIQUES:
        assert campaign.technique_by_number(technique.number) is technique


def test_a_technique_can_be_found_by_its_phase():
    for phase in (1, 2, 3, 4):
        assert len(campaign.techniques_for_phase(phase)) == 10
    with pytest.raises(KeyError):
        campaign.techniques_for_phase(9)


def test_each_agent_is_given_four_techniques():
    assert len(ASSIGNMENTS) == 10
    for agent, numbers in ASSIGNMENTS.items():
        assert len(numbers) == 4, agent


def test_every_technique_is_assigned_to_exactly_one_agent():
    assigned = [number for numbers in ASSIGNMENTS.values() for number in numbers]
    assert sorted(assigned) == list(range(1, 41))


def test_the_agents_are_the_ten_supervisory_agents():
    from vqubits.agents import ROLES

    assert set(ASSIGNMENTS) == {role.name for role in ROLES}


# ---------------------------------------------------------------------------
# The record contract
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("technique", campaign.TECHNIQUES, ids=lambda t: t.slug)
def test_every_technique_records_the_ten_required_fields(technique):
    outcome = technique.run(Context(seed=7, number=technique.number, slug=technique.slug))
    described = outcome.describe()
    for field in TECHNIQUE_FIELDS:
        assert field in described, field
    # The fields that carry meaning must not be empty.
    assert outcome.hypothesis
    assert outcome.assumptions
    assert outcome.domain
    assert outcome.implementation
    assert outcome.reference
    assert outcome.complexity
    assert outcome.operations_completed > 0


@pytest.mark.parametrize("technique", campaign.TECHNIQUES, ids=lambda t: t.slug)
def test_every_technique_reports_its_limitations(technique):
    outcome = technique.run(Context(seed=7, number=technique.number, slug=technique.slug))
    assert outcome.limitations, "a technique must say what it did not establish"


# ---------------------------------------------------------------------------
# The campaign as a whole
# ---------------------------------------------------------------------------


def test_the_whole_campaign_agrees_with_its_independent_references():
    runner = CampaignRunner(campaign.TECHNIQUES, seed=20261211)
    results = runner.run_all()
    assert len(results) == 40
    failed = [
        (result.technique.number, result.technique.slug, result.error,
         result.outcome.failed_hypotheses)
        for result in results
        if not result.passed
    ]
    assert not failed, failed


def test_the_campaign_summary_counts_what_it_did():
    runner = CampaignRunner(campaign.TECHNIQUES, seed=20261211)
    runner.run_all()
    summary = runner.summary()
    assert summary["total"] == 40
    assert summary["passed"] == 40
    assert summary["errored"] == 0
    assert summary["total_operations_completed"] > 0
    assert set(summary["by_agent"]) == set(ASSIGNMENTS)
    for numbers in summary["by_agent"].values():
        assert len(numbers) == 4


def test_the_campaign_is_reproducible():
    first = CampaignRunner(campaign.TECHNIQUES, seed=4242).run_all()
    second = CampaignRunner(campaign.TECHNIQUES, seed=4242).run_all()
    for left, right in zip(first, second):
        assert left.outcome.status == right.outcome.status
        assert left.outcome.correctness == right.outcome.correctness
        assert left.outcome.operations_completed == right.outcome.operations_completed


def test_the_discovery_board_keeps_the_categories_apart():
    runner = CampaignRunner(campaign.TECHNIQUES, seed=20261211)
    results = runner.run_all()
    board = DiscoveryBoard()
    board.publish_all(board.collect(results))
    groups = board.by_category()
    assert groups[CATEGORY_ESTABLISHED]
    # Nothing may be called a discovery without independent confirmation,
    # and the campaign machinery never asserts novelty on its own.
    for entry in groups[CATEGORY_DISCOVERY]:
        assert entry.verified_by not in ("", "nobody: the technique did not agree")
    # The defects the campaign found are filed as defects.
    assert groups[CATEGORY_DEFECT]


def test_the_board_can_be_read_back_from_disk(tmp_path):
    runner = CampaignRunner(campaign.TECHNIQUES[:3], seed=11)
    results = runner.run_all()
    board = DiscoveryBoard(tmp_path / "board.jsonl")
    board.publish_all(board.collect(results))
    reread = board.read()
    assert len(reread) == len(board.entries)
    assert reread[0].name == board.entries[0].name


def test_the_report_is_written_with_a_document_per_technique(tmp_path):
    runner = CampaignRunner(campaign.TECHNIQUES, seed=20261211)
    results = runner.run_all()
    from vqubits.campaign.report import write_campaign

    paths = write_campaign(results, runner.summary(), str(tmp_path))
    experiments = sorted((tmp_path / "experiments").glob("*.md"))
    assert len(experiments) == 40
    charts = sorted((tmp_path / "charts").glob("*.svg"))
    assert charts
    raw = json.loads((tmp_path / "campaign_benchmarks.json").read_text(encoding="utf-8"))
    assert len(raw["results"]) == 40
    assert raw["summary"]["total"] == 40
    assert (tmp_path / "DISCOVERY_BOARD.md").exists()
    assert (tmp_path / "README.md").exists()
    assert paths["index"].endswith("README.md")


# ---------------------------------------------------------------------------
# The three defects the campaign exposed
# ---------------------------------------------------------------------------


def test_the_symbolic_migration_no_longer_crashes():
    """Defect 1: the dense-to-symbolic migration raised AttributeError.

    The migration stored bare complex numbers where the symbolic backend
    expects symbolic expressions, so asking the backend to describe itself
    asked a float for its free variables.
    """
    from vqubits.engine import VQEngine
    from vqubits.pool import VQubitPool
    from vqubits.reincarnation import reincarnate

    pool = VQubitPool("defect-symbolic")
    group = pool.allocate(2, "dense", name="g")
    engine = VQEngine(pool, seed=3)
    engine.h(pool.qubit(group.start))

    migrated, record = reincarnate(group, "symbolic")
    assert migrated.representation.kind == "symbolic"
    assert record.faithful
    # The backend must be able to describe itself, which is what crashed.
    described = migrated.representation.describe()
    assert described["kind"] == "symbolic"
    assert "parameters" in described


def test_the_symbolic_migration_refuses_an_entangled_state():
    """Defect 1, second half: the migration must refuse what it cannot hold."""
    from vqubits.engine import VQEngine
    from vqubits.errors import UnsupportedOperation
    from vqubits.pool import VQubitPool
    from vqubits.reincarnation import reincarnate

    pool = VQubitPool("defect-symbolic-entangled")
    group = pool.allocate(2, "dense", name="g")
    engine = VQEngine(pool, seed=3)
    engine.h(pool.qubit(group.start))
    engine.cx(pool.qubit(group.start), pool.qubit(group.start + 1))

    with pytest.raises(UnsupportedOperation):
        reincarnate(group, "symbolic")


def test_the_rz_rotation_computes_its_phase():
    """Defect 2: rz raised TypeError because math.exp took a complex argument."""
    from vqubits.reps import build

    state = build("dense", 1)
    state.apply_gate("h", [0], ())
    state.apply_gate("rz", [0], (math.pi,))
    state.apply_gate("h", [0], ())
    # A phase of pi between the two paths is complete destructive
    # interference: the |0> outcome must be impossible.
    probability = abs(state.to_dense()[0]) ** 2
    assert probability < 1e-9
    assert abs(abs(state.to_dense()[1]) ** 2 - 1.0) < 1e-9


def test_the_rz_rotation_matrix_is_a_phase_rotation():
    """Defect 2, second half: the matrix must be unitary and have the right phase."""
    from vqubits.reps import rotation_matrix

    matrix = rotation_matrix("rz", 0.7)
    assert matrix.shape == (2, 2)
    identity = matrix.conj().T @ matrix
    assert np.allclose(identity, np.eye(2))
    assert abs(matrix[0, 0] - np.exp(-0.35j)) < 1e-12
    assert abs(matrix[1, 1] - np.exp(0.35j)) < 1e-12


def test_a_program_from_a_template_reports_the_templates_body():
    """Defect 3: effective_body returned only the local instructions."""
    from vqubits.microprogram import MicroProgramRegistry

    registry = MicroProgramRegistry()
    body = [{"gate": "h", "targets": [0]}, {"gate": "cx", "targets": [0, 1]}]
    registry.add_template("shared", body)
    program = registry.instantiate("shared", "unit-0")
    assert program.effective_body() == body
    # Many units must still share one body.
    for index in range(100):
        registry.instantiate("shared", f"unit-{index + 1}")
    accounting = registry.accounting()
    assert accounting["programs"] == 101
    assert accounting["distinct_bodies"] == 1


# ---------------------------------------------------------------------------
# The new mathematical modules
# ---------------------------------------------------------------------------


def test_the_prime_field_is_a_field():
    from vqubits.fields import PrimeField

    field = PrimeField(2 ** 31 - 1)
    report = field.check_axioms(samples=32)
    assert report["is_field"]
    assert report["failures"] == []
    # Fermat's little theorem.
    for base in (1, 2, 3, 7, 1000):
        assert field.pow(base, field.p - 1) == 1


def test_a_composite_modulus_is_refused():
    from vqubits.fields import FieldError, PrimeField

    with pytest.raises(FieldError):
        PrimeField(91)


def test_the_binary_field_is_a_field():
    from vqubits.fields import BinaryField

    field = BinaryField(8)
    report = field.check_axioms(samples=32)
    assert report["is_field"]
    assert field.characteristic == 2
    assert field.cardinality == 256


def test_the_three_coordinate_systems_agree_on_the_group_law():
    from vqubits.curves import AffinePoint, WeierstrassCurve

    curve = WeierstrassCurve(2 ** 31 - 1, -3, 7)
    points = curve.sample_points(5, seed=11)
    assert len(points) >= 3
    for first in points:
        for second in points:
            expected = curve.affine_add(first, second)
            jacobian = curve.jacobian_to_affine(
                curve.jacobian_add(
                    curve.affine_to_jacobian(first),
                    curve.affine_to_jacobian(second),
                )
            )
            assert jacobian == expected
            projective = curve.projective_to_affine(
                curve.projective_add(
                    curve.affine_to_projective(first),
                    curve.affine_to_projective(second),
                )
            )
            assert projective == expected


def test_a_singular_curve_is_refused():
    from vqubits.curves import CurveError, WeierstrassCurve

    with pytest.raises(CurveError):
        WeierstrassCurve(11, 2, 3)


def test_the_conserved_form_is_found_and_verified():
    from vqubits.invariants import find_conserved_forms

    rotation = [[0.0, -1.0], [1.0, 0.0]]
    reflection = [[0.0, 1.0], [1.0, 0.0]]
    report = find_conserved_forms([rotation, reflection], name="q")
    assert report.invariants
    assert report.residual < 1e-9


def test_a_contradictory_system_produces_a_certificate():
    from vqubits.invariants import check_constraints_rational

    verdict = check_constraints_rational([[1.0, 1.0], [2.0, 2.0]], [3.0, 4.0])
    assert not verdict.consistent
    assert verdict.certificate
    consistent = check_constraints_rational([[1.0, 1.0], [2.0, 2.0]], [3.0, 6.0])
    assert consistent.consistent
