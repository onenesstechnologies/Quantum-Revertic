# 01 -- Symbolic fusion

*Phase 1: mathematical representation.*  
*Agent: Metis.*

## Hypothesis

fusing (x+1)(x-1) and x^2-1 into a single expression yields an expression that is provably equal to zero

## Assumptions and domain

the expression DAG is exact over the reals; the identity is a polynomial identity and holds for every real x

**Domain:** polynomial identities over the reals

## Implementation

vqubits.symbolic: the two expressions are parsed into the engine's DAG and fused by addition; the result is then proved equal to zero by the engine's own simplifier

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

sympy simplify of the same expression pair

## Result

**Status:** supported

**Native result:** proved equal to zero by the engine's simplifier

**Reference result:** True

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 2.252681 s |
| Peak RSS | 72.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n log n) in the number of DAG nodes

## Limitations

- the fusion is a symbolic addition, not a quantum operation; no gates were executed and no V-Qubit was allocated

## Note

the engine and sympy agree, which is the only reason this counts as evidence rather than as a self-consistency check

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the expression DAG is exact over the reals; the identity is a polynomial identity and holds for every real x",
  "complexity": "O(n log n) in the number of DAG nodes",
  "correctness": true,
  "detail": {
    "left": "((x + 1.0) * (x + (-1.0 * 1.0)))",
    "right": "((x ^ 2.0) + (-1.0 * 1.0))"
  },
  "domain": "polynomial identities over the reals",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "fusing (x+1)(x-1) and x^2-1 into a single expression yields an expression that is provably equal to zero",
  "implementation": "vqubits.symbolic: the two expressions are parsed into the engine's DAG and fused by addition; the result is then proved equal to zero by the engine's own simplifier",
  "limitations": [
    "the fusion is a symbolic addition, not a quantum operation; no gates were executed and no V-Qubit was allocated"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "proved equal to zero by the engine's simplifier",
  "notes": "the engine and sympy agree, which is the only reason this counts as evidence rather than as a self-consistency check",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "sympy simplify of the same expression pair",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
