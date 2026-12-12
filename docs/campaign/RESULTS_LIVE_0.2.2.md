# Campaign 0.2.2 — live MCP dispatch of the 40 techniques

**This file records a live run, not an estimated one.** Every row below was produced by a
single `campaign_run` call over the MCP tool layer against the running server, one technique
at a time, in numeric order, with no local engine path used for any claim.

- Date: 2026-12-12
- Server: `quantum-revertic-vqubits`, version **0.2.2**, **146** tools, 23 tool groups
- Commit under test: `f6aa363` (*Add the exact-order ladder, structure radar and reconciling
  summary (0.2.2)*), `HEAD == origin/main`, working tree clean
- Dispatch mode: sequential (`campaign_run` 1 → 40), then `campaign_summary`, then
  `campaign_board`

---

## 1. Headline numbers (all from the engine's own counters)

| Metric | Value |
| --- | ---: |
| Techniques run | 40 |
| Supported / passed | **40** |
| Failed | 0 |
| Errored | 0 |
| Operations completed | **268,415** |
| Gates executed | **64** |
| Measurements | 21 |
| Logical units addressed (pool) | **37** |
| Total in-engine elapsed | 1.535 s |
| Peak resident memory | 253.2 MiB (265,498,624 B) |
| Bytes written to the storage device | 309,349 |

Per phase: **10/10, 10/10, 10/10, 10/10**.

### Reconciliation (the arithmetic closes exactly)

| Check | Result |
| --- | --- |
| Sum of the 40 rows' `operations_completed` | 397 + 78 + 4,516 + 263,424 = **268,415** = summary ✔ |
| Sum of the 40 rows' `gates_executed` | 6 + 39 + 2 + 3 + 1 + 8 + 5 = **64** = summary ✔ |
| Sum of the 40 rows' `logical_units` (excluding row 21) | 3 + 13 + 2 + 4 + 2 + 5 + 2 + 6 = **37** = summary ✔ |
| Agents used | 10, four techniques each, 4 + 4 + 4 + 4 + 4 + 4 + 4 + 4 + 4 + 4 = 40 ✔ |
| Reproducibility against the archived 0.2.0 record | `docs/campaign/ALL_RESULTS.md` reports **268,415 ops / 64 gates / 37 units** — identical ✔ |

**One deliberate exclusion, stated rather than hidden.** Row 21 (`symbolic_superposition`)
reports `logical_units: 10,000,000`, but the summary's `total_logical_units` is 37. The ten
million is a *description* of a GHZ family held in 64 bytes — it was never allocated on the
pool and no gate was executed on it. The summary counts pool allocations, so it excludes it.
That is the correct accounting, and it is why the sum closes at 37 and not at 10,000,037.


---

## 2. Per-technique rows (as returned, not re-derived)

`ops` = `operations_completed`; `g` = `gates_executed`; `u` = `logical_units`; `m` = `measurements`.

### Phase 1 — mathematical representation (10/10)

| # | Technique | Agent | ops | g | u | m | s | Verdict |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | Symbolic fusion | Metis | 3 | 0 | 0 | 0 | 0.691 | supported |
| 2 | Equation evolution | Hypatia | 2 | 0 | 0 | 0 | 0.018 | supported |
| 3 | Agent-to-operator transformation | Eratosthenes | 64 | 0 | 0 | 0 | 0.001 | supported |
| 4 | Canonical representation | Hypatia | 12 | 0 | 0 | 0 | 0.125 | supported |
| 5 | Geometric transformation of curve points | Euclid | 108 | 0 | 0 | 0 | 0.002 | supported |
| 6 | Finite-field reasoning | Archimedes | 191 | 0 | 0 | 0 | 0.004 | supported |
| 7 | Symbolic compression | Eratosthenes | 3 | 0 | 0 | 0 | 0.003 | supported |
| 8 | Multi-representation computation | Eratosthenes | 3 | 0 | 0 | 0 | 0.021 | supported |
| 9 | Algebraic invariant discovery | Hypatia | 8 | 0 | 0 | 0 | 0.005 | supported |
| 10 | Mathematical decomposition | Argus | 3 | 0 | 0 | 0 | 0.002 | supported |

### Phase 2 — reversibility and reconstruction (10/10)

| # | Technique | Agent | ops | g | u | m | s | Verdict |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 11 | Reversible operator fusion | Metis | 8 | 0 | 0 | 0 | 0.004 | supported |
| 12 | Computational history reconstruction | Metis | 9 | 6 | 3 | 3 | 0.001 | supported |
| 13 | Information-loss detection | Euclid | 4 | 0 | 0 | 0 | 0.001 | supported |
| 14 | Synthetic data reconstruction | Euclid | 12 | 0 | 0 | 0 | 0.001 | supported |
| 15 | Bidirectional equation validation | Archimedes | 8 | 0 | 0 | 0 | 0.004 | supported |
| 16 | Reversible arithmetic | Metis | 16 | 39 | 13 | 13 | 0.014 | supported |
| 17 | State reincarnation | Argus | 2 | 2 | 2 | 0 | 0.004 | supported |
| 18 | Provenance fusion | Hermes | 3 | 3 | 4 | 0 | 0.001 | supported |
| 19 | Constraint consistency | Euclid | 12 | 0 | 0 | 0 | 0.000 | supported |
| 20 | Reversible checkpoints | Sentinel | 4 | 1 | 2 | 2 | 0.005 | supported |

### Phase 3 — V-Qubit computational evolution (10/10)

| # | Technique | Agent | ops | g | u | m | s | Verdict |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 21 | Symbolic superposition | Hephaestus | 64 | 0 | 10,000,000¹ | 0 | 0.000 | supported |
| 22 | Structured entanglement | Homer | 2 | 0 | 0 | 0 | 0.000 | supported |
| 23 | Interference verification | Homer | 3 | 0 | 0 | 0 | 0.000 | supported |
| 24 | Deterministic branch evaluation | Argus | 200 | 0 | 0 | 0 | 0.000 | supported |
| 25 | Simulated teleportation | Hermes | 6 | 8 | 5 | 3 | 3.753 | supported |
| 26 | V-Qubit program inheritance | Hephaestus | 128 | 0 | 0 | 0 | 0.001 | supported |
| 27 | Operator mutation | Hephaestus | 4 | 0 | 0 | 0 | 0.000 | supported |
| 28 | Collective program fusion | Homer | 4 | 0 | 2 | 0 | 0.001 | supported |
| 29 | Dynamic representation switching | Hermes | 9 | 5 | 6 | 0 | 0.002 | supported |
| 30 | Mathematical state migration | Archimedes | 4,096 | 0 | 0 | 0 | 0.003 | supported |

¹ described, not allocated — see the exclusion note in §1.

### Phase 4 — agentic mathematical intelligence (10/10)

| # | Technique | Agent | ops | g | u | m | s | Verdict |
| ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 31 | Conjecture generation | Argus | 1,024 | 0 | 0 | 0 | 0.727 | supported |
| 32 | Counterexample agents | Hermes | 32 | 0 | 0 | 0 | 0.001 | supported |
| 33 | Proof fusion | Hypatia | 97 | 0 | 0 | 0 | 0.084 | supported |
| 34 | Agentic peer review | Homer | 32 | 0 | 0 | 0 | 0.023 | supported |
| 35 | Self-programming evolution | Hephaestus | 7 | 0 | 0 | 0 | 0.020 | supported |
| 36 | Computational complexity analysis | Archimedes | 80 | 0 | 0 | 0 | 0.010 | supported |
| 37 | Representation competition | Eratosthenes | 3 | 0 | 0 | 0 | 0.001 | supported |
| 38 | SSD-backed symbolic computation | Sentinel | 262,144 | 0 | 0 | 0 | 0.176 | supported |
| 39 | Cross-language verification | Sentinel | 4 | 0 | 0 | 0 | 0.004 | supported |
| 40 | Mathematical discovery registry | Sentinel | 1 | 0 | 0 | 0 | 0.032 | supported |

---

## 3. What these 40 numbers do and do not establish

The verdict column says **supported**, which in this campaign means *the technique's own
claim survived, and an independent reference agreed*. It does **not** mean 40 theorems were
proved. Five rows deserve to be read with their qualifiers attached:

| # | Qualifier that must travel with the result |
| ---: | --- |
| 5 | Six curve points only. The affine/projective/Jacobian laws were cross-checked symbolically first, but the run exercises the law, not the group. |
| 21 | 10,000,000 units were **described**, not simulated: 64 bytes of description, zero gates executed. |
| 35 | Gate 7 (`regression_testing`) passed with the reason *"no test suite found; nothing to regress against"* — a vacuous pass, structurally recorded as a pass. |
| 36 | The timing column is unusable (the 24-qubit dense row reports 0.0012 s against 0.0081 s at 20 qubits — an inversion). The **byte** column is exact and carries the argument. |
| 39 | `rust_value` came back **`NaN`**. The row is marked supported on engine `0.9999999999999996` = numpy `0.9999999999999996` with sympy at 1.0. A `NaN` in an evidence field was not reconciled by the verdict and did not change it. |

Two more, structural rather than numerical:

- **#28** self-reports `record.quantum: false` (its fusion is *classical metadata*), yet it is
  counted among the V-Qubit techniques and carries a state-vector reference. The board does
  not separate it.
- **#40** writes to a per-run temporary path (`/tmp/campaign-registry-*/registry.json`). The
  board is called persistent; the path is ephemeral, so "persistent" means *for the life of
  the process*.

None of these change a verdict. All of them belong next to the numbers, because a
"40/40 passed" headline would hide every one of them.

---

## 4. The discovery board

`campaign_board` returned **43 entries**: **40 established**, 0 discovery, 0 observation,
0 unproven hypothesis, and **3 defect**.

The three defects are pre-registered in `vqubits/campaign/board.py::CAMPAIGN_DEFECTS` — faults
the campaign itself found and that are now covered by the suite:

| Defect | Technique | What happened |
| --- | ---: | --- |
| `reincarnation-symbolic-migration-crashed` | 17 | `dense → symbolic` stored bare complex numbers where the backend expects symbolic expressions, so describing the state asked a `float` for its free variables (`AttributeError`). |
| `rz-gate-raised-on-a-complex-exponential` | 23 | The `rz` rotation built its matrix with `math.exp` on a complex argument (`TypeError`); it needs `cmath`. |
| `template-inheritance-lost-the-body` | 26 | `effective_body` returned only local instructions, so a program instantiated from a shared template reported an **empty** body — it would have executed nothing. |

All three now behave correctly on the wire: 17 refuses the entangled migration it must refuse
(`product` and `uniform_product` both `UnsupportedOperation`) and succeeds on the Bell-pair
family with `discrepancy 2.22e-16`; 23 reproduces the analytic interference to `4.44e-16`;
26 reports the template's two-instruction body across 64 units sharing **one** distinct body.

---

## 5. The wire gates that preceded this run

This run was dispatched only after the engine fixes in Directive 49-KEY were green on the
wire, each with its own script under `%TEMP%\qr_wire\`:

| Gate | Checks | Result |
| --- | ---: | --- |
| FIX-A, FIX-E | — | green, earlier session |
| FIX-B | 23 | two interleaved sessions; independent `pool_reset`; counters reconcile separately |
| FIX-C | 20 | kill mid-row, resume from `/storage`; counters identical, row completes |
| FIX-G | 24 | `vqubit_mod_mul` proven a true permutation: `×3 mod 11` sent \|7⟩ → \|10⟩, `×4 mod 11` restored \|7⟩ with `max_delta = 0`; non-invertible and over-wide moduli refused |
| FIX-H | 20 | 1,000,000-unit family, `targets:"all"` → `gate_width_ops = 1,000,000`, `gates_executed = 1`, 0.331 s, 64-byte description; head and tail both flipped; bad targets refused |
| FIX-L | 34 | 10-row smoke: 5 successes, 5 refusals inside HTTP-200 payloads with actionable messages, all five refusals charging **zero** work, every refused row retried successfully; tampered `campaign_reconcile` row refused |

---

## 6. Reproducing this file

```powershell
# one technique at a time, in order
1..40 | ForEach-Object { tools/call campaign_run  @{ number = $_ } }
tools/call campaign_summary
tools/call campaign_board
```

The engine is journaled, so `server_reset` returns the pool to its start state and the run can
be repeated from a clean pool. The reconciliation in §1 (268,415 = the sum of the rows) is the
check that the run was not interleaved with another session's work.

---

## 7. Deployment note

The run above was dispatched against commit `f6aa363`. Committing this file (`b78c2e1`) pushed
to `origin/main`, which triggered Render's `autoDeployTrigger: commit`. The instance returned
**502 Bad Gateway** for roughly a minute and then came back; it was re-probed over MCP/HTTP
before this note was written:

| Check | Result |
| --- | --- |
| `GET /health` | 200, `version 0.2.2`, `tools 146`, `sessions 0`, storage root `/storage`, `persistent true`, 10 GiB mount |
| `server_info` | `quantum-revertic-vqubits`, **0.2.2**, **146** tools |
| `vqubit_pool_stats` | 0 logical units, 0 groups — a fresh pool, as a restart must give |
| `vqubit_stats` | `gates_executed 0`, `journal_length 0`, `units_touched 0` |
| `campaign_board` | 43 entries (40 established + 3 defect), rebuilt from `CAMPAIGN_DEFECTS` |

**The evidence in §1–§4 predates the redeploy and is unaffected by it**: it was produced by the
instance running `f6aa363`, and the counters it quotes were read from that instance.

### Why earlier pushes produced blank output

The pushes that appeared to hang were not a network fault. A system-level `credential.helper =
manager` (`C:/Program Files/Git/etc/gitconfig`) made git launch **Git Credential Manager**, which
opens a GUI prompt; in a non-interactive shell that prompt never answers, so `git push` and
`git fetch` waited indefinitely with no output. Four stuck `git-remote-https` /
`git-credential-manager` pairs were found and killed. Bypassing the helper for the command
resolves it:

```powershell
git -c credential.helper= -c credential.helper=store push origin main
#   f6aa363..b78c2e1  main -> main
```

The empty `-c credential.helper=` resets the inherited helper list; `store` then reads the
existing `~/.git-credentials`. `git ls-remote` succeeded while `git push` hung precisely because
only the write path consults the credential helper.


