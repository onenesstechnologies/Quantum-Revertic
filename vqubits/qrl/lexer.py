"""The lexer for the Quantum Revertic language.

The lexer turns source text into a stream of tokens.  It is a hand-written
scanner rather than a regular expression, because the language distinguishes
an *exact rational* (``3/4``) from a division, and that distinction has to
be made at the token level.

Comments start with ``//`` and run to the end of the line.  Strings are
written with double quotes and support the usual backslash escapes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from .errors import QRLanguageError, QRLocation

__all__ = ["Token", "tokenize", "KEYWORDS"]


#: The reserved words of the language.
KEYWORDS = frozenset(
    {
        "fn",
        "return",
        "let",
        "const",
        "register",
        "qubit",
        "gate",
        "measure",
        "fuse",
        "agent",
        "program",
        "if",
        "else",
        "for",
        "in",
        "while",
        "true",
        "false",
        "and",
        "or",
        "not",
        "import",
        "as",
        "from",
        "reversible",
    }
)


@dataclass(frozen=True)
class Token:
    """One lexical token."""

    kind: str
    text: str
    line: int
    column: int
    value: Any = None

    def describe(self) -> Dict[str, Any]:
        return {
            "kind": self.kind,
            "text": self.text,
            "line": self.line,
            "column": self.column,
        }

    def __str__(self) -> str:
        return self.text


_PUNCTUATION = (
    "->",
    "==",
    "!=",
    "<=",
    ">=",
    "&&",
    "||",
    "+",
    "-",
    "*",
    "/",
    "%",
    "^",
    "=",
    "<",
    ">",
    "(",
    ")",
    "{",
    "}",
    "[",
    "]",
    ",",
    ";",
    ":",
    ".",
    "@",
    "#",
)


def _is_identifier_start(character: str) -> bool:
    return character.isalpha() or character == "_"


def _is_identifier_part(character: str) -> bool:
    return character.isalnum() or character == "_"


def tokenize(source: str, filename: str = "<source>") -> List[Token]:
    """Turn source text into a list of tokens.

    The scanner is strict: an unterminated string, an unknown character or
    a malformed number raises :class:`QRLanguageError` with the position of
    the offending character.
    """
    tokens: List[Token] = []
    index = 0
    line = 1
    column = 1
    length = len(source)

    def position() -> QRLocation:
        return QRLocation(line=line, column=column, filename=filename)

    def advance(count: int) -> str:
        nonlocal index, line, column
        taken = source[index : index + count]
        for character in taken:
            if character == "\n":
                line += 1
                column = 1
            else:
                column += 1
        index += count
        return taken

    while index < length:
        character = source[index]

        if character in " \t\r\n":
            advance(1)
            continue

        if source.startswith("//", index):
            while index < length and source[index] != "\n":
                advance(1)
            continue

        if character == '"':
            start = position()
            advance(1)
            pieces: List[str] = []
            while True:
                if index >= length:
                    raise QRLanguageError("the string is not terminated", start)
                current = source[index]
                if current == '"':
                    advance(1)
                    break
                if current == "\\":
                    advance(1)
                    if index >= length:
                        raise QRLanguageError("the string is not terminated", start)
                    escape = advance(1)
                    pieces.append(
                        {
                            "n": "\n",
                            "t": "\t",
                            "r": "\r",
                            "\\": "\\",
                            '"': '"',
                        }.get(escape, escape)
                    )
                    continue
                pieces.append(advance(1))
            tokens.append(
                Token("string", "".join(pieces), start.line, start.column, "".join(pieces))
            )
            continue

        if character.isdigit():
            start = position()
            digits = advance(1)
            while index < length and source[index].isdigit():
                digits += advance(1)
            # An exact rational is a run of digits, a slash and another run
            # of digits, with no whitespace around the slash.
            if (
                index + 1 < length
                and source[index] == "/"
                and source[index + 1].isdigit()
            ):
                advance(1)
                denominator = advance(1)
                while index < length and source[index].isdigit():
                    denominator += advance(1)
                from fractions import Fraction

                value = Fraction(int(digits), int(denominator))
                tokens.append(
                    Token("rational", f"{digits}/{denominator}", start.line, start.column, value)
                )
                continue
            if index < length and source[index] == "." and index + 1 < length and source[index + 1].isdigit():
                advance(1)
                fraction = advance(1)
                while index < length and source[index].isdigit():
                    fraction += advance(1)
                tokens.append(
                    Token("float", f"{digits}.{fraction}", start.line, start.column, float(f"{digits}.{fraction}"))
                )
                continue
            tokens.append(Token("int", digits, start.line, start.column, int(digits)))
            continue

        if _is_identifier_start(character):
            start = position()
            name = advance(1)
            while index < length and _is_identifier_part(source[index]):
                name += advance(1)
            if name in KEYWORDS:
                tokens.append(Token("keyword", name, start.line, start.column, name))
            else:
                tokens.append(Token("identifier", name, start.line, start.column, name))
            continue

        for punctuation in _PUNCTUATION:
            if source.startswith(punctuation, index):
                start = position()
                advance(len(punctuation))
                tokens.append(
                    Token("punctuation", punctuation, start.line, start.column, punctuation)
                )
                break
        else:
            raise QRLanguageError(f"unexpected character {character!r}", position())

    tokens.append(Token("end", "", line, column, None))
    return tokens