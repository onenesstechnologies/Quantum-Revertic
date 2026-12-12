# The Hermes framework

Ten autonomous agents, one fleet, run in bulk.

The supervisory agents in [`vqubits/agents.py`](../vqubits/agents.py) are
structural: each owns a workspace, a byte budget and handles on shared
representations, but none of them decides anything.  The Hermes framework
supplies the decision layer.  It attaches the ten roles to a language
model, gives each agent the engine's own tools, and runs a queue of tasks
across the fleet concurrently.

```
task queue ──> Metis ─────────┐
               Hypatia ────────┤
               Euclid ─────────┤      ┌── tool calls ──> the server's tools
               Archimedes ─────┤      │                  (validated, audited,
               Eratosthenes ───┼──────┤                   quota-checked)
               Argus ──────────┤      │
               Hephaestus ─────┤      └── discovery ──> the seven gates ──> skill
               Homer ──────────┤
               Hermes ─────────┤
               Sentinel ───────┘
```

## The two models

| Variable | Default | Purpose |
| --- | --- | --- |
| `HERMES_MODEL` | `deepseek-v4.1-flash:cloud` | the model that answers first |
| `HERMES_FALLBACK_MODEL` | `glm-5.3-flash:cloud` | the model that answers when the primary fails |
| `OLLAMA_BASE_URL` | `https://ollama.com/v1` | Ollama's OpenAI-compatible endpoint |
| `OLLAMA_API_KEY` | *(none)* | the bearer token; the only value a deployment must supply |

Every answer carries the attempt chain: which model answered, which model
failed before it, and how long each attempt took.  A run that degraded to
the fallback can therefore be seen to have done so, which is what makes
the result reproducible.

## The protocol

An agent is told its mandate, the tools it may call and exactly two reply
shapes.  It answers with one JSON object:

```json
{"action": "tool", "tool": "symbolic_prove_equal",
 "arguments": {"left": "x + 1", "right": "1 + x"}}
```

or

```json
{"action": "finish", "summary": "The identity holds by commutativity.",
 "findings": ["symbolic_prove_equal returned proved == true"], "skill": null}
```

A native OpenAI tool call is accepted too, so a provider that supports
function calling needs no special handling.  A reply that is neither shape
is not guessed at: the agent is told to try again, and the run fails after
the configured number of model calls rather than looping.

The loop is bounded three ways: `HERMES_MAX_STEPS` model calls, the run's
wall-clock budget, and an allow-list of tools.  The allow-list is applied
twice -- once when the catalogue is shown to the model and once when the
call arrives -- because a model can ask for a tool it was never offered.

Agents may read and compute.  They may not start another bulk run, reset
the server, touch storage or install their own skill: the framework does
the installing, through the gates.

## Bulk runs

Python:

```python
from vqubits.hermes import HermesFramework

fleet = HermesFramework()                 # reads OLLAMA_API_KEY
fleet.spawn(10)                           # one agent per role
report = fleet.run_bulk([
    {"name": "identity", "prompt": "Prove x + 1 == 1 + x", "capability": "symbolic"},
    {"name": "diffuser", "prompt": "Find a reusable identity the diffuser satisfies"},
])
report.completed                          # tasks that finished
report.outcomes[0].findings               # what the agent could support
report.outcomes[0].install                # the gates, if it found a skill
```

One prompt, fanned out over the whole fleet:

```python
tasks = fleet.tasks_from_prompt("Find a reusable identity about the diffuser.", 10)
report = fleet.run_bulk(tasks)
```

MCP:

```
hermes_status        the models, the roster, the skills, the board
hermes_spawn         create the agents (up to ten)
hermes_run_bulk      run a task list, or a prompt and a count
hermes_skills        installed skills, with versions
hermes_discoveries   the discovery board
```

HTTP, for a caller that would rather not speak the protocol:

```bash
curl -X POST https://<your-service>.onrender.com/hermes/bulk \
     -H 'Content-Type: application/json' \
     -d '{"prompt": "Find a reusable identity about the diffuser.",
          "count": 10, "auto_install": true}'

curl https://<your-service>.onrender.com/hermes/status
```

## Installing a discovery

When an agent finishes with a skill, the source is not installed because
the agent said so.  It goes through the same seven gates as a hand-written
proposal in [`vqubits/evolution.py`](../vqubits/evolution.py):

1. **Program generation** -- the proposal exists and is non-trivial.
2. **Static validation** -- parsed, and refused for dangerous imports,
   `eval`/`exec`, or an attempt to modify the pipeline itself.
3. **Sandbox execution** -- run in a subprocess with a timeout.
4. **Invariant testing** -- the declared invariants are checked, exactly
   for identities and numerically otherwise.
5. **Independent verification** -- a different agent re-runs the checks.
6. **Versioned installation** -- written under its version, older versions
   kept.
7. **Regression testing** -- the suite runs and a failure rolls the
   install back.  A bulk run inside a server skips this gate because the
   suite does not fit in the call's time limit; the result says
   `"regression": "skipped"` rather than implying it ran.

A discovery that passes is published to the discovery board; one that
fails is reported with the gate that refused it and is not installed.

## Environment

| Variable | Default | Purpose |
| --- | --- | --- |
| `OLLAMA_API_KEY` | *(none)* | the bearer token |
| `OLLAMA_BASE_URL` | `https://ollama.com/v1` | the endpoint |
| `HERMES_MODEL` | `deepseek-v4.1-flash:cloud` | the primary model |
| `HERMES_FALLBACK_MODEL` | `glm-5.3-flash:cloud` | the fallback |
| `HERMES_ROOT` | `$VQUBIT_STORAGE_ROOT/hermes` | skills, boards and run reports |
| `HERMES_MAX_AGENTS` | `10` | how many agents may exist |
| `HERMES_MAX_PARALLEL` | `10` | how many work at once |
| `HERMES_MAX_STEPS` | `6` | model calls per task |
| `HERMES_REQUEST_TIMEOUT` | `45` | seconds per model request |
| `HERMES_BULK_BUDGET` | `90` | seconds per bulk run |
| `HERMES_AUTO_INSTALL` | `true` | install a discovery that passes |
| `HERMES_AUTO_REGRESSION` | `false` | run the full suite inside the install |

## Deployment

The blueprint in [`render.yaml`](../render.yaml) already sets everything
except the key.  In the Render dashboard, add `OLLAMA_API_KEY` to the
service's environment; the service redeploys with the same image and the
fleet becomes ready.

`GET /health` reports the fleet next to the storage and audit state, and
it reports the key as `set` or `missing` -- never its value.

## What this does not establish

* **The agents are only as good as the model.**  The gates decide what is
  installed, but a task the tools cannot answer produces a summary, not a
  result.  `findings` is a list of statements the agent says its tool
  results support; nothing here turns that into a proof.
* **No speedup is claimed.**  A model call is a network round trip; the
  fleet multiplies the work it can attempt, not the speed of any one
  calculation.
* **A run without a key is not a run.**  It returns `unconfigured` for
  every task, which is deliberate: a framework that invented an answer
  when it could not reach a model would be worse than one that stopped.
