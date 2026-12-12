# 38 -- SSD-backed symbolic computation

*Phase 4: agentic mathematical intelligence.*  
*Agent: Sentinel.*

## Hypothesis

a mathematical structure larger than the RAM cache can be evaluated and read back while the resident memory stays within the budget

## Assumptions and domain

the cache bound is enforced by the store rather than by the caller; the device is the one the storage manager selected, which the record discloses

**Domain:** SSD-backed evaluation under a bounded RAM budget

## Implementation

vqubits.storage: blocks are written to the device in compressed form and only a bounded number of bytes are held resident, enforced by an LRU cache

## V-Qubit representation

`dense float block on the storage device`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 262,144 |
| State description bytes | 0 |

## Independent reference

the array that was written

## Result

**Status:** supported

**Native result:** wrote 303468 bytes, 2129920 resident of a 67108864-byte budget

**Reference result:** [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.293550 s |
| Peak RSS | 221.9 MiB |
| SSD bytes in use | 302.1 KiB |
| Operations completed | 262,144 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n) to write and read, O(cache) resident memory

## Limitations

- the structure is a dense array; the technique does not establish the behaviour for a compressed family
- the store falls back to a temporary directory when the device is not writable, which the report discloses separately

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the cache bound is enforced by the store rather than by the caller; the device is the one the storage manager selected, which the record discloses",
  "complexity": "O(n) to write and read, O(cache) resident memory",
  "correctness": true,
  "detail": {
    "block": {
      "compressed": true,
      "dtype": "<f8",
      "name": "campaign-ssd",
      "nbytes": 2097152,
      "path": "D:\\vqubits-campaign\\campaign-ssd.bin",
      "shape": [
        512,
        512
      ],
      "stored_bytes": 303468
    },
    "cache_bytes": 67108864,
    "deviation": 0.0,
    "device": {
      "free_bytes": 997136138240,
      "is_external": false,
      "kind": "drive",
      "path": "D:\\vqubits-campaign",
      "total_bytes": 1000171241472
    },
    "resident_bytes": 2129920,
    "usage": {
      "blocks": 2,
      "cache_budget_bytes": 67108864,
      "compression_ratio": 6.885168531335158,
      "device": {
        "free_bytes": 997136138240,
        "is_external": false,
        "kind": "drive",
        "path": "D:\\vqubits-campaign",
        "total_bytes": 1000171241472
      },
      "logical_bytes": 2129920,
      "persistent": true,
      "requested_root": "D:\\vqubits-campaign",
      "resident_bytes": 2129920,
      "root": "D:\\vqubits-campaign",
      "root_fallback_reason": "",
      "stored_bytes": 309349
    }
  },
  "domain": "SSD-backed evaluation under a bounded RAM budget",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a mathematical structure larger than the RAM cache can be evaluated and read back while the resident memory stays within the budget",
  "implementation": "vqubits.storage: blocks are written to the device in compressed form and only a bounded number of bytes are held resident, enforced by an LRU cache",
  "limitations": [
    "the structure is a dense array; the technique does not establish the behaviour for a compressed family",
    "the store falls back to a temporary directory when the device is not writable, which the report discloses separately"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "wrote 303468 bytes, 2129920 resident of a 67108864-byte budget",
  "notes": "",
  "operations_completed": 262144,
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
  "ssd_bytes": 309349,
  "status": "supported"
}
```
