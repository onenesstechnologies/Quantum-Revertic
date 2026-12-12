# 27 -- Operator mutation

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hephaestus.*

## Hypothesis

a program can be mutated into a new version that preserves the original body and adds to it, and the mutation is versioned

## Assumptions and domain

the mutation is validated against the same rules as any other program; an invalid mutation is refused rather than installed

**Domain:** controlled mutation of micro-programs

## Implementation

vqubits.microprogram: a mutation is validated, versioned and recorded with its author and its reason

## V-Qubit representation

`micro-program registry (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4 |
| State description bytes | 0 |

## Independent reference

the original program's own body

## Result

**Status:** supported

**Native result:** mutated to version 2

**Reference result:** [{'gate': 'h', 'targets': [0]}, {'gate': 'cx', 'targets': [0, 1]}, {'gate': 'x', 'targets': [0]}]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001074 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 4 |
| Logical units addressed | 0 |
| Gates executed | 0 |

## Computational complexity

O(n) in the length of the program body

## Limitations

- the mutation is checked for structural validity, not for quantum equivalence with the original: a mutation that adds a gate changes the mathematics

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the mutation is validated against the same rules as any other program; an invalid mutation is refused rather than installed",
  "complexity": "O(n) in the length of the program body",
  "correctness": true,
  "detail": {
    "mutated": {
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
        },
        {
          "gate": "x",
          "targets": [
            0
          ]
        },
        {
          "gate": "x",
          "targets": [
            1
          ]
        }
      ],
      "current_version": 2,
      "lineage": [],
      "name": "original",
      "template": null,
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
            },
            {
              "gate": "x",
              "targets": [
                0
              ]
            }
          ],
          "created": 1797046970.8122263,
          "digest": "ffd7383d06d2af9f6a4aed7cc8068636dd4382bb1d76c77e1cf33af7a82dd91b",
          "note": "created",
          "version": 1
        },
        {
          "author": "Hephaestus",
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
            },
            {
              "gate": "x",
              "targets": [
                0
              ]
            },
            {
              "gate": "x",
              "targets": [
                1
              ]
            }
          ],
          "created": 1797046970.8132272,
          "digest": "0965b9bbb3c72eb43e4765b81119d5c18368a1cace00d07c0764334d593f959e",
          "note": "campaign: an alternative implementation of the same program",
          "version": 2
        }
      ]
    }
  },
  "domain": "controlled mutation of micro-programs",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a program can be mutated into a new version that preserves the original body and adds to it, and the mutation is versioned",
  "implementation": "vqubits.microprogram: a mutation is validated, versioned and recorded with its author and its reason",
  "limitations": [
    "the mutation is checked for structural validity, not for quantum equivalence with the original: a mutation that adds a gate changes the mathematics"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "mutated to version 2",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "the original program's own body",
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
    },
    {
      "gate": "x",
      "targets": [
        0
      ]
    }
  ],
  "representation": "micro-program registry (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
