"""The abstract syntax tree of the Quantum Revertic language.

The tree is a set of small dataclasses.  Every node carries the source
location it came from, so a runtime error can name the line that caused it
rather than the line the interpreter happened to be on.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .errors import QRLocation

__all__ = [
    "Node",
    "Expression",
    "Literal",
    "Identifier",
    "Unary",
    "Binary",
    "Call",
    "Index",
    "Member",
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
    "IfStatement",
    "ForStatement",
    "WhileStatement",
    "ImportStatement",
    "Program",
]


@dataclass
class Node:
    """The base of every node."""

    location: Optional[QRLocation] = None


# -- expressions ------------------------------------------------------------


@dataclass
class Expression(Node):
    """The base of every expression."""


@dataclass
class Literal(Expression):
    """A constant: an integer, a rational, a float, a string or a boolean."""

    value: Any = None
    literal_kind: str = "int"


@dataclass
class Identifier(Expression):
    """A name."""

    name: str = ""


@dataclass
class Unary(Expression):
    """A prefix operator."""

    operator: str = ""
    operand: Optional[Expression] = None


@dataclass
class Binary(Expression):
    """An infix operator."""

    operator: str = ""
    left: Optional[Expression] = None
    right: Optional[Expression] = None


@dataclass
class Call(Expression):
    """A function call."""

    callee: Optional[Expression] = None
    arguments: List[Expression] = field(default_factory=list)


@dataclass
class Index(Expression):
    """A subscript."""

    target: Optional[Expression] = None
    index: Optional[Expression] = None


@dataclass
class Member(Expression):
    """A member access, such as ``register.size``."""

    target: Optional[Expression] = None
    name: str = ""


# -- statements -------------------------------------------------------------


@dataclass
class Statement(Node):
    """The base of every statement."""


@dataclass
class RegisterDecl(Statement):
    """A declaration of a V-Qubit register.

    ``register r: Int = 8 kind "ghz_family"`` allocates eight logical units
    backed by one GHZ-family representation.
    """

    name: str = ""
    count: int = 0
    kind: str = "dense"
    symbol: Optional[str] = None


@dataclass
class GateStatement(Statement):
    """A gate applied to one or more qubits."""

    gate: str = ""
    targets: List[Expression] = field(default_factory=list)
    parameters: List[Expression] = field(default_factory=list)


@dataclass
class MeasureStatement(Statement):
    """A measurement of one or more qubits."""

    targets: List[Expression] = field(default_factory=list)


@dataclass
class LetStatement(Statement):
    """A binding."""

    name: str = ""
    value: Optional[Expression] = None
    constant: bool = False


@dataclass
class ReturnStatement(Statement):
    """A return from a function."""

    value: Optional[Expression] = None


@dataclass
class FunctionDef(Statement):
    """A function definition.

    A function declared ``reversible`` is one whose effects the engine can
    undo; the interpreter journals it accordingly.
    """

    name: str = ""
    parameters: List[str] = field(default_factory=list)
    body: List[Statement] = field(default_factory=list)
    reversible: bool = False


@dataclass
class FusionStatement(Statement):
    """The fusion of two operators into a verified composite."""

    left: str = ""
    right: str = ""
    name: str = ""
    reversible: bool = True


@dataclass
class AgentProgram(Statement):
    """An agent's program attached to a V-Qubit."""

    agent: str = ""
    target: Optional[Expression] = None
    steps: List[str] = field(default_factory=list)


@dataclass
class ExpressionStatement(Statement):
    """An expression evaluated for its effect."""

    expression: Optional[Expression] = None


@dataclass
class IfStatement(Statement):
    """A conditional."""

    condition: Optional[Expression] = None
    then_body: List[Statement] = field(default_factory=list)
    else_body: List[Statement] = field(default_factory=list)


@dataclass
class ForStatement(Statement):
    """A counted loop."""

    name: str = ""
    count: Optional[Expression] = None
    body: List[Statement] = field(default_factory=list)


@dataclass
class WhileStatement(Statement):
    """A loop with a condition."""

    condition: Optional[Expression] = None
    body: List[Statement] = field(default_factory=list)


@dataclass
class ImportStatement(Statement):
    """An import of a Python module, for interoperability."""

    module: str = ""
    alias: Optional[str] = None


@dataclass
class Program(Node):
    """A whole source file."""

    statements: List[Statement] = field(default_factory=list)
    filename: str = "<source>"

    def describe(self) -> Dict[str, Any]:
        return {
            "filename": self.filename,
            "statements": len(self.statements),
            "kinds": [type(s).__name__ for s in self.statements],
        }