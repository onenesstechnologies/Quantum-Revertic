# 36 -- Computational complexity analysis

*Phase 4: agentic mathematical intelligence.*  
*Agent: Archimedes.*

## Hypothesis

the compressed description of a structured family costs the same whatever the number of logical units, while the dense baseline grows exponentially with the number of qubits

## Assumptions and domain

the measurement is a wall-clock timing on one host and is noisy; the byte counts are exact and carry the argument, and the timings are reported alongside them

**Domain:** scaling of state descriptions

## Implementation

vqubits.reps: the family backends and the dense backend are both measured at a range of sizes, and the two curves are compared

## V-Qubit representation

`GHZ family and dense state vector`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 80 |
| State description bytes | 0 |

## Independent reference

the amplitude count 2**n the dense backend must hold

## Result

**Status:** supported

**Native result:** a family of up to 1,000,000 units costs 64 bytes; a dense state of 24 qubits costs 268,435,456 bytes

**Reference result:** [4096, 65536, 1048576, 16777216, 268435456]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000941 s |
| Peak RSS | 213.1 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 80 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(1) for the family description, O(2^n) for the dense state

## Limitations

- the timings are single measurements on one host and are noisy; the byte counts are the reliable part of the measurement
- the growth is measured for the dense baseline only up to the 24-qubit limit the engine imposes

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the measurement is a wall-clock timing on one host and is noisy; the byte counts are exact and carry the argument, and the timings are reported alongside them",
  "complexity": "O(1) for the family description, O(2^n) for the dense state",
  "correctness": true,
  "detail": {
    "dense": [
      {
        "bytes": 4096,
        "qubits": 8,
        "seconds": 4.25000034738332e-05
      },
      {
        "bytes": 65536,
        "qubits": 12,
        "seconds": 6.739999662386253e-05
      },
      {
        "bytes": 1048576,
        "qubits": 16,
        "seconds": 6.320000102277845e-05
      },
      {
        "bytes": 16777216,
        "qubits": 20,
        "seconds": 4.27999984822236e-05
      },
      {
        "bytes": 268435456,
        "qubits": 24,
        "seconds": 4.949999856762588e-05
      }
    ],
    "dense_growth_factor": 65536.0,
    "family": [
      {
        "description_bytes": 64,
        "scale": 100,
        "seconds": 3.1100003980100155e-05
      },
      {
        "description_bytes": 64,
        "scale": 1000,
        "seconds": 5.199995939619839e-06
      },
      {
        "description_bytes": 64,
        "scale": 10000,
        "seconds": 2.4999972083605826e-06
      },
      {
        "description_bytes": 64,
        "scale": 100000,
        "seconds": 1.7999991541728377e-06
      },
      {
        "description_bytes": 64,
        "scale": 1000000,
        "seconds": 1.6999983927235007e-06
      }
    ]
  },
  "domain": "scaling of state descriptions",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the compressed description of a structured family costs the same whatever the number of logical units, while the dense baseline grows exponentially with the number of qubits",
  "implementation": "vqubits.reps: the family backends and the dense backend are both measured at a range of sizes, and the two curves are compared",
  "limitations": [
    "the timings are single measurements on one host and are noisy; the byte counts are the reliable part of the measurement",
    "the growth is measured for the dense baseline only up to the 24-qubit limit the engine imposes"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "a family of up to 1,000,000 units costs 64 bytes; a dense state of 24 qubits costs 268,435,456 bytes",
  "notes": "",
  "operations_completed": 80,
  "peak_rss_bytes": 0,
  "reference": "the amplitude count 2**n the dense backend must hold",
  "reference_result": [
    4096,
    65536,
    1048576,
    16777216,
    268435456
  ],
  "representation": "GHZ family and dense state vector",
  "ssd_bytes": 0,
  "status": "supported"
}
```
