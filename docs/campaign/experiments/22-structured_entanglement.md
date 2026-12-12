# 22 -- Structured entanglement

*Phase 3: V-Qubit computational evolution.*  
*Agent: Homer.*

## Hypothesis

the compressed entangled families describe the same state as the dense backend, and the entanglement they describe is a real correlation rather than an artefact of the compression

## Assumptions and domain

the Bell-pair family describes a product of Bell pairs; the comparison against the dense backend is the test of that claim

**Domain:** entangled families of quantum states

## Implementation

vqubits.reps: the Bell-pair family backend holds a compressed description of a product of Bell pairs, and the result is compared with the dense simulation of the same state

## V-Qubit representation

`Bell-pair family (a compressed family of states)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 2 |
| State description bytes | 0 |

## Independent reference

the dense simulation of the same state

## Result

**Status:** supported

**Native result:** overlap with the dense state 1.000000000000000

**Reference result:** 0.9999999999999998

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001459 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 2 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(1) for the family, O(2^n) for the dense comparison

## Limitations

- the entanglement is shown by correlation and by agreement with the dense state; it is not a witness in the formal sense
- only the two-qubit Bell pair was tested

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the Bell-pair family describes a product of Bell pairs; the comparison against the dense backend is the test of that claim",
  "complexity": "O(1) for the family, O(2^n) for the dense comparison",
  "correctness": true,
  "detail": {
    "correlated": true,
    "overlap": 0.9999999999999998,
    "samples": 64
  },
  "domain": "entangled families of quantum states",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the compressed entangled families describe the same state as the dense backend, and the entanglement they describe is a real correlation rather than an artefact of the compression",
  "implementation": "vqubits.reps: the Bell-pair family backend holds a compressed description of a product of Bell pairs, and the result is compared with the dense simulation of the same state",
  "limitations": [
    "the entanglement is shown by correlation and by agreement with the dense state; it is not a witness in the formal sense",
    "only the two-qubit Bell pair was tested"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "overlap with the dense state 1.000000000000000",
  "notes": "",
  "operations_completed": 2,
  "peak_rss_bytes": 0,
  "reference": "the dense simulation of the same state",
  "reference_result": 0.9999999999999998,
  "representation": "Bell-pair family (a compressed family of states)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
