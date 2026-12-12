"""Errors raised by the Quantum Revertic language.

Every diagnostic carries a source location, so a message can point at the
line and column that caused it.  A language that reports "syntax error"
without a position is a language that makes its users guess.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

__all__ = ["QRLanguageError", "QRLocation"]


@dataclass(frozen=True)
class QRLocation:
    """A position in a source file."""

    line: int
    column: int
    filename: str = "<source>"

    def __str__(self) -> str:
        return f"{self.filename}:{self.line}:{self.column}"

    def describe(self) -> dict:
        return {
            "line": self.line,
            "column": self.column,
            "filename": self.filename,
        }


class QRLanguageError(Exception):
    """A syntax or runtime error in a Quantum Revertic program."""

    def __init__(self, message: str, location: Optional[QRLocation] = None) -> None:
        self.location = location
        self.message = message
        if location is not None:
            super().__init__(f"{location}: {message}")
        else:
            super().__init__(message)

    def describe(self) -> dict:
        return {
            "error": self.message,
            "location": self.location.describe() if self.location else None,
        }