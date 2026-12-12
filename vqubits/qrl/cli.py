"""The command-line interpreter for the Quantum Revertic language.

::

    python -m vqubits qrv run program.qrv
    python -m vqubits qrv check program.qrv
    python -m vqubits qrv examples

``run`` executes a program and prints what it did; ``check`` parses a
program and reports whether it is well formed without running it;
``examples`` runs the bundled example programs.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from .errors import QRLanguageError
from .interpreter import Interpreter, QRLRuntime
from .parser import parse

__all__ = ["run_file", "check_file", "run_examples", "EXAMPLE_DIRECTORY"]


#: Where the bundled example programs live.
EXAMPLE_DIRECTORY = Path(__file__).resolve().parent.parent.parent / "examples"


def run_file(
    path: os.PathLike,
    as_json: bool = True,
    seed: int = 17,
) -> Dict[str, Any]:
    """Run a Quantum Revertic program and describe what happened."""
    import os

    source_path = Path(path)
    source = source_path.read_text(encoding="utf-8")
    program = parse(source, str(source_path))
    interpreter = Interpreter(seed=seed)
    runtime = interpreter.run(program)
    payload = {
        "file": str(source_path),
        "program": program.describe(),
        "runtime": runtime.describe(),
        "trace": runtime.trace,
        "engine": runtime.engine.stats(),
    }
    if not as_json:
        print(f"ran {source_path}")
        for step in runtime.trace:
            print(f"  {step}")
    return payload


def check_file(path: os.PathLike) -> Dict[str, Any]:
    """Parse a program and report whether it is well formed."""
    import os

    source_path = Path(path)
    source = source_path.read_text(encoding="utf-8")
    program = parse(source, str(source_path))
    return {"file": str(source_path), "valid": True, "program": program.describe()}


def run_examples(as_json: bool = True) -> Dict[str, Any]:
    """Run every bundled example program."""
    results: List[Dict[str, Any]] = []
    if not EXAMPLE_DIRECTORY.exists():
        return {"examples": [], "note": "no example directory is installed"}
    for path in sorted(EXAMPLE_DIRECTORY.glob("*.qrv")):
        try:
            payload = run_file(path, as_json=True)
            payload["status"] = "ok"
        except QRLanguageError as exc:
            payload = {
                "file": str(path),
                "status": "failed",
                "error": exc.describe(),
            }
        except Exception as exc:
            payload = {
                "file": str(path),
                "status": "failed",
                "error": {"error": f"{type(exc).__name__}: {exc}"},
            }
        results.append(payload)
    return {
        "examples": results,
        "passed": sum(1 for r in results if r.get("status") == "ok"),
        "total": len(results),
    }