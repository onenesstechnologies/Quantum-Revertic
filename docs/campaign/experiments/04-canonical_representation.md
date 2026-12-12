# 04 -- Canonical representation

*Phase 1: mathematical representation.*  
*Agent: Hypatia.*

## Hypothesis

two expressions that denote the same mathematics have the same canonical form, so equality can be decided by comparing canonical forms rather than by testing at sample points

## Assumptions and domain

the simplifier is conservative: it never changes the value of an expression, so a canonical-form match is a proof of equality rather than evidence for it

**Domain:** canonical forms of elementary polynomial expressions

## Implementation

vqubits.symbolic.simplify: expressions are expanded into a sum of products with like terms collected and commutative operands ordered, then rendered as text

## V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 12 |
| State description bytes | 0 |

## Independent reference

sympy's own canonicalisation of the same pairs

## Result

**Status:** supported

**Native result:** 4/4 pairs share a canonical form

**Reference result:** True

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.240310 s |
| Peak RSS | 74.2 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 12 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n log n) in the number of DAG nodes

## Limitations

- the canonical form is complete for the polynomial fragment and incomplete for transcendental expressions

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the simplifier is conservative: it never changes the value of an expression, so a canonical-form match is a proof of equality rather than evidence for it",
  "complexity": "O(n log n) in the number of DAG nodes",
  "correctness": true,
  "detail": {
    "pairs": [
      [
        "x + 1",
        "1 + x"
      ],
      [
        "x * x",
        "x ^ 2"
      ],
      [
        "(x + 1) * (x - 1)",
        "x ^ 2 - 1"
      ],
      [
        "2 * (x + 3)",
        "2 * x + 6"
      ]
    ]
  },
  "domain": "canonical forms of elementary polynomial expressions",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "two expressions that denote the same mathematics have the same canonical form, so equality can be decided by comparing canonical forms rather than by testing at sample points",
  "implementation": "vqubits.symbolic.simplify: expressions are expanded into a sum of products with like terms collected and commutative operands ordered, then rendered as text",
  "limitations": [
    "the canonical form is complete for the polynomial fragment and incomplete for transcendental expressions"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "4/4 pairs share a canonical form",
  "notes": "",
  "operations_completed": 12,
  "peak_rss_bytes": 0,
  "reference": "sympy's own canonicalisation of the same pairs",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
