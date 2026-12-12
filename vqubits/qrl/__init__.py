"""The Quantum Revertic programming language (``.qrv``).

The language is the interface an agent uses to state its intent in a form
the engine can execute and audit.  It has:

* a **lexer** and a **parser** for a native source format;
* **mathematical data types** -- exact rationals, floats, complex numbers,
  symbolic expressions, booleans and vectors;
* **V-Qubit declarations** -- registers of logical units backed by a
  compressed representation;
* **reversible functions** -- user-defined functions whose effects the
  engine can undo;
* **symbolic expressions** written inline or read from a string;
* **fusion operations** -- combining two operators into a verified
  composite;
* **agent-managed programs** -- an agent's own program attached to a unit;
* **execution semantics** that journal every step, so a program can be
  rolled back;
* **error handling** with a source position on every diagnostic;
* **interoperability** with Python and with Cirq.

The specification lives in ``docs/LANGUAGE.md``.  This package is the
reference implementation of it.
"""

from __future__ import annotations

from .errors import QRLanguageError, QRLocation
from .lexer import Token, tokenize
from .parser import parse
from .ast import (
    AgentProgram,
    ExpressionStatement,
    FusionStatement,
    FunctionDef,
    GateStatement,
    LetStatement,
    MeasureStatement,
    Program,
    RegisterDecl,
    ReturnStatement,
    Statement,
)
from .interpreter import Interpreter, QRLRuntime
from .values import (
    BoolValue,
    ComplexValue,
    FloatValue,
    IntValue,
    ListValue,
    QubitValue,
    RegisterValue,
    SymbolicValue,
    VQubitValue,
)

__all__ = [
    "Token",
    "tokenize",
    "parse",
    "Program",
    "Statement",
    "RegisterDecl",
    "GateStatement",
    "MeasureStatement",
    "LetStatement",
    "ReturnStatement",
    "FunctionDef",
    "FusionStatement",
    "AgentProgram",
    "ExpressionStatement",
    "Interpreter",
    "QRLRuntime",
    "QRLanguageError",
    "QRLocation",
    "IntValue",
    "FloatValue",
    "BoolValue",
    "ComplexValue",
    "SymbolicValue",
    "ListValue",
    "QubitValue",
    "VQubitValue",
    "RegisterValue",
]