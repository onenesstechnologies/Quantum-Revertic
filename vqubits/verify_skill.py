"""Verify that the examples in the installed skill actually run.

This file is a check, not a deliverable: it executes the code from
``skills/vqubit/SKILL.md`` verbatim.
"""

from __future__ import annotations

import json
import subprocess
import sys


def main() -> int:
    # --- the quick start from SKILL.md -----------------------------------
    from vqubits.pool import VQubitPool
    from vqubits.engine import VQEngine

    pool = VQubitPool("demo")
    group = pool.allocate(10_000_000, "ghz_family", name="ghz")
    engine = VQEngine(pool, seed=7)

    q = pool.qubit(group.start + 9_999_999)
    samples = engine.sample([q], 8)
    print("quick start ok:", samples.shape, pool.state_description_bytes(), "bytes")

    # --- reversibility ---------------------------------------------------
    marker = engine.checkpoint()
    bit = engine.measure(q)
    engine.rollback(marker)
    same = engine.measure(q)
    print("reversibility ok:", bit == same)

    # --- symbolic --------------------------------------------------------
    from vqubits import symbolic as sym

    print(
        "symbolic ok:",
        sym.prove_equal(sym.parse("x + 1"), sym.parse("1 + x")),
        sym.evaluate(sym.diff(sym.parse("x ^ 3"), "x"), {"x": 2.0}),
        sym.check_equal(sym.parse("sin(x)"), sym.parse("sin(x)")),
    )

    # --- agents ----------------------------------------------------------
    from vqubits.agents import AgentFleet

    fleet = AgentFleet()
    managed = fleet.agent("Metis").manage(1_000_000, "uniform_product")
    print("agents ok:", len(managed), "units,", fleet.total_api_calls, "api call(s)")

    # --- fusion ----------------------------------------------------------
    from vqubits.fusion import FusionEngine

    fusion_pool = VQubitPool("fusion-demo")
    fusion = FusionEngine(fusion_pool)
    first = fusion_pool.allocate(2, "dense", name="first")
    second = fusion_pool.allocate(2, "dense", name="second")
    record = fusion.fuse_groups(first, second)
    separation = fusion.separate(record.identifier)
    print("fusion ok:", record.quantum, separation["verified"])

    # --- self-programming ------------------------------------------------
    from vqubits.evolution import EvolutionPipeline, Proposal

    pipeline = EvolutionPipeline()
    result = pipeline.submit(
        Proposal(
            name="my-skill",
            source="def apply(x):\n    return x + 1\n",
            author="Hephaestus",
            invariants=[{"kind": "identity", "left": "x + 1", "right": "1 + x"}],
        )
    )
    print("evolution ok:", len(result["gates"]), "gates")

    # --- the MCP server over a real pipe ---------------------------------
    request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": "vqubit_ghz", "arguments": {"count": 32}},
    }
    completed = subprocess.run(
        [sys.executable, "-m", "vqubits", "mcp"],
        input=json.dumps(request) + "\n",
        capture_output=True,
        text=True,
        timeout=120,
    )
    payload = json.loads(completed.stdout.strip().splitlines()[-1])
    body = json.loads(payload["result"]["content"][0]["text"])
    print("mcp ok:", body["qubits"], "qubits, all_equal =", body["all_equal"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
