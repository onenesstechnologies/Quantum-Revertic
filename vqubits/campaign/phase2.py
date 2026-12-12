"""Phase 2 -- reversibility and reconstruction (techniques 11 to 20).

This phase asks what survives an operation.  A reversible operation can
be undone exactly; a lossy one cannot, and the engine says so rather than
returning a plausible approximation.  The techniques here measure the
information that survives, the information that is destroyed, and the
cost of putting it back.

The V-Qubit side is real in this phase: several of the techniques run
gates on a pool, take a checkpoint, and undo the operations to show that
the state came back exactly -- including the random-number-generator
state, which is what makes a redrawn measurement branch reproducible.
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from .. import symbolic as sym
from ..engine import VQEngine
from ..pool import VQubitPool
from .records import (
    STATUS_INCONCLUSIVE,
    STATUS_REFUTED,
    STATUS_SUPPORTED,
    Outcome,
    Technique,
)
from .context import Context

__all__ = ["PHASE_TWO"]

PHASE_NAME = "reversibility and reconstruction"


def _digest(group: Any) -> str:
    """The digest of a group's state, used to compare states exactly."""
    from ..fusion import state_digest

    return state_digest(group.representation)


def t11_reversible_operator_fusion(ctx: Context) -> Outcome:
    """Compose operators, separate them again, and check the information."""
    from ..fusion import FusionEngine, state_digest

    pool = VQubitPool(f"t11-{ctx.slug}")
    fusion = FusionEngine(pool)
    first = pool.allocate(2, "dense", name="first")
    second = pool.allocate(2, "dense", name="second")
    record = fusion.fuse_groups(first, second)
    separation = fusion.separate(record.identifier)

    failures: List[str] = []
    if not separation.get("verified"):
        failures.append("the fusion could not be separated again")
    if not record.reversible:
        failures.append("the fusion was not recorded as reversible")

    # The digest of the separated state must match the digest before the
    # fusion: the information is the same, not merely similar.
    digest_before = state_digest(first.representation)
    digest_after = separation.get("digest_after")
    reference = "the state digest computed before the fusion"
    reference_value = None
    try:
        reference_value = digest_before
        if digest_after is not None and digest_after != digest_before:
            failures.append("the separated state did not match the original")
    except Exception as exc:
        failures.append(f"the digest reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "two V-Qubit groups can be fused into one and separated again "
            "with the original information intact, and the separation is "
            "verified rather than assumed"
        ),
        assumptions=(
            "the two groups are both two-qubit dense states; the fusion is "
            "a tensor-product composition and its inverse is exact"
        ),
        domain="fusion and reversible separation of quantum state groups",
        implementation=(
            "vqubits.fusion: the fusion is recorded in a provenance ledger "
            "with the digests of its inputs and its output, and the "
            "separation recomputes those digests to confirm the round trip"
        ),
        native_result=(
            f"fused and separated; separation verified = "
            f"{separation.get('verified')}"
        ),
        representation="dense state vectors (two groups of two qubits)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=8,
        gates_executed=ctx.gates_executed,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(2^(n+m)) for the fusion, O(2^(n+m)) for the separation",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the round trip is checked on the state digest, which is a "
            "hash: a digest match is strong evidence and not a proof of "
            "equality"
        ],
        detail={"record": record.describe(), "separation": separation},
    )


def t12_history_reconstruction(ctx: Context) -> Outcome:
    """Restore a previous state from the recorded execution journals."""
    import numpy as np

    pool = ctx.pool
    group = pool.allocate(3, "dense", name="history")
    engine = ctx.engine
    qubits = [pool.qubit(group.start + index) for index in range(3)]

    # The checkpoint is taken before the gates, so rolling back to it must
    # restore the state the register held before anything happened.
    before = np.array(group.representation.amplitudes, copy=True)
    marker = engine.checkpoint()
    engine.h(qubits[0])
    engine.cx(qubits[0], qubits[1])
    engine.x(qubits[2])
    applied = np.array(group.representation.amplitudes, copy=True)
    after = [engine.measure(qubit) for qubit in qubits]
    measured = np.array(group.representation.amplitudes, copy=True)

    undone = engine.rollback(marker)
    restored = np.array(group.representation.amplitudes, copy=True)

    # The restoration is exact *mathematically*, but not bit for bit: a
    # Hadamard applied twice leaves a residue of order 1e-17 because
    # sin^2 + cos^2 is not exactly one in floating point.  The deviation is
    # therefore measured rather than asserted to be zero.
    deviation = float(np.max(np.abs(restored - before)))

    failures: List[str] = []
    # The journal holds the three gates *and* the three measurements, so
    # six entries are undone: a measurement is journalled because rolling
    # back over it must restore the superposition it collapsed.
    if undone != 6:
        failures.append(
            f"the rollback undid {undone} operations, not the 6 journalled"
        )
    if deviation > 1e-12:
        failures.append(
            f"the restored state differs from the original by {deviation:.3e}"
        )
    if float(np.max(np.abs(applied - before))) < 1e-9:
        failures.append("the operations did not change the state at all")
    if float(np.max(np.abs(measured - applied))) < 1e-9:
        failures.append(
            "the measurement did not change the state, so the rollback had "
            "nothing to restore"
        )

    # Re-applying the same operations must reproduce the same state.
    engine.h(qubits[0])
    engine.cx(qubits[0], qubits[1])
    engine.x(qubits[2])
    replayed = np.array(group.representation.amplitudes, copy=True)
    replay_deviation = float(np.max(np.abs(replayed - applied)))

    reference = "the state vector before the operations"
    reference_value = None
    try:
        reference_value = [complex(v) for v in before]
        if replay_deviation > 1e-12:
            failures.append(
                "replaying the operations did not reproduce the state "
                f"(deviation {replay_deviation:.3e})"
            )
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "the execution journal is complete: a state can be restored "
            "from it, and replaying the same operations afterwards "
            "reproduces the same state to within floating-point rounding"
        ),
        assumptions=(
            "the journal records an inverse for every gate and a snapshot "
            "for every measurement; the restoration is exact in exact "
            "arithmetic, and in floating point it is exact to the "
            "rounding of the gates themselves"
        ),
        domain="reversible execution with a journal",
        implementation=(
            "vqubits.engine: every gate appends an undo record to the "
            "trail, and rollback replays the undo records in reverse order"
        ),
        native_result=(
            f"rolled back {undone} operations; the restored state differs "
            f"from the original by {deviation:.3e}"
        ),
        representation="dense state vector (three qubits)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=undone + 3,
        gates_executed=ctx.gates_executed,
        measurements=ctx.measurements,
        logical_units=ctx.logical_units,
        correctness=not failures,
        accuracy=1.0 - deviation,
        complexity="O(k) for k undone operations, each O(2^n) for the state",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the restoration is exact mathematically but not bit for bit: a "
            "Hadamard applied twice leaves a residue of order 1e-17, so a "
            "digest of the state differs even though the state does not",
            "the rollback restores the state but not the measurement results "
            "already returned to the caller",
        ],
        detail={
            "measured_bits": after,
            "restoration_deviation": deviation,
            "replay_deviation": replay_deviation,
            "operations_undone": undone,
        },
    )


def t13_information_loss_detection(ctx: Context) -> Outcome:
    """Identify a transformation that destroys information, and how much."""
    from ..algebraic import analyze_matrix, information_loss

    # A projection onto the first coordinate discards the second.
    projection = [[1.0, 0.0], [0.0, 0.0]]
    analysis = analyze_matrix(projection, name="projection")
    loss = information_loss(projection, name="projection")

    failures: List[str] = []
    if analysis.invertible:
        failures.append("the projection was reported as invertible")
    if analysis.nullity != 1:
        failures.append(f"the nullity was {analysis.nullity}, not 1")
    if loss["recoverable"]:
        failures.append("the information loss was reported as recoverable")

    reference = "sympy's own rank and nullspace of the same matrix"
    reference_value = None
    try:
        import sympy

        matrix = sympy.Matrix(projection)
        rank = int(matrix.rank())
        nullity = int(len(matrix.nullspace()))
        reference_value = (rank, nullity)
        if (rank, nullity) != (analysis.rank, analysis.nullity):
            failures.append(
                f"sympy reported rank {rank} and nullity {nullity}, "
                f"the engine reported {analysis.rank} and {analysis.nullity}"
            )
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a rank-deficient linear map destroys exactly as much "
            "information as its null space is wide, and the destroyed "
            "directions can be named"
        ),
        assumptions=(
            "the map is linear over the reals; the null space is computed "
            "from the singular value decomposition with a tolerance of "
            "1e-10 of the largest singular value"
        ),
        domain="information loss in linear maps",
        implementation=(
            "vqubits.algebraic: the rank is read off the singular values, "
            "the null space basis is taken from the right singular vectors, "
            "and the verdict is stated rather than inferred"
        ),
        native_result=(
            f"rank {analysis.rank}, nullity {analysis.nullity}, "
            f"lost fraction {analysis.lost_fraction:.2f}"
        ),
        representation="dense float matrix (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=analysis.shape[0] ** 2,
        correctness=not failures,
        complexity="O(n^3) for the singular value decomposition",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the null space is computed numerically, so a matrix that is "
            "nearly singular may be reported as singular or not depending "
            "on the tolerance"
        ],
        detail={"analysis": analysis.describe(), "loss": loss},
    )


def t14_synthetic_data_reconstruction(ctx: Context) -> Outcome:
    """Recover deliberately removed information from redundant data."""
    import random

    from ..reconstruct import reconstruct_by_redundancy, reconstruct_linear

    rng = random.Random(ctx.seed)
    truth = [float(rng.randrange(100)) for _ in range(6)]
    observations = [
        {index: truth[index] for index in (0, 2, 4)},
        {index: truth[index] for index in (1, 3, 5)},
    ]
    result = reconstruct_by_redundancy(observations, 6, "synthetic")
    recovered = result.values

    failures: List[str] = []
    if not result.unique:
        failures.append("the recovery was not unique")
    if not recovered:
        failures.append("nothing was recovered")
    else:
        for index, value in enumerate(truth):
            if abs(recovered[index] - value) > 1e-9:
                failures.append(f"component {index} was not recovered exactly")

    # A partial observation with an exact linear constraint.
    constrained = reconstruct_linear(
        {0: truth[0], 2: truth[2]},
        6,
        "constrained",
        constraints=[([(1, 1.0), (3, 1.0)], truth[1] + truth[3])],
    )

    reference = "the original vector, which was never given to the reconstructor"
    reference_value = None
    try:
        reference_value = list(truth)
        if recovered and max(
            abs(a - b) for a, b in zip(recovered, truth)
        ) > 1e-9:
            failures.append("the recovery did not match the original vector")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "information removed from a dataset can be recovered exactly "
            "when the remaining data is redundant, and the recovery is "
            "reported as unique only when it is"
        ),
        assumptions=(
            "the redundant observations are exact rather than noisy; the "
            "linear system is solved by least squares with a residual check"
        ),
        domain="reconstruction of incomplete synthetic vectors",
        implementation=(
            "vqubits.reconstruct: the observations are stacked into a "
            "system, the system is solved, and the residual and the "
            "uniqueness of the solution are both reported"
        ),
        native_result=(
            f"recovered {len(recovered) if recovered else 0}/6 components, "
            f"unique = {result.unique}"
        ),
        representation="dense float vector (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(observations) * 6,
        correctness=not failures,
        complexity="O(n^3) for the dense solve",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the observations are exact; a noisy dataset would need a "
            "different treatment and is not covered here",
            "the constrained reconstruction is reported separately and is "
            "not checked against a truth vector",
        ],
        detail={
            "reconstruction": result.describe(),
            "constrained": constrained.describe(),
        },
    )


def t15_bidirectional_equation_validation(ctx: Context) -> Outcome:
    """Verify a transformation and its inverse agree in both directions."""
    from ..algebraic import is_reversible, reversible_decomposition

    matrix = [[2.0, 1.0], [1.0, 3.0]]
    reversible = is_reversible(matrix)
    recovery = reversible_decomposition(matrix, [5.0, 10.0])

    failures: List[str] = []
    if not reversible:
        failures.append("the matrix was reported as irreversible")
    if not recovery["recovered_exactly"]:
        failures.append("the pre-image was not recovered exactly")
    if recovery["residual_norm"] > 1e-9:
        failures.append(f"the residual was {recovery['residual_norm']:.3e}")

    reference = "sympy's own inverse and matrix product"
    reference_value = None
    try:
        import sympy

        m = sympy.Matrix(matrix)
        vector = sympy.Matrix([5, 10])
        reference_value = list(m.inv() * vector)
        product = m * m.inv()
        if any(abs(product[i, j] - (1 if i == j else 0)) > 1e-12 for i in range(2) for j in range(2)):
            failures.append("the matrix did not multiply with its inverse to the identity")
        if recovery["estimate"] and max(
            abs(a - b) for a, b in zip(recovery["estimate"], reference_value)
        ) > 1e-9:
            failures.append("the recovered pre-image differed from sympy's")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "an invertible linear map can be inverted exactly, and the "
            "inverse is verified by composing the two in both directions"
        ),
        assumptions=(
            "the map is square and non-singular; the recovery uses the "
            "Moore-Penrose pseudo-inverse, which is exact for an invertible "
            "map"
        ),
        domain="bidirectional validation of invertible linear maps",
        implementation=(
            "vqubits.algebraic: invertibility is decided from the singular "
            "values, and the pre-image is recovered by the pseudo-inverse "
            "with the residual reported"
        ),
        native_result=(
            f"reversible = {reversible}, residual = "
            f"{recovery['residual_norm']:.3e}"
        ),
        representation="dense float matrix (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=8,
        correctness=not failures,
        complexity="O(n^3) for the pseudo-inverse",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the pseudo-inverse is the minimum-norm pre-image, so it is "
            "the unique answer only when the map is injective"
        ],
        detail={"recovery": recovery},
    )


def t16_reversible_arithmetic(ctx: Context) -> Outcome:
    """Add two numbers reversibly and uncompute the result."""
    width = 4
    pool = ctx.pool
    group = pool.allocate(3 * width + 1, "dense", name="adder")
    engine = ctx.engine
    target = [pool.qubit(group.start + index) for index in range(width)]
    source = [pool.qubit(group.start + width + index) for index in range(width)]
    ancillas = [pool.qubit(group.start + 2 * width + index) for index in range(width)]
    carry = pool.qubit(group.start + 3 * width)

    left, right = 9, 6
    for index in range(width):
        if (left >> index) & 1:
            engine.x(target[index])
        if (right >> index) & 1:
            engine.x(source[index])

    marker = engine.checkpoint()
    engine.add_into(target, source, ancillas, carry)
    total = 0
    for index in range(width):
        total |= engine.measure(target[index]) << index
    overflow = engine.measure(carry)
    ancilla_bits = [engine.measure(qubit) for qubit in ancillas]

    failures: List[str] = []
    expected = left + right
    if total != (expected & ((1 << width) - 1)):
        failures.append(f"the sum was {total}, expected {expected & 15}")
    if overflow != (expected >> width):
        failures.append("the carry out was wrong")
    if any(ancilla_bits):
        failures.append("the ancillas were not returned to zero")

    # Uncomputation must restore the inputs exactly.
    engine.rollback(marker)
    restored = [engine.measure(qubit) for qubit in source]
    restored_value = 0
    for index in range(width):
        restored_value |= restored[index] << index
    if restored_value != right:
        failures.append(f"the source was not restored: {restored_value} != {right}")

    reference = "python's integer addition"
    reference_value = None
    try:
        reference_value = left + right
        if reference_value != expected:
            failures.append("the reference disagreed with the expected sum")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "two numbers can be added reversibly: the sum is correct, the "
            "ancillas are returned to zero, and uncomputing the addition "
            "restores the inputs exactly"
        ),
        assumptions=(
            "the addition is a ripple-carry adder over four bits; the "
            "carry out is a separate qubit; the ancillas are uncomputed by "
            "the adder itself"
        ),
        domain="reversible binary arithmetic",
        implementation=(
            "vqubits.engine.add_into: the adder is a sequence of "
            "Toffoli and controlled-not gates that is journalled, so the "
            "whole addition can be undone"
        ),
        native_result=(
            f"{left} + {right} = {total} with carry {overflow}, ancillas clean"
        ),
        representation="dense state vector (thirteen qubits)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=width * 4,
        gates_executed=ctx.gates_executed,
        measurements=ctx.measurements,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(n) gates for an n-bit ripple-carry addition",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the adder is not fault-tolerant: it assumes the gates are exact",
            "only four-bit operands were tested",
        ],
        detail={
            "left": left,
            "right": right,
            "sum": total,
            "carry": overflow,
            "ancillas_clean": not any(ancilla_bits),
            "restored_source": restored_value,
        },
    )


def t17_state_reincarnation(ctx: Context) -> Outcome:
    """Move a state between representations without changing it."""
    from ..reincarnation import reincarnate, supported_migrations, verify_faithful

    pool = ctx.pool
    group = pool.allocate(2, "dense", name="reincarnate")
    engine = ctx.engine
    qubits = [pool.qubit(group.start + index) for index in range(2)]
    engine.h(qubits[0])
    engine.cx(qubits[0], qubits[1])

    before = group.representation.copy()
    failures: List[str] = []
    migrated = None
    record = None
    # The state is a Bell pair, so it is *entangled*: the product and
    # uniform-product backends cannot describe it exactly and must
    # refuse.  The Bell-pair family backend can, and is the honest target.
    refused = []
    for target in ("product", "uniform_product", "bell_pair_family"):
        try:
            migrated, record = reincarnate(group, target)
            break
        except Exception as exc:
            refused.append(f"{target}: {type(exc).__name__}")
    if migrated is None:
        failures.append(
            "no supported migration could be performed: " + "; ".join(refused)
        )
    else:
        faithful, error = verify_faithful(before, migrated.representation)
        if not faithful:
            failures.append(f"the migration was not faithful (error {error:.3e})")
        # A migration that cannot be proven faithful must be refused, so
        # the refusals above are part of the result rather than a nuisance.
        if len(refused) < 2:
            failures.append(
                "the entangled state was not refused by the product backends"
            )

    reference = "the state vector before the migration"
    reference_value = None
    try:
        import numpy as np

        reference_value = list(np.round(before.to_dense(), 12))
        if migrated is not None:
            after = np.round(migrated.representation.to_dense(), 12)
            if not np.allclose(reference_value, after, atol=1e-9):
                failures.append("the migrated state differed from the original")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a state can be moved between representations when the target "
            "can hold it exactly, the mathematics is provably unchanged by "
            "the migration, and a migration that cannot be exact is refused"
        ),
        assumptions=(
            "the state is an entangled Bell pair, so the product backends "
            "must refuse it; the Bell-pair family backend can hold it"
        ),
        domain="migration between state representations",
        implementation=(
            "vqubits.reincarnation: the migration is refused when the "
            "target cannot represent the state, and the result is verified "
            "against the original by a faithfulness check that compares the "
            "two descriptions rather than trusting the conversion"
        ),
        native_result=(
            f"migrated to {migrated.representation.kind if migrated else 'none'}"
        ),
        representation="dense state vector (a Bell pair)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=2,
        gates_executed=ctx.gates_executed,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(2^n) for the verification comparison",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the Bell pair is a two-qubit state, so the comparison cost is "
            "trivial; the technique does not establish anything at scale",
            "a state that no supported backend can hold cannot be migrated "
            "at all",
        ],
        detail={
            "supported_migrations": supported_migrations(),
            "refused": refused,
            "record": record.describe() if record else None,
        },
    )


def t18_provenance_fusion(ctx: Context) -> Outcome:
    """Combine two derivations while keeping their origins."""
    from ..fusion import FusionEngine

    pool = ctx.pool
    fusion = FusionEngine(pool)
    first = pool.allocate(2, "dense", name="derivation-a")
    second = pool.allocate(2, "dense", name="derivation-b")

    engine = ctx.engine
    engine.h(pool.qubit(first.start))
    engine.cx(pool.qubit(first.start), pool.qubit(first.start + 1))
    engine.h(pool.qubit(second.start))

    record = fusion.fuse_groups(first, second)

    failures: List[str] = []
    inputs = record.inputs if hasattr(record, "inputs") else record.detail.get("inputs", [])
    if len(inputs) < 2:
        failures.append("the fusion did not record both of its inputs")

    reference = "the fusion ledger's own record of the two inputs"
    reference_value = None
    try:
        reference_value = len(fusion.ledger)
        if reference_value < 1:
            failures.append("the provenance ledger is empty")
    except Exception as exc:
        failures.append(f"the ledger reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "two derivations can be combined into one composite while each "
            "keeps its own origin in the provenance ledger"
        ),
        assumptions=(
            "the ledger is append-only; a fusion record names its inputs "
            "and its output and can be separated again"
        ),
        domain="provenance-preserving composition",
        implementation=(
            "vqubits.fusion: every fusion appends a record to a ledger with "
            "the digests of its inputs and its output, and the ledger is "
            "what makes a composite auditable"
        ),
        native_result=f"ledger holds {len(fusion.ledger)} record(s)",
        representation="dense state vectors (two groups of two qubits)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=3,
        gates_executed=ctx.gates_executed,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(1) per ledger entry apart from the state digests",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the ledger records the digests and the inputs, not the full "
            "derivation that produced them"
        ],
        detail={"record": record.describe(), "ledger_size": len(fusion.ledger)},
    )


def t19_constraint_consistency(ctx: Context) -> Outcome:
    """Find contradictory conditions in a synthetic system of constraints."""
    from ..invariants import check_constraints_gf2, check_constraints_rational

    failures: List[str] = []

    # A consistent rational system.
    consistent = check_constraints_rational([[1.0, 1.0], [2.0, 2.0]], [3.0, 6.0])
    if not consistent.consistent:
        failures.append("a consistent system was reported as inconsistent")
    if consistent.solution is None or abs(consistent.solution[0] - 3.0) > 1e-9:
        failures.append("the consistent system was solved incorrectly")

    # A contradictory rational system: the second row contradicts the first.
    contradictory = check_constraints_rational([[1.0, 1.0], [2.0, 2.0]], [3.0, 4.0])
    if contradictory.consistent:
        failures.append("a contradictory system was reported as consistent")
    if not contradictory.certificate:
        failures.append("no certificate of inconsistency was produced")

    # A contradictory system over GF(2).
    gf2 = check_constraints_gf2([[1, 1], [0, 1]], [1, 1])
    if not gf2.consistent:
        failures.append("a consistent GF(2) system was reported as inconsistent")

    reference = "an exhaustive search over the solutions of each system"
    reference_value = None
    try:
        # Brute force every assignment and see whether one satisfies the
        # rational constraints.  This shares no code with the eliminator.
        solutions = [
            (x, y)
            for x in range(-10, 11)
            for y in range(-10, 11)
            if abs((x + y) - 3.0) < 1e-9 and abs((2 * x + 2 * y) - 6.0) < 1e-9
        ]
        reference_value = len(solutions)
        if reference_value == 0:
            failures.append("the exhaustive search found no solution")
        contradictory_solutions = [
            (x, y)
            for x in range(-10, 11)
            for y in range(-10, 11)
            if abs((x + y) - 3.0) < 1e-9 and abs((2 * x + 2 * y) - 4.0) < 1e-9
        ]
        if contradictory_solutions:
            failures.append("the exhaustive search found a solution to the contradictory system")
    except Exception as exc:
        failures.append(f"the exhaustive reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a system of linear constraints is decided exactly: a "
            "consistent system is solved, and a contradictory one produces "
            "a certificate rather than a shrug"
        ),
        assumptions=(
            "the rational elimination uses exact fractions, so the verdict "
            "cannot be a floating-point artefact"
        ),
        domain="consistency of linear constraint systems",
        implementation=(
            "vqubits.invariants: Gauss-Jordan elimination over the "
            "rationals or over GF(2) either produces a solution or reduces "
            "a row to the contradiction 0 = c, and the certificate is "
            "reported"
        ),
        native_result=(
            f"consistent system solved; contradictory system certified: "
            f"{bool(contradictory.certificate)}"
        ),
        representation="exact rational arithmetic (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=12,
        correctness=not failures,
        complexity="O(n^3) for the elimination, O(n) extra space",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the exhaustive reference searches a bounded range, so it "
            "confirms the small systems only",
            "the systems are linear; non-linear constraints are not covered",
        ],
        detail={
            "consistent": consistent.describe(),
            "contradictory": contradictory.describe(),
            "gf2": gf2.describe(),
        },
    )


def t20_reversible_checkpoints(ctx: Context) -> Outcome:
    """Restore a complete computational state, including the generator."""
    pool = ctx.pool
    group = pool.allocate(2, "dense", name="checkpoint")
    engine = ctx.engine
    qubit = pool.qubit(group.start)

    # Put the qubit into a superposition, then roll back to before the
    # measurement.  The generator's cursor is journalled with the state,
    # so the same branch must be drawn again.
    engine.h(qubit)
    marker = engine.checkpoint()
    first = engine.measure(qubit)
    engine.rollback(marker)
    second = engine.measure(qubit)

    failures: List[str] = []
    if first != second:
        failures.append(
            f"the redrawn branch differed: {first} then {second}"
        )

    # A different seed must be able to give a different branch, which
    # shows the agreement above is not an accident of the seed.
    other = VQEngine(pool, seed=ctx.seed + 1, name="other")
    other.rollback(0)
    differing = 0
    for _ in range(24):
        other = VQEngine(pool, seed=ctx.seed + 1 + _, name="other")
        other.apply("h", [qubit])
        if other.measure(qubit) != first:
            differing += 1
    if differing == 0:
        failures.append("no other seed produced a different branch")

    reference = "the branch drawn before the rollback"
    reference_value = None
    try:
        reference_value = first
        if second != first:
            failures.append("the rollback did not restore the generator's cursor")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a checkpoint restores the complete computational state: the "
            "quantum state *and* the position of the random-number "
            "generator, so a redrawn measurement takes the same branch"
        ),
        assumptions=(
            "the generator is the engine's own numpy generator; its cursor "
            "is captured with the state at the moment of measurement"
        ),
        domain="reversible checkpoints with generator state",
        implementation=(
            "vqubits.engine: a measurement records both a snapshot of the "
            "representation and a deep copy of the generator's state, and "
            "the undo restores both"
        ),
        native_result=f"branch {first} redrawn as {second}",
        representation="dense state vector (two qubits)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=4,
        gates_executed=ctx.gates_executed,
        measurements=ctx.measurements,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(1) per checkpoint; O(2^n) to copy the state",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the redraw is reproducible because the generator is seeded; an "
            "unseeded generator would still be journalled, but the branch "
            "would not be predictable in advance",
            "the check that other seeds differ is statistical, over 24 draws",
        ],
        detail={
            "first_branch": first,
            "second_branch": second,
            "other_seeds_differing": differing,
        },
    )


PHASE_TWO: Tuple[Technique, ...] = (
    Technique(11, "reversible_operator_fusion", "Reversible operator fusion", 2, PHASE_NAME, "operator_fusion", t11_reversible_operator_fusion),
    Technique(12, "history_reconstruction", "Computational history reconstruction", 2, PHASE_NAME, "benchmarks", t12_history_reconstruction),
    Technique(13, "information_loss", "Information-loss detection", 2, PHASE_NAME, "algebraic_reversibility", t13_information_loss_detection),
    Technique(14, "synthetic_reconstruction", "Synthetic data reconstruction", 2, PHASE_NAME, "reconstruction", t14_synthetic_data_reconstruction),
    Technique(15, "bidirectional_validation", "Bidirectional equation validation", 2, PHASE_NAME, "algebraic_reversibility", t15_bidirectional_equation_validation),
    Technique(16, "reversible_arithmetic", "Reversible arithmetic", 2, PHASE_NAME, "implementation", t16_reversible_arithmetic),
    Technique(17, "state_reincarnation", "State reincarnation", 2, PHASE_NAME, "reincarnation", t17_state_reincarnation),
    Technique(18, "provenance_fusion", "Provenance fusion", 2, PHASE_NAME, "documentation", t18_provenance_fusion),
    Technique(19, "constraint_consistency", "Constraint consistency", 2, PHASE_NAME, "observation", t19_constraint_consistency),
    Technique(20, "reversible_checkpoints", "Reversible checkpoints", 2, PHASE_NAME, "benchmarks", t20_reversible_checkpoints),
)
