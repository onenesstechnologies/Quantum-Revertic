# 19 -- Constraint consistency

*Phase 2: reversibility and reconstruction.*  
*Agent: Euclid.*

## Hypothesis

a system of linear constraints is decided exactly: a consistent system is solved, and a contradictory one produces a certificate rather than a shrug

## Assumptions and domain

the rational elimination uses exact fractions, so the verdict cannot be a floating-point artefact

**Domain:** consistency of linear constraint systems

## Implementation

vqubits.invariants: Gauss-Jordan elimination over the rationals or over GF(2) either produces a solution or reduces a row to the contradiction 0 = c, and the certificate is reported

## V-Qubit representation

`exact rational arithmetic (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 12 |
| State description bytes | 0 |

## Independent reference

an exhaustive search over the solutions of each system

## Result

**Status:** supported

**Native result:** consistent system solved; contradictory system certified: True

**Reference result:** 18

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001595 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 12 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n^3) for the elimination, O(n) extra space

## Limitations

- the exhaustive reference searches a bounded range, so it confirms the small systems only
- the systems are linear; non-linear constraints are not covered

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the rational elimination uses exact fractions, so the verdict cannot be a floating-point artefact",
  "complexity": "O(n^3) for the elimination, O(n) extra space",
  "correctness": true,
  "detail": {
    "consistent": {
      "certificate": "",
      "consistent": true,
      "detail": {
        "method": "exact rational Gauss-Jordan elimination"
      },
      "equations": 2,
      "free_variables": 1,
      "rank": 1,
      "solution": [
        3.0,
        0.0
      ],
      "unknowns": 2,
      "witness": null
    },
    "contradictory": {
      "certificate": "the elimination produced the row 0 = -2 (a non-zero right-hand side with no coefficients), so the constraints cannot hold together",
      "consistent": false,
      "detail": {
        "method": "exact rational Gauss-Jordan elimination"
      },
      "equations": 2,
      "free_variables": 1,
      "rank": 1,
      "solution": null,
      "unknowns": 2,
      "witness": {
        "contradiction": -2.0
      }
    },
    "gf2": {
      "certificate": "",
      "consistent": true,
      "detail": {
        "method": "GF(2) Gauss-Jordan elimination"
      },
      "equations": 2,
      "free_variables": 0,
      "rank": 2,
      "solution": [
        0.0,
        1.0
      ],
      "unknowns": 2,
      "witness": null
    }
  },
  "domain": "consistency of linear constraint systems",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a system of linear constraints is decided exactly: a consistent system is solved, and a contradictory one produces a certificate rather than a shrug",
  "implementation": "vqubits.invariants: Gauss-Jordan elimination over the rationals or over GF(2) either produces a solution or reduces a row to the contradiction 0 = c, and the certificate is reported",
  "limitations": [
    "the exhaustive reference searches a bounded range, so it confirms the small systems only",
    "the systems are linear; non-linear constraints are not covered"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "consistent system solved; contradictory system certified: True",
  "notes": "",
  "operations_completed": 12,
  "peak_rss_bytes": 0,
  "reference": "an exhaustive search over the solutions of each system",
  "reference_result": 18,
  "representation": "exact rational arithmetic (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
