# 07 -- Symbolic compression

*Phase 1: mathematical representation.*  
*Agent: Eratosthenes.*

## Hypothesis

several hypotheses that share sub-expressions cost less when they share one expression graph than when each is built separately

## Assumptions and domain

sharing is measured by the number of distinct DAG nodes; the measurement counts nodes and not execution time

**Domain:** expression-graph sharing across related hypotheses

## Implementation

vqubits.multiverse: the hypotheses are interned into one shared graph, and the compression achieved is reported as a ratio of naive to unique node counts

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

counting the distinct nodes of the two expressions separately

## Result

**Status:** supported

**Native result:** 25 nodes naively, 5 unique

**Reference result:** 5

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.010327 s |
| Peak RSS | 74.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n) to intern, O(n) to traverse

## Limitations

- the compression ratio is a node count, not a runtime measurement; a shared node is not automatically a faster one

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "sharing is measured by the number of distinct DAG nodes; the measurement counts nodes and not execution time",
  "complexity": "O(n) to intern, O(n) to traverse",
  "correctness": true,
  "detail": {
    "compression_ratio": 5.0,
    "hypotheses": 3,
    "naive_nodes": 25,
    "nodes_saved": 20,
    "unique_nodes": 5
  },
  "domain": "expression-graph sharing across related hypotheses",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "several hypotheses that share sub-expressions cost less when they share one expression graph than when each is built separately",
  "implementation": "vqubits.multiverse: the hypotheses are interned into one shared graph, and the compression achieved is reported as a ratio of naive to unique node counts",
  "limitations": [
    "the compression ratio is a node count, not a runtime measurement; a shared node is not automatically a faster one"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "25 nodes naively, 5 unique",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "counting the distinct nodes of the two expressions separately",
  "reference_result": 5,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
