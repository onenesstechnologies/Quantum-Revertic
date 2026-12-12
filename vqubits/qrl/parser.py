"""The parser for the Quantum Revertic language.

The parser is a recursive-descent parser over the token stream.  It is
written by hand so that every diagnostic can name the construct it was
parsing when it failed.

The grammar it accepts is written out in ``docs/LANGUAGE.md``.  In brief::

    program      := statement*
    statement    := register | gate | measure | let | return | fn
                  | fuse | agent | if | for | while | import | expr

Expressions follow the usual precedence: ``^`` binds tightest, then unary
operators, then ``* / %``, then ``+ -``, then comparisons, then ``and``,
then ``or``.
"""

from __future__ import annotations

from typing import Any, List, Optional, Sequence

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
from .lexer import Token, tokenize

__all__ = ["parse", "Parser"]


#: The operators that may be written infix, in increasing precedence.
_BINARY_LEVELS = (
    ("or", "||"),
    ("and", "&&"),
    ("==", "!=", "<", ">", "<=", ">="),
    ("+", "-"),
    ("*", "/", "%"),
)


class Parser:
    """A recursive-descent parser for the language."""

    def __init__(self, tokens: Sequence[Token], filename: str = "<source>") -> None:
        self.tokens = list(tokens)
        self.index = 0
        self.filename = filename

    # -- token helpers -----------------------------------------------------
    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def peek(self, offset: int = 0) -> Token:
        position = min(self.index + offset, len(self.tokens) - 1)
        return self.tokens[position]

    def advance(self) -> Token:
        token = self.tokens[self.index]
        if token.kind != "end":
            self.index += 1
        return token

    def check(self, kind: str, text: Optional[str] = None) -> bool:
        token = self.current
        if token.kind != kind:
            return False
        return text is None or token.text == text

    def match(self, kind: str, text: Optional[str] = None) -> Optional[Token]:
        if self.check(kind, text):
            return self.advance()
        return None

    def expect(self, kind: str, text: Optional[str] = None) -> Token:
        if self.check(kind, text):
            return self.advance()
        wanted = text if text is not None else kind
        raise QRLanguageError(
            f"expected {wanted!r} but found {self.current.text!r}",
            self.location(),
        )

    def location(self) -> QRLocation:
        token = self.current
        return QRLocation(line=token.line, column=token.column, filename=self.filename)

    def location_of(self, token: Token) -> QRLocation:
        return QRLocation(line=token.line, column=token.column, filename=self.filename)

    # -- the program --------------------------------------------------------
    def parse_program(self) -> Program:
        statements: List[Statement] = []
        while not self.check("end"):
            statements.append(self.parse_statement())
        return Program(statements=statements, filename=self.filename)

    def parse_statement(self) -> Statement:
        location = self.location()
        token = self.current

        if token.kind == "keyword":
            if token.text == "register":
                return self.parse_register(location)
            if token.text == "gate":
                return self.parse_gate(location)
            if token.text == "measure":
                return self.parse_measure(location)
            if token.text == "let":
                return self.parse_let(location)
            if token.text == "const":
                return self.parse_let(location, constant=True)
            if token.text == "return":
                return self.parse_return(location)
            if token.text == "fn":
                return self.parse_function(location)
            if token.text == "reversible":
                self.advance()
                if not self.check("keyword", "fn"):
                    raise QRLanguageError(
                        "'reversible' must be followed by 'fn'", location
                    )
                return self.parse_function(location, reversible=True)
            if token.text == "fuse":
                return self.parse_fusion(location)
            if token.text == "agent":
                return self.parse_agent(location)
            if token.text == "if":
                return self.parse_if(location)
            if token.text == "for":
                return self.parse_for(location)
            if token.text == "while":
                return self.parse_while(location)
            if token.text == "import":
                return self.parse_import(location)

        # A statement may also be a bare expression.
        expression = self.parse_expression()
        self.match("punctuation", ";")
        return ExpressionStatement(expression=expression, location=location)

    def parse_register(self, location: QRLocation) -> RegisterDecl:
        self.expect("keyword", "register")
        name = self.expect("identifier").text
        self.expect("punctuation", ":")
        # The type is accepted for readability and checked for sanity.
        type_name = self.expect("identifier").text
        if type_name not in ("Int", "Qubit", "Register"):
            raise QRLanguageError(
                f"a register must hold Int or Qubit, not {type_name!r}", location
            )
        self.expect("punctuation", "=")
        count_expression = self.parse_expression()
        count = _literal_int(count_expression)
        kind = "dense"
        symbol = None
        while True:
            if self.match("punctuation", ";"):
                break
            if self.check("identifier", "kind"):
                self.advance()
                kind = self.expect("string").value
                continue
            if self.check("identifier", "symbol"):
                self.advance()
                symbol = self.expect("string").value
                continue
            break
        return RegisterDecl(
            name=name, count=count, kind=kind, symbol=symbol, location=location
        )

    def parse_gate(self, location: QRLocation) -> GateStatement:
        self.expect("keyword", "gate")
        # The gate name may be a reserved word, because ``measure`` is both
        # a statement and a gate.
        token = self.current
        if token.kind not in ("identifier", "keyword"):
            raise QRLanguageError(
                f"expected a gate name but found {token.text!r}", location
            )
        name = self.advance().text
        targets: List[Any] = []
        parameters: List[Any] = []
        if self.match("punctuation", "("):
            while not self.check("punctuation", ")"):
                targets.append(self.parse_expression())
                if not self.match("punctuation", ","):
                    break
            self.expect("punctuation", ")")
        if self.match("punctuation", "["):
            while not self.check("punctuation", "]"):
                parameters.append(self.parse_expression())
                if not self.match("punctuation", ","):
                    break
            self.expect("punctuation", "]")
        self.match("punctuation", ";")
        return GateStatement(
            gate=name, targets=targets, parameters=parameters, location=location
        )

    def parse_measure(self, location: QRLocation) -> MeasureStatement:
        self.expect("keyword", "measure")
        targets: List[Any] = []
        if self.match("punctuation", "("):
            while not self.check("punctuation", ")"):
                targets.append(self.parse_expression())
                if not self.match("punctuation", ","):
                    break
            self.expect("punctuation", ")")
        self.match("punctuation", ";")
        return MeasureStatement(targets=targets, location=location)

    def parse_let(self, location: QRLocation, constant: bool = False) -> LetStatement:
        self.expect("keyword", "let" if not constant else "const")
        name = self.expect("identifier").text
        self.expect("punctuation", "=")
        value = self.parse_expression()
        self.match("punctuation", ";")
        return LetStatement(name=name, value=value, constant=constant, location=location)

    def parse_return(self, location: QRLocation) -> ReturnStatement:
        self.expect("keyword", "return")
        value = None
        if not self.check("punctuation", ";"):
            value = self.parse_expression()
        self.match("punctuation", ";")
        return ReturnStatement(value=value, location=location)

    def parse_function(self, location: QRLocation, reversible: bool = False) -> FunctionDef:
        self.expect("keyword", "fn")
        name = self.expect("identifier").text
        parameters: List[str] = []
        self.expect("punctuation", "(")
        while not self.check("punctuation", ")"):
            parameter = self.expect("identifier").text
            if self.match("punctuation", ":"):
                self.expect("identifier")
            parameters.append(parameter)
            if not self.match("punctuation", ","):
                break
        self.expect("punctuation", ")")
        # An optional return-type annotation, which is checked for sanity
        # but does not change the runtime behaviour.
        if self.match("punctuation", "->"):
            return_type = self.expect("identifier").text
            if return_type not in ("Int", "Rational", "Float", "Bool", "Complex", "Symbol", "Vector", "Qubit"):
                raise QRLanguageError(
                    f"unknown return type {return_type!r}", location
                )
        body = self.parse_block()
        return FunctionDef(
            name=name,
            parameters=parameters,
            body=body,
            reversible=reversible,
            location=location,
        )

    def parse_block(self) -> List[Statement]:
        self.expect("punctuation", "{")
        statements: List[Statement] = []
        while not self.check("punctuation", "}"):
            if self.check("end"):
                raise QRLanguageError("the block is not closed", self.location())
            statements.append(self.parse_statement())
        self.expect("punctuation", "}")
        return statements

    def parse_fusion(self, location: QRLocation) -> FusionStatement:
        self.expect("keyword", "fuse")
        left = self.expect("identifier").text
        self.expect("punctuation", ",")
        right = self.expect("identifier").text
        name = ""
        reversible = True
        if self.match("identifier", "as"):
            name = self.expect("identifier").text
        if self.match("identifier", "reversible"):
            reversible = True
        elif self.match("identifier", "irreversible"):
            reversible = False
        self.match("punctuation", ";")
        return FusionStatement(
            left=left, right=right, name=name, reversible=reversible, location=location
        )

    def parse_agent(self, location: QRLocation) -> AgentProgram:
        self.expect("keyword", "agent")
        name = self.expect("identifier").text
        target = None
        steps: List[str] = []
        if self.match("punctuation", "{"):
            while not self.check("punctuation", "}"):
                if self.match("identifier", "on"):
                    target = self.parse_expression()
                    continue
                if self.match("identifier", "step"):
                    steps.append(self.expect("string").value)
                    continue
                raise QRLanguageError(
                    "an agent body may contain 'on' and 'step'", self.location()
                )
            self.expect("punctuation", "}")
        self.match("punctuation", ";")
        return AgentProgram(
            agent=name, target=target, steps=steps, location=location
        )

    def parse_if(self, location: QRLocation) -> IfStatement:
        self.expect("keyword", "if")
        condition = self.parse_expression()
        then_body = self.parse_block()
        else_body: List[Statement] = []
        if self.match("keyword", "else"):
            else_body = self.parse_block()
        return IfStatement(
            condition=condition,
            then_body=then_body,
            else_body=else_body,
            location=location,
        )

    def parse_for(self, location: QRLocation) -> ForStatement:
        self.expect("keyword", "for")
        name = self.expect("identifier").text
        if not self.match("keyword", "in"):
            raise QRLanguageError("a 'for' loop needs 'in'", location)
        count = self.parse_expression()
        body = self.parse_block()
        return ForStatement(name=name, count=count, body=body, location=location)

    def parse_while(self, location: QRLocation) -> WhileStatement:
        self.expect("keyword", "while")
        condition = self.parse_expression()
        body = self.parse_block()
        return WhileStatement(condition=condition, body=body, location=location)

    def parse_import(self, location: QRLocation) -> ImportStatement:
        self.expect("keyword", "import")
        module = self.expect("identifier").text
        while self.match("punctuation", "."):
            module += "." + self.expect("identifier").text
        alias = None
        if self.match("keyword", "as"):
            alias = self.expect("identifier").text
        self.match("punctuation", ";")
        return ImportStatement(module=module, alias=alias, location=location)

    # -- expressions -------------------------------------------------------
    def parse_expression(self) -> Any:
        return self.parse_or()

    def parse_or(self) -> Any:
        left = self.parse_and()
        while self.check("punctuation", "||") or self.check("keyword", "or"):
            operator = self.advance().text
            right = self.parse_and()
            left = Binary(operator="or", left=left, right=right, location=self.location_of(self.current))
        return left

    def parse_and(self) -> Any:
        left = self.parse_comparison()
        while self.check("punctuation", "&&") or self.check("keyword", "and"):
            operator = self.advance().text
            right = self.parse_comparison()
            left = Binary(operator="and", left=left, right=right, location=self.location_of(self.current))
        return left

    def parse_comparison(self) -> Any:
        left = self.parse_additive()
        while self.check("punctuation", "==") or self.check("punctuation", "!=") or self.check(
            "punctuation", "<"
        ) or self.check("punctuation", ">") or self.check("punctuation", "<=") or self.check(
            "punctuation", ">="
        ):
            operator = self.advance().text
            right = self.parse_additive()
            left = Binary(operator=operator, left=left, right=right, location=self.location_of(self.current))
        return left

    def parse_additive(self) -> Any:
        left = self.parse_multiplicative()
        while self.check("punctuation", "+") or self.check("punctuation", "-"):
            operator = self.advance().text
            right = self.parse_multiplicative()
            left = Binary(operator=operator, left=left, right=right, location=self.location_of(self.current))
        return left

    def parse_multiplicative(self) -> Any:
        left = self.parse_power()
        while self.check("punctuation", "*") or self.check("punctuation", "/") or self.check(
            "punctuation", "%"
        ):
            operator = self.advance().text
            right = self.parse_power()
            left = Binary(operator=operator, left=left, right=right, location=self.location_of(self.current))
        return left

    def parse_power(self) -> Any:
        base = self.parse_unary()
        if self.check("punctuation", "^"):
            self.advance()
            exponent = self.parse_power()
            return Binary(operator="^", left=base, right=exponent, location=self.location_of(self.current))
        return base

    def parse_unary(self) -> Any:
        if self.check("punctuation", "-"):
            location = self.location()
            self.advance()
            return Unary(operator="-", operand=self.parse_unary(), location=location)
        if self.check("punctuation", "+"):
            location = self.location()
            self.advance()
            return Unary(operator="+", operand=self.parse_unary(), location=location)
        if self.check("keyword", "not"):
            location = self.location()
            self.advance()
            return Unary(operator="not", operand=self.parse_unary(), location=location)
        return self.parse_postfix()

    def parse_postfix(self) -> Any:
        expression = self.parse_primary()
        while True:
            if self.check("punctuation", "["):
                location = self.location()
                self.advance()
                index = self.parse_expression()
                self.expect("punctuation", "]")
                expression = Index(target=expression, index=index, location=location)
                continue
            if self.check("punctuation", "."):
                location = self.location()
                self.advance()
                name = self.expect("identifier").text
                expression = Member(target=expression, name=name, location=location)
                continue
            if self.check("punctuation", "("):
                location = self.location()
                self.advance()
                arguments: List[Any] = []
                while not self.check("punctuation", ")"):
                    arguments.append(self.parse_expression())
                    if not self.match("punctuation", ","):
                        break
                self.expect("punctuation", ")")
                expression = Call(
                    callee=expression, arguments=arguments, location=location
                )
                continue
            break
        return expression

    def parse_primary(self) -> Any:
        token = self.current
        location = self.location_of(token)

        if token.kind == "int":
            self.advance()
            return Literal(value=token.value, literal_kind="int", location=location)
        if token.kind == "rational":
            self.advance()
            return Literal(value=token.value, literal_kind="rational", location=location)
        if token.kind == "float":
            self.advance()
            return Literal(value=token.value, literal_kind="float", location=location)
        if token.kind == "string":
            self.advance()
            return Literal(value=token.value, literal_kind="string", location=location)
        if token.kind == "keyword" and token.text in ("true", "false"):
            self.advance()
            return Literal(value=token.text == "true", literal_kind="bool", location=location)
        if token.kind == "identifier":
            self.advance()
            return Identifier(name=token.text, location=location)
        if token.kind == "punctuation" and token.text == "(":
            self.advance()
            expression = self.parse_expression()
            self.expect("punctuation", ")")
            return expression
        if token.kind == "punctuation" and token.text == "[":
            self.advance()
            items: List[Any] = []
            while not self.check("punctuation", "]"):
                items.append(self.parse_expression())
                if not self.match("punctuation", ","):
                    break
            self.expect("punctuation", "]")
            return _ListLiteral(items, location)
        raise QRLanguageError(
            f"unexpected token {token.text!r} in an expression", location
        )


class _ListLiteral:
    """A list literal, represented as a call to the builtin ``vector``."""

    def __init__(self, items: List[Any], location: QRLocation) -> None:
        self.items = items
        self.location = location
        self.arguments = items

    def describe(self) -> Any:
        return {"kind": "list", "items": len(self.items)}


def _literal_int(expression: Any) -> int:
    """Read an integer from a literal expression."""
    if isinstance(expression, Literal) and expression.literal_kind == "int":
        return int(expression.value)
    raise QRLanguageError(
        "a register needs a literal integer count", getattr(expression, "location", None)
    )


def parse(source: str, filename: str = "<source>") -> Program:
    """Parse source text into a program."""
    tokens = tokenize(source, filename)
    return Parser(tokens, filename).parse_program()