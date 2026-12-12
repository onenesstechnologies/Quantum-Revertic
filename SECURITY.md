# Security

## Reporting a vulnerability

Please report security issues privately to **audit@onenesstechnologies.dev**
rather than by opening a public issue.  Include the version, the component
and a reproduction if you have one.

## The security model

Quantum Revertic is a *research* system.  It simulates quantum mathematics
classically.  It does not implement cryptography, it does not hold keys,
and it has no capability that a normal Python process does not already
have.  The threats below are the ordinary threats of a networked
application.

### The MCP server

The server is the only component designed to face an untrusted network.

| Control | Default | How to change it |
| --- | --- | --- |
| Authentication | **open** | set `VQUBIT_MCP_TOKEN` to require a bearer token |
| Input validation | strict | every call is checked against the tool's JSON schema |
| Resource quotas | on | units per call, units per session, calls per minute |
| Execution timeout | 120 s | `QuotaManager.max_seconds_per_call` |
| Result size limit | 4 MiB | `QuotaManager.max_result_bytes` |
| Audit logging | on | `VQUBIT_AUDIT_LOG` names the file |

**Authentication is off by default on purpose.**  The brief for this
project calls for an open-source deployment with no authentication
requirement.  The mechanism is implemented and is one environment variable
away from being enforced.

### The audit log cannot hide a result

Every call is recorded exactly once: successful, failed, timed-out and
addressed to a tool that does not exist alike.  A timeout is recorded
because a timeout is exactly the kind of event the log exists to capture,
and so is a call for a missing tool, because a log that recorded only the
calls it could serve would understate what the server was asked to do.

A write that fails is **counted and reported, not raised**.  The reason is
that an unwritable audit file must not change the answer a client gets: a
successful call stays successful, and a failing call keeps its own error
rather than being replaced by an audit error.  The failure is visible in
`GET /health` under `audit.write_failures`, so it is reported rather than
hidden.

For the same reason, a log path that cannot be prepared falls back to the
system temporary directory and says so in `audit.fallback_reason`.  A
hosted deployment mounts its persistent disk as a filesystem the container's
own user may not own; refusing to start because of that would serve
nobody.  The report names the path actually in use, so a deployment never
claims an audit trail it is not keeping.

When *neither* path can be prepared there is nowhere left to write the
log, and the server refuses to start with an `AuditError` rather than
serving clients behind a log it cannot keep.

### Input validation is strict

A call with an argument the tool does not declare is **rejected**, not
ignored.  A silently-ignored argument is a wrong answer waiting to
happen, and the quota check would not see it.

### The agent sandbox

Each agent has:

* an isolated working directory;
* a byte budget;
* an allow-list of commands it may run, in that directory, with a
  timeout;
* an offline browser by default -- a refused fetch is reported as
  refused, never as a success.

The self-programming pipeline applies seven gates before any generated
code is installed: static validation (no dangerous imports, no `eval`,
no `exec`, no network, a size limit), sandboxed execution in a
subprocess, invariant testing, independent verification by a *different*
agent, versioned installation, and a regression run that rolls the
installation back on failure.

### The storage layer

The store writes only inside the directory it was given.  A name that
would escape that directory is refused rather than normalised.  The
external SSD is detected through the operating system and verified before
use.  **Nothing is ever formatted, and no file outside the storage root is
read or written.**

A storage root that cannot be prepared falls back to the system temporary
directory and reports the fallback in `storage.root_fallback_reason`, with
`storage.persistent` saying whether state survives a restart.  The report
never claims a persistence the deployment does not have.

### The Rust kernel

The kernel is a C-ABI shared library loaded through `ctypes`.  It is
memory-safe Rust, and its exported functions take explicit lengths and
check them.  A malformed expression returns NaN rather than aborting the
host process.

### The language

The Quantum Revertic language cannot import arbitrary modules without the
host's consent, cannot call `eval`, and cannot loop without bound.  Its
`while` loop is capped at 100,000 iterations.

## What this system does **not** do

* It does not implement or break cryptography.  No experiment targets a
  real key, a funded wallet or any third-party system.
* It does not run untrusted code outside the seven-gate pipeline.
* It does not claim quantum advantage or any physical breakthrough.
* It does not touch hardware.  It is a classical simulator.

## Credential hygiene

Before every commit the repository is scanned for secrets.  The scan
covers API keys, private keys, tokens and passwords, and it is part of
the publication checklist in `docs/RESEARCH_REPORT.md`.

Credentials are never committed: the audit log's location, the storage
root and the MCP token are all named by environment variables.