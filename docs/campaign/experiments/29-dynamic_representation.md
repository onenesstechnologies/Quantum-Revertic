# 29 -- Dynamic representation switching

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hermes.*

## Hypothesis

the backend that holds a state can be switched at run time without changing the mathematics, and a switch that could change it is refused

## Assumptions and domain

the state is separable, so the product and symbolic backends can hold it exactly; the uniform-product backend cannot hold a state whose qubits differ, and must refuse it

**Domain:** dynamic selection of a state representation

## Implementation

vqubits.reincarnation: the switch is refused unless the target can hold the state, and the result is verified by comparing the two descriptions

## V-Qubit representation

`dense, product, uniform product and symbolic backends`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 6 |
| Gates executed | 5 |
| Measurements executed | 0 |
| Operations completed | 9 |
| State description bytes | 256 |

## Independent reference

the state vector before the switches

## Result

**Status:** supported

**Native result:** 2 backends held the same state and 1 refused it

**Reference result:** [(0.7071067811865475+0j), (0.5+0.5j), 0j, 0j]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.006284 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 9 |
| Logical units addressed | 6 |
| Gates executed | 5 |

## Computational complexity

O(2^n) for each switch and its verification

## Limitations

- the comparison is numerical, to within 1e-9
- the switches were made on separate groups rather than one group switched repeatedly, because a reincarnation starts from the dense backend

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the state is separable, so the product and symbolic backends can hold it exactly; the uniform-product backend cannot hold a state whose qubits differ, and must refuse it",
  "complexity": "O(2^n) for each switch and its verification",
  "correctness": true,
  "detail": {
    "available_kinds": [
      "dense",
      "product",
      "uniform_product",
      "ghz_family",
      "bell_pair_family",
      "stabilizer",
      "symbolic"
    ],
    "refused": [
      {
        "reason": "the migration to 'uniform_product' changed the state (discrepancy inf); the original representation was kept",
        "target": "uniform_product"
      }
    ],
    "switched": [
      {
        "deviation": 1.5700924586837752e-16,
        "faithful": true,
        "kind": "product",
        "target": "product"
      },
      {
        "deviation": 1.5700924586837752e-16,
        "faithful": true,
        "kind": "symbolic",
        "target": "symbolic"
      }
    ]
  },
  "domain": "dynamic selection of a state representation",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 5,
  "hypothesis": "the backend that holds a state can be switched at run time without changing the mathematics, and a switch that could change it is refused",
  "implementation": "vqubits.reincarnation: the switch is refused unless the target can hold the state, and the result is verified by comparing the two descriptions",
  "limitations": [
    "the comparison is numerical, to within 1e-9",
    "the switches were made on separate groups rather than one group switched repeatedly, because a reincarnation starts from the dense backend"
  ],
  "logical_units": 6,
  "measurements": 0,
  "native_result": "2 backends held the same state and 1 refused it",
  "notes": "",
  "operations_completed": 9,
  "peak_rss_bytes": 0,
  "reference": "the state vector before the switches",
  "reference_result": [
    "(0.7071067811865475+0j)",
    "(0.5+0.5j)",
    "0j",
    "0j"
  ],
  "representation": "dense, product, uniform product and symbolic backends",
  "ssd_bytes": 0,
  "status": "supported"
}
```
