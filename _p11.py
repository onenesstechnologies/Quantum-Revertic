

def grover_search(
    curve: Curve,
    generator: Tuple[int, int],
    target: Tuple[int, int],
    candidates: int,
    iterations: Optional[int] = None,
    seed: int = DEFAULT_SEED,
) -> Dict[str, Any]:
    """Search for ``k`` with ``k*G == Q`` using Grover's algorithm.

    The register holds ``nqubits`` search qubits plus one ancilla qubit (the
    most significant one).  The ancilla stays in ``|0>`` throughout: the
    oracle computes the predicate into it, kicks a phase back through it and
    then uncomputes it, so the search register is left holding only the
    amplified answer.

    The diffuser is the usual reflection about the uniform state,
    ``H^X (negate |1...1>) X^H``, where the single-basis-state phase flip is
    realised with the same compute / phase / uncompute machinery.
    """
    nqubits = max(1, int(math.ceil(math.log2(candidates))))
    if 2 ** nqubits < candidates:
        nqubits += 1
    ancilla = nqubits
    register = QRegister(nqubits + 1, seed=seed, name="grover")

    oracle = DLogOracle(curve, generator, target).build(candidates)
    if not oracle.marked:
        raise ReverticError("the target is not in the searched subgroup")

    if iterations is None:
        span = math.sqrt(candidates / len(oracle.marked))
        iterations = int(round((math.pi / 4.0) * span))

    # Uniform superposition over the search register; the ancilla stays |0>.
    for q in range(nqubits):
        register.h(q)

    # Reflection about the uniform state of the search register.
    diffuser = PhaseOracle([(1 << nqubits) - 1])

    for _ in range(iterations):
        # Oracle: compute the predicate, kick the phase back, uncompute.
        oracle.compute(register, ancilla)
        oracle.phase(register, ancilla)
        oracle.uncompute(register, ancilla)

        # Diffuser: H^X (negate |1...1>) X^H on the search register only.
        for q in range(nqubits):
            register.h(q)
            register.x(q)
        diffuser.compute(register, ancilla)
        diffuser.phase(register, ancilla)
        diffuser.uncompute(register, ancilla)
        for q in range(nqubits):
            register.x(q)
            register.h(q)

    top = 1 << nqubits
    search = register.state[:top]
    best_index = int(np.argmax(np.abs(search)))
    best_scalar = best_index if best_index < candidates else -1
    verified = best_scalar >= 0 and curve.mul(best_scalar, generator) == target
    ancilla_clean = bool(np.allclose(register.state[top:], 0.0))
    return {
        "scalar": best_scalar,
        "verified": verified,
        "iterations": iterations,
        "qubits": nqubits,
        "candidates": candidates,
        "marked": oracle.marked,
        "register": register,
        "trail_length": len(register.trail),
        "ancilla_clean": ancilla_clean,
    }


def classical_discrete_log(
    curve: Curve,
    generator: Tuple[int, int],
    target: Tuple[int, int],
    order: int,
) -> Dict[str, Any]:
    """Baby-step / giant-step discrete logarithm (the classical baseline).

    The baby-step table is keyed by curve points, and the point at infinity
    (``None``) is a legitimate key: it stands for the scalar ``0``.  Dropping
    it would make the search fail for every secret that is a multiple of the
    stride.
    """
    m = math.isqrt(order) + 1
    table: Dict[Any, int] = {}
    point = curve.mul(0, generator)
    for j in range(m):
        table[point] = j
        point = curve.add(point, generator)
    giant = curve.mul(m, generator)
    current = target
    group_ops = m
    for i in range(order // m + 2):
        if current in table:
            j = table[current]
            k = i * m + j
            if k < order and curve.mul(k, generator) == target:
                return {"scalar": k, "group_ops": group_ops + i + 1, "table_size": m}
        current = curve.add(current, curve.neg(giant))
        group_ops += 1
    raise ReverticError("discrete logarithm not found")
