# Changelog

All notable changes to this project are recorded here.  The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
uses [semantic versioning](https://semver.org/).

## [0.2.2] -- the curve becomes a fixture

### Added

* **The exact-order challenge ladder** (`curve_ladder`).  Prime-order j = 0
  curves at 40, 44, 48, 56 and 64 field bits plus secp256k1.  The order is
  constructed by complex multiplication (Cornacchia on `x^2 + 3y^2 = p`, the
  six sextic twist traces) and *proved* by Hasse uniqueness -- prime, inside
  the interval, annihilating a sampled point -- never assumed.  The 48-bit
  and above rungs report `meets_bar: true`.
* **The structure radar** (`curve_symmetry`).  The negation map is verified
  by `P + (-P) == O`; at `j = 0` a cube root of unity is found in the field,
  `psi(x, y) = (zeta x, y)` is checked onto the curve, and its eigenvalue is
  verified by `lam * G == psi(G)`.  The GLV decomposition is produced and
  checked, and the negation fold's effect is *measured* on a rho walk.
* **`curve_rho`** -- one Pollard rho walk, with or without the fold, as the
  baseline instrument the bar names.
* **`curve_twist`** -- the quadratic twist, its order `2p + 2 - #E`, and a
  refusal that names the factorisation when the twist order is composite.
* **`family_overlap`** -- the exact inner product of two family-backed
  registers, labelled exact and cross-checked against a dense
  materialisation.
* **`time_warp`** -- branch, keep the branch whose probability meets the
  target, and rewind the rest, with a ledger of the work spent and recovered.
* **`campaign_reconcile`** -- refuses to summarise a row set when a row's
  evidence is unreconciled (a NaN or infinite count, a PASS without both
  baselines, a curve claim without a proved order).  A refused
  reconciliation carries no totals.

### Fixed

* **FIX-A: a named group is resolved, never bypassed.**  `vqubit_apply_gate`
  used to honour `group` only when `targets` was `"all"`; with a list it
  ignored the name and mutated a *global* address.  A typo now raises, and
  integer targets are read as group-local slots.
* **FIX-E: one version string.**  `/health`, the MCP handshake and the
  `server_info` tool now read the same package version; before this the
  health endpoint said 0.2.0 while `server_info` said 0.2.1.

## [Unreleased]

### Added

* **The Hermes framework** (`vqubits.hermes`).  Ten autonomous agents on an
  OpenAI-compatible model endpoint, each with the mandate of its role and
  access to the engine's own tools.  The primary model is
  `deepseek-v4.1-flash:cloud` and the fallback is `glm-5.3-flash:cloud`;
  the attempt chain is returned with every answer.  The only value a
  deployment has to supply is `OLLAMA_API_KEY`.
* **A bulk runner.**  `run_bulk` gives the fleet a queue of tasks, runs
  them concurrently with one agent per task, bounds the run with a
  wall-clock budget, writes the whole report to disk and returns an
  outcome per task.  With no API key every task is reported as
  `unconfigured`; the framework does not fabricate a result.
* **Automatic skill installation.**  A discovery that carries a skill
  source is submitted to the seven gates of `vqubits.evolution` and
  installed under a version only if every gate passes.  A refusal names
  the gate that refused it.
* **Five MCP tools** -- `hermes_status`, `hermes_spawn`,
  `hermes_run_bulk`, `hermes_skills` and `hermes_discoveries` -- and two
  HTTP endpoints, `GET /hermes/status` and `POST /hermes/bulk`.
* **An allow-list for agent tool calls.**  An agent may read and compute;
  it may not start another bulk run, reset the server, touch storage or
  install its own skill.

### Changed

* `EvolutionPipeline` accepts `skip_regression`, so a bulk run inside the
  server does not start the whole test suite inside a two-minute call.
  The gate is still reported, as skipped.
* The MCP catalogue is 127 tools in 20 groups, up from 122 in 19.

### Fixed

* A Hermes agent is told the step budget the loop enforces.  The prompt
  used to promise six tool calls while the loop allowed four model calls,
  so an agent that complied ran out of steps and the task was reported as
  failed; the default is now six model calls and the prompt states that
  number, together with the one tool call fewer it leaves for the finish.
  A live run against `deepseek-v4.1-flash:cloud` reproduced the old
  failure and passes with the fix.

## [0.2.0] -- 2026-12-11

### Added

* **The 0.2.0 experimental campaign.**  Forty experimental techniques, in
  four phases, executed by the ten supervisory agents with four
  assignments each.  Every technique records ten things -- the
  hypothesis, the assumptions and domain, the native implementation, the
  V-Qubit representation, the independent reference, the operations
  completed, the peak RAM and SSD consumption, the execution time, the
  correctness and the complexity -- plus the hypotheses that failed and
  the limitations of the result.  Run it with
  `python -m vqubits campaign --report docs/campaign`.
* **The campaign report.**  Forty markdown documents, one per technique,
  under `docs/campaign/experiments/`; the raw measurements as JSON in
  `docs/campaign/campaign_benchmarks.json`; four SVG performance charts;
  and a discovery board that keeps genuine discoveries, established
  techniques, numerical observations, unproven hypotheses and defects
  apart.
* **`vqubits.fields`.**  Exact arithmetic in GF(p) and GF(2^k).  The
  primality of the modulus and the irreducibility of the polynomial are
  checked before the field is used, so a field that could not exist is
  refused rather than silently relied upon.
* **`vqubits.curves`.**  Elliptic curves over a prime field in affine,
  projective and Jacobian coordinates.  Each group law was verified
  symbolically against the affine slope with SymPy before it was written
  down, and the three systems are checked against one another.
* **`vqubits.invariants`.**  Conserved quadratic forms of a family of
  linear maps, found by solving a linear system; exact consistency
  checking of constraint systems over the rationals and over GF(2), with
  a certificate of inconsistency; and the decomposition of expressions
  into independently verifiable parts.
* **A `campaign` skill**, installable with `python skills/vqubit/install.py`
  alongside the V-Qubit skill.
* **Three `.qrv` examples** for the campaign: `campaign_arithmetic.qrv`,
  `campaign_superposition.qrv` and `campaign_checkpoint.qrv`.
* **Four MCP tools** -- `campaign_techniques`, `campaign_run`,
  `campaign_summary` and `campaign_board` -- bringing the campaign's
  total to 122.

* **Ten new V-Qubit capabilities.**
  * `algebraic` -- reversibility analysis and information-loss reporting.
  * `reconstruct` -- reconstruction of incomplete objects, with a verdict
    on whether the answer is unique.
  * `operator_fusion` -- operator composition with verified equivalence,
    correctness and reversibility, over a content-addressed registry.
  * `reincarnation` -- migration between representations that preserves
    identity and proves the mathematics did not change.
  * `equation_evolution` -- alternative formulations, validated against an
    independent reference implementation.
  * `multiverse` -- several hypotheses on one shared expression graph,
    evaluated lazily.
  * `teleport` -- verified state transfer, with a clear separation between
    a classical migration and quantum teleportation.
  * `convergence` -- independent methods compared, with the disagreement
    attributed.
  * `microprogram` -- per-unit programs with inheritance, versioning,
    controlled mutation, validation and rollback.
  * `discovery` -- identity proposals, counterexamples, proofs and skill
    promotion.
* **Agent coordination.**  Almo 0.1 plans and allocates; Hermes dispatches
  and collects.  Tasks are routed by capability, deterministically.
* **The mathematical research laboratory.**  Ten experiment areas, each
  with a known-answer benchmark and an independently generated test.
* **The scientific validation matrix.**  Compression ratios, API
  consumption, CPU utilisation, parallel efficiency and numerical
  accuracy, measured at every scale.
* **The Quantum Revertic language.**  A native `.qrv` source format with a
  lexer, a recursive-descent parser, an interpreter, exact rational
  arithmetic, reversible functions, fusion operations, agent-managed
  programs, and an error type that carries a source position.
* **The MCP server.**  118 documented tools over stdio and Streamable
  HTTP, with input validation, resource quotas, execution timeouts, audit
  logging and optional bearer-token authentication.
* **The Rust computational kernel.**  A dependency-free C-ABI shared
  library for symbolic evaluation, reversible execution, operator
  composition and parallel work, loaded through `ctypes`.
* **SSD-aware storage.**  Device detection through the operating system,
  device verification, out-of-core blocks, content-addressed operator
  storage, crash-safe checkpoints and telemetry.
* **Deployment.**  A two-stage `Dockerfile`, a `docker-compose.yml` with
  an explicit storage volume, a `render.yaml` blueprint and a health
  endpoint.

### Fixed

* **`reincarnation` crashed when migrating a state into the symbolic
  backend.**  The migration stored bare complex numbers where the
  backend expects symbolic expressions, so asking the backend to
  describe itself asked a float for its free variables and raised
  `AttributeError`.  The migration now builds symbolic amplitudes, and it
  refuses an entangled state rather than describing it inexactly.
* **`verify_faithful` could not verify a symbolic state.**  It compared
  representations by materialising them with `to_dense`, which the
  symbolic backend refuses.  It now falls back to the backend's own
  `evaluate`, so a migration into the symbolic backend can be verified
  rather than refused for the want of a comparison.
* **The `rz` rotation raised `TypeError`.**  The rotation matrix was
  built with `math.exp` on a complex argument, which the `math` module
  refuses; it now uses `cmath`.  The phase rotation had therefore never
  worked.
* **A program built from a shared template reported an empty body.**
  `effective_body` returned only the local instructions and not the
  template's, contradicting its own docstring, so a program instantiated
  from a template would have executed nothing.  It now reports the
  template's body, and a thousand units still share one body.

* **`symbolic.evaluate` dropped operands of an n-ary sum or product.**
  The canonicalisation rebuilds a sum of products as a single node with
  many operands, but the evaluator and the differentiator read only the
  first two.  `(x + y) * (x + z)` evaluated to 14 instead of 35 at
  `x=2, y=3, z=5`.  The evaluator, the differentiator and both SymPy
  converters now fold every operand.  Six regression tests pin the
  behaviour down.
* **`convergence` discarded every successful solver.**  A successful
  solver carries no `error` key, and the code compared the *value* of that
  key with the empty string, so the successful results were filtered out.
* **`laboratory.run_all` returned an empty list.**  It appended to the
  instance list but returned a local list that was never appended to.
* **A measurement that was rolled back drew a fresh random branch.**
  The engine journalled the state but not the generator's cursor.  This
  was fixed earlier and is now covered by a regression test.

* **A failed audit write could mask the result of the tool it was
  recording.**  The write happened outside the guarded block, so an
  unwritable log turned a successful call into an error and replaced the
  error of a failing one with an audit error.  A write that fails is now
  counted and reported in `GET /health` under `audit.write_failures`, and
  the call keeps its own outcome.
* **A timeout was never audited.**  The audit entry was written after the
  guarded block, which a timeout skipped entirely, so the log understated
  the load the server was under.  Every call is now recorded exactly once
  from a `finally` clause, whatever its outcome: success, failure,
  timeout and a call for a tool that does not exist.
* **The server could not start on a disk it did not own.**  A hosted
  deployment mounts its persistent disk as a filesystem the container's own
  user may not own.  The audit log and the storage root now fall back to
  the system temporary directory and report the fallback in `GET /health`
  under `audit.fallback_reason` and `storage.root_fallback_reason`, so a
  deployment never claims a persistence or an audit trail it does not have.
  When neither path can be prepared, the server refuses to start with an
  `AuditError` rather than serving clients behind a log it cannot keep.
* **The server bound to a fixed port.**  It ignored the `PORT`
  environment variable, so a deployment that forwarded traffic to the
  port Render assigns (10000 by default) was unreachable.  The port now
  comes from `PORT` and falls back to 8000, and the container health
  check uses the same variable.

### Changed

* The MCP server moved from a hand-rolled JSON-RPC implementation to one
  that supports both transports, with the protocol logic separated from
  the transport so that the same core serves both.

### Notes

* The campaign produced **no new mathematical result**.  The techniques
  confirmed things the architecture already claimed, and the board
  records them as *established* rather than as discoveries.  Its
  genuine output is the evidence that the claims hold, the three defects
  it exposed, and the boundary it found between a proof and a numerical
  observation: the engine's simplifier proves the polynomial identities
  and only *tests* the transcendental ones.
## [0.1.0]

* The original V-Qubit package: the symbolic algebra, the state
  representations, the address space, the reversible engine, the fusion
  engine with its provenance ledger, the storage manager, the program
  transformer, the ten agents, the seven-gate evolution pipeline and the
  MCP server.