# Quantum Revertic

**Agent-managed virtual qubits, reversible execution, symbolic proofs, and a
native programming language.**

OneNess Technologies -- research and development assisted by ChatGPT.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![MCP](https://img.shields.io/badge/MCP-2024--11--05-purple.svg)](https://modelcontextprotocol.io)

---

## What this is

A **V-Qubit** is a logical unit backed by a *compressed mathematical
description* of a state rather than by an enumerated state vector or by a
physical qubit.  Ten million V-Qubits can share a 64-byte description,
because the description is of a *family* of states rather than of one
state.

Around that idea this repository contains:

* **Ten new mathematical capabilities**, from algebraic reversibility
  through to a proof engine that promotes verified identities into
  reusable skills.
* **Ten supervisory agents** with isolated workspaces and enforced
  budgets, coordinated by **Almo 0.1** (planning) and **Hermes**
  (dispatch) -- and a **Hermes framework** that puts ten autonomous agents
  on a language model, runs tasks in bulk and installs a verified
  discovery as a skill.
* **A native programming language**, `.qrv`, with a lexer, a parser, an
  interpreter, exact rational arithmetic and an explicit error type.
* **A Model Context Protocol server** exposing **139 documented tools**
  over stdio and Streamable HTTP, with input validation, resource quotas,
  execution timeouts and audit logging.
* **A Rust computational kernel** behind a C ABI, benchmarked against the
  Python reference.
* **An SSD-backed storage layer** that detects the external device and
  verifies it before using it.
* **A mathematical research laboratory** with ten experiment areas, each
  with a known-answer benchmark and an independently generated test.

---

## The 0.2.0 experimental campaign

Forty experimental techniques, in four phases, run by the ten supervisory
agents with four assignments each.  Each technique states a hypothesis,
carries it out with the engine, and checks the result against an
*independent* implementation -- SymPy, Cirq, numpy, an exhaustive search
or a hand-written second implementation.  A technique that does not agree
with its reference is recorded as a failure, not dropped.

```bash
python -m vqubits campaign --report docs/campaign
```

The report is in [`docs/campaign/`](docs/campaign/README.md): forty
documents, one per technique, the raw measurements as JSON, four SVG
charts, and a [discovery board](docs/campaign/DISCOVERY_BOARD.md).

### What the campaign found

| | |
| --- | ---: |
| Techniques run | 40 |
| Agreed with their independent reference | 40 |
| Raised an error | 0 |
| Operations completed | 268,415 |
| Gates executed | 64 |
| Logical units addressed | 37 |

**It produced no new mathematical result.**  The techniques confirmed
things the architecture already claimed, and the board records them as
*established* rather than as discoveries.  The campaign's genuine output
is the evidence that the claims hold, the three defects it exposed in
the implementation, and the boundary it found between a proof and a
numerical observation: the engine's simplifier *proves* the polynomial
identities and only *tests* the transcendental ones, and the record says
which was which.

### The exact mathematics

Three modules were added for the campaign.  They are exact -- every
element is a Python integer, so no rounding enters.

```python
from vqubits.fields import PrimeField, BinaryField
from vqubits.curves import WeierstrassCurve
from vqubits.invariants import find_conserved_forms

field = PrimeField(2 ** 31 - 1)     # the primality is checked, not assumed
curve = WeierstrassCurve(2 ** 31 - 1, -3, 7)

# The same curve in three coordinate systems, one group law each.
point = curve.sample_points(4, seed=7)[0]
assert curve.affine_add(point, point) == curve.jacobian_to_affine(
    curve.jacobian_add(curve.affine_to_jacobian(point),
                       curve.affine_to_jacobian(point))
)
```

The elliptic-curve group laws were **verified symbolically against the
affine slope with SymPy** before they were written down, and then
checked over every point of several small curves.  A formula that did
not survive that check would have produced wrong answers quietly.


---

## The one rule

**Never report logical units allocated as quantum computation.**

The engine keeps the two apart in every counter, every report row and
every tool result.

| Counter | Meaning |
| --- | --- |
| `logical_units` | how many units were addressed.  Cheap. |
| `gates_executed` | how many gates actually ran. |
| `measurements` | how many measurements actually ran. |
| `state_description_bytes` | how big the mathematical description is. |
| `operations_completed` | the mathematical work that was actually done. |

---

## Quick start

```bash
git clone https://github.com/onenesstechnologies/Quantum-Revertic.git
cd Quantum-Revertic
pip install -r requirements.txt

python -m vqubits self-test      # the built-in checks
python -m vqubits qrv examples   # the language's example programs
python -m vqubits bench --report docs
python -m vqubits campaign       # the forty experimental techniques
```

### Ten million logical units

```python
from vqubits.pool import VQubitPool
from vqubits.engine import VQEngine

pool = VQubitPool("demo")
group = pool.allocate(10_000_000, "ghz_family", name="ghz")
engine = VQEngine(pool, seed=7)

q = pool.qubit(group.start + 9_999_999)   # address the ten-millionth unit
samples = engine.sample([q], 8)            # read without disturbing
print(pool.state_description_bytes())      # 64
```

This is a real result about a *structured* state.  It is **not** a claim
about ten million physical qubits, and the benchmark report says so.

---

## The ten capabilities

| # | Capability | Module | What it does |
| --- | --- | --- | --- |
| 01 | Algebraic reversibility | `vqubits/algebraic.py` | Decides whether an operator is invertible, measures the information it destroys, and reports the null space. |
| 02 | Mathematical reconstruction | `vqubits/reconstruct.py` | Rebuilds an incomplete object from partial observations, and says whether the answer is **unique**. |
| 03 | Operator fusion | `vqubits/operator_fusion.py` | Composes two operators into a composite and verifies equivalence, correctness and reversibility **before** installing it. |
| 04 | Computational reincarnation | `vqubits/reincarnation.py` | Migrates a unit between representations, preserving its identity and *proving* the mathematics did not change. |
| 05 | Agentic equation evolution | `vqubits/equation_evolution.py` | Proposes alternative formulations and validates each rewrite against an independent reference implementation. |
| 06 | Symbolic multiverse | `vqubits/multiverse.py` | Explores several hypotheses on one shared expression graph, lazily, and reports the compression achieved. |
| 07 | Reversible state teleportation | `vqubits/teleport.py` | Transfers a state and verifies fidelity, correlations and provenance -- and distinguishes a classical migration from quantum teleportation. |
| 08 | Mathematical convergence | `vqubits/convergence.py` | Runs the same problem through independent methods, compares them, and **attributes** the disagreement. |
| 09 | Self-reprogramming V-Qubits | `vqubits/microprogram.py` | Per-unit micro-programs with inheritance, versioning, controlled mutation, validation and rollback, sharing one body through templates. |
| 10 | Discovery and proof engine | `vqubits/discovery.py` | Proposes identities, finds counterexamples, proves what survives, and promotes the proofs into reusable skills. |

And three modules of exact mathematics, added for the 0.2.0 campaign:

| Module | What it does |
| --- | --- |
| `vqubits/fields.py` | Exact arithmetic in GF(p) and GF(2^k), with the primality of the modulus and the irreducibility of the polynomial checked before use. |
| `vqubits/curves.py` | Elliptic curves over a prime field in affine, projective and Jacobian coordinates, with one verified group law in each. |
| `vqubits/invariants.py` | Conserved quadratic forms, exact consistency checking with a certificate of inconsistency, and the decomposition of expressions. |

---

## The agents

Ten supervisory agents, each with an isolated workspace, a byte budget, an
allow-listed terminal and an offline browser:

| Agent | Responsibility | Agent | Responsibility |
| --- | --- | --- | --- |
| Metis | computational strategy | Argus | observation and telemetry |
| Hypatia | symbolic mathematics | Hephaestus | implementation and skill development |
| Euclid | geometric representations | Homer | scientific documentation |
| Archimedes | numerical engineering | Hermes | orchestration and coordination |
| Eratosthenes | benchmark analysis | Sentinel | independent verification |

**Almo 0.1** plans and allocates; **Hermes** dispatches and collects.  The
coordination layer routes tasks by capability, so the choice of agent is
deterministic and auditable.

```python
from vqubits.agents import AgentFleet

fleet = AgentFleet()                       # ten agents
group = fleet.agent("Metis").manage(1_000_000, "uniform_product")
fleet.total_api_calls                      # 1 -- one call for a million units
```

### The autonomous fleet

The ten roles also have a decision layer.  `vqubits.hermes` attaches each
agent to a language model, gives it the engine's own tools, and runs a
queue of tasks across the fleet in parallel:

```python
from vqubits.hermes import HermesFramework

fleet = HermesFramework()          # reads OLLAMA_API_KEY from the environment
fleet.spawn(10)                    # one agent per role
report = fleet.run_bulk(["Prove that x + 1 == 1 + x, and record the proof."])
report.completed                   # tasks that finished
fleet.skills()["installed"]        # discoveries installed after the gates
```

Each agent answers with one JSON action -- call a tool, or finish -- and
may call only the engine's read-and-compute tools.  A discovery that
carries a skill source is put through the seven gates and installed only
if it passes; nothing is promoted because a model said it was good.  With
no API key the framework reports every task as `unconfigured` rather than
fabricating a result.

The endpoint is Ollama's OpenAI-compatible API.  The primary model is
`deepseek-v4.1-flash:cloud` and the fallback is `glm-5.3-flash:cloud`; the
attempt chain is returned with every answer, so a run that degraded to the
fallback can be seen to have done so.

```bash
curl -X POST https://<your-service>.onrender.com/hermes/bulk \
     -H 'Content-Type: application/json' \
     -d '{"prompt": "Find a reusable identity about the diffuser.", "count": 10}'
```

The MCP tools are `hermes_status`, `hermes_spawn`, `hermes_run_bulk`,
`hermes_skills` and `hermes_discoveries`.  See
[`docs/HERMES.md`](docs/HERMES.md).

---

## The Quantum Revertic language

```qrv
// A Bell pair, in the Quantum Revertic language.
register q: Int = 2 kind "dense";

gate h(q[0]);
gate cx(q[0], q[1]);
gate measure(q[0]);
gate measure(q[1]);

let size = q.size;
```

The full specification, with the grammar and the semantics, is in
[`docs/LANGUAGE.md`](docs/LANGUAGE.md).

```
python -m vqubits qrv run program.qrv
python -m vqubits qrv check program.qrv
python -m vqubits qrv examples
```

---

## The MCP server

139 tools in 23 groups: registers, gates, symbolic algebra, algebraic
reversibility, reconstruction, fusion, operators, proofs, evolution,
micro-programs, agents, the Hermes fleet, storage, SSD, benchmarks, the
laboratory, the Rust kernel, the language, interoperability and the
server's own accounting.

```bash
# stdio, for a local client
python -m vqubits mcp

# Streamable HTTP, for a hosted deployment
python -m vqubits mcp --http --host 0.0.0.0
```

The server is **open by default** -- which is what an open-source public
deployment wants.  Set `VQUBIT_MCP_TOKEN` to require a bearer token.

Every call is validated against its JSON schema, capped by a resource
quota, run under a time limit, and written to an audit log.  **Every** call
is written, whatever its outcome -- success, failure, timeout and an
unknown tool alike -- and a log that cannot be written never changes the
answer the client receives.  See [`SECURITY.md`](SECURITY.md).

### Client configuration

```json
{
  "mcpServers": {
    "quantum-revertic": {
      "command": "python",
      "args": ["-m", "vqubits", "mcp"],
      "env": {"VQUBIT_STORAGE_ROOT": "D:/vqubits-storage"}
    }
  }
}
```

---

## Deployment

### Docker

```bash
docker build -t quantum-revertic .
docker compose up -d
curl http://localhost:8000/health
```

The server binds to the port in the `PORT` environment variable and falls
back to 8000, so the same image serves a local Compose stack and a hosted
platform that assigns its own port.

### Render

The repository ships a [`render.yaml`](render.yaml) blueprint.  Render
builds the image and serves the Streamable HTTP endpoint over HTTPS.

| Variable | Value | Purpose |
| --- | --- | --- |
| `PORT` | set by Render | the port the server binds to and Render forwards to |
| `VQUBIT_STORAGE_ROOT` | `/storage` | where the persistent disk is mounted |
| `VQUBIT_AUDIT_LOG` | `/storage/audit.jsonl` | the append-only audit log |
| `VQUBIT_MCP_TOKEN` | set it in the dashboard | require a bearer token |
| `OLLAMA_API_KEY` | **set it in the dashboard** | the only value the fleet needs |
| `OLLAMA_BASE_URL` | `https://ollama.com/v1` | the OpenAI-compatible endpoint |
| `HERMES_MODEL` | `deepseek-v4.1-flash:cloud` | the primary model |
| `HERMES_FALLBACK_MODEL` | `glm-5.3-flash:cloud` | the model that answers when the primary fails |
| `HERMES_ROOT` | `/storage/hermes` | installed skills and the discovery board |
| `HERMES_MAX_PARALLEL` | `10` | how many agents work at once |
| `HERMES_AUTO_INSTALL` | `true` | install a discovery that passes every gate |
| `HERMES_BULK_BUDGET` | `90` | the wall-clock budget of one bulk run, in seconds |

Add your Ollama key as `OLLAMA_API_KEY` in the Render dashboard and the
fleet is live; nothing else has to be configured.  Until the key is set,
`/health` and `/hermes/status` report the framework as unconfigured, and a
bulk run returns every task as `unconfigured` rather than a fabricated
result.

The MCP endpoint is at `https://<your-service>.onrender.com/mcp`.  The
health check is at `/health`, and it reports the audit log's state and
whether the storage root is persistent -- a disk the container does not own
pushes both into a temporary directory, and `/health` says so rather than
letting the deployment claim a persistence it does not have.

### The external SSD

The storage layer detects the attached device through the operating system
rather than guessing from the drive letter, and verifies that it is
writable and has room before using it.  On this development host it
finds:

```
D:\  | Quantum  | bus=USB | external=True | free=928.7 GB
C:\  | Windows  | bus=NVMe | external=False
```

Nothing is formatted, and the store refuses to write outside its own
directory.

---

## The Rust kernel

The kernel is a C-ABI shared library with **no external dependencies**, so
it builds offline and loads through `ctypes`:

```bash
cd rust/qrkernel && cargo build --release --offline && cargo test --release --offline
```

```python
from vqubits.rustkernel import load_kernel, benchmark

kernel = load_kernel()
kernel.available          # True
benchmark()["speedup"]    # measured, not asserted
```

The Python implementation remains the reference; the kernel is used only
where it is measured to be faster.

---

## Measured results

See [`docs/VQUBIT_BENCHMARK.md`](docs/VQUBIT_BENCHMARK.md) for the full
table and [`docs/RESEARCH_REPORT.md`](docs/RESEARCH_REPORT.md) for the
interpretation.

| Measurement | Result |
| --- | --- |
| Ten million logical units (GHZ family) | **64 bytes** of description |
| Logical units per byte of description | **156,250** |
| One million units managed | **1 API call** |
| Dense state vector, 22 qubits | **67,108,864 bytes**, 2.9 s |
| Stabilizer tableau, 1000 qubits | 1,064,000 bytes |
| Symbolic engine accuracy | **1.776e-15** |
| Laboratory experiments | **10 / 10 pass** |
| Self-test checks | **21 / 21 pass** |
| Test suite | **289 tests pass** |
| MCP tools | **139** |
| Rust kernel | **1.54x** the Python reference |

---

## What this does **not** establish

These are the limits, stated plainly, because a report that hides them is
worthless:

* **Ten million V-Qubits is an architectural target, not a physical
  claim.**  The address space holds ten million individually addressable
  units and the compressed backends describe ten-million-qubit *structured*
  states exactly.  Equivalence to ten million arbitrarily entangled
  physical qubits is **not** established.
* **Arbitrary states still cost `2**n`.**  The dense baseline in the
  benchmark report is the measurement of that wall, not a theoretical
  argument.
* **Only the O(1) families reach the large scales.**  The stabilizer
  backend is exact but costs `O(n^2)` bytes and is capped at 4096 qubits.
* **The supervisory agents are local deterministic programs, not language
  models.**  They are sandboxes with budgets, workspaces and a shared
  registry.  The Hermes fleet is the model-backed layer, it is off until
  `OLLAMA_API_KEY` is set, and what it produces is a model's claim until
  the gates accept it; a run that could not reach a model says so.
* **No quantum advantage is claimed.**  Everything here is a classical
  simulation of quantum mathematics, and the compressed backends beat the
  dense baseline only for the families they describe.
* **The physics is not rewritten.**  The architecture gives agents a
  symbolic, reversible, verifiable substrate for *reasoning about* physical
  models; it does not change physical law, and no such claim is made.
* **No external SSD was present on the measurement host.**  The storage
  layer detects one, verifies it, and falls back to the local drive when
  there is none; the benchmark numbers are the fallback path, and the
  report says which device it used.

---

## Repository layout

```
quantum_revertic.py     the original single-file deliverable
build.py, _p*.py        its parts and the build script
vqubits/                the V-Qubit package
  algebraic.py          01 algebraic reversibility
  reconstruct.py        02 mathematical reconstruction
  operator_fusion.py    03 operator fusion
  reincarnation.py      04 computational reincarnation
  equation_evolution.py 05 agentic equation evolution
  multiverse.py         06 symbolic multiverse
  teleport.py           07 reversible state teleportation
  convergence.py        08 mathematical convergence
  microprogram.py       09 self-reprogramming V-Qubits
  discovery.py          10 discovery and proof engine
  coordination.py       Almo 0.1 and Hermes
  hermes.py             the autonomous fleet: ten agents, a model, bulk runs
  laboratory.py         the ten research areas
  validation.py         the scientific validation matrix
  ssd.py                device detection and out-of-core storage
  rustkernel.py         the Rust interoperation layer
  qrl/                  the Quantum Revertic language
  mcp_server.py         the MCP server
  mcp_tools*.py         the 139-tool catalogue
  bench.py, report.py   the progressive benchmarks
rust/qrkernel/          the Rust computational kernel
examples/               .qrv example programs
docs/                   the specification, the architecture and the reports
skills/vqubit/          the Cline skill
tests/                  the test suite
```

---

## Tests

```bash
python -m pytest tests -q          # the Python suite
cd rust/qrkernel && cargo test     # the Rust suite
python -m vqubits self-test        # the built-in checks
```

---

## Documentation

| Document | Contents |
| --- | --- |
| [`docs/LANGUAGE.md`](docs/LANGUAGE.md) | the language specification and grammar |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | how the pieces fit together |
| [`docs/API.md`](docs/API.md) | the tool and module reference |
| [`docs/VQUBIT_BENCHMARK.md`](docs/VQUBIT_BENCHMARK.md) | the measured results |
| [`docs/RESEARCH_REPORT.md`](docs/RESEARCH_REPORT.md) | the full research report |
| [`SECURITY.md`](SECURITY.md) | the security model and the reporting process |
| [`CHANGELOG.md`](CHANGELOG.md) | what changed |

---

## License

MIT.  See [LICENSE](LICENSE).
