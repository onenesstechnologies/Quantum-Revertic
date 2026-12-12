# Quantum Revertic -- V-Qubit Architecture

*Research concept: OneNess Technologies, developed with assistance from
ChatGPT.*

This document describes the V-Qubit extension to Quantum Revertic: what the
architecture is, what it can and cannot do, and how each claim in it was
measured.

---

## 1. The idea in one paragraph

A **V-Qubit** is an addressable logical unit backed by a *compressed
mathematical description* of a quantum state, rather than by an enumerated
state vector.  Several V-Qubits share one description when their states are
correlated.  Ten million V-Qubits can therefore be addressed individually at a
cost of a few hundred bytes -- because the description of a GHZ state over ten
million qubits *is* a few hundred bytes.

The point of the architecture is not the count.  The count is the easy part.
The point is that the *kind* of state that compresses determines what can
actually be computed, and the architecture reports that honestly: it separates
"logical units allocated" from "quantum work performed" everywhere.

---

## 2. Layers

```
                    +------------------------------------------+
   agents  --------> |  agents.py    ten supervisory agents,    |
   (ten roles)       |                sandboxes, registry        |
                    +------------------------------------------+
   skills  --------> |  evolution.py seven validation gates,    |
   (self-programming)|               discovery board, rollback   |
                    +------------------------------------------+
   programs ------> |  program.py   symbolic / reversible /     |
   (agent intent)    |               graph / instruction views   |
                    +------------------------------------------+
                    |  engine.py    gates, entanglement,         |
                    |               measurement, checkpoints,    |
                    |               uncomputation, teleportation|
                    +------------------------------------------+
                    |  pool.py      the address space            |
                    +------------------------------------------+
                    |  reps.py      the state backends           |
                    |  stabilizer.py                            |
                    +------------------------------------------+
                    |  symbolic.py expressions, proofs, algebra  |
                    +------------------------------------------+
                    |  fusion.py    fusion + provenance ledger   |
                    |  storage.py   SSD-backed, RAM-bounded      |
                    +------------------------------------------+
```

`mcp.py` exposes the whole thing as MCP tools; `bench.py` and `report.py`
measure it; `cli.py` is the entry point.

---

## 3. The address space

`VQubitPool` holds *groups*: contiguous ranges of V-Qubits that share one
representation.  A `VQubit` handle is a global index; the pool maps it to a
group and a slot with a binary search.

This is what makes ten million units cheap: the pool stores a handful of
groups, not ten million objects.

The consequence is architectural rather than accidental.  Because a group
shares one representation, a gate that would break the shared structure is
*refused* rather than approximated:

| Request | Outcome |
| --- | --- |
| Gate on one qubit of a GHZ family | refused: the family would no longer describe the state |
| CX between two superposed product qubits | refused: that creates entanglement the product backend cannot hold |
| `T` gate on a stabilizer state | refused: `T` is not Clifford |
| CX spanning two groups | refused: the groups must be fused first |

Refusal is the point.  A silent approximation would make the benchmark
numbers meaningless, because the reader could not tell an exact result from a
guessed one.

---

## 4. The state backends

| Backend | Memory | Exact for | Notes |
| --- | --- | --- | --- |
| `DenseState` | `2**n` | any state, `n <= 24` | the reference; the exponential baseline |
| `ProductState` | `2n` | separable states | refuses entangling gates between superposed qubits |
| `UniformProductState` | `O(1) + deviations` | separable states that agree | a uniform background plus a sparse map of exceptions |
| `GHZFamilyState` | `O(1)` | `(|0..0> + e^{i phi} |1..1>)/sqrt(2)` | a genuinely entangled `n`-qubit state in constant memory |
| `BellPairFamilyState` | `O(1)` | a product of Bell pairs | entangled within each pair, independent between pairs |
| `StabilizerState` | `O(n^2)` | Clifford states, `n <= 4096` | exact; see section 5 |
| `SymbolicState` | `O(params)` | families of states | amplitudes are expressions, not enumerations |

### 4.1 Why the constant-memory backends matter

`GHZFamilyState` is not a trick.  It is the exact state

```
|psi> = (|0...0> + e^{i phi} |1...1>) / sqrt(2)
```

for an `n`-qubit register, and the description of that state really is a
single phase and a count.  The parity of the register is deterministic; any
two qubits agree; the state is entangled.  Describing it costs 64 bytes at
`n = 10,000,000`.

What it is *not* is a description of an arbitrary ten-million-qubit state.
The architecture supports families, not the whole space.

---

## 5. The stabilizer backend

A Clifford state is described by `n` commuting generators, each with
eigenvalue `+1`.  Two implementation choices make it trustworthy:

1. **Every Clifford conjugation sign is derived numerically.**  For each
   gate, the engine computes `U P U^dagger` for every Pauli `P` and
   identifies the result by comparison with the four candidates.  There is no
   hand-written sign table to get wrong.

2. **Measurement is group-theoretic, not sign-patching.**  When a
   generator anticommutes with `Z` on the measured qubit, the outcome is
   uniformly random and the generator set is rebuilt: the elements that
   commute with `Z` are kept, the others are multiplied by the anticommuting
   generator, and `(-1)^bit * Z` is added.  When nothing anticommutes, the
   outcome is deterministic and is read off the group element proportional to
   `Z` on that qubit, found by Gaussian elimination over GF(2).

The result is validated against dense simulation and against Cirq's
simulator in the test suite, to a fidelity of 1.000000000000000.

---

## 6. The symbolic engine

`symbolic.py` is a small expression DAG with:

* **canonical polynomial form** -- `x + 1` and `1 + x` normalise to the same
  expression, and like terms are collected.  This is what makes
  `prove_equal` an *identity* test rather than a syntactic one.
* **differentiation** with the chain rule;
* **numeric cross-checks** that report the observed error rather than a
  verdict alone;
* **exact rational linear solving**;
* **complex symbolic amplitudes**, so a continuous family of states is
  described by expressions instead of by enumeration;
* **a text parser**, so an agent can hand over `x^2 + 3*x` and get a DAG back;
* **optional SymPy interoperability** for proof verification.

---

## 7. The engine

`VQEngine` applies gates to V-Qubits, measures them and journals everything,
inheriting Quantum Revertic's two rules: every primitive has an automatic
inverse, and every side effect can be undone.

* **Reversible measurement** -- a measurement snapshots the group's
  representation and journals the restore, so rolling back to a checkpoint
  redraws the same branch.
* **Uncomputation** -- `uncompute(marker)` rewinds the journal, restoring the
  state exactly.  The test suite checks the state *vector*, not just a
  probability.
* **Teleportation** -- the Bell measurement, the feed-forward corrections and
  the received bit are all returned, so the protocol is *checked*, not
  assumed.  The suite runs twenty teleportations and requires twenty
  successes.
* **Reversible addition** -- a ripple-carry adder built from Toffoli and
  CNOT gates.  The carry ancillas are left clean, and the sum is verified
  against integer arithmetic including the overflow bit.

---

## 8. Fusion and provenance

`fusion.py` supports several kinds of fusion, and every one of them writes a
`FusionRecord` into a ledger:

| Kind | Quantum? | Reversible? |
| --- | --- | --- |
| V-Qubit to V-Qubit (tensor product) | yes | yes, verified by digest |
| Operator fusion (matrix composition) | yes | yes |
| Symbolic equation fusion | no | yes |
| Phase-encoded fusion | yes | yes |
| Entropy-weighted fusion order | no (a policy) | n/a |
| Agent to V-Qubit | **no** | yes |

The agent fusion is recorded with `quantum=False`.  That flag exists so that a
report can never mistake "an agent attached a program to a unit" for quantum
work.

Separation is *verified*: the engine takes a digest of each group's
mathematical content before the fusion and recomputes it afterwards, so a
failed reversal is reported rather than hidden.

---

## 9. Storage

`storage.py` is the SSD-backed layer:

* state blocks are written to disk, zlib-compressed when that is smaller;
* a byte-budgeted LRU cache keeps only a bounded amount resident in RAM;
* symbolic graphs are stored as LZMA-compressed blobs;
* checkpoints are written so a run can be resumed;
* the manager **reports which device it actually used**.

On the machine that produced the benchmark report there was **no external
SSD**: only the system drive was mounted.  The report says so, in the
`external_ssd_present` field and in the storage command's output.  The
manager never claims to have used a device that was not there.

---

## 10. The ten agents

| Agent | Responsibility |
| --- | --- |
| Metis | computational strategy |
| Hypatia | symbolic mathematics |
| Euclid | geometric representations |
| Archimedes | numerical engineering |
| Eratosthenes | benchmark analysis |
| Argus | observation and telemetry |
| Hephaestus | implementation and skill development |
| Homer | scientific documentation |
| Hermes | orchestration and coordination |
| Sentinel | independent verification |

Each agent has an isolated workspace, a byte budget, a restricted terminal
(allow-listed commands only, run in its own directory with a timeout) and a
controlled browser that is **offline by default**.  The ten agents share one
append-only experiment registry.

The key measurement: **one agent manages one million V-Qubits with one API
call**, because the agent receives a handle on a shared representation rather
than a million objects.

---

## 11. Self-programming

`evolution.py` runs a proposed skill through seven gates:

1. program generation;
2. static validation (AST policy: no dangerous imports, no `eval`, no
   modification of the pipeline itself);
3. isolated sandbox execution (subprocess, timeout);
4. mathematical invariant testing;
5. independent verification (a *different* agent re-runs the checks; the
   author cannot verify their own proposal);
6. versioned installation (older versions are kept);
7. regression testing with automatic rollback on failure.

The modification depth is bounded, so a proposal cannot modify the pipeline
that is reviewing it.  Discoveries that survive every gate are written to a
persistent discovery board.

---

## 12. What the benchmarks measure

`bench.py` keeps two numbers apart in every row:

* **logical units** -- how many units were addressed.  Cheap.
* **gates executed, measurements, state description bytes** -- how much
  quantum work was done, and what it cost.

The workloads are benign: Bell states, GHZ states, teleportation, reversible
addition and Clifford circuits.  No cryptographic key recovery is performed.

The headline result and its exact scope:

> A GHZ state over **10,000,000 qubits** was held in **64 bytes** of state
> description, and its parity was verified exactly.

And the baseline it is measured against:

> A dense state vector of 22 qubits needs **67,108,864 bytes**; the state
> description grew **1,048,576x** while the qubit count grew **11x**.

---

## 13. What is *not* claimed

This is the section that matters most.

* **Ten million V-Qubits is an architectural target, not a physical
  equivalence.**  The address space holds ten million individually
  addressable units, and the compressed backends describe ten-million-qubit
  *structured* states exactly.  Equivalence to ten million arbitrarily
  entangled physical qubits is **not** established, and no such claim is made
  anywhere in this implementation.

* **Logical units are never reported as quantum computation.**  Every report
  row separates the two.

* **Arbitrary states still cost `2**n`.**  The dense baseline curve in the
  report is the measurement of that wall.

* **The stabilizer backend does not reach ten million qubits.**  Its tableau
  is `O(n^2)` bytes, so it stops at 4096.  The `O(1)` backends reach the
  large scales only for the families they describe.

* **The agents are local programs, not language models.**  They implement the
  QAC LAB division of labour as deterministic roles with sandboxes and
  budgets.  No model provider is contacted, and the API-call counter measures
  tool invocations, not completions.

* **The controlled self-programming and dynamic representation switching are
  classical control-plane features.**  They change how a state is *described*
  and *scheduled*; they are not physical properties of a quantum device.

* **No quantum advantage is claimed.**  The comparison here is between
  simulation strategies on a classical host.

---

## 14. The campaign layer

The 0.2.0 campaign sits above the engine and below the report:

```
    campaign/records.py    the ten required fields, as a dataclass
    campaign/context.py    the seed, the pool, the engine and the storage
    campaign/phase1..4.py  the forty techniques
    campaign/runner.py     the assignment, the execution and the measurement
    campaign/board.py      the discovery board and its categories
    campaign/charts.py     SVG charts, written by hand
    campaign/report.py     the forty documents, the JSON and the charts
```

Two rules govern the layer.

**The record is complete or the technique did not run.**  The ten
required fields are constructor arguments, so a technique cannot forget
one: a missing argument is a ``TypeError`` at import time rather than a
blank cell in a report.

**A compressed description is never counted as a computation.**  The
campaign keeps ``logical_units`` apart from ``gates_executed`` and from
``operations_completed`` everywhere, exactly as the rest of the project
does.  Technique 21 describes ten million logical units in 64 bytes and
runs no gate at all; the record says both things.

### The assignment

Each of the ten agents is given four techniques, written out in
``campaign/runner.py`` so that the balance is visible rather than
emergent.  The capability router still records the routing in the
shared experiment registry, and where the two disagree the disagreement
is recorded too.

### The categories

The board keeps five categories apart, because "the campaign confirmed
something" and "the campaign discovered something" are different claims:

| Category | What it means |
| --- | --- |
| `discovery` | a result a second, independent implementation confirmed |
| `established` | a technique that confirmed something already known |
| `observation` | numerical evidence that was not turned into a proof |
| `unproven hypothesis` | a technique that did not settle its question |
| `defect` | a fault in the implementation that an experiment exposed |

Nothing reaches the `discovery` category by being new.  It reaches it by
being verified twice.

---

## 15. Running it

```bash
python -m vqubits self-test          # 21 built-in checks
python -m pytest tests -q            # 51 automated tests
python -m vqubits bench --report docs # the benchmark and its report
python -m vqubits agents             # the ten agents and their cost
python -m vqubits mcp                # the MCP server over stdio
```

The engine needs only `numpy`.  `cirq`, `qiskit` and `sympy` are used by the
test suite and by the optional interop paths, and the engine degrades
gracefully without them.
