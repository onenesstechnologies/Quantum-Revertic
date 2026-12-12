"""The interpreter for the Quantum Revertic language.

The interpreter is a tree-walking evaluator over the abstract syntax tree.
Its execution model has three properties:

**Everything is journalled.**
    Every gate, measurement and fusion is recorded in the engine's journal,
    so a program can be rolled back to any checkpoint.  A ``reversible``
    function additionally restores the state of the units it touched when it
    returns.

**State is explicit.**
    A program manipulates a :class:`~vqubits.pool.VQubitPool` and the
    :class:`~vqubits.engine.VQEngine` over it.  Nothing is hidden in a
    global, so a program can be run twice with different pools and give
    different -- and independently checkable -- results.

**Interoperability is real.**
    A program can import a Python module and call it, and a circuit can be
    exported to Cirq for an independent check.
"""

from __future__ import annotations

import importlib
import math
import time
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from .. import symbolic as sym
from ..agents import AgentFleet
from ..engine import VQEngine
from ..errors import UnsupportedOperation
from ..fusion import FusionEngine
from ..operator_fusion import Operator, OperatorRegistry, fuse_operators
from ..pool import VQubit, VQubitPool
from .ast import (
    AgentProgram,
    Binary,
    Call,
    ExpressionStatement,
    ForStatement,
    FunctionDef,
    FusionStatement,
    GateStatement,
    Identifier,
    IfStatement,
    ImportStatement,
    Index,
    LetStatement,
    Literal,
    MeasureStatement,
    Member,
    Program,
    RegisterDecl,
    ReturnStatement,
    Statement,
    Unary,
    WhileStatement,
)
from .errors import QRLanguageError, QRLocation
from .values import (
    BoolValue,
    ComplexValue,
    FloatValue,
    FunctionValue,
    IntValue,
    ListValue,
    QubitValue,
    RationalValue,
    RegisterValue,
    SymbolicValue,
    VQubitValue,
    Value,
)

__all__ = ["Interpreter", "QRLRuntime", "ReturnSignal"]


class ReturnSignal(Exception):
    """Raised to unwind a function that returned.

    The returned value is carried on the exception rather than in its
    ``args``, so that it is reachable as ``signal.value``.
    """

    def __init__(self, value: Any) -> None:
        super().__init__()
        self.value = value


@dataclass
class QRLRuntime:
    """The mutable state a program runs against."""

    pool: VQubitPool
    engine: VQEngine
    fusion: FusionEngine
    operators: OperatorRegistry
    fleet: Optional[AgentFleet] = None
    registers: Dict[str, RegisterValue] = field(default_factory=dict)
    trace: List[Dict[str, Any]] = field(default_factory=list)

    def describe(self) -> Dict[str, Any]:
        return {
            "pool": self.pool.name,
            "registers": {
                name: {
                    "length": register.length,
                    "kind": register.kind,
                    "start": register.start,
                }
                for name, register in self.registers.items()
            },
            "engine": self.engine.stats(),
            "trace_steps": len(self.trace),
        }


class Interpreter:
    """Executes a Quantum Revertic program."""

    def __init__(
        self,
        runtime: Optional[QRLRuntime] = None,
        pool: Optional[VQubitPool] = None,
        seed: int = 17,
    ) -> None:
        if runtime is not None:
            self.runtime = runtime
        else:
            target = pool if pool is not None else VQubitPool("qrv")
            self.runtime = QRLRuntime(
                pool=target,
                engine=VQEngine(target, seed=seed),
                fusion=FusionEngine(target),
                operators=OperatorRegistry(),
                fleet=AgentFleet(pool=target),
            )
        self.globals: Dict[str, Value] = {}
        self.functions: Dict[str, FunctionValue] = {}
        self.modules: Dict[str, Any] = {}
        self._install_builtins()

    # -- builtins -----------------------------------------------------------
    def _install_builtins(self) -> None:
        self.globals["true"] = BoolValue(True)
        self.globals["false"] = BoolValue(False)
        self.globals["pi"] = FloatValue(math.pi)
        self.globals["e"] = FloatValue(math.e)
        self.globals["vector"] = FunctionValue(name="vector", parameters=["items"])

    # -- the entry point ----------------------------------------------------
    def run(self, program: Program) -> QRLRuntime:
        """Execute a whole program."""
        self.execute_block(program.statements)
        return self.runtime

    def execute_block(self, statements: Sequence[Statement]) -> None:
        for statement in statements:
            self.execute(statement)

    # -- statements ---------------------------------------------------------
    def execute(self, statement: Statement) -> None:
        handler = getattr(self, f"_exec_{type(statement).__name__}", None)
        if handler is None:
            raise QRLanguageError(
                f"the statement {type(statement).__name__} cannot be executed",
                getattr(statement, "location", None),
            )
        handler(statement)

    def _exec_RegisterDecl(self, statement: RegisterDecl) -> None:
        pool = self.runtime.pool
        group = pool.allocate(
            statement.count, statement.kind, statement.name
        )
        register = RegisterValue(
            name=statement.name,
            start=group.start,
            length=group.length,
            kind=statement.kind,
        )
        self.runtime.registers[statement.name] = register
        self.globals[statement.name] = register
        self.runtime.trace.append(
            {
                "step": len(self.runtime.trace),
                "action": "register",
                "name": statement.name,
                "count": statement.count,
                "kind": statement.kind,
            }
        )

    def _exec_GateStatement(self, statement: GateStatement) -> None:
        targets: List[int] = []
        for target in statement.targets:
            value = self.evaluate(target)
            if isinstance(value, RegisterValue):
                # A whole register as the target means every qubit in it.
                # This is what lets a structured register be driven as one
                # unit, which the compressed backends require.
                targets.extend(range(value.start, value.start + value.length))
                continue
            targets.append(self._qubit_index(value))
        parameters = [
            float(self.evaluate(p)) for p in statement.parameters
        ]
        qubits = [self.runtime.pool.qubit(index) for index in targets]
        marker = self.runtime.engine.checkpoint()
        if statement.gate == "measure":
            # Measurement is not a gate but a projection, so it goes through
            # the engine's own journalled path rather than ``apply``.
            for qubit, index in zip(qubits, targets):
                bit = self.runtime.engine.measure(qubit)
                self.globals[f"_measurement_{index}"] = IntValue(bit)
                self.runtime.trace.append(
                    {
                        "step": len(self.runtime.trace),
                        "action": "measure",
                        "target": index,
                        "bit": bit,
                        "checkpoint": marker,
                    }
                )
            return
        self.runtime.engine.apply(statement.gate, qubits, parameters)
        self.runtime.trace.append(
            {
                "step": len(self.runtime.trace),
                "action": "gate",
                "gate": statement.gate,
                "targets": targets,
                "checkpoint": marker,
            }
        )

    def _exec_MeasureStatement(self, statement: MeasureStatement) -> None:
        for target in statement.targets:
            index = self._qubit_index(self.evaluate(target))
            bit = self.runtime.engine.measure(self.runtime.pool.qubit(index))
            self.globals[f"_last_measurement"] = IntValue(bit)
            self.runtime.trace.append(
                {
                    "step": len(self.runtime.trace),
                    "action": "measure",
                    "target": index,
                    "bit": bit,
                }
            )

    def _exec_LetStatement(self, statement: LetStatement) -> None:
        value = self.evaluate(statement.value)
        self.globals[statement.name] = value
        self.runtime.trace.append(
            {
                "step": len(self.runtime.trace),
                "action": "let",
                "name": statement.name,
                "value": repr(value),
            }
        )

    def _exec_ReturnStatement(self, statement: ReturnStatement) -> None:
        value = (
            self.evaluate(statement.value) if statement.value is not None else IntValue(0)
        )
        raise ReturnSignal(value)

    def _exec_FunctionDef(self, statement: FunctionDef) -> None:
        self.functions[statement.name] = FunctionValue(
            name=statement.name,
            parameters=list(statement.parameters),
            body=list(statement.body),
            reversible=statement.reversible,
            closure={},
        )

    def _exec_FusionStatement(self, statement: FusionStatement) -> None:
        registry = self.runtime.operators
        left = registry.get(statement.left)
        right = registry.get(statement.right)
        composite, record = fuse_operators(
            left,
            right,
            registry,
            composite_name=statement.name or None,
        )
        if statement.name:
            registry.install(composite)
        self.globals[statement.name or composite.name] = composite
        self.runtime.trace.append(
            {
                "step": len(self.runtime.trace),
                "action": "fuse",
                "left": statement.left,
                "right": statement.right,
                "composite": composite.name,
                "equivalence_verified": record.equivalence_verified,
                "reversibility_verified": record.reversibility_verified,
                "installed": record.installed,
            }
        )

    def _exec_AgentProgram(self, statement: AgentProgram) -> None:
        target_index = None
        if statement.target is not None:
            target_index = self._qubit_index(self.evaluate(statement.target))
        agent = None
        if self.runtime.fleet is not None:
            try:
                agent = self.runtime.fleet.agent(statement.agent)
            except KeyError:
                agent = None
        if agent is not None and target_index is not None:
            record = self.runtime.fusion.fuse_agent_program(
                agent, self.runtime.pool.qubit(target_index), statement.steps
            )
            self.runtime.trace.append(
                {
                    "step": len(self.runtime.trace),
                    "action": "agent_program",
                    "agent": statement.agent,
                    "target": target_index,
                    "steps": len(statement.steps),
                    "quantum": record.quantum,
                }
            )
            return
        self.runtime.trace.append(
            {
                "step": len(self.runtime.trace),
                "action": "agent_program",
                "agent": statement.agent,
                "target": target_index,
                "steps": len(statement.steps),
                "quantum": False,
                "note": "the agent or the target was not available",
            }
        )

    def _exec_ExpressionStatement(self, statement: ExpressionStatement) -> None:
        self.evaluate(statement.expression)

    def _exec_IfStatement(self, statement: IfStatement) -> None:
        condition = self.evaluate(statement.condition)
        if condition.truthy():
            self.execute_block(statement.then_body)
        else:
            self.execute_block(statement.else_body)

    def _exec_ForStatement(self, statement: ForStatement) -> None:
        count_value = self.evaluate(statement.count)
        if not isinstance(count_value, IntValue):
            raise QRLanguageError(
                "a 'for' loop needs an integer count",
                getattr(statement, "location", None),
            )
        for index in range(count_value.value):
            self.globals[statement.name] = IntValue(index)
            self.execute_block(statement.body)

    def _exec_WhileStatement(self, statement: WhileStatement) -> None:
        # A bounded loop, so that a runaway program cannot hang the host.
        for _ in range(100_000):
            if not self.evaluate(statement.condition).truthy():
                return
            self.execute_block(statement.body)
        raise QRLanguageError(
            "the 'while' loop exceeded its iteration limit",
            getattr(statement, "location", None),
        )

    def _exec_ImportStatement(self, statement: ImportStatement) -> None:
        try:
            module = importlib.import_module(statement.module)
        except ImportError as exc:
            raise QRLanguageError(
                f"the module {statement.module!r} could not be imported: {exc}",
                getattr(statement, "location", None),
            ) from exc
        self.modules[statement.module] = module
        if statement.alias:
            self.globals[statement.alias] = _ModuleValue(module, statement.module)
        else:
            self.globals[statement.module] = _ModuleValue(module, statement.module)

    # -- expressions --------------------------------------------------------
    def evaluate(self, expression: Any) -> Value:
        handler = getattr(self, f"_eval_{type(expression).__name__}", None)
        if handler is not None:
            return handler(expression)
        if hasattr(expression, "arguments"):  # the list literal
            return ListValue(items=[self.evaluate(a) for a in expression.arguments])
        raise QRLanguageError(
            f"the expression {type(expression).__name__} cannot be evaluated",
            getattr(expression, "location", None),
        )

    def _eval_Literal(self, expression: Literal) -> Value:
        kind = expression.literal_kind
        if kind == "int":
            return IntValue(expression.value)
        if kind == "rational":
            return RationalValue(expression.value)
        if kind == "float":
            return FloatValue(expression.value)
        if kind == "bool":
            return BoolValue(expression.value)
        if kind == "string":
            return _StringValue(expression.value)
        raise QRLanguageError(f"unknown literal kind {kind!r}", expression.location)

    def _eval_Identifier(self, expression: Identifier) -> Value:
        name = expression.name
        if name in self.globals:
            return self.globals[name]
        if name in self.functions:
            return self.functions[name]
        raise QRLanguageError(
            f"the name {name!r} is not defined", expression.location
        )

    def _eval_Unary(self, expression: Unary) -> Value:
        operand = self.evaluate(expression.operand)
        if expression.operator == "-":
            return operand.negate()
        if expression.operator == "+":
            return operand
        if expression.operator == "not":
            return BoolValue(not operand.truthy())
        raise QRLanguageError(
            f"unknown unary operator {expression.operator!r}", expression.location
        )

    def _eval_Binary(self, expression: Binary) -> Value:
        operator = expression.operator
        if operator == "and":
            left = self.evaluate(expression.left)
            if not left.truthy():
                return BoolValue(False)
            return BoolValue(self.evaluate(expression.right).truthy())
        if operator == "or":
            left = self.evaluate(expression.left)
            if left.truthy():
                return BoolValue(True)
            return BoolValue(self.evaluate(expression.right).truthy())
        left = self.evaluate(expression.left)
        right = self.evaluate(expression.right)
        if operator == "+":
            if isinstance(left, (ListValue, _StringValue)) or isinstance(
                right, (ListValue, _StringValue)
            ):
                return _concat(left, right)
            return left.add(right)
        if operator == "-":
            return left.subtract(right)
        if operator == "*":
            return left.multiply(right)
        if operator == "/":
            return left.divide(right)
        if operator == "%":
            return left.remainder(right)
        if operator == "^":
            return left.power(right)
        if operator == "==":
            return left.equals(right)
        if operator == "!=":
            return BoolValue(not left.equals(right).value)
        if operator in ("<", ">", "<=", ">="):
            return _compare(operator, left, right)
        raise QRLanguageError(
            f"unknown binary operator {operator!r}", expression.location
        )

    def _eval_Call(self, expression: Call) -> Value:
        callee = expression.callee
        if isinstance(callee, Identifier):
            name = callee.name
            arguments = [self.evaluate(a) for a in expression.arguments]
            if name == "vector":
                return ListValue(items=arguments)
            if name == "sym":
                return self._make_symbolic(arguments)
            if name == "complex":
                if len(arguments) != 2:
                    raise QRLanguageError(
                        "complex() takes a real and an imaginary part", expression.location
                    )
                return ComplexValue(
                    float(_as_float(arguments[0])), float(_as_float(arguments[1]))
                )
            if name == "len":
                if len(arguments) != 1 or not isinstance(arguments[0], ListValue):
                    raise QRLanguageError(
                        "len() takes one vector", expression.location
                    )
                return IntValue(len(arguments[0].items))
            if name in self.functions:
                return self._call_function(self.functions[name], arguments)
            if name in self.modules:
                return self._call_module(self.modules[name], name, arguments, expression)
            raise QRLanguageError(
                f"the function {name!r} is not defined", expression.location
            )
        if isinstance(callee, Member):
            # A call to an attribute of an imported module, such as
            # ``math.sqrt(2)``.
            target = self.evaluate(callee.target)
            arguments = [self.evaluate(a) for a in expression.arguments]
            if isinstance(target, _ModuleValue):
                function = getattr(target.module, callee.name, None)
                if function is None:
                    raise QRLanguageError(
                        f"the module has no attribute {callee.name!r}",
                        expression.location,
                    )
                try:
                    result = function(*[_as_python(a) for a in arguments])
                except Exception as exc:
                    raise QRLanguageError(
                        f"the call to {callee.name!r} raised: {exc}",
                        expression.location,
                    ) from exc
                return _from_python(result)
            if isinstance(target, _PythonCallable):
                try:
                    result = target.function(*[_as_python(a) for a in arguments])
                except Exception as exc:
                    raise QRLanguageError(
                        f"the call to {target.name!r} raised: {exc}",
                        expression.location,
                    ) from exc
                return _from_python(result)
        raise QRLanguageError(
            "only a named function may be called", expression.location
        )

    def _eval_Index(self, expression: Index) -> Value:
        target = self.evaluate(expression.target)
        index = self.evaluate(expression.index)
        if isinstance(target, ListValue):
            position = _as_int(index)
            if not 0 <= position < len(target.items):
                raise QRLanguageError(
                    f"the index {position} is outside the vector", expression.location
                )
            return target.items[position]
        if isinstance(target, RegisterValue):
            position = _as_int(index)
            if not 0 <= position < target.length:
                raise QRLanguageError(
                    f"the index {position} is outside the register", expression.location
                )
            return target.qubit(position)
        if isinstance(target, _ModuleValue):
            return target.get(index)
        raise QRLanguageError(
            f"a {target.type_name} cannot be indexed", expression.location
        )

    def _eval_Member(self, expression: Member) -> Value:
        target = self.evaluate(expression.target)
        if isinstance(target, RegisterValue):
            if expression.name == "size":
                return IntValue(target.length)
            if expression.name == "kind":
                return _StringValue(target.kind)
            if expression.name == "start":
                return IntValue(target.start)
        if isinstance(target, _ModuleValue):
            return target.get(expression.name)
        raise QRLanguageError(
            f"a {target.type_name} has no member {expression.name!r}",
            expression.location,
        )

    # -- helpers ------------------------------------------------------------
    def _make_symbolic(self, arguments: Sequence[Value]) -> Value:
        if not arguments:
            raise QRLanguageError("sym() needs at least one argument")
        if len(arguments) == 1 and isinstance(arguments[0], _StringValue):
            return SymbolicValue(expression=sym.parse(arguments[0].value))
        pieces = []
        for argument in arguments:
            if isinstance(argument, SymbolicValue):
                pieces.append(argument.expression)
            elif isinstance(argument, IntValue):
                pieces.append(sym.const(float(argument.value)))
            elif isinstance(argument, FloatValue):
                pieces.append(sym.const(argument.value))
            else:
                raise QRLanguageError(
                    "sym() takes strings or numbers", None
                )
        expression = pieces[0]
        for piece in pieces[1:]:
            expression = sym.add(expression, piece)
        return SymbolicValue(expression=expression)

    def _call_function(
        self,
        function: FunctionValue,
        arguments: Sequence[Value],
    ) -> Value:
        if len(arguments) != len(function.parameters):
            raise QRLanguageError(
                f"{function.name} takes {len(function.parameters)} argument(s)",
                None,
            )
        saved = {name: self.globals.get(name) for name in function.parameters}
        for name, value in zip(function.parameters, arguments):
            self.globals[name] = value
        marker = self.runtime.engine.checkpoint()
        try:
            self.execute_block(function.body)
        except ReturnSignal as signal:
            return signal.value
        finally:
            if function.reversible:
                # A reversible function restores the state of the units it
                # touched, so that calling it leaves no trace.
                self.runtime.engine.rollback(marker)
            for name, value in saved.items():
                if value is None:
                    self.globals.pop(name, None)
                else:
                    self.globals[name] = value
        return IntValue(0)

    def _call_module(
        self,
        module: Any,
        name: str,
        arguments: Sequence[Value],
        expression: Any,
    ) -> Value:
        function = getattr(module, name, None)
        if function is None:
            raise QRLanguageError(
                f"the module has no attribute {name!r}", expression.location
            )
        try:
            result = function(*[_as_python(a) for a in arguments])
        except Exception as exc:
            raise QRLanguageError(
                f"the call to {name!r} raised: {exc}", expression.location
            ) from exc
        return _from_python(result)

    def _qubit_index(self, value: Value) -> int:
        if isinstance(value, QubitValue):
            return value.index
        if isinstance(value, IntValue):
            return value.value
        if isinstance(value, VQubitValue):
            return value.index
        raise QRLanguageError(
            f"a {value.type_name} is not a qubit", None
        )


class _StringValue(Value):
    """A string, used for labels and symbolic expressions."""

    def __init__(self, value: str = "") -> None:
        self.value = value
        self.type_name = "String"

    def truthy(self) -> bool:
        return bool(self.value)

    def __repr__(self) -> str:
        return f'"{self.value}"'

    def describe(self) -> Dict[str, Any]:
        return {"type": self.type_name, "value": self.value}


class _ModuleValue(Value):
    """An imported Python module."""

    def __init__(self, module: Any, name: str) -> None:
        self.module = module
        self.module_name = name
        self.type_name = "Module"

    def truthy(self) -> bool:
        return True

    def get(self, name: Any) -> Value:
        attribute = str(_as_python(name))
        function = getattr(self.module, attribute, None)
        if function is None:
            raise QRLanguageError(
                f"the module {self.module_name!r} has no attribute {attribute!r}",
                None,
            )
        return _PythonCallable(function, attribute)

    def __repr__(self) -> str:
        return f"Module({self.module_name})"


class _PythonCallable(Value):
    """A Python function imported into the language."""

    def __init__(self, function: Any, name: str) -> None:
        self.function = function
        self.name = name
        self.type_name = "PythonFunction"

    def truthy(self) -> bool:
        return True

    def __repr__(self) -> str:
        return f"PythonCallable({self.name})"


def _concat(left: Value, right: Value) -> Value:
    if isinstance(left, ListValue) and isinstance(right, ListValue):
        return ListValue(items=list(left.items) + list(right.items))
    if isinstance(left, _StringValue) and isinstance(right, _StringValue):
        return _StringValue(left.value + right.value)
    raise TypeError("these values cannot be concatenated")


def _compare(operator: str, left: Value, right: Value) -> Value:
    if isinstance(left, (IntValue, RationalValue, FloatValue)) and isinstance(
        right, (IntValue, RationalValue, FloatValue)
    ):
        a = left.value
        b = right.value
    elif isinstance(left, _StringValue) and isinstance(right, _StringValue):
        a = left.value
        b = right.value
    else:
        raise TypeError("these values cannot be compared")
    if operator == "<":
        return BoolValue(a < b)
    if operator == ">":
        return BoolValue(a > b)
    if operator == "<=":
        return BoolValue(a <= b)
    return BoolValue(a >= b)


def _as_int(value: Value) -> int:
    if isinstance(value, IntValue):
        return value.value
    if isinstance(value, BoolValue):
        return 1 if value.value else 0
    if isinstance(value, RationalValue) and value.value.denominator == 1:
        return value.value.numerator
    raise TypeError(f"a {value.type_name} is not an integer")


def _as_float(value: Value) -> float:
    if isinstance(value, (IntValue, RationalValue, FloatValue)):
        return float(value.value)
    if isinstance(value, BoolValue):
        return 1.0 if value.value else 0.0
    raise TypeError(f"a {value.type_name} is not a number")


def _as_python(value: Value) -> Any:
    """Convert a language value into a Python one."""
    if isinstance(value, IntValue):
        return value.value
    if isinstance(value, RationalValue):
        return value.value
    if isinstance(value, FloatValue):
        return value.value
    if isinstance(value, BoolValue):
        return value.value
    if isinstance(value, ComplexValue):
        return complex(value.real, value.imaginary)
    if isinstance(value, _StringValue):
        return value.value
    if isinstance(value, ListValue):
        return [_as_python(item) for item in value.items]
    if isinstance(value, SymbolicValue):
        return value.expression
    if isinstance(value, QubitValue):
        return value.index
    if isinstance(value, RegisterValue):
        return value
    return value


def _from_python(value: Any) -> Value:
    """Convert a Python value into a language one."""
    if isinstance(value, bool):
        return BoolValue(value)
    if isinstance(value, int):
        return IntValue(value)
    if isinstance(value, Fraction):
        return RationalValue(value)
    if isinstance(value, float):
        return FloatValue(value)
    if isinstance(value, complex):
        return ComplexValue(value.real, value.imag)
    if isinstance(value, str):
        return _StringValue(value)
    if isinstance(value, (list, tuple)):
        return ListValue(items=[_from_python(item) for item in value])
    return _StringValue(repr(value))