# 11 -- Reversible operator fusion

*Phase 2: reversibility and reconstruction.*  
*Agent: Metis.*

## Hypothesis

two V-Qubit groups can be fused into one and separated again with the original information intact, and the separation is verified rather than assumed

## Assumptions and domain

the two groups are both two-qubit dense states; the fusion is a tensor-product composition and its inverse is exact

**Domain:** fusion and reversible separation of quantum state groups

## Implementation

vqubits.fusion: the fusion is recorded in a provenance ledger with the digests of its inputs and its output, and the separation recomputes those digests to confirm the round trip

## V-Qubit representation

`dense state vectors (two groups of two qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 8 |
| State description bytes | 0 |

## Independent reference

the state digest computed before the fusion

## Result

**Status:** supported

**Native result:** fused and separated; separation verified = True

**Reference result:** eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.005499 s |
| Peak RSS | 76.5 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 8 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(2^(n+m)) for the fusion, O(2^(n+m)) for the separation

## Limitations

- the round trip is checked on the state digest, which is a hash: a digest match is strong evidence and not a proof of equality

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the two groups are both two-qubit dense states; the fusion is a tensor-product composition and its inverse is exact",
  "complexity": "O(2^(n+m)) for the fusion, O(2^(n+m)) for the separation",
  "correctness": true,
  "detail": {
    "record": {
      "created": 1797046962.0272508,
      "detail": {
        "first": "first",
        "fused_size": 4,
        "second": "second"
      },
      "digests_before": {
        "first": "eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a",
        "second": "eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a"
      },
      "id": "fusion-0001-vqubit",
      "inputs": [
        {
          "is_family": false,
          "kind": "dense",
          "length": 2,
          "memory_bytes": 64,
          "n_qubits": 2,
          "name": "first",
          "start": 0,
          "supports_entanglement": true
        },
        {
          "is_family": false,
          "kind": "dense",
          "length": 2,
          "memory_bytes": 64,
          "n_qubits": 2,
          "name": "second",
          "start": 2,
          "supports_entanglement": true
        }
      ],
      "kind": "vqubit_to_vqubit",
      "outputs": [
        {
          "group": "first",
          "n_qubits": 4
        }
      ],
      "quantum": true,
      "reversible": true
    },
    "separation": {
      "digests_after": {
        "first": "eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a",
        "second": "eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a"
      },
      "digests_before": {
        "first": "eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a",
        "second": "eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a"
      },
      "id": "fusion-0001-vqubit",
      "kind": "vqubit_to_vqubit",
      "verified": true
    }
  },
  "domain": "fusion and reversible separation of quantum state groups",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "two V-Qubit groups can be fused into one and separated again with the original information intact, and the separation is verified rather than assumed",
  "implementation": "vqubits.fusion: the fusion is recorded in a provenance ledger with the digests of its inputs and its output, and the separation recomputes those digests to confirm the round trip",
  "limitations": [
    "the round trip is checked on the state digest, which is a hash: a digest match is strong evidence and not a proof of equality"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "fused and separated; separation verified = True",
  "notes": "",
  "operations_completed": 8,
  "peak_rss_bytes": 0,
  "reference": "the state digest computed before the fusion",
  "reference_result": "eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a",
  "representation": "dense state vectors (two groups of two qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
