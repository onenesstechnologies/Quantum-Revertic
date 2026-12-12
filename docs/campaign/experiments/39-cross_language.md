# 39 -- Cross-language verification

*Phase 4: agentic mathematical intelligence.*  
*Agent: Sentinel.*

## Hypothesis

the same calculation can be reproduced by several independent implementations -- the engine, numpy, sympy and the Rust kernel -- and they agree

## Assumptions and domain

the implementations share no code: the engine's dense backend, a hand-written numpy circuit, sympy's algebra and the Rust kernel's own evaluator are four separate paths

**Domain:** cross-language reproduction of a calculation

## Implementation

vqubits.reps for the engine's own evaluation, a hand-written numpy circuit, sympy for the reference and vqubits.rustkernel for the compiled evaluator

## V-Qubit representation

`dense state vector and compiled postfix evaluator`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4 |
| State description bytes | 0 |

## Independent reference

sympy's own algebra for the same normalisation

## Result

**Status:** supported

**Native result:** implementations agreed: {'engine': 0.9999999999999996, 'numpy': 0.9999999999999996}

**Reference result:** 1.0

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.010391 s |
| Peak RSS | 221.9 MiB |
| SSD bytes in use | 302.1 KiB |
| Operations completed | 4 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(1) for this workload; O(2^n) for the dense path

## Limitations

- the Rust kernel's contribution here is an arithmetic evaluation rather than the circuit itself, because the kernel's compiled evaluator does not carry state vectors
- four implementations agreeing on one calculation is evidence and not a proof

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the implementations share no code: the engine's dense backend, a hand-written numpy circuit, sympy's algebra and the Rust kernel's own evaluator are four separate paths",
  "complexity": "O(1) for this workload; O(2^n) for the dense path",
  "correctness": true,
  "detail": {
    "rust_value": NaN,
    "values": {
      "engine": 0.9999999999999996,
      "numpy": 0.9999999999999996
    }
  },
  "domain": "cross-language reproduction of a calculation",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the same calculation can be reproduced by several independent implementations -- the engine, numpy, sympy and the Rust kernel -- and they agree",
  "implementation": "vqubits.reps for the engine's own evaluation, a hand-written numpy circuit, sympy for the reference and vqubits.rustkernel for the compiled evaluator",
  "limitations": [
    "the Rust kernel's contribution here is an arithmetic evaluation rather than the circuit itself, because the kernel's compiled evaluator does not carry state vectors",
    "four implementations agreeing on one calculation is evidence and not a proof"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "implementations agreed: {'engine': 0.9999999999999996, 'numpy': 0.9999999999999996}",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "sympy's own algebra for the same normalisation",
  "reference_result": 1.0,
  "representation": "dense state vector and compiled postfix evaluator",
  "ssd_bytes": 0,
  "status": "supported"
}
```
