---
name: campaign
description: Run the Quantum Revertic 0.2.0 experimental campaign - forty techniques in four phases, each with a hypothesis, an independent reference, a measured verdict and a recorded limitation. Use when you need an auditable, reproducible mathematical experiment rather than an assertion, when you need exact finite-field or elliptic-curve arithmetic, or when you need to check whether a V-Qubit claim holds rather than take it on trust.
---

# The campaign skill

Forty experimental techniques, in four phases, run by ten supervisory agents
with four assignments each.  Every technique records ten things: the
hypothesis, the assumptions and domain, the native implementation, the
V-Qubit representation, the independent reference result, the operations
completed, the peak RAM and SSD consumption, the execution time, the
correctness and the complexity.

## The rule

**A technique that has not agreed with an independent reference has not
succeeded.**  The campaign records failures rather than dropping them,
and a failure is a result.

## Running it

```bash
python -m vqubits campaign --report docs/campaign
python -m vqubits campaign --technique 5 23 40      # a few techniques
python -m vqubits campaign --phase 3                # one phase
```

From Python:

```python
from vqubits import campaign
from vqubits.campaign.runner import CampaignRunner

runner = CampaignRunner(campaign.TECHNIQUES, seed=20261211)
results = runner.run_all()
print(runner.summary())
for result in results:
    print(result.technique.number, result.technique.slug, result.passed)
```

## The four phases

| Phase | Name | Techniques |
| ---: | --- | ---: |
| 1 | mathematical representation | 1-10 |
| 2 | reversibility and reconstruction | 11-20 |
| 3 | V-Qubit computational evolution | 21-30 |
| 4 | agentic mathematical intelligence | 31-40 |

## The exact mathematics

Three modules were added for the campaign, and they are exact -- every
element is a Python integer, so no rounding enters.

```python
from vqubits.fields import PrimeField, BinaryField
from vqubits.curves import WeierstrassCurve
from vqubits.invariants import find_conserved_forms, check_constraints_rational

field = PrimeField(2 ** 31 - 1)          # a checked field, not an assumed one
binary = BinaryField(8)                  # GF(2^8) over a verified polynomial
curve = WeierstrassCurve(2 ** 31 - 1, -3, 7)

# Three coordinate systems, one group law.
point = curve.sample_points(4, seed=7)[0]
affine = curve.affine_add(point, point)
jacobian = curve.jacobian_to_affine(
    curve.jacobian_add(curve.affine_to_jacobian(point),
                       curve.affine_to_jacobian(point))
)
assert affine == jacobian

# A conserved quadratic form, found by solving a linear system.
report = find_conserved_forms([[0.0, -1.0], [1.0, 0.0]], name="q")

# A contradiction, with the certificate that shows it.
verdict = check_constraints_rational([[1.0, 1.0], [2.0, 2.0]], [3.0, 4.0])
assert not verdict.consistent and verdict.certificate
```

## What the campaign did not do

It did not produce a new mathematical result.  The techniques confirmed
things the architecture already claimed, and the board records them as
**established** rather than as discoveries.  Its genuine output is the
evidence that the claims hold, the defects it exposed, and the boundary
it found between a proof and a numerical observation.

## Reading the output

| File | What is in it |
| --- | --- |
| `docs/campaign/README.md` | the index: every technique, its agent and its verdict |
| `docs/campaign/experiments/NN-slug.md` | one document per technique, with all ten fields |
| `docs/campaign/campaign_benchmarks.json` | the raw measurements, machine-readable |
| `docs/campaign/DISCOVERY_BOARD.md` | the categories kept apart |
| `docs/campaign/charts/*.svg` | the performance charts |
