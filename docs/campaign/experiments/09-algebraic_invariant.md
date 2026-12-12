# 09 -- Algebraic invariant discovery

*Phase 1: mathematical representation.*  
*Agent: Hypatia.*

## Hypothesis

a family of linear maps that preserves a common quadratic form can have that form found by solving a linear system, and the form found is preserved exactly

## Assumptions and domain

the maps act on the reals; the conserved form is symmetric; a non-trivial form exists for the rotation and reflection but not for the two shears

**Domain:** linear invariants of a family of 2x2 real matrices

## Implementation

vqubits.invariants: the condition A^T Q A = Q is linear in the entries of the symmetric matrix Q, so the conserved forms are the null space of the constraint matrix, found by an SVD

## V-Qubit representation

`dense float matrices (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 8 |
| State description bytes | 0 |

## Independent reference

direct substitution of the candidate form into every map

## Result

**Status:** supported

**Native result:** 1 conserved form(s) with residual 0.000e+00

**Reference result:** 0.0

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.016039 s |
| Peak RSS | 76.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 8 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(d^6) for the null space of the d-by-d constraint matrix

## Limitations

- only quadratic forms are searched for; a family may preserve a higher-degree invariant that this search would miss
- the search finds a basis of the conserved space, not a single canonical generator

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the maps act on the reals; the conserved form is symmetric; a non-trivial form exists for the rotation and reflection but not for the two shears",
  "complexity": "O(d^6) for the null space of the d-by-d constraint matrix",
  "correctness": true,
  "detail": {
    "rotation_reflection": {
      "checked": 2,
      "detail": {
        "constraint_rows": 8,
        "note": "the null space of the constraint matrix is the space of conserved forms; each candidate is verified against every map afterwards",
        "nullity": 1,
        "rank": 2,
        "tolerance": 1e-09,
        "unknowns": 3
      },
      "dimension": 2,
      "invariants": [
        {
          "description": "a symmetric form Q with A^T Q A = Q for every map in the family; the value x^T Q x is therefore unchanged",
          "matrix": [
            [
              -1.0,
              0.0
            ],
            [
              0.0,
              -1.0
            ]
          ],
          "name": "q_1"
        }
      ],
      "maps": 2,
      "residual": 0.0
    },
    "shears": {
      "checked": 0,
      "detail": {
        "constraint_rows": 8,
        "note": "the null space of the constraint matrix is the space of conserved forms; each candidate is verified against every map afterwards",
        "nullity": 0,
        "rank": 3,
        "tolerance": 1e-09,
        "unknowns": 3
      },
      "dimension": 2,
      "invariants": [],
      "maps": 2,
      "residual": 0.0
    }
  },
  "domain": "linear invariants of a family of 2x2 real matrices",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a family of linear maps that preserves a common quadratic form can have that form found by solving a linear system, and the form found is preserved exactly",
  "implementation": "vqubits.invariants: the condition A^T Q A = Q is linear in the entries of the symmetric matrix Q, so the conserved forms are the null space of the constraint matrix, found by an SVD",
  "limitations": [
    "only quadratic forms are searched for; a family may preserve a higher-degree invariant that this search would miss",
    "the search finds a basis of the conserved space, not a single canonical generator"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "1 conserved form(s) with residual 0.000e+00",
  "notes": "",
  "operations_completed": 8,
  "peak_rss_bytes": 0,
  "reference": "direct substitution of the candidate form into every map",
  "reference_result": 0.0,
  "representation": "dense float matrices (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
