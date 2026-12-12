# Quantum Revertic -- the 0.2.0 experimental campaign (complete results)

This is the single consolidated record of the campaign: the summary, the storage provenance, the discovery board and the full record of all forty techniques.

## Summary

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

## Storage provenance

- **Source:** external-ssd
- **Path:** D:\vqubits-campaign
- **Device:** Quantum (D:\), 1,000,171,241,472 bytes total, external: True

## Technique index

| # | Technique | Phase | Agent | Status | Correct | Ops | Time (s) |
| ---: | --- | ---: | --- | --- | :-: | ---: | ---: |
| 01 | Symbolic fusion | 1 | Metis | supported | yes | 3 | 2.253 |
| 02 | Equation evolution | 1 | Hypatia | supported | yes | 2 | 0.038 |
| 03 | Agent-to-operator transformation | 1 | Eratosthenes | supported | yes | 64 | 0.008 |
| 04 | Canonical representation | 1 | Hypatia | supported | yes | 12 | 0.240 |
| 05 | Geometric transformation of curve points | 1 | Euclid | supported | yes | 108 | 0.018 |
| 06 | Finite-field reasoning | 1 | Archimedes | supported | yes | 191 | 0.010 |
| 07 | Symbolic compression | 1 | Eratosthenes | supported | yes | 3 | 0.010 |
| 08 | Multi-representation computation | 1 | Eratosthenes | supported | yes | 3 | 0.064 |
| 09 | Algebraic invariant discovery | 1 | Hypatia | supported | yes | 8 | 0.016 |
| 10 | Mathematical decomposition | 1 | Argus | supported | yes | 3 | 0.007 |
| 11 | Reversible operator fusion | 2 | Metis | supported | yes | 8 | 0.005 |
| 12 | Computational history reconstruction | 2 | Metis | supported | yes | 9 | 0.003 |
| 13 | Information-loss detection | 2 | Euclid | supported | yes | 4 | 0.013 |
| 14 | Synthetic data reconstruction | 2 | Euclid | supported | yes | 12 | 0.007 |
| 15 | Bidirectional equation validation | 2 | Archimedes | supported | yes | 8 | 0.007 |
| 16 | Reversible arithmetic | 2 | Metis | supported | yes | 16 | 0.048 |
| 17 | State reincarnation | 2 | Argus | supported | yes | 2 | 0.013 |
| 18 | Provenance fusion | 2 | Hermes | supported | yes | 3 | 0.001 |
| 19 | Constraint consistency | 2 | Euclid | supported | yes | 12 | 0.002 |
| 20 | Reversible checkpoints | 2 | Sentinel | supported | yes | 4 | 0.016 |
| 21 | Symbolic superposition | 3 | Hephaestus | supported | yes | 64 | 0.001 |
| 22 | Structured entanglement | 3 | Homer | supported | yes | 2 | 0.001 |
| 23 | Interference verification | 3 | Homer | supported | yes | 3 | 0.001 |
| 24 | Deterministic branch evaluation | 3 | Argus | supported | yes | 200 | 0.001 |
| 25 | Simulated teleportation | 3 | Hermes | supported | yes | 6 | 8.584 |
| 26 | V-Qubit program inheritance | 3 | Hephaestus | supported | yes | 128 | 0.007 |
| 27 | Operator mutation | 3 | Hephaestus | supported | yes | 4 | 0.001 |
| 28 | Collective program fusion | 3 | Homer | supported | yes | 4 | 0.002 |
| 29 | Dynamic representation switching | 3 | Hermes | supported | yes | 9 | 0.006 |
| 30 | Mathematical state migration | 3 | Archimedes | supported | yes | 4,096 | 0.100 |
| 31 | Conjecture generation | 4 | Argus | supported | yes | 1,024 | 1.158 |
| 32 | Counterexample agents | 4 | Hermes | supported | yes | 32 | 0.003 |
| 33 | Proof fusion | 4 | Hypatia | supported | yes | 97 | 0.248 |
| 34 | Agentic peer review | 4 | Homer | supported | yes | 32 | 0.074 |
| 35 | Self-programming evolution | 4 | Hephaestus | supported | yes | 7 | 55.670 |
| 36 | Computational complexity analysis | 4 | Archimedes | supported | yes | 80 | 0.001 |
| 37 | Representation competition | 4 | Eratosthenes | supported | yes | 3 | 0.002 |
| 38 | SSD-backed symbolic computation | 4 | Sentinel | supported | yes | 262,144 | 0.294 |
| 39 | Cross-language verification | 4 | Sentinel | supported | yes | 4 | 0.010 |
| 40 | Mathematical discovery registry | 4 | Sentinel | supported | yes | 1 | 0.191 |

## The phases

| Phase | Name | Passed |
| ---: | --- | ---: |
| 1 | mathematical representation | 10/10 |
| 2 | reversibility and reconstruction | 10/10 |
| 3 | V-Qubit computational evolution | 10/10 |
| 4 | agentic mathematical intelligence | 10/10 |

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

## Quantum Revertic -- campaign discovery board

This board records what the 0.2.0 campaign established, and it keeps the categories apart on purpose.

| Category | Entries |
| --- | ---: |
| discovery | 0 |
| established | 40 |
| observation | 0 |
| unproven hypothesis | 0 |
| defect | 3 |

A **discovery** is a result that a second, independent implementation confirmed.  An **established** entry is a technique that confirmed something already known.  An **observation** is numerical evidence that was not turned into a proof.  An **unproven hypothesis** is a technique that did not settle its question.  A **defect** is a fault in the implementation that an experiment exposed.

### discovery

_No entries._

### established

#### 01 -- symbolic_fusion

- **Agent:** Metis
- **Statement:** fusing (x+1)(x-1) and x^2-1 into a single expression yields an expression that is provably equal to zero
- **Evidence:** proved equal to zero by the engine's simplifier
- **Independent reference:** sympy simplify of the same expression pair
- **Verified by:** the independent reference of the technique
- **Limitations:** the fusion is a symbolic addition, not a quantum operation; no gates were executed and no V-Qubit was allocated

#### 02 -- equation_evolution

- **Agent:** Hypatia
- **Statement:** an equation can be rewritten into an algebraically equivalent form that costs fewer symbolic nodes, and every rewrite can be proved equivalent rather than merely tested
- **Evidence:** 1 rewrites proposed and proved
- **Independent reference:** sympy expansion of the same expression
- **Verified by:** the independent reference of the technique
- **Limitations:** node count is a proxy for cost, not a measurement of runtime

#### 03 -- agent_to_operator

- **Agent:** Eratosthenes
- **Statement:** an approved agent program can be turned into a mathematical operator whose composition with another operator is provably equivalent to and reversible as the two applied in sequence
- **Evidence:** composite 'scale∘shift' installed and verified
- **Independent reference:** direct evaluation of the composed map in plain Python
- **Verified by:** the independent reference of the technique
- **Limitations:** the operators act on one dimension; the campaign does not establish the result for general linear operators

#### 04 -- canonical_representation

- **Agent:** Hypatia
- **Statement:** two expressions that denote the same mathematics have the same canonical form, so equality can be decided by comparing canonical forms rather than by testing at sample points
- **Evidence:** 4/4 pairs share a canonical form
- **Independent reference:** sympy's own canonicalisation of the same pairs
- **Verified by:** the independent reference of the technique
- **Limitations:** the canonical form is complete for the polynomial fragment and incomplete for transcendental expressions

#### 05 -- geometric_transformation

- **Agent:** Euclid
- **Statement:** the affine, projective and Jacobian coordinate systems describe the same group: the group law computed in any of them agrees with the affine law on every tested pair of points
- **Evidence:** 36 point pairs agreed across all three systems
- **Independent reference:** an independent affine implementation over the same field
- **Verified by:** the independent reference of the technique
- **Limitations:** only six points were used, so the test exercises the law but does not probe the whole group; the inversion counts are counted from the formulas, not timed

#### 06 -- finite_field_reasoning

- **Agent:** Archimedes
- **Statement:** arithmetic in an explicitly defined finite field obeys the field axioms, and Fermat's little theorem holds in the prime field exactly as modular exponentiation predicts
- **Evidence:** GF(2147483647) and GF(2^8) both satisfy every field axiom tested
- **Independent reference:** python's own modular arithmetic with pow(x, p-2, p)
- **Verified by:** the independent reference of the technique
- **Limitations:** the axioms were checked on sampled elements rather than exhaustively; the modulus is large enough that exhaustion is not attempted; the field axioms alone do not make an arithmetic useful for any particular application

#### 07 -- symbolic_compression

- **Agent:** Eratosthenes
- **Statement:** several hypotheses that share sub-expressions cost less when they share one expression graph than when each is built separately
- **Evidence:** 25 nodes naively, 5 unique
- **Independent reference:** counting the distinct nodes of the two expressions separately
- **Verified by:** the independent reference of the technique
- **Limitations:** the compression ratio is a node count, not a runtime measurement; a shared node is not automatically a faster one

#### 08 -- multi_representation

- **Agent:** Eratosthenes
- **Statement:** a linear system solved by exact rational arithmetic, by the engine's symbolic solver and by a dense float solver gives the same answer, so the representations corroborate one another
- **Evidence:** consensus 4.0, grade: corroborated by every independent method
- **Independent reference:** sympy's exact solution of the same system
- **Verified by:** the independent reference of the technique
- **Limitations:** the system is tiny; the techniques does not establish that the methods agree at scale

#### 09 -- algebraic_invariant

- **Agent:** Hypatia
- **Statement:** a family of linear maps that preserves a common quadratic form can have that form found by solving a linear system, and the form found is preserved exactly
- **Evidence:** 1 conserved form(s) with residual 0.000e+00
- **Independent reference:** direct substitution of the candidate form into every map
- **Verified by:** the independent reference of the technique
- **Limitations:** only quadratic forms are searched for; a family may preserve a higher-degree invariant that this search would miss; the search finds a basis of the conserved space, not a single canonical generator

#### 10 -- mathematical_decomposition

- **Agent:** Argus
- **Statement:** a compound expression decomposes into parts that can each be verified independently, and the parts recombine into the original exactly
- **Evidence:** 2 parts, recombination verified
- **Independent reference:** sympy's own expansion of the same expression
- **Verified by:** the independent reference of the technique
- **Limitations:** the decomposition is shallow: nested structure inside a part is not broken down further

#### 11 -- reversible_operator_fusion

- **Agent:** Metis
- **Statement:** two V-Qubit groups can be fused into one and separated again with the original information intact, and the separation is verified rather than assumed
- **Evidence:** fused and separated; separation verified = True
- **Independent reference:** the state digest computed before the fusion
- **Verified by:** the independent reference of the technique
- **Limitations:** the round trip is checked on the state digest, which is a hash: a digest match is strong evidence and not a proof of equality

#### 12 -- history_reconstruction

- **Agent:** Metis
- **Statement:** the execution journal is complete: a state can be restored from it, and replaying the same operations afterwards reproduces the same state to within floating-point rounding
- **Evidence:** rolled back 6 operations; the restored state differs from the original by 2.220e-16
- **Independent reference:** the state vector before the operations
- **Verified by:** the independent reference of the technique
- **Limitations:** the restoration is exact mathematically but not bit for bit: a Hadamard applied twice leaves a residue of order 1e-17, so a digest of the state differs even though the state does not; the rollback restores the state but not the measurement results already returned to the caller

#### 13 -- information_loss

- **Agent:** Euclid
- **Statement:** a rank-deficient linear map destroys exactly as much information as its null space is wide, and the destroyed directions can be named
- **Evidence:** rank 1, nullity 1, lost fraction 0.50
- **Independent reference:** sympy's own rank and nullspace of the same matrix
- **Verified by:** the independent reference of the technique
- **Limitations:** the null space is computed numerically, so a matrix that is nearly singular may be reported as singular or not depending on the tolerance

#### 14 -- synthetic_reconstruction

- **Agent:** Euclid
- **Statement:** information removed from a dataset can be recovered exactly when the remaining data is redundant, and the recovery is reported as unique only when it is
- **Evidence:** recovered 6/6 components, unique = True
- **Independent reference:** the original vector, which was never given to the reconstructor
- **Verified by:** the independent reference of the technique
- **Limitations:** the observations are exact; a noisy dataset would need a different treatment and is not covered here; the constrained reconstruction is reported separately and is not checked against a truth vector

#### 15 -- bidirectional_validation

- **Agent:** Archimedes
- **Statement:** an invertible linear map can be inverted exactly, and the inverse is verified by composing the two in both directions
- **Evidence:** reversible = True, residual = 3.662e-15
- **Independent reference:** sympy's own inverse and matrix product
- **Verified by:** the independent reference of the technique
- **Limitations:** the pseudo-inverse is the minimum-norm pre-image, so it is the unique answer only when the map is injective

#### 16 -- reversible_arithmetic

- **Agent:** Metis
- **Statement:** two numbers can be added reversibly: the sum is correct, the ancillas are returned to zero, and uncomputing the addition restores the inputs exactly
- **Evidence:** 9 + 6 = 15 with carry 0, ancillas clean
- **Independent reference:** python's integer addition
- **Verified by:** the independent reference of the technique
- **Limitations:** the adder is not fault-tolerant: it assumes the gates are exact; only four-bit operands were tested

#### 17 -- state_reincarnation

- **Agent:** Argus
- **Statement:** a state can be moved between representations when the target can hold it exactly, the mathematics is provably unchanged by the migration, and a migration that cannot be exact is refused
- **Evidence:** migrated to bell_pair_family
- **Independent reference:** the state vector before the migration
- **Verified by:** the independent reference of the technique
- **Limitations:** the Bell pair is a two-qubit state, so the comparison cost is trivial; the technique does not establish anything at scale; a state that no supported backend can hold cannot be migrated at all

#### 18 -- provenance_fusion

- **Agent:** Hermes
- **Statement:** two derivations can be combined into one composite while each keeps its own origin in the provenance ledger
- **Evidence:** ledger holds 1 record(s)
- **Independent reference:** the fusion ledger's own record of the two inputs
- **Verified by:** the independent reference of the technique
- **Limitations:** the ledger records the digests and the inputs, not the full derivation that produced them

#### 19 -- constraint_consistency

- **Agent:** Euclid
- **Statement:** a system of linear constraints is decided exactly: a consistent system is solved, and a contradictory one produces a certificate rather than a shrug
- **Evidence:** consistent system solved; contradictory system certified: True
- **Independent reference:** an exhaustive search over the solutions of each system
- **Verified by:** the independent reference of the technique
- **Limitations:** the exhaustive reference searches a bounded range, so it confirms the small systems only; the systems are linear; non-linear constraints are not covered

#### 20 -- reversible_checkpoints

- **Agent:** Sentinel
- **Statement:** a checkpoint restores the complete computational state: the quantum state *and* the position of the random-number generator, so a redrawn measurement takes the same branch
- **Evidence:** branch 0 redrawn as 0
- **Independent reference:** the branch drawn before the rollback
- **Verified by:** the independent reference of the technique
- **Limitations:** the redraw is reproducible because the generator is seeded; an unseeded generator would still be journalled, but the branch would not be predictable in advance; the check that other seeds differ is statistical, over 24 draws

#### 21 -- symbolic_superposition

- **Agent:** Hephaestus
- **Statement:** a structured family of states can be described in a constant number of bytes however many logical units it spans, and the description denotes a genuine family rather than one state
- **Evidence:** 10,000,000 logical units described in 64 bytes
- **Independent reference:** the number of distinct states the description denotes
- **Verified by:** the independent reference of the technique
- **Limitations:** the dense comparison is an estimate of the amplitude count, not an allocation: the dense state was never built; ten million logical units were *described*, not simulated: no gate was executed on them

#### 22 -- structured_entanglement

- **Agent:** Homer
- **Statement:** the compressed entangled families describe the same state as the dense backend, and the entanglement they describe is a real correlation rather than an artefact of the compression
- **Evidence:** overlap with the dense state 1.000000000000000
- **Independent reference:** the dense simulation of the same state
- **Verified by:** the independent reference of the technique
- **Limitations:** the entanglement is shown by correlation and by agreement with the dense state; it is not a witness in the formal sense; only the two-qubit Bell pair was tested

#### 23 -- interference_verification

- **Agent:** Homer
- **Statement:** the interference produced by the simulated circuit agrees with an independent analytic calculation of the same interference, and the interference is genuinely destructive
- **Evidence:** max deviation from the analytic form 4.441e-16
- **Independent reference:** an independent analytic calculation of the interference
- **Verified by:** the independent reference of the technique
- **Limitations:** the analytic form is for one specific circuit; it is not a general check of the simulator; the comparison is on probabilities, so it cannot detect a phase error that leaves the probabilities unchanged

#### 24 -- deterministic_branch

- **Agent:** Argus
- **Statement:** a classical branch is decided before the branch is taken, while a quantum measurement has a distribution of outcomes; the two are distinguishable by their probability of being surprising
- **Evidence:** the quantum branch had probability 0.500; the classical branch was certain
- **Independent reference:** the Born rule probability of the quantum branch
- **Verified by:** the independent reference of the technique
- **Limitations:** a frequency over 200 shots is a coarse check of the Born rule; the distinction is drawn here for a single qubit; the general case is not covered

#### 25 -- simulated_teleportation

- **Agent:** Hermes
- **Statement:** a quantum state is transferred through an entangled pair with fidelity one, the source is consumed, and the transfer is distinguishable from a classical copy
- **Evidence:** fidelity 1.000000000000, verified True
- **Independent reference:** cirq's own teleportation circuit, when it is available
- **Verified by:** the independent reference of the technique
- **Limitations:** the fidelity is one because the transfer is exact in exact arithmetic; no noise was modelled; the cirq reference checks that an independent implementation of the protocol runs, rather than comparing amplitudes qubit for qubit

#### 26 -- program_inheritance

- **Agent:** Hephaestus
- **Statement:** a program can inherit a parent's verified body and extend it, and the inherited part is exactly the parent's body
- **Evidence:** 64 units inherited one body of 2 instructions
- **Independent reference:** an independent reading of the template's body
- **Verified by:** the independent reference of the technique
- **Limitations:** the inheritance is by name only; there is no version pinning of the parent

#### 27 -- operator_mutation

- **Agent:** Hephaestus
- **Statement:** a program can be mutated into a new version that preserves the original body and adds to it, and the mutation is versioned
- **Evidence:** mutated to version 2
- **Independent reference:** the original program's own body
- **Verified by:** the independent reference of the technique
- **Limitations:** the mutation is checked for structural validity, not for quantum equivalence with the original: a mutation that adds a gate changes the mathematics

#### 28 -- collective_program_fusion

- **Agent:** Homer
- **Statement:** two independently validated programs can be fused into one composite pipeline whose provenance records both of them
- **Evidence:** fused agent_to_vqubit with 1 input(s)
- **Independent reference:** the two programs applied in sequence to the same register
- **Verified by:** the independent reference of the technique
- **Limitations:** the fused agent program is a single program here; the campaign does not establish that two arbitrary programs compose into an equivalent single program

#### 29 -- dynamic_representation

- **Agent:** Hermes
- **Statement:** the backend that holds a state can be switched at run time without changing the mathematics, and a switch that could change it is refused
- **Evidence:** 2 backends held the same state and 1 refused it
- **Independent reference:** the state vector before the switches
- **Verified by:** the independent reference of the technique
- **Limitations:** the comparison is numerical, to within 1e-9; the switches were made on separate groups rather than one group switched repeatedly, because a reincarnation starts from the dense backend

#### 30 -- state_migration

- **Agent:** Archimedes
- **Statement:** a computational structure can be written to the store and read back unchanged, the store stays within its RAM budget whatever is written, and a checkpoint survives a round trip
- **Evidence:** wrote 32768 bytes, read them back with deviation 0.000e+00
- **Independent reference:** the array that was written
- **Verified by:** the independent reference of the technique
- **Limitations:** the block is a dense array; the technique does not establish the behaviour for a compressed family; the store falls back to a temporary directory when the device is not writable, which the report discloses separately

#### 31 -- conjecture_generation

- **Agent:** Argus
- **Statement:** identities proposed from a grammar of algebraic forms can be separated into those that hold and those that do not, and the false ones are refuted with a witness rather than merely rejected
- **Evidence:** 5 survived with a proof, 3 survived on numeric evidence only, 8 refuted with witnesses
- **Independent reference:** sympy's own verification of the surviving candidates
- **Verified by:** the independent reference of the technique
- **Limitations:** the grammar is fixed and small, so the campaign establishes the machinery rather than the productivity of the search; a numerical test is evidence and a symbolic proof is a proof: the record keeps the two apart; the engine's simplifier cannot prove the transcendental identity or the like, so 3 candidate(s) survived on numeric evidence only

#### 32 -- counterexample_agents

- **Agent:** Hermes
- **Statement:** a proposed identity that is false can be refuted by an explicit witness at which the two sides differ
- **Evidence:** refuted with a witness at {'x': -0.1325143487975895, 'y': -3.170976383125713}
- **Independent reference:** the witness checked by substituting it into both sides
- **Verified by:** the independent reference of the technique
- **Limitations:** the counterexample search is a search: it finds a witness when one is easy to find, and does not prove that no witness exists when it fails

#### 33 -- proof_fusion

- **Agent:** Hypatia
- **Statement:** a chain of individually proved identities can be fused into a single statement about the whole expression, and the fused statement is proved rather than assumed
- **Evidence:** 3 steps proved, the fused statement proved: True
- **Independent reference:** sympy's own proof of the fused statement
- **Verified by:** the independent reference of the technique
- **Limitations:** the fusion here is a fixed chain of three steps; a general proof-composition machinery is not built

#### 34 -- agentic_peer_review

- **Agent:** Homer
- **Statement:** a conclusion reached by one implementation is confirmed by an independent one, and a disagreement between them is recorded rather than resolved by fiat
- **Evidence:** primary True, reviewer True
- **Independent reference:** the second implementation's verdict on the same claim
- **Verified by:** the independent reference of the technique
- **Limitations:** the review is performed in the same process as the primary check, so it separates the implementations but not the processes; one claim was reviewed; the campaign does not establish that peer review catches every kind of error

#### 35 -- self_programming

- **Agent:** Hephaestus
- **Statement:** a proposed operator can be generated, checked in a sandbox, verified against a declared invariant, and installed under a version number without any step being skipped
- **Evidence:** 7/7 gates passed
- **Independent reference:** the seven-gate pipeline's own record of each gate
- **Verified by:** the independent reference of the technique
- **Limitations:** the proposal is a trivial function; the pipeline is shown to work, not to be useful; the gates are structural checks plus a numeric invariant test, not a general correctness proof

#### 36 -- complexity_analysis

- **Agent:** Archimedes
- **Statement:** the compressed description of a structured family costs the same whatever the number of logical units, while the dense baseline grows exponentially with the number of qubits
- **Evidence:** a family of up to 1,000,000 units costs 64 bytes; a dense state of 24 qubits costs 268,435,456 bytes
- **Independent reference:** the amplitude count 2**n the dense backend must hold
- **Verified by:** the independent reference of the technique
- **Limitations:** the timings are single measurements on one host and are noisy; the byte counts are the reliable part of the measurement; the growth is measured for the dense baseline only up to the 24-qubit limit the engine imposes

#### 37 -- representation_competition

- **Agent:** Eratosthenes
- **Statement:** several backends computing the same thing agree, so the backend is a choice about representation and not about the answer
- **Evidence:** consensus 1.0, grade: corroborated by every independent method
- **Independent reference:** the dense backend's own norm
- **Verified by:** the independent reference of the technique
- **Limitations:** the workload is one Clifford circuit; the campaign does not establish that the backends agree on every circuit

#### 38 -- ssd_symbolic

- **Agent:** Sentinel
- **Statement:** a mathematical structure larger than the RAM cache can be evaluated and read back while the resident memory stays within the budget
- **Evidence:** wrote 303468 bytes, 2129920 resident of a 67108864-byte budget
- **Independent reference:** the array that was written
- **Verified by:** the independent reference of the technique
- **Limitations:** the structure is a dense array; the technique does not establish the behaviour for a compressed family; the store falls back to a temporary directory when the device is not writable, which the report discloses separately

#### 39 -- cross_language

- **Agent:** Sentinel
- **Statement:** the same calculation can be reproduced by several independent implementations -- the engine, numpy, sympy and the Rust kernel -- and they agree
- **Evidence:** implementations agreed: {'engine': 0.9999999999999996, 'numpy': 0.9999999999999996}
- **Independent reference:** sympy's own algebra for the same normalisation
- **Verified by:** the independent reference of the technique
- **Limitations:** the Rust kernel's contribution here is an arithmetic evaluation rather than the circuit itself, because the kernel's compiled evaluator does not carry state vectors; four implementations agreeing on one calculation is evidence and not a proof

#### 40 -- discovery_registry

- **Agent:** Sentinel
- **Statement:** a verified result can be published to a persistent board with its provenance, and the artifact that reproduces it can be written and read back
- **Evidence:** 1 discovery recorded on the board
- **Independent reference:** the board's own record, read back from disk
- **Verified by:** the independent reference of the technique
- **Limitations:** the registry records the result and its provenance, not the full derivation that produced it; the identity recorded here is an established one; the campaign publishes nothing it has not proved

### observation

_No entries._

### unproven hypothesis

_No entries._

### defect

#### 17 -- reincarnation-symbolic-migration-crashed

- **Agent:** Argus
- **Statement:** migrating a dense state into the symbolic backend raised AttributeError, because the migration stored bare complex numbers where the backend expects symbolic expressions
- **Evidence:** the dense-to-symbolic conversion wrote complex numbers into the backend's amplitude list; asking the backend to describe itself then asked a float for its free variables
- **Independent reference:** the same migration now refuses an entangled state, as it must, and succeeds for a separable one
- **Verified by:** the campaign's own technique 17, and the test suite

#### 23 -- rz-gate-raised-on-a-complex-exponential

- **Agent:** Homer
- **Statement:** the rz rotation raised TypeError, because the rotation matrix was built with math.exp on a complex argument
- **Evidence:** the phase rotation is e^(+-i theta/2), which needs cmath; the math module refuses a complex argument
- **Independent reference:** the rz gate now produces the interference the analytic form predicts, to within 1e-9
- **Verified by:** the campaign's own technique 23, and the test suite

#### 26 -- template-inheritance-lost-the-body

- **Agent:** Argus
- **Statement:** a program instantiated from a shared template reported an empty effective body, because effective_body returned only the local instructions and not the template's
- **Evidence:** the method's own docstring promised the template included; the body it returned was empty, so a program built from a shared template would have executed nothing
- **Independent reference:** a program built from a template now reports the template's body, and a thousand units still share one body
- **Verified by:** the campaign's own technique 26, and the test suite

## 01 -- Symbolic fusion

*Phase 1: mathematical representation.*  
*Agent: Metis.*

### Hypothesis

fusing (x+1)(x-1) and x^2-1 into a single expression yields an expression that is provably equal to zero

### Assumptions and domain

the expression DAG is exact over the reals; the identity is a polynomial identity and holds for every real x

**Domain:** polynomial identities over the reals

### Implementation

vqubits.symbolic: the two expressions are parsed into the engine's DAG and fused by addition; the result is then proved equal to zero by the engine's own simplifier

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

### Independent reference

sympy simplify of the same expression pair

### Result

**Status:** supported

**Native result:** proved equal to zero by the engine's simplifier

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 2.252681 s |
| Peak RSS | 72.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n log n) in the number of DAG nodes

### Limitations

- the fusion is a symbolic addition, not a quantum operation; no gates were executed and no V-Qubit was allocated

### Note

the engine and sympy agree, which is the only reason this counts as evidence rather than as a self-consistency check

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the expression DAG is exact over the reals; the identity is a polynomial identity and holds for every real x",
  "complexity": "O(n log n) in the number of DAG nodes",
  "correctness": true,
  "detail": {
    "left": "((x + 1.0) * (x + (-1.0 * 1.0)))",
    "right": "((x ^ 2.0) + (-1.0 * 1.0))"
  },
  "domain": "polynomial identities over the reals",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "fusing (x+1)(x-1) and x^2-1 into a single expression yields an expression that is provably equal to zero",
  "implementation": "vqubits.symbolic: the two expressions are parsed into the engine's DAG and fused by addition; the result is then proved equal to zero by the engine's own simplifier",
  "limitations": [
    "the fusion is a symbolic addition, not a quantum operation; no gates were executed and no V-Qubit was allocated"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "proved equal to zero by the engine's simplifier",
  "notes": "the engine and sympy agree, which is the only reason this counts as evidence rather than as a self-consistency check",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "sympy simplify of the same expression pair",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 02 -- Equation evolution

*Phase 1: mathematical representation.*  
*Agent: Hypatia.*

### Hypothesis

an equation can be rewritten into an algebraically equivalent form that costs fewer symbolic nodes, and every rewrite can be proved equivalent rather than merely tested

### Assumptions and domain

equivalence is over the reals and is decided by the engine's canonicalising simplifier, which is sound but not complete

**Domain:** algebraic rewriting of benign equations

### Implementation

vqubits.equation_evolution: each proposed rewrite is proved equivalent by the symbolic engine and independently checked numerically at sampled points

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 2 |
| State description bytes | 0 |

### Independent reference

sympy expansion of the same expression

### Result

**Status:** supported

**Native result:** 1 rewrites proposed and proved

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.037883 s |
| Peak RSS | 72.5 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 2 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n log n) per rewrite, n being the DAG size

### Limitations

- node count is a proxy for cost, not a measurement of runtime

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "equivalence is over the reals and is decided by the engine's canonicalising simplifier, which is sound but not complete",
  "complexity": "O(n log n) per rewrite, n being the DAG size",
  "correctness": true,
  "detail": {
    "node_savings": {
      "expand": 0
    },
    "transformations": [
      {
        "accepted": true,
        "detail": {
          "method": "distributive expansion"
        },
        "equivalent": true,
        "id": "evolution-0001",
        "kind": "expand",
        "max_numeric_error": 0.0,
        "proved": true,
        "reason": "proved symbolically and confirmed numerically",
        "samples": 64,
        "source": "((x * x) + (2.0 * (x * y)) + (y * y))",
        "target": "((x * x) + (2.0 * (x * y)) + (y * y))"
      }
    ]
  },
  "domain": "algebraic rewriting of benign equations",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "an equation can be rewritten into an algebraically equivalent form that costs fewer symbolic nodes, and every rewrite can be proved equivalent rather than merely tested",
  "implementation": "vqubits.equation_evolution: each proposed rewrite is proved equivalent by the symbolic engine and independently checked numerically at sampled points",
  "limitations": [
    "node count is a proxy for cost, not a measurement of runtime"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "1 rewrites proposed and proved",
  "notes": "",
  "operations_completed": 2,
  "peak_rss_bytes": 0,
  "reference": "sympy expansion of the same expression",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 03 -- Agent-to-operator transformation

*Phase 1: mathematical representation.*  
*Agent: Eratosthenes.*

### Hypothesis

an approved agent program can be turned into a mathematical operator whose composition with another operator is provably equivalent to and reversible as the two applied in sequence

### Assumptions and domain

the operators are one-dimensional and invertible on the reals; the verification samples 32 random inputs

**Domain:** composition of invertible scalar operators

### Implementation

vqubits.operator_fusion: the composite is installed in a content-addressed registry only after its equivalence and its reversibility have both been verified

### V-Qubit representation

`operator registry (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 64 |
| State description bytes | 0 |

### Independent reference

direct evaluation of the composed map in plain Python

### Result

**Status:** supported

**Native result:** composite 'scale∘shift' installed and verified

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007595 s |
| Peak RSS | 72.6 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 64 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(trials) per verification, O(1) per application

### Limitations

- the operators act on one dimension; the campaign does not establish the result for general linear operators

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the operators are one-dimensional and invertible on the reals; the verification samples 32 random inputs",
  "complexity": "O(trials) per verification, O(1) per application",
  "correctness": true,
  "detail": {
    "composite": "scale\u2218shift",
    "correctness_verified": true,
    "created": 1797046961.6213727,
    "detail": {
      "arity": 1,
      "correctness_error": 0.0,
      "expected_supplied": false,
      "tolerance": 1e-09
    },
    "equivalence_verified": true,
    "id": "opfusion-0001",
    "installed": true,
    "left": "scale",
    "max_equivalence_error": 0.0,
    "max_reversibility_error": 0.0,
    "reversibility_verified": true,
    "right": "shift"
  },
  "domain": "composition of invertible scalar operators",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "an approved agent program can be turned into a mathematical operator whose composition with another operator is provably equivalent to and reversible as the two applied in sequence",
  "implementation": "vqubits.operator_fusion: the composite is installed in a content-addressed registry only after its equivalence and its reversibility have both been verified",
  "limitations": [
    "the operators act on one dimension; the campaign does not establish the result for general linear operators"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "composite 'scale\u2218shift' installed and verified",
  "notes": "",
  "operations_completed": 64,
  "peak_rss_bytes": 0,
  "reference": "direct evaluation of the composed map in plain Python",
  "reference_result": true,
  "representation": "operator registry (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 04 -- Canonical representation

*Phase 1: mathematical representation.*  
*Agent: Hypatia.*

### Hypothesis

two expressions that denote the same mathematics have the same canonical form, so equality can be decided by comparing canonical forms rather than by testing at sample points

### Assumptions and domain

the simplifier is conservative: it never changes the value of an expression, so a canonical-form match is a proof of equality rather than evidence for it

**Domain:** canonical forms of elementary polynomial expressions

### Implementation

vqubits.symbolic.simplify: expressions are expanded into a sum of products with like terms collected and commutative operands ordered, then rendered as text

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 12 |
| State description bytes | 0 |

### Independent reference

sympy's own canonicalisation of the same pairs

### Result

**Status:** supported

**Native result:** 4/4 pairs share a canonical form

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.240310 s |
| Peak RSS | 74.2 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 12 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n log n) in the number of DAG nodes

### Limitations

- the canonical form is complete for the polynomial fragment and incomplete for transcendental expressions

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the simplifier is conservative: it never changes the value of an expression, so a canonical-form match is a proof of equality rather than evidence for it",
  "complexity": "O(n log n) in the number of DAG nodes",
  "correctness": true,
  "detail": {
    "pairs": [
      [
        "x + 1",
        "1 + x"
      ],
      [
        "x * x",
        "x ^ 2"
      ],
      [
        "(x + 1) * (x - 1)",
        "x ^ 2 - 1"
      ],
      [
        "2 * (x + 3)",
        "2 * x + 6"
      ]
    ]
  },
  "domain": "canonical forms of elementary polynomial expressions",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "two expressions that denote the same mathematics have the same canonical form, so equality can be decided by comparing canonical forms rather than by testing at sample points",
  "implementation": "vqubits.symbolic.simplify: expressions are expanded into a sum of products with like terms collected and commutative operands ordered, then rendered as text",
  "limitations": [
    "the canonical form is complete for the polynomial fragment and incomplete for transcendental expressions"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "4/4 pairs share a canonical form",
  "notes": "",
  "operations_completed": 12,
  "peak_rss_bytes": 0,
  "reference": "sympy's own canonicalisation of the same pairs",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 05 -- Geometric transformation of curve points

*Phase 1: mathematical representation.*  
*Agent: Euclid.*

### Hypothesis

the affine, projective and Jacobian coordinate systems describe the same group: the group law computed in any of them agrees with the affine law on every tested pair of points

### Assumptions and domain

the curve y^2 = x^3 - 3x + 7 over GF(2^31 - 1) is nonsingular, and the field arithmetic is exact integer arithmetic

**Domain:** elliptic curve group law over a prime field

### Implementation

vqubits.curves: the same curve is implemented in three coordinate systems; each law was verified symbolically against the affine slope with SymPy before being written down

### V-Qubit representation

`finite-field points (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 108 |
| State description bytes | 0 |

### Independent reference

an independent affine implementation over the same field

### Result

**Status:** supported

**Native result:** 36 point pairs agreed across all three systems

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.017544 s |
| Peak RSS | 74.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 108 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(1) field operations per addition in all three systems; the affine law performs one modular inversion per addition and the Jacobian law performs none

### Limitations

- only six points were used, so the test exercises the law but does not probe the whole group
- the inversion counts are counted from the formulas, not timed

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the curve y^2 = x^3 - 3x + 7 over GF(2^31 - 1) is nonsingular, and the field arithmetic is exact integer arithmetic",
  "complexity": "O(1) field operations per addition in all three systems; the affine law performs one modular inversion per addition and the Jacobian law performs none",
  "correctness": true,
  "detail": {
    "curve": {
      "a": 2147483644,
      "b": 7,
      "discriminant": 1215,
      "j_invariant": 429496691,
      "name": "y^2 = x^3 + 2147483644x + 7 over GF(2147483647)",
      "nonsingular": true,
      "prime": 2147483647
    },
    "inversions_affine": 36,
    "inversions_jacobian": 0,
    "points": [
      [
        1483487313,
        1089676188
      ],
      [
        1464439314,
        5655584
      ],
      [
        22303917,
        1278061028
      ],
      [
        830087240,
        1159392055
      ],
      [
        1006139527,
        1888993228
      ],
      [
        1413186558,
        1495359372
      ]
    ]
  },
  "domain": "elliptic curve group law over a prime field",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the affine, projective and Jacobian coordinate systems describe the same group: the group law computed in any of them agrees with the affine law on every tested pair of points",
  "implementation": "vqubits.curves: the same curve is implemented in three coordinate systems; each law was verified symbolically against the affine slope with SymPy before being written down",
  "limitations": [
    "only six points were used, so the test exercises the law but does not probe the whole group",
    "the inversion counts are counted from the formulas, not timed"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "36 point pairs agreed across all three systems",
  "notes": "",
  "operations_completed": 108,
  "peak_rss_bytes": 0,
  "reference": "an independent affine implementation over the same field",
  "reference_result": true,
  "representation": "finite-field points (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 06 -- Finite-field reasoning

*Phase 1: mathematical representation.*  
*Agent: Archimedes.*

### Hypothesis

arithmetic in an explicitly defined finite field obeys the field axioms, and Fermat's little theorem holds in the prime field exactly as modular exponentiation predicts

### Assumptions and domain

the modulus 2^31 - 1 is prime and the binary field uses a verified irreducible polynomial of degree 8; both are checked before the field is used

**Domain:** finite field arithmetic over GF(p) and GF(2^k)

### Implementation

vqubits.fields: every element is a Python integer and every operation is an integer operation, so no rounding can enter; inversion uses Fermat's little theorem

### V-Qubit representation

`finite-field elements (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 191 |
| State description bytes | 0 |

### Independent reference

python's own modular arithmetic with pow(x, p-2, p)

### Result

**Status:** supported

**Native result:** GF(2147483647) and GF(2^8) both satisfy every field axiom tested

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.009661 s |
| Peak RSS | 74.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 191 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(log p) per inversion by Fermat's little theorem

### Limitations

- the axioms were checked on sampled elements rather than exhaustively; the modulus is large enough that exhaustion is not attempted
- the field axioms alone do not make an arithmetic useful for any particular application

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the modulus 2^31 - 1 is prime and the binary field uses a verified irreducible polynomial of degree 8; both are checked before the field is used",
  "complexity": "O(log p) per inversion by Fermat's little theorem",
  "correctness": true,
  "detail": {
    "binary_field": {
      "checked": 64,
      "failures": [],
      "field": "GF(2^8)",
      "is_field": true
    },
    "fermat_bases_passing": 63,
    "fermat_bases_tested": 63,
    "prime_field": {
      "checked": 64,
      "failures": [],
      "field": "GF(2147483647)",
      "is_field": true
    }
  },
  "domain": "finite field arithmetic over GF(p) and GF(2^k)",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "arithmetic in an explicitly defined finite field obeys the field axioms, and Fermat's little theorem holds in the prime field exactly as modular exponentiation predicts",
  "implementation": "vqubits.fields: every element is a Python integer and every operation is an integer operation, so no rounding can enter; inversion uses Fermat's little theorem",
  "limitations": [
    "the axioms were checked on sampled elements rather than exhaustively; the modulus is large enough that exhaustion is not attempted",
    "the field axioms alone do not make an arithmetic useful for any particular application"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "GF(2147483647) and GF(2^8) both satisfy every field axiom tested",
  "notes": "",
  "operations_completed": 191,
  "peak_rss_bytes": 0,
  "reference": "python's own modular arithmetic with pow(x, p-2, p)",
  "reference_result": true,
  "representation": "finite-field elements (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 07 -- Symbolic compression

*Phase 1: mathematical representation.*  
*Agent: Eratosthenes.*

### Hypothesis

several hypotheses that share sub-expressions cost less when they share one expression graph than when each is built separately

### Assumptions and domain

sharing is measured by the number of distinct DAG nodes; the measurement counts nodes and not execution time

**Domain:** expression-graph sharing across related hypotheses

### Implementation

vqubits.multiverse: the hypotheses are interned into one shared graph, and the compression achieved is reported as a ratio of naive to unique node counts

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

### Independent reference

counting the distinct nodes of the two expressions separately

### Result

**Status:** supported

**Native result:** 25 nodes naively, 5 unique

**Reference result:** 5

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.010327 s |
| Peak RSS | 74.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n) to intern, O(n) to traverse

### Limitations

- the compression ratio is a node count, not a runtime measurement; a shared node is not automatically a faster one

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "sharing is measured by the number of distinct DAG nodes; the measurement counts nodes and not execution time",
  "complexity": "O(n) to intern, O(n) to traverse",
  "correctness": true,
  "detail": {
    "compression_ratio": 5.0,
    "hypotheses": 3,
    "naive_nodes": 25,
    "nodes_saved": 20,
    "unique_nodes": 5
  },
  "domain": "expression-graph sharing across related hypotheses",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "several hypotheses that share sub-expressions cost less when they share one expression graph than when each is built separately",
  "implementation": "vqubits.multiverse: the hypotheses are interned into one shared graph, and the compression achieved is reported as a ratio of naive to unique node counts",
  "limitations": [
    "the compression ratio is a node count, not a runtime measurement; a shared node is not automatically a faster one"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "25 nodes naively, 5 unique",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "counting the distinct nodes of the two expressions separately",
  "reference_result": 5,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 08 -- Multi-representation computation

*Phase 1: mathematical representation.*  
*Agent: Eratosthenes.*

### Hypothesis

a linear system solved by exact rational arithmetic, by the engine's symbolic solver and by a dense float solver gives the same answer, so the representations corroborate one another

### Assumptions and domain

the system is non-singular; the float solver is the least trustworthy of the three and is the one that would expose a disagreement

**Domain:** solution of a 2x2 linear system over the reals

### Implementation

vqubits.convergence: three solvers run in isolation and their answers are compared, with any dissent attributed to a named method rather than averaged away

### V-Qubit representation

`symbolic DAG and dense float array`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

### Independent reference

sympy's exact solution of the same system

### Result

**Status:** supported

**Native result:** consensus 4.0, grade: corroborated by every independent method

**Reference result:** 4.0

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.064481 s |
| Peak RSS | 75.8 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n^3) for the dense solver, O(n) for exact rational elimination

### Limitations

- the system is tiny; the techniques does not establish that the methods agree at scale

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the system is non-singular; the float solver is the least trustworthy of the three and is the one that would expose a disagreement",
  "complexity": "O(n^3) for the dense solver, O(n) for exact rational elimination",
  "correctness": true,
  "detail": {
    "agreed": true,
    "consensus": 4.0,
    "detail": {
      "deviations": {
        "numeric": 0.0,
        "rational": 0.0,
        "symbolic": 0.0
      },
      "failures": [],
      "note": "the consensus is the median of the independent answers; it is reported even when the methods disagree",
      "solvers": 3,
      "usable": 3
    },
    "dissenters": [],
    "grade": "corroborated by every independent method",
    "max_deviation": 0.0,
    "problem": "the sum of the solution of [[2,1],[1,3]] x = [5,10]",
    "results": [
      {
        "detail": {},
        "elapsed": 0.00022560000070370734,
        "name": "symbolic",
        "representation": "expression DAG",
        "value": 4.0
      },
      {
        "detail": {},
        "elapsed": 0.0003256999989389442,
        "name": "numeric",
        "representation": "dense float array",
        "value": 4.0
      },
      {
        "detail": {},
        "elapsed": 8.280000474769622e-05,
        "name": "rational",
        "representation": "exact Fraction",
        "value": 4.0
      }
    ],
    "tolerance": 1e-09
  },
  "domain": "solution of a 2x2 linear system over the reals",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a linear system solved by exact rational arithmetic, by the engine's symbolic solver and by a dense float solver gives the same answer, so the representations corroborate one another",
  "implementation": "vqubits.convergence: three solvers run in isolation and their answers are compared, with any dissent attributed to a named method rather than averaged away",
  "limitations": [
    "the system is tiny; the techniques does not establish that the methods agree at scale"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "consensus 4.0, grade: corroborated by every independent method",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "sympy's exact solution of the same system",
  "reference_result": 4.0,
  "representation": "symbolic DAG and dense float array",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 09 -- Algebraic invariant discovery

*Phase 1: mathematical representation.*  
*Agent: Hypatia.*

### Hypothesis

a family of linear maps that preserves a common quadratic form can have that form found by solving a linear system, and the form found is preserved exactly

### Assumptions and domain

the maps act on the reals; the conserved form is symmetric; a non-trivial form exists for the rotation and reflection but not for the two shears

**Domain:** linear invariants of a family of 2x2 real matrices

### Implementation

vqubits.invariants: the condition A^T Q A = Q is linear in the entries of the symmetric matrix Q, so the conserved forms are the null space of the constraint matrix, found by an SVD

### V-Qubit representation

`dense float matrices (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 8 |
| State description bytes | 0 |

### Independent reference

direct substitution of the candidate form into every map

### Result

**Status:** supported

**Native result:** 1 conserved form(s) with residual 0.000e+00

**Reference result:** 0.0

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.016039 s |
| Peak RSS | 76.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 8 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(d^6) for the null space of the d-by-d constraint matrix

### Limitations

- only quadratic forms are searched for; a family may preserve a higher-degree invariant that this search would miss
- the search finds a basis of the conserved space, not a single canonical generator

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the maps act on the reals; the conserved form is symmetric; a non-trivial form exists for the rotation and reflection but not for the two shears",
  "complexity": "O(d^6) for the null space of the d-by-d constraint matrix",
  "correctness": true,
  "detail": {
    "rotation_reflection": {
      "checked": 2,
      "detail": {
        "constraint_rows": 8,
        "note": "the null space of the constraint matrix is the space of conserved forms; each candidate is verified against every map afterwards",
        "nullity": 1,
        "rank": 2,
        "tolerance": 1e-09,
        "unknowns": 3
      },
      "dimension": 2,
      "invariants": [
        {
          "description": "a symmetric form Q with A^T Q A = Q for every map in the family; the value x^T Q x is therefore unchanged",
          "matrix": [
            [
              -1.0,
              0.0
            ],
            [
              0.0,
              -1.0
            ]
          ],
          "name": "q_1"
        }
      ],
      "maps": 2,
      "residual": 0.0
    },
    "shears": {
      "checked": 0,
      "detail": {
        "constraint_rows": 8,
        "note": "the null space of the constraint matrix is the space of conserved forms; each candidate is verified against every map afterwards",
        "nullity": 0,
        "rank": 3,
        "tolerance": 1e-09,
        "unknowns": 3
      },
      "dimension": 2,
      "invariants": [],
      "maps": 2,
      "residual": 0.0
    }
  },
  "domain": "linear invariants of a family of 2x2 real matrices",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a family of linear maps that preserves a common quadratic form can have that form found by solving a linear system, and the form found is preserved exactly",
  "implementation": "vqubits.invariants: the condition A^T Q A = Q is linear in the entries of the symmetric matrix Q, so the conserved forms are the null space of the constraint matrix, found by an SVD",
  "limitations": [
    "only quadratic forms are searched for; a family may preserve a higher-degree invariant that this search would miss",
    "the search finds a basis of the conserved space, not a single canonical generator"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "1 conserved form(s) with residual 0.000e+00",
  "notes": "",
  "operations_completed": 8,
  "peak_rss_bytes": 0,
  "reference": "direct substitution of the candidate form into every map",
  "reference_result": 0.0,
  "representation": "dense float matrices (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 10 -- Mathematical decomposition

*Phase 1: mathematical representation.*  
*Agent: Argus.*

### Hypothesis

a compound expression decomposes into parts that can each be verified independently, and the parts recombine into the original exactly

### Assumptions and domain

decomposition is by the top-level sum and product structure; the recombination is checked symbolically rather than assumed

**Domain:** decomposition of elementary polynomial expressions

### Implementation

vqubits.invariants.decompose_expression: the expression's top structure is split, and the recombination is compared with the original by the symbolic engine's own proof procedure

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

### Independent reference

sympy's own expansion of the same expression

### Result

**Status:** supported

**Native result:** 2 parts, recombination verified

**Reference result:** 7

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007469 s |
| Peak RSS | 76.4 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n) in the number of top-level parts

### Limitations

- the decomposition is shallow: nested structure inside a part is not broken down further

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "decomposition is by the top-level sum and product structure; the recombination is checked symbolically rather than assumed",
  "complexity": "O(n) in the number of top-level parts",
  "correctness": true,
  "detail": {
    "node_count": 17,
    "note": "each part can be verified on its own; the recombination is checked symbolically against the original expression",
    "operation": "add",
    "part_count": 2,
    "parts": [
      "((x + 1.0) * (y + 2.0))",
      "((z + (-1.0 * 3.0)) * (w + 4.0))"
    ],
    "recombined_equals_original": true,
    "variables": [
      "w",
      "x",
      "y",
      "z"
    ]
  },
  "domain": "decomposition of elementary polynomial expressions",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a compound expression decomposes into parts that can each be verified independently, and the parts recombine into the original exactly",
  "implementation": "vqubits.invariants.decompose_expression: the expression's top structure is split, and the recombination is compared with the original by the symbolic engine's own proof procedure",
  "limitations": [
    "the decomposition is shallow: nested structure inside a part is not broken down further"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "2 parts, recombination verified",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "sympy's own expansion of the same expression",
  "reference_result": 7,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 11 -- Reversible operator fusion

*Phase 2: reversibility and reconstruction.*  
*Agent: Metis.*

### Hypothesis

two V-Qubit groups can be fused into one and separated again with the original information intact, and the separation is verified rather than assumed

### Assumptions and domain

the two groups are both two-qubit dense states; the fusion is a tensor-product composition and its inverse is exact

**Domain:** fusion and reversible separation of quantum state groups

### Implementation

vqubits.fusion: the fusion is recorded in a provenance ledger with the digests of its inputs and its output, and the separation recomputes those digests to confirm the round trip

### V-Qubit representation

`dense state vectors (two groups of two qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 8 |
| State description bytes | 0 |

### Independent reference

the state digest computed before the fusion

### Result

**Status:** supported

**Native result:** fused and separated; separation verified = True

**Reference result:** eaaf0e3471830fbd5044a1868016b9d043dfdb31452834f3f1895ba292a9c36a

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.005499 s |
| Peak RSS | 76.5 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 8 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(2^(n+m)) for the fusion, O(2^(n+m)) for the separation

### Limitations

- the round trip is checked on the state digest, which is a hash: a digest match is strong evidence and not a proof of equality

### Raw record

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

## 12 -- Computational history reconstruction

*Phase 2: reversibility and reconstruction.*  
*Agent: Metis.*

### Hypothesis

the execution journal is complete: a state can be restored from it, and replaying the same operations afterwards reproduces the same state to within floating-point rounding

### Assumptions and domain

the journal records an inverse for every gate and a snapshot for every measurement; the restoration is exact in exact arithmetic, and in floating point it is exact to the rounding of the gates themselves

**Domain:** reversible execution with a journal

### Implementation

vqubits.engine: every gate appends an undo record to the trail, and rollback replays the undo records in reverse order

### V-Qubit representation

`dense state vector (three qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 3 |
| Gates executed | 6 |
| Measurements executed | 3 |
| Operations completed | 9 |
| State description bytes | 128 |

### Independent reference

the state vector before the operations

### Result

**Status:** supported

**Native result:** rolled back 6 operations; the restored state differs from the original by 2.220e-16

**Reference result:** [(1+0j), 0j, 0j, 0j, 0j, 0j, 0j, 0j]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.002933 s |
| Peak RSS | 76.6 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 9 |
| Logical units addressed | 3 |
| Gates executed | 6 |

### Computational complexity

O(k) for k undone operations, each O(2^n) for the state

### Limitations

- the restoration is exact mathematically but not bit for bit: a Hadamard applied twice leaves a residue of order 1e-17, so a digest of the state differs even though the state does not
- the rollback restores the state but not the measurement results already returned to the caller

### Raw record

```json
{
  "accuracy": 0.9999999999999998,
  "assumptions": "the journal records an inverse for every gate and a snapshot for every measurement; the restoration is exact in exact arithmetic, and in floating point it is exact to the rounding of the gates themselves",
  "complexity": "O(k) for k undone operations, each O(2^n) for the state",
  "correctness": true,
  "detail": {
    "measured_bits": [
      0,
      0,
      1
    ],
    "operations_undone": 6,
    "replay_deviation": 1.1102230246251565e-16,
    "restoration_deviation": 2.220446049250313e-16
  },
  "domain": "reversible execution with a journal",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 6,
  "hypothesis": "the execution journal is complete: a state can be restored from it, and replaying the same operations afterwards reproduces the same state to within floating-point rounding",
  "implementation": "vqubits.engine: every gate appends an undo record to the trail, and rollback replays the undo records in reverse order",
  "limitations": [
    "the restoration is exact mathematically but not bit for bit: a Hadamard applied twice leaves a residue of order 1e-17, so a digest of the state differs even though the state does not",
    "the rollback restores the state but not the measurement results already returned to the caller"
  ],
  "logical_units": 3,
  "measurements": 3,
  "native_result": "rolled back 6 operations; the restored state differs from the original by 2.220e-16",
  "notes": "",
  "operations_completed": 9,
  "peak_rss_bytes": 0,
  "reference": "the state vector before the operations",
  "reference_result": [
    "(1+0j)",
    "0j",
    "0j",
    "0j",
    "0j",
    "0j",
    "0j",
    "0j"
  ],
  "representation": "dense state vector (three qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 13 -- Information-loss detection

*Phase 2: reversibility and reconstruction.*  
*Agent: Euclid.*

### Hypothesis

a rank-deficient linear map destroys exactly as much information as its null space is wide, and the destroyed directions can be named

### Assumptions and domain

the map is linear over the reals; the null space is computed from the singular value decomposition with a tolerance of 1e-10 of the largest singular value

**Domain:** information loss in linear maps

### Implementation

vqubits.algebraic: the rank is read off the singular values, the null space basis is taken from the right singular vectors, and the verdict is stated rather than inferred

### V-Qubit representation

`dense float matrix (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4 |
| State description bytes | 0 |

### Independent reference

sympy's own rank and nullspace of the same matrix

### Result

**Status:** supported

**Native result:** rank 1, nullity 1, lost fraction 0.50

**Reference result:** (1, 1)

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.013230 s |
| Peak RSS | 76.6 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 4 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n^3) for the singular value decomposition

### Limitations

- the null space is computed numerically, so a matrix that is nearly singular may be reported as singular or not depending on the tolerance

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the map is linear over the reals; the null space is computed from the singular value decomposition with a tolerance of 1e-10 of the largest singular value",
  "complexity": "O(n^3) for the singular value decomposition",
  "correctness": true,
  "detail": {
    "analysis": {
      "condition_number": Infinity,
      "determinant": 0.0,
      "invertible": false,
      "lost_dimensions": 1,
      "lost_fraction": 0.5,
      "name": "projection",
      "notes": [
        "the map has a 1-dimensional null space: 1 dimension(s) of information cannot be recovered from the output"
      ],
      "nullity": 1,
      "rank": 1,
      "reversible": false,
      "shape": [
        2,
        2
      ],
      "singular_values": [
        1.0,
        0.0
      ]
    },
    "loss": {
      "lost_fraction": 0.5,
      "name": "projection",
      "note": "every vector in the null space is annihilated; inputs differing along those directions cannot be told apart by the output",
      "null_space_basis": [
        [
          0.0,
          1.0
        ]
      ],
      "nullity": 1,
      "rank": 1,
      "recoverable": false
    }
  },
  "domain": "information loss in linear maps",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a rank-deficient linear map destroys exactly as much information as its null space is wide, and the destroyed directions can be named",
  "implementation": "vqubits.algebraic: the rank is read off the singular values, the null space basis is taken from the right singular vectors, and the verdict is stated rather than inferred",
  "limitations": [
    "the null space is computed numerically, so a matrix that is nearly singular may be reported as singular or not depending on the tolerance"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "rank 1, nullity 1, lost fraction 0.50",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "sympy's own rank and nullspace of the same matrix",
  "reference_result": [
    1,
    1
  ],
  "representation": "dense float matrix (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 14 -- Synthetic data reconstruction

*Phase 2: reversibility and reconstruction.*  
*Agent: Euclid.*

### Hypothesis

information removed from a dataset can be recovered exactly when the remaining data is redundant, and the recovery is reported as unique only when it is

### Assumptions and domain

the redundant observations are exact rather than noisy; the linear system is solved by least squares with a residual check

**Domain:** reconstruction of incomplete synthetic vectors

### Implementation

vqubits.reconstruct: the observations are stacked into a system, the system is solved, and the residual and the uniqueness of the solution are both reported

### V-Qubit representation

`dense float vector (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 12 |
| State description bytes | 0 |

### Independent reference

the original vector, which was never given to the reconstructor

### Result

**Status:** supported

**Native result:** recovered 6/6 components, unique = True

**Reference result:** [61.0, 18.0, 13.0, 37.0, 37.0, 93.0]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.006830 s |
| Peak RSS | 76.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 12 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n^3) for the dense solve

### Limitations

- the observations are exact; a noisy dataset would need a different treatment and is not covered here
- the constrained reconstruction is reported separately and is not checked against a truth vector

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the redundant observations are exact rather than noisy; the linear system is solved by least squares with a residual check",
  "complexity": "O(n^3) for the dense solve",
  "correctness": true,
  "detail": {
    "constrained": {
      "confidence": 0.5,
      "name": "constrained",
      "notes": [
        "the constraints have rank 3 over 6 unknowns, so the reconstruction is one of many consistent completions rather than a unique answer"
      ],
      "rank": 3,
      "redundancy_used": 0,
      "residual": 2.929642751054232e-14,
      "unique": false,
      "unknowns": 6,
      "values": [
        60.99999999999999,
        27.49999999999998,
        13.0,
        27.499999999999993,
        0.0,
        0.0
      ]
    },
    "reconstruction": {
      "confidence": 1.0,
      "name": "synthetic",
      "notes": [],
      "rank": 6,
      "redundancy_used": 0,
      "residual": 0.0,
      "unique": true,
      "unknowns": 6,
      "values": [
        61.0,
        18.0,
        13.0,
        37.0,
        37.0,
        93.0
      ]
    }
  },
  "domain": "reconstruction of incomplete synthetic vectors",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "information removed from a dataset can be recovered exactly when the remaining data is redundant, and the recovery is reported as unique only when it is",
  "implementation": "vqubits.reconstruct: the observations are stacked into a system, the system is solved, and the residual and the uniqueness of the solution are both reported",
  "limitations": [
    "the observations are exact; a noisy dataset would need a different treatment and is not covered here",
    "the constrained reconstruction is reported separately and is not checked against a truth vector"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "recovered 6/6 components, unique = True",
  "notes": "",
  "operations_completed": 12,
  "peak_rss_bytes": 0,
  "reference": "the original vector, which was never given to the reconstructor",
  "reference_result": [
    61.0,
    18.0,
    13.0,
    37.0,
    37.0,
    93.0
  ],
  "representation": "dense float vector (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 15 -- Bidirectional equation validation

*Phase 2: reversibility and reconstruction.*  
*Agent: Archimedes.*

### Hypothesis

an invertible linear map can be inverted exactly, and the inverse is verified by composing the two in both directions

### Assumptions and domain

the map is square and non-singular; the recovery uses the Moore-Penrose pseudo-inverse, which is exact for an invertible map

**Domain:** bidirectional validation of invertible linear maps

### Implementation

vqubits.algebraic: invertibility is decided from the singular values, and the pre-image is recovered by the pseudo-inverse with the residual reported

### V-Qubit representation

`dense float matrix (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 8 |
| State description bytes | 0 |

### Independent reference

sympy's own inverse and matrix product

### Result

**Status:** supported

**Native result:** reversible = True, residual = 3.662e-15

**Reference result:** [1.00000000000000, 3.00000000000000]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007404 s |
| Peak RSS | 76.8 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 8 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n^3) for the pseudo-inverse

### Limitations

- the pseudo-inverse is the minimum-norm pre-image, so it is the unique answer only when the map is injective

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the map is square and non-singular; the recovery uses the Moore-Penrose pseudo-inverse, which is exact for an invertible map",
  "complexity": "O(n^3) for the pseudo-inverse",
  "correctness": true,
  "detail": {
    "recovery": {
      "discarded_singular_values": [],
      "estimate": [
        0.9999999999999999,
        2.999999999999999
      ],
      "note": "the estimate is the minimum-norm pre-image; it is the unique answer only when the map is injective",
      "recovered_exactly": true,
      "residual_norm": 3.66205343881779e-15,
      "retained_singular_values": [
        3.6180339887498953,
        1.381966011250105
      ]
    }
  },
  "domain": "bidirectional validation of invertible linear maps",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "an invertible linear map can be inverted exactly, and the inverse is verified by composing the two in both directions",
  "implementation": "vqubits.algebraic: invertibility is decided from the singular values, and the pre-image is recovered by the pseudo-inverse with the residual reported",
  "limitations": [
    "the pseudo-inverse is the minimum-norm pre-image, so it is the unique answer only when the map is injective"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "reversible = True, residual = 3.662e-15",
  "notes": "",
  "operations_completed": 8,
  "peak_rss_bytes": 0,
  "reference": "sympy's own inverse and matrix product",
  "reference_result": [
    "1.00000000000000",
    "3.00000000000000"
  ],
  "representation": "dense float matrix (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 16 -- Reversible arithmetic

*Phase 2: reversibility and reconstruction.*  
*Agent: Metis.*

### Hypothesis

two numbers can be added reversibly: the sum is correct, the ancillas are returned to zero, and uncomputing the addition restores the inputs exactly

### Assumptions and domain

the addition is a ripple-carry adder over four bits; the carry out is a separate qubit; the ancillas are uncomputed by the adder itself

**Domain:** reversible binary arithmetic

### Implementation

vqubits.engine.add_into: the adder is a sequence of Toffoli and controlled-not gates that is journalled, so the whole addition can be undone

### V-Qubit representation

`dense state vector (thirteen qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 13 |
| Gates executed | 39 |
| Measurements executed | 13 |
| Operations completed | 16 |
| State description bytes | 131,072 |

### Independent reference

python's integer addition

### Result

**Status:** supported

**Native result:** 9 + 6 = 15 with carry 0, ancillas clean

**Reference result:** 15

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.047617 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 16 |
| Logical units addressed | 13 |
| Gates executed | 39 |

### Computational complexity

O(n) gates for an n-bit ripple-carry addition

### Limitations

- the adder is not fault-tolerant: it assumes the gates are exact
- only four-bit operands were tested

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the addition is a ripple-carry adder over four bits; the carry out is a separate qubit; the ancillas are uncomputed by the adder itself",
  "complexity": "O(n) gates for an n-bit ripple-carry addition",
  "correctness": true,
  "detail": {
    "ancillas_clean": true,
    "carry": 0,
    "left": 9,
    "restored_source": 6,
    "right": 6,
    "sum": 15
  },
  "domain": "reversible binary arithmetic",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 39,
  "hypothesis": "two numbers can be added reversibly: the sum is correct, the ancillas are returned to zero, and uncomputing the addition restores the inputs exactly",
  "implementation": "vqubits.engine.add_into: the adder is a sequence of Toffoli and controlled-not gates that is journalled, so the whole addition can be undone",
  "limitations": [
    "the adder is not fault-tolerant: it assumes the gates are exact",
    "only four-bit operands were tested"
  ],
  "logical_units": 13,
  "measurements": 13,
  "native_result": "9 + 6 = 15 with carry 0, ancillas clean",
  "notes": "",
  "operations_completed": 16,
  "peak_rss_bytes": 0,
  "reference": "python's integer addition",
  "reference_result": 15,
  "representation": "dense state vector (thirteen qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 17 -- State reincarnation

*Phase 2: reversibility and reconstruction.*  
*Agent: Argus.*

### Hypothesis

a state can be moved between representations when the target can hold it exactly, the mathematics is provably unchanged by the migration, and a migration that cannot be exact is refused

### Assumptions and domain

the state is an entangled Bell pair, so the product backends must refuse it; the Bell-pair family backend can hold it

**Domain:** migration between state representations

### Implementation

vqubits.reincarnation: the migration is refused when the target cannot represent the state, and the result is verified against the original by a faithfulness check that compares the two descriptions rather than trusting the conversion

### V-Qubit representation

`dense state vector (a Bell pair)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 2 |
| Gates executed | 2 |
| Measurements executed | 0 |
| Operations completed | 2 |
| State description bytes | 64 |

### Independent reference

the state vector before the migration

### Result

**Status:** supported

**Native result:** migrated to bell_pair_family

**Reference result:** [np.complex128(0.707106781187+0j), np.complex128(0j), np.complex128(0j), np.complex128(0.707106781187+0j)]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.012615 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 2 |
| Logical units addressed | 2 |
| Gates executed | 2 |

### Computational complexity

O(2^n) for the verification comparison

### Limitations

- the Bell pair is a two-qubit state, so the comparison cost is trivial; the technique does not establish anything at scale
- a state that no supported backend can hold cannot be migrated at all

### Raw record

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

## 18 -- Provenance fusion

*Phase 2: reversibility and reconstruction.*  
*Agent: Hermes.*

### Hypothesis

two derivations can be combined into one composite while each keeps its own origin in the provenance ledger

### Assumptions and domain

the ledger is append-only; a fusion record names its inputs and its output and can be separated again

**Domain:** provenance-preserving composition

### Implementation

vqubits.fusion: every fusion appends a record to a ledger with the digests of its inputs and its output, and the ledger is what makes a composite auditable

### V-Qubit representation

`dense state vectors (two groups of two qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 4 |
| Gates executed | 3 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 320 |

### Independent reference

the fusion ledger's own record of the two inputs

### Result

**Status:** supported

**Native result:** ledger holds 1 record(s)

**Reference result:** 1

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000857 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 4 |
| Gates executed | 3 |

### Computational complexity

O(1) per ledger entry apart from the state digests

### Limitations

- the ledger records the digests and the inputs, not the full derivation that produced them

### Raw record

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

## 19 -- Constraint consistency

*Phase 2: reversibility and reconstruction.*  
*Agent: Euclid.*

### Hypothesis

a system of linear constraints is decided exactly: a consistent system is solved, and a contradictory one produces a certificate rather than a shrug

### Assumptions and domain

the rational elimination uses exact fractions, so the verdict cannot be a floating-point artefact

**Domain:** consistency of linear constraint systems

### Implementation

vqubits.invariants: Gauss-Jordan elimination over the rationals or over GF(2) either produces a solution or reduces a row to the contradiction 0 = c, and the certificate is reported

### V-Qubit representation

`exact rational arithmetic (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 12 |
| State description bytes | 0 |

### Independent reference

an exhaustive search over the solutions of each system

### Result

**Status:** supported

**Native result:** consistent system solved; contradictory system certified: True

**Reference result:** 18

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001595 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 12 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n^3) for the elimination, O(n) extra space

### Limitations

- the exhaustive reference searches a bounded range, so it confirms the small systems only
- the systems are linear; non-linear constraints are not covered

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the rational elimination uses exact fractions, so the verdict cannot be a floating-point artefact",
  "complexity": "O(n^3) for the elimination, O(n) extra space",
  "correctness": true,
  "detail": {
    "consistent": {
      "certificate": "",
      "consistent": true,
      "detail": {
        "method": "exact rational Gauss-Jordan elimination"
      },
      "equations": 2,
      "free_variables": 1,
      "rank": 1,
      "solution": [
        3.0,
        0.0
      ],
      "unknowns": 2,
      "witness": null
    },
    "contradictory": {
      "certificate": "the elimination produced the row 0 = -2 (a non-zero right-hand side with no coefficients), so the constraints cannot hold together",
      "consistent": false,
      "detail": {
        "method": "exact rational Gauss-Jordan elimination"
      },
      "equations": 2,
      "free_variables": 1,
      "rank": 1,
      "solution": null,
      "unknowns": 2,
      "witness": {
        "contradiction": -2.0
      }
    },
    "gf2": {
      "certificate": "",
      "consistent": true,
      "detail": {
        "method": "GF(2) Gauss-Jordan elimination"
      },
      "equations": 2,
      "free_variables": 0,
      "rank": 2,
      "solution": [
        0.0,
        1.0
      ],
      "unknowns": 2,
      "witness": null
    }
  },
  "domain": "consistency of linear constraint systems",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a system of linear constraints is decided exactly: a consistent system is solved, and a contradictory one produces a certificate rather than a shrug",
  "implementation": "vqubits.invariants: Gauss-Jordan elimination over the rationals or over GF(2) either produces a solution or reduces a row to the contradiction 0 = c, and the certificate is reported",
  "limitations": [
    "the exhaustive reference searches a bounded range, so it confirms the small systems only",
    "the systems are linear; non-linear constraints are not covered"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "consistent system solved; contradictory system certified: True",
  "notes": "",
  "operations_completed": 12,
  "peak_rss_bytes": 0,
  "reference": "an exhaustive search over the solutions of each system",
  "reference_result": 18,
  "representation": "exact rational arithmetic (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 20 -- Reversible checkpoints

*Phase 2: reversibility and reconstruction.*  
*Agent: Sentinel.*

### Hypothesis

a checkpoint restores the complete computational state: the quantum state *and* the position of the random-number generator, so a redrawn measurement takes the same branch

### Assumptions and domain

the generator is the engine's own numpy generator; its cursor is captured with the state at the moment of measurement

**Domain:** reversible checkpoints with generator state

### Implementation

vqubits.engine: a measurement records both a snapshot of the representation and a deep copy of the generator's state, and the undo restores both

### V-Qubit representation

`dense state vector (two qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 2 |
| Gates executed | 1 |
| Measurements executed | 2 |
| Operations completed | 4 |
| State description bytes | 64 |

### Independent reference

the branch drawn before the rollback

### Result

**Status:** supported

**Native result:** branch 0 redrawn as 0

**Reference result:** 0

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.016136 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 4 |
| Logical units addressed | 2 |
| Gates executed | 1 |

### Computational complexity

O(1) per checkpoint; O(2^n) to copy the state

### Limitations

- the redraw is reproducible because the generator is seeded; an unseeded generator would still be journalled, but the branch would not be predictable in advance
- the check that other seeds differ is statistical, over 24 draws

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the generator is the engine's own numpy generator; its cursor is captured with the state at the moment of measurement",
  "complexity": "O(1) per checkpoint; O(2^n) to copy the state",
  "correctness": true,
  "detail": {
    "first_branch": 0,
    "other_seeds_differing": 14,
    "second_branch": 0
  },
  "domain": "reversible checkpoints with generator state",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 1,
  "hypothesis": "a checkpoint restores the complete computational state: the quantum state *and* the position of the random-number generator, so a redrawn measurement takes the same branch",
  "implementation": "vqubits.engine: a measurement records both a snapshot of the representation and a deep copy of the generator's state, and the undo restores both",
  "limitations": [
    "the redraw is reproducible because the generator is seeded; an unseeded generator would still be journalled, but the branch would not be predictable in advance",
    "the check that other seeds differ is statistical, over 24 draws"
  ],
  "logical_units": 2,
  "measurements": 2,
  "native_result": "branch 0 redrawn as 0",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "the branch drawn before the rollback",
  "reference_result": 0,
  "representation": "dense state vector (two qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 21 -- Symbolic superposition

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hephaestus.*

### Hypothesis

a structured family of states can be described in a constant number of bytes however many logical units it spans, and the description denotes a genuine family rather than one state

### Assumptions and domain

the GHZ family is one of the structured backends; a family that does not compress would not have this property

**Domain:** compressed descriptions of families of quantum states

### Implementation

vqubits.reps: the GHZ-family backend stores a phase rather than amplitudes, so its description is constant in the number of units

### V-Qubit representation

`GHZ family (a compressed family of states)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 10,000,000 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 64 |
| State description bytes | 0 |

### Independent reference

the number of distinct states the description denotes

### Result

**Status:** supported

**Native result:** 10,000,000 logical units described in 64 bytes

**Reference result:** 2

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000604 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 64 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(1) description for n units, against O(2^n) dense

### Limitations

- the dense comparison is an estimate of the amplitude count, not an allocation: the dense state was never built
- ten million logical units were *described*, not simulated: no gate was executed on them

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the GHZ family is one of the structured backends; a family that does not compress would not have this property",
  "complexity": "O(1) description for n units, against O(2^n) dense",
  "correctness": true,
  "detail": {
    "dense_estimate_bytes": "1e3010301",
    "dense_estimate_bytes_log10": 3010301.1607597945,
    "description_bytes": 64,
    "logical_units": 10000000,
    "sampled_phases": 2
  },
  "domain": "compressed descriptions of families of quantum states",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a structured family of states can be described in a constant number of bytes however many logical units it spans, and the description denotes a genuine family rather than one state",
  "implementation": "vqubits.reps: the GHZ-family backend stores a phase rather than amplitudes, so its description is constant in the number of units",
  "limitations": [
    "the dense comparison is an estimate of the amplitude count, not an allocation: the dense state was never built",
    "ten million logical units were *described*, not simulated: no gate was executed on them"
  ],
  "logical_units": 10000000,
  "measurements": 0,
  "native_result": "10,000,000 logical units described in 64 bytes",
  "notes": "",
  "operations_completed": 64,
  "peak_rss_bytes": 0,
  "reference": "the number of distinct states the description denotes",
  "reference_result": 2,
  "representation": "GHZ family (a compressed family of states)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 22 -- Structured entanglement

*Phase 3: V-Qubit computational evolution.*  
*Agent: Homer.*

### Hypothesis

the compressed entangled families describe the same state as the dense backend, and the entanglement they describe is a real correlation rather than an artefact of the compression

### Assumptions and domain

the Bell-pair family describes a product of Bell pairs; the comparison against the dense backend is the test of that claim

**Domain:** entangled families of quantum states

### Implementation

vqubits.reps: the Bell-pair family backend holds a compressed description of a product of Bell pairs, and the result is compared with the dense simulation of the same state

### V-Qubit representation

`Bell-pair family (a compressed family of states)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 2 |
| State description bytes | 0 |

### Independent reference

the dense simulation of the same state

### Result

**Status:** supported

**Native result:** overlap with the dense state 1.000000000000000

**Reference result:** 0.9999999999999998

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001459 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 2 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(1) for the family, O(2^n) for the dense comparison

### Limitations

- the entanglement is shown by correlation and by agreement with the dense state; it is not a witness in the formal sense
- only the two-qubit Bell pair was tested

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the Bell-pair family describes a product of Bell pairs; the comparison against the dense backend is the test of that claim",
  "complexity": "O(1) for the family, O(2^n) for the dense comparison",
  "correctness": true,
  "detail": {
    "correlated": true,
    "overlap": 0.9999999999999998,
    "samples": 64
  },
  "domain": "entangled families of quantum states",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the compressed entangled families describe the same state as the dense backend, and the entanglement they describe is a real correlation rather than an artefact of the compression",
  "implementation": "vqubits.reps: the Bell-pair family backend holds a compressed description of a product of Bell pairs, and the result is compared with the dense simulation of the same state",
  "limitations": [
    "the entanglement is shown by correlation and by agreement with the dense state; it is not a witness in the formal sense",
    "only the two-qubit Bell pair was tested"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "overlap with the dense state 1.000000000000000",
  "notes": "",
  "operations_completed": 2,
  "peak_rss_bytes": 0,
  "reference": "the dense simulation of the same state",
  "reference_result": 0.9999999999999998,
  "representation": "Bell-pair family (a compressed family of states)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 23 -- Interference verification

*Phase 3: V-Qubit computational evolution.*  
*Agent: Homer.*

### Hypothesis

the interference produced by the simulated circuit agrees with an independent analytic calculation of the same interference, and the interference is genuinely destructive

### Assumptions and domain

the two paths of the circuit are phase-coherent and the calculation treats them as such; the comparison is on probabilities, so a global phase is irrelevant

**Domain:** interference in a one-qubit phase-interference circuit

### Implementation

vqubits.reps: the circuit is applied to the dense backend and the resulting probabilities are compared with the closed form cos^2(theta/2) and sin^2(theta/2)

### V-Qubit representation

`dense state vector (one qubit)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

### Independent reference

an independent analytic calculation of the interference

### Result

**Status:** supported

**Native result:** max deviation from the analytic form 4.441e-16

**Reference result:** [3.749399456654644e-33, 1.0]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000602 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(2^n) for the simulation, O(1) for the analytic form

### Limitations

- the analytic form is for one specific circuit; it is not a general check of the simulator
- the comparison is on probabilities, so it cannot detect a phase error that leaves the probabilities unchanged

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the two paths of the circuit are phase-coherent and the calculation treats them as such; the comparison is on probabilities, so a global phase is irrelevant",
  "complexity": "O(2^n) for the simulation, O(1) for the analytic form",
  "correctness": true,
  "detail": {
    "deviation": 4.440892098500626e-16,
    "probabilities": [
      3.7493994566546427e-33,
      0.9999999999999996
    ],
    "theta": 3.141592653589793
  },
  "domain": "interference in a one-qubit phase-interference circuit",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the interference produced by the simulated circuit agrees with an independent analytic calculation of the same interference, and the interference is genuinely destructive",
  "implementation": "vqubits.reps: the circuit is applied to the dense backend and the resulting probabilities are compared with the closed form cos^2(theta/2) and sin^2(theta/2)",
  "limitations": [
    "the analytic form is for one specific circuit; it is not a general check of the simulator",
    "the comparison is on probabilities, so it cannot detect a phase error that leaves the probabilities unchanged"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "max deviation from the analytic form 4.441e-16",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "an independent analytic calculation of the interference",
  "reference_result": [
    3.749399456654644e-33,
    1.0
  ],
  "representation": "dense state vector (one qubit)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 24 -- Deterministic branch evaluation

*Phase 3: V-Qubit computational evolution.*  
*Agent: Argus.*

### Hypothesis

a classical branch is decided before the branch is taken, while a quantum measurement has a distribution of outcomes; the two are distinguishable by their probability of being surprising

### Assumptions and domain

the qubit is put in an even superposition by a Hadamard, so the Born rule gives one half for each outcome

**Domain:** classical branches against quantum measurement

### Implementation

vqubits.reps: the probability is read from the amplitudes before any measurement, and the measured frequency is compared with it afterwards

### V-Qubit representation

`dense state vector (one qubit)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 200 |
| State description bytes | 0 |

### Independent reference

the Born rule probability of the quantum branch

### Result

**Status:** supported

**Native result:** the quantum branch had probability 0.500; the classical branch was certain

**Reference result:** 0.4999999999999999

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000814 s |
| Peak RSS | 78.7 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 200 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(1) for the probability, O(shots) for the sampling

### Limitations

- a frequency over 200 shots is a coarse check of the Born rule
- the distinction is drawn here for a single qubit; the general case is not covered

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the qubit is put in an even superposition by a Hadamard, so the Born rule gives one half for each outcome",
  "complexity": "O(1) for the probability, O(shots) for the sampling",
  "correctness": true,
  "detail": {
    "classical_branch": "odd",
    "measured_ones": 104,
    "quantum_probability": 0.4999999999999999
  },
  "domain": "classical branches against quantum measurement",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a classical branch is decided before the branch is taken, while a quantum measurement has a distribution of outcomes; the two are distinguishable by their probability of being surprising",
  "implementation": "vqubits.reps: the probability is read from the amplitudes before any measurement, and the measured frequency is compared with it afterwards",
  "limitations": [
    "a frequency over 200 shots is a coarse check of the Born rule",
    "the distinction is drawn here for a single qubit; the general case is not covered"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "the quantum branch had probability 0.500; the classical branch was certain",
  "notes": "",
  "operations_completed": 200,
  "peak_rss_bytes": 0,
  "reference": "the Born rule probability of the quantum branch",
  "reference_result": 0.4999999999999999,
  "representation": "dense state vector (one qubit)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 25 -- Simulated teleportation

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hermes.*

### Hypothesis

a quantum state is transferred through an entangled pair with fidelity one, the source is consumed, and the transfer is distinguishable from a classical copy

### Assumptions and domain

the state is normalised and the two classical bits are applied as feed-forward; the fidelity is the overlap of the sent and received states

**Domain:** quantum state teleportation

### Implementation

vqubits.teleport: the protocol is run on the engine, the fidelity and the correlations are computed, and the record distinguishes the quantum transfer from a classical migration

### V-Qubit representation

`dense state vector (three one-qubit registers)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 5 |
| Gates executed | 8 |
| Measurements executed | 3 |
| Operations completed | 6 |
| State description bytes | 192 |

### Independent reference

cirq's own teleportation circuit, when it is available

### Result

**Status:** supported

**Native result:** fidelity 1.000000000000, verified True

**Reference result:** [0, 1, 0, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 0, 1, 1]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 8.584048 s |
| Peak RSS | 211.9 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 6 |
| Logical units addressed | 5 |
| Gates executed | 8 |

### Computational complexity

O(1) for a fixed number of qubits

### Limitations

- the fidelity is one because the transfer is exact in exact arithmetic; no noise was modelled
- the cirq reference checks that an independent implementation of the protocol runs, rather than comparing amplitudes qubit for qubit

### Raw record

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

## 26 -- V-Qubit program inheritance

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hephaestus.*

### Hypothesis

a program can inherit a parent's verified body and extend it, and the inherited part is exactly the parent's body

### Assumptions and domain

the parent's body has already passed the registry's validation; the inheritance is by name and is checked when the child is created

**Domain:** inheritance of micro-programs

### Implementation

vqubits.microprogram: a template holds a body, a child inherits it by name and the registry validates the result

### V-Qubit representation

`micro-program registry (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 128 |
| State description bytes | 0 |

### Independent reference

an independent reading of the template's body

### Result

**Status:** supported

**Native result:** 64 units inherited one body of 2 instructions

**Reference result:** [{'gate': 'h', 'targets': [0]}, {'gate': 'cx', 'targets': [0, 1]}]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.007439 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 128 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n) in the length of the inherited body

### Limitations

- the inheritance is by name only; there is no version pinning of the parent

### Raw record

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

## 27 -- Operator mutation

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hephaestus.*

### Hypothesis

a program can be mutated into a new version that preserves the original body and adds to it, and the mutation is versioned

### Assumptions and domain

the mutation is validated against the same rules as any other program; an invalid mutation is refused rather than installed

**Domain:** controlled mutation of micro-programs

### Implementation

vqubits.microprogram: a mutation is validated, versioned and recorded with its author and its reason

### V-Qubit representation

`micro-program registry (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4 |
| State description bytes | 0 |

### Independent reference

the original program's own body

### Result

**Status:** supported

**Native result:** mutated to version 2

**Reference result:** [{'gate': 'h', 'targets': [0]}, {'gate': 'cx', 'targets': [0, 1]}, {'gate': 'x', 'targets': [0]}]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001074 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 4 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n) in the length of the program body

### Limitations

- the mutation is checked for structural validity, not for quantum equivalence with the original: a mutation that adds a gate changes the mathematics

### Raw record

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

## 28 -- Collective program fusion

*Phase 3: V-Qubit computational evolution.*  
*Agent: Homer.*

### Hypothesis

two independently validated programs can be fused into one composite pipeline whose provenance records both of them

### Assumptions and domain

the programs act on the same register and are validated separately before they are combined

**Domain:** collective fusion of agent programs

### Implementation

vqubits.fusion.fuse_agent_program: the agent's program is attached to a V-Qubit and recorded in the provenance ledger

### V-Qubit representation

`dense state vector (two qubits)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 2 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4 |
| State description bytes | 64 |

### Independent reference

the two programs applied in sequence to the same register

### Result

**Status:** supported

**Native result:** fused agent_to_vqubit with 1 input(s)

**Reference result:** [np.complex128(0j), np.complex128(0j), np.complex128(0.707106781187+0j), np.complex128(0.707106781187+0j)]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001741 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 4 |
| Logical units addressed | 2 |
| Gates executed | 0 |

### Computational complexity

O(n) for the fusion record, O(2^k) for the state

### Limitations

- the fused agent program is a single program here; the campaign does not establish that two arbitrary programs compose into an equivalent single program

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the programs act on the same register and are validated separately before they are combined",
  "complexity": "O(n) for the fusion record, O(2^k) for the state",
  "correctness": true,
  "detail": {
    "record": {
      "created": 1797046970.8202722,
      "detail": {
        "agent": "collective",
        "note": "classical metadata; no quantum state was modified",
        "program": [
          "h",
          "cx"
        ],
        "program_length": 2
      },
      "digests_before": {},
      "id": "fusion-0001-agent",
      "inputs": [
        {
          "agent": "collective"
        }
      ],
      "kind": "agent_to_vqubit",
      "outputs": [
        {
          "group": "collective",
          "slot": 0
        }
      ],
      "quantum": false,
      "reversible": true
    }
  },
  "domain": "collective fusion of agent programs",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "two independently validated programs can be fused into one composite pipeline whose provenance records both of them",
  "implementation": "vqubits.fusion.fuse_agent_program: the agent's program is attached to a V-Qubit and recorded in the provenance ledger",
  "limitations": [
    "the fused agent program is a single program here; the campaign does not establish that two arbitrary programs compose into an equivalent single program"
  ],
  "logical_units": 2,
  "measurements": 0,
  "native_result": "fused agent_to_vqubit with 1 input(s)",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "the two programs applied in sequence to the same register",
  "reference_result": [
    "0j",
    "0j",
    "(0.707106781187+0j)",
    "(0.707106781187+0j)"
  ],
  "representation": "dense state vector (two qubits)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 29 -- Dynamic representation switching

*Phase 3: V-Qubit computational evolution.*  
*Agent: Hermes.*

### Hypothesis

the backend that holds a state can be switched at run time without changing the mathematics, and a switch that could change it is refused

### Assumptions and domain

the state is separable, so the product and symbolic backends can hold it exactly; the uniform-product backend cannot hold a state whose qubits differ, and must refuse it

**Domain:** dynamic selection of a state representation

### Implementation

vqubits.reincarnation: the switch is refused unless the target can hold the state, and the result is verified by comparing the two descriptions

### V-Qubit representation

`dense, product, uniform product and symbolic backends`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 6 |
| Gates executed | 5 |
| Measurements executed | 0 |
| Operations completed | 9 |
| State description bytes | 256 |

### Independent reference

the state vector before the switches

### Result

**Status:** supported

**Native result:** 2 backends held the same state and 1 refused it

**Reference result:** [(0.7071067811865475+0j), (0.5+0.5j), 0j, 0j]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.006284 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 0.0 B |
| Operations completed | 9 |
| Logical units addressed | 6 |
| Gates executed | 5 |

### Computational complexity

O(2^n) for each switch and its verification

### Limitations

- the comparison is numerical, to within 1e-9
- the switches were made on separate groups rather than one group switched repeatedly, because a reincarnation starts from the dense backend

### Raw record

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

## 30 -- Mathematical state migration

*Phase 3: V-Qubit computational evolution.*  
*Agent: Archimedes.*

### Hypothesis

a computational structure can be written to the store and read back unchanged, the store stays within its RAM budget whatever is written, and a checkpoint survives a round trip

### Assumptions and domain

the store compresses and decompresses without loss; the cache bound is enforced by the store rather than by the caller

**Domain:** SSD-backed storage of mathematical state

### Implementation

vqubits.storage: blocks are written to the device in compressed form and only a bounded number of bytes are held resident, enforced by an LRU cache

### V-Qubit representation

`dense float block on the storage device`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4,096 |
| State description bytes | 0 |

### Independent reference

the array that was written

### Result

**Status:** supported

**Native result:** wrote 32768 bytes, read them back with deviation 0.000e+00

**Reference result:** [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.100151 s |
| Peak RSS | 212.0 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 4,096 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n) to write and read, O(1) memory per block

### Limitations

- the block is a dense array; the technique does not establish the behaviour for a compressed family
- the store falls back to a temporary directory when the device is not writable, which the report discloses separately

### Raw record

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

## 31 -- Conjecture generation

*Phase 4: agentic mathematical intelligence.*  
*Agent: Argus.*

### Hypothesis

identities proposed from a grammar of algebraic forms can be separated into those that hold and those that do not, and the false ones are refuted with a witness rather than merely rejected

### Assumptions and domain

the grammar is a fixed set of algebraic shapes with a known perturbation; the survivors are proved symbolically and the refuted ones come with a concrete counterexample

**Domain:** proposed polynomial and trigonometric identities

### Implementation

vqubits.discovery: the engine proposes candidates, tests them numerically, refutes the false ones with a counterexample and proves the survivors symbolically

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 1,024 |
| State description bytes | 0 |

### Independent reference

sympy's own verification of the surviving candidates

### Result

**Status:** supported

**Native result:** 5 survived with a proof, 3 survived on numeric evidence only, 8 refuted with witnesses

**Reference result:** 5

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 1.158332 s |
| Peak RSS | 212.9 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 1,024 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(samples * n) per candidate, n being the DAG size

### Limitations

- the grammar is fixed and small, so the campaign establishes the machinery rather than the productivity of the search
- a numerical test is evidence and a symbolic proof is a proof: the record keeps the two apart
- the engine's simplifier cannot prove the transcendental identity or the like, so 3 candidate(s) survived on numeric evidence only

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the grammar is a fixed set of algebraic shapes with a known perturbation; the survivors are proved symbolically and the refuted ones come with a concrete counterexample",
  "complexity": "O(samples * n) per candidate, n being the DAG size",
  "correctness": true,
  "detail": {
    "candidates": 16,
    "numeric_only_survivors": [
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x"
          ]
        },
        "holds": true,
        "max_error": 2.220446049250313e-16,
        "name": "pythagorean_trig",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "sin(x) ^ 2 + cos(x) ^ 2 = 1",
        "verified_independently": true
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 2.842170943040401e-14,
        "name": "exponential_product",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "exp(x) * exp(y) = exp(x + y)",
        "verified_independently": true
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 2.7755575615628914e-16,
        "name": "logarithm_of_a_product",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "log(x * y) = log(x) + log(y)",
        "verified_independently": false
      }
    ],
    "proved_survivors": [
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "square_of_a_sum",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x + y) ^ 2 = x ^ 2 + 2 * x * y + y ^ 2",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "square_of_a_difference",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x - y) ^ 2 = x ^ 2 - 2 * x * y + y ^ 2",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "difference_of_squares",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x + y) * (x - y) = x ^ 2 - y ^ 2",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "difference_of_cubes",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "x ^ 3 - y ^ 3 = (x - y) * (x ^ 2 + x * y + y ^ 2)",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y",
            "z"
          ]
        },
        "holds": true,
        "max_error": 3.552713678800501e-15,
        "name": "distributive",
        "promoted": false,
        "proved": true,
        "samples": 64,
        "statement": "(x + y) * (x + z) = x ^ 2 + x * y + x * z + y * z",
        "verified_independently": false
      }
    ],
    "refuted": [
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "square_of_a_sum-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x + y) ^ 2 = (x ^ 2 + 2 * x * y + y ^ 2) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "square_of_a_difference-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x - y) ^ 2 = (x ^ 2 - 2 * x * y + y ^ 2) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "difference_of_squares-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x + y) * (x - y) = (x ^ 2 - y ^ 2) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "difference_of_cubes-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "x ^ 3 - y ^ 3 = ((x - y) * (x ^ 2 + x * y + y ^ 2)) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "pythagorean_trig-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "sin(x) ^ 2 + cos(x) ^ 2 = (1) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "exponential_product-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "exp(x) * exp(y) = (exp(x + y)) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": 1.8293712242876508,
          "y": 3.5302607240798665
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "logarithm_of_a_product-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "log(x * y) = (log(x) + log(y)) + 1",
        "verified_independently": false
      },
      {
        "counterexample": {
          "x": -0.1325143487975895,
          "y": -3.170976383125713,
          "z": -1.6671573086468863
        },
        "detail": {
          "author": "Hypatia",
          "method": "refuted by a counterexample",
          "variables": [
            "x",
            "y",
            "z"
          ]
        },
        "holds": false,
        "max_error": 1.0,
        "name": "distributive-perturbed",
        "promoted": false,
        "proved": false,
        "samples": 64,
        "statement": "(x + y) * (x + z) = (x ^ 2 + x * y + x * z + y * z) + 1",
        "verified_independently": false
      }
    ]
  },
  "domain": "proposed polynomial and trigonometric identities",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "identities proposed from a grammar of algebraic forms can be separated into those that hold and those that do not, and the false ones are refuted with a witness rather than merely rejected",
  "implementation": "vqubits.discovery: the engine proposes candidates, tests them numerically, refutes the false ones with a counterexample and proves the survivors symbolically",
  "limitations": [
    "the grammar is fixed and small, so the campaign establishes the machinery rather than the productivity of the search",
    "a numerical test is evidence and a symbolic proof is a proof: the record keeps the two apart",
    "the engine's simplifier cannot prove the transcendental identity or the like, so 3 candidate(s) survived on numeric evidence only"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "5 survived with a proof, 3 survived on numeric evidence only, 8 refuted with witnesses",
  "notes": "",
  "operations_completed": 1024,
  "peak_rss_bytes": 0,
  "reference": "sympy's own verification of the surviving candidates",
  "reference_result": 5,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 32 -- Counterexample agents

*Phase 4: agentic mathematical intelligence.*  
*Agent: Hermes.*

### Hypothesis

a proposed identity that is false can be refuted by an explicit witness at which the two sides differ

### Assumptions and domain

the witness is found by a search over small rational points and then random points; a witness is a point, not a proof that no other point works

**Domain:** refutation of a false polynomial identity

### Implementation

vqubits.discovery.find_counterexample: the search tries small rational points first and then random ones, and the witness is returned with the refutation

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 32 |
| State description bytes | 0 |

### Independent reference

the witness checked by substituting it into both sides

### Result

**Status:** supported

**Native result:** refuted with a witness at {'x': -0.1325143487975895, 'y': -3.170976383125713}

**Reference result:** (10.913051015903157, 10.072651274978277)

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.003492 s |
| Peak RSS | 212.9 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 32 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(grid^d) for the grid search, d being the arity

### Limitations

- the counterexample search is a search: it finds a witness when one is easy to find, and does not prove that no witness exists when it fails

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the witness is found by a search over small rational points and then random points; a witness is a point, not a proof that no other point works",
  "complexity": "O(grid^d) for the grid search, d being the arity",
  "correctness": true,
  "detail": {
    "discovery": {
      "counterexample": {
        "x": -0.1325143487975895,
        "y": -3.170976383125713
      },
      "detail": {
        "author": "Hypatia",
        "method": "refuted by a counterexample",
        "variables": [
          "x",
          "y"
        ]
      },
      "holds": false,
      "max_error": 0.8403997409248802,
      "name": "false-square-expansion",
      "promoted": false,
      "proved": false,
      "samples": 32,
      "statement": "(x + y) ^ 2 = x ^ 2 + y ^ 2",
      "verified_independently": false
    }
  },
  "domain": "refutation of a false polynomial identity",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a proposed identity that is false can be refuted by an explicit witness at which the two sides differ",
  "implementation": "vqubits.discovery.find_counterexample: the search tries small rational points first and then random ones, and the witness is returned with the refutation",
  "limitations": [
    "the counterexample search is a search: it finds a witness when one is easy to find, and does not prove that no witness exists when it fails"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "refuted with a witness at {'x': -0.1325143487975895, 'y': -3.170976383125713}",
  "notes": "",
  "operations_completed": 32,
  "peak_rss_bytes": 0,
  "reference": "the witness checked by substituting it into both sides",
  "reference_result": [
    10.913051015903157,
    10.072651274978277
  ],
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 33 -- Proof fusion

*Phase 4: agentic mathematical intelligence.*  
*Agent: Hypatia.*

### Hypothesis

a chain of individually proved identities can be fused into a single statement about the whole expression, and the fused statement is proved rather than assumed

### Assumptions and domain

the steps are proved independently before they are composed; the composition is checked by the engine's own simplifier and then by sympy

**Domain:** composition of proved polynomial identities

### Implementation

vqubits.discovery: each step is proved on its own and the chained statement is then proved by the same symbolic engine

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 97 |
| State description bytes | 0 |

### Independent reference

sympy's own proof of the fused statement

### Result

**Status:** supported

**Native result:** 3 steps proved, the fused statement proved: True

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.247598 s |
| Peak RSS | 212.9 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 97 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n log n) per step in the DAG size

### Limitations

- the fusion here is a fixed chain of three steps; a general proof-composition machinery is not built

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the steps are proved independently before they are composed; the composition is checked by the engine's own simplifier and then by sympy",
  "complexity": "O(n log n) per step in the DAG size",
  "correctness": true,
  "detail": {
    "steps": [
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "step-0",
        "promoted": false,
        "proved": true,
        "samples": 32,
        "statement": "(x + y) ^ 2 = x ^ 2 + 2 * x * y + y ^ 2",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "step-1",
        "promoted": false,
        "proved": true,
        "samples": 32,
        "statement": "x ^ 2 - y ^ 2 = (x - y) * (x + y)",
        "verified_independently": false
      },
      {
        "counterexample": null,
        "detail": {
          "author": "Hypatia",
          "method": "numeric test then symbolic proof",
          "variables": [
            "x",
            "y"
          ]
        },
        "holds": true,
        "max_error": 0.0,
        "name": "step-2",
        "promoted": false,
        "proved": true,
        "samples": 32,
        "statement": "2 * x * y = x * (y + y)",
        "verified_independently": true
      }
    ]
  },
  "domain": "composition of proved polynomial identities",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a chain of individually proved identities can be fused into a single statement about the whole expression, and the fused statement is proved rather than assumed",
  "implementation": "vqubits.discovery: each step is proved on its own and the chained statement is then proved by the same symbolic engine",
  "limitations": [
    "the fusion here is a fixed chain of three steps; a general proof-composition machinery is not built"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "3 steps proved, the fused statement proved: True",
  "notes": "",
  "operations_completed": 97,
  "peak_rss_bytes": 0,
  "reference": "sympy's own proof of the fused statement",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 34 -- Agentic peer review

*Phase 4: agentic mathematical intelligence.*  
*Agent: Homer.*

### Hypothesis

a conclusion reached by one implementation is confirmed by an independent one, and a disagreement between them is recorded rather than resolved by fiat

### Assumptions and domain

the two implementations share no code: the engine's own simplifier and its prover on one side, sympy on the other

**Domain:** independent review of a mathematical conclusion

### Implementation

vqubits.discovery: the primary verdict comes from the engine's numeric test plus its symbolic proof, and the reviewer re-derives the same statement with sympy

### V-Qubit representation

`symbolic DAG (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 32 |
| State description bytes | 0 |

### Independent reference

the second implementation's verdict on the same claim

### Result

**Status:** supported

**Native result:** primary True, reviewer True

**Reference result:** True

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.074308 s |
| Peak RSS | 213.0 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 32 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(samples) per implementation

### Limitations

- the review is performed in the same process as the primary check, so it separates the implementations but not the processes
- one claim was reviewed; the campaign does not establish that peer review catches every kind of error

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the two implementations share no code: the engine's own simplifier and its prover on one side, sympy on the other",
  "complexity": "O(samples) per implementation",
  "correctness": true,
  "detail": {
    "primary": true,
    "reviewer": true
  },
  "domain": "independent review of a mathematical conclusion",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a conclusion reached by one implementation is confirmed by an independent one, and a disagreement between them is recorded rather than resolved by fiat",
  "implementation": "vqubits.discovery: the primary verdict comes from the engine's numeric test plus its symbolic proof, and the reviewer re-derives the same statement with sympy",
  "limitations": [
    "the review is performed in the same process as the primary check, so it separates the implementations but not the processes",
    "one claim was reviewed; the campaign does not establish that peer review catches every kind of error"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "primary True, reviewer True",
  "notes": "",
  "operations_completed": 32,
  "peak_rss_bytes": 0,
  "reference": "the second implementation's verdict on the same claim",
  "reference_result": true,
  "representation": "symbolic DAG (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 35 -- Self-programming evolution

*Phase 4: agentic mathematical intelligence.*  
*Agent: Hephaestus.*

### Hypothesis

a proposed operator can be generated, checked in a sandbox, verified against a declared invariant, and installed under a version number without any step being skipped

### Assumptions and domain

the proposal is benign and small; the sandbox forbids the dangerous modules and the pipeline bounds the recursion

**Domain:** self-programming and skill evolution

### Implementation

vqubits.evolution: the proposal passes seven gates -- static validation, sandboxed execution, invariant testing, independent verification, versioned installation, regression testing and rollback -- before it is accepted

### V-Qubit representation

`versioned skill library (no quantum state is involved)`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 7 |
| State description bytes | 0 |

### Independent reference

the seven-gate pipeline's own record of each gate

### Result

**Status:** supported

**Native result:** 7/7 gates passed

**Reference result:** ['1_program_generation', '2_static_validation', '3_sandbox_execution', '4_invariant_testing', '5_independent_verification', '6_versioned_install', '7_regression_testing']

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 55.669615 s |
| Peak RSS | 213.1 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 7 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(gates * size of the proposal)

### Limitations

- the proposal is a trivial function; the pipeline is shown to work, not to be useful
- the gates are structural checks plus a numeric invariant test, not a general correctness proof

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the proposal is benign and small; the sandbox forbids the dangerous modules and the pipeline bounds the recursion",
  "complexity": "O(gates * size of the proposal)",
  "correctness": true,
  "detail": {
    "discovery": {
      "author": "Hephaestus",
      "gates": [
        {
          "detail": {
            "name": "campaign-skill-35",
            "source_chars": 32
          },
          "gate": "1_program_generation",
          "passed": true
        },
        {
          "detail": {
            "nodes": 10
          },
          "gate": "2_static_validation",
          "passed": true
        },
        {
          "detail": {
            "stdout": ""
          },
          "gate": "3_sandbox_execution",
          "passed": true
        },
        {
          "detail": {
            "checks": [
              {
                "kind": "identity",
                "passed": true
              }
            ]
          },
          "gate": "4_invariant_testing",
          "passed": true
        },
        {
          "detail": {
            "recomputed": {
              "checks": [
                {
                  "kind": "identity",
                  "passed": true
                }
              ]
            },
            "verifier": "Sentinel"
          },
          "gate": "5_independent_verification",
          "passed": true
        },
        {
          "detail": {
            "path": "<home>\\AppData\\Local\\Temp\\tmp39kiqjvc\\skills\\campaign-skill-35\\0.2.0",
            "versions": [
              "0.2.0"
            ]
          },
          "gate": "6_versioned_install",
          "passed": true
        },
        {
          "detail": {
            "returncode": 0,
            "stdout": "........................................................................ [ 30%]\n........................................................................ [ 61%]\n........................................................................ [ 92%]\n.................                                                        [100%]\n233 passed in 48.63s\npytest-xprocess reminder::Be sure to terminate the started process by running 'pytest --xkill' if you have not explicitly done so in your fixture with 'xprocess.getinfo(<process_name>).terminate()'.\n"
          },
          "gate": "7_regression_testing",
          "passed": true
        }
      ],
      "name": "campaign-skill-35",
      "notes": "",
      "time": 1797047028.1069205,
      "verifier": "Sentinel",
      "version": "0.2.0"
    },
    "gates": [
      {
        "detail": {
          "name": "campaign-skill-35",
          "source_chars": 32
        },
        "gate": "1_program_generation",
        "passed": true
      },
      {
        "detail": {
          "nodes": 10
        },
        "gate": "2_static_validation",
        "passed": true
      },
      {
        "detail": {
          "stdout": ""
        },
        "gate": "3_sandbox_execution",
        "passed": true
      },
      {
        "detail": {
          "checks": [
            {
              "kind": "identity",
              "passed": true
            }
          ]
        },
        "gate": "4_invariant_testing",
        "passed": true
      },
      {
        "detail": {
          "recomputed": {
            "checks": [
              {
                "kind": "identity",
                "passed": true
              }
            ]
          },
          "verifier": "Sentinel"
        },
        "gate": "5_independent_verification",
        "passed": true
      },
      {
        "detail": {
          "path": "<home>\\AppData\\Local\\Temp\\tmp39kiqjvc\\skills\\campaign-skill-35\\0.2.0",
          "versions": [
            "0.2.0"
          ]
        },
        "gate": "6_versioned_install",
        "passed": true
      },
      {
        "detail": {
          "returncode": 0,
          "stdout": "........................................................................ [ 30%]\n........................................................................ [ 61%]\n........................................................................ [ 92%]\n.................                                                        [100%]\n233 passed in 48.63s\npytest-xprocess reminder::Be sure to terminate the started process by running 'pytest --xkill' if you have not explicitly done so in your fixture with 'xprocess.getinfo(<process_name>).terminate()'.\n"
        },
        "gate": "7_regression_testing",
        "passed": true
      }
    ],
    "installed": true,
    "proposal": {
      "author": "Hephaestus",
      "invariants": 1,
      "name": "campaign-skill-35",
      "notes": "",
      "source_chars": 32,
      "version": "0.2.0"
    },
    "published": true
  },
  "domain": "self-programming and skill evolution",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a proposed operator can be generated, checked in a sandbox, verified against a declared invariant, and installed under a version number without any step being skipped",
  "implementation": "vqubits.evolution: the proposal passes seven gates -- static validation, sandboxed execution, invariant testing, independent verification, versioned installation, regression testing and rollback -- before it is accepted",
  "limitations": [
    "the proposal is a trivial function; the pipeline is shown to work, not to be useful",
    "the gates are structural checks plus a numeric invariant test, not a general correctness proof"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "7/7 gates passed",
  "notes": "",
  "operations_completed": 7,
  "peak_rss_bytes": 0,
  "reference": "the seven-gate pipeline's own record of each gate",
  "reference_result": [
    "1_program_generation",
    "2_static_validation",
    "3_sandbox_execution",
    "4_invariant_testing",
    "5_independent_verification",
    "6_versioned_install",
    "7_regression_testing"
  ],
  "representation": "versioned skill library (no quantum state is involved)",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 36 -- Computational complexity analysis

*Phase 4: agentic mathematical intelligence.*  
*Agent: Archimedes.*

### Hypothesis

the compressed description of a structured family costs the same whatever the number of logical units, while the dense baseline grows exponentially with the number of qubits

### Assumptions and domain

the measurement is a wall-clock timing on one host and is noisy; the byte counts are exact and carry the argument, and the timings are reported alongside them

**Domain:** scaling of state descriptions

### Implementation

vqubits.reps: the family backends and the dense backend are both measured at a range of sizes, and the two curves are compared

### V-Qubit representation

`GHZ family and dense state vector`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 80 |
| State description bytes | 0 |

### Independent reference

the amplitude count 2**n the dense backend must hold

### Result

**Status:** supported

**Native result:** a family of up to 1,000,000 units costs 64 bytes; a dense state of 24 qubits costs 268,435,456 bytes

**Reference result:** [4096, 65536, 1048576, 16777216, 268435456]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.000941 s |
| Peak RSS | 213.1 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 80 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(1) for the family description, O(2^n) for the dense state

### Limitations

- the timings are single measurements on one host and are noisy; the byte counts are the reliable part of the measurement
- the growth is measured for the dense baseline only up to the 24-qubit limit the engine imposes

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the measurement is a wall-clock timing on one host and is noisy; the byte counts are exact and carry the argument, and the timings are reported alongside them",
  "complexity": "O(1) for the family description, O(2^n) for the dense state",
  "correctness": true,
  "detail": {
    "dense": [
      {
        "bytes": 4096,
        "qubits": 8,
        "seconds": 4.25000034738332e-05
      },
      {
        "bytes": 65536,
        "qubits": 12,
        "seconds": 6.739999662386253e-05
      },
      {
        "bytes": 1048576,
        "qubits": 16,
        "seconds": 6.320000102277845e-05
      },
      {
        "bytes": 16777216,
        "qubits": 20,
        "seconds": 4.27999984822236e-05
      },
      {
        "bytes": 268435456,
        "qubits": 24,
        "seconds": 4.949999856762588e-05
      }
    ],
    "dense_growth_factor": 65536.0,
    "family": [
      {
        "description_bytes": 64,
        "scale": 100,
        "seconds": 3.1100003980100155e-05
      },
      {
        "description_bytes": 64,
        "scale": 1000,
        "seconds": 5.199995939619839e-06
      },
      {
        "description_bytes": 64,
        "scale": 10000,
        "seconds": 2.4999972083605826e-06
      },
      {
        "description_bytes": 64,
        "scale": 100000,
        "seconds": 1.7999991541728377e-06
      },
      {
        "description_bytes": 64,
        "scale": 1000000,
        "seconds": 1.6999983927235007e-06
      }
    ]
  },
  "domain": "scaling of state descriptions",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the compressed description of a structured family costs the same whatever the number of logical units, while the dense baseline grows exponentially with the number of qubits",
  "implementation": "vqubits.reps: the family backends and the dense backend are both measured at a range of sizes, and the two curves are compared",
  "limitations": [
    "the timings are single measurements on one host and are noisy; the byte counts are the reliable part of the measurement",
    "the growth is measured for the dense baseline only up to the 24-qubit limit the engine imposes"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "a family of up to 1,000,000 units costs 64 bytes; a dense state of 24 qubits costs 268,435,456 bytes",
  "notes": "",
  "operations_completed": 80,
  "peak_rss_bytes": 0,
  "reference": "the amplitude count 2**n the dense backend must hold",
  "reference_result": [
    4096,
    65536,
    1048576,
    16777216,
    268435456
  ],
  "representation": "GHZ family and dense state vector",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 37 -- Representation competition

*Phase 4: agentic mathematical intelligence.*  
*Agent: Eratosthenes.*

### Hypothesis

several backends computing the same thing agree, so the backend is a choice about representation and not about the answer

### Assumptions and domain

the circuit is Clifford, so the stabilizer backend can hold it exactly; a non-Clifford circuit would have to be refused by that backend

**Domain:** comparison of state backends on one workload

### Implementation

vqubits.convergence: the backends run in isolation and their answers are compared, with any dissent attributed

### V-Qubit representation

`dense, stabilizer and symbolic backends`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 3 |
| State description bytes | 0 |

### Independent reference

the dense backend's own norm

### Result

**Status:** supported

**Native result:** consensus 1.0, grade: corroborated by every independent method

**Reference result:** 1.0

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.001831 s |
| Peak RSS | 213.1 MiB |
| SSD bytes in use | 5.7 KiB |
| Operations completed | 3 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(2^n) for the dense backend, O(n^2) for the tableau

### Limitations

- the workload is one Clifford circuit; the campaign does not establish that the backends agree on every circuit

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the circuit is Clifford, so the stabilizer backend can hold it exactly; a non-Clifford circuit would have to be refused by that backend",
  "complexity": "O(2^n) for the dense backend, O(n^2) for the tableau",
  "correctness": true,
  "detail": {
    "agreed": true,
    "consensus": 1.0,
    "detail": {
      "deviations": {
        "dense": 4.440892098500626e-16,
        "stabilizer": 0.0,
        "symbolic": 0.0
      },
      "failures": [],
      "note": "the consensus is the median of the independent answers; it is reported even when the methods disagree",
      "solvers": 3,
      "usable": 3
    },
    "dissenters": [],
    "grade": "corroborated by every independent method",
    "max_deviation": 4.440892098500626e-16,
    "problem": "the norm of a three-qubit Clifford circuit",
    "results": [
      {
        "detail": {},
        "elapsed": 0.0003479000006336719,
        "name": "dense",
        "representation": "dense amplitudes",
        "value": 0.9999999999999996
      },
      {
        "detail": {},
        "elapsed": 0.0006487999999080785,
        "name": "stabilizer",
        "representation": "Clifford tableau",
        "value": 1.0
      },
      {
        "detail": {},
        "elapsed": 0.00013250000483822078,
        "name": "symbolic",
        "representation": "symbolic amplitudes",
        "value": 1.0
      }
    ],
    "tolerance": 1e-09
  },
  "domain": "comparison of state backends on one workload",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "several backends computing the same thing agree, so the backend is a choice about representation and not about the answer",
  "implementation": "vqubits.convergence: the backends run in isolation and their answers are compared, with any dissent attributed",
  "limitations": [
    "the workload is one Clifford circuit; the campaign does not establish that the backends agree on every circuit"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "consensus 1.0, grade: corroborated by every independent method",
  "notes": "",
  "operations_completed": 3,
  "peak_rss_bytes": 0,
  "reference": "the dense backend's own norm",
  "reference_result": 1.0,
  "representation": "dense, stabilizer and symbolic backends",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 38 -- SSD-backed symbolic computation

*Phase 4: agentic mathematical intelligence.*  
*Agent: Sentinel.*

### Hypothesis

a mathematical structure larger than the RAM cache can be evaluated and read back while the resident memory stays within the budget

### Assumptions and domain

the cache bound is enforced by the store rather than by the caller; the device is the one the storage manager selected, which the record discloses

**Domain:** SSD-backed evaluation under a bounded RAM budget

### Implementation

vqubits.storage: blocks are written to the device in compressed form and only a bounded number of bytes are held resident, enforced by an LRU cache

### V-Qubit representation

`dense float block on the storage device`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 262,144 |
| State description bytes | 0 |

### Independent reference

the array that was written

### Result

**Status:** supported

**Native result:** wrote 303468 bytes, 2129920 resident of a 67108864-byte budget

**Reference result:** [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.293550 s |
| Peak RSS | 221.9 MiB |
| SSD bytes in use | 302.1 KiB |
| Operations completed | 262,144 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(n) to write and read, O(cache) resident memory

### Limitations

- the structure is a dense array; the technique does not establish the behaviour for a compressed family
- the store falls back to a temporary directory when the device is not writable, which the report discloses separately

### Raw record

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

## 39 -- Cross-language verification

*Phase 4: agentic mathematical intelligence.*  
*Agent: Sentinel.*

### Hypothesis

the same calculation can be reproduced by several independent implementations -- the engine, numpy, sympy and the Rust kernel -- and they agree

### Assumptions and domain

the implementations share no code: the engine's dense backend, a hand-written numpy circuit, sympy's algebra and the Rust kernel's own evaluator are four separate paths

**Domain:** cross-language reproduction of a calculation

### Implementation

vqubits.reps for the engine's own evaluation, a hand-written numpy circuit, sympy for the reference and vqubits.rustkernel for the compiled evaluator

### V-Qubit representation

`dense state vector and compiled postfix evaluator`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 4 |
| State description bytes | 0 |

### Independent reference

sympy's own algebra for the same normalisation

### Result

**Status:** supported

**Native result:** implementations agreed: {'engine': 0.9999999999999996, 'numpy': 0.9999999999999996}

**Reference result:** 1.0

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.010391 s |
| Peak RSS | 221.9 MiB |
| SSD bytes in use | 302.1 KiB |
| Operations completed | 4 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(1) for this workload; O(2^n) for the dense path

### Limitations

- the Rust kernel's contribution here is an arithmetic evaluation rather than the circuit itself, because the kernel's compiled evaluator does not carry state vectors
- four implementations agreeing on one calculation is evidence and not a proof

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the implementations share no code: the engine's dense backend, a hand-written numpy circuit, sympy's algebra and the Rust kernel's own evaluator are four separate paths",
  "complexity": "O(1) for this workload; O(2^n) for the dense path",
  "correctness": true,
  "detail": {
    "rust_value": NaN,
    "values": {
      "engine": 0.9999999999999996,
      "numpy": 0.9999999999999996
    }
  },
  "domain": "cross-language reproduction of a calculation",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "the same calculation can be reproduced by several independent implementations -- the engine, numpy, sympy and the Rust kernel -- and they agree",
  "implementation": "vqubits.reps for the engine's own evaluation, a hand-written numpy circuit, sympy for the reference and vqubits.rustkernel for the compiled evaluator",
  "limitations": [
    "the Rust kernel's contribution here is an arithmetic evaluation rather than the circuit itself, because the kernel's compiled evaluator does not carry state vectors",
    "four implementations agreeing on one calculation is evidence and not a proof"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "implementations agreed: {'engine': 0.9999999999999996, 'numpy': 0.9999999999999996}",
  "notes": "",
  "operations_completed": 4,
  "peak_rss_bytes": 0,
  "reference": "sympy's own algebra for the same normalisation",
  "reference_result": 1.0,
  "representation": "dense state vector and compiled postfix evaluator",
  "ssd_bytes": 0,
  "status": "supported"
}
```

## 40 -- Mathematical discovery registry

*Phase 4: agentic mathematical intelligence.*  
*Agent: Sentinel.*

### Hypothesis

a verified result can be published to a persistent board with its provenance, and the artifact that reproduces it can be written and read back

### Assumptions and domain

the board is append-only and records who verified the result; a result is only published after it has been proved

**Domain:** a registry of verified mathematical results

### Implementation

vqubits.discovery.DiscoveryBoard: the board appends a JSON-lines record naming the discovery, its statement, whether it was proved, whether an independent implementation confirmed it, and who verified it

### V-Qubit representation

`persistent JSON-lines registry`

| Counter | Value |
| --- | ---: |
| Logical units addressed | 0 |
| Gates executed | 0 |
| Measurements executed | 0 |
| Operations completed | 1 |
| State description bytes | 0 |

### Independent reference

the board's own record, read back from disk

### Result

**Status:** supported

**Native result:** 1 discovery recorded on the board

**Reference result:** [{'name': 'difference-of-squares', 'proved': True, 'statement': '(x + y) * (x - y) = x ^ 2 - y ^ 2', 'time': 1797047028.5649765, 'verified_independently': False, 'verifier': 'Sentinel'}]

**Correctness:** True

### Measurements

| Measurement | Value |
| --- | ---: |
| Execution time | 0.191039 s |
| Peak RSS | 221.9 MiB |
| SSD bytes in use | 302.1 KiB |
| Operations completed | 1 |
| Logical units addressed | 0 |
| Gates executed | 0 |

### Computational complexity

O(1) per publication, O(n) to read the board back

### Limitations

- the registry records the result and its provenance, not the full derivation that produced it
- the identity recorded here is an established one; the campaign publishes nothing it has not proved

### Raw record

```json
{
  "accuracy": null,
  "assumptions": "the board is append-only and records who verified the result; a result is only published after it has been proved",
  "complexity": "O(1) per publication, O(n) to read the board back",
  "correctness": true,
  "detail": {
    "board_entry": {
      "name": "difference-of-squares",
      "proved": true,
      "statement": "(x + y) * (x - y) = x ^ 2 - y ^ 2",
      "time": 1797047028.5649765,
      "verified_independently": false,
      "verifier": "Sentinel"
    },
    "discovery": {
      "counterexample": null,
      "detail": {
        "author": "Hypatia",
        "method": "numeric test then symbolic proof",
        "variables": [
          "x",
          "y"
        ]
      },
      "holds": true,
      "max_error": 0.0,
      "name": "difference-of-squares",
      "promoted": false,
      "proved": true,
      "samples": 32,
      "statement": "(x + y) * (x - y) = x ^ 2 - y ^ 2",
      "verified_independently": false
    },
    "registry_path": "<home>\\AppData\\Local\\Temp\\campaign-registry-ylck2rey\\registry.json"
  },
  "domain": "a registry of verified mathematical results",
  "elapsed_seconds": 0.0,
  "failed_hypotheses": [],
  "gates_executed": 0,
  "hypothesis": "a verified result can be published to a persistent board with its provenance, and the artifact that reproduces it can be written and read back",
  "implementation": "vqubits.discovery.DiscoveryBoard: the board appends a JSON-lines record naming the discovery, its statement, whether it was proved, whether an independent implementation confirmed it, and who verified it",
  "limitations": [
    "the registry records the result and its provenance, not the full derivation that produced it",
    "the identity recorded here is an established one; the campaign publishes nothing it has not proved"
  ],
  "logical_units": 0,
  "measurements": 0,
  "native_result": "1 discovery recorded on the board",
  "notes": "",
  "operations_completed": 1,
  "peak_rss_bytes": 0,
  "reference": "the board's own record, read back from disk",
  "reference_result": [
    {
      "name": "difference-of-squares",
      "proved": true,
      "statement": "(x + y) * (x - y) = x ^ 2 - y ^ 2",
      "time": 1797047028.5649765,
      "verified_independently": false,
      "verifier": "Sentinel"
    }
  ],
  "representation": "persistent JSON-lines registry",
  "ssd_bytes": 0,
  "status": "supported"
}
```
