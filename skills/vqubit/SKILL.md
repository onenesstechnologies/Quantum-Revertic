---
name: vqubit
description: Use Quantum Revertic V-Qubits - agent-managed virtual qubits backed by compressed mathematical representations (GHZ families, Bell pairs, Clifford stabilizer states, symbolic amplitudes). Use when building or benchmarking quantum computations that need many addressable logical units, reversible measurement, uncomputation, teleportation, reversible arithmetic, symbolic proof of quantum identities, or an auditable distinction between logical-unit allocation and actual quantum work.
---

# The V-Qubit skill

V-Qubits are **logical units backed by a compressed mathematical description**
of a state, not enumerated state vectors.  This skill tells you how to use
them, and -- just as importantly -- what they cannot do.

## The one rule

**Never report logical units allocated as quantum computation.**

The engine keeps the two apart in every counter and every report row:

| Counter | Meaning |
| --- | --- |
| `logical_units` | how many units were addressed.  Cheap. |
| `gates_executed` | how many gates actually ran. |
| `measurements` | how many measurements actually ran. |
| `state_description_bytes` | how big the mathematical description is. |

A GHZ state over 10,000,000 qubits is held in 64 bytes.  That is a real
result about a *structured* state, and it is not a claim about 10,000,000
physical qubits.

## Quick start

```python
from vqubits.pool import VQubitPool
from vqubits.engine import VQEngine

pool = VQubitPool("demo")
group = pool.allocate(10_000_000, "ghz_family", name="ghz")
engine = VQEngine(pool, seed=7)

# Address any unit individually, even the ten-millionth.
q = pool.qubit(group.start + 9_999_999)
samples = engine.sample([q], 8)          # read without disturbing
print(pool.state_description_bytes())     # 64
```

## Picking a representation

| Use | Kind | Why |
| --- | --- | --- |
| any state, small `n` | `"dense"` | the reference; `2**n` amplitudes |
| separable states | `"product"` | `O(n)` memory |
| many identical product qubits | `"uniform_product"` | `O(1)` plus a sparse map of deviations |
| one big entangled register | `"ghz_family"` | `O(1)`; a real entangled `n`-qubit state |
| many entangled pairs | `"bell_pair_family"` | `O(1)` |
| Clifford circuits | `"stabilizer"` | exact, `O(n^2)` bytes, `n <= 4096` |
| continuous families of states | `"symbolic"` | amplitudes are expressions |

## Reversibility

Everything the engine does is journalled, and every gate has an automatic
inverse.

```python
marker = engine.checkpoint()
bit = engine.measure(q)        # collapses
engine.rollback(marker)        # restores the superposition
same = engine.measure(q)       # redraws the SAME branch
```

`engine.uncompute(marker)` is the same operation under the name the
architecture uses.

## Teleportation and reversible arithmetic

```python
outcome = engine.teleport(sender, receiver, ancilla)
assert outcome.success          # checked, not assumed

engine.add_into(target, source, ancillas, carry)   # ripple-carry adder
```

The adder leaves its carry ancillas clean, so it can be uncomputed.

## Symbolic mathematics

```python
from vqubits import symbolic as sym

sym.prove_equal(sym.parse("x + 1"), sym.parse("1 + x"))   # True (an identity)
sym.evaluate(sym.diff(sym.parse("x ^ 3"), "x"), {"x": 2.0})  # 12.0
sym.check_equal(sym.parse("sin(x)"), sym.parse("sin(x)"))   # (True, 0.0)
```

`prove_equal` is an identity test (polynomials are normalised to a canonical
sum-of-products form), not a string comparison.  `check_equal` returns the
observed numerical error as well as the verdict.

## Agents

```python
from vqubits.agents import AgentFleet

fleet = AgentFleet()                      # ten supervisory agents
group = fleet.agent("Metis").manage(1_000_000, "uniform_product")
fleet.total_api_calls                     # 1 -- one call for a million units
```

Each agent has an isolated workspace, a byte budget, an allow-listed
terminal and an offline browser.  The shared registry records every
experiment.

## Fusion with provenance

```python
from vqubits.fusion import FusionEngine

engine = FusionEngine(pool)
record = engine.fuse_groups(first, second)     # quantum=True
engine.separate(record.identifier)              # reverses and VERIFIES
```

Agent fusion is recorded with `quantum=False`; check that flag before
counting anything as quantum work.

## Self-programming

```python
from vqubits.evolution import EvolutionPipeline, Proposal

pipeline = EvolutionPipeline()
result = pipeline.submit(Proposal(
    name="my-skill",
    source="def apply(x):\n    return x + 1\n",
    author="Hephaestus",
    invariants=[{"kind": "identity", "left": "x + 1", "right": "1 + x"}],
))
```

Seven gates: generation, static validation, sandbox execution, invariant
testing, independent verification, versioned installation, regression with
rollback.  The author cannot verify their own proposal.

## What will be refused

These refusals are the point.  Do not work around them; report them.

* A `T` gate on a stabilizer state (not Clifford).
* A CX between two superposed product qubits (creates entanglement).
* A gate on one qubit of a GHZ family (leaves the family).
* A gate spanning two groups (fuse them first).
* A dense state above 24 qubits (the exponential wall).

## Where to look next

* `docs/ARCHITECTURE.md` -- the full architecture and its limits.
* `docs/VQUBIT_BENCHMARK.md` -- the measured results and what they do not
  establish.
* `python -m vqubits self-test` -- 21 built-in checks.
* `python -m vqubits mcp` -- the MCP server, for use as a tool provider.

## Dependencies

`numpy` is required.  `cirq`, `qiskit` and `sympy` are optional: the test
suite uses Cirq as an independent reference, and SymPy is used for proof
verification.  The engine degrades gracefully without them.
