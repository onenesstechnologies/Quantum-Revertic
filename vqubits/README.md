# V-Qubits

Agent-managed virtual qubits for Quantum Revertic.

A **V-Qubit** is an addressable logical unit backed by a *compressed
mathematical description* of a quantum state rather than by an enumerated
state vector.  Several V-Qubits share one description when their states are
correlated.

```python
from vqubits import VQubitPool, VQEngine

pool = VQubitPool("demo")
group = pool.allocate(10_000_000, "ghz_family", name="ghz")
engine = VQEngine(pool, seed=7)

q = pool.qubit(group.start + 9_999_999)     # the ten-millionth unit
engine.sample([q], 8)                       # read it without disturbing it
print(pool.state_description_bytes())       # 64
```

## The rule that matters

**Logical units allocated are never quantum computation.**  The engine keeps
the two apart in every counter:

| Counter | Meaning |
| --- | --- |
| `logical_units` | units addressed (cheap) |
| `gates_executed` | gates actually run |
| `measurements` | measurements actually run |
| `state_description_bytes` | size of the mathematical description |

A GHZ state over 10,000,000 qubits is held in 64 bytes and its parity is
verified exactly.  That is a real result about a *structured* state; it is
not a claim about 10,000,000 physical qubits, and an arbitrary `n`-qubit
state still costs `2**n` amplitudes.

## What is here

| Module | Purpose |
| --- | --- |
| `symbolic.py` | expression DAG, identity proofs, differentiation, parsing |
| `reps.py` | the state backends (dense, product, uniform, GHZ, Bell, symbolic) |
| `stabilizer.py` | an exact Clifford simulator over sparse generator tableaux |
| `pool.py` | the address space: up to ten million addressable units |
| `engine.py` | gates, measurement, checkpoints, uncomputation, teleportation |
| `fusion.py` | fusion with a provenance ledger and verified separation |
| `storage.py` | SSD-backed blocks with a byte-budgeted RAM cache |
| `program.py` | symbolic / reversible / graph / instruction views of a program |
| `agents.py` | the ten supervisory agents, sandboxes, shared registry |
| `evolution.py` | the seven-gate self-programming pipeline and discovery board |
| `mcp.py` | an MCP server exposing the engine as tools |
| `bench.py`, `report.py` | the progressive benchmarks and the report |
| `cli.py` | the command line |

## Running it

```bash
python -m vqubits self-test          # 21 built-in checks
python -m pytest tests -q            # 51 automated tests
python -m vqubits bench --report docs # the benchmark, and the report it writes
python -m vqubits agents             # the ten agents and their cost
python -m vqubits storage            # which device the storage layer is using
python -m vqubits mcp                # the MCP server over stdio
```

## Dependencies

`numpy` is required.  `cirq`, `qiskit` and `sympy` are optional: the test
suite uses Cirq and Qiskit as independent references, and SymPy is used for
proof verification.  The engine degrades gracefully without them.

## Documentation

* `docs/ARCHITECTURE.md` -- the architecture and its limits.
* `docs/VQUBIT_BENCHMARK.md` -- the measured results.
* `skills/vqubit/SKILL.md` -- the installable agent skill.
