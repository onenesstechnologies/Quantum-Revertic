# 21 -- Symbolic superposition

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hephaestus.*

## Hypothesis

a structured family of states can be described in a constant number of bytes however many logical units it spans, and the description denotes a genuine family rather than one state

## Assumptions and domain

the GHZ family is one of the structured backends; a family that does not compress would not have this property

**Domain:** compressed descriptions of families of quantum states

## Implementation

vqubits.reps: the GHZ-family backend stores a phase rather than amplitudes, so its description is constant in the number of units

## V-Qubit representation

`GHZ family (a compressed family of states)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 10,000,000 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 64 |
| State description bytes | 0 |

## Independent reference

the number of distinct states the description denotes

## Result

**Status:** supported

**Native result:** 10,000,000 logical units described in 64 bytes

**Reference result:** 2

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000604 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 64 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(1) description for n units, against O(2^n) dense

## Limitations

- the dense comparison is an estimate of the amplitude count, not an allocation: the dense state was never built
- ten million logical units were *described*, not simulated: no gate was executed on them

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the GHZ family is one of the structured backends; a family that does not compress would not have this property",
  "complexity": "O(1) description for n units, against O(2^n) dense",
  "correctness": true,
  "detail": {
    "dense_estimate_bytes": "1e3010301",
    "dense_estimate_bytes_log10": 3010301.1607597945,
    "description_bytes": 64,
    "logical_units": 10000000,
    "sampled_phases": 2
  },
  "domain": "compressed descriptions of families of quantum states",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a structured family of states can be described in a constant number of bytes however many logical units it spans, and the description denotes a genuine family rather than one state",
  "implementation": "vqubits.reps: the GHZ-family backend stores a phase rather than amplitudes, so its description is constant in the number of units",
  "limitations": [
    "the dense comparison is an estimate of the amplitude count, not an allocation: the dense state was never built",
    "ten million logical units were *described*, not simulated: no gate was executed on them"
  ],
  "logical_units": 10000000,
  "measurements": 0,
  "native_result": "10,000,000 logical units described in 64 bytes",
  "notes": "",
  "operations_completed": 64,
  "peak_rss_bytes": 0,
  "reference": "the number of distinct states the description denotes",
  "reference_result": 2,
  "representation": "GHZ family (a compressed family of states)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
