# 13 -- Information-loss detection

*Phase 2: reversibility and reconstruction.*  
*Agent: Euclid.*

## Hypothesis

a rank-deficient linear map destroys exactly as much information as its null space is wide, and the destroyed directions can be named

## Assumptions and domain

the map is linear over the reals; the null space is computed from the singular value decomposition with a tolerance of 1e-10 of the largest singular value

**Domain:** information loss in linear maps

## Implementation

vqubits.algebraic: the rank is read off the singular values, the null space basis is taken from the right singular vectors, and the verdict is stated rather than inferred

## V-Qubit representation

`dense float matrix (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4 |
| State description bytes | 0 |

## Independent reference

sympy's own rank and nullspace of the same matrix

## Result

**Status:** supported

**Native result:** rank 1, nullity 1, lost fraction 0.50

**Reference result:** (1, 1)

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.013230 s |
| Peak RSS | 76.6 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 4 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n^3) for the singular value decomposition

## Limitations

- the null space is computed numerically, so a matrix that is nearly singular may be reported as singular or not depending on the tolerance

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the map is linear over the reals; the null space is computed from the singular value decomposition with a tolerance of 1e-10 of the largest singular value",
  "complexity": "O(n^3) for the singular value decomposition",
  "correctness": true,
  "detail": {
    "analysis": {
      "condition_number": Infinity,
      "determinant": 0.0,
      "invertible": false,
      "lost_dimensions": 1,
      "lost_fraction": 0.5,
      "name": "projection",
      "notes": [
        "the map has a 1-dimensional null space: 1 dimension(s) of information cannot be recovered from the output"
      ],
      "nullity": 1,
      "rank": 1,
      "reversible": false,
      "shape": [
        2,
        2
      ],
      "singular_values": [
        1.0,
        0.0
      ]
    },
    "loss": {
      "lost_fraction": 0.5,
      "name": "projection",
      "note": "every vector in the null space is annihilated; inputs differing along those directions cannot be told apart by the output",
      "null_space_basis": [
        [
          0.0,
          1.0
        ]
      ],
      "nullity": 1,
      "rank": 1,
      "recoverable": false
    }
  },
  "domain": "information loss in linear maps",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a rank-deficient linear map destroys exactly as much information as its null space is wide, and the destroyed directions can be named",
  "implementation": "vqubits.algebraic: the rank is read off the singular values, the null space basis is taken from the right singular vectors, and the verdict is stated rather than inferred",
  "limitations": [
    "the null space is computed numerically, so a matrix that is nearly singular may be reported as singular or not depending on the tolerance"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "rank 1, nullity 1, lost fraction 0.50",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "sympy's own rank and nullspace of the same matrix",
  "reference_result": [
    1,
    1
  ],
  "representation": "dense float matrix (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
