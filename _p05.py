

class ByteRegister:
    """A register of uint8 byte lanes with journalled, bijective mutations."""

    def __init__(
        self,
        lanes: int,
        trail: Optional[Trail] = None,
        seed: int = DEFAULT_SEED,
        name: str = "brev",
    ) -> None:
        if lanes < 1:
            raise ValueError("a byte register needs at least one lane")
        self.lanes = lanes
        self.trail = trail if trail is not None else Trail(name)
        self.rng = np.random.default_rng(seed)
        self.data = np.zeros(lanes, dtype=np.uint8)

    def _write_raw(self, lane: int, value: int) -> None:
        """Write a byte without journalling (used by measurement bookkeeping)."""
        self.data[lane] = value & 0xFF

    def _swap_raw(self, a: int, b: int) -> None:
        tmp = self.data[a]
        self.data[a] = self.data[b]
        self.data[b] = tmp

    def xor(self, lane: int, mask: int) -> "ByteRegister":
        """XOR a constant into a lane; the operation is its own inverse."""
        mask &= 0xFF
        self.data[lane] ^= mask
        self.trail.record(
            f"xor b[{lane}] ^= 0x{mask:02x}",
            lambda: self.data.__setitem__(lane, int(self.data[lane]) ^ mask),
            lambda: self.data.__setitem__(lane, int(self.data[lane]) ^ mask),
            op="xor",
            lane=lane,
            mask=mask,
        )
        return self

    def add(self, lane: int, delta: int) -> "ByteRegister":
        """Add a constant modulo 256; undone by adding the negation."""
        delta &= 0xFF
        back = (-delta) & 0xFF
        self.data[lane] = (int(self.data[lane]) + delta) & 0xFF
        self.trail.record(
            f"add b[{lane}] += {delta}",
            lambda: self.data.__setitem__(lane, (int(self.data[lane]) + delta) & 0xFF),
            lambda: self.data.__setitem__(lane, (int(self.data[lane]) + back) & 0xFF),
            op="add",
            lane=lane,
            delta=delta,
        )
        return self

    def swap(self, a: int, b: int) -> "ByteRegister":
        """Swap two lanes; the operation is its own inverse."""
        self._swap_raw(a, b)
        self.trail.record(
            f"swap b[{a}], b[{b}]",
            lambda: self._swap_raw(a, b),
            lambda: self._swap_raw(a, b),
            op="swap",
            lanes=[a, b],
        )
        return self

    def as_bytes(self) -> bytes:
        return bytes(self.data.tolist())

    def snapshot(self) -> bytes:
        return bytes(self.data.tolist())


def qreg(n: int, **kwargs) -> QRegister:
    """Create a quantum register of ``n`` qubits."""
    return QRegister(n, **kwargs)


def brev(lanes: int, **kwargs) -> ByteRegister:
    """Create a register of ``lanes`` uint8 byte lanes."""
    return ByteRegister(lanes, **kwargs)
