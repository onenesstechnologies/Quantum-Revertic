

# ---------------------------------------------------------------------------
# Self-check suite.  Run with ``python quantum_revertic.py --self-test``.
# ---------------------------------------------------------------------------


def _reference_apply(n: int, qubits: Sequence[int], matrix: np.ndarray,
                     state: np.ndarray) -> np.ndarray:
    """Apply a gate by brute force, independently of the fast path."""
    out = np.zeros_like(state)
    k = len(qubits)
    for index in range(1 << n):
        bits = [(index >> q) & 1 for q in qubits]
        j = 0
        for bit in bits:
            j = (j << 1) | bit
        for nb in range(1 << k):
            new_bits = [(nb >> (k - 1 - t)) & 1 for t in range(k)]
            target = index
            for q, bit in zip(qubits, new_bits):
                target = (target & ~(1 << q)) | (bit << q)
            out[target] += matrix[j, nb] * state[index]
    return out


def self_test() -> Dict[str, Any]:
    """Check the module's core invariants and return a report."""
    checks: List[Tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, bool(ok), detail))

    rng = np.random.default_rng(12345)

    # 1. The fast gate path agrees with the brute-force reference.
    gate_ok = True
    for _ in range(60):
        n = 4
        qubits = sorted(rng.choice(n, int(rng.integers(1, 4)), replace=False).tolist())
        if len(qubits) == 1:
            matrix = SINGLE_QUBIT["h"]
        elif len(qubits) == 2:
            matrix = TWO_QUBIT["cx"]
        else:
            matrix = ccx_matrix()
        state = rng.normal(size=1 << n) + 1j * rng.normal(size=1 << n)
        register = QRegister(n)
        register.state = state.copy()
        register._apply_matrix(qubits, matrix)
        if not np.allclose(register.state, _reference_apply(n, qubits, matrix, state), atol=1e-12):
            gate_ok = False
            break
    check("gate engine matches brute-force reference", gate_ok)

    # 2. Every single-qubit gate undoes itself exactly.
    undo_ok = True
    for name in SINGLE_QUBIT:
        register = QRegister(2)
        register.state = rng.normal(size=4) + 1j * rng.normal(size=4)
        before = register.state.copy()
        getattr(register, name)(1)
        register.trail.unwind()
        if not np.allclose(register.state, before, atol=1e-12):
            undo_ok = False
    check("single-qubit gates are exactly invertible", undo_ok)

    # 3. Unwinding the whole trail restores the initial state.
    register = QRegister(3)
    initial = register.amplitudes()
    register.h(0)
    register.cx(0, 1)
    register.rz(2, 0.3)
    register.trail.unwind()
    check("unwind restores the initial state",
          bool(np.allclose(register.state, initial, atol=1e-12)))

    # 4. Reversible measurement redraws the same branch.
    register = QRegister(2, seed=99)
    register.h(0)
    register.cx(0, 1)
    marker = register.trail.checkpoint()
    first = register.measure(0)
    register.trail.rollback(marker)
    second = register.measure(0)
    check("measurement is reversible (same branch redrawn)", first == second,
          f"{first} vs {second}")

    # 5. The RNG cursor is restored by the measurement's inverse.
    register = QRegister(2, seed=5)
    register.h(0)
    before_cursor = rng_state(register.rng)
    marker = register.trail.checkpoint()
    register.measure(0)
    register.trail.rollback(marker)
    check("measurement restores the RNG cursor",
          rng_state(register.rng) == before_cursor)

    # 6. Byte lanes are exactly invertible.
    breg = ByteRegister(4)
    original = bytes(range(4))
    breg.data[:] = np.frombuffer(original, dtype=np.uint8)
    breg.xor(0, 0xFF)
    breg.add(1, 200)
    breg.swap(2, 3)
    breg.trail.unwind()
    check("byte lanes are exactly invertible", breg.as_bytes() == original)

    # 7. The MPS backend agrees with the dense backend.
    mps_ok = True
    for _ in range(20):
        n = 4
        dense = QRegister(n)
        mps = MPSRegister(n)
        for _ in range(5):
            q = int(rng.integers(0, n))
            dense.ry(q, 0.4)
            mps.ry(q, 0.4)
            a, b = sorted(rng.choice(n, 2, replace=False).tolist())
            dense.cx(a, b)
            mps.cx(a, b)
        if not np.allclose(dense.amplitudes(), mps.to_dense(), atol=1e-10):
            mps_ok = False
    check("MPS backend matches the dense backend", mps_ok)

    # 8. The curve group law is consistent and the DLP is exact.
    params = select_curve("f40961")
    curve = Curve(params["p"], params["a"], params["b"], params["name"])
    generator = params["generator"]
    law_ok = curve.is_on_curve(generator) and curve.mul(params["order"], generator) is None
    law_ok = law_ok and (
        curve.mul(3, generator)
        == curve.add(generator, curve.add(generator, generator))
    )
    check("curve group law holds", law_ok)

    dlog_ok = True
    for secret in (1, 2, 3, 91, 92, 4096):
        target = curve.mul(secret, generator)
        found = classical_discrete_log(curve, generator, target, params["order"])
        if found["scalar"] != secret:
            dlog_ok = False
    check("discrete log is solved exactly", dlog_ok)

    # 9. Curve multiplication is reversible when the scalar is invertible.
    slot = PointSlot(curve, generator, name="P")
    slot.mul(3, params["order"])
    scaled = slot.point
    slot.trail.unwind()
    check("curve multiplication is reversible",
          scaled == curve.mul(3, generator) and slot.point == generator)

    # 10. The exported OpenQASM 3 program is accepted by Cirq.
    circuit = _qasm3_demo_circuit()
    text = circuit.to_qasm3()
    report = validate_qasm3(text)
    cirq_report = report.get("cirq") or {}
    check("exported QASM3 is accepted by Cirq", bool(cirq_report.get("ok")),
          str(cirq_report.get("error", ""))[:60])

    # 11. The QASM3 emitter round-trips through the builder.
    rebuilt = QASM3Circuit(3, nbits=3)
    rebuilt.add_header(f"quantum-revertic {__version__} (MIT)")
    rebuilt.gate("h", 0)
    rebuilt.gate("cx", 0, 1)
    rebuilt.gate("h", 2)
    rebuilt.measure(0, 0)
    rebuilt.measure(1, 1)
    rebuilt.conditional(0, 1, "x", 2)
    rebuilt.measure(2, 2)
    check("QASM3 emitter is deterministic", rebuilt.to_qasm3() == text)

    # 12. Cirq's state vector for the exported circuit matches the local one.
    state_ok = True
    if cirq_report.get("ok"):
        try:
            from cirq.contrib.qasm_import import circuit_from_qasm  # type: ignore
            import cirq  # type: ignore

            local = QRegister(3)
            local.h(0)
            local.cx(0, 1)
            local.h(2)
            parsed = circuit_from_qasm(_qasm3_unitary_circuit().to_qasm3())
            remote = np.asarray(
                cirq.Simulator(seed=0).simulate(parsed).final_state_vector
            )[_bit_reverse(3)]
            state_ok = bool(np.allclose(remote, local.amplitudes(), atol=1e-9))
        except Exception:  # pragma: no cover - depends on environment
            state_ok = False
    check("Cirq and local simulators agree on the state", state_ok)

    # 13. The quick tour in the module docstring runs as written.
    try:
        import doctest

        results = doctest.testmod(sys.modules[__name__], verbose=False)
        check("module docstring examples run", results.failed == 0,
              f"{results.failed} of {results.attempted} failed")
    except Exception as exc:  # pragma: no cover - defensive
        check("module docstring examples run", False, str(exc)[:40])

    passed = sum(1 for _, ok, _ in checks if ok)
    return {"checks": checks, "passed": passed, "total": len(checks)}
