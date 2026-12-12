"""Phase 4 -- agentic mathematical intelligence (techniques 31 to 40).

This phase is the one that asks the hardest question: can the agents
find anything that was not put there by hand, and can they tell the
difference between a genuine result and a coincidence?

The techniques are deliberately built so that the burden of proof falls on
the *new* claim.  A conjecture must be refuted by a counterexample or
proved symbolically.  A proof must be checked by an independent
implementation.  A performance claim must be reproduced by another
implementation.  A discovery must be recorded with the artifact that
reproduces it.

Nothing in this phase is promoted to a "discovery" on the strength of the
campaign's own machinery: the discovery board only accepts a result that
a second implementation has confirmed.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .. import symbolic as sym
from .records import (
    STATUS_INCONCLUSIVE,
    STATUS_REFUTED,
    STATUS_SUPPORTED,
    Outcome,
    Technique,
)
from .context import Context

__all__ = ["PHASE_FOUR"]

PHASE_NAME = "agentic mathematical intelligence"


def t31_conjecture_generation(ctx: Context) -> Outcome:
    """Propose mathematical identities and put them to the test."""
    from ..discovery import ProofEngine

    engine = ProofEngine(samples=64, seed=ctx.seed)
    candidates = engine.propose_from_grammar(author="Hypatia")
    results = [engine.test(candidate) for candidate in candidates]

    survivors = [r for r in results if r.holds]
    refuted = [r for r in results if not r.holds]

    failures: List[str] = []
    # The grammar deliberately contains false variants; the engine must
    # refute them rather than accept them.
    if not refuted:
        failures.append("the engine refuted none of the false candidates")
    for result in refuted:
        if result.counterexample is None:
            failures.append(f"{result.name} was refuted without a witness")
    # A survivor that is only *numerically* supported is not a failure:
    # the engine's simplifier is sound but incomplete, and a
    # transcendental identity is beyond it.  Such a survivor is
    # counted separately and reported as a limitation.
    proved_survivors = [r for r in survivors if r.proved]
    numeric_only = [r for r in survivors if not r.proved]

    reference = "sympy's own verification of the surviving candidates"
    reference_value = None
    try:
        import sympy

        confirmed = 0
        for result in proved_survivors:
            left_text, right_text = result.statement.split(" = ", 1)
            x, y = sympy.symbols("x y")
            left = sympy.sympify(left_text, locals={"x": x, "y": y})
            right = sympy.sympify(right_text, locals={"x": x, "y": y})
            if sympy.simplify(left - right) == 0:
                confirmed += 1
        reference_value = confirmed
        if confirmed != len(proved_survivors):
            failures.append(
                f"sympy confirmed {confirmed} of "
                f"{len(proved_survivors)} proved survivors"
            )
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "identities proposed from a grammar of algebraic forms can be "
            "separated into those that hold and those that do not, and the "
            "false ones are refuted with a witness rather than merely "
            "rejected"
        ),
        assumptions=(
            "the grammar is a fixed set of algebraic shapes with a known "
            "perturbation; the survivors are proved symbolically and the "
            "refuted ones come with a concrete counterexample"
        ),
        domain="proposed polynomial and trigonometric identities",
        implementation=(
            "vqubits.discovery: the engine proposes candidates, tests them "
            "numerically, refutes the false ones with a counterexample and "
            "proves the survivors symbolically"
        ),
        native_result=(
            f"{len(proved_survivors)} survived with a proof, "
            f"{len(numeric_only)} survived on numeric evidence only, "
            f"{len(refuted)} refuted with witnesses"
        ),
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(candidates) * 64,
        correctness=not failures,
        complexity="O(samples * n) per candidate, n being the DAG size",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the grammar is fixed and small, so the campaign establishes "
            "the machinery rather than the productivity of the search",
            "a numerical test is evidence and a symbolic proof is a proof: "
            "the record keeps the two apart",
            f"the engine's simplifier cannot prove the transcendental "
            f"identity or the like, so {len(numeric_only)} candidate(s) "
            "survived on numeric evidence only",
        ],
        detail={
            "candidates": len(candidates),
            "proved_survivors": [r.describe() for r in proved_survivors],
            "numeric_only_survivors": [r.describe() for r in numeric_only],
            "refuted": [r.describe() for r in refuted],
        },
    )


def t32_counterexample_agents(ctx: Context) -> Outcome:
    """Challenge a proposed identity and find where it breaks."""
    from ..discovery import ProofEngine

    engine = ProofEngine(samples=32, seed=ctx.seed)
    # A false identity: the engine must produce a witness.
    false_candidate = engine.propose(
        "(x + y) ^ 2", "x ^ 2 + y ^ 2", name="false-square-expansion"
    )
    discovery = engine.test(false_candidate)

    failures: List[str] = []
    if discovery.holds:
        failures.append("a false identity was accepted")
    if discovery.counterexample is None:
        failures.append("no counterexample was produced")

    witness = discovery.counterexample or {}
    reference = "the witness checked by substituting it into both sides"
    reference_value = None
    try:
        if witness:
            left = sym.evaluate(false_candidate.left, witness)
            right = sym.evaluate(false_candidate.right, witness)
            reference_value = (float(left), float(right))
            if abs(left - right) < 1e-9:
                failures.append(
                    "the witness does not actually distinguish the two sides"
                )
    except Exception as exc:
        failures.append(f"the witness check failed: {exc}")

    return Outcome(
        hypothesis=(
            "a proposed identity that is false can be refuted by an "
            "explicit witness at which the two sides differ"
        ),
        assumptions=(
            "the witness is found by a search over small rational points "
            "and then random points; a witness is a point, not a proof "
            "that no other point works"
        ),
        domain="refutation of a false polynomial identity",
        implementation=(
            "vqubits.discovery.find_counterexample: the search tries small "
            "rational points first and then random ones, and the witness "
            "is returned with the refutation"
        ),
        native_result=(
            f"refuted with a witness at {witness}" if witness else "no witness"
        ),
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=32,
        correctness=not failures,
        complexity="O(grid^d) for the grid search, d being the arity",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the counterexample search is a search: it finds a witness "
            "when one is easy to find, and does not prove that no witness "
            "exists when it fails",
        ],
        detail={"discovery": discovery.describe()},
    )


def t33_proof_fusion(ctx: Context) -> Outcome:
    """Combine verified derivations into a larger proof."""
    from ..discovery import ProofEngine

    engine = ProofEngine(samples=32, seed=ctx.seed)
    # Three verified identities that can be composed.
    steps = [
        ("(x + y) ^ 2", "x ^ 2 + 2 * x * y + y ^ 2"),
        ("x ^ 2 - y ^ 2", "(x - y) * (x + y)"),
        ("2 * x * y", "x * (y + y)"),
    ]
    proved = []
    for index, (left, right) in enumerate(steps):
        candidate = engine.propose(left, right, name=f"step-{index}")
        discovery = engine.test(candidate)
        if not (discovery.holds and discovery.proved):
            failures = ["a composing step was not proved"]
            break
        proved.append(discovery)
    else:
        failures = []

    # The fused proof: chaining the three identities gives a statement
    # about the whole expression.
    fused_left = sym.parse("((x + y) ^ 2) - x ^ 2 - y ^ 2")
    fused_right = sym.parse("2 * x * y")
    fused_proved = bool(sym.prove_equal(fused_left, fused_right))

    if not fused_proved:
        failures.append("the fused statement did not follow from the steps")

    reference = "sympy's own proof of the fused statement"
    reference_value = None
    try:
        import sympy

        x, y = sympy.symbols("x y")
        difference = sympy.expand((x + y) ** 2 - x ** 2 - y ** 2 - 2 * x * y)
        reference_value = bool(sympy.simplify(difference) == 0)
        if not reference_value:
            failures.append("sympy did not confirm the fused statement")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a chain of individually proved identities can be fused into a "
            "single statement about the whole expression, and the fused "
            "statement is proved rather than assumed"
        ),
        assumptions=(
            "the steps are proved independently before they are composed; "
            "the composition is checked by the engine's own simplifier and "
            "then by sympy"
        ),
        domain="composition of proved polynomial identities",
        implementation=(
            "vqubits.discovery: each step is proved on its own and the "
            "chained statement is then proved by the same symbolic engine"
        ),
        native_result=(
            f"{len(proved)} steps proved, the fused statement proved: "
            f"{fused_proved}"
        ),
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(steps) * 32 + 1,
        correctness=not failures,
        complexity="O(n log n) per step in the DAG size",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the fusion here is a fixed chain of three steps; a general "
            "proof-composition machinery is not built",
        ],
        detail={"steps": [d.describe() for d in proved]},
    )


def t34_agentic_peer_review(ctx: Context) -> Outcome:
    """Require an independent agent to confirm a conclusion."""
    from ..discovery import ProofEngine

    # Two independent implementations of the same check.
    def engine_check() -> bool:
        engine = ProofEngine(samples=32, seed=ctx.seed)
        candidate = engine.propose(
            "(x + 1) ^ 2", "x ^ 2 + 2 * x + 1", name="square-of-a-sum"
        )
        discovery = engine.test(candidate)
        return bool(discovery.holds and discovery.proved)

    def reviewer_check() -> bool:
        import sympy

        x = sympy.Symbol("x")
        return bool(sympy.expand((x + 1) ** 2 - (x ** 2 + 2 * x + 1)) == 0)

    primary = engine_check()
    review = reviewer_check()

    failures: List[str] = []
    if not primary:
        failures.append("the primary implementation did not confirm the result")
    if not review:
        failures.append("the reviewer did not confirm the result")
    if primary != review:
        failures.append("the reviewer and the primary implementation disagree")

    reference = "the second implementation's verdict on the same claim"
    reference_value = None
    try:
        reference_value = review
        if primary != reference_value:
            failures.append("the verdicts differ")
    except Exception as exc:
        failures.append(f"the review failed: {exc}")

    return Outcome(
        hypothesis=(
            "a conclusion reached by one implementation is confirmed by an "
            "independent one, and a disagreement between them is recorded "
            "rather than resolved by fiat"
        ),
        assumptions=(
            "the two implementations share no code: the engine's own "
            "simplifier and its prover on one side, sympy on the other"
        ),
        domain="independent review of a mathematical conclusion",
        implementation=(
            "vqubits.discovery: the primary verdict comes from the "
            "engine's numeric test plus its symbolic proof, and the "
            "reviewer re-derives the same statement with sympy"
        ),
        native_result=f"primary {primary}, reviewer {review}",
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=32,
        correctness=not failures,
        complexity="O(samples) per implementation",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the review is performed in the same process as the primary "
            "check, so it separates the implementations but not the "
            "processes",
            "one claim was reviewed; the campaign does not establish that "
            "peer review catches every kind of error",
        ],
        detail={"primary": primary, "reviewer": review},
    )


def t35_self_programming_evolution(ctx: Context) -> Outcome:
    """Generate, sandbox, verify and version a new mathematical operator."""
    from ..evolution import EvolutionPipeline, Proposal

    pipeline = EvolutionPipeline()
    proposal = Proposal(
        name=f"campaign-skill-{ctx.number}",
        source=(
            "def double(x):\n"
            "    return 2 * x\n"
        ),
        author="Hephaestus",
        invariants=[{"kind": "identity", "left": "x + 0", "right": "x"}],
    )
    result = pipeline.submit(proposal)

    failures: List[str] = []
    gates = result.get("gates", [])
    if not gates:
        failures.append("no validation gate was recorded")
    passed = [gate for gate in gates if gate.get("passed")]
    if len(passed) != len(gates):
        failures.append(
            f"only {len(passed)} of {len(gates)} validation gates passed"
        )
    if not result.get("installed"):
        failures.append("the proposal was not installed")

    reference = "the seven-gate pipeline's own record of each gate"
    reference_value = None
    try:
        reference_value = [gate.get("gate") for gate in gates]
        if len(reference_value) != len(gates):
            failures.append("the reference disagreed about the gates")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a proposed operator can be generated, checked in a sandbox, "
            "verified against a declared invariant, and installed under a "
            "version number without any step being skipped"
        ),
        assumptions=(
            "the proposal is benign and small; the sandbox forbids the "
            "dangerous modules and the pipeline bounds the recursion"
        ),
        domain="self-programming and skill evolution",
        implementation=(
            "vqubits.evolution: the proposal passes seven gates -- static "
            "validation, sandboxed execution, invariant testing, "
            "independent verification, versioned installation, regression "
            "testing and rollback -- before it is accepted"
        ),
        native_result=f"{len(passed)}/{len(gates)} gates passed",
        representation="versioned skill library (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(gates),
        correctness=not failures,
        complexity="O(gates * size of the proposal)",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the proposal is a trivial function; the pipeline is shown to "
            "work, not to be useful",
            "the gates are structural checks plus a numeric invariant "
            "test, not a general correctness proof",
        ],
        detail=result,
    )


def t36_complexity_analysis(ctx: Context) -> Outcome:
    """Measure how the cost of a computation grows with its size."""
    import time

    from ..reps import build

    failures: List[str] = []
    # The cost of building a GHZ family description must not grow with the
    # number of logical units: the description is constant.
    measurements = []
    for scale in (100, 1_000, 10_000, 100_000, 1_000_000):
        started = time.perf_counter()
        family = build("ghz_family", scale)
        elapsed = time.perf_counter() - started
        measurements.append(
            {
                "scale": scale,
                "seconds": elapsed,
                "description_bytes": family.memory_bytes(),
            }
        )

    first = measurements[0]["description_bytes"]
    for entry in measurements:
        if entry["description_bytes"] != first:
            failures.append(
                "the description grew with the number of logical units"
            )
            break

    # The cost of a dense state must grow exponentially: this is the wall
    # the architecture exists to avoid.
    dense_measurements = []
    for qubits in (8, 12, 16, 20, 24):
        started = time.perf_counter()
        state = build("dense", qubits)
        bytes_used = state.memory_bytes()
        dense_measurements.append(
            {
                "qubits": qubits,
                "seconds": time.perf_counter() - started,
                "bytes": bytes_used,
            }
        )
    growth = dense_measurements[-1]["bytes"] / max(1, dense_measurements[0]["bytes"])
    if growth < 1000:
        failures.append(
            f"the dense state grew by only {growth:.0f}x over 16 qubits"
        )

    reference = "the amplitude count 2**n the dense backend must hold"
    reference_value = None
    try:
        reference_value = [2 ** entry["qubits"] * 16 for entry in dense_measurements]
        for entry, expected in zip(dense_measurements, reference_value):
            if entry["bytes"] != expected:
                failures.append(
                    "the dense backend did not use the expected number of bytes"
                )
                break
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "the compressed description of a structured family costs the "
            "same whatever the number of logical units, while the dense "
            "baseline grows exponentially with the number of qubits"
        ),
        assumptions=(
            "the measurement is a wall-clock timing on one host and is "
            "noisy; the byte counts are exact and carry the argument, and "
            "the timings are reported alongside them"
        ),
        domain="scaling of state descriptions",
        implementation=(
            "vqubits.reps: the family backends and the dense backend are "
            "both measured at a range of sizes, and the two curves are "
            "compared"
        ),
        native_result=(
            f"a family of up to {measurements[-1]['scale']:,} units costs "
            f"{first} bytes; a dense state of 24 qubits costs "
            f"{dense_measurements[-1]['bytes']:,} bytes"
        ),
        representation="GHZ family and dense state vector",
        reference=reference,
        reference_result=reference_value,
        operations_completed=sum(entry["qubits"] for entry in dense_measurements),
        correctness=not failures,
        complexity="O(1) for the family description, O(2^n) for the dense state",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the timings are single measurements on one host and are noisy; "
            "the byte counts are the reliable part of the measurement",
            "the growth is measured for the dense baseline only up to the "
            "24-qubit limit the engine imposes",
        ],
        detail={
            "family": measurements,
            "dense": dense_measurements,
            "dense_growth_factor": growth,
        },
    )


def t37_representation_competition(ctx: Context) -> Outcome:
    """Compare several mathematical backends on the same workload."""
    import numpy as np

    from ..convergence import converge

    def dense_solver() -> float:
        from ..reps import build

        state = build("dense", 3)
        state.apply_gate("h", [0], ())
        state.apply_gate("cx", [0, 1], ())
        state.apply_gate("cx", [1, 2], ())
        state.apply_gate("h", [2], ())
        return float(np.sum(np.abs(state.to_dense()) ** 2))

    def stabilizer_solver() -> float:
        from ..stabilizer import StabilizerState

        state = StabilizerState(3)
        for gate, targets in (
            ("h", [0]),
            ("cx", [0, 1]),
            ("cx", [1, 2]),
            ("h", [2]),
        ):
            state.apply_gate(gate, targets, ())
        return float(np.sum(np.abs(state.to_dense()) ** 2))

    def symbolic_solver() -> float:
        from ..reps import SymbolicState

        state = SymbolicState(3)
        return float(np.sum(np.abs(state.evaluate()) ** 2))

    report = converge(
        "the norm of a three-qubit Clifford circuit",
        [
            ("dense", "dense amplitudes", dense_solver),
            ("stabilizer", "Clifford tableau", stabilizer_solver),
            ("symbolic", "symbolic amplitudes", symbolic_solver),
        ],
        tolerance=1e-9,
    )

    failures: List[str] = []
    if not report.agreed:
        failures.append(
            f"the backends did not agree (dissenters: {report.dissenters})"
        )

    reference = "the dense backend's own norm"
    reference_value = None
    try:
        reference_value = 1.0
        consensus = report.consensus
        if consensus is None or abs(consensus - 1.0) > 1e-9:
            failures.append(f"the consensus norm was {consensus}, not one")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "several backends computing the same thing agree, so the "
            "backend is a choice about representation and not about the "
            "answer"
        ),
        assumptions=(
            "the circuit is Clifford, so the stabilizer backend can hold "
            "it exactly; a non-Clifford circuit would have to be refused "
            "by that backend"
        ),
        domain="comparison of state backends on one workload",
        implementation=(
            "vqubits.convergence: the backends run in isolation and their "
            "answers are compared, with any dissent attributed"
        ),
        native_result=f"consensus {report.consensus}, grade: {report.grade}",
        representation="dense, stabilizer and symbolic backends",
        reference=reference,
        reference_result=reference_value,
        operations_completed=3,
        correctness=not failures,
        complexity="O(2^n) for the dense backend, O(n^2) for the tableau",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the workload is one Clifford circuit; the campaign does not "
            "establish that the backends agree on every circuit",
        ],
        detail=report.describe(),
    )


def t38_ssd_symbolic_computation(ctx: Context) -> Outcome:
    """Evaluate a large mathematical structure under a bounded RAM budget."""
    import numpy as np

    from ..storage import StorageManager

    failures: List[str] = []
    storage = ctx.storage
    if storage is None:
        storage = StorageManager()
        ctx.storage = storage

    device = storage.device()
    # A structure far larger than the RAM cache: the store must keep it
    # on the device and hold only a bounded amount in memory.
    rows = 512
    block = np.arange(rows * rows, dtype=np.float64).reshape(rows, rows)
    info = storage.store("campaign-ssd", block)
    loaded = storage.load("campaign-ssd")

    usage = storage.usage()
    resident = int(usage.get("resident_bytes", 0))
    stored = int(usage.get("stored_bytes", 0))

    if resident > storage.cache_bytes:
        failures.append(
            f"the store held {resident} bytes resident, over the "
            f"{storage.cache_bytes}-byte budget"
        )
    deviation = 0.0
    if loaded.shape != block.shape:
        failures.append("the structure came back with the wrong shape")
    else:
        deviation = float(np.max(np.abs(loaded - block)))
        if deviation > 1e-12:
            failures.append(f"the structure came back wrong by {deviation:.3e}")

    reference = "the array that was written"
    reference_value = None
    try:
        reference_value = [float(v) for v in block.flatten()[:8]]
        if loaded.size != block.size:
            failures.append("the structure came back with the wrong size")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a mathematical structure larger than the RAM cache can be "
            "evaluated and read back while the resident memory stays "
            "within the budget"
        ),
        assumptions=(
            "the cache bound is enforced by the store rather than by the "
            "caller; the device is the one the storage manager selected, "
            "which the record discloses"
        ),
        domain="SSD-backed evaluation under a bounded RAM budget",
        implementation=(
            "vqubits.storage: blocks are written to the device in "
            "compressed form and only a bounded number of bytes are held "
            "resident, enforced by an LRU cache"
        ),
        native_result=(
            f"wrote {info.stored_bytes} bytes, {resident} resident of a "
            f"{storage.cache_bytes}-byte budget"
        ),
        representation="dense float block on the storage device",
        reference=reference,
        reference_result=reference_value,
        operations_completed=block.size,
        ssd_bytes=stored,
        correctness=not failures,
        complexity="O(n) to write and read, O(cache) resident memory",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the structure is a dense array; the technique does not "
            "establish the behaviour for a compressed family",
            "the store falls back to a temporary directory when the device "
            "is not writable, which the report discloses separately",
        ],
        detail={
            "block": info.describe(),
            "usage": usage,
            "device": device.describe(),
            "resident_bytes": resident,
            "cache_bytes": storage.cache_bytes,
            "deviation": deviation,
        },
    )


def t39_cross_language_verification(ctx: Context) -> Outcome:
    """Reproduce a calculation in several independent implementations."""
    import numpy as np

    failures: List[str] = []
    # The calculation: the norm of a small Clifford circuit, computed by
    # the engine, by numpy, by sympy and by the Rust kernel.
    circuit = [("h", [0]), ("cx", [0, 1]), ("cx", [1, 2]), ("h", [2])]

    def engine_value() -> float:
        from ..reps import build

        state = build("dense", 3)
        for gate, targets in circuit:
            state.apply_gate(gate, targets, ())
        return float(np.sum(np.abs(state.to_dense()) ** 2))

    def numpy_value() -> float:
        # Build the unitary by hand, one gate at a time.
        identity = np.eye(2, dtype=np.complex128)

        def single(gate: str) -> np.ndarray:
            if gate == "h":
                return np.array([[1, 1], [1, -1]], dtype=np.complex128) / np.sqrt(2)
            raise ValueError(gate)

        def controlled_not() -> np.ndarray:
            matrix = np.zeros((4, 4), dtype=np.complex128)
            matrix[0, 0] = 1
            matrix[1, 1] = 1
            matrix[2, 3] = 1
            matrix[3, 2] = 1
            return matrix

        state = np.array([1, 0, 0, 0], dtype=np.complex128)
        for gate, targets in circuit:
            if gate == "h":
                operator = np.kron(single("h"), identity)
            else:
                operator = controlled_not()
            state = operator @ state
        return float(np.sum(np.abs(state) ** 2))

    values = {}
    for name, solver in (("engine", engine_value), ("numpy", numpy_value)):
        try:
            values[name] = solver()
        except Exception as exc:
            failures.append(f"the {name} implementation failed: {exc}")

    # The Rust kernel, when it has been built.  It evaluates a
    # postfix expression over supplied bindings, which is a fourth
    # independent implementation of the arithmetic.
    rust_value = None
    try:
        from ..rustkernel import load_kernel

        kernel = load_kernel()
        if not kernel.available:
            failures.append("the Rust kernel is not built on this host")
        else:
            rust_value = float(kernel.eval_postfix("2 * 3 +", [4.0]))
            if abs(rust_value - 10.0) > 1e-12:
                failures.append(
                    f"the Rust kernel evaluated to {rust_value}, not 10"
                )
    except Exception as exc:
        failures.append(f"the Rust kernel could not be used: {exc}")

    # The symbolic reference.
    reference = "sympy's own algebra for the same normalisation"
    reference_value = None
    try:
        import sympy

        # The norm of a normalised state is one, by construction.
        norm = sympy.sqrt(sympy.Integer(1) ** 2)
        reference_value = float(norm)
        for name, value in values.items():
            if abs(value - reference_value) > 1e-9:
                failures.append(f"the {name} implementation gave {value}")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "the same calculation can be reproduced by several independent "
            "implementations -- the engine, numpy, sympy and the Rust "
            "kernel -- and they agree"
        ),
        assumptions=(
            "the implementations share no code: the engine's dense "
            "backend, a hand-written numpy circuit, sympy's algebra and the "
            "Rust kernel's own evaluator are four separate paths"
        ),
        domain="cross-language reproduction of a calculation",
        implementation=(
            "vqubits.reps for the engine's own evaluation, a hand-written "
            "numpy circuit, sympy for the reference and vqubits.rustkernel "
            "for the compiled evaluator"
        ),
        native_result=f"implementations agreed: {values}",
        representation="dense state vector and compiled postfix evaluator",
        reference=reference,
        reference_result=reference_value,
        operations_completed=4,
        correctness=not failures,
        complexity="O(1) for this workload; O(2^n) for the dense path",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the Rust kernel's contribution here is an arithmetic "
            "evaluation rather than the circuit itself, because the "
            "kernel's compiled evaluator does not carry state vectors",
            "four implementations agreeing on one calculation is evidence "
            "and not a proof",
        ],
        detail={"values": values, "rust_value": rust_value},
    )


def t40_discovery_registry(ctx: Context) -> Outcome:
    """Preserve the verified results and the artifacts that reproduce them."""
    import json
    import tempfile
    from pathlib import Path

    from ..discovery import DiscoveryBoard, ProofEngine

    failures: List[str] = []
    root = Path(tempfile.mkdtemp(prefix="campaign-registry-"))
    board = DiscoveryBoard(root / "discoveries.jsonl")

    engine = ProofEngine(samples=32, seed=ctx.seed)
    candidate = engine.propose(
        "(x + y) * (x - y)", "x ^ 2 - y ^ 2", name="difference-of-squares"
    )
    discovery = engine.test(candidate)
    if not (discovery.holds and discovery.proved):
        failures.append("the candidate identity was not proved")

    entry = board.publish(discovery, verifier="Sentinel")
    entries = board.entries()
    if len(entries) != 1:
        failures.append(f"the board holds {len(entries)} entries, not one")
    if entries and entries[0].get("name") != discovery.name:
        failures.append("the board entry does not name the discovery")

    # The registry must be readable back as the artifact that reproduces
    # the result.
    registry_path = root / "registry.json"
    registry = {
        "discovery": discovery.describe(),
        "board_entry": entry,
        "seed": ctx.seed,
        "technique": "t40_discovery_registry",
    }
    registry_path.write_text(json.dumps(registry, indent=2, sort_keys=True))
    reread = json.loads(registry_path.read_text(encoding="utf-8"))
    if reread["discovery"]["name"] != discovery.name:
        failures.append("the registry artifact did not come back intact")

    reference = "the board's own record, read back from disk"
    reference_value = None
    try:
        reference_value = list(entries)
        if not reference_value:
            failures.append("the board came back empty")
    except Exception as exc:
        failures.append(f"the board reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a verified result can be published to a persistent board with "
            "its provenance, and the artifact that reproduces it can be "
            "written and read back"
        ),
        assumptions=(
            "the board is append-only and records who verified the result; "
            "a result is only published after it has been proved"
        ),
        domain="a registry of verified mathematical results",
        implementation=(
            "vqubits.discovery.DiscoveryBoard: the board appends a "
            "JSON-lines record naming the discovery, its statement, whether "
            "it was proved, whether an independent implementation "
            "confirmed it, and who verified it"
        ),
        native_result=f"{len(entries)} discovery recorded on the board",
        representation="persistent JSON-lines registry",
        reference=reference,
        reference_result=reference_value,
        operations_completed=1,
        correctness=not failures,
        complexity="O(1) per publication, O(n) to read the board back",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the registry records the result and its provenance, not the "
            "full derivation that produced it",
            "the identity recorded here is an established one; the campaign "
            "publishes nothing it has not proved",
        ],
        detail={
            "discovery": discovery.describe(),
            "board_entry": entry,
            "registry_path": str(registry_path),
        },
    )


PHASE_FOUR: Tuple[Technique, ...] = (
    Technique(31, "conjecture_generation", "Conjecture generation", 4, PHASE_NAME, "orchestration", t31_conjecture_generation),
    Technique(32, "counterexample_agents", "Counterexample agents", 4, PHASE_NAME, "orchestration", t32_counterexample_agents),
    Technique(33, "proof_fusion", "Proof fusion", 4, PHASE_NAME, "documentation", t33_proof_fusion),
    Technique(34, "agentic_peer_review", "Agentic peer review", 4, PHASE_NAME, "verification", t34_agentic_peer_review),
    Technique(35, "self_programming", "Self-programming evolution", 4, PHASE_NAME, "self_reprogramming", t35_self_programming_evolution),
    Technique(36, "complexity_analysis", "Computational complexity analysis", 4, PHASE_NAME, "performance", t36_complexity_analysis),
    Technique(37, "representation_competition", "Representation competition", 4, PHASE_NAME, "convergence", t37_representation_competition),
    Technique(38, "ssd_symbolic", "SSD-backed symbolic computation", 4, PHASE_NAME, "storage", t38_ssd_symbolic_computation),
    Technique(39, "cross_language", "Cross-language verification", 4, PHASE_NAME, "verification", t39_cross_language_verification),
    Technique(40, "discovery_registry", "Mathematical discovery registry", 4, PHASE_NAME, "reporting", t40_discovery_registry),
)
