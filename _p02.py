

@dataclass
class Statement:
    """A single journalled operation with an explicit forward and inverse.

    ``fwd`` applies the operation, ``inv`` undoes it.  Both are zero-argument
    callables so a trail can be replayed without any extra bookkeeping.
    """

    label: str
    fwd: Callable[[], None]
    inv: Callable[[], None]
    meta: Dict[str, Any] = field(default_factory=dict)

    def apply(self) -> None:
        self.fwd()

    def undo(self) -> None:
        self.inv()


class Trail:
    """Ordered journal of reversible statements.

    The trail is the heart of the module: operations are appended as they
    happen, and :meth:`unwind` replays the inverse halves in reverse order.
    """

    def __init__(self, name: str = "trail") -> None:
        self.name = name
        self.statements: List[Statement] = []

    def record(
        self,
        label: str,
        fwd: Callable[[], None],
        inv: Callable[[], None],
        **meta: Any,
    ) -> Statement:
        """Append a statement to the trail."""
        statement = Statement(label=label, fwd=fwd, inv=inv, meta=dict(meta))
        self.statements.append(statement)
        return statement

    def __len__(self) -> int:
        return len(self.statements)

    def __iter__(self):
        return iter(self.statements)

    def labels(self) -> List[str]:
        return [s.label for s in self.statements]

    def checkpoint(self) -> int:
        """Return a marker that can later be passed to :meth:`rollback`."""
        return len(self.statements)

    def unwind(self, n: Optional[int] = None) -> int:
        """Undo the last ``n`` statements (all of them when ``n`` is None).

        The inverse halves are replayed in reverse order, which restores the
        state exactly as it was before the undone statements were applied.
        """
        if n is None:
            n = len(self.statements)
        if n < 0:
            raise TrailError(f"cannot unwind a negative number of statements: {n}")
        if n > len(self.statements):
            raise TrailError(
                f"cannot unwind {n} statements, trail only holds {len(self.statements)}"
            )
        for _ in range(n):
            statement = self.statements.pop()
            statement.inv()
        return n

    def rollback(self, marker: int) -> int:
        """Undo every statement recorded after ``marker``."""
        if not 0 <= marker <= len(self.statements):
            raise TrailError(
                f"checkpoint marker {marker} is outside trail of length {len(self.statements)}"
            )
        return self.unwind(len(self.statements) - marker)

    def clear(self) -> None:
        """Drop the journal without replaying inverses."""
        self.statements.clear()


def rng_state(rng: np.random.Generator) -> Dict[str, Any]:
    """Deep copy of a generator's bit-generator state."""
    return copy.deepcopy(rng.bit_generator.state)


def restore_rng_state(rng: np.random.Generator, state: Dict[str, Any]) -> None:
    """Restore a generator's bit-generator state from a deep copy."""
    rng.bit_generator.state = copy.deepcopy(state)


# ---------------------------------------------------------------------------
# Gate table.  Only the forward unitary is stored: the inverse is derived
# automatically as the conjugate transpose.
# ---------------------------------------------------------------------------

_I = 1j
_H = 1.0 / math.sqrt(2.0)

SINGLE_QUBIT: Dict[str, np.ndarray] = {
    "x": np.array([[0, 1], [1, 0]], dtype=np.complex128),
    "y": np.array([[0, -_I], [_I, 0]], dtype=np.complex128),
    "z": np.array([[1, 0], [0, -1]], dtype=np.complex128),
    "h": np.array([[_H, _H], [_H, -_H]], dtype=np.complex128),
    "s": np.array([[1, 0], [0, _I]], dtype=np.complex128),
    "sdg": np.array([[1, 0], [0, -_I]], dtype=np.complex128),
    "t": np.array([[1, 0], [0, np.exp(_I * math.pi / 4)]], dtype=np.complex128),
    "tdg": np.array([[1, 0], [0, np.exp(-_I * math.pi / 4)]], dtype=np.complex128),
}

TWO_QUBIT: Dict[str, np.ndarray] = {
    "cx": np.array(
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]], dtype=np.complex128
    ),
    "cz": np.diag([1, 1, 1, -1]).astype(np.complex128),
    "swap": np.array(
        [[1, 0, 0, 0], [0, 0, 1, 0], [0, 1, 0, 0], [0, 0, 0, 1]], dtype=np.complex128
    ),
    # The same CX with the roles of the two qubits reversed: the *second*
    # qubit of the pair is the control.
    "cx_rev": np.array(
        [[1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0], [0, 1, 0, 0]], dtype=np.complex128
    ),
}


def rotation_matrix(name: str, theta: float) -> np.ndarray:
    """Unitary of a parameterised single-qubit rotation."""
    c, s = math.cos(theta / 2.0), math.sin(theta / 2.0)
    if name == "rx":
        return np.array([[c, -_I * s], [-_I * s, c]], dtype=np.complex128)
    if name == "ry":
        return np.array([[c, -s], [s, c]], dtype=np.complex128)
    if name == "rz":
        return np.array(
            [[np.exp(-_I * theta / 2), 0], [0, np.exp(_I * theta / 2)]], dtype=np.complex128
        )
    raise ReverticError(f"unknown rotation: {name}")


def ccx_matrix() -> np.ndarray:
    """Toffoli gate: the first two qubits are controls, the third is the target.

    The composite index is ``4*b0 + 2*b1 + b2``, where ``b0`` and ``b1`` belong
    to the controls and ``b2`` to the target.  This is the same convention as
    :data:`TWO_QUBIT`, so the same routine drives one- and two-qubit gates.
    """
    m = np.zeros((8, 8), dtype=np.complex128)
    for i in range(8):
        m[i, i] = 1.0
    # |110> <-> |111>: the target flips only when both controls are set.
    m[0b110, 0b110] = 0.0
    m[0b111, 0b111] = 0.0
    m[0b110, 0b111] = 1.0
    m[0b111, 0b110] = 1.0
    return m
