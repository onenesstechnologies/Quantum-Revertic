# 31 -- Conjecture generation

*Phase 4: agentic mathematical intelligence.*  
*Agent: Argus.*

## Hypothesis

identities proposed from a grammar of algebraic forms can be separated into those that hold and those that do not, and the false ones are refuted with a witness rather than merely rejected

## Assumptions and domain

the grammar is a fixed set of algebraic shapes with a known perturbation; the survivors are proved symbolically and the refuted ones come with a concrete counterexample

**Domain:** proposed polynomial and trigonometric identities

## Implementation

vqubits.discovery: the engine proposes candidates, tests them numerically, refutes the false ones with a counterexample and proves the survivors symbolically

## V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 1,024 |
| State description bytes | 0 |

## Independent reference

sympy's own verification of the surviving candidates

## Result

**Status:** supported

**Native result:** 5 survived with a proof, 3 survived on numeric evidence only, 8 refuted with witnesses

**Reference result:** 5

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 1.158332 s |
| Peak RSS | 212.9 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 1,024 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(samples * n) per candidate, n being the DAG size

## Limitations

- the grammar is fixed and small, so the campaign establishes the machinery rather than the productivity of the search
- a numerical test is evidence and a symbolic proof is a proof: the record keeps the two apart
- the engine's simplifier cannot prove the transcendental identity or the like, so 3 candidate(s) survived on numeric evidence only

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the grammar is a fixed set of algebraic shapes with a known perturbation; the survivors are proved symbolically and the refuted ones come with a concrete counterexample",
  "complexity": "O(samples * n) per candidate, n being the DAG size",
  "correctness": true,
  "detail": {
    "candidates": 16,
    "numeric_only_survivors": [
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x"
          ]
        },
        "holds": true,
        "max_error": 2.220446049250313e-16,
        "name": "pythagorean_trig",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "sin(x) ^ 2 + cos(x) ^ 2 = 1",
        "verified_independently": true
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 2.842170943040401e-14,
        "name": "exponential_product",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "exp(x) * exp(y) = exp(x + y)",
        "verified_independently": true
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 2.7755575615628914e-16,
        "name": "logarithm_of_a_product",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "log(x * y) = log(x) + log(y)",
        "verified_independently": false
      }
    ],
    "proved_survivors": [
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "square_of_a_sum",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x + y) ^ 2 = x ^ 2 + 2 * x * y + y ^ 2",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "square_of_a_difference",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x - y) ^ 2 = x ^ 2 - 2 * x * y + y ^ 2",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "difference_of_squares",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x + y) * (x - y) = x ^ 2 - y ^ 2",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "difference_of_cubes",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "x ^ 3 - y ^ 3 = (x - y) * (x ^ 2 + x * y + y ^ 2)",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y",
            "z"
          ]
        },
        "holds": true,
        "max_error": 3.552713678800501e-15,
        "name": "distributive",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x + y) * (x + z) = x ^ 2 + x * y + x * z + y * z",
        "verified_independently": false
      }
    ],
    "refuted": [
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "square_of_a_sum-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x + y) ^ 2 = (x ^ 2 + 2 * x * y + y ^ 2) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "square_of_a_difference-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x - y) ^ 2 = (x ^ 2 - 2 * x * y + y ^ 2) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "difference_of_squares-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x + y) * (x - y) = (x ^ 2 - y ^ 2) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "difference_of_cubes-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "x ^ 3 - y ^ 3 = ((x - y) * (x ^ 2 + x * y + y ^ 2)) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "pythagorean_trig-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "sin(x) ^ 2 + cos(x) ^ 2 = (1) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "exponential_product-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "exp(x) * exp(y) = (exp(x + y)) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": 1.8293712242876508,
          "y": 3.5302607240798665
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "logarithm_of_a_product-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "log(x * y) = (log(x) + log(y)) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713,
          "z": -1.6671573086468863
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y",
            "z"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "distributive-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x + y) * (x + z) = (x ^ 2 + x * y + x * z + y * z) + 1",
        "verified_independently": false
      }
    ]
  },
  "domain": "proposed polynomial and trigonometric identities",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "identities proposed from a grammar of algebraic forms can be separated into those that hold and those that do not, and the false ones are refuted with a witness rather than merely rejected",
  "implementation": "vqubits.discovery: the engine proposes candidates, tests them numerically, refutes the false ones with a counterexample and proves the survivors symbolically",
  "limitations": [
    "the grammar is fixed and small, so the campaign establishes the machinery rather than the productivity of the search",
    "a numerical test is evidence and a symbolic proof is a proof: the record keeps the two apart",
    "the engine's simplifier cannot prove the transcendental identity or the like, so 3 candidate(s) survived on numeric evidence only"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "5 survived with a proof, 3 survived on numeric evidence only, 8 refuted with witnesses",
  "notes": "",
  "operations_completed": 1024,
  "peak_rss_bytes": 0,
  "reference": "sympy's own verification of the surviving candidates",
  "reference_result": 5,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
