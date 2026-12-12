# 08 -- Multi-representation computation

*Phase 1: mathematical representation.*  
*Agent: Eratosthenes.*

## Hypothesis

a linear system solved by exact rational arithmetic, by the engine's symbolic solver and by a dense float solver gives the same answer, so the representations corroborate one another

## Assumptions and domain

the system is non-singular; the float solver is the least trustworthy of the three and is the one that would expose a disagreement

**Domain:** solution of a 2x2 linear system over the reals

## Implementation

vqubits.convergence: three solvers run in isolation and their answers are compared, with any dissent attributed to a named method rather than averaged away

## V-Qubit representation

`symbolic DAG and dense float array`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

## Independent reference

sympy's exact solution of the same system

## Result

**Status:** supported

**Native result:** consensus 4.0, grade: corroborated by every independent method

**Reference result:** 4.0

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.064481 s |
| Peak RSS | 75.8 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n^3) for the dense solver, O(n) for exact rational elimination

## Limitations

- the system is tiny; the techniques does not establish that the methods agree at scale

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the system is non-singular; the float solver is the least trustworthy of the three and is the one that would expose a disagreement",
  "complexity": "O(n^3) for the dense solver, O(n) for exact rational elimination",
  "correctness": true,
  "detail": {
    "agreed": true,
    "consensus": 4.0,
    "detail": {
      "deviations": {
        "numeric": 0.0,
        "rational": 0.0,
        "symbolic": 0.0
      },
      "failures": [],
      "note": "the consensus is the median of the independent answers; it is reported even when the methods disagree",
      "solvers": 3,
      "usable": 3
    },
    "dissenters": [],
    "grade": "corroborated by every independent method",
    "max_deviation": 0.0,
    "problem": "the sum of the solution of [[2,1],[1,3]] x = [5,10]",
    "results": [
      {
        "detail": {},
        "elapsed": 0.00022560000070370734,
        "name": "symbolic",
        "representation": "expression DAG",
        "value": 4.0
      },
      {
        "detail": {},
        "elapsed": 0.0003256999989389442,
        "name": "numeric",
        "representation": "dense float array",
        "value": 4.0
      },
      {
        "detail": {},
        "elapsed": 8.280000474769622e-05,
        "name": "rational",
        "representation": "exact Fraction",
        "value": 4.0
      }
    ],
    "tolerance": 1e-09
  },
  "domain": "solution of a 2x2 linear system over the reals",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a linear system solved by exact rational arithmetic, by the engine's symbolic solver and by a dense float solver gives the same answer, so the representations corroborate one another",
  "implementation": "vqubits.convergence: three solvers run in isolation and their answers are compared, with any dissent attributed to a named method rather than averaged away",
  "limitations": [
    "the system is tiny; the techniques does not establish that the methods agree at scale"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "consensus 4.0, grade: corroborated by every independent method",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "sympy's exact solution of the same system",
  "reference_result": 4.0,
  "representation": "symbolic DAG and dense float array",
  "ssd_bytes": 0,
  "status": "supported"
}
```
