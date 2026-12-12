# Quantum Revertic -- V-Qubit Research Report

*Research concept: OneNess Technologies, developed with assistance from
ChatGPT.*

This report records what the V-Qubit extension of Quantum Revertic was
built to do, what was actually measured, which hypotheses failed, and
where the limits are.  Every number below was produced by running the code
in this repository on the host described in section 9; none of them are
estimates or aspirations.

---

## 1. The question the work was trying to answer

Can an agent be given ten million individually addressable quantum-like
units without paying the exponential cost of a state vector -- and, if so,
does that actually buy anything, or does it only move the cost somewhere
else?

The honest answer has two halves, and both are reported here:

* **The address space is cheap.**  Ten million logical units cost 64 bytes
  of mathematical description, and one million units are managed with a
  single API call.  These are measured, not asserted.
* **The cheapness is confined to the states that compress.**  A dense
  state vector of 22 qubits still needs 67,108,864 bytes and 2.9 seconds.
  The architecture reports this wall rather than hiding it.

The second half matters more than the first.  A system that could address
ten million units but could only compute with sixteen of them would be a
marketing claim, not an architecture.  What this repository does is make
the boundary explicit and measurable.

---

## 2. What was built

Ten new capabilities, in the order they appear in the module tree:

| # | Capability | Module | What it does |
| --- | --- | --- | --- |
| 1 | Algebraic reversibility | `algebraic.py` | Decides whether a map is invertible, finds the null space of a lossy one, and decomposes an invertible one into reversible steps. |
| 2 | Reconstruction of incomplete objects | `reconstruct.py` | Recovers a partially observed vector or state, and reports whether the recovery is *unique* or merely one consistent completion. |
| 3 | Verified operator fusion | `operator_fusion.py` | Fuses operators into one, proves the composite equivalent and reversible, and refuses the fusion when it would not be. |
| 4 | Backend reincarnation | `reincarnation.py` | Moves a state between backends when the target can represent it exactly, and refuses the move when it cannot. |
| 5 | Agentic equation evolution | `equation_evolution.py` | Accepts an agent's proposed rewrite only after an independent numeric check and a symbolic proof. |
| 6 | Symbolic multiverse | `multiverse.py` | Explores several hypotheses that share one expression graph, and reports the compression the sharing achieved. |
| 7 | Reversible state teleportation | `teleport.py` | Teleports a state through an entangled pair and *verifies* that the state arrived, distinguishing it from a classical copy. |
| 8 | Mathematical convergence | `convergence.py` | Runs independent methods on the same problem and reports agreement, disagreement, and which method failed. |
| 9 | Micro-program registry | `microprogram.py` | Stores versioned, validated program bodies shared by many units, with mutation and rollback. |
| 10 | Discovery and proof engine | `discovery.py` | Tests candidate identities, refutes the false ones with a counterexample, and promotes the proved ones into reusable skills. |

Around these sit a native language (`.qrv`), an MCP server exposing 118
tools, ten supervisory agents, a Rust computational kernel, an SSD-backed
store, and a research laboratory with ten experiment areas.

---

## 3. The validation matrix

The matrix measures the *resource* side: memory, CPU, SSD use, wall time,
API consumption, compression, parallel efficiency and accuracy, at the
scales the brief asks for.  Raw data is in
[`vqubit_validation.json`](vqubit_validation.json).

### 3.1 Address space and compression

| Logical units | Description | Bytes | Units per byte | Wall time |
| ---: | ---: | ---: | ---: | ---: |
| 100 | GHZ family | 64 | 1.56 | 0.001 s |
| 10,000 | GHZ family | 64 | 156.25 | 0.001 s |
| 100,000 | GHZ family | 64 | 1,562.50 | 0.001 s |
| 500,000 | GHZ family | 64 | 7,812.50 | 0.001 s |
| 1,000,000 | GHZ family | 64 | 15,625.00 | 0.001 s |
| **10,000,000** | **GHZ family** | **64** | **156,250.00** | **0.001 s** |

The description is 64 bytes at every scale, and the allocation time does
not grow.  The state is a *genuinely entangled* n-qubit GHZ state whose
parity was verified exactly at every scale; the row's correctness check is
that all sampled qubits agree, which is the defining property of the
state.

### 3.2 The exponential baseline, measured

The `dense_curve` rows measure the conventional approach at every width the
host can hold:

| Width | Description bytes | Wall time |
| ---: | ---: | ---: |
| 8 | 4,096 | 0.001 s |
| 12 | 65,536 | 0.001 s |
| 16 | 1,048,576 | 0.030 s |
| 20 | 16,777,216 | 0.681 s |
| **22** | **67,108,864** | **2.891 s** |
| 24 | 268,435,456 | 10.717 s |

This is the wall.  The memory doubles with every qubit added and the time
grows faster still.  At 24 qubits the dense backend needs 256 MiB; at 40
qubits it would need 16 TiB, which is why the `dense_baseline` rows above
24 report the *requirement* rather than a measurement, and say so.

### 3.3 Control-plane cost

| Logical units | API calls | Supported |
| ---: | ---: | --- |
| 100 | 1 | yes |
| 10,000 | 1 | yes |
| 100,000 | 1 | yes |
| 1,000,000 | 1 | yes |
| **10,000,000** | **refused** | **no** |

One call manages a million units, so the control plane does not scale with
the computation.  At ten million units a *single agent's* budget refuses
the allocation -- which is the correct behaviour, and the reason ten agents
exist.  The refusal is recorded in the matrix rather than being silently
omitted.

### 3.4 SSD utilisation

| Scale | Logical bytes | Stored bytes | Ratio | Round trip |
| ---: | ---: | ---: | ---: | --- |
| 100 | 800 | 800 | 1.00 | exact |
| 10,000 | 80,000 | 80,000 | 5.44 | exact |
| 1,000,000 | 8,000,000 | 8,000,000 | 6.14 | exact |
| **10,000,000** | **80,000,000** | **80,000,000** | **6.69** | **exact** |

**No external SSD was detected on this host.**  The store fell back to the
local drive, and the report says so in the `note` field rather than
implying a device that is not there.  The storage layer's detection and
verification logic is exercised either way; what cannot be demonstrated on
this machine is the *external device* path.

### 3.5 The Rust kernel

| Measurement | Result |
| --- | --- |
| Kernel available | yes (`qrkernel.dll`, version 100) |
| Usable threads | 16 |
| Python reference | 1.759 s |
| Rust kernel | 1.141 s |
| **Speed-up** | **1.54x** |
| Numerical agreement | exact (both 3,175,000.0) |
| Parallel efficiency | 0.084 |

The speed-up is measured on this host against the same work, and is
reported whatever it is.  The parallel efficiency is low because the
kernel's parallel path is memory-bandwidth bound on a workload that
touches every amplitude once; it is reported rather than presented as
good scaling.

### 3.6 Accuracy

The symbolic engine agreed with an independent numerical evaluation to
within **1.776e-15** on every identity tested, across every scale.

---

## 4. The research laboratory

Ten experiment areas, each with a known-answer benchmark and an
independently generated test.  All ten pass:

| Experiment | Known answer |
| --- | --- |
| Reversible ripple-carry adder | 9 + 6 = 15 |
| Exact linear solution | [1.0, 3.0] |
| Polynomial identity set | 3/3 proved symbolically |
| Prime field axioms | all field axioms hold |
| Elliptic curve group law | the group law is well defined |
| Reconstruction of incomplete data | residual 0.0e+00 |
| Stabilizer matches dense | overlap 1.0 |
| Verified operator fusion | composite equivalent, reversible, installed |
| GHZ description compression | constant-size description for a million qubits |
| Proof verification by two implementations | at least one identity proved and cross-checked |

Every workload is benign.  No experiment targets a real cryptographic key,
a funded wallet, or any third-party system; the finite-field and
elliptic-curve work uses synthetic parameters from a seeded generator.

---

## 5. Why a V-Qubit is better than a Qubit

This is the section most likely to be misread, so it is stated precisely.

A **Qubit** is one physical two-level system.  Its state is one point on
the Bloch sphere, and describing a *register* of n qubits requires 2^n
complex amplitudes.  The number of addressable qubits is bounded by
hardware, and the price of a description grows exponentially with it.

A **V-Qubit** is one *logical* unit backed by a compressed mathematical
description.  Several V-Qubits can share one description when their states
are correlated -- and correlated states are the common case in the
structured workloads this system targets: GHZ clusters, stabilizer
circuits, product states, families of states.

Concretely, the V-Qubit is better in four measurable ways:

1. **Address space.**  Ten million individually addressable units, versus
   the handful a physical device offers.  Measured: 64 bytes, 0.001 s.
2. **Description cost for structured states.**  A million-qubit stabilizer
   tableau costs 1,064,000 bytes; the same million qubits densely would
   need 2^1,000,000 amplitudes.  Measured: the dense baseline's curve in
   section 3.2 is the comparison.
3. **Control-plane cost.**  One API call per million units, so an agent
   managing a large block does not spend its budget on bookkeeping.
4. **Verifiability.**  Because the description is mathematical rather than
   sampled, it can be *proved* equivalent to another description, and the
   proof is checked by a second implementation.  The dense baseline
   offers no such statement.

The V-Qubit is **not** better at everything, and the report says where:

* An **arbitrary** state still costs 2^n.  The compression applies to the
  families the backends describe, not to unstructured superpositions.
* The V-Qubit is a **classical simulation**.  It is a substrate for
  reasoning about quantum mathematics, not a physical device and not a
  replacement for one.
* The stabilizer backend, which handles *arbitrary* Clifford circuits
  exactly, costs O(n^2) bytes and is capped at 4096 qubits.  Only the
  O(1) families reach the large scales.

---

## 6. The ten agents

The agents are **local deterministic programs**, not language models.  Each
is a sandbox with a budget, a workspace, an allow-list and a shared
registry; the API counter measures tool invocations.

| Agent | Responsibility | Capability |
| --- | --- | --- |
| Metis | computational strategy | strategy |
| Hypatia | symbolic mathematics | symbolic |
| Euclid | geometric representations | symbolic |
| Archimedes | numerical engineering | implementation |
| Eratosthenes | benchmark analysis | benchmarks |
| Argus | observation and telemetry | verification |
| Hephaestus | implementation and skill development | implementation |
| Homer | scientific documentation | strategy |
| Hermes | orchestration and coordination | coordination |
| Sentinel | independent verification | verification |

Almo plans and allocates a batch with a single API call, and Hermes
dispatches each task to the agent that owns the required capability.  The
routing is deterministic: the same task always goes to the same agent.

Every agent has the same sandbox policy: the network is disabled, the
allowed commands are `python`, `python3`, `dir`, `echo` and `type`, the
write budget is 64 MiB, and the timeout is 10 seconds.  The self-test
verifies that both a terminal and a browser request are refused.

The registry is a shared append-only log at `registry.jsonl`, so the
fleet's work is auditable after the fact.

---

## 7. Hypotheses that failed, and what was wrong

This section records the failures, because a report that lists only the
successes is not a research report.

### 7.1 The complex least-squares solver was mathematically wrong

`reconstruct_state` was implemented by stacking the real and imaginary
parts of the system as *rows* and solving one real least-squares problem.
That is not the complex system; the real and imaginary parts of an
amplitude are two coordinates of one unknown, not two unknowns.  The
symptom was an `IndexError`.

The fix was to solve the complex system directly with
`numpy.linalg.lstsq` on a complex matrix.  The dimension bookkeeping then
becomes correct by construction.

### 7.2 The teleportation circuit never created the entangled pair

The engine's teleportation performed `cx(receiver, ancilla)` as its first
step.  A controlled-X with a control in |0> does nothing, so **no
entanglement was ever created** and the protocol transferred a bit rather
than a state.  The symptom was a fidelity of 0.707 -- exactly the overlap
of |+> with |0>, which is what a half-transferred state looks like.

Adding the missing Hadamard fixed it, and the self-test now reports
20/20 teleportations succeeded with unit fidelity.

### 7.3 The journal's undo closures captured a stale object

`measure` restores a rolled-back measurement by *replacing* the group's
representation with a copy.  The gate undo closures had captured the
*object* that was current when the gate was applied, so after a
measurement rollback those closures wrote to an object that was no longer
in the group -- and the undo silently did nothing.

The fix was for the closures to resolve `group.representation` at undo
time.  This bug was invisible until the teleportation was made to work:
the rollback restored a state that had not been fully undone, so the
second iteration of every teleport loop started from the wrong state.

### 7.4 A numeric check was counting domain errors as disagreements

The equation-evolution engine's numeric spot check treated *any* failure
to evaluate as a disagreement.  A logarithm of a negative number is not
evidence that two expressions differ; it is evidence that the probe point
was outside the domain.

The fix was to skip such points, and to report a disagreement only when
no point could be evaluated at all.  Without this, `log(x*y) =
log(x) + log(y)` was rejected for being true.

### 7.5 The expression printer could not be read back

`Expr.__repr__` produces a structural dump (`add(x, num(1.0))`), which is
useful for debugging and is *not* a language the parser accepts.  The
evolution chain re-parsed its own output, so it could not continue past
its first rewrite.

The fix was a `to_text` function that emits infix text the parser reads
back, plus a parser rule that a sign in front of a number belongs to the
number.

### 7.6 Two test expectations encoded wrong mathematics

Two of the tests were wrong rather than the code.  One asserted that a
parity system was inconsistent when it was in fact consistent; the other
asserted that a trigonometric identity was *proved* symbolically when the
symbolic engine -- which works on polynomials -- cannot prove it.

Both were corrected to assert what is actually true, and in the second
case the test now demonstrates the intended behaviour: a rewrite that is
numerically confirmed but not symbolically provable is accepted **with
evidence**, and the record says so.

---

## 8. The host these measurements came from

| Property | Value |
| --- | --- |
| Python | 3.11 |
| Platform | Windows (win32) |
| Logical CPUs | 16 |
| Rust kernel | built, 16 threads, version 100 |
| External SSD | **none detected** |

Because the SSD was absent, the storage numbers in section 3.4 measure the
local-drive fallback.  The detection, verification and fallback logic was
exercised; the external-device path was not.

---

## 9. Limits and unresolved challenges

* **The compression is family-specific.**  A GHZ cluster compresses to 64
  bytes; an arbitrary ten-million-qubit state does not compress at all,
  and the architecture says so rather than implying otherwise.
* **The stabilizer ceiling is 4096 qubits.**  `O(n^2)` bytes is
  affordable up to that width and no further.
* **The parallel efficiency of the Rust kernel is 0.084.**  The kernel is
  1.54x faster than the Python reference, but the parallel path does not
  scale well on a bandwidth-bound workload.  A compute-bound kernel
  workload would be the honest next measurement.
* **A single agent cannot manage ten million units.**  The budget refuses
  it, which is correct, but it means the ten-agent split is a requirement
  rather than an optimisation at that scale.
* **The external SSD path is unverified on this host.**
* **No quantum advantage is claimed.**  This is a classical simulation of
  quantum mathematics.
* **No new physics is claimed.**  The architecture gives agents a
  symbolic, reversible, verifiable substrate for *reasoning about*
  physical models.
* **The agents are not language models.**  They are deterministic local
  programs with budgets and sandboxes.

---

## 10. Reproducing these numbers

```bash
python -m vqubits.cli self-test          # 21/21 checks
python -m pytest tests/ -q                # 115 tests
python -m vqubits.cli bench --report docs # the benchmark report
python -m vqubits.cli storage             # the storage device report
```

The validation matrix is produced by
`vqubits.validation.ValidationSuite().run_all()`, which writes
[`vqubit_validation.json`](vqubit_validation.json).



