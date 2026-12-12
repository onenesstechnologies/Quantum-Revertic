# 15 -- Bidirectional equation validation

*Phase 2: reversibility and reconstruction.*  
*Agent: Archimedes.*

## Hypothesis

an invertible linear map can be inverted exactly, and the inverse is verified by composing the two in both directions

## Assumptions and domain

the map is square and non-singular; the recovery uses the Moore-Penrose pseudo-inverse, which is exact for an invertible map

**Domain:** bidirectional validation of invertible linear maps

## Implementation

vqubits.algebraic: invertibility is decided from the singular values, and the pre-image is recovered by the pseudo-inverse with the residual reported

## V-Qubit representation

`dense float matrix (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 8 |
| State description bytes | 0 |

## Independent reference

sympy's own inverse and matrix product

## Result

**Status:** supported

**Native result:** reversible = True, residual = 3.662e-15

**Reference result:** [1.00000000000000, 3.00000000000000]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007404 s |
| Peak RSS | 76.8 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 8 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n^3) for the pseudo-inverse

## Limitations

- the pseudo-inverse is the minimum-norm pre-image, so it is the unique answer only when the map is injective

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the map is square and non-singular; the recovery uses the Moore-Penrose pseudo-inverse, which is exact for an invertible map",
  "complexity": "O(n^3) for the pseudo-inverse",
  "correctness": true,
  "detail": {
    "recovery": {
      "discarded_singular_values": [],
      "estimate": [
        0.9999999999999999,
        2.999999999999999
      ],
      "note": "the estimate is the minimum-norm pre-image; it is the unique answer only when the map is injective",
      "recovered_exactly": true,
      "residual_norm": 3.66205343881779e-15,
      "retained_singular_values": [
        3.6180339887498953,
        1.381966011250105
      ]
    }
  },
  "domain": "bidirectional validation of invertible linear maps",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "an invertible linear map can be inverted exactly, and the inverse is verified by composing the two in both directions",
  "implementation": "vqubits.algebraic: invertibility is decided from the singular values, and the pre-image is recovered by the pseudo-inverse with the residual reported",
  "limitations": [
    "the pseudo-inverse is the minimum-norm pre-image, so it is the unique answer only when the map is injective"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "reversible = True, residual = 3.662e-15",
  "notes": "",
  "operations_completed": 8,
  "peak_rss_bytes": 0,
  "reference": "sympy's own inverse and matrix product",
  "reference_result": [
    "1.00000000000000",
    "3.00000000000000"
  ],
  "representation": "dense float matrix (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
