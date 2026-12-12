# 24 -- Deterministic branch evaluation

*Phase 3: V-Qubit computational evolution.*  
*Agent: Argus.*

## Hypothesis

a classical branch is decided before the branch is taken, while a quantum measurement has a distribution of outcomes; the two are distinguishable by their probability of being surprising

## Assumptions and domain

the qubit is put in an even superposition by a Hadamard, so the Born rule gives one half for each outcome

**Domain:** classical branches against quantum measurement

## Implementation

vqubits.reps: the probability is read from the amplitudes before any measurement, and the measured frequency is compared with it afterwards

## V-Qubit representation

`dense state vector (one qubit)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 200 |
| State description bytes | 0 |

## Independent reference

the Born rule probability of the quantum branch

## Result

**Status:** supported

**Native result:** the quantum branch had probability 0.500; the classical branch was certain

**Reference result:** 0.4999999999999999

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000814 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 200 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(1) for the probability, O(shots) for the sampling

## Limitations

- a frequency over 200 shots is a coarse check of the Born rule
- the distinction is drawn here for a single qubit; the general case is not covered

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the qubit is put in an even superposition by a Hadamard, so the Born rule gives one half for each outcome",
  "complexity": "O(1) for the probability, O(shots) for the sampling",
  "correctness": true,
  "detail": {
    "classical_branch": "odd",
    "measured_ones": 104,
    "quantum_probability": 0.4999999999999999
  },
  "domain": "classical branches against quantum measurement",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a classical branch is decided before the branch is taken, while a quantum measurement has a distribution of outcomes; the two are distinguishable by their probability of being surprising",
  "implementation": "vqubits.reps: the probability is read from the amplitudes before any measurement, and the measured frequency is compared with it afterwards",
  "limitations": [
    "a frequency over 200 shots is a coarse check of the Born rule",
    "the distinction is drawn here for a single qubit; the general case is not covered"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "the quantum branch had probability 0.500; the classical branch was certain",
  "notes": "",
  "operations_completed": 200,
  "peak_rss_bytes": 0,
  "reference": "the Born rule probability of the quantum branch",
  "reference_result": 0.4999999999999999,
  "representation": "dense state vector (one qubit)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
