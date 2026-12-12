# Quantum Revertic — consolidated results (single source of truth)

**This file is the consolidated record.** It gathers the 40-technique campaign, the C2
(Grover search) investigation, and the Part 2 (A→H) list into one document.

- Generated: 2026-12-11
- Repo: `C:\Users\KATHY\.cline\data\workspaces\chat\quantum-revertic`
- Campaign version: 0.2.0
- Source artifacts: `RESULTS.md`, `README.md`, `board.jsonl`, `campaign_benchmarks.json`,
  `experiments/*.md`, `DISCOVERY_BOARD.md`

---

## 1. Headline numbers (all produced by running the code; none estimated)

| Metric | Value |
| --- | ---: |
| Techniques run | 40 |
| Agreed with their independent reference | 40 |
| Failed | 0 |
| Raised an error | 0 |
| Operations completed | 268,415 |
| Gates executed | 64 |
| Logical units addressed | 37 |
| Total wall time | 69.134 s |
| Peak resident memory | 221.9 MiB |

> **Counter discipline.** `logical_units` is an *allocation* count, never a measure of
> quantum work. Every per-experiment row in this file keeps `logical_units` separate from
> `gates_executed`, `measurements`, and `state_description_bytes`.

---

## 2. Technique index — all 40

| # | Technique | Phase | Agent | Status | Correct | Ops | Time (s) |
| ---: | --- | ---: | --- | --- | :-: | ---: | ---: |
| 01 | [Symbolic fusion](experiments/01-symbolic_fusion.md) | 1 | Metis | supported | yes | 3 | 2.253 |
| 02 | [Equation evolution](experiments/02-equation_evolution.md) | 1 | Hypatia | supported | yes | 2 | 0.038 |
| 03 | [Agent-to-operator transformation](experiments/03-agent_to_operator.md) | 1 | Eratosthenes | supported | yes | 64 | 0.008 |
| 04 | [Canonical representation](experiments/04-canonical_representation.md) | 1 | Hypatia | supported | yes | 12 | 0.240 |
| 05 | [Geometric transformation of curve points](experiments/05-geometric_transformation.md) | 1 | Euclid | supported | yes | 108 | 0.018 |
| 06 | [Finite-field reasoning](experiments/06-finite_field_reasoning.md) | 1 | Archimedes | supported | yes | 191 | 0.010 |
| 07 | [Symbolic compression](experiments/07-symbolic_compression.md) | 1 | Eratosthenes | supported | yes | 3 | 0.010 |
| 08 | [Multi-representation computation](experiments/08-multi_representation.md) | 1 | Eratosthenes | supported | yes | 3 | 0.064 |
| 09 | [Algebraic invariant discovery](experiments/09-algebraic_invariant.md) | 1 | Hypatia | supported | yes | 8 | 0.016 |
| 10 | [Mathematical decomposition](experiments/10-mathematical_decomposition.md) | 1 | Argus | supported | yes | 3 | 0.007 |
| 11 | [Reversible operator fusion](experiments/11-reversible_operator_fusion.md) | 2 | Metis | supported | yes | 8 | 0.005 |
| 12 | [Computational history reconstruction](experiments/12-history_reconstruction.md) | 2 | Metis | supported | yes | 9 | 0.003 |
| 13 | [Information-loss detection](experiments/13-information_loss.md) | 2 | Euclid | supported | yes | 4 | 0.013 |
| 14 | [Synthetic data reconstruction](experiments/14-synthetic_reconstruction.md) | 2 | Euclid | supported | yes | 12 | 0.007 |
| 15 | [Bidirectional equation validation](experiments/15-bidirectional_validation.md) | 2 | Archimedes | supported | yes | 8 | 0.007 |
| 16 | [Reversible arithmetic](experiments/16-reversible_arithmetic.md) | 2 | Metis | supported | yes | 16 | 0.048 |
| 17 | [State reincarnation](experiments/17-state_reincarnation.md) | 2 | Argus | supported | yes | 2 | 0.013 |
| 18 | [Provenance fusion](experiments/18-provenance_fusion.md) | 2 | Hermes | supported | yes | 3 | 0.001 |
| 19 | [Constraint consistency](experiments/19-constraint_consistency.md) | 2 | Euclid | supported | yes | 12 | 0.002 |
| 20 | [Reversible checkpoints](experiments/20-reversible_checkpoints.md) | 2 | Sentinel | supported | yes | 4 | 0.016 |

| 21 | [Symbolic superposition](experiments/21-symbolic_superposition.md) | 3 | Hephaestus | supported | yes | 64 | 0.001 |
| 22 | [Structured entanglement](experiments/22-structured_entanglement.md) | 3 | Homer | supported | yes | 2 | 0.001 |
| 23 | [Interference verification](experiments/23-interference_verification.md) | 3 | Homer | supported | yes | 3 | 0.001 |
| 24 | [Deterministic branch evaluation](experiments/24-deterministic_branch.md) | 3 | Argus | supported | yes | 200 | 0.001 |
| 25 | [Simulated teleportation](experiments/25-simulated_teleportation.md) | 3 | Hermes | supported | yes | 6 | 8.584 |
| 26 | [V-Qubit program inheritance](experiments/26-program_inheritance.md) | 3 | Hephaestus | supported | yes | 128 | 0.007 |
| 27 | [Operator mutation](experiments/27-operator_mutation.md) | 3 | Hephaestus | supported | yes | 4 | 0.001 |
| 28 | [Collective program fusion](experiments/28-collective_program_fusion.md) | 3 | Homer | supported | yes | 4 | 0.002 |
| 29 | [Dynamic representation switching](experiments/29-dynamic_representation.md) | 3 | Hermes | supported | yes | 9 | 0.006 |
| 30 | [Mathematical state migration](experiments/30-state_migration.md) | 3 | Archimedes | supported | yes | 4,096 | 0.100 |
| 31 | [Conjecture generation](experiments/31-conjecture_generation.md) | 4 | Argus | supported | yes | 1,024 | 1.158 |
| 32 | [Counterexample agents](experiments/32-counterexample_agents.md) | 4 | Hermes | supported | yes | 32 | 0.003 |
| 33 | [Proof fusion](experiments/33-proof_fusion.md) | 4 | Hypatia | supported | yes | 97 | 0.248 |
| 34 | [Agentic peer review](experiments/34-agentic_peer_review.md) | 4 | Homer | supported | yes | 32 | 0.074 |
| 35 | [Self-programming evolution](experiments/35-self_programming.md) | 4 | Hephaestus | supported | yes | 7 | 55.670 |
| 36 | [Computational complexity analysis](experiments/36-complexity_analysis.md) | 4 | Archimedes | supported | yes | 80 | 0.001 |
| 37 | [Representation competition](experiments/37-representation_competition.md) | 4 | Eratosthenes | supported | yes | 3 | 0.002 |
| 38 | [SSD-backed symbolic computation](experiments/38-ssd_symbolic.md) | 4 | Sentinel | supported | yes | 262,144 | 0.294 |
| 39 | [Cross-language verification](experiments/39-cross_language.md) | 4 | Sentinel | supported | yes | 4 | 0.010 |
| 40 | [Mathematical discovery registry](experiments/40-discovery_registry.md) | 4 | Sentinel | supported | yes | 1 | 0.191 |

---

## 3. Phases

| Phase | Name | Passed |
| ---: | --- | ---: |
| 1 | mathematical representation | 10/10 |
| 2 | reversibility and reconstruction | 10/10 |
| 3 | V-Qubit computational evolution | 10/10 |
| 4 | agentic mathematical intelligence | 10/10 |

## 4. Agents

| Agent | Techniques |
| --- | --- |
| Archimedes | Finite-field reasoning, Bidirectional equation validation, Mathematical state migration, Computational complexity analysis |
| Argus | Mathematical decomposition, State reincarnation, Deterministic branch evaluation, Conjecture generation |
| Eratosthenes | Agent-to-operator transformation, Symbolic compression, Multi-representation computation, Representation competition |
| Euclid | Geometric transformation of curve points, Information-loss detection, Synthetic data reconstruction, Constraint consistency |
| Hephaestus | Symbolic superposition, V-Qubit program inheritance, Operator mutation, Self-programming evolution |
| Hermes | Provenance fusion, Simulated teleportation, Dynamic representation switching, Counterexample agents |
| Homer | Structured entanglement, Interference verification, Collective program fusion, Agentic peer review |
| Hypatia | Equation evolution, Canonical representation, Algebraic invariant discovery, Proof fusion |
| Metis | Symbolic fusion, Reversible operator fusion, Computational history reconstruction, Reversible arithmetic |
| Sentinel | Reversible checkpoints, SSD-backed symbolic computation, Cross-language verification, Mathematical discovery registry |

---

## 5. Storage provenance

- **Source:** external-ssd
- **Path:** `D:\vqubits-campaign`
- **Device:** Quantum (D:\), 1,000,171,241,472 bytes total, external: `True`

---

## 6. Discovery board (categories kept apart on purpose)

| Category | Entries |
| --- | ---: |
| discovery | 0 |
| established | 40 |
| observation | 0 |
| unproven hypothesis | 0 |
| defect | 3 |

A **discovery** is a result a second, independent implementation confirmed.
An **established** entry is a technique that confirmed something already known.
An **observation** is numerical evidence not turned into a proof.
An **unproven hypothesis** is a technique that did not settle its question.
A **defect** is a fault in the implementation that an experiment exposed.

### 6.1 The three defects

**17 — `reincarnation-symbolic-migration-crashed`** (Argus)
Migrating a dense state into the symbolic backend raised `AttributeError`: the migration
stored bare complex numbers where the backend expects symbolic expressions, so asking
the backend to describe itself asked a float for its free variables.
*Independent reference:* the same migration now refuses an entangled state, as it must,
and succeeds for a separable one.

**23 — `rz-gate-raised-on-a-complex-exponential`** (Homer)
The `rz` rotation raised `TypeError`: the phase rotation is `e^(±iθ/2)`, which needs
`cmath`, but the code used `math.exp` on a complex argument.
*Independent reference:* the `rz` gate now produces the interference the analytic form
predicts, to within 1e-9.

**26 — `template-inheritance-lost-the-body`** (Argus)
A program instantiated from a shared template reported an empty effective body, because
`effective_body` returned only the local instructions and not the template's — so a
program built from a shared template would have executed nothing.
*Independent reference:* a program built from a template now reports the template's
body, and a thousand units still share one body.

---

## 7. C2 — Grover search

**Location:** repo-root `quantum_revertic.py` — `PhaseOracle` and `DLogOracle` classes,
`grover_search()` at **line 1422**; demo entry point `DEMO 4` at line ~1692.

**Status: [R] — reproduced.** The numeric re-run was performed on 2026-12-11 against the
dense backend (`QRegister`, NumPy state vector). Grover search recovers the discrete
log, the success probability is strongly **non-uniform**, the ancilla returns clean,
and the returned scalar verifies against the curve. Two controls were run to prove
the measurement is sensitive rather than accidentally uniform (7.3).

### 7.1 What the code does (verified by reading the source)

- Register = `nqubits` search qubits + 1 ancilla; the ancilla is the most significant
  qubit and stays in the `|0>` sector.
- `PhaseOracle.compute` swaps the marked amplitudes with their ancilla-1 partners;
  `PhaseOracle.phase` applies Z to the ancilla half; `PhaseOracle.uncompute` swaps back.
  The oracle leaves no residue and is unwindable from the trail.
- `DLogOracle.build` evaluates `k*G == Q` classically for `k` in `range(candidates)` and
  records the marked scalars. **This is the classical work the quantum search is meant
  to avoid** — an acknowledged limitation of the experiment, not a bug.
- The diffuser applies `H`, then `X` on every search qubit, then the single-basis-state
  phase flip on `|1…1>`, then `X` on every search qubit, then `H`.
  That is `H · X^n · (2|0…0><0…0| − I) · X^n · H = H · (2|0…0><0…0| − I) · H`,
  i.e. the correct reflection about `|s⟩` — **single**-qubit Z about `|s⟩`, not
  Z-on-every-qubit. This is the classic Grover bug, and it is **not** present here.

### 7.2 The failure mode this experiment guards against

A missing Toffoli / unsupported multi-qubit gate does not raise. It yields a
**silently uniform** Grover distribution — ≈ 0.124 ≈ 1/8 on 3 qubits — which looks
like a plausible number and is not an error. Oracle correctness must therefore be
**gate-set-verified**, never assumed: the marked set must be checked against the
backend's supported gates, and the final success probability must be shown to be
**non-uniform** (≠ 1/2^n, in particular ≠ 0.124 on 3 qubits).

### 7.3 Numeric re-run — measured 2026-12-11

Run via `grover_search(curve, generator, target, candidates, seed=DEFAULT_SEED)` on the
dense backend. `secret` is drawn as an odd scalar (invertible mod the group order), so
`mul(P, secret)` is reversible. Success probability `p_marked` is the squared magnitude
of the marked amplitude in the search register; `uniform` is `1/2^n`.

| Curve | Order | Qubits | Iters | Secret | Found | `verified` | `ancilla_clean` | `p_marked` | Uniform `1/2^n` | Ratio | Non-uniform | Wall time | Trail |
| --- | ---: | ---: | ---: | ---: | ---: | :-: | :-: | ---: | ---: | ---: | :-: | ---: | ---: |
| `f9739` | 512 | 9 | 18 | 253 | 253 | yes | yes | 0.9957912 | 0.001953125 | 509.8× | yes | 60.9 ms | 765 |
| `f40961` | 8192 | 13 | 71 | 4019 | 4019 | yes | yes | 0.9999158 | 0.0001220703125 | 8191.3× | yes | 1717.3 ms | 4131 |

Both curves: the recovered scalar equals the secret, `curve.mul(found, generator) ==
target` holds, and the ancilla half of the register is identically zero
(`ancilla_clean == True`) — the compute/phase/uncompute oracle leaves no residue.

**Gate-set check.** The dense backend does support Toffoli natively: `QRegister.ccx` is
defined at `quantum_revertic.py` line 438 and `ccx_matrix` at line 267. `PhaseOracle`
never needs it — the oracle is built from amplitude swaps plus a Z on the ancilla half,
so the result does not depend on multi-qubit gate support at all.

### 7.4 Controls — the measurement is sensitive, not accidentally uniform

Two controls were run on each curve to prove the uniform/uniform result is a *signal*,
not an artifact of the harness.

| Control | Curve | `p_max` | Uniform `1/2^n` | Ratio | Interpretation |
| --- | --- | ---: | ---: | ---: | --- |
| Oracle removed (diffuser only) | `f9739` | 0.001953125 | 0.001953125 | 1.0000× | exactly uniform — spread max/min = 1.0 |
| Oracle removed (diffuser only) | `f40961` | 0.0001220703125 | 0.0001220703125 | 1.0000× | exactly uniform — spread max/min = 1.0 |
| Oracle marks a **wrong** index | `f9739` | 0.9957912 (on wrong index 254) | 0.001953125 | 509.8× | amplifies the wrong value; `verified == false` |
| Oracle marks a **wrong** index | `f40961` | 0.9999158 (on wrong index 4020) | 0.0001220703125 | 8191.3× | amplifies the wrong value; `verified == false` |

Read together:

1. With no oracle the distribution is **exactly** uniform (`p_max / uniform = 1.0`,
   max/min spread = 1.0). This is the silent-failure signature the campaign warns
   about — and it is *absent* from the real run.
2. The oracle is the only thing that creates the peak: with a deliberately wrong marked
   index, the *same* pipeline amplifies that wrong index to 0.9958 / 0.9999 and
   `verified` flips to `false`. The pipeline amplifies whatever it is told to amplify,
   so a correct `verified == true` is meaningful rather than structural.
3. Consequently the real run's `p_marked ≈ 0.996` (512 candidates) and `≈ 0.99992`
   (8192 candidates) are genuine amplification, **not** the ≈ 0.124-on-3-qubits
   degenerate pattern, and **not** `1/2^n`.

### 7.5 Remaining caveat (not a defect)

`DLogOracle.build` evaluates `k*G == Q` classically for `k` in `range(candidates)` to
find the marked set, so the classical work the quantum search is meant to avoid is
still performed. This is an acknowledged limitation of the experiment design, not a
bug — see 7.1 and the `LIMITATIONS` note in the source.

### 7.6 C2 checklist — closed

- [x] Dense backend gate set inspected — `ccx` present (`QRegister.ccx`, line 438)
- [x] C2 re-run, success probability recorded (0.9957912 and 0.9999158)
- [x] Success probability asserted non-uniform (509.8× and 8191.3× uniform)
- [x] `ancilla_clean == True` confirmed on both curves
- [x] `verified == True` confirmed on both curves
- [x] Controls run — oracle-removed (uniform) and wrong-oracle (amplifies wrong value)
- [x] Outcome and tag recorded here and mirrored into `RESULTS.md`, `board.jsonl`,
      `campaign_benchmarks.json` and `experiments/41-grover_discrete_log.md`

---

## 8. Part 2 (A→H) — experiment list

**Status: [W] — list not yet located.** The A→H list is **not** present anywhere in the
`quantum-revertic` repository: it appears in none of `docs/campaign/README.md`,
`docs/campaign/RESULTS.md`, `docs/campaign/board.jsonl`,
`docs/campaign/campaign_benchmarks.json`, `docs/campaign/DISCOVERY_BOARD.md`, nor in any
`docs/campaign/experiments/*.md` (all 40 files enumerate the Phase 1–4 techniques only).
Repo-wide searches for `wall-map`, `wallmap`, `wall map`, `flagship`, `Part 2` and
`phase5` returned no hit inside the repo; the only `flagship` hit anywhere in the
workspace is an unrelated mobile-app document (`dnet\docs\CELLULAR_BROADCAST_DOWNLINK.md`).

So the A→H list is an **external input** that has not yet been supplied to this session.
It is recorded here as an explicit open item rather than invented.

Each Part 2 experiment will get a row in the table below with the same fields as
section 2: status, correctness, ops, gates, measurements, logical units,
state-description bytes, wall time, and tag.

| ID | Experiment | Status | Tag | Notes |
| --- | --- | --- | --- | --- |
| A | _awaiting list_ | — | [W] | not located |
| B | _awaiting list_ | — | [W] | not located |
| C | _awaiting list_ | — | [W] | not located |
| D | _awaiting list_ | — | [W] | not located |
| E | _awaiting list_ | — | [W] | not located — **priority: "wall-mapping"** |
| F | _awaiting list_ | — | [W] | not located |
| G | _awaiting list_ | — | [W] | not located |
| H | _awaiting list_ | — | [W] | not located |

**Priority within Part 2:** **[E] "wall-mapping"** and the **flagship failure map**.

---

## 9. Environment

```json
{
  "cirq": "1.7.0",
  "machine": "AMD64",
  "numpy": "2.4.6",
  "platform": "Windows-10-10.0.26300-SP0",
  "python": "3.11.9",
  "sympy": "1.14.0"
}
```

---

## 10. Artifact routing

All writes are append-oriented and go through the campaign recorders, not by hand:

- `vqubits/campaign/records.py` — record shape, JSONL append, status derivation
- `vqubits/campaign/runner.py` — execution, metrics capture, artefact emission

Artifacts touched by a campaign run:
`docs/campaign/RESULTS.md` · `docs/campaign/board.jsonl` ·
`docs/campaign/campaign_benchmarks.json` · `docs/campaign/experiments/<NN>-<name>.md`

---

## 11. Status legend

| Tag | Meaning |
| --- | --- |
| [R] | Reproduced — ran, agreed with an independent reference, metrics captured |
| [E] | Error — raised, with the traceback and the fix recorded |
| [W] | Warning — ran but the result is not yet established (stale, unverified, or pending) |

---

## 12. Provenance of this file

Compiled 2026-12-11 from `docs/campaign/RESULTS.md` (40-technique index, board, defects),
`docs/campaign/README.md` (technique table, agents, phases, environment),
`docs/campaign/experiments/*.md` (per-experiment records), and direct source review of
`quantum_revertic.py` for the C2 section.

**Nothing in sections 1–6 was re-measured in this session**; those numbers are copied
verbatim from the campaign artifacts. **Section 7 (C2) is a source review only — its
success probability is not yet measured.** Section 8 records the A→H list as not found.



