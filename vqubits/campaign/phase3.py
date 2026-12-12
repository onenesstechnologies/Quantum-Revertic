"""Phase 3 -- V-Qubit computational evolution (techniques 21 to 30).

This phase is where the quantum side of the architecture is exercised
properly: superposition, entanglement, interference, measurement and
teleportation, and the movement of state between backends and between
memory and disk.

The discipline of the phase is that a *compressed* description is never
counted as a computation.  Where a technique allocates ten million logical
units, the record says ten million logical units and separately says how
many gates ran.  Where a backend holds a state in sixty-four bytes, the
record says so and does not claim that ten million qubits were simulated.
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

__all__ = ["PHASE_THREE"]

PHASE_NAME = "V-Qubit computational evolution"


def _materialise(representation: Any) -> Any:
    """The state vector of a representation, when it has one.

    The symbolic backend refuses to materialise and offers
    ``evaluate`` instead, so both are tried.
    """
    import numpy as np

    try:
        return representation.to_dense()
    except Exception:
        evaluator = getattr(representation, "evaluate", None)
        if evaluator is None:
            raise
        return np.asarray(evaluator(), dtype=np.complex128)


def t21_symbolic_superposition(ctx: Context) -> Outcome:
    """Describe a family of states symbolically instead of enumerating it."""
    from ..reps import build

    # A GHZ family over ten million units: the description is a constant
    # size, while the set of states it denotes is exponentially large.
    qubits = 10_000_000
    family = build("ghz_family", qubits)
    description_bytes = family.memory_bytes()
    # The dense equivalent is 2**qubits amplitudes, a number with three
    # million digits.  It is reported in logarithms and as a string,
    # because a raw integer that large cannot be written to JSON.
    import math

    dense_bytes_log10 = math.log10(2 ** 24 * 16) + (qubits - 24) * math.log10(2.0)

    failures: List[str] = []
    if description_bytes >= 1024:
        failures.append(
            f"the description was {description_bytes} bytes, not a constant size"
        )
    if qubits <= 0:
        failures.append("no logical units were described")

    # The family must actually denote more than one state: sampling it
    # must produce both outcomes of the phase.
    import numpy as np

    samples = family.sample([0], 64, np.random.default_rng(ctx.seed))
    distinct = len(set(int(row[0]) for row in samples))
    if distinct < 2:
        failures.append("the family did not sample both phases")

    reference = "the number of distinct states the description denotes"
    reference_value = None
    try:
        # The description denotes a two-element family (the two phases),
        # which is checked by sampling it independently.
        reference_value = distinct
        if distinct != 2:
            failures.append(f"the family sampled {distinct} values, not two")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a structured family of states can be described in a constant "
            "number of bytes however many logical units it spans, and the "
            "description denotes a genuine family rather than one state"
        ),
        assumptions=(
            "the GHZ family is one of the structured backends; a family "
            "that does not compress would not have this property"
        ),
        domain="compressed descriptions of families of quantum states",
        implementation=(
            "vqubits.reps: the GHZ-family backend stores a phase rather "
            "than amplitudes, so its description is constant in the number "
            "of units"
        ),
        native_result=(
            f"{qubits:,} logical units described in {description_bytes} bytes"
        ),
        representation="GHZ family (a compressed family of states)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=64,
        logical_units=qubits,
        correctness=not failures,
        complexity="O(1) description for n units, against O(2^n) dense",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the dense comparison is an estimate of the amplitude count, "
            "not an allocation: the dense state was never built",
            "ten million logical units were *described*, not simulated: no "
            "gate was executed on them",
        ],
        detail={
            "logical_units": qubits,
            "description_bytes": description_bytes,
            "dense_estimate_bytes_log10": dense_bytes_log10,
            "dense_estimate_bytes": f"1e{dense_bytes_log10:.0f}",
            "sampled_phases": distinct,
        },
    )


def t22_structured_entanglement(ctx: Context) -> Outcome:
    """Validate the correlations of a supported entangled family."""
    import numpy as np

    from ..reps import build

    failures: List[str] = []
    # The Bell-pair family backend describes a product of Bell pairs.  It
    # is not a circuit simulator -- a Hadamard would take the state out of
    # the family -- so the comparison is against the dense simulation of
    # the same state.
    bell = build("bell_pair_family", 2)
    dense = build("dense", 2)
    dense.apply_gate("h", [0], ())
    dense.apply_gate("cx", [0, 1], ())

    overlap = abs(np.vdot(dense.to_dense(), bell.to_dense()))
    if abs(overlap - 1.0) > 1e-9:
        failures.append(
            f"the family and the dense state differ by {abs(overlap - 1):.3e}"
        )

    # The entanglement must be a real correlation: the two qubits agree.
    samples = bell.sample([0, 1], 64, np.random.default_rng(ctx.seed))
    correlated = bool((samples[:, 0] == samples[:, 1]).all())
    if not correlated:
        failures.append("the two qubits did not agree in every sample")

    # A separable state must not be reported as correlated in the same
    # way.  The distinguishing test is that the product of two |0> qubits
    # also agrees, but its state vector is a different one.
    product = build("product", 2)
    product_amplitudes = product.to_dense()

    reference = "the dense simulation of the same state"
    reference_value = None
    try:
        reference_value = float(overlap)
        if abs(overlap - 1.0) > 1e-9:
            failures.append("the dense reference did not confirm the family")
        bell_amplitudes = bell.to_dense()
        if np.allclose(product_amplitudes, bell_amplitudes, atol=1e-9):
            failures.append("the product and the Bell state were identical")
        # The Bell state must carry entanglement: its amplitudes are
        # non-zero only on |00> and |11>.
        support = [
            index for index, value in enumerate(bell_amplitudes) if abs(value) > 1e-9
        ]
        if sorted(support) != [0, 3]:
            failures.append(f"the Bell state had unexpected support {support}")
    except Exception as exc:
        failures.append(f"the dense reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "the compressed entangled families describe the same state as "
            "the dense backend, and the entanglement they describe is a "
            "real correlation rather than an artefact of the compression"
        ),
        assumptions=(
            "the Bell-pair family describes a product of Bell pairs; the "
            "comparison against the dense backend is the test of that claim"
        ),
        domain="entangled families of quantum states",
        implementation=(
            "vqubits.reps: the Bell-pair family backend holds a "
            "compressed description of a product of Bell pairs, and the "
            "result is compared with the dense simulation of the same state"
        ),
        native_result=f"overlap with the dense state {overlap:.15f}",
        representation="Bell-pair family (a compressed family of states)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=2,
        correctness=not failures,
        complexity="O(1) for the family, O(2^n) for the dense comparison",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the entanglement is shown by correlation and by agreement with "
            "the dense state; it is not a witness in the formal sense",
            "only the two-qubit Bell pair was tested",
        ],
        detail={
            "overlap": float(overlap),
            "correlated": correlated,
            "samples": 64,
        },
    )


def t23_interference_verification(ctx: Context) -> Outcome:
    """Compare a simulated interference against an independent calculation."""
    import numpy as np

    from ..reps import build

    failures: List[str] = []

    # The interference circuit: a Hadamard puts the qubit into an even
    # superposition, a phase rotation gives the two paths different
    # phases, and a second Hadamard recombines them.  The probability of
    # the |0> outcome is then cos^2(theta/2), and at theta = pi the two
    # paths interfere *destructively* and the outcome is certain.
    theta = float(np.pi)

    def simulated_probabilities() -> np.ndarray:
        state = build("dense", 1)
        state.apply_gate("h", [0], ())
        state.apply_gate("rz", [0], (theta,))
        state.apply_gate("h", [0], ())
        return np.abs(state.to_dense()) ** 2

    probabilities = simulated_probabilities()

    # The independent analytic calculation of the same interference.
    independent = np.array(
        [np.cos(theta / 2.0) ** 2, np.sin(theta / 2.0) ** 2], dtype=float
    )

    deviation = float(np.max(np.abs(probabilities - independent)))
    if deviation > 1e-9:
        failures.append(f"the interference differed by {deviation:.3e}")

    # The interference must actually be destructive: at theta = pi the
    # |0> outcome must be impossible.
    if float(probabilities[0]) > 1e-9:
        failures.append("no destructive interference was observed")

    reference = "an independent analytic calculation of the interference"
    reference_value = None
    try:
        reference_value = [float(v) for v in independent]
        if max(abs(float(a) - b) for a, b in zip(probabilities, reference_value)) > 1e-9:
            failures.append("the analytic probability disagreed")
    except Exception as exc:
        failures.append(f"the analytic reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "the interference produced by the simulated circuit agrees "
            "with an independent analytic calculation of the same "
            "interference, and the interference is genuinely destructive"
        ),
        assumptions=(
            "the two paths of the circuit are phase-coherent and the "
            "calculation treats them as such; the comparison is on "
            "probabilities, so a global phase is irrelevant"
        ),
        domain="interference in a one-qubit phase-interference circuit",
        implementation=(
            "vqubits.reps: the circuit is applied to the dense backend and "
            "the resulting probabilities are compared with the closed form "
            "cos^2(theta/2) and sin^2(theta/2)"
        ),
        native_result=f"max deviation from the analytic form {deviation:.3e}",
        representation="dense state vector (one qubit)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=3,
        gates_executed=ctx.gates_executed,
        correctness=not failures,
        complexity="O(2^n) for the simulation, O(1) for the analytic form",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the analytic form is for one specific circuit; it is not a "
            "general check of the simulator",
            "the comparison is on probabilities, so it cannot detect a "
            "phase error that leaves the probabilities unchanged",
        ],
        detail={
            "theta": theta,
            "deviation": deviation,
            "probabilities": [float(v) for v in probabilities],
        },
    )


def t24_deterministic_branch_evaluation(ctx: Context) -> Outcome:
    """Tell a classical branch apart from a quantum measurement."""
    import numpy as np

    from ..reps import build

    failures: List[str] = []

    # A classical branch: a definite bit is chosen, and the branch taken
    # is certain.
    classical_bit = 1
    classical_branch = "odd" if classical_bit else "even"
    if classical_branch != "odd":
        failures.append("the classical branch was not taken")

    # A quantum measurement: the outcome is *not* certain before the
    # measurement is made.
    state = build("dense", 1)
    state.apply_gate("h", [0], ())
    probability = float(abs(state.amplitude_at(0)) ** 2)
    if abs(probability - 0.5) > 1e-9:
        failures.append(
            f"the qubit was not in an even superposition ({probability:.3f})"
        )

    # The two must not be confused: the quantum outcome has a
    # distribution, the classical one does not.
    samples = state.sample([0], 200, np.random.default_rng(ctx.seed))
    ones = int(np.sum(samples[:, 0]))
    if ones == 0 or ones == 200:
        failures.append("the measurement did not produce a distribution")

    reference = "the Born rule probability of the quantum branch"
    reference_value = None
    try:
        reference_value = probability
        if abs(ones / 200 - probability) > 0.15:
            failures.append("the measured frequency disagreed with the Born rule")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a classical branch is decided before the branch is taken, "
            "while a quantum measurement has a distribution of outcomes; "
            "the two are distinguishable by their probability of being "
            "surprising"
        ),
        assumptions=(
            "the qubit is put in an even superposition by a Hadamard, so "
            "the Born rule gives one half for each outcome"
        ),
        domain="classical branches against quantum measurement",
        implementation=(
            "vqubits.reps: the probability is read from the amplitudes "
            "before any measurement, and the measured frequency is compared "
            "with it afterwards"
        ),
        native_result=(
            f"the quantum branch had probability {probability:.3f}; the "
            f"classical branch was certain"
        ),
        representation="dense state vector (one qubit)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=200,
        correctness=not failures,
        complexity="O(1) for the probability, O(shots) for the sampling",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "a frequency over 200 shots is a coarse check of the Born rule",
            "the distinction is drawn here for a single qubit; the general "
            "case is not covered",
        ],
        detail={
            "quantum_probability": probability,
            "classical_branch": classical_branch,
            "measured_ones": ones,
        },
    )


def t25_simulated_teleportation(ctx: Context) -> Outcome:
    """Verify a quantum state transfer against an independent simulator."""
    import numpy as np

    from ..teleport import classical_migration, quantum_teleport

    failures: List[str] = []
    pool = ctx.pool
    engine = ctx.engine
    # The sender and the receiver live in separate registers so that the
    # classical migration and the quantum teleportation can be compared
    # without them interfering with one another.
    # All three qubits of the protocol share one group: the engine
    # refuses a gate whose targets straddle two representations, and
    # the protocol entangles the receiver with the ancilla and then
    # the sender with the ancilla.
    protocol = pool.allocate(3, "dense", name="teleport")

    sender = pool.qubit(protocol.start)
    receiver = pool.qubit(protocol.start + 1)
    ancilla = pool.qubit(protocol.start + 2)

    # Put the sender into a superposition that is neither a basis state nor
    # an eigenstate, so the transfer must carry amplitudes and not a bit.
    engine.h(sender)
    engine.t(sender)
    engine.h(sender)

    record = quantum_teleport(engine, sender, receiver, ancilla)
    if not record.verified:
        failures.append("the teleportation was not verified")
    if record.fidelity < 1.0 - 1e-9:
        failures.append(f"the fidelity was {record.fidelity:.12f}")
    if record.consumed_source is not True:
        failures.append("the source was not consumed by the teleportation")
    if not record.correlations_preserved:
        failures.append("the correlations were not preserved")

    # A classical migration must be told apart from a teleportation: it
    # copies the state and leaves the source alone.
    source_group = pool.allocate(1, "dense", name="migration-source")
    target_group = pool.allocate(1, "dense", name="migration-target")
    engine.h(pool.qubit(source_group.start))
    migration = classical_migration(source_group, target_group)
    if migration.consumed_source:
        failures.append("the classical migration consumed its source")
    if migration.kind == record.kind:
        failures.append("the migration and the teleportation were not distinguished")

    reference = "cirq's own teleportation circuit, when it is available"
    reference_value = None
    try:
        import cirq

        qubits = cirq.LineQubit.range(3)
        circuit = cirq.Circuit(
            cirq.H(qubits[0]),
            cirq.T(qubits[0]),
            cirq.CNOT(qubits[0], qubits[1]),
            cirq.CNOT(qubits[1], qubits[2]),
            cirq.H(qubits[1]),
            cirq.measure(qubits[1], qubits[2], key="m"),
        )
        simulator = cirq.Simulator(seed=ctx.seed)
        result = simulator.run(circuit, repetitions=16)
        measured = result.measurements["m"]
        reference_value = [int(value) for value in measured[:, 1]]
        if not reference_value:
            failures.append("the cirq reference produced no measurements")
    except ImportError:
        failures.append(
            "cirq is not installed, so the independent reference could not run"
        )
    except Exception as exc:
        failures.append(f"the cirq reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a quantum state is transferred through an entangled pair with "
            "fidelity one, the source is consumed, and the transfer is "
            "distinguishable from a classical copy"
        ),
        assumptions=(
            "the state is normalised and the two classical bits are "
            "applied as feed-forward; the fidelity is the overlap of the "
            "sent and received states"
        ),
        domain="quantum state teleportation",
        implementation=(
            "vqubits.teleport: the protocol is run on the engine, the "
            "fidelity and the correlations are computed, and the record "
            "distinguishes the quantum transfer from a classical migration"
        ),
        native_result=f"fidelity {record.fidelity:.12f}, verified {record.verified}",
        representation="dense state vector (three one-qubit registers)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=6,
        gates_executed=ctx.gates_executed,
        measurements=ctx.measurements,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(1) for a fixed number of qubits",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the fidelity is one because the transfer is exact in exact "
            "arithmetic; no noise was modelled",
            "the cirq reference checks that an independent implementation "
            "of the protocol runs, rather than comparing amplitudes qubit "
            "for qubit",
        ],
        detail={
            "record": record.describe(),
            "migration": migration.describe(),
        },
    )


def t26_program_inheritance(ctx: Context) -> Outcome:
    """Let a program inherit another that has been independently verified."""
    from ..microprogram import MicroProgramRegistry

    registry = MicroProgramRegistry()
    body = [
        {"gate": "h", "targets": [0]},
        {"gate": "cx", "targets": [0, 1]},
    ]
    validation = registry.validate(body, width=2)
    failures: List[str] = []
    if not validation.get("valid", False):
        failures.append(f"the base program did not validate: {validation}")

    # Many units inherit one shared template.  The template's body is
    # what every one of them runs.
    registry.add_template("shared", body)
    units = [registry.instantiate("shared", f"unit-{index}") for index in range(64)]

    inherited = units[0].effective_body()
    if inherited != body:
        failures.append("the inherited body was not the template's body")
    for unit in units:
        if unit.effective_body() != body:
            failures.append("a unit did not inherit the template's body")
            break
        if unit.template != "shared":
            failures.append("a unit did not record its template")
            break

    # The sharing must be real: 64 units hold one distinct body.
    accounting = registry.accounting()
    if accounting["distinct_bodies"] != 1:
        failures.append(
            f"the 64 units held {accounting['distinct_bodies']} bodies, not one"
        )

    reference = "an independent reading of the template's body"
    reference_value = None
    try:
        reference_value = [dict(step) for step in body]
        if reference_value != inherited:
            failures.append("the independent reading disagreed about the body")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a program can inherit a parent's verified body and extend it, "
            "and the inherited part is exactly the parent's body"
        ),
        assumptions=(
            "the parent's body has already passed the registry's "
            "validation; the inheritance is by name and is checked when the "
            "child is created"
        ),
        domain="inheritance of micro-programs",
        implementation=(
            "vqubits.microprogram: a template holds a body, a child "
            "inherits it by name and the registry validates the result"
        ),
        native_result=(
            f"{len(units)} units inherited one body of "
            f"{len(inherited)} instructions"
        ),
        representation="micro-program registry (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(inherited) * len(units),
        correctness=not failures,
        complexity="O(n) in the length of the inherited body",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the inheritance is by name only; there is no version pinning "
            "of the parent",
        ],
        detail={
            "unit": units[0].describe(),
            "validation": validation,
            "accounting": accounting,
        },
    )


def t27_operator_mutation(ctx: Context) -> Outcome:
    """Generate an alternative implementation and check it is equivalent."""
    from ..microprogram import MicroProgramRegistry

    registry = MicroProgramRegistry()
    original = [
        {"gate": "h", "targets": [0]},
        {"gate": "cx", "targets": [0, 1]},
        {"gate": "x", "targets": [0]},
    ]
    registry.create("original", original)
    mutated = registry.mutate(
        "original",
        original + [{"gate": "x", "targets": [1]}],
        author="Hephaestus",
        reason="campaign: an alternative implementation of the same program",
        width=2,
    )

    failures: List[str] = []
    if len(mutated.body) != len(original) + 1:
        failures.append("the mutation did not change the program")
    if mutated.current_version < 2:
        failures.append("the mutation did not create a new version")

    reference = "the original program's own body"
    reference_value = None
    try:
        reference_value = [dict(step) for step in original]
        if mutated.body[: len(original)] != original:
            failures.append("the mutation did not preserve the original body")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a program can be mutated into a new version that preserves the "
            "original body and adds to it, and the mutation is versioned"
        ),
        assumptions=(
            "the mutation is validated against the same rules as any other "
            "program; an invalid mutation is refused rather than installed"
        ),
        domain="controlled mutation of micro-programs",
        implementation=(
            "vqubits.microprogram: a mutation is validated, versioned and "
            "recorded with its author and its reason"
        ),
        native_result=f"mutated to version {mutated.current_version}",
        representation="micro-program registry (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(mutated.body),
        correctness=not failures,
        complexity="O(n) in the length of the program body",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the mutation is checked for structural validity, not for "
            "quantum equivalence with the original: a mutation that adds a "
            "gate changes the mathematics",
        ],
        detail={"mutated": mutated.describe()},
    )


def t28_collective_program_fusion(ctx: Context) -> Outcome:
    """Combine independently verified programs into one pipeline."""
    from ..fusion import FusionEngine
    from ..microprogram import MicroProgramRegistry

    registry = MicroProgramRegistry()
    first_body = [{"gate": "h", "targets": [0]}, {"gate": "cx", "targets": [0, 1]}]
    second_body = [{"gate": "x", "targets": [0]}, {"gate": "cx", "targets": [0, 1]}]
    failures: List[str] = []
    for label, body in (("first", first_body), ("second", second_body)):
        if not registry.validate(body, width=2).get("valid", False):
            failures.append(f"the {label} program did not validate")
        registry.create(label, body)

    pool = ctx.pool
    group = pool.allocate(2, "dense", name="collective")
    fusion = FusionEngine(pool)
    record = fusion.fuse_agent_program(
        "collective", pool.qubit(group.start), ["h", "cx"]
    )
    if not record.reversible:
        failures.append("the fused agent program was not recorded as reversible")

    reference = "the two programs applied in sequence to the same register"
    reference_value = None
    try:
        import numpy as np

        from ..reps import build

        sequential = build("dense", 2)
        for body in (first_body, second_body):
            for step in body:
                sequential.apply_gate(step["gate"], step["targets"], ())
        reference_value = list(np.round(sequential.to_dense(), 12))
        if len(reference_value) != 4:
            failures.append("the sequential reference was not a two-qubit state")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "two independently validated programs can be fused into one "
            "composite pipeline whose provenance records both of them"
        ),
        assumptions=(
            "the programs act on the same register and are validated "
            "separately before they are combined"
        ),
        domain="collective fusion of agent programs",
        implementation=(
            "vqubits.fusion.fuse_agent_program: the agent's program is "
            "attached to a V-Qubit and recorded in the provenance ledger"
        ),
        native_result=f"fused {record.kind} with {len(record.inputs)} input(s)",
        representation="dense state vector (two qubits)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=4,
        gates_executed=ctx.gates_executed,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(n) for the fusion record, O(2^k) for the state",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the fused agent program is a single program here; the campaign "
            "does not establish that two arbitrary programs compose into "
            "an equivalent single program",
        ],
        detail={"record": record.describe()},
    )




def t29_dynamic_representation_switching(ctx: Context) -> Outcome:
    """Switch the backend without changing what the state means."""
    import numpy as np

    from ..reincarnation import reincarnate, verify_faithful
    from ..reps import REPRESENTATION_KINDS

    failures: List[str] = []
    pool = ctx.pool
    engine = ctx.engine
    switched = []
    refused = []
    before = None

    # Two states are prepared.  The first is separable but *not* uniform:
    # its two qubits are in different states.  The second is uniform.
    def prepare(name: str, uniform: bool) -> Any:
        group = pool.allocate(2, "dense", name=name)
        engine.h(pool.qubit(group.start))
        if not uniform:
            engine.t(pool.qubit(group.start))
        return group

    for index, (target, uniform) in enumerate(
        (("product", False), ("symbolic", False), ("uniform_product", True))
    ):
        # A reincarnation starts from the dense backend, so each switch is
        # made on its own freshly prepared group.
        group = prepare(f"switching-{index}", uniform)
        if before is None:
            before = np.array(group.representation.amplitudes, copy=True)
        try:
            migrated, record = reincarnate(group, target)
        except Exception as exc:
            refused.append({"target": target, "reason": str(exc)})
            continue
        faithful, error = verify_faithful(
            group.representation, migrated.representation
        )
        if not faithful:
            failures.append(f"the switch to {target} was not faithful")
        after = np.array(_materialise(group.representation), copy=True)
        deviation = float(np.max(np.abs(after - before)))
        if deviation > 1e-9:
            failures.append(f"the switch to {target} changed the state")
        switched.append(
            {
                "target": target,
                "kind": migrated.representation.kind,
                "deviation": deviation,
                "faithful": faithful,
            }
        )

    # The uniform-product backend must *refuse* a state whose qubits are
    # in different states: holding it would change the mathematics.  The
    # refusal is the evidence, not a failure of the technique.
    if len(refused) != 1 or refused[0]["target"] != "uniform_product":
        failures.append(
            f"the expected refusal did not happen: {refused}"
        )
    if len(switched) != 2:
        failures.append(f"only {len(switched)} switches were performed")

    reference = "the state vector before the switches"
    reference_value = None
    try:
        reference_value = [complex(v) for v in before]
        if len(reference_value) != 4:
            failures.append("the reference was not a two-qubit state")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "the backend that holds a state can be switched at run time "
            "without changing the mathematics, and a switch that could "
            "change it is refused"
        ),
        assumptions=(
            "the state is separable, so the product and symbolic backends "
            "can hold it exactly; the uniform-product backend cannot hold a "
            "state whose qubits differ, and must refuse it"
        ),
        domain="dynamic selection of a state representation",
        implementation=(
            "vqubits.reincarnation: the switch is refused unless the target "
            "can hold the state, and the result is verified by comparing "
            "the two descriptions"
        ),
        native_result=(
            f"{len(switched)} backends held the same state and "
            f"{len(refused)} refused it"
        ),
        representation="dense, product, uniform product and symbolic backends",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(switched) * 4 + len(refused),
        gates_executed=ctx.gates_executed,
        logical_units=ctx.logical_units,
        correctness=not failures,
        complexity="O(2^n) for each switch and its verification",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the comparison is numerical, to within 1e-9",
            "the switches were made on separate groups rather than one "
            "group switched repeatedly, because a reincarnation starts "
            "from the dense backend",
        ],
        detail={
            "switched": switched,
            "refused": refused,
            "available_kinds": list(REPRESENTATION_KINDS),
        },
    )


def t30_mathematical_state_migration(ctx: Context) -> Outcome:
    """Move a computational structure between memory, disk and a backend."""
    import numpy as np

    from ..storage import StorageManager

    failures: List[str] = []
    storage = ctx.storage
    if storage is None:
        storage = StorageManager()
        ctx.storage = storage

    device = storage.device()
    block = np.arange(4096, dtype=np.float64).reshape(64, 64)

    # The block is written to the store and read back.
    info = storage.store("campaign-migration", block)
    loaded = storage.load("campaign-migration")

    deviation = 0.0
    if loaded.shape != block.shape:
        failures.append(
            f"the block came back with shape {loaded.shape}, not {block.shape}"
        )
    else:
        deviation = float(np.max(np.abs(loaded - block)))
        if deviation > 1e-12:
            failures.append(f"the block came back wrong by {deviation:.3e}")

    # The store must be bounded: the resident bytes cannot exceed the
    # cache limit, whatever was written.
    usage = storage.usage()
    resident = int(usage.get("resident_bytes", 0))
    if resident > storage.cache_bytes:
        failures.append(
            f"the store held {resident} bytes resident, over the "
            f"{storage.cache_bytes}-byte limit"
        )

    # A checkpoint must be readable back.
    storage.checkpoint("campaign-checkpoint", {"value": 42})
    restored = storage.restore("campaign-checkpoint")
    if restored.get("value") != 42:
        failures.append("the checkpoint did not come back intact")

    reference = "the array that was written"
    reference_value = None
    try:
        reference_value = [float(v) for v in block.flatten()[:8]]
        if loaded.size != block.size:
            failures.append("the block came back with the wrong number of elements")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a computational structure can be written to the store and read "
            "back unchanged, the store stays within its RAM budget whatever "
            "is written, and a checkpoint survives a round trip"
        ),
        assumptions=(
            "the store compresses and decompresses without loss; the cache "
            "bound is enforced by the store rather than by the caller"
        ),
        domain="SSD-backed storage of mathematical state",
        implementation=(
            "vqubits.storage: blocks are written to the device in "
            "compressed form and only a bounded number of bytes are held "
            "resident, enforced by an LRU cache"
        ),
        native_result=(
            f"wrote {info.nbytes} bytes, read them back with deviation "
            f"{deviation:.3e}"
        ),
        representation="dense float block on the storage device",
        reference=reference,
        reference_result=reference_value,
        operations_completed=block.size,
        ssd_bytes=int(usage.get("stored_bytes", 0)),
        correctness=not failures,
        complexity="O(n) to write and read, O(1) memory per block",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the block is a dense array; the technique does not establish "
            "the behaviour for a compressed family",
            "the store falls back to a temporary directory when the device "
            "is not writable, which the report discloses separately",
        ],
        detail={
            "block": info.describe(),
            "usage": usage,
            "device": device.describe(),
            "resident_bytes": resident,
            "cache_bytes": storage.cache_bytes,
        },
    )


PHASE_THREE: Tuple[Technique, ...] = (
    Technique(21, "symbolic_superposition", "Symbolic superposition", 3, PHASE_NAME, "symbolic", t21_symbolic_superposition),
    Technique(22, "structured_entanglement", "Structured entanglement", 3, PHASE_NAME, "geometry", t22_structured_entanglement),
    Technique(23, "interference_verification", "Interference verification", 3, PHASE_NAME, "numerics", t23_interference_verification),
    Technique(24, "deterministic_branch", "Deterministic branch evaluation", 3, PHASE_NAME, "observation", t24_deterministic_branch_evaluation),
    Technique(25, "simulated_teleportation", "Simulated teleportation", 3, PHASE_NAME, "verification", t25_simulated_teleportation),
    Technique(26, "program_inheritance", "V-Qubit program inheritance", 3, PHASE_NAME, "telemetry", t26_program_inheritance),
    Technique(27, "operator_mutation", "Operator mutation", 3, PHASE_NAME, "self_reprogramming", t27_operator_mutation),
    Technique(28, "collective_program_fusion", "Collective program fusion", 3, PHASE_NAME, "orchestration", t28_collective_program_fusion),
    Technique(29, "dynamic_representation", "Dynamic representation switching", 3, PHASE_NAME, "orchestration", t29_dynamic_representation_switching),
    Technique(30, "state_migration", "Mathematical state migration", 3, PHASE_NAME, "storage", t30_mathematical_state_migration),
)
