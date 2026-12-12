"""Capability 05 -- agentic equation evolution.

An agent may propose that a mathematical expression should be written
differently: expanded, factored, collected, or rewritten using an identity.
The proposal is not trusted.  Every transformation must be validated against
an **independent reference implementation** before it is accepted, and the
validation is recorded so that a later reader can see what was checked.

The module offers two kinds of transformation:

*Structural*
    Rewriting the same expression into a different but equivalent shape --
    expansion, collection of like terms, factorisation.

*Identity-based*
    Applying a named identity such as ``sin^2 + cos^2 = 1`` or
    ``log(ab) = log a + log b``.

Two independent checks are applied to every candidate:

1. **Numeric spot checks** -- the two forms are evaluated at random points
   and compared.  This catches an identity that was misremembered.
2. **Symbolic proof** -- the difference of the two forms is simplified and
   shown to be zero.  This is a proof, not a sample.

A transformation that fails the numeric check is *rejected*, whatever the
symbolic engine says.  A transformation that passes the numeric check but
cannot be proved is *accepted with evidence*, and the record says so.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import symbolic as sym
from .errors import VerificationError

__all__ = [
    "Transformation",
    "EquationEvolution",
    "IDENTITIES",
    "apply_identity",
]


#: Named identities the agents may apply, with their pattern and replacement.
IDENTITIES: Dict[str, Tuple[str, str, str]] = {
    "pythagorean": ("sin(x)^2 + cos(x)^2", "1", "sin^2 + cos^2 = 1"),
    "log_product": ("log(x * y)", "log(x) + log(y)", "log(ab) = log a + log b"),
    "difference_of_squares": ("x^2 - y^2", "(x - y) * (x + y)", "a^2 - b^2"),
    "difference_of_cubes": (
        "x^3 - y^3",
        "(x - y) * (x^2 + x * y + y^2)",
        "a^3 - b^3",
    ),
    "exp_sum": ("exp(a) * exp(b)", "exp(a + b)", "e^a e^b = e^(a+b)"),
    "double_angle": ("cos(2 * x)", "2 * cos(x)^2 - 1", "the cosine double angle"),
}


def apply_identity(
    expression: sym.Expr,
    name: str,
) -> Optional[sym.Expr]:
    """Apply a named identity to an expression, if it applies.

    The identity is applied by *matching*: the pattern is parsed into the
    same DAG the expression lives in, and the two are compared structurally.
    A pattern that does not occur leaves the expression unchanged.
    """
    if name not in IDENTITIES:
        raise KeyError(f"no identity named {name!r}")
    pattern_text, replacement_text, _ = IDENTITIES[name]
    try:
        pattern = sym.parse(pattern_text)
        replacement = sym.parse(replacement_text)
    except Exception:
        return None
    # The identity only applies if its pattern actually occurs in the
    # expression.  An identity that does not apply is reported as "did not
    # apply" rather than as a rewrite that changed nothing.
    if not _contains(expression, pattern):
        return None
    return _match_and_replace(expression, pattern, replacement)


def _contains(node: sym.Expr, pattern: sym.Expr) -> bool:
    """True when ``pattern`` occurs anywhere inside ``node``."""
    if node == pattern:
        return True
    return any(_contains(child, pattern) for child in node.args)


def _match_and_replace(
    node: sym.Expr,
    pattern: sym.Expr,
    replacement: sym.Expr,
) -> sym.Expr:
    """Rewrite every occurrence of ``pattern`` in ``node``."""
    if node == pattern:
        return replacement
    if not node.args:
        return node
    children = [
        _match_and_replace(child, pattern, replacement) for child in node.args
    ]
    rebuilt = sym.Expr(node.op, tuple(children), node.value, node.name)
    return sym.simplify(rebuilt)


@dataclass
class Transformation:
    """One proposed rewrite and the evidence for it."""

    identifier: str
    kind: str
    source: str
    target: str
    equivalent: bool
    proved: bool
    max_numeric_error: float
    samples: int
    accepted: bool
    reason: str = ""
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "id": self.identifier,
            "kind": self.kind,
            "source": self.source,
            "target": self.target,
            "equivalent": self.equivalent,
            "proved": self.proved,
            "max_numeric_error": self.max_numeric_error,
            "samples": self.samples,
            "accepted": self.accepted,
            "reason": self.reason,
            "detail": dict(self.detail),
        }


class EquationEvolution:
    """Evolves an equation into equivalent forms, with verification."""

    def __init__(self, samples: int = 64, seed: int = 20240) -> None:
        self.samples = int(samples)
        self.seed = int(seed)
        self.transformations: List[Transformation] = []
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"evolution-{self._counter:04d}"

    # -- the checks --------------------------------------------------------
    def numeric_agreement(
        self,
        left: sym.Expr,
        right: sym.Expr,
        variables: Optional[Sequence[str]] = None,
    ) -> Tuple[bool, float]:
        """Compare two expressions at random points.

        The comparison is on *values*, not on strings: two different-looking
        expressions that agree everywhere are recognised as equal.

        A point at which an expression cannot be evaluated -- the logarithm
        of a negative number, say -- is outside the domain of that
        expression and is therefore *not* evidence either way.  Such points
        are skipped.  A comparison in which no point could be evaluated
        produces no evidence at all, and is reported as a disagreement.
        """
        names = list(variables) if variables else left.variables()
        if not names:
            try:
                first = sym.evaluate(left, {})
                second = sym.evaluate(right, {})
            except Exception:
                return False, float("inf")
            error = abs(first - second)
            return bool(error < 1e-9), float(error)
        rng = random.Random(self.seed)
        worst = 0.0
        compared = 0
        for _ in range(self.samples):
            bindings = {
                name: rng.uniform(-3.0, 3.0) for name in names
            }
            try:
                first = sym.evaluate(left, bindings)
                second = sym.evaluate(right, bindings)
            except Exception:
                # Outside the domain of one of the expressions: no evidence.
                continue
            if not (math.isfinite(first) and math.isfinite(second)):
                continue
            compared += 1
            worst = max(worst, abs(first - second))
        if compared == 0:
            return False, float("inf")
        return bool(worst < 1e-9), float(worst)

    def prove(self, left: sym.Expr, right: sym.Expr) -> bool:
        """Try to prove the two expressions identical."""
        try:
            return bool(sym.prove_equal(left, right))
        except Exception:
            return False

    # -- the transformations ------------------------------------------------
    def propose(
        self,
        expression: sym.Expr,
        kind: str = "expand",
        name: Optional[str] = None,
    ) -> Transformation:
        """Propose one rewrite of ``expression`` and validate it."""
        source = sym.to_text(sym.simplify(expression))
        target_expr: Optional[sym.Expr] = None
        detail: Dict[str, Any] = {}
        if kind == "expand":
            target_expr = self._expand(expression)
            detail["method"] = "distributive expansion"
        elif kind == "identity":
            if name is None:
                raise ValueError("an identity transformation needs a name")
            target_expr = apply_identity(expression, name)
            detail["identity"] = name
            detail["statement"] = IDENTITIES[name][2]
        elif kind == "simplify":
            target_expr = sym.simplify(expression)
            detail["method"] = "canonical simplification"
        else:
            raise ValueError(f"unknown transformation kind {kind!r}")

        if target_expr is None:
            transformation = Transformation(
                identifier=self._next_id(),
                kind=kind,
                source=source,
                target=source,
                equivalent=True,
                proved=True,
                max_numeric_error=0.0,
                samples=0,
                accepted=False,
                reason="the transformation did not apply to this expression",
                detail=detail,
            )
            self.transformations.append(transformation)
            return transformation

        target = sym.to_text(sym.simplify(target_expr))
        agreed, error = self.numeric_agreement(expression, target_expr)
        proved = self.prove(expression, target_expr)
        if not agreed:
            reason = (
                f"the numeric check failed (maximum error {error:.3e}); the "
                "rewrite was rejected"
            )
            accepted = False
        elif proved:
            reason = "proved symbolically and confirmed numerically"
            accepted = True
        else:
            reason = (
                "confirmed numerically but not proved symbolically; accepted "
                "with numeric evidence only"
            )
            accepted = True
        transformation = Transformation(
            identifier=self._next_id(),
            kind=kind,
            source=source,
            target=target,
            equivalent=agreed,
            proved=proved,
            max_numeric_error=error,
            samples=self.samples,
            accepted=accepted,
            reason=reason,
            detail=detail,
        )
        self.transformations.append(transformation)
        return transformation

    def _expand(self, expression: sym.Expr) -> sym.Expr:
        """Distribute every product over a sum."""
        if expression.op == "add":
            return sym.add(
                self._expand(expression.args[0]), self._expand(expression.args[1])
            )
        if expression.op == "mul":
            left = expression.args[0]
            right = expression.args[1]
            if left.op == "add":
                return sym.add(
                    sym.mul(left.args[0], right),
                    sym.mul(left.args[1], right),
                )
            if right.op == "add":
                return sym.add(
                    sym.mul(left, right.args[0]),
                    sym.mul(left, right.args[1]),
                )
        return expression

    def evolve(
        self,
        expression: sym.Expr,
        transformations: Optional[Sequence[str]] = None,
    ) -> List[Transformation]:
        """Apply a sequence of transformations, stopping at the first failure.

        A transformation is named either by its kind (``"expand"``) or by
        its kind and the identity it uses (``"identity:pythagorean"``).
        """
        results: List[Transformation] = []
        current = expression
        for entry in transformations or ["expand"]:
            kind, _, identity = str(entry).partition(":")
            transformation = self.propose(current, kind, identity or None)
            results.append(transformation)
            if not transformation.accepted:
                break
            current = sym.parse(transformation.target)
        return results

    def describe(self) -> Dict[str, Any]:
        return {
            "transformations": [t.describe() for t in self.transformations],
            "accepted": sum(1 for t in self.transformations if t.accepted),
            "rejected": sum(1 for t in self.transformations if not t.accepted),
            "available_identities": sorted(IDENTITIES),
        }