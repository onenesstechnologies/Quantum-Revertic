

def demo_4_ecdlp(curve_name: str = "f40961", seed: int = DEFAULT_SEED) -> Dict[str, Any]:
    """Grover search for a discrete log, with the oracle uncomputed."""
    _banner(f"DEMO 4 -- Grover discrete log over {curve_name.upper()}")
    params = select_curve(curve_name)
    curve = Curve(params["p"], params["a"], params["b"], params["name"])
    generator = params["generator"]
    order = params["order"]

    rng = np.random.default_rng(seed)
    # The secret is chosen odd so that it is invertible modulo the group
    # order; that is what makes ``mul(P, secret)`` a reversible operation.
    secret = int(rng.integers(1, order // 2)) * 2 + 1
    target = curve.mul(secret, generator)

    candidates = order
    start = time.perf_counter()
    result = grover_search(curve, generator, target, candidates, seed=seed)
    elapsed = (time.perf_counter() - start) * 1000.0

    classical = classical_discrete_log(curve, generator, target, order)

    # Reversible curve arithmetic: multiply by k, then undo it.
    slot = PointSlot(curve, generator, name="P")
    slot.mul(secret, order)
    scaled = slot.point
    slot.trail.unwind()
    restored = slot.point

    print(f"  curve                   : {params['label']}")
    print(f"  subgroup order          : {order}")
    print(f"  secret scalar           : {secret}")
    print(f"  Grover answer           : {result['scalar']} (verified={result['verified']})")
    print(f"  marked candidates       : {result['marked']}")
    print(f"  qubits / iterations     : {result['qubits']} / {result['iterations']}")
    print(f"  search time             : {elapsed:.1f} ms")
    print(f"  ancilla left clean      : {result['ancilla_clean']}")
    print(f"  classical BSGS answer   : {classical['scalar']} "
          f"in ~{classical['group_ops']} group ops")
    print(f"  mul(P,{secret}) == P*k  : {scaled == curve.mul(secret, generator)}")
    print(f"  mul undone exactly      : {restored == generator}")
    return {
        "secret": secret,
        "grover": result["scalar"],
        "verified": result["verified"],
        "classical": classical["scalar"],
        "group_ops": classical["group_ops"],
    }


def demo_5_agents(curve_name: str = "f40961", seed: int = DEFAULT_SEED) -> Dict[str, Any]:
    """Agent fusion: a team recovers the missing bytes of a secret."""
    _banner("DEMO 5 -- agent fusion recovers the missing bytes")
    params = select_curve(curve_name)
    curve = Curve(params["p"], params["a"], params["b"], params["name"])
    generator = params["generator"]
    order = params["order"]

    rng = np.random.default_rng(seed + 1)
    secret_scalar = int(rng.integers(1, order))
    target = curve.mul(secret_scalar, generator)

    # The secret is a 32-byte blob whose last four bytes are *missing*: they
    # are derived from the discrete logarithm, so solving the DLP is exactly
    # what recovers them.
    known = bytes(rng.integers(0, 256, 28).tolist())
    missing = hashlib.sha256(b"revertic" + str(secret_scalar).encode()).digest()[:4]
    full_secret = known + missing
    digest = hashlib.sha256(full_secret).hexdigest()

    m = math.isqrt(order) + 1
    agent_count = 6
    slice_size = (m + agent_count - 1) // agent_count
    giant_count = order // m + 2

    def make_agent(index: int) -> HermesAgent:
        agent = HermesAgent(name=f"hermes-{index:02d}", role="babystep")
        agent.state["start"] = index * slice_size
        agent.state["stop"] = min((index + 1) * slice_size, m)
        agent.state["index"] = index

        def step(agent: HermesAgent) -> None:
            table = agent.state.setdefault("baby_steps", {})
            j = agent.state.get("cursor", agent.state["start"])
            if j >= agent.state["stop"]:
                return
            # The point at infinity is a valid key: it stands for scalar 0.
            table[curve.mul(j, generator)] = j
            agent.state["cursor"] = j + 1

        agent.step_fn = step
        return agent

    agents = spawn_agents(agent_count, make_agent, role="babystep")
    fleet = AgentFleet(agents, task="ecdlp-fusion")

    # Phase 1: every agent builds its own slice of the baby-step table.
    for agent in agents:
        agent.run_steps(agent.state["stop"] - agent.state["start"])

    # Phase 2: one agent is re-coded mid-run to walk the giant steps instead.
    # The re-code is journalled, so the swap can be undone as well.
    rewriter = agents[0]
    giant_stride = curve.mul(m, generator)

    def giant_step(agent: HermesAgent) -> None:
        table = agent.state.setdefault("giant_steps", {})
        i = agent.state.get("giant_cursor", 0)
        if i >= giant_count:
            return
        # Q - i*m*G, the giant-step counterpart of the baby steps.  The walk
        # may legitimately reach the point at infinity (``None``), which is a
        # valid table key; it must not be confused with "not started yet".
        point = agent.state.get("giant_point", target)
        table[point] = i
        agent.state["giant_point"] = curve.add(point, curve.neg(giant_stride))
        agent.state["giant_cursor"] = i + 1

    rewriter.recode(giant_step, note="switch to giant-step mode")
    rewriter.run_steps(giant_count)

    def join(members: Sequence[HermesAgent]) -> Dict[str, Any]:
        """Meet in the middle: fuse the baby-step and giant-step tables."""
        baby: Dict[Any, int] = {}
        giant: Dict[Any, int] = {}
        for member in members:
            baby.update(member.state.get("baby_steps", {}))
            giant.update(member.state.get("giant_steps", {}))
        for point, j in baby.items():
            if point not in giant:
                continue
            k = giant[point] * m + j
            if k < order and curve.mul(k, generator) == target:
                return {
                    "scalar": k,
                    "table_size": len(baby),
                    "giant_size": len(giant),
                }
        return {"scalar": None, "table_size": len(baby), "giant_size": len(giant)}

    fused = fleet.fuse(join)
    recovered_scalar = fused["scalar"]
    # Recovering the scalar recovers the missing bytes.
    recovered_missing = hashlib.sha256(
        b"revertic" + str(int(recovered_scalar)).encode()
    ).digest()[:4]
    reconstructed = known + recovered_missing
    matches = hashlib.sha256(reconstructed).hexdigest() == digest

    print(f"  agents spawned          : {len(agents)}")
    print(f"  models recorded         : {sorted({a.model for a in agents})}")
    print(f"  baby-step table size    : {fused['table_size']}")
    print(f"  fused discrete log      : {recovered_scalar}")
    print(f"  recovers missing bytes  : {recovered_missing.hex()}")
    print(f"  secret digest verified  : {matches}")
    print(f"  recode journalled       : {len(agents[0].trail)} statement(s) on agent 0")
    return {
        "scalar": recovered_scalar,
        "secret_scalar": secret_scalar,
        "verified": recovered_scalar == secret_scalar,
        "digest_ok": matches,
        "agents": len(agents),
    }
