# 14 -- Synthetic data reconstruction

*Phase 2: reversibility and reconstruction.*  
*Agent: Euclid.*

## Hypothesis

information removed from a dataset can be recovered exactly when the remaining data is redundant, and the recovery is reported as unique only when it is

## Assumptions and domain

the redundant observations are exact rather than noisy; the linear system is solved by least squares with a residual check

**Domain:** reconstruction of incomplete synthetic vectors

## Implementation

vqubits.reconstruct: the observations are stacked into a system, the system is solved, and the residual and the uniqueness of the solution are both reported

## V-Qubit representation

`dense float vector (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 12 |
| State description bytes | 0 |

## Independent reference

the original vector, which was never given to the reconstructor

## Result

**Status:** supported

**Native result:** recovered 6/6 components, unique = True

**Reference result:** [61.0, 18.0, 13.0, 37.0, 37.0, 93.0]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.006830 s |
| Peak RSS | 76.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 12 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n^3) for the dense solve

## Limitations

- the observations are exact; a noisy dataset would need a different treatment and is not covered here
- the constrained reconstruction is reported separately and is not checked against a truth vector

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the redundant observations are exact rather than noisy; the linear system is solved by least squares with a residual check",
  "complexity": "O(n^3) for the dense solve",
  "correctness": true,
  "detail": {
    "constrained": {
      "confidence": 0.5,
      "name": "constrained",
      "notes": [
        "the constraints have rank 3 over 6 unknowns, so the reconstruction is one of many consistent completions rather than a unique answer"
      ],
      "rank": 3,
      "redundancy_used": 0,
      "residual": 2.929642751054232e-14,
      "unique": false,
      "unknowns": 6,
      "values": [
        60.99999999999999,
        27.49999999999998,
        13.0,
        27.499999999999993,
        0.0,
        0.0
      ]
    },
    "reconstruction": {
      "confidence": 1.0,
      "name": "synthetic",
      "notes": [],
      "rank": 6,
      "redundancy_used": 0,
      "residual": 0.0,
      "unique": true,
      "unknowns": 6,
      "values": [
        61.0,
        18.0,
        13.0,
        37.0,
        37.0,
        93.0
      ]
    }
  },
  "domain": "reconstruction of incomplete synthetic vectors",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "information removed from a dataset can be recovered exactly when the remaining data is redundant, and the recovery is reported as unique only when it is",
  "implementation": "vqubits.reconstruct: the observations are stacked into a system, the system is solved, and the residual and the uniqueness of the solution are both reported",
  "limitations": [
    "the observations are exact; a noisy dataset would need a different treatment and is not covered here",
    "the constrained reconstruction is reported separately and is not checked against a truth vector"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "recovered 6/6 components, unique = True",
  "notes": "",
  "operations_completed": 12,
  "peak_rss_bytes": 0,
  "reference": "the original vector, which was never given to the reconstructor",
  "reference_result": [
    61.0,
    18.0,
    13.0,
    37.0,
    37.0,
    93.0
  ],
  "representation": "dense float vector (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
