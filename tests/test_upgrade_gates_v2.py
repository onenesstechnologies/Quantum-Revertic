"""The gate tests for the second upgrade order (U3, U4, U10, FIX-5, D26).

Each test pins one capability that the first 40-key run reported as missing.
The first run's rows were blocked by four things: a unit could not carry code
(U4), a register could not be multiplied modulo a modulus (U10), a Toffoli
could not run on a scalable backend (U3), and a compressed group could not be
promoted back to dense (FIX-5).  On top of those, every session shared one
pool (D26), so a reset in one caller's experiment freed another's groups.
"""

from __future__ import annotations

import numpy as np
import pytest

from vqubits import symbolic as sym
from vqubits.engine import VQEngine
from vqubits.errors import UnsupportedOperation
from vqubits.mcp_tools import ToolContext, build_tool_table
from vqubits.microprogram import (
    BYTECODE_MAGIC,
    MicroProgramRegistry,
    from_bytecode,
    to_bytecode,
)
from vqubits.pool import VQubitPool
from vqubits.reincarnation import reincarnate, supported_migrations


def _tool(context: ToolContext, name: str):
    for entry in build_tool_table(context):
        if entry["name"] == name:
            return entry
    raise AssertionError(f"no tool named {name}")


def _state(engine: VQEngine, group) -> np.ndarray:
    return group.representation.to_dense()


# ---------------------------------------------------------------------------
# U4 -- bytecode
# ---------------------------------------------------------------------------


def test_bytecode_round_trip_is_exact():
    """A body survives the encoding byte for byte, aliases included."""
    body = [
        {"gate": "h", "targets": [0]},
        {"gate": "cnot", "targets": [0, 1]},
        {"gate": "rz", "targets": [1], "params": [0.5]},
        {"gate": "measure", "targets": [1]},
    ]
    data = to_bytecode(body, 2)
    decoded, width = from_bytecode(data)
    assert width == 2
    assert decoded == [
        {"gate": "h", "targets": [0]},
        {"gate": "cx", "targets": [0, 1]},
        {"gate": "rz", "targets": [1], "params": [0.5]},
        {"gate": "measure", "targets": [1]},
    ]
    # The normalised body re-encodes to exactly the same bytes.
    assert to_bytecode(decoded, width) == data
    assert data.startswith(BYTECODE_MAGIC)


def test_bytecode_refuses_what_it_cannot_represent():
    """A field it cannot store, a name it does not know, a trailing byte."""
    with pytest.raises(ValueError):
        to_bytecode([{"gate": "h", "targets": [0], "note": "lost"}], 1)
    with pytest.raises(ValueError):
        to_bytecode([{"gate": "fredkin", "targets": [0]}], 1)
    data = to_bytecode([{"gate": "h", "targets": [0]}], 1)
    with pytest.raises(ValueError):
        from_bytecode(data + b"\x00")
    with pytest.raises(ValueError):
        from_bytecode(b"XXXX" + data[4:])


def test_bytecode_of_a_template_program():
    """A program instantiated from a template serialises the whole body."""
    registry = MicroProgramRegistry()
    registry.add_template("bell", [{"gate": "h", "targets": [0]},
                                   {"gate": "cx", "targets": [0, 1]}])
    program = registry.instantiate("bell", "bell-1")
    decoded, width = from_bytecode(program.bytecode(2))
    assert decoded == [
        {"gate": "h", "targets": [0]},
        {"gate": "cx", "targets": [0, 1]},
    ]
    assert width == 2


def test_microprogram_bytecode_tools():
    context = ToolContext()
    encode = _tool(context, "microprogram_to_bytecode")["handler"]
    decode = _tool(context, "microprogram_from_bytecode")["handler"]
    encoded = encode({"body": [{"gate": "x", "targets": [0]}], "width": 1})
    assert encoded["encoded"] is True
    assert encoded["round_trip_exact"] is True
    decoded = decode({"hex": encoded["hex"]})
    assert decoded["body"] == [{"gate": "x", "targets": [0]}]
    assert decoded["width"] == 1
    assert decoded["sha256"] == encoded["sha256"]


def test_microprogram_execute_runs_a_bell_circuit():
    context = ToolContext()
    execute = _tool(context, "microprogram_execute")["handler"]
    result = execute(
        {
            "width": 2,
            "body": [
                {"gate": "h", "targets": [0]},
                {"gate": "cx", "targets": [0, 1]},
            ],
        }
    )
    assert result["executed"] is True
    assert result["width"] == 2
    probabilities = result["probability_of_one"]
    assert probabilities[0]["exact"] == pytest.approx(0.5)
    assert probabilities[1]["exact"] == pytest.approx(0.5)
    assert result["engine"]["gates_executed"] == 2


# ---------------------------------------------------------------------------
# U10 -- reversible modular multiplication
# ---------------------------------------------------------------------------


def _prepare_basis(pool: VQubitPool, engine: VQEngine, start: int, width: int, value: int):
    """Put a dense register into |value> with X gates."""
    for bit in range(width):
        if (value >> bit) & 1:
            engine.x(pool.qubit(start + bit))


def _measure_value(pool: VQubitPool, start: int, width: int) -> int:
    """Read a basis register's value by measuring every bit."""
    reader = VQEngine(pool)
    value = 0
    for bit in range(width):
        if reader.measure(pool.qubit(start + bit)):
            value |= 1 << bit
    return value


def test_mod_mul_is_exact_on_a_dense_basis_state():
    pool = VQubitPool("modmul")
    engine = VQEngine(pool)
    width, modulus, multiplier = 8, 251, 7
    group = pool.allocate(width, "dense", "r")
    _prepare_basis(pool, engine, group.start, width, 123)
    engine.mod_mul(
        [pool.qubit(group.start + i) for i in range(width)], multiplier, modulus
    )
    assert _measure_value(pool, group.start, width) == (multiplier * 123) % modulus


def test_mod_mul_undoes_itself_through_the_journal():
    pool = VQubitPool("modmul")
    engine = VQEngine(pool)
    width, modulus, multiplier = 8, 251, 7
    group = pool.allocate(width, "dense", "r")
    _prepare_basis(pool, engine, group.start, width, 200)
    before = _state(engine, group).copy()
    marker = engine.checkpoint()
    engine.mod_mul(
        [pool.qubit(group.start + i) for i in range(width)], multiplier, modulus
    )
    assert not np.allclose(_state(engine, group), before)
    assert engine.rollback(marker) == 1
    assert np.allclose(_state(engine, group), before)


def test_mod_mul_refuses_a_map_that_cannot_be_undone():
    pool = VQubitPool("modmul")
    engine = VQEngine(pool)
    group = pool.allocate(4, "dense", "r")
    register = [pool.qubit(group.start + i) for i in range(4)]
    with pytest.raises(ValueError):
        engine.mod_mul(register, 2, 4)  # 2 is not invertible modulo 4
    with pytest.raises(ValueError):
        engine.mod_mul(register, 3, 64)  # 64 residues do not fit in 4 bits


def test_mod_mul_works_on_a_product_basis_register():
    pool = VQubitPool("modmul")
    engine = VQEngine(pool)
    width, modulus, multiplier = 6, 61, 11
    group = pool.allocate(width, "product", "p")
    _prepare_basis(pool, engine, group.start, width, 42)
    engine.mod_mul(
        [pool.qubit(group.start + i) for i in range(width)], multiplier, modulus
    )
    value = 0
    for bit in range(width):
        if abs(group.representation.vectors[bit, 1]) > 0.5:
            value |= 1 << bit
    assert value == (multiplier * 42) % modulus


def test_mod_mul_refuses_a_superposed_product_register():
    pool = VQubitPool("modmul")
    engine = VQEngine(pool)
    group = pool.allocate(4, "product", "p")
    engine.apply("h", [pool.qubit(group.start)])
    with pytest.raises(UnsupportedOperation):
        engine.mod_mul([pool.qubit(group.start + i) for i in range(4)], 3, 11)


def test_mod_mul_tool_reports_the_inverse():
    context = ToolContext()
    allocate = _tool(context, "vqubit_allocate")["handler"]
    mod_mul = _tool(context, "vqubit_mod_mul")["handler"]
    allocated = allocate({"count": 8, "kind": "dense", "name": "mm"})
    start = context.pool.groups[0].start
    result = mod_mul(
        {"targets": [start + i for i in range(8)], "multiplier": 7, "modulus": 251}
    )
    assert result["width"] == 8
    assert result["inverse_multiplier"] == pow(7, -1, 251)
    assert result["engine"]["gates_executed"] == 1
    assert allocated["group_logical_units"] == 8


# ---------------------------------------------------------------------------
# U3 / FIX-6 -- the Toffoli on a scalable backend
# ---------------------------------------------------------------------------


def test_toffoli_on_product_basis_states_is_the_classical_and():
    pool = VQubitPool("toffoli")
    engine = VQEngine(pool)
    group = pool.allocate(3, "product", "t")
    a, b, c = (pool.qubit(group.start + i) for i in range(3))
    engine.x(a)
    engine.x(b)
    engine.ccx(a, b, c)
    assert abs(group.representation.vectors[2, 1]) > 0.5  # target flipped
    engine.ccx(a, b, c)
    assert abs(group.representation.vectors[2, 1]) < 0.5  # and undone


def test_toffoli_on_product_does_not_flip_for_one_control():
    pool = VQubitPool("toffoli")
    engine = VQEngine(pool)
    group = pool.allocate(3, "product", "t")
    a, b, c = (pool.qubit(group.start + i) for i in range(3))
    engine.x(a)
    engine.ccx(a, b, c)
    assert abs(group.representation.vectors[2, 0]) > 0.5


def test_toffoli_on_a_superposed_product_control_is_refused_with_a_remedy():
    pool = VQubitPool("toffoli")
    engine = VQEngine(pool)
    group = pool.allocate(3, "product", "t")
    a, b, c = (pool.qubit(group.start + i) for i in range(3))
    engine.apply("h", [a])
    with pytest.raises(UnsupportedOperation) as error:
        engine.ccx(a, b, c)
    assert "vqubit_reincarnate" in str(error.value)


# ---------------------------------------------------------------------------
# FIX-5 -- migrations in both directions
# ---------------------------------------------------------------------------


def test_migrations_are_no_longer_one_way():
    entries = supported_migrations()
    pairs = {(entry["from"], entry["to"]) for entry in entries}
    assert ("product", "dense") in pairs
    assert ("uniform_product", "dense") in pairs
    assert ("stabilizer", "dense") in pairs
    assert ("symbolic", "dense") in pairs
    assert ("product", "uniform_product") in pairs
    assert {entry["from"] for entry in entries} != {"dense"}


def test_promote_a_product_group_back_to_dense():
    pool = VQubitPool("promote")
    engine = VQEngine(pool)
    group = pool.allocate(2, "dense", "g")
    # |+> on both qubits is separable, so it can be a product register.
    engine.apply("h", [pool.qubit(group.start)])
    engine.apply("h", [pool.qubit(group.start + 1)])
    _, first = reincarnate(group, "product")
    assert first.faithful is True
    assert group.representation.kind == "product"
    before = group.representation.to_dense()
    _, record = reincarnate(group, "dense")
    assert record.from_kind == "product"
    assert record.faithful is True
    assert group.representation.kind == "dense"
    assert np.allclose(group.representation.amplitudes, before)


def test_a_family_is_not_materialised_by_a_migration():
    pool = VQubitPool("family")
    group = pool.allocate(4, "ghz_family", "ghz")
    with pytest.raises(UnsupportedOperation):
        reincarnate(group, "dense")
    assert group.representation.kind == "ghz_family"


# ---------------------------------------------------------------------------
# D28 / D29 -- symbolic folding and a single rendering
# ---------------------------------------------------------------------------


def test_nested_mod_collapses():
    once = sym.simplify(sym.parse("(x % 7)"))
    twice = sym.simplify(sym.parse("((x % 7) % 7)"))
    assert sym.prove_equal(once, twice)
    assert sym.to_text(twice) == sym.to_text(once)


def test_mod_of_constants_is_evaluated_and_keeps_the_integer():
    simplified = sym.simplify(sym.parse("(500 % 251)"))
    assert simplified.is_const
    assert simplified.value == 500 % 251
    assert isinstance(simplified.value, int)


def test_symbolic_tools_answer_in_parseable_text():
    context = ToolContext()
    simplify = _tool(context, "symbolic_simplify")["handler"]
    parse = _tool(context, "symbolic_parse")["handler"]
    result = simplify({"text": "(x + 1) - (1 + x)"})
    assert result["text"] == "0"
    assert parse({"text": result["text"]})["node_count"] == 1


# ---------------------------------------------------------------------------
# D26 -- one pool and one journal per session
# ---------------------------------------------------------------------------


def test_two_sessions_do_not_share_a_pool():
    from vqubits.mcp_server import ToolRegistry

    registry = ToolRegistry()
    first = registry.call("vqubit_allocate", {"count": 3, "name": "a"}, session_id="a")
    second = registry.call("vqubit_pool_stats", {}, session_id="b")
    assert first["group_logical_units"] == 3
    assert second["logical_units"] == 0
    assert registry.session_count() == 2
    assert registry.context.pool.total_units == 0


def test_a_reset_in_one_session_leaves_the_other_alone():
    from vqubits.mcp_server import ToolRegistry

    registry = ToolRegistry()
    registry.call("vqubit_allocate", {"count": 5, "name": "a4_clock"}, session_id="a")
    registry.call("vqubit_allocate", {"count": 2, "name": "b2_clock"}, session_id="b")
    released = registry.call("vqubit_pool_reset", {}, session_id="a")
    assert released["released"]["units"] == 5
    stats = registry.call("vqubit_pool_stats", {}, session_id="b")
    assert stats["logical_units"] == 2
    assert stats["group_count"] == 1


def test_ending_a_session_releases_its_pool():
    from vqubits.mcp_server import ToolRegistry

    registry = ToolRegistry()
    registry.call("vqubit_allocate", {"count": 4}, session_id="gone")
    assert registry.end_session("gone") is True
    assert registry.session_count() == 0
    assert registry.end_session("gone") is False


# ---------------------------------------------------------------------------
# D30 / D31 / D32 -- the payloads that dropped their own evidence
# ---------------------------------------------------------------------------


def test_teleport_reports_the_fidelity_it_computed():
    context = ToolContext()
    allocate = _tool(context, "vqubit_allocate")["handler"]
    teleport = _tool(context, "vqubit_teleport")["handler"]
    allocate({"count": 3, "kind": "dense", "name": "tp"})
    start = context.pool.groups[0].start
    result = teleport({"sender": start, "receiver": start + 1, "ancilla": start + 2})
    assert "fidelity" in result
    assert result["fidelity"] >= 0.0
    assert result["verified"] is True


def test_allocation_counters_are_scoped():
    context = ToolContext()
    allocate = _tool(context, "vqubit_allocate")["handler"]
    first = allocate({"count": 4, "kind": "uniform_product", "name": "one"})
    second = allocate({"count": 2, "kind": "uniform_product", "name": "two"})
    assert first["group_logical_units"] == 4
    assert second["group_logical_units"] == 2
    assert second["logical_units"] == 6  # the pool, labelled as such
    assert second["counter_scope"]["group_logical_units"] == "this allocation"


def test_the_catalogue_lists_its_own_tool_names():
    context = ToolContext()
    info = _tool(context, "server_info")["handler"]({})
    assert info["tools"] == len(info["tool_names"])
    assert "vqubit_mod_mul" in info["tool_names"]
    assert "microprogram_to_bytecode" in info["tool_names"]



