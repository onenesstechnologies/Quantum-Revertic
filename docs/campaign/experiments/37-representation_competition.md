# 37 -- Representation competition

*Phase 4: agentic mathematical intelligence.*  
*Agent: Eratosthenes.*

## Hypothesis

several backends computing the same thing agree, so the backend is a choice about representation and not about the answer

## Assumptions and domain

the circuit is Clifford, so the stabilizer backend can hold it exactly; a non-Clifford circuit would have to be refused by that backend

**Domain:** comparison of state backends on one workload

## Implementation

vqubits.convergence: the backends run in isolation and their answers are compared, with any dissent attributed

## V-Qubit representation

`dense, stabilizer and symbolic backends`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

## Independent reference

the dense backend's own norm

## Result

**Status:** supported

**Native result:** consensus 1.0, grade: corroborated by every independent method

**Reference result:** 1.0

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001831 s |
| Peak RSS | 213.1 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(2^n) for the dense backend, O(n^2) for the tableau

## Limitations

- the workload is one Clifford circuit; the campaign does not establish that the backends agree on every circuit

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the circuit is Clifford, so the stabilizer backend can hold it exactly; a non-Clifford circuit would have to be refused by that backend",
  "complexity": "O(2^n) for the dense backend, O(n^2) for the tableau",
  "correctness": true,
  "detail": {
    "agreed": true,
    "consensus": 1.0,
    "detail": {
      "deviations": {
        "dense": 4.440892098500626e-16,
        "stabilizer": 0.0,
        "symbolic": 0.0
      },
      "failures": [],
      "note": "the consensus is the median of the independent answers; it is reported even when the methods disagree",
      "solvers": 3,
      "usable": 3
    },
    "dissenters": [],
    "grade": "corroborated by every independent method",
    "max_deviation": 4.440892098500626e-16,
    "problem": "the norm of a three-qubit Clifford circuit",
    "results": [
      {
        "detail": {},
        "elapsed": 0.0003479000006336719,
        "name": "dense",
        "representation": "dense amplitudes",
        "value": 0.9999999999999996
      },
      {
        "detail": {},
        "elapsed": 0.0006487999999080785,
        "name": "stabilizer",
        "representation": "Clifford tableau",
        "value": 1.0
      },
      {
        "detail": {},
        "elapsed": 0.00013250000483822078,
        "name": "symbolic",
        "representation": "symbolic amplitudes",
        "value": 1.0
      }
    ],
    "tolerance": 1e-09
  },
  "domain": "comparison of state backends on one workload",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "several backends computing the same thing agree, so the backend is a choice about representation and not about the answer",
  "implementation": "vqubits.convergence: the backends run in isolation and their answers are compared, with any dissent attributed",
  "limitations": [
    "the workload is one Clifford circuit; the campaign does not establish that the backends agree on every circuit"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "consensus 1.0, grade: corroborated by every independent method",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "the dense backend's own norm",
  "reference_result": 1.0,
  "representation": "dense, stabilizer and symbolic backends",
  "ssd_bytes": 0,
  "status": "supported"
}
```
