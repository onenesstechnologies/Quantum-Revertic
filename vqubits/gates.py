"""Gate matrices shared by the V-Qubit backends.

The matrices are the same ones :mod:`quantum_revertic` uses, so that a
circuit written for one library means the same thing in the other.
"""

from __future__ import annotations

import numpy as np

__all__ = ["ccx_matrix", "PAULI_MATRICES"]

#: The four single-qubit Pauli matrices.
PAULI_MATRICES = {
    "I": np.array([[1, 0], [0, 1]], dtype=np.complex128),
    "X": np.array([[0, 1], [1, 0]], dtype=np.complex128),
    "Y": np.array([[0, -1j], [1j, 0]], dtype=np.complex128),
    "Z": np.array([[1, 0], [0, -1]], dtype=np.complex128),
}


def ccx_matrix() -> np.ndarray:
    """The 8x8 matrix of the Toffoli gate.

    The first listed qubit is the most significant bit of the composite
    index, so the matrix maps ``|110>`` to ``|111>`` and vice versa.
    """
    m = np.zeros((8, 8), dtype=np.complex128)
    for index in range(8):
        target = index
        if index & 0b110 == 0b110:
            target = index ^ 0b001
        m[target, index] = 1.0
    return m
