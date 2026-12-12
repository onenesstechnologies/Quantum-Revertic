

    # -- reversible measurement -------------------------------------------
    def measure(
        self,
        q: int,
        breg: Optional["ByteRegister"] = None,
        lane: int = 0,
    ) -> int:
        """Measure qubit ``q``, returning the outcome bit.

        The measurement is *reversible*: the pre-measurement amplitudes, the
        RNG cursor and the previous value of the classical lane are captured.
        Unwinding the trail restores the superposition **and** the RNG cursor,
        so re-measuring afterwards redraws the identical branch.
        """
        if not 0 <= q < self.n:
            raise ValueError(f"qubit {q} out of range for {self.n} qubits")
        pre_state = self.state.copy()
        pre_rng = rng_state(self.rng)
        pre_byte = int(breg.data[lane]) if breg is not None else None

        # Qubit ``q`` is bit ``q`` of the flat index, so it is axis ``n-1-q``
        # of the ``(2,)*n`` view of the state.
        tensor = self.state.reshape((2,) * self.n)
        axis = self.n - 1 - q
        moved = np.moveaxis(tensor, axis, 0)
        p0 = float(np.sum(np.abs(moved[0]) ** 2))
        p1 = float(np.sum(np.abs(moved[1]) ** 2))
        total = p0 + p1
        draw = float(self.rng.random())
        outcome = 0 if draw * total < p0 else 1

        weight = p0 if outcome == 0 else p1
        if weight <= 0.0:
            raise ReverticError("cannot measure a qubit with zero probability")
        collapsed = np.zeros_like(moved)
        collapsed[outcome] = moved[outcome] / math.sqrt(weight)
        self.state = np.moveaxis(collapsed, 0, axis).reshape(-1)
        if breg is not None:
            breg._write_raw(lane, outcome)
        post_state = self.state.copy()

        def fwd() -> None:
            self.state = post_state.copy()
            restore_rng_state(self.rng, pre_rng)
            if breg is not None:
                breg._write_raw(lane, outcome)

        def inv() -> None:
            self.state = pre_state.copy()
            restore_rng_state(self.rng, pre_rng)
            if breg is not None:
                breg._write_raw(lane, pre_byte)

        self._journal(
            f"measure q[{q}]",
            fwd,
            inv,
            measure=q,
            outcome=outcome,
            lane=lane if breg is not None else None,
        )
        return outcome

    # -- inspection --------------------------------------------------------
    def amplitudes(self) -> np.ndarray:
        return self.state.copy()

    def probabilities(self) -> np.ndarray:
        return np.abs(self.state) ** 2

    def probability_of(self, bits: Iterable[int]) -> float:
        """Probability of a computational basis state given as qubit values."""
        index = 0
        for q, bit in enumerate(bits):
            if bit:
                index |= 1 << q
        return float(self.probabilities()[index])

    def copy(self) -> "QRegister":
        """Detached copy of the register (the copy has its own trail)."""
        clone = QRegister(self.n, trail=Trail(self.trail.name + "-copy"), seed=DEFAULT_SEED)
        clone.state = self.state.copy()
        return clone
