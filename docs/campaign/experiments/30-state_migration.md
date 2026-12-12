# 30 -- Mathematical state migration

*Phase 3: V-Qubit computational evolution.*  
*Agent: Archimedes.*

## Hypothesis

a computational structure can be written to the store and read back unchanged, the store stays within its RAM budget whatever is written, and a checkpoint survives a round trip

## Assumptions and domain

the store compresses and decompresses without loss; the cache bound is enforced by the store rather than by the caller

**Domain:** SSD-backed storage of mathematical state

## Implementation

vqubits.storage: blocks are written to the device in compressed form and only a bounded number of bytes are held resident, enforced by an LRU cache

## V-Qubit representation

`dense float block on the storage device`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4,096 |
| State description bytes | 0 |

## Independent reference

the array that was written

## Result

**Status:** supported

**Native result:** wrote 32768 bytes, read them back with deviation 0.000e+00

**Reference result:** [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.100151 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 4,096 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n) to write and read, O(1) memory per block

## Limitations

- the block is a dense array; the technique does not establish the behaviour for a compressed family
- the store falls back to a temporary directory when the device is not writable, which the report discloses separately

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the store compresses and decompresses without loss; the cache bound is enforced by the store rather than by the caller",
  "complexity": "O(n) to write and read, O(1) memory per block",
  "correctness": true,
  "detail": {
    "block": {
      "compressed": true,
      "dtype": "<f8",
      "name": "campaign-migration",
      "nbytes": 32768,
      "path": "D:\\vqubits-campaign\\campaign-migration.bin",
      "shape": [
        64,
        64
      ],
      "stored_bytes": 5881
    },
    "cache_bytes": 67108864,
    "device": {
      "free_bytes": 997136138240,
      "is_external": false,
      "kind": "drive",
      "path": "D:\\vqubits-campaign",
      "total_bytes": 1000171241472
    },
    "resident_bytes": 32768,
    "usage": {
      "blocks": 1,
      "cache_budget_bytes": 67108864,
      "compression_ratio": 5.571841523550416,
      "device": {
        "free_bytes": 997136138240,
        "is_external": false,
        "kind": "drive",
        "path": "D:\\vqubits-campaign",
        "total_bytes": 1000171241472
      },
      "logical_bytes": 32768,
      "persistent": true,
      "requested_root": "D:\\vqubits-campaign",
      "resident_bytes": 32768,
      "root": "D:\\vqubits-campaign",
      "root_fallback_reason": "",
      "stored_bytes": 5881
    }
  },
  "domain": "SSD-backed storage of mathematical state",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a computational structure can be written to the store and read back unchanged, the store stays within its RAM budget whatever is written, and a checkpoint survives a round trip",
  "implementation": "vqubits.storage: blocks are written to the device in compressed form and only a bounded number of bytes are held resident, enforced by an LRU cache",
  "limitations": [
    "the block is a dense array; the technique does not establish the behaviour for a compressed family",
    "the store falls back to a temporary directory when the device is not writable, which the report discloses separately"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "wrote 32768 bytes, read them back with deviation 0.000e+00",
  "notes": "",
  "operations_completed": 4096,
  "peak_rss_bytes": 0,
  "reference": "the array that was written",
  "reference_result": [
    0.0,
    1.0,
    2.0,
    3.0,
    4.0,
    5.0,
    6.0,
    7.0
  ],
  "representation": "dense float block on the storage device",
  "ssd_bytes": 5881,
  "status": "supported"
}
```
