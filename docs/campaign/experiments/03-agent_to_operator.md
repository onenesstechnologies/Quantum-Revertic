# 03 -- Agent-to-operator transformation

*Phase 1: mathematical representation.*  
*Agent: Eratosthenes.*

## Hypothesis

an approved agent program can be turned into a mathematical operator whose composition with another operator is provably equivalent to and reversible as the two applied in sequence

## Assumptions and domain

the operators are one-dimensional and invertible on the reals; the verification samples 32 random inputs

**Domain:** composition of invertible scalar operators

## Implementation

vqubits.operator_fusion: the composite is installed in a content-addressed registry only after its equivalence and its reversibility have both been verified

## V-Qubit representation

`operator registry (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 64 |
| State description bytes | 0 |

## Independent reference

direct evaluation of the composed map in plain Python

## Result

**Status:** supported

**Native result:** composite 'scale∘shift' installed and verified

**Reference result:** True

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007595 s |
| Peak RSS | 72.6 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 64 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(trials) per verification, O(1) per application

## Limitations

- the operators act on one dimension; the campaign does not establish the result for general linear operators

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the operators are one-dimensional and invertible on the reals; the verification samples 32 random inputs",
  "complexity": "O(trials) per verification, O(1) per application",
  "correctness": true,
  "detail": {
    "composite": "scale\u2218shift",
    "correctness_verified": true,
    "created": 1797046961.6213727,
    "detail": {
      "arity": 1,
      "correctness_error": 0.0,
      "expected_supplied": false,
      "tolerance": 1e-09
    },
    "equivalence_verified": true,
    "id": "opfusion-0001",
    "installed": true,
    "left": "scale",
    "max_equivalence_error": 0.0,
    "max_reversibility_error": 0.0,
    "reversibility_verified": true,
    "right": "shift"
  },
  "domain": "composition of invertible scalar operators",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "an approved agent program can be turned into a mathematical operator whose composition with another operator is provably equivalent to and reversible as the two applied in sequence",
  "implementation": "vqubits.operator_fusion: the composite is installed in a content-addressed registry only after its equivalence and its reversibility have both been verified",
  "limitations": [
    "the operators act on one dimension; the campaign does not establish the result for general linear operators"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "composite 'scale\u2218shift' installed and verified",
  "notes": "",
  "operations_completed": 64,
  "peak_rss_bytes": 0,
  "reference": "direct evaluation of the composed map in plain Python",
  "reference_result": true,
  "representation": "operator registry (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
