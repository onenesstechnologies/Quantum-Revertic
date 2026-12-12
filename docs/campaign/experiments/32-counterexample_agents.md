# 32 -- Counterexample agents

*Phase 4: agentic mathematical intelligence.*  
*Agent: Hermes.*

## Hypothesis

a proposed identity that is false can be refuted by an explicit witness at which the two sides differ

## Assumptions and domain

the witness is found by a search over small rational points and then random points; a witness is a point, not a proof that no other point works

**Domain:** refutation of a false polynomial identity

## Implementation

vqubits.discovery.find_counterexample: the search tries small rational points first and then random ones, and the witness is returned with the refutation

## V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 32 |
| State description bytes | 0 |

## Independent reference

the witness checked by substituting it into both sides

## Result

**Status:** supported

**Native result:** refuted with a witness at {'x': -0.1325143487975895, 'y': -3.170976383125713}

**Reference result:** (10.913051015903157, 10.072651274978277)

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.003492 s |
| Peak RSS | 212.9 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 32 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(grid^d) for the grid search, d being the arity

## Limitations

- the counterexample search is a search: it finds a witness when one is easy to find, and does not prove that no witness exists when it fails

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the witness is found by a search over small rational points and then random points; a witness is a point, not a proof that no other point works",
  "complexity": "O(grid^d) for the grid search, d being the arity",
  "correctness": true,
  "detail": {
    "discovery": {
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
      "max_error": 0.8403997409248802,
      "name": "false-square-expansion",
      "promoted": false,
      "proved": false,
      "samples": 32,
      "statement": "(x + y) ^ 2 = x ^ 2 + y ^ 2",
      "verified_independently": false
    }
  },
  "domain": "refutation of a false polynomial identity",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a proposed identity that is false can be refuted by an explicit witness at which the two sides differ",
  "implementation": "vqubits.discovery.find_counterexample: the search tries small rational points first and then random ones, and the witness is returned with the refutation",
  "limitations": [
    "the counterexample search is a search: it finds a witness when one is easy to find, and does not prove that no witness exists when it fails"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "refuted with a witness at {'x': -0.1325143487975895, 'y': -3.170976383125713}",
  "notes": "",
  "operations_completed": 32,
  "peak_rss_bytes": 0,
  "reference": "the witness checked by substituting it into both sides",
  "reference_result": [
    10.913051015903157,
    10.072651274978277
  ],
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
