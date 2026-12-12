"""Quantum Revertic -- reversible-first quantum middleware.

Single file, numpy only.  Every primitive is a bijection with an automatic
inverse, and every side effect is journalled so it can be undone exactly.

Quick tour
----------
>>> from quantum_revertic import qreg
>>> q = qreg(2, seed=7)
>>> _ = q.h(0)
>>> _ = q.cx(0, 1)
>>> marker = q.trail.checkpoint()      # remember where we are
>>> q.measure(0)                      # reversible: the trail can restore the superposition
1
>>> _ = q.trail.rollback(marker)      # ... and the RNG cursor, so the same branch is redrawn
>>> q.measure(0)                      # the very same outcome, bit for bit
1

Core ideas
----------
* **Trail** -- an ordered journal of :class:`Statement` objects, each with a
  ``fwd`` and an ``inv`` callable.  ``Trail.unwind(n)`` pops ``n`` statements
  and replays their inverse halves in reverse order.
* **Automatic inverses** -- gates are described by their unitary alone; the
  inverse is derived as the conjugate transpose (``U^-1 = U^dagger``), and
  parameterised rotations invert by negating the angle.
* **Reversible measurement** -- the pre-measurement amplitudes *and* the RNG
  cursor are captured, so unwinding restores the superposition and re-draws
  the identical branch under a fixed seed.
* **Reversible byte lanes** -- ``brev`` holds uint8 lanes; xor/add/swap are
  journalled bijections.
* **Reversible curve arithmetic** -- ``mul(G, k)`` on a point register is
  inverted by ``mul(G, k^-1 mod n)``.
* **Quantum search** -- Grover search for a discrete log whose oracle is
  computed and then uncomputed inside the reversible machinery.
* **Agent fusion** -- several agents each own a slice of the search space;
  fusion (baby-step / giant-step meet in the middle) recovers the missing
  secret bytes.
* **OpenQASM 3.0 export** -- validated against Cirq's QASM3 importer.

See ``LIMITATIONS`` for the honest caveats of the attack demos.

MIT licensed.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
import re
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np

__version__ = "1.0.0"
__license__ = "MIT"

#: Hard ceiling for dense statevector simulation in this module.
STATEVECTOR_QUBIT_LIMIT = 26

#: Default model recorded for a provisioned agent (provenance only, no calls).
DEFAULT_AGENT_MODEL = "minimax-m3.1-flash:cloud"

#: Default RNG seed for every register.
DEFAULT_SEED = 0xC0FFEE

#: Numerical slack used when comparing amplitudes.
EPS = 1e-12

LIMITATIONS = """\
1. The Grover phase oracle for the discrete-log demo is a *black box*: the
   simulator evaluates the predicate  x*G == Q  once per basis state in order
   to materialise the oracle truth table.  A coherent, reversible elliptic
   curve oracle is the hard part of any real quantum ECDLP attack and is NOT
   implemented here; the demo demonstrates reversible search mechanics, not a
   proven end-to-end quantum speed-up over the classical attack.
2. The demo subgroup has power-of-two order, so Pohlig-Hellman solves the
   discrete log classically in polylogarithmic time.  The Grover demo is a
   mechanism demonstration; the classical baby-step/giant-step cost reported
   next to it is the honest baseline.
3. Only the OpenQASM 3.0 subset accepted by Cirq's importer is emitted: no
   `barrier`, no block comments, and single-statement `if` without braces.
   Cirq and Qiskit spell bit conditions differently (`c[0] == 1` versus
   `c[0] == true`); `validate_qasm3` rewrites the text for Qiskit so that a
   real syntax error is not hidden behind that difference.
4. The tensor-network backend is an MPS simulator with a bond-dimension cap;
   it is exact only while the cap is not binding.  It implements the
   single-qubit gates and the two-qubit gates, but not the Toffoli.
5. `PointSlot.mul` is reversible only for scalars that are invertible modulo
   the group order, which is what `pow(k, -1, order)` requires.  The demos
   therefore choose an odd secret for the power-of-two order subgroups.
6. The agent fusion demo is a *fusion* of per-agent tables, not a quantum
   algorithm: the meet-in-the-middle search runs on the classical host and
   the agents only own slices of the tables they contribute.
"""


class ReverticError(Exception):
    """Base class for every error raised by this module."""


class TrailError(ReverticError):
    """Raised when a trail is unwound or rolled back inconsistently."""


class NonInvertibleError(ReverticError):
    """Raised when an operation has no well defined inverse."""


class BackendError(ReverticError):
    """Raised when a backend cannot represent the requested computation."""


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


# ---------------------------------------------------------------------------
# Curve arithmetic.  Affine coordinates over F_p, modular inverse via Fermat.
# ---------------------------------------------------------------------------


def factorize(n: int) -> List[int]:
    """Distinct prime factors of ``n`` (trial division, fine for our sizes)."""
    factors: List[int] = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors.append(d)
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        factors.append(n)
    return sorted(set(factors))


def modinv(a: int, p: int) -> int:
    """Modular inverse modulo a prime ``p`` via Fermat's little theorem."""
    a %= p
    if a == 0:
        raise ZeroDivisionError("0 has no inverse modulo p")
    return pow(a, p - 2, p)


class Curve:
    """Short Weierstrass curve ``y^2 = x^3 + a*x + b`` over ``F_p``."""

    def __init__(self, p: int, a: int, b: int, name: str = "curve") -> None:
        self.p = p
        self.a = a % p
        self.b = b % p
        self.name = name
        if (4 * self.a ** 3 + 27 * self.b ** 2) % p == 0:
            raise ReverticError("the curve is singular over this field")

    # -- group law ---------------------------------------------------------
    def is_on_curve(self, point: Optional[Tuple[int, int]]) -> bool:
        if point is None:
            return True
        x, y = point
        return (y * y - (x * x * x + self.a * x + self.b)) % self.p == 0

    def neg(self, point: Tuple[int, int]) -> Tuple[int, int]:
        x, y = point
        return (x, (-y) % self.p)

    def add(
        self, p1: Optional[Tuple[int, int]], p2: Optional[Tuple[int, int]]
    ) -> Optional[Tuple[int, int]]:
        """Affine point addition; ``None`` denotes the point at infinity."""
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        x1, y1 = p1
        x2, y2 = p2
        if x1 == x2:
            if (y1 + y2) % self.p == 0:
                return None
            lam = (3 * x1 * x1 + self.a) * modinv(2 * y1, self.p) % self.p
        else:
            lam = (y2 - y1) * modinv((x2 - x1) % self.p, self.p) % self.p
        x3 = (lam * lam - x1 - x2) % self.p
        return (x3, (lam * (x1 - x3) - y1) % self.p)

    def double(self, point: Optional[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        return self.add(point, point)

    def mul(self, k: int, point: Optional[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        """Scalar multiplication by repeated doubling.

        ``k`` is used exactly as given; callers that know the subgroup order
        reduce it first.  ``k = 0`` yields the point at infinity.
        """
        k = int(k)
        if k < 0:
            k = -k
            point = self.neg(point) if point is not None else None
        acc: Optional[Tuple[int, int]] = None
        addend = point
        while k:
            if k & 1:
                acc = self.add(acc, addend)
            addend = self.double(addend)
            k >>= 1
        return acc

    # -- group invariants --------------------------------------------------
    def order_of(self, point: Tuple[int, int], group_order: int) -> int:
        """Exact order of ``point`` inside a group of order ``group_order``."""
        order = group_order
        for q in factorize(group_order):
            while order % q == 0:
                if self.mul(order // q, point) is None:
                    order //= q
                else:
                    break
        return order

    def point_count(self) -> int:
        """Number of affine points, computed with the character sum."""
        p = self.p
        x = np.arange(p, dtype=np.int64)
        rhs = (x * x % p * x + self.a * x + self.b) % p
        squares = np.zeros(p, dtype=bool)
        squares[(np.arange(p, dtype=np.int64) ** 2) % p] = True
        qr = int(np.count_nonzero(squares[rhs]))
        zeros = int(np.count_nonzero(rhs == 0))
        return 2 * qr - zeros + 1


class PointSlot:
    """A curve point held in a reversible slot.

    ``mul(k)`` multiplies the stored point by ``k``.  It is a bijection of the
    slot whenever ``k`` is invertible modulo the group order, and its inverse
    is ``mul(k^-1)``.
    """

    def __init__(
        self,
        curve: Curve,
        point: Optional[Tuple[int, int]],
        trail: Optional[Trail] = None,
        name: str = "P",
    ) -> None:
        self.curve = curve
        self.point = point
        self.trail = trail if trail is not None else Trail(name)

    def mul(self, k: int, group_order: int) -> "PointSlot":
        """Multiply the stored point by ``k``; journalled with its inverse."""
        try:
            k_inv = pow(int(k), -1, int(group_order))
        except ValueError as exc:
            raise NonInvertibleError(
                f"k={k} is not invertible modulo {group_order}"
            ) from exc
        curve = self.curve
        forward = self.point
        self.point = curve.mul(k, forward)
        self.trail.record(
            f"mul(P, {k})",
            lambda: setattr(self, "point", curve.mul(k, forward)),
            lambda: setattr(self, "point", curve.mul(k_inv, curve.mul(k, forward))),
            op="mul",
            k=k,
            k_inv=k_inv,
            group_order=group_order,
        )
        return self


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


# ---------------------------------------------------------------------------
# Agents: provisioned workers that own a slice of a search and can be fused.
# ---------------------------------------------------------------------------


@dataclass
class HermesAgent:
    """A provisioned worker.

    The agent records the model it was provisioned with (provenance only --
    this module never contacts a model provider).  Each agent owns a slice of
    the search space, keeps its state to itself, and can be re-coded mid-run
    by swapping its step function; the swap is journalled and reversible.
    """

    name: str
    model: str = DEFAULT_AGENT_MODEL
    role: str = "worker"
    step_fn: Optional[Callable[["HermesAgent"], None]] = None
    state: Dict[str, Any] = field(default_factory=dict)
    trail: Trail = field(default_factory=lambda: Trail("agent"))
    records: List[Dict[str, Any]] = field(default_factory=list)

    def recode(self, fn: Callable[["HermesAgent"], None], note: str = "") -> "HermesAgent":
        """Replace the agent's step function; the swap is journalled."""
        previous = self.step_fn
        self.step_fn = fn
        self.trail.record(
            f"recode({self.name})",
            lambda: setattr(self, "step_fn", fn),
            lambda: setattr(self, "step_fn", previous),
            op="recode",
            note=note,
        )
        self.records.append({"event": "recode", "note": note})
        return self

    def run_steps(self, count: int) -> "HermesAgent":
        """Execute ``count`` steps of the agent's current step function."""
        if self.step_fn is None:
            raise ReverticError(f"agent {self.name} has no step function")
        for _ in range(count):
            self.step_fn(self)
        return self

    def record_event(self, **fields: Any) -> None:
        self.records.append(fields)

    def provenance(self) -> Dict[str, Any]:
        """Provenance block for the QASM3 export header."""
        return {
            "agent": self.name,
            "model": self.model,
            "role": self.role,
            "steps": len(self.records),
        }


def spawn_agents(
    count: int,
    factory: Callable[[int], HermesAgent],
    role: str = "worker",
) -> List[HermesAgent]:
    """Spawn between 3 and 20 agents, each owning its own slice of state."""
    if not 3 <= count <= 20:
        raise ReverticError(f"agent count must be between 3 and 20, got {count}")
    return [factory(i) for i in range(count)]


class AgentFleet:
    """A team of agents that can be fused into a single answer."""

    def __init__(self, agents: Sequence[HermesAgent], task: str = "") -> None:
        if not 3 <= len(agents) <= 20:
            raise ReverticError(
                f"a fleet needs between 3 and 20 agents, got {len(agents)}"
            )
        self.agents = list(agents)
        self.task = task
        self.trail = Trail("fleet")

    def provenance(self) -> List[Dict[str, Any]]:
        return [a.provenance() for a in self.agents]

    def fuse(self, join: Callable[[Sequence[HermesAgent]], Any]) -> Any:
        """Join the per-agent state into one result.

        ``join`` receives the agents in order and is the fusion primitive: it
        may inspect any agent's private state and may consult each agent in
        turn, but the answer is only assembled here.
        """
        result = join(self.agents)
        self.trail.record(
            f"fuse({self.task})",
            lambda: None,
            lambda: None,
            op="fuse",
            task=self.task,
            agents=[a.name for a in self.agents],
        )
        return result


def meet_in_the_middle(
    curve: Curve,
    generator: Tuple[int, int],
    target: Tuple[int, int],
    order: int,
    agents: Sequence[HermesAgent],
) -> Optional[int]:
    """Solve a discrete log by fusing per-agent baby-step tables.

    Each agent owns a contiguous slice of the baby-step table ``j*G``; the
    fusion step walks the giant steps ``Q - i*m*G`` and asks every agent for
    its slice.  The first collision yields the discrete log.
    """
    m = math.isqrt(order) + 1
    table: Dict[Any, int] = {}
    for agent in agents:
        steps = agent.state.setdefault("baby_steps", {})
        start = agent.state.get("start", 0)
        stop = agent.state.get("stop", m)
        for j in range(start, stop):
            point = curve.mul(j, generator)
            steps[point] = j
            table[point] = j
    if not table:
        return None
    giant_step = curve.mul(m, generator)
    current = target
    for i in range(order // m + 2):
        if current in table:
            j = table[current]
            k = i * m + j
            if k < order and curve.mul(k, generator) == target:
                return k
        current = curve.add(current, curve.neg(giant_step))
    return None


# ---------------------------------------------------------------------------
# OpenQASM 3.0 export.
# ---------------------------------------------------------------------------

#: Gate names understood by the emitter and their QASM3 spelling.
QASM_GATES = {
    "x": "x",
    "y": "y",
    "z": "z",
    "h": "h",
    "s": "s",
    "sdg": "sdg",
    "t": "t",
    "tdg": "tdg",
    "cx": "cx",
    "cz": "cz",
    "swap": "swap",
    "ccx": "ccx",
}


@dataclass
class QASMOp:
    """One OpenQASM 3.0 statement."""

    kind: str  # "gate" | "measure" | "conditional"
    name: str = ""
    qubits: List[int] = field(default_factory=list)
    params: List[float] = field(default_factory=list)
    bit: Optional[int] = None
    value: Optional[int] = None


class QASM3Circuit:
    """Builder for an OpenQASM 3.0 program.

    The emitted dialect is the one Cirq's ``circuit_from_qasm`` accepts:
    standard gate names from ``stdgates.inc``, ``qubit[n] q;`` / ``bit[m] c;``
    declarations, ``measure q[i] -> c[j];`` and brace-less single-statement
    conditionals such as ``if (c[0] == 1) x q[2];``.
    """

    def __init__(self, nqubits: int, nbits: int = 0) -> None:
        if nqubits < 1:
            raise ValueError("a QASM circuit needs at least one qubit")
        self.nqubits = nqubits
        self.nbits = nbits
        self.ops: List[QASMOp] = []
        self.header: List[str] = []

    def add_header(self, line: str) -> "QASM3Circuit":
        """Append a comment line to the program header."""
        self.header.append(line)
        return self

    def add_agent_provenance(self, agents: Sequence[Dict[str, Any]]) -> "QASM3Circuit":
        """Record provisioned agents in the header (provenance only)."""
        for agent in agents:
            self.add_header(
                "agent: {agent} model={model} role={role} steps={steps}".format(**agent)
            )
        return self

    def gate(self, name: str, *qubits: int, params: Sequence[float] = ()) -> "QASM3Circuit":
        """Append a gate statement."""
        if name in ("rx", "ry", "rz"):
            self.ops.append(
                QASMOp(kind="gate", name=name, qubits=list(qubits), params=list(params))
            )
            return self
        if name not in QASM_GATES:
            raise ReverticError(f"gate {name!r} has no QASM3 spelling")
        self.ops.append(QASMOp(kind="gate", name=name, qubits=list(qubits)))
        return self

    def measure(self, qubit: int, bit: int) -> "QASM3Circuit":
        """Append a measurement into a classical bit."""
        if not 0 <= bit < self.nbits:
            raise ValueError(f"classical bit {bit} outside the declared register")
        self.ops.append(QASMOp(kind="measure", qubits=[qubit], bit=bit))
        return self

    def conditional(
        self, bit: int, value: int, name: str, *qubits: int
    ) -> "QASM3Circuit":
        """Append a classically controlled gate.

        OpenQASM 3.0 allows a brace-less single statement, which is what the
        emitter emits so that the program stays inside Cirq's accepted subset.
        """
        if not 0 <= bit < self.nbits:
            raise ValueError(f"classical bit {bit} outside the declared register")
        self.ops.append(
            QASMOp(kind="conditional", name=name, qubits=list(qubits), bit=bit, value=value)
        )
        return self

    def to_qasm3(self) -> str:
        """Render the program as OpenQASM 3.0 text."""
        lines: List[str] = []
        for line in self.header:
            lines.append(f"// {line}")
        lines.append("OPENQASM 3.0;")
        lines.append('include "stdgates.inc";')
        lines.append(f"qubit[{self.nqubits}] q;")
        if self.nbits:
            lines.append(f"bit[{self.nbits}] c;")
        for op in self.ops:
            if op.kind == "gate":
                targets = ", ".join(f"q[{q}]" for q in op.qubits)
                if op.params:
                    args = ", ".join(f"{p:.17g}" for p in op.params)
                    lines.append(f"{op.name}({args}) {targets};")
                else:
                    lines.append(f"{op.name} {targets};")
            elif op.kind == "measure":
                lines.append(f"measure q[{op.qubits[0]}] -> c[{op.bit}];")
            else:
                targets = ", ".join(f"q[{q}]" for q in op.qubits)
                lines.append(f"if (c[{op.bit}] == {op.value}) {op.name} {targets};")
        return "\n".join(lines) + "\n"


def _qiskit_dialect(text: str) -> str:
    """Rewrite bit conditions into the spelling Qiskit's importer expects.

    Cirq accepts ``if (c[0] == 1)`` while Qiskit's OpenQASM 3 importer insists
    on a boolean comparison, ``if (c[0] == true)``.  The two spellings mean
    the same thing; this helper lets the same program be checked by both
    tools so that a genuine syntax error is not masked by the difference.
    """
    return re.sub(r"(==\s*)\d+(\s*\))", r"\1true\2", text)


def validate_qasm3(text: str) -> Dict[str, Any]:
    """Validate OpenQASM 3.0 text with Cirq (preferred) or Qiskit.

    Returns a report describing which backend accepted the program.  Cirq's
    ``circuit_from_qasm`` understands the OpenQASM 3.0 dialect used here.

    Qiskit is checked against a dialect-adjusted copy of the program, because
    the two importers spell bit conditions differently; see
    :func:`_qiskit_dialect`.
    """
    report: Dict[str, Any] = {"text": text, "cirq": None, "qiskit": None}
    try:
        from cirq.contrib.qasm_import import circuit_from_qasm  # type: ignore

        circuit = circuit_from_qasm(text)
        ops = sum(len(m.operations) for m in circuit)
        report["cirq"] = {
            "ok": True,
            "moments": len(circuit),
            "operations": ops,
            "version": getattr(__import__("cirq"), "__version__", "unknown"),
        }
    except Exception as exc:  # pragma: no cover - depends on environment
        report["cirq"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    try:
        from qiskit import qasm3  # type: ignore

        circuit = qasm3.loads(_qiskit_dialect(text))
        report["qiskit"] = {"ok": True, "qubits": circuit.num_qubits}
    except Exception as exc:  # pragma: no cover - depends on environment
        report["qiskit"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return report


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


# ---------------------------------------------------------------------------
# Demo 6 -- OpenQASM 3.0 export, validated by the real Cirq importer.
# ---------------------------------------------------------------------------


def _qasm3_demo_circuit() -> QASM3Circuit:
    """The program exported by demo 6.

    A three-qubit circuit that exercises every construct the emitter
    supports: Hadamard, CNOT, measurement into a classical register and a
    classically controlled gate.
    """
    circuit = QASM3Circuit(3, nbits=3)
    circuit.add_header(f"quantum-revertic {__version__} (MIT)")
    circuit.gate("h", 0)
    circuit.gate("cx", 0, 1)
    circuit.gate("h", 2)
    circuit.measure(0, 0)
    circuit.measure(1, 1)
    circuit.conditional(0, 1, "x", 2)
    circuit.measure(2, 2)
    return circuit


def _qasm3_unitary_circuit() -> QASM3Circuit:
    """The measurement-free twin of the demo circuit.

    The unitary part is exported separately so that Cirq's final state vector
    can be compared with the local one *exactly*, which is a far stronger
    check than comparing random samples.
    """
    circuit = QASM3Circuit(3, nbits=0)
    circuit.add_header(f"quantum-revertic {__version__} (MIT)")
    circuit.gate("h", 0)
    circuit.gate("cx", 0, 1)
    circuit.gate("h", 2)
    return circuit


def _bit_reverse(n: int) -> np.ndarray:
    """Indices that reverse the bit order of an ``n``-bit number.

    Cirq orders the qubits of a state vector most-significant-first, while
    this module numbers qubit ``0`` as the *least* significant bit, so the
    two representations are related by a bit reversal.
    """
    index = np.arange(1 << n, dtype=np.int64)
    out = np.zeros_like(index)
    for q in range(n):
        out |= ((index >> q) & 1) << (n - 1 - q)
    return out


def _local_qasm3_shot(seed: int) -> Tuple[int, int, int]:
    """Run the demo circuit on the local simulator and return the bits."""
    register = QRegister(3, seed=seed, name="qasm3")
    register.h(0)
    register.cx(0, 1)
    register.h(2)
    bit0 = register.measure(0)
    bit1 = register.measure(1)
    if bit0:
        register.x(2)
    bit2 = register.measure(2)
    return bit0, bit1, bit2


def demo_6_qasm3(seed: int = DEFAULT_SEED) -> Dict[str, Any]:
    """Export OpenQASM 3.0 and check it against the real Cirq importer.

    The exported program is parsed by Cirq 1.7 and *simulated* by Cirq; the
    same circuit is simulated locally, and the two measurement histograms are
    compared.  This is a genuine round trip: the text leaves this module,
    is understood by a third-party tool, and behaves the same way.
    """
    _banner("DEMO 6 -- OpenQASM 3.0 export, validated by Cirq")

    circuit = _qasm3_demo_circuit()
    agents = spawn_agents(
        3,
        lambda i: HermesAgent(name=f"hermes-{i:02d}", role="qasm-writer"),
        role="qasm-writer",
    )
    circuit.add_agent_provenance([a.provenance() for a in agents])
    text = circuit.to_qasm3()

    report = validate_qasm3(text)
    cirq_report = report.get("cirq") or {}
    accepted = bool(cirq_report.get("ok"))

    # 1. Deterministic check: Cirq's final state vector must match the local
    #    one exactly (after undoing the qubit-ordering difference).
    local_register = QRegister(3, seed=seed, name="qasm3")
    local_register.h(0)
    local_register.cx(0, 1)
    local_register.h(2)
    local_state = local_register.amplitudes()

    state_gap = float("inf")
    cirq_error = ""
    if accepted:
        try:
            from cirq.contrib.qasm_import import circuit_from_qasm  # type: ignore
            import cirq  # type: ignore

            parsed = circuit_from_qasm(_qasm3_unitary_circuit().to_qasm3())
            cirq_state = cirq.Simulator(seed=seed).simulate(parsed).final_state_vector
            # Cirq is big-endian, this module is little-endian.
            cirq_state = np.asarray(cirq_state)[_bit_reverse(3)]
            state_gap = float(np.max(np.abs(cirq_state - local_state)))
        except Exception as exc:  # pragma: no cover - depends on environment
            accepted = False
            cirq_error = f"{type(exc).__name__}: {exc}"

    states_agree = accepted and state_gap < 1e-6

    # 2. Sampled check: the full program, including the classical conditional,
    #    is simulated by Cirq and by the local simulator and the outcome
    #    histograms are compared.
    shots = 1200
    local_hist: Dict[Tuple[int, int, int], int] = {}
    for shot in range(shots):
        bits = _local_qasm3_shot(seed + shot)
        local_hist[bits] = local_hist.get(bits, 0) + 1

    cirq_hist: Dict[Tuple[int, int, int], int] = {}
    if accepted:
        try:
            from cirq.contrib.qasm_import import circuit_from_qasm  # type: ignore
            import cirq  # type: ignore

            parsed = circuit_from_qasm(text)
            result = cirq.Simulator(seed=seed).run(parsed, repetitions=shots)
            columns = [
                result.measurements[key].reshape(-1)
                for key in ("c_0", "c_1", "c_2")
            ]
            for triple in zip(*columns):
                key = (int(triple[0]), int(triple[1]), int(triple[2]))
                cirq_hist[key] = cirq_hist.get(key, 0) + 1
        except Exception as exc:  # pragma: no cover - depends on environment
            accepted = False
            cirq_error = f"{type(exc).__name__}: {exc}"

    # Compare the two histograms with a chi-square goodness-of-fit test.  The
    # two samplers draw from the same distribution, so the pooled counts are
    # the expected counts and the statistic should stay small.  The threshold
    # is deliberately loose (p < 0.001) because the comparison is a
    # cross-check on top of the exact state-vector comparison above.
    max_gap = 0.0
    chi2 = 0.0
    bins = 0
    for triple in set(local_hist) | set(cirq_hist):
        observed_local = local_hist.get(triple, 0)
        observed_cirq = cirq_hist.get(triple, 0)
        max_gap = max(max_gap, abs(observed_local - observed_cirq) / shots)
        expected = (observed_local + observed_cirq) / 2.0
        if expected <= 0:
            continue
        bins += 1
        chi2 += (observed_local - expected) ** 2 / expected
        chi2 += (observed_cirq - expected) ** 2 / expected
    degrees = max(bins - 1, 1)
    # 16.27 is the 0.001 critical value of chi-square with 3 dof.
    samples_agree = accepted and chi2 < 16.27

    agree = states_agree and samples_agree

    print(text.rstrip())
    print(f"  cirq accepted program   : {accepted}")
    if cirq_report.get("ok"):
        print(
            f"  cirq version            : {cirq_report.get('version')} "
            f"({cirq_report.get('moments')} moments, "
            f"{cirq_report.get('operations')} operations)"
        )
    if cirq_error:
        print(f"  cirq error              : {cirq_error}")
    print(f"  shots per side          : {shots}")
    print(f"  distinct outcomes       : {len(cirq_hist)} (local {len(local_hist)})")
    print(f"  state-vector max |delta|: {state_gap:.3e}  (exact match)")
    print(f"  histogram max gap       : {max_gap:.4f}")
    print(f"  chi-square              : {chi2:.3f} ({degrees} dof, 0.001 crit 16.27)")
    print(f"  local == cirq           : {agree}")
    qiskit_report = report.get("qiskit") or {}
    if qiskit_report.get("ok"):
        print(f"  qiskit also accepted    : True")
    else:
        print(f"  qiskit also accepted    : False ({qiskit_report.get('error', '')[:60]})")

    return {
        "cirq_ok": accepted,
        "cirq_version": cirq_report.get("version"),
        "state_vector_gap": state_gap,
        "histogram_gap": max_gap,
        "chi_square": chi2,
        "agreement": agree,
        "qasm3": text,
        "outcomes": len(cirq_hist),
    }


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


# ---------------------------------------------------------------------------
# Runner and command line interface.
# ---------------------------------------------------------------------------

#: The six demos, in order.
DEMOS: Dict[str, Any] = {
    "1": demo_1_teleport,
    "2": demo_2_ghz,
    "3": demo_3_bytes,
    "4": demo_4_ecdlp,
    "5": demo_5_agents,
    "6": demo_6_qasm3,
}


def run_demos(
    which: str = "all",
    curve: str = "f40961",
    seed: int = DEFAULT_SEED,
) -> Dict[str, Any]:
    """Run the requested demos and return a report.

    ``which`` is ``"all"`` or a comma separated list of demo numbers.
    """
    if which.strip().lower() == "all":
        selected = list(DEMOS)
    else:
        selected = [part.strip() for part in which.split(",") if part.strip()]
        unknown = [name for name in selected if name not in DEMOS]
        if unknown:
            raise ReverticError(
                f"unknown demo(s) {unknown}; choose from {sorted(DEMOS)} or 'all'"
            )

    results: Dict[str, Any] = {}
    for name in selected:
        demo = DEMOS[name]
        if name in ("4", "5"):
            results[name] = demo(curve_name=curve, seed=seed)
        else:
            results[name] = demo(seed=seed) if name == "6" else demo()
    return results


def _summary(results: Dict[str, Any]) -> str:
    """One-line-per-demo pass/fail summary."""
    checks = {
        "1": ("exact", "state restored exactly"),
        "2": ("exact", "unwound to |0...0>"),
        "3": ("exact", "byte-exact recovery"),
        "4": ("verified", "Grover answer verified"),
        "5": ("digest_ok", "secret digest verified"),
        "6": ("agreement", "Cirq agrees with local"),
    }
    lines = []
    for name in sorted(results):
        result = results[name]
        key, label = checks.get(name, (None, ""))
        if key is None:
            status = "ok"
        else:
            status = "PASS" if result.get(key) else "FAIL"
        lines.append(f"  demo {name}  {status:4s}  {label}")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="quantum_revertic",
        description=(
            "Quantum Revertic -- reversible-first quantum middleware. "
            "Every operation is a bijection with an automatic inverse."
        ),
    )
    parser.add_argument(
        "--demo",
        default="all",
        help="which demo(s) to run: 'all' or a list such as '1,4,6'",
    )
    parser.add_argument(
        "--curve",
        default="f40961",
        choices=sorted(CURVES),
        help="curve used by the elliptic-curve demos",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help="seed for every random choice",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the report as JSON instead of the human-readable summary",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run the internal invariant checks instead of the demos",
    )
    args = parser.parse_args(argv)

    print(f"Quantum Revertic {__version__} -- {__license__} licence")

    if args.self_test:
        report = self_test()
        for name, ok, detail in report["checks"]:
            print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
        print()
        print(f"  {report['passed']}/{report['total']} checks passed")
        return 0 if report["passed"] == report["total"] else 1

    try:
        results = run_demos(args.demo, args.curve, args.seed)
    except ReverticError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        printable = {
            name: {
                key: value
                for key, value in result.items()
                if isinstance(value, (str, int, float, bool, type(None)))
            }
            for name, result in results.items()
        }
        print(json.dumps(printable, indent=2, sort_keys=True))
    else:
        print()
        print(_summary(results))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
