# 10 -- Mathematical decomposition

*Phase 1: mathematical representation.*  
*Agent: Argus.*

## Hypothesis

a compound expression decomposes into parts that can each be verified independently, and the parts recombine into the original exactly

## Assumptions and domain

decomposition is by the top-level sum and product structure; the recombination is checked symbolically rather than assumed

**Domain:** decomposition of elementary polynomial expressions

## Implementation

vqubits.invariants.decompose_expression: the expression's top structure is split, and the recombination is compared with the original by the symbolic engine's own proof procedure

## V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

## Independent reference

sympy's own expansion of the same expression

## Result

**Status:** supported

**Native result:** 2 parts, recombination verified

**Reference result:** 7

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007469 s |
| Peak RSS | 76.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n) in the number of top-level parts

## Limitations

- the decomposition is shallow: nested structure inside a part is not broken down further

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "decomposition is by the top-level sum and product structure; the recombination is checked symbolically rather than assumed",
  "complexity": "O(n) in the number of top-level parts",
  "correctness": true,
  "detail": {
    "node_count": 17,
    "note": "each part can be verified on its own; the recombination is checked symbolically against the original expression",
    "operation": "add",
    "part_count": 2,
    "parts": [
      "((x + 1.0) * (y + 2.0))",
      "((z + (-1.0 * 3.0)) * (w + 4.0))"
    ],
    "recombined_equals_original": true,
    "variables": [
      "w",
      "x",
      "y",
      "z"
    ]
  },
  "domain": "decomposition of elementary polynomial expressions",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a compound expression decomposes into parts that can each be verified independently, and the parts recombine into the original exactly",
  "implementation": "vqubits.invariants.decompose_expression: the expression's top structure is split, and the recombination is compared with the original by the symbolic engine's own proof procedure",
  "limitations": [
    "the decomposition is shallow: nested structure inside a part is not broken down further"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "2 parts, recombination verified",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "sympy's own expansion of the same expression",
  "reference_result": 7,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
