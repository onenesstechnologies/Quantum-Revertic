"""The mathematical data types of the Quantum Revertic language.

The language has a small, deliberately algebraic type system:

============  ==========================================================
Type          Meaning
============  ==========================================================
``Int``       an exact arbitrary-precision integer
``Rational``  an exact fraction, held as a :class:`fractions.Fraction`
``Float``     a double-precision real number
``Complex``   a complex number, held as a pair of reals
``Bool``      a truth value
``Symbol``    a symbolic expression with free parameters
``Vector``    a list of values
``Qubit``     one logical unit inside a register
``Register``  a group of logical units sharing one representation
============  ==========================================================

Arithmetic follows the usual promotion rules, with one deliberate
exception: adding an ``Int`` to a ``Rational`` yields a ``Rational``, and
adding anything to a ``Float`` yields a ``Float``.  No operation silently
loses precision, and the division of two integers yields a ``Rational``
rather than a truncated integer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Dict, List, Optional, Sequence

from .. import symbolic as sym

__all__ = [
    "Value",
    "IntValue",
    "RationalValue",
    "FloatValue",
    "BoolValue",
    "ComplexValue",
    "SymbolicValue",
    "ListValue",
    "QubitValue",
    "VQubitValue",
    "RegisterValue",
    "FunctionValue",
    "promote",
]


class Value:
    """The base of every runtime value."""

    type_name = "Value"

    def describe(self) -> Dict[str, Any]:
        return {"type": self.type_name, "value": repr(self)}

    def truthy(self) -> bool:
        raise TypeError(f"{self.type_name} has no truth value")

    # -- arithmetic, overridden by the concrete types ---------------------
    def add(self, other: "Value") -> "Value":
        raise TypeError(f"{self.type_name} does not support addition")

    def subtract(self, other: "Value") -> "Value":
        raise TypeError(f"{self.type_name} does not support subtraction")

    def multiply(self, other: "Value") -> "Value":
        raise TypeError(f"{self.type_name} does not support multiplication")

    def divide(self, other: "Value") -> "Value":
        raise TypeError(f"{self.type_name} does not support division")

    def remainder(self, other: "Value") -> "Value":
        raise TypeError(f"{self.type_name} does not support a remainder")

    def power(self, other: "Value") -> "Value":
        raise TypeError(f"{self.type_name} does not support exponentiation")

    def negate(self) -> "Value":
        raise TypeError(f"{self.type_name} does not support negation")

    def equals(self, other: "Value") -> "BoolValue":
        return BoolValue(self == other)


@dataclass
class IntValue(Value):
    """An exact integer."""

    value: int = 0
    type_name = "Int"

    def truthy(self) -> bool:
        return self.value != 0

    def __repr__(self) -> str:
        return str(self.value)

    def add(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a + b)

    def subtract(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a - b)

    def multiply(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a * b)

    def divide(self, other: Value) -> Value:
        if isinstance(other, IntValue):
            if other.value == 0:
                raise ZeroDivisionError("division by zero")
            # Integer division yields an exact rational rather than a
            # truncated integer.
            return RationalValue(Fraction(self.value, other.value))
        return promote(self, other, lambda a, b: a / b)

    def remainder(self, other: Value) -> Value:
        if not isinstance(other, IntValue):
            raise TypeError("a remainder needs two integers")
        if other.value == 0:
            raise ZeroDivisionError("remainder by zero")
        return IntValue(self.value % other.value)

    def power(self, other: Value) -> Value:
        if not isinstance(other, IntValue):
            raise TypeError("an exponent must be an integer")
        if other.value < 0:
            return RationalValue(Fraction(1, self.value ** (-other.value)))
        return IntValue(self.value ** other.value)

    def negate(self) -> Value:
        return IntValue(-self.value)


@dataclass
class RationalValue(Value):
    """An exact fraction."""

    value: Fraction = Fraction(0)
    type_name = "Rational"

    def truthy(self) -> bool:
        return self.value != 0

    def __repr__(self) -> str:
        return f"{self.value.numerator}/{self.value.denominator}"

    def add(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a + b)

    def subtract(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a - b)

    def multiply(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a * b)

    def divide(self, other: Value) -> Value:
        if isinstance(other, RationalValue) and other.value == 0:
            raise ZeroDivisionError("division by zero")
        if isinstance(other, IntValue) and other.value == 0:
            raise ZeroDivisionError("division by zero")
        return promote(self, other, lambda a, b: a / b)

    def power(self, other: Value) -> Value:
        if not isinstance(other, IntValue):
            raise TypeError("a rational power needs an integer exponent")
        return RationalValue(self.value ** other.value)

    def negate(self) -> Value:
        return RationalValue(-self.value)


@dataclass
class FloatValue(Value):
    """A double-precision real number."""

    value: float = 0.0
    type_name = "Float"

    def truthy(self) -> bool:
        return self.value != 0.0

    def __repr__(self) -> str:
        return repr(self.value)

    def add(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a + b)

    def subtract(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a - b)

    def multiply(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a * b)

    def divide(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a / b)

    def remainder(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a % b)

    def power(self, other: Value) -> Value:
        return promote(self, other, lambda a, b: a ** b)

    def negate(self) -> Value:
        return FloatValue(-self.value)


@dataclass
class BoolValue(Value):
    """A truth value."""

    value: bool = False
    type_name = "Bool"

    def truthy(self) -> bool:
        return self.value

    def __repr__(self) -> str:
        return "true" if self.value else "false"

    def equals(self, other: Value) -> "BoolValue":
        if isinstance(other, BoolValue):
            return BoolValue(self.value == other.value)
        return BoolValue(False)


@dataclass
class ComplexValue(Value):
    """A complex number."""

    real: float = 0.0
    imaginary: float = 0.0
    type_name = "Complex"

    def truthy(self) -> bool:
        return self.real != 0.0 or self.imaginary != 0.0

    def __repr__(self) -> str:
        if self.imaginary < 0:
            return f"({self.real} - {abs(self.imaginary)}j)"
        return f"({self.real} + {self.imaginary}j)"

    def add(self, other: Value) -> Value:
        if not isinstance(other, ComplexValue):
            raise TypeError("a complex number can only be added to a complex number")
        return ComplexValue(self.real + other.real, self.imaginary + other.imaginary)

    def subtract(self, other: Value) -> Value:
        if not isinstance(other, ComplexValue):
            raise TypeError("a complex number can only be added to a complex number")
        return ComplexValue(self.real - other.real, self.imaginary - other.imaginary)

    def multiply(self, other: Value) -> Value:
        if not isinstance(other, ComplexValue):
            raise TypeError("a complex number can only multiply a complex number")
        return ComplexValue(
            self.real * other.real - self.imaginary * other.imaginary,
            self.real * other.imaginary + self.imaginary * other.real,
        )

    def divide(self, other: Value) -> Value:
        if not isinstance(other, ComplexValue):
            raise TypeError("a complex number can only divide a complex number")
        denominator = other.real * other.real + other.imaginary * other.imaginary
        if denominator == 0.0:
            raise ZeroDivisionError("division by zero")
        return ComplexValue(
            (self.real * other.real + self.imaginary * other.imaginary) / denominator,
            (self.imaginary * other.real - self.real * other.imaginary) / denominator,
        )

    def negate(self) -> Value:
        return ComplexValue(-self.real, -self.imaginary)

    def equals(self, other: Value) -> "BoolValue":
        if not isinstance(other, ComplexValue):
            return BoolValue(False)
        return BoolValue(
            abs(self.real - other.real) < 1e-12
            and abs(self.imaginary - other.imaginary) < 1e-12
        )


@dataclass
class SymbolicValue(Value):
    """A symbolic expression."""

    expression: Any = None
    type_name = "Symbol"

    def truthy(self) -> bool:
        return not sym.is_zero(self.expression)

    def __repr__(self) -> str:
        return repr(self.expression)

    def evaluate(self, bindings: Optional[Dict[str, float]] = None) -> float:
        return sym.evaluate(self.expression, bindings or {})


@dataclass
class ListValue(Value):
    """A vector of values."""

    items: List[Value] = field(default_factory=list)
    type_name = "Vector"

    def truthy(self) -> bool:
        return bool(self.items)

    def __repr__(self) -> str:
        return "[" + ", ".join(repr(item) for item in self.items) + "]"

    def __len__(self) -> int:
        return len(self.items)


@dataclass
class QubitValue(Value):
    """One logical unit, identified by its address in the pool."""

    index: int = 0
    type_name = "Qubit"

    def truthy(self) -> bool:
        return True

    def __repr__(self) -> str:
        return f"Qubit({self.index})"


@dataclass
class VQubitValue(Value):
    """A V-Qubit: a logical unit with its own program."""

    index: int = 0
    program: List[str] = field(default_factory=list)
    type_name = "VQubit"

    def truthy(self) -> bool:
        return True

    def __repr__(self) -> str:
        return f"VQubit({self.index}, steps={len(self.program)})"


@dataclass
class RegisterValue(Value):
    """A register of logical units sharing one representation."""

    name: str = ""
    start: int = 0
    length: int = 0
    kind: str = "dense"
    type_name = "Register"

    def truthy(self) -> bool:
        return True

    def __repr__(self) -> str:
        return f"Register({self.name}, {self.length}x {self.kind})"

    def qubit(self, offset: int) -> QubitValue:
        return QubitValue(self.start + int(offset))


@dataclass
class FunctionValue(Value):
    """A user-defined function."""

    name: str = ""
    parameters: List[str] = field(default_factory=list)
    body: List[Any] = field(default_factory=list)
    reversible: bool = False
    closure: Dict[str, Value] = field(default_factory=dict)
    type_name = "Function"

    def truthy(self) -> bool:
        return True

    def __repr__(self) -> str:
        return f"Function({self.name})"


def promote(left: Value, right: Value, operation) -> Value:
    """Apply an arithmetic operation with the usual promotion rules.

    An operation on two values of the same kind keeps that kind.  An
    operation mixing kinds widens to the wider one, in the order
    ``Int < Rational < Float``.  A complex operand requires both sides to be
    complex, because silently dropping an imaginary part would be a lie.
    """
    if isinstance(left, ComplexValue) or isinstance(right, ComplexValue):
        if not (isinstance(left, ComplexValue) and isinstance(right, ComplexValue)):
            raise TypeError("a complex operand requires both operands to be complex")
        return operation(left, right)
    if isinstance(left, FloatValue) or isinstance(right, FloatValue):
        return operation(float(_numeric(left)), float(_numeric(right)))
    if isinstance(left, RationalValue) or isinstance(right, RationalValue):
        return operation(Fraction(_numeric(left)), Fraction(_numeric(right)))
    return operation(int(_numeric(left)), int(_numeric(right)))


def _numeric(value: Value) -> Any:
    if isinstance(value, (IntValue, RationalValue, FloatValue)):
        return value.value
    if isinstance(value, BoolValue):
        return 1 if value.value else 0
    raise TypeError(f"{value.type_name} is not a number")