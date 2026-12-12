# 25 -- Simulated teleportation

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hermes.*

## Hypothesis

a quantum state is transferred through an entangled pair with fidelity one, the source is consumed, and the transfer is distinguishable from a classical copy

## Assumptions and domain

the state is normalised and the two classical bits are applied as feed-forward; the fidelity is the overlap of the sent and received states

**Domain:** quantum state teleportation

## Implementation

vqubits.teleport: the protocol is run on the engine, the fidelity and the correlations are computed, and the record distinguishes the quantum transfer from a classical migration

## V-Qubit representation

`dense state vector (three one-qubit registers)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 5 |
| Gates executed | 8 |
| Measurements executed | 3 |
| Operations completed | 6 |
| State description bytes | 192 |

## Independent reference

cirq's own teleportation circuit, when it is available

## Result

**Status:** supported

**Native result:** fidelity 1.000000000000, verified True

**Reference result:** [0, 1, 0, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 0, 1, 1]

**Correctness:** True

## Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 8.584048 s |
| Peak RSS | 211.9 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 6 |
| Logical units addressed | 5 |
| Gates executed | 8 |

## Computational complexity

O(1) for a fixed number of qubits

## Limitations

- the fidelity is one because the transfer is exact in exact arithmetic; no noise was modelled
- the cirq reference checks that an independent implementation of the protocol runs, rather than comparing amplitudes qubit for qubit

## Raw record

```json
{
  "accuracy": null,
  "assumptions": "the state is normalised and the two classical bits are applied as feed-forward; the fidelity is the overlap of the sent and received states",
  "complexity": "O(1) for a fixed number of qubits",
  "correctness": true,
  "detail": {
    "migration": {
      "classical_bits": [],
      "consumed_source": false,
      "correction": "",
      "correlations_preserved": true,
      "created": 1797046962.2208393,
      "detail": {
        "invariants": {
          "fidelity": 0.9999999999999998,
          "fidelity_ok": true,
          "marginal_error": 0.0,
          "marginals_ok": true,
          "norm": 0.9999999999999999,
          "norm_ok": true,
          "verified": true
        },
        "note": "a classical copy: the source was not consumed and no entanglement was used; this is not quantum teleportation"
      },
      "digest_after": "17fb37936080392bc5173d0382fe99e8899bab692cd31454239e5c69b5313c2f",
      "digest_before": "17fb37936080392bc5173d0382fe99e8899bab692cd31454239e5c69b5313c2f",
      "fidelity": 0.9999999999999998,
      "id": "migration-1797046962220",
      "kind": "classical_migration",
      "source_group": "migration-source",
      "target_group": "migration-target",
      "verified": true
    },
    "record": {
      "classical_bits": [
        0,
        0
      ],
      "consumed_source": true,
      "correction": "",
      "correlations_preserved": true,
      "created": 1797046962.2208393,
      "detail": {
        "checkpoint": 3,
        "entanglement_consumed": true,
        "expected_bit": -1,
        "invariants": {
          "fidelity": 1.0,
          "fidelity_ok": true,
          "marginal_error": 0.0,
          "marginals_ok": true,
          "norm": 1.0,
          "norm_ok": true,
          "verified": true
        },
        "receiver_bit": 1
      },
      "digest_after": "536c048bc133edff436fd0a2995faa7c10c678194cbd7a3b39715c40eb80c7f4",
      "digest_before": "e6ae2a404bf2bd397f67bfc0ae82bfe34e6b2b45c7579d7866e4114c2f3ec5d5",
      "fidelity": 1.0,
      "id": "teleport-1797046962220",
      "kind": "quantum_teleport",
      "source_group": "teleport",
      "target_group": "teleport",
      "verified": true
    }
  },
  "domain": "quantum state teleportation",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 8,
  "hypothesis": "a quantum state is transferred through an entangled pair with fidelity one, the source is consumed, and the transfer is distinguishable from a classical copy",
  "implementation": "vqubits.teleport: the protocol is run on the engine, the fidelity and the correlations are computed, and the record distinguishes the quantum transfer from a classical migration",
  "limitations": [
    "the fidelity is one because the transfer is exact in exact arithmetic; no noise was modelled",
    "the cirq reference checks that an independent implementation of the protocol runs, rather than comparing amplitudes qubit for qubit"
  ],
  "logical_units": 5,
  "measurements": 3,
  "native_result": "fidelity 1.000000000000, verified True",
  "notes": "",
  "operations_completed": 6,
  "peak_rss_bytes": 0,
  "reference": "cirq's own teleportation circuit, when it is available",
  "reference_result": [
    0,
    1,
    0,
    0,
    1,
    1,
    0,
    1,
    0,
    1,
    1,
    0,
    0,
    0,
    1,
    1
  ],
  "representation": "dense state vector (three one-qubit registers)",
  "ssd_bytes": 0,
  "status": "supported"
}
```
