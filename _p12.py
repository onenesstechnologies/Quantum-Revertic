

# ---------------------------------------------------------------------------
# Curated parameters for the demos.
# ---------------------------------------------------------------------------

#: Curves used by the ECDLP demo.
CURVE_F40961 = {
    "name": "f40961",
    "p": 40961,
    "a": 8,
    "b": 12,
    "generator": (26346, 35834),
    "order": 8192,
    "label": "F_40961 (mini-secp256k1 over a 2**13 field)",
}

CURVE_F9739 = {
    "name": "f9739",
    "p": 9739,
    "a": 7,
    "b": 27,
    "generator": (293, 6850),
    "order": 512,
    "label": "F_9739 (largest 2**9 subgroup this field admits)",
}

CURVES = {"f40961": CURVE_F40961, "f9739": CURVE_F9739}


def select_curve(name: str) -> Dict[str, Any]:
    """Look up a curated curve by name."""
    key = name.lower().replace("_", "").replace("-", "")
    if key not in CURVES:
        raise ReverticError(f"unknown curve {name!r}; choose from {sorted(CURVES)}")
    return CURVES[key]


def _banner(title: str) -> None:
    print()
    print("=" * 72)
    print(title)
    print("=" * 72)


def demo_1_teleport() -> Dict[str, Any]:
    """Teleport a state, then unwind the trail and recover it exactly."""
    _banner("DEMO 1 -- reversible teleport and exact recovery by unwind")
    source = QRegister(3, seed=11, name="teleport")
    source.ry(0, 0.7)
    source.h(0)
    source.h(1)
    source.cx(1, 2)
    source.cx(0, 1)
    source.h(0)

    before = source.amplitudes()
    classical = ByteRegister(2, name="classical")

    # The checkpoint is taken *before* the measurement: rolling back to this
    # marker replays the inverse of the measurement and of the corrections,
    # which restores the pre-measurement amplitudes bit for bit.
    marker = source.trail.checkpoint()

    outcome0 = source.measure(0, classical, 0)
    outcome1 = source.measure(1, classical, 1)
    # Receiver corrections, applied as reversible conditional operations.
    if outcome1:
        source.x(2)
    if outcome0:
        source.z(2)

    receiver = reduced_density(source, 2)
    sender = reduced_density(source, 0)

    undone = len(source.trail) - marker
    source.trail.rollback(marker)
    restored = source.amplitudes()
    exact = bool(np.array_equal(before, restored))

    print(f"  measured bits           : {outcome0}, {outcome1}")
    print(f"  statements undone       : {undone}")
    print(f"  state restored exactly  : {exact}")
    print(f"  max |delta|             : {np.max(np.abs(before - restored)):.3e}")
    print(f"  receiver reduced trace  : {np.trace(receiver).real:.6f}")
    print(f"  sender   reduced trace  : {np.trace(sender).real:.6f}")
    return {
        "exact": exact,
        "outcomes": (outcome0, outcome1),
        "receiver": receiver.tolist(),
    }


def demo_2_ghz() -> Dict[str, Any]:
    """Build a GHZ state, check entanglement, and unwind it."""
    _banner("DEMO 2 -- GHZ state, entanglement check and unwind")
    nqubits = 12
    register = QRegister(nqubits, seed=23, name="ghz")
    initial = register.amplitudes()
    start = time.perf_counter()
    register.h(0)
    for q in range(nqubits - 1):
        register.cx(q, q + 1)
    elapsed = (time.perf_counter() - start) * 1000.0

    expected = np.zeros(1 << nqubits, dtype=np.complex128)
    expected[0] = 1.0 / math.sqrt(2.0)
    expected[-1] = 1.0 / math.sqrt(2.0)
    matches = bool(np.allclose(register.amplitudes(), expected))

    rho = reduced_density(register, 0)
    purity = float(np.real(np.trace(rho @ rho)))

    # Unwinding the whole trail replays every inverse gate, which returns the
    # register to the |0...0> state it started in.
    register.trail.unwind()
    restored = register.amplitudes()
    exact = bool(np.allclose(restored, initial, atol=1e-12))
    delta = float(np.max(np.abs(restored - initial)))

    print(f"  qubits                  : {nqubits}")
    print(f"  build time              : {elapsed:.1f} ms")
    print(f"  GHZ amplitudes correct  : {matches}")
    print(f"  single-qubit purity     : {purity:.6f} (0.5 == maximally mixed)")
    print(f"  unwound to |0...0>      : {exact}")
    print(f"  max |delta|             : {delta:.3e}")
    return {"matches": matches, "purity": purity, "ms": elapsed, "exact": exact}


def demo_3_bytes() -> Dict[str, Any]:
    """Byte-exact recovery: mutate a byte register, then unwind it."""
    _banner("DEMO 3 -- byte-exact recovery through trail/unwind")
    register = ByteRegister(8, seed=31, name="brev")
    original = bytes((i * 37 + 11) & 0xFF for i in range(8))
    register.data[:] = np.frombuffer(original, dtype=np.uint8)

    # The checkpoint is taken before the mutations, so rolling back to it
    # undoes every one of them.
    marker = register.trail.checkpoint()

    register.xor(0, 0x5A)
    register.add(3, 17)
    register.swap(2, 6)
    register.xor(7, 0xFF)
    register.add(5, 231)
    mutated = register.as_bytes()

    undone = len(register.trail) - marker
    register.trail.rollback(marker)
    recovered = register.as_bytes()
    exact = recovered == original

    print(f"  statements undone       : {undone}")

    print(f"  original bytes          : {original.hex()}")
    print(f"  after mutations         : {mutated.hex()}")
    print(f"  after rollback          : {recovered.hex()}")
    print(f"  byte-exact recovery     : {exact}")
    return {"exact": exact, "original": original.hex(), "recovered": recovered.hex()}
