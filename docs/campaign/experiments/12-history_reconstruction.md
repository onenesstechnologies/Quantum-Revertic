# 12 -- Computational history reconstruction

*Phase 2: reversibility and reconstruction.*  
*Agent: Metis.*

## Hypothesis

the execution journal is complete: a state can be restored from it, and replaying the same operations afterwards reproduces the same state to within floating-point rounding

## Assumptions and domain

the journal records an inverse for every gate and a snapshot for every measurement; the restoration is exact in exact arithmetic, and in floating point it is exact to the rounding of the gates themselves

**Domain:** reversible execution with a journal

## Implementation

vqubits.engine: every gate appends an undo record to the trail, and rollback replays the undo records in reverse order

## V-Qubit representation

`dense state vector (three qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 3 |
| Gates executed | 6 |
| Measurements executed | 3 |
| Operations completed | 9 |
| State description bytes | 128 |

## Independent reference

the state vector before the operations

## Result

**Status:** supported

**Native result:** rolled back 6 operations; the restored state differs from the original by 2.220e-16

**Reference result:** [(1+0j), 0j, 0j, 0j, 0j, 0j, 0j, 0j]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.002933 s |
| Peak RSS | 76.6 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 9 |
| Logical units addressed | 3 |
| Gates executed | 6 |

## Computational complexity

O(k) for k undone operations, each O(2^n) for the state

## Limitations

- the restoration is exact mathematically but not bit for bit: a Hadamard applied twice leaves a residue of order 1e-17, so a digest of the state differs even though the state does not
- the rollback restores the state but not the measurement results already returned to the caller

## Raw record

```json
{
  "accuracy": 0.9999999999999998,
  "assumptions": "the journal records an inverse for every gate and a snapshot for every measurement; the restoration is exact in exact arithmetic, and in floating point it is exact to the rounding of the gates themselves",
  "complexity": "O(k) for k undone operations, each O(2^n) for the state",
  "correctness": true,
  "detail": {
    "measured_bits": [
      0,
      0,
      1
    ],
    "operations_undone": 6,
    "replay_deviation": 1.1102230246251565e-16,
    "restoration_deviation": 2.220446049250313e-16
  },
  "domain": "reversible execution with a journal",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 6,
  "hypothesis": "the execution journal is complete: a state can be restored from it, and replaying the same operations afterwards reproduces the same state to within floating-point rounding",
  "implementation": "vqubits.engine: every gate appends an undo record to the trail, and rollback replays the undo records in reverse order",
  "limitations": [
    "the restoration is exact mathematically but not bit for bit: a Hadamard applied twice leaves a residue of order 1e-17, so a digest of the state differs even though the state does not",
    "the rollback restores the state but not the measurement results already returned to the caller"
  ],
  "logical_units": 3,
  "measurements": 3,
  "native_result": "rolled back 6 operations; the restored state differs from the original by 2.220e-16",
  "notes": "",
  "operations_completed": 9,
  "peak_rss_bytes": 0,
  "reference": "the state vector before the operations",
  "reference_result": [
    "(1+0j)",
    "0j",
    "0j",
    "0j",
    "0j",
    "0j",
    "0j",
    "0j"
  ],
  "representation": "dense state vector (three qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
