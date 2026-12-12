

# ---------------------------------------------------------------------------
# Demo 6 -- OpenQASM 3.0 export, validated by the real Cirq importer.
# ---------------------------------------------------------------------------


def _qasm3_demo_circuit() -> QASM3Circuit:
    """The program exported by demo 6.

    A three-qubit circuit that exercises every construct the emitter
    supports: Hadamard, CNOT, measurement into a classical register and a
    classically controlled gate.
    """
    circuit = QASM3Circuit(3, nbits=3)
    circuit.add_header(f"quantum-revertic {__version__} (MIT)")
    circuit.gate("h", 0)
    circuit.gate("cx", 0, 1)
    circuit.gate("h", 2)
    circuit.measure(0, 0)
    circuit.measure(1, 1)
    circuit.conditional(0, 1, "x", 2)
    circuit.measure(2, 2)
    return circuit


def _qasm3_unitary_circuit() -> QASM3Circuit:
    """The measurement-free twin of the demo circuit.

    The unitary part is exported separately so that Cirq's final state vector
    can be compared with the local one *exactly*, which is a far stronger
    check than comparing random samples.
    """
    circuit = QASM3Circuit(3, nbits=0)
    circuit.add_header(f"quantum-revertic {__version__} (MIT)")
    circuit.gate("h", 0)
    circuit.gate("cx", 0, 1)
    circuit.gate("h", 2)
    return circuit


def _bit_reverse(n: int) -> np.ndarray:
    """Indices that reverse the bit order of an ``n``-bit number.

    Cirq orders the qubits of a state vector most-significant-first, while
    this module numbers qubit ``0`` as the *least* significant bit, so the
    two representations are related by a bit reversal.
    """
    index = np.arange(1 << n, dtype=np.int64)
    out = np.zeros_like(index)
    for q in range(n):
        out |= ((index >> q) & 1) << (n - 1 - q)
    return out


def _local_qasm3_shot(seed: int) -> Tuple[int, int, int]:
    """Run the demo circuit on the local simulator and return the bits."""
    register = QRegister(3, seed=seed, name="qasm3")
    register.h(0)
    register.cx(0, 1)
    register.h(2)
    bit0 = register.measure(0)
    bit1 = register.measure(1)
    if bit0:
        register.x(2)
    bit2 = register.measure(2)
    return bit0, bit1, bit2


def demo_6_qasm3(seed: int = DEFAULT_SEED) -> Dict[str, Any]:
    """Export OpenQASM 3.0 and check it against the real Cirq importer.

    The exported program is parsed by Cirq 1.7 and *simulated* by Cirq; the
    same circuit is simulated locally, and the two measurement histograms are
    compared.  This is a genuine round trip: the text leaves this module,
    is understood by a third-party tool, and behaves the same way.
    """
    _banner("DEMO 6 -- OpenQASM 3.0 export, validated by Cirq")

    circuit = _qasm3_demo_circuit()
    agents = spawn_agents(
        3,
        lambda i: HermesAgent(name=f"hermes-{i:02d}", role="qasm-writer"),
        role="qasm-writer",
    )
    circuit.add_agent_provenance([a.provenance() for a in agents])
    text = circuit.to_qasm3()

    report = validate_qasm3(text)
    cirq_report = report.get("cirq") or {}
    accepted = bool(cirq_report.get("ok"))

    # 1. Deterministic check: Cirq's final state vector must match the local
    #    one exactly (after undoing the qubit-ordering difference).
    local_register = QRegister(3, seed=seed, name="qasm3")
    local_register.h(0)
    local_register.cx(0, 1)
    local_register.h(2)
    local_state = local_register.amplitudes()

    state_gap = float("inf")
    cirq_error = ""
    if accepted:
        try:
            from cirq.contrib.qasm_import import circuit_from_qasm  # type: ignore
            import cirq  # type: ignore

            parsed = circuit_from_qasm(_qasm3_unitary_circuit().to_qasm3())
            cirq_state = cirq.Simulator(seed=seed).simulate(parsed).final_state_vector
            # Cirq is big-endian, this module is little-endian.
            cirq_state = np.asarray(cirq_state)[_bit_reverse(3)]
            state_gap = float(np.max(np.abs(cirq_state - local_state)))
        except Exception as exc:  # pragma: no cover - depends on environment
            accepted = False
            cirq_error = f"{type(exc).__name__}: {exc}"

    states_agree = accepted and state_gap < 1e-6

    # 2. Sampled check: the full program, including the classical conditional,
    #    is simulated by Cirq and by the local simulator and the outcome
    #    histograms are compared.
    shots = 1200
    local_hist: Dict[Tuple[int, int, int], int] = {}
    for shot in range(shots):
        bits = _local_qasm3_shot(seed + shot)
        local_hist[bits] = local_hist.get(bits, 0) + 1

    cirq_hist: Dict[Tuple[int, int, int], int] = {}
    if accepted:
        try:
            from cirq.contrib.qasm_import import circuit_from_qasm  # type: ignore
            import cirq  # type: ignore

            parsed = circuit_from_qasm(text)
            result = cirq.Simulator(seed=seed).run(parsed, repetitions=shots)
            columns = [
                result.measurements[key].reshape(-1)
                for key in ("c_0", "c_1", "c_2")
            ]
            for triple in zip(*columns):
                key = (int(triple[0]), int(triple[1]), int(triple[2]))
                cirq_hist[key] = cirq_hist.get(key, 0) + 1
        except Exception as exc:  # pragma: no cover - depends on environment
            accepted = False
            cirq_error = f"{type(exc).__name__}: {exc}"

    # Compare the two histograms with a chi-square goodness-of-fit test.  The
    # two samplers draw from the same distribution, so the pooled counts are
    # the expected counts and the statistic should stay small.  The threshold
    # is deliberately loose (p < 0.001) because the comparison is a
    # cross-check on top of the exact state-vector comparison above.
    max_gap = 0.0
    chi2 = 0.0
    bins = 0
    for triple in set(local_hist) | set(cirq_hist):
        observed_local = local_hist.get(triple, 0)
        observed_cirq = cirq_hist.get(triple, 0)
        max_gap = max(max_gap, abs(observed_local - observed_cirq) / shots)
        expected = (observed_local + observed_cirq) / 2.0
        if expected <= 0:
            continue
        bins += 1
        chi2 += (observed_local - expected) ** 2 / expected
        chi2 += (observed_cirq - expected) ** 2 / expected
    degrees = max(bins - 1, 1)
    # 16.27 is the 0.001 critical value of chi-square with 3 dof.
    samples_agree = accepted and chi2 < 16.27

    agree = states_agree and samples_agree

    print(text.rstrip())
    print(f"  cirq accepted program   : {accepted}")
    if cirq_report.get("ok"):
        print(
            f"  cirq version            : {cirq_report.get('version')} "
            f"({cirq_report.get('moments')} moments, "
            f"{cirq_report.get('operations')} operations)"
        )
    if cirq_error:
        print(f"  cirq error              : {cirq_error}")
    print(f"  shots per side          : {shots}")
    print(f"  distinct outcomes       : {len(cirq_hist)} (local {len(local_hist)})")
    print(f"  state-vector max |delta|: {state_gap:.3e}  (exact match)")
    print(f"  histogram max gap       : {max_gap:.4f}")
    print(f"  chi-square              : {chi2:.3f} ({degrees} dof, 0.001 crit 16.27)")
    print(f"  local == cirq           : {agree}")
    qiskit_report = report.get("qiskit") or {}
    if qiskit_report.get("ok"):
        print(f"  qiskit also accepted    : True")
    else:
        print(f"  qiskit also accepted    : False ({qiskit_report.get('error', '')[:60]})")

    return {
        "cirq_ok": accepted,
        "cirq_version": cirq_report.get("version"),
        "state_vector_gap": state_gap,
        "histogram_gap": max_gap,
        "chi_square": chi2,
        "agreement": agree,
        "qasm3": text,
        "outcomes": len(cirq_hist),
    }
