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