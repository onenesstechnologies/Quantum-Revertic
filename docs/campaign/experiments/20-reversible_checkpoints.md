# 20 -- Reversible checkpoints

*Phase 2: reversibility and reconstruction.*  
*Agent: Sentinel.*

## Hypothesis

a checkpoint restores the complete computational state: the quantum state *and* the position of the random-number generator, so a redrawn measurement takes the same branch

## Assumptions and domain

the generator is the engine's own numpy generator; its cursor is captured with the state at the moment of measurement

**Domain:** reversible checkpoints with generator state

## Implementation

vqubits.engine: a measurement records both a snapshot of the representation and a deep copy of the generator's state, and the undo restores both

## V-Qubit representation

`dense state vector (two qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 2 |
| Gates executed | 1 |
| Measurements executed | 2 |
| Operations completed | 4 |
| State description bytes | 64 |

## Independent reference

the branch drawn before the rollback

## Result

**Status:** supported

**Native result:** branch 0 redrawn as 0

**Reference result:** 0

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.016136 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 4 |
| Logical units addressed | 2 |
| Gates executed | 1 |

## Computational complexity

O(1) per checkpoint; O(2^n) to copy the state

## Limitations

- the redraw is reproducible because the generator is seeded; an unseeded generator would still be journalled, but the branch would not be predictable in advance
- the check that other seeds differ is statistical, over 24 draws

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the generator is the engine's own numpy generator; its cursor is captured with the state at the moment of measurement",
  "complexity": "O(1) per checkpoint; O(2^n) to copy the state",
  "correctness": true,
  "detail": {
    "first_branch": 0,
    "other_seeds_differing": 14,
    "second_branch": 0
  },
  "domain": "reversible checkpoints with generator state",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 1,
  "hypothesis": "a checkpoint restores the complete computational state: the quantum state *and* the position of the random-number generator, so a redrawn measurement takes the same branch",
  "implementation": "vqubits.engine: a measurement records both a snapshot of the representation and a deep copy of the generator's state, and the undo restores both",
  "limitations": [
    "the redraw is reproducible because the generator is seeded; an unseeded generator would still be journalled, but the branch would not be predictable in advance",
    "the check that other seeds differ is statistical, over 24 draws"
  ],
  "logical_units": 2,
  "measurements": 2,
  "native_result": "branch 0 redrawn as 0",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "the branch drawn before the rollback",
  "reference_result": 0,
  "representation": "dense state vector (two qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
