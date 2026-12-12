"""The tests for the curve layer (FIX-2).

The layer exists because every curve claim made through the MCP wire was
void: nothing on the wire accepted ``p``, ``a``, ``b``, ``G`` or ``Q``.  Each
test below pins one of the properties that make a curve result mean
something -- the order is exact or refused, a supersingular curve is labelled
as one, a supplied order is proved against Hasse's bound or refused, and a
scalar never appears without its provenance block.
"""

from __future__ import annotations

import pytest

from vqubits.curve_layer import (
    BAR_MIN_FIELD_BITS,
    bsgs,
    embedding_degree,
    hasse_bounds,
    order_by_legendre,
    parse_point,
    provenance,
    solve,
)
from vqubits.curves import CurveError, WeierstrassCurve
from vqubits.fields import is_prime
from vqubits.mcp_tools import ToolContext, build_tool_table

#: secp256k1's own parameters -- the curve the endgame is about.
SECP256K1_P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
SECP256K1_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141


def _prime_order_curve(p: int = 1019):
    """A small curve whose order is prime, found by counting and checking."""
    for a in range(1, 4):
        for b in range(1, 20):
            order = order_by_legendre(p, a, b)
            if is_prime(order):
                return p, a, b, order
    raise AssertionError("no prime-order curve found below p")


def test_order_counting_agrees_with_hasse():
    for p, a, b in ((1009, 1, 1), (1013, 2, 3), (10007, 1, 0)):
        counted = order_by_legendre(p, a, b)
        low, high = hasse_bounds(p)
        assert low <= counted <= high, (p, a, b, counted, low, high)


def test_supersingular_family_is_labelled_and_bar_refused():
    # y^2 = x^3 + x over p == 3 mod 4: the family DIRECTIVE 20-KEY used.
    block = provenance(10007, 1, 0)
    assert block["is_supersingular"] is True
    assert block["order"] == 10008
    assert block["trace"] == 0
    assert block["meets_bar"] is False
    assert block["verdict"] == "CALIBRATION"
    assert any("supersingular" in reason for reason in block["reasons"])


def test_prime_order_curve_fails_the_bar_only_for_field_size():
    p, a, b, order = _prime_order_curve()
    block = provenance(p, a, b)
    assert block["order"] == order
    assert block["order_is_prime"] is True
    assert block["is_supersingular"] is False
    assert block["meets_bar"] is False
    assert block["field_bits"] < BAR_MIN_FIELD_BITS
    assert any("below the 48-bit bar" in reason for reason in block["reasons"])


def test_supplied_order_is_proved_against_hasse():
    p, a, b, order = _prime_order_curve()
    # A limit below p forces the supplied-order path instead of counting.
    block = provenance(p, a, b, order, limit=10)
    assert block["order_source"] == "supplied"
    assert block["order_proof"]["proved"] is True
    assert block["order"] == order


def test_wrong_supplied_order_is_refused():
    p, a, b, order = _prime_order_curve()
    with pytest.raises(CurveError):
        provenance(p, a, b, order + 2, limit=10)

def test_solve_round_trip_returns_the_scalar_with_provenance():
    p, a, b, order = _prime_order_curve()
    curve = WeierstrassCurve(p, a, b)
    generator = None
    attempt = 0
    while generator is None and attempt < 50:
        generator = curve.generate_point(0, attempt)
        attempt += 1
    assert generator is not None
    k = 617
    target = curve.affine_scalar_multiply(k, generator)
    assert target is not None
    result = solve(p, a, b, [generator.x, generator.y], [target.x, target.y])
    assert result["k"] == k
    assert result["verified_kG_equals_Q"] is True
    assert result["status"] == "CALIBRATION"
    assert result["provenance"]["order"] == order
    assert result["table_entries"] <= 1 << 22


def test_bsgs_refuses_a_table_above_the_cap():
    p, a, b, order = _prime_order_curve()
    curve = WeierstrassCurve(p, a, b)
    generator = curve.generate_point(0, 0)
    assert generator is not None
    target = curve.affine_scalar_multiply(5, generator)
    with pytest.raises(CurveError):
        bsgs(curve, generator, target, order, cap=4)


def test_off_curve_point_is_refused():
    p, a, b, _ = _prime_order_curve()
    curve = WeierstrassCurve(p, a, b)
    with pytest.raises(CurveError):
        parse_point([0, 0], curve)


def test_embedding_degree_is_the_order_of_p_modulo_r():
    # 3^k == 1 (mod 13) first at k = 3, because 3, 9, 27 == 1.
    assert embedding_degree(3, 13) == 3


def test_secp256k1_is_admitted_and_not_called_supersingular():
    """The one curve that matters is described honestly by the same code.

    Its order is proved by Hasse uniqueness, its trace is non-zero so it is
    ordinary, and it meets the bar.  Nothing here recovers a key.
    """
    block = provenance(SECP256K1_P, 0, 7, order=SECP256K1_N)
    assert block["order"] == SECP256K1_N
    assert block["order_source"] == "supplied"
    assert block["order_proof"]["proved"] is True
    assert block["order_is_prime"] is True
    assert block["is_supersingular"] is False
    assert block["is_anomalous"] is False
    assert block["trace"] != 0
    assert block["field_bits"] == 256
    assert block["meets_bar"] is True


def test_the_curve_tools_are_on_the_wire():
    """FIX-2: the seven tools exist in the table the server publishes."""
    table = build_tool_table(ToolContext())
    by_name = {tool["name"]: tool for tool in table}
    for name in (
        "curve_create",
        "curve_provenance",
        "curve_order",
        "curve_add",
        "curve_mul",
        "curve_solve",
        "curve_list",
    ):
        assert name in by_name, name
    p, a, b, order = _prime_order_curve()
    curve = WeierstrassCurve(p, a, b)
    generator = curve.generate_point(0, 0)
    assert generator is not None
    target = curve.affine_scalar_multiply(11, generator)

    created = by_name["curve_create"]["handler"](
        {"p": p, "a": a, "b": b, "name": "fixture-prime"}
    )
    assert created["provenance"]["order"] == order
    assert created["provenance"]["meets_bar"] is False

    solved = by_name["curve_solve"]["handler"](
        {
            "p": p,
            "a": a,
            "b": b,
            "G": [generator.x, generator.y],
            "Q": [target.x, target.y],
        }
    )
    assert solved["k"] == 11
    assert solved["verified_kG_equals_Q"] is True
    assert solved["provenance"]["order"] == order
    assert solved["status"] == "CALIBRATION"

    listed = by_name["curve_list"]["handler"]({})
    assert listed["count"] >= 1
    assert "fixture-prime" in listed["curves"]
