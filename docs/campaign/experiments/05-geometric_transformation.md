# 05 -- Geometric transformation of curve points

*Phase 1: mathematical representation.*  
*Agent: Euclid.*

## Hypothesis

the affine, projective and Jacobian coordinate systems describe the same group: the group law computed in any of them agrees with the affine law on every tested pair of points

## Assumptions and domain

the curve y^2 = x^3 - 3x + 7 over GF(2^31 - 1) is nonsingular, and the field arithmetic is exact integer arithmetic

**Domain:** elliptic curve group law over a prime field

## Implementation

vqubits.curves: the same curve is implemented in three coordinate systems; each law was verified symbolically against the affine slope with SymPy before being written down

## V-Qubit representation

`finite-field points (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 108 |
| State description bytes | 0 |

## Independent reference

an independent affine implementation over the same field

## Result

**Status:** supported

**Native result:** 36 point pairs agreed across all three systems

**Reference result:** True

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.017544 s |
| Peak RSS | 74.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 108 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(1) field operations per addition in all three systems; the affine law performs one modular inversion per addition and the Jacobian law performs none

## Limitations

- only six points were used, so the test exercises the law but does not probe the whole group
- the inversion counts are counted from the formulas, not timed

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the curve y^2 = x^3 - 3x + 7 over GF(2^31 - 1) is nonsingular, and the field arithmetic is exact integer arithmetic",
  "complexity": "O(1) field operations per addition in all three systems; the affine law performs one modular inversion per addition and the Jacobian law performs none",
  "correctness": true,
  "detail": {
    "curve": {
      "a": 2147483644,
      "b": 7,
      "discriminant": 1215,
      "j_invariant": 429496691,
      "name": "y^2 = x^3 + 2147483644x + 7 over GF(2147483647)",
      "nonsingular": true,
      "prime": 2147483647
    },
    "inversions_affine": 36,
    "inversions_jacobian": 0,
    "points": [
      [
        1483487313,
        1089676188
      ],
      [
        1464439314,
        5655584
      ],
      [
        22303917,
        1278061028
      ],
      [
        830087240,
        1159392055
      ],
      [
        1006139527,
        1888993228
      ],
      [
        1413186558,
        1495359372
      ]
    ]
  },
  "domain": "elliptic curve group law over a prime field",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the affine, projective and Jacobian coordinate systems describe the same group: the group law computed in any of them agrees with the affine law on every tested pair of points",
  "implementation": "vqubits.curves: the same curve is implemented in three coordinate systems; each law was verified symbolically against the affine slope with SymPy before being written down",
  "limitations": [
    "only six points were used, so the test exercises the law but does not probe the whole group",
    "the inversion counts are counted from the formulas, not timed"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "36 point pairs agreed across all three systems",
  "notes": "",
  "operations_completed": 108,
  "peak_rss_bytes": 0,
  "reference": "an independent affine implementation over the same field",
  "reference_result": true,
  "representation": "finite-field points (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
