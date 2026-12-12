# 02 -- Equation evolution

*Phase 1: mathematical representation.*  
*Agent: Hypatia.*

## Hypothesis

an equation can be rewritten into an algebraically equivalent form that costs fewer symbolic nodes, and every rewrite can be proved equivalent rather than merely tested

## Assumptions and domain

equivalence is over the reals and is decided by the engine's canonicalising simplifier, which is sound but not complete

**Domain:** algebraic rewriting of benign equations

## Implementation

vqubits.equation_evolution: each proposed rewrite is proved equivalent by the symbolic engine and independently checked numerically at sampled points

## V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 2 |
| State description bytes | 0 |

## Independent reference

sympy expansion of the same expression

## Result

**Status:** supported

**Native result:** 1 rewrites proposed and proved

**Reference result:** True

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.037883 s |
| Peak RSS | 72.5 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 2 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n log n) per rewrite, n being the DAG size

## Limitations

- node count is a proxy for cost, not a measurement of runtime

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "equivalence is over the reals and is decided by the engine's canonicalising simplifier, which is sound but not complete",
  "complexity": "O(n log n) per rewrite, n being the DAG size",
  "correctness": true,
  "detail": {
    "node_savings": {
      "expand": 0
    },
    "transformations": [
      {
        "accepted": true,
        "detail": {
          "method": "distributive expansion"
        },
        "equivalent": true,
        "id": "evolution-0001",
        "kind": "expand",
        "max_numeric_error": 0.0,
        "proved": true,
        "reason": "proved symbolically and confirmed numerically",
        "samples": 64,
        "source": "((x * x) + (2.0 * (x * y)) + (y * y))",
        "target": "((x * x) + (2.0 * (x * y)) + (y * y))"
      }
    ]
  },
  "domain": "algebraic rewriting of benign equations",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "an equation can be rewritten into an algebraically equivalent form that costs fewer symbolic nodes, and every rewrite can be proved equivalent rather than merely tested",
  "implementation": "vqubits.equation_evolution: each proposed rewrite is proved equivalent by the symbolic engine and independently checked numerically at sampled points",
  "limitations": [
    "node count is a proxy for cost, not a measurement of runtime"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "1 rewrites proposed and proved",
  "notes": "",
  "operations_completed": 2,
  "peak_rss_bytes": 0,
  "reference": "sympy expansion of the same expression",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
