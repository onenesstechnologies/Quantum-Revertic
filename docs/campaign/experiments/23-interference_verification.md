# 23 -- Interference verification

*Phase 3: V-Qubit computational evolution.*  
*Agent: Homer.*

## Hypothesis

the interference produced by the simulated circuit agrees with an independent analytic calculation of the same interference, and the interference is genuinely destructive

## Assumptions and domain

the two paths of the circuit are phase-coherent and the calculation treats them as such; the comparison is on probabilities, so a global phase is irrelevant

**Domain:** interference in a one-qubit phase-interference circuit

## Implementation

vqubits.reps: the circuit is applied to the dense backend and the resulting probabilities are compared with the closed form cos^2(theta/2) and sin^2(theta/2)

## V-Qubit representation

`dense state vector (one qubit)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

## Independent reference

an independent analytic calculation of the interference

## Result

**Status:** supported

**Native result:** max deviation from the analytic form 4.441e-16

**Reference result:** [3.749399456654644e-33, 1.0]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000602 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(2^n) for the simulation, O(1) for the analytic form

## Limitations

- the analytic form is for one specific circuit; it is not a general check of the simulator
- the comparison is on probabilities, so it cannot detect a phase error that leaves the probabilities unchanged

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the two paths of the circuit are phase-coherent and the calculation treats them as such; the comparison is on probabilities, so a global phase is irrelevant",
  "complexity": "O(2^n) for the simulation, O(1) for the analytic form",
  "correctness": true,
  "detail": {
    "deviation": 4.440892098500626e-16,
    "probabilities": [
      3.7493994566546427e-33,
      0.9999999999999996
    ],
    "theta": 3.141592653589793
  },
  "domain": "interference in a one-qubit phase-interference circuit",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the interference produced by the simulated circuit agrees with an independent analytic calculation of the same interference, and the interference is genuinely destructive",
  "implementation": "vqubits.reps: the circuit is applied to the dense backend and the resulting probabilities are compared with the closed form cos^2(theta/2) and sin^2(theta/2)",
  "limitations": [
    "the analytic form is for one specific circuit; it is not a general check of the simulator",
    "the comparison is on probabilities, so it cannot detect a phase error that leaves the probabilities unchanged"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "max deviation from the analytic form 4.441e-16",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "an independent analytic calculation of the interference",
  "reference_result": [
    3.749399456654644e-33,
    1.0
  ],
  "representation": "dense state vector (one qubit)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
