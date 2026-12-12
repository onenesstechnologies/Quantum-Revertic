

# ---------------------------------------------------------------------------
# Tensor-network fallback: matrix product states with a bond-dimension cap.
# ---------------------------------------------------------------------------


class MPSRegister:
    """Matrix-product-state backend for circuits too wide for a statevector.

    Each site ``i`` holds one tensor of shape ``(bond_left, 2, bond_right)``:
    the physical index of qubit ``i`` sits in the middle, between the two
    bonds.  Site ``i`` holds qubit ``i`` and qubit ``0`` is the least
    significant bit of a computational basis index, matching
    :class:`QRegister`.

    Two-qubit gates are supported between *adjacent* sites and are routed to
    arbitrary pairs with SWAPs.  :attr:`truncated` reports whether the
    bond-dimension cap was ever binding.
    """

    def __init__(self, n: int, max_bond: int = 64, trail: Optional[Trail] = None) -> None:
        if n < 1:
            raise ValueError("an MPS register needs at least one site")
        self.n = n
        self.max_bond = max_bond
        self.trail = trail if trail is not None else Trail("mps")
        self.truncated = False
        self.tensors: List[np.ndarray] = []
        for _ in range(n):
            t = np.zeros((1, 2, 1), dtype=np.complex128)
            t[0, 0, 0] = 1.0
            self.tensors.append(t)

    # -- internals ---------------------------------------------------------
    def _apply_1q(self, site: int, u: np.ndarray) -> None:
        """Apply a 2x2 unitary to the physical index of one site."""
        t = self.tensors[site]
        self.tensors[site] = np.einsum("ij,ljr->lir", u, t)

    def _apply_2q_adjacent(self, a: int, b: int, u: np.ndarray) -> None:
        """Apply a 4x4 gate to adjacent sites ``a`` and ``b``.

        The composite gate index is ``2 * bit_a + bit_b``, so the first site
        is the most significant bit of the index.
        """
        if b != a + 1:
            raise ValueError("the MPS backend only supports adjacent sites")
        left = self.tensors[a]
        right = self.tensors[b]
        dl = left.shape[0]
        dr = right.shape[2]
        # theta[x, p, q, z]: x/z are the outer bonds, p/q the physical bits.
        theta = np.einsum("xpy,yqz->xpqz", left, right)
        # The gate index is 2*bit_a + bit_b, so the two physical axes flatten
        # with the first site's bit as the most significant one.
        flat = theta.reshape(dl, 4, dr)
        flat = np.einsum("ab,lbd->lad", u, flat)
        theta = flat.reshape(dl, 2, 2, dr)
        # Split the bond *between* the two sites: rows are (left bond, phys a)
        # and columns are (phys b, right bond).
        mat = theta.reshape(dl * 2, 2 * dr)
        u_svd, s, vh = np.linalg.svd(mat, full_matrices=False)
        keep = int(min(len(s), self.max_bond))
        if keep < len(s):
            self.truncated = True
        u_svd = u_svd[:, :keep]
        s = s[:keep]
        vh = vh[:keep, :]
        self.tensors[a] = u_svd.reshape(dl, 2, keep)
        self.tensors[b] = (s[:, None] * vh).reshape(keep, 2, dr)

    def _swap_adjacent(self, a: int, b: int) -> None:
        self._apply_2q_adjacent(a, b, TWO_QUBIT["swap"])

    def _cx_any(self, control: int, target: int) -> None:
        """CX between any two sites, routed through adjacent SWAPs.

        The routing moves the target's qubit next to the control's, applies
        the CX, and then undoes the routing, so the sequence is an involution.
        """
        if control < target:
            # Move the target down to ``control + 1``; the control stays put.
            for site in range(target - 1, control, -1):
                self._swap_adjacent(site, site + 1)
            self._apply_2q_adjacent(control, control + 1, TWO_QUBIT["cx"])
            for site in range(control + 1, target):
                self._swap_adjacent(site, site + 1)
        else:
            # Move the target up to ``control - 1``; the control stays put.
            for site in range(target, control - 1):
                self._swap_adjacent(site, site + 1)
            self._apply_2q_adjacent(control - 1, control, TWO_QUBIT["cx_rev"])
            for site in range(control - 2, target - 1, -1):
                self._swap_adjacent(site, site + 1)

    # -- gates -------------------------------------------------------------
    def _gate_1q(self, name: str, site: int, u: np.ndarray) -> "MPSRegister":
        u_inv = np.conjugate(u.T)
        self._apply_1q(site, u)
        self.trail.record(
            f"{name} q[{site}]",
            lambda: self._apply_1q(site, u),
            lambda: self._apply_1q(site, u_inv),
            gate=name,
            qubits=[site],
        )
        return self

    def h(self, site: int) -> "MPSRegister":
        return self._gate_1q("h", site, SINGLE_QUBIT["h"])

    def x(self, site: int) -> "MPSRegister":
        return self._gate_1q("x", site, SINGLE_QUBIT["x"])

    def y(self, site: int) -> "MPSRegister":
        return self._gate_1q("y", site, SINGLE_QUBIT["y"])

    def z(self, site: int) -> "MPSRegister":
        return self._gate_1q("z", site, SINGLE_QUBIT["z"])

    def s(self, site: int) -> "MPSRegister":
        return self._gate_1q("s", site, SINGLE_QUBIT["s"])

    def sdg(self, site: int) -> "MPSRegister":
        return self._gate_1q("sdg", site, SINGLE_QUBIT["sdg"])

    def t(self, site: int) -> "MPSRegister":
        return self._gate_1q("t", site, SINGLE_QUBIT["t"])

    def tdg(self, site: int) -> "MPSRegister":
        return self._gate_1q("tdg", site, SINGLE_QUBIT["tdg"])

    def rx(self, site: int, theta: float) -> "MPSRegister":
        return self._gate_1q("rx", site, rotation_matrix("rx", theta))

    def ry(self, site: int, theta: float) -> "MPSRegister":
        return self._gate_1q("ry", site, rotation_matrix("ry", theta))

    def rz(self, site: int, theta: float) -> "MPSRegister":
        return self._gate_1q("rz", site, rotation_matrix("rz", theta))

    def cx(self, control: int, target: int) -> "MPSRegister":
        self._cx_any(control, target)
        self.trail.record(
            f"cx q[{control}], q[{target}]",
            lambda: self._cx_any(control, target),
            lambda: self._cx_any(control, target),
            gate="cx",
            qubits=[control, target],
        )
        return self

    def cz(self, a: int, b: int) -> "MPSRegister":
        self._apply_2q_adjacent(a, b, TWO_QUBIT["cz"])
        self.trail.record(
            f"cz q[{a}], q[{b}]",
            lambda: self._apply_2q_adjacent(a, b, TWO_QUBIT["cz"]),
            lambda: self._apply_2q_adjacent(a, b, TWO_QUBIT["cz"]),
            gate="cz",
            qubits=[a, b],
        )
        return self

    def swap(self, a: int, b: int) -> "MPSRegister":
        self._swap_adjacent(a, b)
        self.trail.record(
            f"swap q[{a}], q[{b}]",
            lambda: self._swap_adjacent(a, b),
            lambda: self._swap_adjacent(a, b),
            gate="swap",
            qubits=[a, b],
        )
        return self

    def ccx(self, a: int, b: int, c: int) -> "MPSRegister":
        """Not available in this backend."""
        raise NonInvertibleError(
            "the MPS backend does not implement a general Toffoli; use QRegister"
        )

    # -- inspection --------------------------------------------------------
    def bond_dims(self) -> List[int]:
        return [int(t.shape[2]) for t in self.tensors[:-1]]

    def _contract(self) -> np.ndarray:
        """Contract the chain into a tensor with one physical axis per site."""
        acc = self.tensors[0]
        for t in self.tensors[1:]:
            # (..., phys, bond) x (bond, phys, ...) -> (..., phys, phys, ...)
            acc = np.tensordot(acc, t, axes=([acc.ndim - 1], [0]))
        return acc

    def norm(self) -> float:
        return float(np.sqrt(np.sum(np.abs(self._contract()) ** 2)))

    def to_dense(self) -> np.ndarray:
        """Materialise the statevector; only sensible for small ``n``."""
        tensor = np.squeeze(self._contract())
        # Site order is reversed so that qubit 0 is the least significant bit.
        tensor = np.transpose(tensor, list(range(self.n))[::-1])
        return np.ascontiguousarray(tensor).reshape(-1)

    def probability_of_all_zero(self) -> float:
        acc = self.tensors[0]
        for t in self.tensors[1:]:
            acc = np.tensordot(acc, t, axes=([acc.ndim - 1], [0]))
        amp = acc[0, 0, ..., 0]
        return float(abs(amp) ** 2)
