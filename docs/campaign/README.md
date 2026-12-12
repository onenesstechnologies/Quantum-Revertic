# Quantum Revertic -- the 0.2.0 experimental campaign

Forty experimental techniques, in four phases, run by ten supervisory agents with four assignments each.  Every number below was produced by running the code in this repository; none of them is an estimate.

## The result

| | |
| --- | ---: |
| Techniques run | 40 |
| Agreed with their independent reference | 40 |
| Failed | 0 |
| Raised an error | 0 |
| Operations completed | 268,415 |
| Gates executed | 64 |
| Logical units addressed | 37 |
| Total wall time | 69.134 s |
| Peak resident memory | 221.9 MiB |

## Where the storage went

- **Source:** external-ssd
- **Path:** D:\vqubits-campaign
- **Device:** Quantum (D:\), 1,000,171,241,472 bytes total, external: True

## What this campaign did *not* do

It did not produce a new mathematical result.  The techniques confirmed things the architecture already claimed, and the board records them as **established** rather than as discoveries.  The campaign's genuine output is the evidence that the claims hold, the defects it exposed, and the boundary it found between a proof and a numerical observation.

## The techniques

| # | Technique | Phase | Agent | Status | Correct | Ops | Time (s) |
| ---: | --- | ---: | --- | --- | :-: | ---: | ---: |
| 01 | [Symbolic fusion](experiments/01-symbolic_fusion.md) | 1 | Metis | supported | yes | 3 | 2.253 |
| 02 | [Equation evolution](experiments/02-equation_evolution.md) | 1 | Hypatia | supported | yes | 2 | 0.038 |
| 03 | [Agent-to-operator transformation](experiments/03-agent_to_operator.md) | 1 | Eratosthenes | supported | yes | 64 | 0.008 |
| 04 | [Canonical representation](experiments/04-canonical_representation.md) | 1 | Hypatia | supported | yes | 12 | 0.240 |
| 05 | [Geometric transformation of curve points](experiments/05-geometric_transformation.md) | 1 | Euclid | supported | yes | 108 | 0.018 |
| 06 | [Finite-field reasoning](experiments/06-finite_field_reasoning.md) | 1 | Archimedes | supported | yes | 191 | 0.010 |
| 07 | [Symbolic compression](experiments/07-symbolic_compression.md) | 1 | Eratosthenes | supported | yes | 3 | 0.010 |
| 08 | [Multi-representation computation](experiments/08-multi_representation.md) | 1 | Eratosthenes | supported | yes | 3 | 0.064 |
| 09 | [Algebraic invariant discovery](experiments/09-algebraic_invariant.md) | 1 | Hypatia | supported | yes | 8 | 0.016 |
| 10 | [Mathematical decomposition](experiments/10-mathematical_decomposition.md) | 1 | Argus | supported | yes | 3 | 0.007 |
| 11 | [Reversible operator fusion](experiments/11-reversible_operator_fusion.md) | 2 | Metis | supported | yes | 8 | 0.005 |
| 12 | [Computational history reconstruction](experiments/12-history_reconstruction.md) | 2 | Metis | supported | yes | 9 | 0.003 |
| 13 | [Information-loss detection](experiments/13-information_loss.md) | 2 | Euclid | supported | yes | 4 | 0.013 |
| 14 | [Synthetic data reconstruction](experiments/14-synthetic_reconstruction.md) | 2 | Euclid | supported | yes | 12 | 0.007 |
| 15 | [Bidirectional equation validation](experiments/15-bidirectional_validation.md) | 2 | Archimedes | supported | yes | 8 | 0.007 |
| 16 | [Reversible arithmetic](experiments/16-reversible_arithmetic.md) | 2 | Metis | supported | yes | 16 | 0.048 |
| 17 | [State reincarnation](experiments/17-state_reincarnation.md) | 2 | Argus | supported | yes | 2 | 0.013 |
| 18 | [Provenance fusion](experiments/18-provenance_fusion.md) | 2 | Hermes | supported | yes | 3 | 0.001 |
| 19 | [Constraint consistency](experiments/19-constraint_consistency.md) | 2 | Euclid | supported | yes | 12 | 0.002 |
| 20 | [Reversible checkpoints](experiments/20-reversible_checkpoints.md) | 2 | Sentinel | supported | yes | 4 | 0.016 |
| 21 | [Symbolic superposition](experiments/21-symbolic_superposition.md) | 3 | Hephaestus | supported | yes | 64 | 0.001 |
| 22 | [Structured entanglement](experiments/22-structured_entanglement.md) | 3 | Homer | supported | yes | 2 | 0.001 |
| 23 | [Interference verification](experiments/23-interference_verification.md) | 3 | Homer | supported | yes | 3 | 0.001 |
| 24 | [Deterministic branch evaluation](experiments/24-deterministic_branch.md) | 3 | Argus | supported | yes | 200 | 0.001 |
| 25 | [Simulated teleportation](experiments/25-simulated_teleportation.md) | 3 | Hermes | supported | yes | 6 | 8.584 |
| 26 | [V-Qubit program inheritance](experiments/26-program_inheritance.md) | 3 | Hephaestus | supported | yes | 128 | 0.007 |
| 27 | [Operator mutation](experiments/27-operator_mutation.md) | 3 | Hephaestus | supported | yes | 4 | 0.001 |
| 28 | [Collective program fusion](experiments/28-collective_program_fusion.md) | 3 | Homer | supported | yes | 4 | 0.002 |
| 29 | [Dynamic representation switching](experiments/29-dynamic_representation.md) | 3 | Hermes | supported | yes | 9 | 0.006 |
| 30 | [Mathematical state migration](experiments/30-state_migration.md) | 3 | Archimedes | supported | yes | 4,096 | 0.100 |
| 31 | [Conjecture generation](experiments/31-conjecture_generation.md) | 4 | Argus | supported | yes | 1,024 | 1.158 |
| 32 | [Counterexample agents](experiments/32-counterexample_agents.md) | 4 | Hermes | supported | yes | 32 | 0.003 |
| 33 | [Proof fusion](experiments/33-proof_fusion.md) | 4 | Hypatia | supported | yes | 97 | 0.248 |
| 34 | [Agentic peer review](experiments/34-agentic_peer_review.md) | 4 | Homer | supported | yes | 32 | 0.074 |
| 35 | [Self-programming evolution](experiments/35-self_programming.md) | 4 | Hephaestus | supported | yes | 7 | 55.670 |
| 36 | [Computational complexity analysis](experiments/36-complexity_analysis.md) | 4 | Archimedes | supported | yes | 80 | 0.001 |
| 37 | [Representation competition](experiments/37-representation_competition.md) | 4 | Eratosthenes | supported | yes | 3 | 0.002 |
| 38 | [SSD-backed symbolic computation](experiments/38-ssd_symbolic.md) | 4 | Sentinel | supported | yes | 262,144 | 0.294 |
| 39 | [Cross-language verification](experiments/39-cross_language.md) | 4 | Sentinel | supported | yes | 4 | 0.010 |
| 40 | [Mathematical discovery registry](experiments/40-discovery_registry.md) | 4 | Sentinel | supported | yes | 1 | 0.191 |

## The agents

| Agent | Techniques |
| --- | --- |
| Archimedes | Finite-field reasoning, Bidirectional equation validation, Mathematical state migration, Computational complexity analysis |
| Argus | Mathematical decomposition, State reincarnation, Deterministic branch evaluation, Conjecture generation |
| Eratosthenes | Agent-to-operator transformation, Symbolic compression, Multi-representation computation, Representation competition |
| Euclid | Geometric transformation of curve points, Information-loss detection, Synthetic data reconstruction, Constraint consistency |
| Hephaestus | Symbolic superposition, V-Qubit program inheritance, Operator mutation, Self-programming evolution |
| Hermes | Provenance fusion, Simulated teleportation, Dynamic representation switching, Counterexample agents |
| Homer | Structured entanglement, Interference verification, Collective program fusion, Agentic peer review |
| Hypatia | Equation evolution, Canonical representation, Algebraic invariant discovery, Proof fusion |
| Metis | Symbolic fusion, Reversible operator fusion, Computational history reconstruction, Reversible arithmetic |
| Sentinel | Reversible checkpoints, SSD-backed symbolic computation, Cross-language verification, Mathematical discovery registry |

## The phases

| Phase | Name | Passed |
| ---: | --- | ---: |
| 1 | mathematical representation | 10/10 |
| 2 | reversibility and reconstruction | 10/10 |
| 3 | V-Qubit computational evolution | 10/10 |
| 4 | agentic mathematical intelligence | 10/10 |

## The board

The [discovery board](DISCOVERY_BOARD.md) keeps the categories apart: what was discovered, what was established, what was only observed, and what was not settled.

## Charts

![Execution time by technique](charts/execution_time.svg)

![Operations by technique](charts/operations.svg)

![Peak memory by technique](charts/peak_memory.svg)

![Description size against logical units](charts/description_scaling.svg)

## Environment

```json
{
  "cirq": "1.7.0",
  "machine": "AMD64",
  "numpy": "2.4.6",
  "platform": "Windows-10-10.0.26300-SP0",
  "python": "3.11.9",
  "sympy": "1.14.0"
}
```
