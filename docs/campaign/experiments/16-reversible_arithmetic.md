# 16 -- Reversible arithmetic

*Phase 2: reversibility and reconstruction.*  
*Agent: Metis.*

## Hypothesis

two numbers can be added reversibly: the sum is correct, the ancillas are returned to zero, and uncomputing the addition restores the inputs exactly

## Assumptions and domain

the addition is a ripple-carry adder over four bits; the carry out is a separate qubit; the ancillas are uncomputed by the adder itself

**Domain:** reversible binary arithmetic

## Implementation

vqubits.engine.add_into: the adder is a sequence of Toffoli and controlled-not gates that is journalled, so the whole addition can be undone

## V-Qubit representation

`dense state vector (thirteen qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 13 |
| Gates executed | 39 |
| Measurements executed | 13 |
| Operations completed | 16 |
| State description bytes | 131,072 |

## Independent reference

python's integer addition

## Result

**Status:** supported

**Native result:** 9 + 6 = 15 with carry 0, ancillas clean

**Reference result:** 15

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.047617 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 16 |
| Logical units addressed | 13 |
| Gates executed | 39 |

## Computational complexity

O(n) gates for an n-bit ripple-carry addition

## Limitations

- the adder is not fault-tolerant: it assumes the gates are exact
- only four-bit operands were tested

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the addition is a ripple-carry adder over four bits; the carry out is a separate qubit; the ancillas are uncomputed by the adder itself",
  "complexity": "O(n) gates for an n-bit ripple-carry addition",
  "correctness": true,
  "detail": {
    "ancillas_clean": true,
    "carry": 0,
    "left": 9,
    "restored_source": 6,
    "right": 6,
    "sum": 15
  },
  "domain": "reversible binary arithmetic",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 39,
  "hypothesis": "two numbers can be added reversibly: the sum is correct, the ancillas are returned to zero, and uncomputing the addition restores the inputs exactly",
  "implementation": "vqubits.engine.add_into: the adder is a sequence of Toffoli and controlled-not gates that is journalled, so the whole addition can be undone",
  "limitations": [
    "the adder is not fault-tolerant: it assumes the gates are exact",
    "only four-bit operands were tested"
  ],
  "logical_units": 13,
  "measurements": 13,
  "native_result": "9 + 6 = 15 with carry 0, ancillas clean",
  "notes": "",
  "operations_completed": 16,
  "peak_rss_bytes": 0,
  "reference": "python's integer addition",
  "reference_result": 15,
  "representation": "dense state vector (thirteen qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
