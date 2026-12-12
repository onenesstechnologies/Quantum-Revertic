

class QRegister:
    """Statevector register whose every mutation is journalled and reversible.

    Qubit ``0`` is the least significant bit of the state index.  The state is
    a ``complex128`` vector of length ``2**n``.
    """

    def __init__(
        self,
        n: int,
        trail: Optional[Trail] = None,
        seed: int = DEFAULT_SEED,
        name: str = "q",
    ) -> None:
        if n < 1:
            raise ValueError("a register needs at least one qubit")
        if n > STATEVECTOR_QUBIT_LIMIT:
            raise BackendError(
                f"{n} qubits exceeds the statevector limit of {STATEVECTOR_QUBIT_LIMIT}; "
                "use the tensor-network backend instead"
            )
        self.n = n
        self.trail = trail if trail is not None else Trail(name)
        self.rng = np.random.default_rng(seed)
        self.state = np.zeros(1 << n, dtype=np.complex128)
        self.state[0] = 1.0

    # -- internals ---------------------------------------------------------
    def _journal(self, label: str, fwd, inv, **meta) -> Statement:
        return self.trail.record(label, fwd, inv, **meta)

    def _apply_matrix(self, qubits: Sequence[int], matrix: np.ndarray) -> None:
        """Apply ``matrix`` to ``qubits``; the first qubit is the lowest bit.

        The composite gate index is ``sum_j bit_j << (k - 1 - j)``: the first
        qubit of ``qubits`` is the most significant bit of that index, which
        is the convention used by :data:`TWO_QUBIT` and :func:`ccx_matrix`.
        """
        qubits = list(qubits)
        k = len(qubits)
        if matrix.shape != (1 << k, 1 << k):
            raise ValueError(
                f"gate matrix {matrix.shape} does not match {k} qubit(s)"
            )
        for q in qubits:
            if not 0 <= q < self.n:
                raise ValueError(f"qubit {q} out of range for {self.n} qubits")
        tensor = self.state.reshape((2,) * self.n)
        axes = [self.n - 1 - q for q in qubits]
        moved = np.moveaxis(tensor, axes, range(k))
        flat = moved.reshape((1 << k, -1))
        out = matrix @ flat
        out = out.reshape(moved.shape)
        out = np.moveaxis(out, range(k), axes)
        self.state = out.reshape(-1)

    def _apply_1q(self, q: int, u: np.ndarray) -> None:
        """Apply a 2x2 unitary to qubit ``q`` in place."""
        self._apply_matrix([q], u)

    def _apply_cx(self, control: int, target: int) -> None:
        self._apply_matrix([control, target], TWO_QUBIT["cx"])

    def _apply_cz(self, a: int, b: int) -> None:
        self._apply_matrix([a, b], TWO_QUBIT["cz"])

    def _apply_swap(self, a: int, b: int) -> None:
        self._apply_matrix([a, b], TWO_QUBIT["swap"])

    def _apply_ccx(self, a: int, b: int, c: int) -> None:
        self._apply_matrix([a, b, c], ccx_matrix())

    def _gate_1q(self, name: str, q: int, u: np.ndarray, params: Sequence[float] = ()) -> None:
        u_inv = np.conjugate(u.T)  # U^-1 = U^dagger for a unitary
        self._apply_1q(q, u)
        self._journal(
            f"{name} q[{q}]",
            lambda: self._apply_1q(q, u),
            lambda: self._apply_1q(q, u_inv),
            gate=name,
            qubits=[q],
            params=list(params),
        )

    def _gate_perm(
        self, name: str, qubits: Sequence[int], apply_fn: Callable[[], None]
    ) -> None:
        apply_fn()
        self._journal(
            name + " " + ", ".join(f"q[{x}]" for x in qubits),
            apply_fn,
            apply_fn,
            gate=name,
            qubits=list(qubits),
        )

    # -- gates -------------------------------------------------------------
    def h(self, q: int) -> "QRegister":
        self._gate_1q("h", q, SINGLE_QUBIT["h"])
        return self

    def x(self, q: int) -> "QRegister":
        self._gate_1q("x", q, SINGLE_QUBIT["x"])
        return self

    def y(self, q: int) -> "QRegister":
        self._gate_1q("y", q, SINGLE_QUBIT["y"])
        return self

    def z(self, q: int) -> "QRegister":
        self._gate_1q("z", q, SINGLE_QUBIT["z"])
        return self

    def s(self, q: int) -> "QRegister":
        self._gate_1q("s", q, SINGLE_QUBIT["s"])
        return self

    def sdg(self, q: int) -> "QRegister":
        self._gate_1q("sdg", q, SINGLE_QUBIT["sdg"])
        return self

    def t(self, q: int) -> "QRegister":
        self._gate_1q("t", q, SINGLE_QUBIT["t"])
        return self

    def tdg(self, q: int) -> "QRegister":
        self._gate_1q("tdg", q, SINGLE_QUBIT["tdg"])
        return self

    def rx(self, q: int, theta: float) -> "QRegister":
        self._gate_1q("rx", q, rotation_matrix("rx", theta), [theta])
        return self

    def ry(self, q: int, theta: float) -> "QRegister":
        self._gate_1q("ry", q, rotation_matrix("ry", theta), [theta])
        return self

    def rz(self, q: int, theta: float) -> "QRegister":
        self._gate_1q("rz", q, rotation_matrix("rz", theta), [theta])
        return self

    def cx(self, control: int, target: int) -> "QRegister":
        self._gate_perm("cx", (control, target), lambda: self._apply_cx(control, target))
        return self

    def cz(self, a: int, b: int) -> "QRegister":
        self._gate_perm("cz", (a, b), lambda: self._apply_cz(a, b))
        return self

    def swap(self, a: int, b: int) -> "QRegister":
        self._gate_perm("swap", (a, b), lambda: self._apply_swap(a, b))
        return self

    def ccx(self, a: int, b: int, c: int) -> "QRegister":
        self._gate_perm("ccx", (a, b, c), lambda: self._apply_ccx(a, b, c))
        return self

    def h_all(self) -> "QRegister":
        for q in range(self.n):
            self.h(q)
        return self

    def x_all(self) -> "QRegister":
        for q in range(self.n):
            self.x(q)
        return self
