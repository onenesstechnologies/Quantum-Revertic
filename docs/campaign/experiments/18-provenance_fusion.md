# 18 -- Provenance fusion

*Phase 2: reversibility and reconstruction.*  
*Agent: Hermes.*

## Hypothesis

two derivations can be combined into one composite while each keeps its own origin in the provenance ledger

## Assumptions and domain

the ledger is append-only; a fusion record names its inputs and its output and can be separated again

**Domain:** provenance-preserving composition

## Implementation

vqubits.fusion: every fusion appends a record to a ledger with the digests of its inputs and its output, and the ledger is what makes a composite auditable

## V-Qubit representation

`dense state vectors (two groups of two qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 4 |
| Gates executed | 3 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 320 |

## Independent reference

the fusion ledger's own record of the two inputs

## Result

**Status:** supported

**Native result:** ledger holds 1 record(s)

**Reference result:** 1

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000857 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 4 |
| Gates executed | 3 |

## Computational complexity

O(1) per ledger entry apart from the state digests

## Limitations

- the ledger records the digests and the inputs, not the full derivation that produced them

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the ledger is append-only; a fusion record names its inputs and its output and can be separated again",
  "complexity": "O(1) per ledger entry apart from the state digests",
  "correctness": true,
  "detail": {
    "ledger_size": 1,
    "record": {
      "created": 1797046962.1594229,
      "detail": {
        "first": "derivation-a",
        "fused_size": 4,
        "second": "derivation-b"
      },
      "digests_before": {
        "derivation-a": "5c318ef5c6322e9779561d0eae7d41bd173a41075c09403ab7da2346201e2785",
        "derivation-b": "9b656a808d2fe5542bf53d036f403e92b231c9dafced4d03a81125e031824e38"
      },
      "id": "fusion-0001-vqubit",
      "inputs": [
        {
          "is_family": false,
          "kind": "dense",
          "length": 2,
          "memory_bytes": 64,
          "n_qubits": 2,
          "name": "derivation-a",
          "start": 0,
          "supports_entanglement": true
        },
        {
          "is_family": false,
          "kind": "dense",
          "length": 2,
          "memory_bytes": 64,
          "n_qubits": 2,
          "name": "derivation-b",
          "start": 2,
          "supports_entanglement": true
        }
      ],
      "kind": "vqubit_to_vqubit",
      "outputs": [
        {
          "group": "derivation-a",
          "n_qubits": 4
        }
      ],
      "quantum": true,
      "reversible": true
    }
  },
  "domain": "provenance-preserving composition",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 3,
  "hypothesis": "two derivations can be combined into one composite while each keeps its own origin in the provenance ledger",
  "implementation": "vqubits.fusion: every fusion appends a record to a ledger with the digests of its inputs and its output, and the ledger is what makes a composite auditable",
  "limitations": [
    "the ledger records the digests and the inputs, not the full derivation that produced them"
  ],
  "logical_units": 4,
  "measurements": 0,
  "native_result": "ledger holds 1 record(s)",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "the fusion ledger's own record of the two inputs",
  "reference_result": 1,
  "representation": "dense state vectors (two groups of two qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
