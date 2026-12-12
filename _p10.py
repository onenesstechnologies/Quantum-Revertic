

# ---------------------------------------------------------------------------
# Quantum search over the discrete logarithm.
# ---------------------------------------------------------------------------


def reduced_density(register: QRegister, qubit: int) -> np.ndarray:
    """Reduced density matrix of a single qubit.

    Qubit ``q`` is bit ``q`` of the flat state index, so the partial trace
    is taken over the remaining bits.
    """
    rho = np.zeros((2, 2), dtype=np.complex128)
    for index in range(1 << register.n):
        bit = (index >> qubit) & 1
        amp = register.state[index]
        rho[bit, bit] += abs(amp) ** 2
        rho[bit, 1 - bit] += amp * np.conjugate(register.state[index ^ (1 << qubit)])
    return rho


class PhaseOracle:
    """Reversible phase oracle over a set of computational basis states.

    The oracle uses the classic compute / phase / uncompute structure: the
    predicate is written into an ancilla qubit, the phase is kicked back
    through that ancilla, and the ancilla is then *uncomputed*, so the
    oracle leaves no residue behind and can be unwound from the trail.

    The ancilla must be the most significant qubit of the register, and the
    ancilla half of the state must be empty when the oracle starts (the
    register is therefore kept in the ``|0>`` ancilla sector).

    Which basis states are marked is a *black box*: the caller supplies the
    marked indices.  See ``LIMITATIONS``.
    """

    def __init__(self, marked: Sequence[int] = ()) -> None:
        self.marked: List[int] = [int(k) for k in marked]
        self.table_size = 0

    # -- internals ---------------------------------------------------------
    def _mask(self, ancilla: int) -> int:
        return 1 << ancilla

    def _swap_with_ancilla(self, register: QRegister, ancilla: int, k: int) -> None:
        """Exchange the two amplitudes that differ only in the ancilla bit."""
        mask = self._mask(ancilla)
        state = register.state
        state[k], state[k + mask] = state[k + mask], state[k]

    def _negate_ancilla_half(self, register: QRegister, ancilla: int) -> None:
        """Apply Z to the ancilla (negate the whole ancilla half)."""
        register.state[self._mask(ancilla):] *= -1.0

    # -- oracle ------------------------------------------------------------
    def compute(self, register: QRegister, ancilla: int) -> None:
        """Write the predicate into the ancilla."""

        def step() -> None:
            for k in self.marked:
                self._swap_with_ancilla(register, ancilla, k)

        step()
        register.trail.record(
            "oracle.compute",
            step,
            step,
            op="compute",
            marked=list(self.marked),
        )

    def phase(self, register: QRegister, ancilla: int) -> None:
        """Kick the phase back through the ancilla (Z on the ancilla)."""

        def step() -> None:
            self._negate_ancilla_half(register, ancilla)

        step()
        register.trail.record("oracle.phase", step, step, op="phase")

    def uncompute(self, register: QRegister, ancilla: int) -> None:
        """Erase the ancilla; the phase on the search register survives."""

        def step() -> None:
            for k in self.marked:
                self._swap_with_ancilla(register, ancilla, k)

        step()
        register.trail.record("oracle.uncompute", step, step, op="uncompute")


class DLogOracle(PhaseOracle):
    """Phase oracle for ``k*G == Q`` over a cyclic subgroup.

    Building the truth table costs one group operation per candidate, which
    is exactly the classical work the quantum search is meant to avoid; see
    ``LIMITATIONS``.  What is genuine is the reversible structure: the
    predicate is computed into an ancilla, the phase is kicked back, and the
    ancilla is then uncomputed.
    """

    def __init__(
        self,
        curve: Curve,
        generator: Tuple[int, int],
        target: Tuple[int, int],
    ) -> None:
        super().__init__()
        self.curve = curve
        self.generator = generator
        self.target = target

    def build(self, candidates: int) -> "DLogOracle":
        """Evaluate the predicate for every candidate scalar."""
        curve = self.curve
        point = curve.mul(0, self.generator)
        marked: List[int] = []
        for k in range(candidates):
            if point == self.target:
                marked.append(k)
            point = curve.add(point, self.generator)
        self.marked = marked
        self.table_size = candidates
        return self
