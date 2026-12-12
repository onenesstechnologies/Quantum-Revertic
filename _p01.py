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
