"""The gate tests for the upgrade order (U1, U2, U5, U6, U8, U11).

Each test pins one of the verification gates from the 40-KEY directive.  A
gate that is not pinned is a gate that can go red without anyone noticing,
which is how the previous run produced forty void rows while the catalogue
claimed the primitives existed.
"""

from __future__ import annotations

import numpy as np
import pytest

from vqubits import symbolic as sym
from vqubits.engine import VQEngine
from vqubits.hermes import refusal_for, tool_allowed
from vqubits.mcp_server import QuotaManager, validate_arguments
from vqubits.mcp_tools import ToolContext, build_tool_table
from vqubits.pool import VQubitPool


def _tool(context: ToolContext, name: str):
    for entry in build_tool_table(context):
        if entry["name"] == name:
            return entry
    raise AssertionError(f"no tool named {name}")


# ---------------------------------------------------------------------------
# U1 -- the journal lifecycle
# ---------------------------------------------------------------------------


def test_rollback_that_reverses_nothing_says_why():
    """D16: ``undone: 0`` used to come back as a success with no reason."""
    pool = VQubitPool("gate")
    engine = VQEngine(pool)
    group = pool.allocate(2, "dense", "g")
    engine.h(pool.qubit(group.start))

    marker = engine.checkpoint()
    assert engine.rollback(marker) == 0
    assert engine.last_rollback["reason"] == "already_at_marker"
    assert engine.last_rollback["remedy"]


def test_rollback_of_work_reports_the_count_and_the_invariant():
    pool = VQubitPool("gate")
    engine = VQEngine(pool)
    group = pool.allocate(2, "dense", "g")
    marker = engine.checkpoint()
    engine.h(pool.qubit(group.start))
    engine.h(pool.qubit(group.start + 1))

    undone = engine.rollback(marker)
    assert undone == 2
    assert engine.last_rollback["reason"] == "ok"
    assert engine.last_rollback["journal_after"] == marker
    # A second rollback to the same marker is stale, not a silent success.
    assert engine.rollback(marker) == 0
    assert engine.last_rollback["reason"] == "stale_marker"


def test_measured_rollback_redraws_the_same_branch():
    """The RNG cursor is part of the snapshot, so a redrawn bit is identical."""
    pool = VQubitPool("gate")
    engine = VQEngine(pool, seed=1234)
    group = pool.allocate(1, "dense", "g")
    engine.h(pool.qubit(group.start))

    marker = engine.checkpoint()
    first = engine.measure(pool.qubit(group.start))
    engine.rollback(marker)
    second = engine.measure(pool.qubit(group.start))
    assert first == second

    # Branching is explicit: a fresh seed draws a fresh branch.
    engine.rng = np.random.default_rng(999)
    engine.h(pool.qubit(group.start))
    assert engine.measure(pool.qubit(group.start)) in (0, 1)


def test_rollback_outside_the_journal_names_the_remedy():
    pool = VQubitPool("gate")
    engine = VQEngine(pool)
    with pytest.raises(ValueError) as error:
        engine.rollback(7)
    assert "take a fresh checkpoint" in str(error.value)
    assert engine.last_rollback["reason"] == "out_of_range"


# ---------------------------------------------------------------------------
# U2 -- the targeting grammar
# ---------------------------------------------------------------------------


def test_targets_all_addresses_a_whole_family():
    """D17: ``targets`` was ``array<integer>``, so "all" was inexpressible."""
    context = ToolContext()
    context.pool.allocate(64, "ghz_family", "ghz64")
    apply_gate = _tool(context, "vqubit_apply_gate")["handler"]

    result = apply_gate({"gate": "rz", "targets": "all", "params": [0.5]})
    assert result["gate_width_ops"] == 64
    assert result["engine"]["gate_width_ops"] >= 64
    assert result["engine"]["journal_length"] >= 1


def test_targets_range_is_half_open():
    context = ToolContext()
    context.pool.allocate(4, "dense", "d4")
    apply_gate = _tool(context, "vqubit_apply_gate")["handler"]
    result = apply_gate({"gate": "h", "targets": "range(1,3)"})
    assert result["targets"] == [1, 2]


def test_targets_strings_are_refused_with_the_grammar():
    context = ToolContext()
    context.pool.allocate(2, "dense", "d2")
    apply_gate = _tool(context, "vqubit_apply_gate")["handler"]
    with pytest.raises(ValueError) as error:
        apply_gate({"gate": "h", "targets": "everything"})
    assert "range(a,b)" in str(error.value)


# ---------------------------------------------------------------------------
# U5 -- the symbolic modulus
# ---------------------------------------------------------------------------


def test_percent_parses_and_evaluates():
    """D24: the tokeniser dropped ``%``, so ``(x*y) % p`` never parsed."""
    expression = sym.parse("(x * y) % p")
    assert expression.op == "mod"
    assert expression.variables() == ["p", "x", "y"]
    assert sym.evaluate(expression, {"x": 7, "y": 9, "p": 11}) == 8


def test_modulus_survives_a_text_round_trip():
    text = sym.to_text(sym.parse("(x * y) % p"))
    assert sym.parse(text) == sym.parse("(x * y) % p")


def test_the_derivative_parses_back_and_matches_finite_differences():
    """D19: the derivative used to be printed in a language the parser rejects."""
    derivative = sym.diff(sym.parse("(x * y) % p"), "x")
    reparsed = sym.parse(sym.to_text(derivative))
    assert reparsed == derivative

    # Below the modulus the reduction does not wrap, so the derivative of the
    # lift is the analytic answer and a finite difference of the *original*
    # expression must reproduce it.
    original = sym.parse("(x * y) % p")
    for x in (1.0, 2.5, 4.0, 7.25):
        point = {"x": x, "y": 3, "p": 1000}
        step = 1e-6
        left = sym.evaluate(original, {**point, "x": x - step})
        right = sym.evaluate(original, {**point, "x": x + step})
        finite = (right - left) / (2 * step)
        assert abs(finite - sym.evaluate(reparsed, point)) < 1e-4


# ---------------------------------------------------------------------------
# U6 -- the quota model
# ---------------------------------------------------------------------------


def test_pool_reset_frees_the_units_and_returns_them():
    """D25: the session ceiling filled up and nothing could release it."""
    pool = VQubitPool("gate")
    pool.allocate(1000, "uniform_product", "u")
    released = pool.reset()
    assert released["units"] == 1000
    assert released["groups"] == 1
    assert pool.total_units == 0
    # The same block can be allocated again after the release.
    assert pool.allocate(1000, "uniform_product", "u2").length == 1000


def test_pool_reset_is_a_tool():
    context = ToolContext()
    context.pool.allocate(16, "dense", "d16")
    reset = _tool(context, "vqubit_pool_reset")["handler"]
    result = reset({})
    assert result["released"]["units"] == 16
    assert result["pool"]["quota"]["remaining_units"] == VQubitPool.MAX_UNITS


def test_the_quota_refusal_names_the_release():
    quotas = QuotaManager()
    quotas.max_total_units = 1000
    with pytest.raises(Exception) as error:
        quotas.check_units({"count": 10}, 995)
    message = str(error.value)
    assert "vqubit_pool_reset" in message
    assert "VQUBIT_MAX_TOTAL_UNITS" in message


def test_pool_describe_reports_headroom():
    pool = VQubitPool("gate")
    pool.allocate(5, "dense", "d5")
    quota = pool.describe()["quota"]
    assert quota["max_total_units"] == VQubitPool.MAX_UNITS
    assert quota["remaining_units"] == VQubitPool.MAX_UNITS - 5


# ---------------------------------------------------------------------------
# U8 -- the probability triple
# ---------------------------------------------------------------------------


def test_probability_is_labelled_exact_on_a_dense_backend():
    context = ToolContext()
    group = context.pool.allocate(1, "dense", "d1")
    context.engine.h(context.pool.qubit(group.start))
    tool = _tool(context, "vqubit_probability_of_one")["handler"]
    result = tool({"index": group.start})
    assert result["label"] == "exact"
    assert result["exact"] == pytest.approx(0.5)
    assert result["sampled"] is None
    assert result["method"]


def test_probability_says_which_number_it_is():
    context = ToolContext()
    group = context.pool.allocate(1, "symbolic", "s1")
    tool = _tool(context, "vqubit_probability_of_one")["handler"]
    result = tool({"index": group.start})
    assert result["label"] in ("exact", "sampled")
    assert (result["exact"] is None) != (result["sampled"] is None)


# ---------------------------------------------------------------------------
# U11 -- actionable refusals
# ---------------------------------------------------------------------------


def test_a_denied_tool_refusal_names_the_tool_the_cause_and_the_remedy():
    refusal = refusal_for("storage_store_block")
    assert refusal["tool"] == "storage_store_block"
    assert "DENIED_TOOL_PREFIXES" in refusal["cause"]
    assert refusal["remedy"]


def test_an_ungranted_tool_refusal_names_the_allowlist():
    # ``interop_to_cirq`` exists in the catalogue but is neither denied by
    # prefix nor granted, which is the case the old refusal could not
    # distinguish from a typo.
    assert not tool_allowed("interop_to_cirq")
    refusal = refusal_for("interop_to_cirq")
    assert "allowlist" in refusal["cause"].lower()
    assert "AGENT_TOOL_ALLOWLIST" in refusal["remedy"]


def test_curve_tools_are_granted_to_agents():
    assert tool_allowed("curve_provenance")
    assert tool_allowed("curve_solve")


def test_the_new_tool_validates_its_own_arguments():
    context = ToolContext()
    entry = _tool(context, "vqubit_pool_reset")
    validate_arguments(entry["inputSchema"], {})
    with pytest.raises(ValueError):
        validate_arguments(entry["inputSchema"], {"count": 1})


# ---------------------------------------------------------------------------
# FIX-A -- a named group is resolved, never silently bypassed
# ---------------------------------------------------------------------------


def test_a_named_group_targets_are_group_local():
    context = ToolContext()
    first = context.pool.allocate(2, "dense", "first")
    second = context.pool.allocate(2, "dense", "second")
    apply_gate = _tool(context, "vqubit_apply_gate")["handler"]

    result = apply_gate({"gate": "x", "group": "second", "targets": [0]})

    assert result["targets"] == [second.start]
    assert context.engine.probability_of_one(context.pool.qubit(second.start)) == 1.0
    assert context.engine.probability_of_one(context.pool.qubit(first.start)) == 0.0


def test_a_typoed_group_errors_instead_of_touching_unit_zero():
    context = ToolContext()
    context.pool.allocate(2, "dense", "real")
    apply_gate = _tool(context, "vqubit_apply_gate")["handler"]

    with pytest.raises(ValueError) as error:
        apply_gate({"gate": "x", "group": "NOPE", "targets": [0]})
    assert "no group named" in str(error.value)
    # Global unit 0 must be untouched: the typo did not mutate anything.
    assert context.engine.probability_of_one(context.pool.qubit(0)) == 0.0


def test_a_slot_outside_the_group_is_refused():
    context = ToolContext()
    context.pool.allocate(2, "dense", "small")
    apply_gate = _tool(context, "vqubit_apply_gate")["handler"]
    with pytest.raises(ValueError) as error:
        apply_gate({"gate": "x", "group": "small", "targets": [9]})
    assert "outside the group" in str(error.value)


# ---------------------------------------------------------------------------
# FIX-E -- one version string
# ---------------------------------------------------------------------------


def test_the_version_is_one_string_everywhere():
    import vqubits
    from vqubits import mcp, mcp_server

    assert vqubits.__version__ == mcp_server.SERVER_INFO["version"]
    assert vqubits.__version__ == mcp.SERVER_INFO["version"]


# ---------------------------------------------------------------------------
# FIX-F -- the ladder's orders are proved, and the 48-bit rung meets the bar
# ---------------------------------------------------------------------------


def test_a_ladder_rung_has_a_prime_order_annihilating_the_generator():
    from vqubits.curve_layer import challenge_curve
    from vqubits.curves import AffinePoint, WeierstrassCurve
    from vqubits.fields import is_prime

    rung = challenge_curve(16)
    curve = WeierstrassCurve(rung["p"], rung["a"], rung["b"])
    generator = AffinePoint(rung["generator"]["x"], rung["generator"]["y"])
    assert is_prime(rung["order"])
    assert rung["provenance"]["order_proof"]["proved"] is True
    assert curve.affine_scalar_multiply(rung["order"], generator) is None


def test_the_48_bit_rung_meets_the_bar_and_is_not_supersingular():
    from vqubits.curve_layer import challenge_curve

    rung = challenge_curve(48)
    block = rung["provenance"]
    assert block["field_bits"] >= 48
    assert block["meets_bar"] is True
    assert block["is_supersingular"] is False
    assert block["order_is_prime"] is True
    assert block["order_proof"]["proved"] is True


def test_secp256k1_carries_a_proved_order():
    from vqubits.curve_layer import secp256k1

    entry = secp256k1()
    block = entry["provenance"]
    assert block["meets_bar"] is True
    assert block["is_supersingular"] is False
    assert block["order_proof"]["proved"] is True


# ---------------------------------------------------------------------------
# FIX-I -- the detector rediscovers structure that was never supplied
# ---------------------------------------------------------------------------


def test_the_detector_rediscovers_the_negation_map_and_the_endomorphism():
    from vqubits.curve_layer import challenge_curve, symmetry

    rung = challenge_curve(16)
    found = symmetry(rung["p"], rung["a"], rung["b"], rung["order"], trials=0)
    assert found["negation_map"]["verified"] is True
    assert found["automorphism_order"] == 6
    assert found["eigenvalue_verified"] is True
    assert found["glv"]["verified"] is True
    assert found["glv"]["max_bits"] < found["glv"]["order_bits"]


# ---------------------------------------------------------------------------
# FIX-J -- exact overlap, labelled exact, cross-checked densely
# ---------------------------------------------------------------------------


def test_family_overlap_is_exact_and_cross_checked():
    context = ToolContext()
    context.pool.allocate(2, "uniform_product", "a")
    context.pool.allocate(2, "uniform_product", "b")
    apply_gate = _tool(context, "vqubit_apply_gate")["handler"]
    overlap = _tool(context, "family_overlap")["handler"]

    same = overlap({"group_a": "a", "group_b": "b"})
    assert same["label"] == "exact"
    assert same["magnitude"] == pytest.approx(1.0)
    if "max_error" in same["cross_check"]:
        assert same["cross_check"]["max_error"] < 1e-12

    apply_gate({"gate": "x", "group": "b", "targets": [0]})
    different = overlap({"group_a": "a", "group_b": "b"})
    assert different["label"] == "exact"
    assert different["magnitude"] == pytest.approx(0.0, abs=1e-12)


# ---------------------------------------------------------------------------
# FIX-K -- the speculative ledger rewinds what it rejects
# ---------------------------------------------------------------------------


def test_time_warp_keeps_one_branch_and_rewinds_the_rest():
    context = ToolContext()
    context.pool.allocate(1, "dense", "qubit")
    warp = _tool(context, "time_warp")["handler"]
    result = warp(
        {
            "group": "qubit",
            "gate": "rx",
            "branches": 5,
            "start": 0.0,
            "stop": 3.141592653589793,
            "desired": 1.0,
            "tolerance": 0.001,
        }
    )
    assert result["kept"] == 1
    assert result["rewound"] == 4
    assert len(result["ledger"]) == 5
    assert result["ledger"][-1]["kept"] is True


# ---------------------------------------------------------------------------
# FIX-D -- a summary refuses when a row's evidence is unreconciled
# ---------------------------------------------------------------------------


def test_reconcile_refuses_a_nan_row_and_reports_no_totals():
    context = ToolContext()
    reconcile = _tool(context, "campaign_reconcile")["handler"]
    result = reconcile(
        {
            "rows": [
                {
                    "id": "X1",
                    "status": "PASS",
                    "ops": float("nan"),
                    "baselines": {"rho": 1, "bsgs": 2},
                }
            ]
        }
    )
    assert result["reconciled"] is False
    assert result["refused"] is True
    assert result["totals"] == {}
    assert any(
        "not a finite number" in problem["problem"]
        for problem in result["problems"]
    )


def test_reconcile_accepts_a_clean_row_and_sums_it():
    context = ToolContext()
    reconcile = _tool(context, "campaign_reconcile")["handler"]
    result = reconcile(
        {
            "rows": [
                {
                    "id": "X2",
                    "status": "CALIBRATION",
                    "ops": 12,
                    "gates": 3,
                    "units": 2,
                }
            ]
        }
    )
    assert result["reconciled"] is True
    assert result["totals"] == {"ops": 12.0, "gates": 3.0, "units": 2.0}
