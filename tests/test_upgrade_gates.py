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
