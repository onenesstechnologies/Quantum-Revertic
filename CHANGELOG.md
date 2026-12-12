# Changelog

All notable changes to this project are recorded here.  The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
uses [semantic versioning](https://semver.org/).

## [0.2.0] -- 2026-12-11

### Added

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

### Changed

* The MCP server moved from a hand-rolled JSON-RPC implementation to one
  that supports both transports, with the protocol logic separated from
  the transport so that the same core serves both.

### Fixed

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

## [0.1.0]

* The original V-Qubit package: the symbolic algebra, the state
  representations, the address space, the reversible engine, the fusion
  engine with its provenance ledger, the storage manager, the program
  transformer, the ten agents, the seven-gate evolution pipeline and the
  MCP server.