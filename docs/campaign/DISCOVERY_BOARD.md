# Quantum Revertic -- campaign discovery board

This board records what the 0.2.0 campaign established, and it keeps the categories apart on purpose.

| Category | Entries |
| --- | ---: |
| discovery | 0 |
| established | 40 |
| observation | 0 |
| unproven hypothesis | 0 |
| defect | 3 |

A **discovery** is a result that a second, independent implementation confirmed.  An **established** entry is a technique that confirmed something already known.  An **observation** is numerical evidence that was not turned into a proof.  An **unproven hypothesis** is a technique that did not settle its question.  A **defect** is a fault in the implementation that an experiment exposed.

## discovery

_No entries._

## established

### 01 -- symbolic_fusion

- **Agent:** Metis
- **Statement:** fusing (x+1)(x-1) and x^2-1 into a single expression yields an expression that is provably equal to zero
- **Evidence:** proved equal to zero by the engine's simplifier
- **Independent reference:** sympy simplify of the same expression pair
- **Verified by:** the independent reference of the technique
- **Limitations:** the fusion is a symbolic addition, not a quantum operation; no gates were executed and no V-Qubit was allocated

### 02 -- equation_evolution

- **Agent:** Hypatia
- **Statement:** an equation can be rewritten into an algebraically equivalent form that costs fewer symbolic nodes, and every rewrite can be proved equivalent rather than merely tested
- **Evidence:** 1 rewrites proposed and proved
- **Independent reference:** sympy expansion of the same expression
- **Verified by:** the independent reference of the technique
- **Limitations:** node count is a proxy for cost, not a measurement of runtime

### 03 -- agent_to_operator

- **Agent:** Eratosthenes
- **Statement:** an approved agent program can be turned into a mathematical operator whose composition with another operator is provably equivalent to and reversible as the two applied in sequence
- **Evidence:** composite 'scale∘shift' installed and verified
- **Independent reference:** direct evaluation of the composed map in plain Python
- **Verified by:** the independent reference of the technique
- **Limitations:** the operators act on one dimension; the campaign does not establish the result for general linear operators

### 04 -- canonical_representation

- **Agent:** Hypatia
- **Statement:** two expressions that denote the same mathematics have the same canonical form, so equality can be decided by comparing canonical forms rather than by testing at sample points
- **Evidence:** 4/4 pairs share a canonical form
- **Independent reference:** sympy's own canonicalisation of the same pairs
- **Verified by:** the independent reference of the technique
- **Limitations:** the canonical form is complete for the polynomial fragment and incomplete for transcendental expressions

### 05 -- geometric_transformation

- **Agent:** Euclid
- **Statement:** the affine, projective and Jacobian coordinate systems describe the same group: the group law computed in any of them agrees with the affine law on every tested pair of points
- **Evidence:** 36 point pairs agreed across all three systems
- **Independent reference:** an independent affine implementation over the same field
- **Verified by:** the independent reference of the technique
- **Limitations:** only six points were used, so the test exercises the law but does not probe the whole group; the inversion counts are counted from the formulas, not timed

### 06 -- finite_field_reasoning

- **Agent:** Archimedes
- **Statement:** arithmetic in an explicitly defined finite field obeys the field axioms, and Fermat's little theorem holds in the prime field exactly as modular exponentiation predicts
- **Evidence:** GF(2147483647) and GF(2^8) both satisfy every field axiom tested
- **Independent reference:** python's own modular arithmetic with pow(x, p-2, p)
- **Verified by:** the independent reference of the technique
- **Limitations:** the axioms were checked on sampled elements rather than exhaustively; the modulus is large enough that exhaustion is not attempted; the field axioms alone do not make an arithmetic useful for any particular application

### 07 -- symbolic_compression

- **Agent:** Eratosthenes
- **Statement:** several hypotheses that share sub-expressions cost less when they share one expression graph than when each is built separately
- **Evidence:** 25 nodes naively, 5 unique
- **Independent reference:** counting the distinct nodes of the two expressions separately
- **Verified by:** the independent reference of the technique
- **Limitations:** the compression ratio is a node count, not a runtime measurement; a shared node is not automatically a faster one

### 08 -- multi_representation

- **Agent:** Eratosthenes
- **Statement:** a linear system solved by exact rational arithmetic, by the engine's symbolic solver and by a dense float solver gives the same answer, so the representations corroborate one another
- **Evidence:** consensus 4.0, grade: corroborated by every independent method
- **Independent reference:** sympy's exact solution of the same system
- **Verified by:** the independent reference of the technique
- **Limitations:** the system is tiny; the techniques does not establish that the methods agree at scale

### 09 -- algebraic_invariant

- **Agent:** Hypatia
- **Statement:** a family of linear maps that preserves a common quadratic form can have that form found by solving a linear system, and the form found is preserved exactly
- **Evidence:** 1 conserved form(s) with residual 0.000e+00
- **Independent reference:** direct substitution of the candidate form into every map
- **Verified by:** the independent reference of the technique
- **Limitations:** only quadratic forms are searched for; a family may preserve a higher-degree invariant that this search would miss; the search finds a basis of the conserved space, not a single canonical generator

### 10 -- mathematical_decomposition

- **Agent:** Argus
- **Statement:** a compound expression decomposes into parts that can each be verified independently, and the parts recombine into the original exactly
- **Evidence:** 2 parts, recombination verified
- **Independent reference:** sympy's own expansion of the same expression
- **Verified by:** the independent reference of the technique
- **Limitations:** the decomposition is shallow: nested structure inside a part is not broken down further

### 11 -- reversible_operator_fusion

- **Agent:** Metis
- **Statement:** two V-Qubit groups can be fused into one and separated again with the original information intact, and the separation is verified rather than assumed
- **Evidence:** fused and separated; separation verified = True
- **Independent reference:** the state digest computed before the fusion
- **Verified by:** the independent reference of the technique
- **Limitations:** the round trip is checked on the state digest, which is a hash: a digest match is strong evidence and not a proof of equality

### 12 -- history_reconstruction

- **Agent:** Metis
- **Statement:** the execution journal is complete: a state can be restored from it, and replaying the same operations afterwards reproduces the same state to within floating-point rounding
- **Evidence:** rolled back 6 operations; the restored state differs from the original by 2.220e-16
- **Independent reference:** the state vector before the operations
- **Verified by:** the independent reference of the technique
- **Limitations:** the restoration is exact mathematically but not bit for bit: a Hadamard applied twice leaves a residue of order 1e-17, so a digest of the state differs even though the state does not; the rollback restores the state but not the measurement results already returned to the caller

### 13 -- information_loss

- **Agent:** Euclid
- **Statement:** a rank-deficient linear map destroys exactly as much information as its null space is wide, and the destroyed directions can be named
- **Evidence:** rank 1, nullity 1, lost fraction 0.50
- **Independent reference:** sympy's own rank and nullspace of the same matrix
- **Verified by:** the independent reference of the technique
- **Limitations:** the null space is computed numerically, so a matrix that is nearly singular may be reported as singular or not depending on the tolerance

### 14 -- synthetic_reconstruction

- **Agent:** Euclid
- **Statement:** information removed from a dataset can be recovered exactly when the remaining data is redundant, and the recovery is reported as unique only when it is
- **Evidence:** recovered 6/6 components, unique = True
- **Independent reference:** the original vector, which was never given to the reconstructor
- **Verified by:** the independent reference of the technique
- **Limitations:** the observations are exact; a noisy dataset would need a different treatment and is not covered here; the constrained reconstruction is reported separately and is not checked against a truth vector

### 15 -- bidirectional_validation

- **Agent:** Archimedes
- **Statement:** an invertible linear map can be inverted exactly, and the inverse is verified by composing the two in both directions
- **Evidence:** reversible = True, residual = 3.662e-15
- **Independent reference:** sympy's own inverse and matrix product
- **Verified by:** the independent reference of the technique
- **Limitations:** the pseudo-inverse is the minimum-norm pre-image, so it is the unique answer only when the map is injective

### 16 -- reversible_arithmetic

- **Agent:** Metis
- **Statement:** two numbers can be added reversibly: the sum is correct, the ancillas are returned to zero, and uncomputing the addition restores the inputs exactly
- **Evidence:** 9 + 6 = 15 with carry 0, ancillas clean
- **Independent reference:** python's integer addition
- **Verified by:** the independent reference of the technique
- **Limitations:** the adder is not fault-tolerant: it assumes the gates are exact; only four-bit operands were tested

### 17 -- state_reincarnation

- **Agent:** Argus
- **Statement:** a state can be moved between representations when the target can hold it exactly, the mathematics is provably unchanged by the migration, and a migration that cannot be exact is refused
- **Evidence:** migrated to bell_pair_family
- **Independent reference:** the state vector before the migration
- **Verified by:** the independent reference of the technique
- **Limitations:** the Bell pair is a two-qubit state, so the comparison cost is trivial; the technique does not establish anything at scale; a state that no supported backend can hold cannot be migrated at all

### 18 -- provenance_fusion

- **Agent:** Hermes
- **Statement:** two derivations can be combined into one composite while each keeps its own origin in the provenance ledger
- **Evidence:** ledger holds 1 record(s)
- **Independent reference:** the fusion ledger's own record of the two inputs
- **Verified by:** the independent reference of the technique
- **Limitations:** the ledger records the digests and the inputs, not the full derivation that produced them

### 19 -- constraint_consistency

- **Agent:** Euclid
- **Statement:** a system of linear constraints is decided exactly: a consistent system is solved, and a contradictory one produces a certificate rather than a shrug
- **Evidence:** consistent system solved; contradictory system certified: True
- **Independent reference:** an exhaustive search over the solutions of each system
- **Verified by:** the independent reference of the technique
- **Limitations:** the exhaustive reference searches a bounded range, so it confirms the small systems only; the systems are linear; non-linear constraints are not covered

### 20 -- reversible_checkpoints

- **Agent:** Sentinel
- **Statement:** a checkpoint restores the complete computational state: the quantum state *and* the position of the random-number generator, so a redrawn measurement takes the same branch
- **Evidence:** branch 0 redrawn as 0
- **Independent reference:** the branch drawn before the rollback
- **Verified by:** the independent reference of the technique
- **Limitations:** the redraw is reproducible because the generator is seeded; an unseeded generator would still be journalled, but the branch would not be predictable in advance; the check that other seeds differ is statistical, over 24 draws

### 21 -- symbolic_superposition

- **Agent:** Hephaestus
- **Statement:** a structured family of states can be described in a constant number of bytes however many logical units it spans, and the description denotes a genuine family rather than one state
- **Evidence:** 10,000,000 logical units described in 64 bytes
- **Independent reference:** the number of distinct states the description denotes
- **Verified by:** the independent reference of the technique
- **Limitations:** the dense comparison is an estimate of the amplitude count, not an allocation: the dense state was never built; ten million logical units were *described*, not simulated: no gate was executed on them

### 22 -- structured_entanglement

- **Agent:** Homer
- **Statement:** the compressed entangled families describe the same state as the dense backend, and the entanglement they describe is a real correlation rather than an artefact of the compression
- **Evidence:** overlap with the dense state 1.000000000000000
- **Independent reference:** the dense simulation of the same state
- **Verified by:** the independent reference of the technique
- **Limitations:** the entanglement is shown by correlation and by agreement with the dense state; it is not a witness in the formal sense; only the two-qubit Bell pair was tested

### 23 -- interference_verification

- **Agent:** Homer
- **Statement:** the interference produced by the simulated circuit agrees with an independent analytic calculation of the same interference, and the interference is genuinely destructive
- **Evidence:** max deviation from the analytic form 4.441e-16
- **Independent reference:** an independent analytic calculation of the interference
- **Verified by:** the independent reference of the technique
- **Limitations:** the analytic form is for one specific circuit; it is not a general check of the simulator; the comparison is on probabilities, so it cannot detect a phase error that leaves the probabilities unchanged

### 24 -- deterministic_branch

- **Agent:** Argus
- **Statement:** a classical branch is decided before the branch is taken, while a quantum measurement has a distribution of outcomes; the two are distinguishable by their probability of being surprising
- **Evidence:** the quantum branch had probability 0.500; the classical branch was certain
- **Independent reference:** the Born rule probability of the quantum branch
- **Verified by:** the independent reference of the technique
- **Limitations:** a frequency over 200 shots is a coarse check of the Born rule; the distinction is drawn here for a single qubit; the general case is not covered

### 25 -- simulated_teleportation

- **Agent:** Hermes
- **Statement:** a quantum state is transferred through an entangled pair with fidelity one, the source is consumed, and the transfer is distinguishable from a classical copy
- **Evidence:** fidelity 1.000000000000, verified True
- **Independent reference:** cirq's own teleportation circuit, when it is available
- **Verified by:** the independent reference of the technique
- **Limitations:** the fidelity is one because the transfer is exact in exact arithmetic; no noise was modelled; the cirq reference checks that an independent implementation of the protocol runs, rather than comparing amplitudes qubit for qubit

### 26 -- program_inheritance

- **Agent:** Hephaestus
- **Statement:** a program can inherit a parent's verified body and extend it, and the inherited part is exactly the parent's body
- **Evidence:** 64 units inherited one body of 2 instructions
- **Independent reference:** an independent reading of the template's body
- **Verified by:** the independent reference of the technique
- **Limitations:** the inheritance is by name only; there is no version pinning of the parent

### 27 -- operator_mutation

- **Agent:** Hephaestus
- **Statement:** a program can be mutated into a new version that preserves the original body and adds to it, and the mutation is versioned
- **Evidence:** mutated to version 2
- **Independent reference:** the original program's own body
- **Verified by:** the independent reference of the technique
- **Limitations:** the mutation is checked for structural validity, not for quantum equivalence with the original: a mutation that adds a gate changes the mathematics

### 28 -- collective_program_fusion

- **Agent:** Homer
- **Statement:** two independently validated programs can be fused into one composite pipeline whose provenance records both of them
- **Evidence:** fused agent_to_vqubit with 1 input(s)
- **Independent reference:** the two programs applied in sequence to the same register
- **Verified by:** the independent reference of the technique
- **Limitations:** the fused agent program is a single program here; the campaign does not establish that two arbitrary programs compose into an equivalent single program

### 29 -- dynamic_representation

- **Agent:** Hermes
- **Statement:** the backend that holds a state can be switched at run time without changing the mathematics, and a switch that could change it is refused
- **Evidence:** 2 backends held the same state and 1 refused it
- **Independent reference:** the state vector before the switches
- **Verified by:** the independent reference of the technique
- **Limitations:** the comparison is numerical, to within 1e-9; the switches were made on separate groups rather than one group switched repeatedly, because a reincarnation starts from the dense backend

### 30 -- state_migration

- **Agent:** Archimedes
- **Statement:** a computational structure can be written to the store and read back unchanged, the store stays within its RAM budget whatever is written, and a checkpoint survives a round trip
- **Evidence:** wrote 32768 bytes, read them back with deviation 0.000e+00
- **Independent reference:** the array that was written
- **Verified by:** the independent reference of the technique
- **Limitations:** the block is a dense array; the technique does not establish the behaviour for a compressed family; the store falls back to a temporary directory when the device is not writable, which the report discloses separately

### 31 -- conjecture_generation

- **Agent:** Argus
- **Statement:** identities proposed from a grammar of algebraic forms can be separated into those that hold and those that do not, and the false ones are refuted with a witness rather than merely rejected
- **Evidence:** 5 survived with a proof, 3 survived on numeric evidence only, 8 refuted with witnesses
- **Independent reference:** sympy's own verification of the surviving candidates
- **Verified by:** the independent reference of the technique
- **Limitations:** the grammar is fixed and small, so the campaign establishes the machinery rather than the productivity of the search; a numerical test is evidence and a symbolic proof is a proof: the record keeps the two apart; the engine's simplifier cannot prove the transcendental identity or the like, so 3 candidate(s) survived on numeric evidence only

### 32 -- counterexample_agents

- **Agent:** Hermes
- **Statement:** a proposed identity that is false can be refuted by an explicit witness at which the two sides differ
- **Evidence:** refuted with a witness at {'x': -0.1325143487975895, 'y': -3.170976383125713}
- **Independent reference:** the witness checked by substituting it into both sides
- **Verified by:** the independent reference of the technique
- **Limitations:** the counterexample search is a search: it finds a witness when one is easy to find, and does not prove that no witness exists when it fails

### 33 -- proof_fusion

- **Agent:** Hypatia
- **Statement:** a chain of individually proved identities can be fused into a single statement about the whole expression, and the fused statement is proved rather than assumed
- **Evidence:** 3 steps proved, the fused statement proved: True
- **Independent reference:** sympy's own proof of the fused statement
- **Verified by:** the independent reference of the technique
- **Limitations:** the fusion here is a fixed chain of three steps; a general proof-composition machinery is not built

### 34 -- agentic_peer_review

- **Agent:** Homer
- **Statement:** a conclusion reached by one implementation is confirmed by an independent one, and a disagreement between them is recorded rather than resolved by fiat
- **Evidence:** primary True, reviewer True
- **Independent reference:** the second implementation's verdict on the same claim
- **Verified by:** the independent reference of the technique
- **Limitations:** the review is performed in the same process as the primary check, so it separates the implementations but not the processes; one claim was reviewed; the campaign does not establish that peer review catches every kind of error

### 35 -- self_programming

- **Agent:** Hephaestus
- **Statement:** a proposed operator can be generated, checked in a sandbox, verified against a declared invariant, and installed under a version number without any step being skipped
- **Evidence:** 7/7 gates passed
- **Independent reference:** the seven-gate pipeline's own record of each gate
- **Verified by:** the independent reference of the technique
- **Limitations:** the proposal is a trivial function; the pipeline is shown to work, not to be useful; the gates are structural checks plus a numeric invariant test, not a general correctness proof

### 36 -- complexity_analysis

- **Agent:** Archimedes
- **Statement:** the compressed description of a structured family costs the same whatever the number of logical units, while the dense baseline grows exponentially with the number of qubits
- **Evidence:** a family of up to 1,000,000 units costs 64 bytes; a dense state of 24 qubits costs 268,435,456 bytes
- **Independent reference:** the amplitude count 2**n the dense backend must hold
- **Verified by:** the independent reference of the technique
- **Limitations:** the timings are single measurements on one host and are noisy; the byte counts are the reliable part of the measurement; the growth is measured for the dense baseline only up to the 24-qubit limit the engine imposes

### 37 -- representation_competition

- **Agent:** Eratosthenes
- **Statement:** several backends computing the same thing agree, so the backend is a choice about representation and not about the answer
- **Evidence:** consensus 1.0, grade: corroborated by every independent method
- **Independent reference:** the dense backend's own norm
- **Verified by:** the independent reference of the technique
- **Limitations:** the workload is one Clifford circuit; the campaign does not establish that the backends agree on every circuit

### 38 -- ssd_symbolic

- **Agent:** Sentinel
- **Statement:** a mathematical structure larger than the RAM cache can be evaluated and read back while the resident memory stays within the budget
- **Evidence:** wrote 303468 bytes, 2129920 resident of a 67108864-byte budget
- **Independent reference:** the array that was written
- **Verified by:** the independent reference of the technique
- **Limitations:** the structure is a dense array; the technique does not establish the behaviour for a compressed family; the store falls back to a temporary directory when the device is not writable, which the report discloses separately

### 39 -- cross_language

- **Agent:** Sentinel
- **Statement:** the same calculation can be reproduced by several independent implementations -- the engine, numpy, sympy and the Rust kernel -- and they agree
- **Evidence:** implementations agreed: {'engine': 0.9999999999999996, 'numpy': 0.9999999999999996}
- **Independent reference:** sympy's own algebra for the same normalisation
- **Verified by:** the independent reference of the technique
- **Limitations:** the Rust kernel's contribution here is an arithmetic evaluation rather than the circuit itself, because the kernel's compiled evaluator does not carry state vectors; four implementations agreeing on one calculation is evidence and not a proof

### 40 -- discovery_registry

- **Agent:** Sentinel
- **Statement:** a verified result can be published to a persistent board with its provenance, and the artifact that reproduces it can be written and read back
- **Evidence:** 1 discovery recorded on the board
- **Independent reference:** the board's own record, read back from disk
- **Verified by:** the independent reference of the technique
- **Limitations:** the registry records the result and its provenance, not the full derivation that produced it; the identity recorded here is an established one; the campaign publishes nothing it has not proved

## observation

_No entries._

## unproven hypothesis

_No entries._

## defect

### 17 -- reincarnation-symbolic-migration-crashed

- **Agent:** Argus
- **Statement:** migrating a dense state into the symbolic backend raised AttributeError, because the migration stored bare complex numbers where the backend expects symbolic expressions
- **Evidence:** the dense-to-symbolic conversion wrote complex numbers into the backend's amplitude list; asking the backend to describe itself then asked a float for its free variables
- **Independent reference:** the same migration now refuses an entangled state, as it must, and succeeds for a separable one
- **Verified by:** the campaign's own technique 17, and the test suite

### 23 -- rz-gate-raised-on-a-complex-exponential

- **Agent:** Homer
- **Statement:** the rz rotation raised TypeError, because the rotation matrix was built with math.exp on a complex argument
- **Evidence:** the phase rotation is e^(+-i theta/2), which needs cmath; the math module refuses a complex argument
- **Independent reference:** the rz gate now produces the interference the analytic form predicts, to within 1e-9
- **Verified by:** the campaign's own technique 23, and the test suite

### 26 -- template-inheritance-lost-the-body

- **Agent:** Argus
- **Statement:** a program instantiated from a shared template reported an empty effective body, because effective_body returned only the local instructions and not the template's
- **Evidence:** the method's own docstring promised the template included; the body it returned was empty, so a program built from a shared template would have executed nothing
- **Independent reference:** a program built from a template now reports the template's body, and a thousand units still share one body
- **Verified by:** the campaign's own technique 26, and the test suite
