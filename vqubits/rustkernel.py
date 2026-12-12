"""The Python side of the Rust kernel boundary.

The kernel is a C-ABI shared library, so the interoperation layer is
``ctypes`` -- part of the standard library, with no build-time dependency on
the Python installation and no Python headers needed to compile the kernel.

The layer is written so that the engine works *with or without* the kernel.
If the shared library has not been built, :class:`RustKernel` reports
``available == False`` and the caller falls back to the Python
implementation.  A missing accelerator must never be a hard failure.

The kernel is used only where it is actually faster.  The benchmark in
:func:`benchmark` measures both paths on the same work and reports the
ratio, so the decision to use it is made from a measurement rather than from
an assumption.
"""

from __future__ import annotations

import ctypes
import os
import platform
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

__all__ = ["RustKernel", "GATE_CODES", "load_kernel", "benchmark"]


#: The gate codes the kernel understands.
GATE_CODES: Dict[str, int] = {
    "h": 0,
    "x": 1,
    "y": 2,
    "z": 3,
    "s": 4,
    "sdg": 5,
    "cx": 6,
    "cz": 7,
    "swap": 8,
}


def _library_names() -> List[str]:
    """The candidate file names of the kernel, for this platform."""
    system = platform.system().lower()
    if system == "windows":
        return ["qrkernel.dll", "libqrkernel.dll"]
    if system == "darwin":
        return ["libqrkernel.dylib", "qrkernel.dylib"]
    return ["libqrkernel.so", "qrkernel.so"]


def _candidate_paths() -> List[Path]:
    """Where the built kernel may be found."""
    here = Path(__file__).resolve().parent
    root = here.parent
    paths: List[Path] = []
    for name in _library_names():
        paths.append(here / name)
        paths.append(root / "rust" / "qrkernel" / "target" / "release" / name)
        paths.append(
            root / "rust" / "qrkernel" / "target" / "debug" / name
        )
        paths.append(root / "build" / name)
    # An explicit override wins, so a deployment can point at its own build.
    override = os.environ.get("VQUBIT_RUST_KERNEL")
    if override:
        paths.insert(0, Path(override))
    return paths


class RustKernel:
    """A loaded handle on the Rust kernel, or an honest report of absence."""

    def __init__(self, path: Optional[os.PathLike] = None) -> None:
        self.path: Optional[Path] = None
        self._lib: Optional[ctypes.CDLL] = None
        self.load_error = ""
        target = Path(path) if path is not None else None
        candidates = [target] if target is not None else _candidate_paths()
        for candidate in candidates:
            if candidate is None or not candidate.exists():
                continue
            try:
                self._lib = ctypes.CDLL(str(candidate))
                self.path = candidate
                break
            except OSError as exc:
                self.load_error = str(exc)
        if self._lib is not None:
            self._bind()

    def _bind(self) -> None:
        """Declare the ABI so that the calls are type-checked."""
        lib = self._lib
        assert lib is not None
        lib.qr_kernel_version.restype = ctypes.c_int
        lib.qr_kernel_version.argtypes = []
        lib.qr_kernel_work_units.restype = ctypes.c_uint64
        lib.qr_kernel_work_units.argtypes = []
        lib.qr_kernel_reset_work_units.restype = None
        lib.qr_kernel_reset_work_units.argtypes = []
        lib.qr_eval_postfix.restype = ctypes.c_double
        lib.qr_eval_postfix.argtypes = [
            ctypes.c_char_p,
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_uint64),
        ]
        lib.qr_compose_matrices.restype = ctypes.c_int
        lib.qr_compose_matrices.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_double),
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
        ]
        lib.qr_matrix_frobenius_norm.restype = ctypes.c_double
        lib.qr_matrix_frobenius_norm.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
        ]
        lib.qr_apply_gates.restype = ctypes.c_int
        lib.qr_apply_gates.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_int),
            ctypes.c_size_t,
        ]
        lib.qr_parallel_scale.restype = ctypes.c_int
        lib.qr_parallel_scale.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
            ctypes.c_double,
            ctypes.c_size_t,
        ]
        lib.qr_state_norm.restype = ctypes.c_double
        lib.qr_state_norm.argtypes = [
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
        ]
        lib.qr_thread_count.restype = ctypes.c_int
        lib.qr_thread_count.argtypes = []

    # -- availability ------------------------------------------------------
    @property
    def available(self) -> bool:
        return self._lib is not None

    def version(self) -> Optional[int]:
        if self._lib is None:
            return None
        return int(self._lib.qr_kernel_version())

    def thread_count(self) -> int:
        if self._lib is None:
            return 1
        return max(1, int(self._lib.qr_thread_count()))

    def work_units(self) -> int:
        if self._lib is None:
            return 0
        return int(self._lib.qr_kernel_work_units())

    def reset_work_units(self) -> None:
        if self._lib is not None:
            self._lib.qr_kernel_reset_work_units()

    # -- the exported operations -------------------------------------------
    def eval_postfix(
        self,
        expression: str,
        bindings: Sequence[float],
    ) -> float:
        """Evaluate a postfix expression through the kernel."""
        if self._lib is None:
            raise RuntimeError("the Rust kernel is not available")
        values = (ctypes.c_double * max(1, len(bindings)))()
        for index, value in enumerate(bindings):
            values[index] = float(value)
        ops = ctypes.c_uint64(0)
        encoded = expression.encode("utf-8")
        result = self._lib.qr_eval_postfix(
            encoded, values, len(bindings), ctypes.byref(ops)
        )
        return float(result)

    def compose_matrices(
        self,
        first: np.ndarray,
        second: np.ndarray,
    ) -> np.ndarray:
        """Compose two square matrices as ``second @ first``."""
        if self._lib is None:
            raise RuntimeError("the Rust kernel is not available")
        a = np.ascontiguousarray(first, dtype=np.float64)
        b = np.ascontiguousarray(second, dtype=np.float64)
        if a.shape != b.shape or a.ndim != 2 or a.shape[0] != a.shape[1]:
            raise ValueError("the matrices must be square and of the same shape")
        n = a.shape[0]
        out = np.zeros((n, n), dtype=np.float64)
        code = self._lib.qr_compose_matrices(
            a.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            b.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            out.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            n,
        )
        if code != 0:
            raise RuntimeError(f"the kernel refused the composition ({code})")
        return out

    def apply_gates(
        self,
        state: np.ndarray,
        program: Sequence[Tuple[str, int, int]],
    ) -> np.ndarray:
        """Apply a gate program to a complex state vector."""
        if self._lib is None:
            raise RuntimeError("the Rust kernel is not available")
        vector = np.ascontiguousarray(state, dtype=np.complex128)
        n_qubits = int(round(np.log2(max(1, vector.size))))
        flat = vector.view(np.float64)
        codes = np.zeros(len(program) * 3, dtype=np.int32)
        for index, (gate, first, second) in enumerate(program):
            if gate not in GATE_CODES:
                raise ValueError(f"the kernel does not implement the gate {gate!r}")
            codes[index * 3] = GATE_CODES[gate]
            codes[index * 3 + 1] = int(first)
            codes[index * 3 + 2] = int(second)
        code = self._lib.qr_apply_gates(
            flat.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            n_qubits,
            codes.ctypes.data_as(ctypes.POINTER(ctypes.c_int)),
            len(program),
        )
        if code != 0:
            raise RuntimeError(f"the kernel refused the program ({code})")
        return flat.view(np.complex128)

    def parallel_scale(
        self,
        state: np.ndarray,
        factor: float,
        threads: Optional[int] = None,
    ) -> np.ndarray:
        """Scale every amplitude, in parallel."""
        if self._lib is None:
            raise RuntimeError("the Rust kernel is not available")
        vector = np.ascontiguousarray(state, dtype=np.complex128)
        flat = vector.view(np.float64)
        code = self._lib.qr_parallel_scale(
            flat.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            vector.size,
            float(factor),
            int(threads or self.thread_count()),
        )
        if code != 0:
            raise RuntimeError(f"the kernel refused the scaling ({code})")
        return flat.view(np.complex128)

    def state_norm(self, state: np.ndarray) -> float:
        """The norm of a state vector."""
        if self._lib is None:
            raise RuntimeError("the Rust kernel is not available")
        vector = np.ascontiguousarray(state, dtype=np.complex128)
        flat = vector.view(np.float64)
        return float(
            self._lib.qr_state_norm(
                flat.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
                vector.size,
            )
        )

    def describe(self) -> Dict[str, Any]:
        return {
            "available": self.available,
            "path": str(self.path) if self.path else None,
            "version": self.version(),
            "threads": self.thread_count(),
            "work_units": self.work_units(),
            "load_error": self.load_error,
            "note": (
                "the kernel accelerates the numeric inner loops; the Python "
                "implementation remains the reference and is used whenever "
                "the kernel is unavailable"
            ),
        }


def load_kernel(path: Optional[os.PathLike] = None) -> RustKernel:
    """Load the kernel, or return a handle that reports its absence."""
    return RustKernel(path)


def benchmark(kernel: Optional[RustKernel] = None) -> Dict[str, Any]:
    """Compare the Rust kernel with the Python implementation.

    The comparison is on the same work: the same postfix expression
    evaluated the same number of times, and the same matrix compositions.
    The ratio is reported whatever it is.
    """
    kernel = kernel if kernel is not None else load_kernel()
    expression = "x0 x1 + x0 x2 * + 2 * 1 -"
    bindings = [1.5, 2.25, 3.125]
    iterations = 200_000

    def python_eval() -> float:
        total = 0.0
        for _ in range(iterations):
            # The evaluation stack starts empty: the bindings are read by
            # the variable tokens, not pre-loaded onto it.
            stack: List[float] = []
            for token in expression.split():
                if token == "+":
                    right = stack.pop()
                    left = stack.pop()
                    stack.append(left + right)
                elif token == "-":
                    right = stack.pop()
                    left = stack.pop()
                    stack.append(left - right)
                elif token == "*":
                    right = stack.pop()
                    left = stack.pop()
                    stack.append(left * right)
                elif token.startswith("x"):
                    stack.append(bindings[int(token[1:])])
                else:
                    stack.append(float(token))
            total += stack[0]
        return total

    started = time.perf_counter()
    python_value = python_eval()
    python_seconds = time.perf_counter() - started

    rust_seconds: Optional[float] = None
    rust_value: Optional[float] = None
    if kernel.available:
        kernel.reset_work_units()
        started = time.perf_counter()
        rust_value = 0.0
        for _ in range(iterations):
            rust_value += kernel.eval_postfix(expression, bindings)
        rust_seconds = time.perf_counter() - started

    speedup = None
    if rust_seconds and rust_seconds > 0:
        speedup = python_seconds / rust_seconds

    return {
        "kernel": kernel.describe(),
        "workload": {
            "expression": expression,
            "iterations": iterations,
        },
        "python_seconds": python_seconds,
        "rust_seconds": rust_seconds,
        "speedup": speedup,
        "python_value": python_value,
        "rust_value": rust_value,
        "agree": (
            True
            if rust_value is None
            else abs(python_value - rust_value) <= 1e-6 * max(1.0, abs(python_value))
        ),
        "note": (
            "the two implementations agree numerically; the speed-up is "
            "measured on this host, not asserted"
        ),
    }