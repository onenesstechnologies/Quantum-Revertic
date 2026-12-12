# 17 -- State reincarnation

*Phase 2: reversibility and reconstruction.*  
*Agent: Argus.*

## Hypothesis

a state can be moved between representations when the target can hold it exactly, the mathematics is provably unchanged by the migration, and a migration that cannot be exact is refused

## Assumptions and domain

the state is an entangled Bell pair, so the product backends must refuse it; the Bell-pair family backend can hold it

**Domain:** migration between state representations

## Implementation

vqubits.reincarnation: the migration is refused when the target cannot represent the state, and the result is verified against the original by a faithfulness check that compares the two descriptions rather than trusting the conversion

## V-Qubit representation

`dense state vector (a Bell pair)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 2 |
| Gates executed | 2 |
| Measurements executed | 0 |
| Operations completed | 2 |
| State description bytes | 64 |

## Independent reference

the state vector before the migration

## Result

**Status:** supported

**Native result:** migrated to bell_pair_family

**Reference result:** [np.complex128(0.707106781187+0j), np.complex128(0j), np.complex128(0j), np.complex128(0.707106781187+0j)]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.012615 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 2 |
| Logical units addressed | 2 |
| Gates executed | 2 |

## Computational complexity

O(2^n) for the verification comparison

## Limitations

- the Bell pair is a two-qubit state, so the comparison cost is trivial; the technique does not establish anything at scale
- a state that no supported backend can hold cannot be migrated at all

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the state is an entangled Bell pair, so the product backends must refuse it; the Bell-pair family backend can hold it",
  "complexity": "O(2^n) for the verification comparison",
  "correctness": true,
  "detail": {
    "record": {
      "created": 1797046962.1543946,
      "detail": {
        "discrepancy": 2.220446049250313e-16,
        "memory_after": 64,
        "memory_before": 64,
        "migration": "dense_to_bell_pair_family"
      },
      "digest_after": "857527aee097afd983a25a3d606058fa4091e09129ea9b61cf9c10fa711121f6",
      "digest_before": "5c318ef5c6322e9779561d0eae7d41bd173a41075c09403ab7da2346201e2785",
      "faithful": true,
      "from_kind": "dense",
      "group": "reincarnate",
      "group_length": 2,
      "group_start": 0,
      "history_length": 0,
      "id": "reincarnation-1797046962154",
      "to_kind": "bell_pair_family",
      "verified": true
    },
    "refused": [
      "product: UnsupportedOperation",
      "uniform_product: UnsupportedOperation"
    ],
    "supported_migrations": [
      {
        "from": "dense",
        "kind": "dense_to_bell_pair_family",
        "to": "bell_pair_family"
      },
      {
        "from": "dense",
        "kind": "dense_to_ghz_family",
        "to": "ghz_family"
      },
      {
        "from": "dense",
        "kind": "dense_to_product",
        "to": "product"
      },
      {
        "from": "dense",
        "kind": "dense_to_stabilizer",
        "to": "stabilizer"
      },
      {
        "from": "dense",
        "kind": "dense_to_symbolic",
        "to": "symbolic"
      },
      {
        "from": "dense",
        "kind": "dense_to_uniform_product",
        "to": "uniform_product"
      }
    ]
  },
  "domain": "migration between state representations",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 2,
  "hypothesis": "a state can be moved between representations when the target can hold it exactly, the mathematics is provably unchanged by the migration, and a migration that cannot be exact is refused",
  "implementation": "vqubits.reincarnation: the migration is refused when the target cannot represent the state, and the result is verified against the original by a faithfulness check that compares the two descriptions rather than trusting the conversion",
  "limitations": [
    "the Bell pair is a two-qubit state, so the comparison cost is trivial; the technique does not establish anything at scale",
    "a state that no supported backend can hold cannot be migrated at all"
  ],
  "logical_units": 2,
  "measurements": 0,
  "native_result": "migrated to bell_pair_family",
  "notes": "",
  "operations_completed": 2,
  "peak_rss_bytes": 0,
  "reference": "the state vector before the migration",
  "reference_result": [
    "(0.707106781187+0j)",
    "0j",
    "0j",
    "(0.707106781187+0j)"
  ],
  "representation": "dense state vector (a Bell pair)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
