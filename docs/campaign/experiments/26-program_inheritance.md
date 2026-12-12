# 26 -- V-Qubit program inheritance

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hephaestus.*

## Hypothesis

a program can inherit a parent's verified body and extend it, and the inherited part is exactly the parent's body

## Assumptions and domain

the parent's body has already passed the registry's validation; the inheritance is by name and is checked when the child is created

**Domain:** inheritance of micro-programs

## Implementation

vqubits.microprogram: a template holds a body, a child inherits it by name and the registry validates the result

## V-Qubit representation

`micro-program registry (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 128 |
| State description bytes | 0 |

## Independent reference

an independent reading of the template's body

## Result

**Status:** supported

**Native result:** 64 units inherited one body of 2 instructions

**Reference result:** [{'gate': 'h', 'targets': [0]}, {'gate': 'cx', 'targets': [0, 1]}]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007439 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 128 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n) in the length of the inherited body

## Limitations

- the inheritance is by name only; there is no version pinning of the parent

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the parent's body has already passed the registry's validation; the inheritance is by name and is checked when the child is created",
  "complexity": "O(n) in the length of the inherited body",
  "correctness": true,
  "detail": {
    "accounting": {
      "distinct_bodies": 1,
      "mutations": 0,
      "note": "the distinct-body count is the memory-relevant number; the program count is the address count",
      "programs": 64,
      "templates": 1,
      "versions": 64
    },
    "unit": {
      "body": [],
      "current_version": 1,
      "lineage": [
        "shared"
      ],
      "name": "unit-0",
      "template": "shared",
      "versions": [
        {
          "author": "Metis",
          "body": [
            {
              "gate": "h",
              "targets": [
                0
              ]
            },
            {
              "gate": "cx",
              "targets": [
                0,
                1
              ]
            }
          ],
          "created": 1797046970.8052092,
          "digest": "6d2dccd4a27b8ea0e42dcd90efb4a17177d98b8c350dec413aa44bd79cdb0f7a",
          "note": "initial template",
          "version": 1
        }
      ]
    },
    "validation": {
      "instructions": 2,
      "problems": [],
      "valid": true
    }
  },
  "domain": "inheritance of micro-programs",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a program can inherit a parent's verified body and extend it, and the inherited part is exactly the parent's body",
  "implementation": "vqubits.microprogram: a template holds a body, a child inherits it by name and the registry validates the result",
  "limitations": [
    "the inheritance is by name only; there is no version pinning of the parent"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "64 units inherited one body of 2 instructions",
  "notes": "",
  "operations_completed": 128,
  "peak_rss_bytes": 0,
  "reference": "an independent reading of the template's body",
  "reference_result": [
    {
      "gate": "h",
      "targets": [
        0
      ]
    },
    {
      "gate": "cx",
      "targets": [
        0,
        1
      ]
    }
  ],
  "representation": "micro-program registry (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
