"""Symbolic mathematics engine for V-Qubits.

A V-Qubit state may describe a *family* of states parameterised by continuous
variables.  Enumerating the members of such a family is exponential; describing
it symbolically costs a handful of nodes.  This module is that description
mechanism.

The engine is a small, dependency-free expression DAG with exact rational-ish
real arithmetic (``float`` leaves), conservative simplification (never lossy),
reverse-mode-free forward differentiation, and identity proofs.

Everything is exact in the sense that matters: ``prove_equal`` returns ``True``
only when the difference of the two expressions provably vanishes, and
``check_equal`` returns a *numerical* verdict plus the observed error so the
caller can see the evidence.

Optional SymPy interoperability is provided through ``to_sympy``/``from_sympy``
and is only used when SymPy happens to be installed.
"""

from __future__ import annotations

import cmath

import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .errors import UnsupportedOperation

__all__ = [
    "Expr",
    "ComplexExpr",
    "const",
    "var",
    "add",
    "sub",
    "mul",
    "div",
    "neg",
    "pow_",
    "exp_",
    "sin_",
    "cos_",
    "log_",
    "sqrt_",
    "simplify",
    "is_zero",
    "expr_equal",
    "prove_equal",
    "check_equal",
    "diff",
    "evaluate",
    "cconst",
    "cvar",
    "cadd",
    "csub",
    "cmul",
    "cscale",
    "cexp",
    "cconj",
    "cabs2",
    "csimplify",
    "cvalue",
    "solve_linear",
    "to_sympy",
    "from_sympy",
    "parse",
    "to_text",
]


# ---------------------------------------------------------------------------
# Real expression DAG
# ---------------------------------------------------------------------------


class Expr:
    """A node of the symbolic expression DAG.

    Nodes are immutable and hashable, so they can be used as dictionary keys
    and de-duplicated in the DAG.  The node kinds are ``num`` (a constant),
    ``var`` (a named real parameter) and the operator kinds ``add``, ``mul``,
    ``pow``, ``exp``, ``sin``, ``cos``, ``log``, ``sqrt``.
    """

    __slots__ = ("op", "args", "value", "name")

    def __init__(
        self,
        op: str,
        args: Tuple["Expr", ...] = (),
        value: float = 0.0,
        name: str = "",
    ) -> None:
        self.op = op
        self.args = args
        self.value = value
        self.name = name

    # -- predicates --------------------------------------------------------
    @property
    def is_const(self) -> bool:
        return self.op == "num"

    @property
    def is_zero(self) -> bool:
        return self.op == "num" and self.value == 0.0

    @property
    def is_one(self) -> bool:
        return self.op == "num" and self.value == 1.0

    # -- dunder ------------------------------------------------------------
    def __repr__(self) -> str:
        if self.op == "num":
            return f"num({self.value!r})"
        if self.op == "var":
            return self.name
        return f"{self.op}({', '.join(repr(a) for a in self.args)})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Expr):
            return NotImplemented
        return (
            self.op == other.op
            and self.name == other.name
            and self.value == other.value
            and self.args == other.args
        )

    def __hash__(self) -> int:
        return hash((self.op, self.name, self.value, self.args))

    # -- traversal ---------------------------------------------------------
    def children(self) -> Tuple["Expr", ...]:
        return self.args

    def variables(self) -> List[str]:
        """Names of the free variables, in sorted order."""
        seen: set = set()
        stack = [self]
        while stack:
            node = stack.pop()
            if node.op == "var":
                seen.add(node.name)
            else:
                stack.extend(node.args)
        return sorted(seen)

    def node_count(self) -> int:
        """Number of distinct nodes in the DAG rooted at ``self``."""
        seen: set = set()
        stack = [self]
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            stack.extend(node.args)
        return len(seen)


def _cexp(value: Any) -> Any:
    """``exp`` that also accepts a complex argument (defect D8).

    ``math.exp`` raises ``TypeError`` on a complex value, so a phase written
    as ``exp(i*theta)`` -- which is how a rotation is written -- used to fail
    inside the engine.  ``cmath.exp`` handles both kinds of argument; the
    result is returned as a real number whenever the imaginary part is zero,
    so a caller that expects a float keeps getting one.
    """
    result = cmath.exp(complex(value))
    if result.imag == 0.0:
        return float(result.real)
    return complex(result)


def _literal(token: Any) -> Any:
    """Read a numeric literal without losing precision (defect D4).

    A literal made only of digits is kept as a Python ``int``, which is
    arbitrary precision, so ``2**256 - 1`` survives a parse-and-print round
    trip byte for byte.  A literal with a point or an exponent is a float by
    definition; it is refused rather than rounded when the float cannot hold
    it at all, because silent rounding is what turned ``...993`` into
    ``...992.0``.
    """
    text = str(token).strip()
    try:
        return int(text)
    except ValueError:
        pass
    value = float(text)
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError(f"the literal {text!r} cannot be represented")
    return value


def const(value: Any) -> Expr:
    """A constant leaf.

    Integers are stored as integers instead of being coerced to ``float``,
    because a 256-bit integer does not survive that coercion (defect D4).
    """
    if isinstance(value, bool):
        value = int(value)
    if isinstance(value, int):
        return Expr("num", value=int(value))
    return Expr("num", value=float(value))


def var(name: str) -> Expr:
    """A named real parameter."""
    return Expr("var", name=str(name))


def add(a: Expr, b: Expr) -> Expr:
    return Expr("add", (a, b))


def sub(a: Expr, b: Expr) -> Expr:
    return Expr("add", (a, mul(const(-1), b)))


def mul(a: Expr, b: Expr) -> Expr:
    return Expr("mul", (a, b))


def neg(a: Expr) -> Expr:
    return mul(const(-1), a)


def div(a: Expr, b: Expr) -> Expr:
    return Expr("mul", (a, Expr("pow", (b, const(-1)))))


def pow_(a: Expr, b: Expr) -> Expr:
    return Expr("pow", (a, b))


def mod(a: Expr, b: Expr) -> Expr:
    """``a`` reduced modulo ``b`` (defect D24, upgrade U5).

    The parser used to drop ``%`` entirely, so ``(x*y) % p`` became
    ``(x*y) p`` and failed on a token the caller never wrote.  A modular
    expression is the natural way to write an elliptic-curve law, so the
    node is first class: it evaluates, it prints, and it survives a
    round trip through :func:`parse` and :func:`to_text`.
    """
    return Expr("mod", (a, b))


def exp_(a: Expr) -> Expr:
    return Expr("exp", (a,))


def sin_(a: Expr) -> Expr:
    return Expr("sin", (a,))


def cos_(a: Expr) -> Expr:
    return Expr("cos", (a,))


def log_(a: Expr) -> Expr:
    return Expr("log", (a,))


def sqrt_(a: Expr) -> Expr:
    return Expr("sqrt", (a,))


# ---------------------------------------------------------------------------
# Simplification
# ---------------------------------------------------------------------------


def _sort_key(node: Expr) -> Tuple[str, str, float, str]:
    """Total order used to canonicalise commutative operands."""
    return (node.op, node.name, node.value, repr(node.args))


def _poly_terms(node: Expr) -> Optional[List[Tuple[float, Tuple[Expr, ...]]]]:
    """Expand ``node`` into a list of ``(coefficient, factors)`` terms.

    Returns ``None`` when the expression is not a polynomial in its
    parameters, in which case the caller falls back to the generic
    canonicalisation.
    """
    if node.op == "num":
        return [(node.value, ())]
    if node.op == "var":
        return [(1, (node,))]
    if node.op == "add":
        out: List[Tuple[float, Tuple[Expr, ...]]] = []
        for argument in node.args:
            terms = _poly_terms(argument)
            if terms is None:
                return None
            out.extend(terms)
        return out
    if node.op == "mul":
        out = [(1, ())]
        for argument in node.args:
            terms = _poly_terms(argument)
            if terms is None:
                return None
            combined: List[Tuple[float, Tuple[Expr, ...]]] = []
            for coefficient, factors in out:
                for other_coefficient, other_factors in terms:
                    combined.append(
                        (
                            coefficient * other_coefficient,
                            tuple(sorted(factors + other_factors, key=_sort_key)),
                        )
                    )
            out = combined
        return out
    if node.op == "pow":
        base, exponent = node.args
        if not exponent.is_const:
            return None
        value = float(exponent.value)
        if value != int(value) or not 0 <= value <= 8:
            return None
        terms = _poly_terms(base)
        if terms is None:
            return None
        out = [(1, ())]
        for _ in range(int(value)):
            combined = []
            for coefficient, factors in out:
                for other_coefficient, other_factors in terms:
                    combined.append(
                        (
                            coefficient * other_coefficient,
                            tuple(sorted(factors + other_factors, key=_sort_key)),
                        )
                    )
            out = combined
        return out
    return None


def _rebuild(terms: List[Tuple[float, Tuple[Expr, ...]]]) -> Expr:
    """Rebuild an expression from its canonical terms."""
    pieces: List[Expr] = []
    for coefficient, factors in terms:
        if not factors:
            pieces.append(const(coefficient))
            continue
        product = factors[0]
        for factor in factors[1:]:
            product = Expr("mul", (product, factor))
        if coefficient != 1:
            product = Expr("mul", (const(coefficient), product))
        pieces.append(product)
    if not pieces:
        return const(0.0)
    if len(pieces) == 1:
        return pieces[0]
    return Expr("add", tuple(pieces))


def simplify(expr: Expr) -> Expr:
    """Return a canonical form of ``expr``.

    Polynomials are normalised into a sum of products with like terms
    collected, so that ``x + 1`` and ``1 + x`` -- and ``(x + 1) - (1 + x)``
    and ``x * x`` and ``x ^ 2`` -- all collapse to the same expression.  That
    is what makes :func:`prove_equal` a sound identity test rather than a
    syntactic one.

    No rewrite changes the value of the expression.
    """
    if expr.op in ("num", "var"):
        return expr

    args = [simplify(a) for a in expr.args]

    if expr.op in ("add", "mul", "pow"):
        terms = _poly_terms(Expr(expr.op, tuple(args), expr.value, expr.name))
        if terms is not None:
            collected: Dict[Tuple[Expr, ...], Any] = {}
            for coefficient, factors in terms:
                collected[factors] = collected.get(factors, 0) + coefficient
            kept = [(c, f) for f, c in collected.items() if c != 0]
            if not kept:
                return const(0)
            kept.sort(key=lambda item: _sort_key(item[1][0]) if item[1] else ("num", "", 0.0, ""))
            return _rebuild(kept)

    if expr.op == "exp":
        (a,) = args
        if a.is_zero:
            return const(1.0)
        if a.is_const:
            try:
                return const(_cexp(a.value))
            except OverflowError:
                return Expr("exp", (a,))
        return Expr("exp", (a,))

    if expr.op == "mod":
        value, modulus = args
        # mod(mod(x, p), p) is mod(x, p): the inner reduction already made the
        # value smaller than p, so the outer one cannot change it (defect D28).
        if value.op == "mod" and value.args[1] == modulus:
            return simplify(Expr("mod", (value.args[0], modulus)))
        if modulus.is_const and modulus.value == 0:
            return Expr("mod", (value, modulus))
        if value.is_const and modulus.is_const:
            # Integer residues stay integers: a 256-bit modulus does not
            # survive a trip through float, and neither does a residue.
            if isinstance(value.value, int) and isinstance(modulus.value, int):
                return const(value.value % modulus.value)
            try:
                return const(float(value.value) % float(modulus.value))
            except (ValueError, ZeroDivisionError, OverflowError):
                return Expr("mod", (value, modulus))
        return Expr("mod", (value, modulus))

    if expr.op in ("sin", "cos", "log", "sqrt"):
        (a,) = args
        if a.is_const:
            try:
                if expr.op == "sin":
                    return const(math.sin(a.value))
                if expr.op == "cos":
                    return const(math.cos(a.value))
                if expr.op == "log":
                    if a.value <= 0.0:
                        return Expr("log", (a,))
                    return const(math.log(a.value))
                if a.value < 0.0:
                    return Expr("sqrt", (a,))
                return const(math.sqrt(a.value))
            except (ValueError, OverflowError):
                pass
        if expr.op == "sqrt" and a.is_one:
            return const(1.0)
        return Expr(expr.op, (a,))

    return Expr(expr.op, tuple(args))


def is_zero(expr: Expr) -> bool:
    """True when ``expr`` provably evaluates to zero."""
    return simplify(expr).is_zero


def expr_equal(a: Expr, b: Expr) -> bool:
    """Canonical-form equality; sound but not complete."""
    return simplify(a) == simplify(b)


def prove_equal(a: Expr, b: Expr) -> bool:
    """True only when ``a - b`` provably vanishes.

    This is the *proof* helper: it never returns ``True`` on numerical
    evidence alone.  Two expressions whose canonical forms are identical are
    identical, which is checked first; the difference test is the fallback
    for the cases the canonicaliser cannot reduce to a common form (for
    instance a modular expression, which is not a polynomial).
    """
    canonical_a = simplify(a)
    canonical_b = simplify(b)
    if canonical_a == canonical_b:
        return True
    return is_zero(sub(canonical_a, canonical_b))


def check_equal(
    a: Expr,
    b: Expr,
    bindings: Optional[Dict[str, float]] = None,
    samples: int = 8,
) -> Tuple[bool, float]:
    """Numerical cross-check of ``a == b``.

    Returns ``(agree, max_abs_error)``.  The verdict is numerical evidence,
    not a proof; use :func:`prove_equal` for that.
    """
    names = sorted(set(a.variables()) | set(b.variables()))
    if not names:
        env = dict(bindings or {})
        va = evaluate(a, env)
        vb = evaluate(b, env)
        return abs(va - vb) <= 1e-9, abs(va - vb)
    worst = 0.0
    agree = True
    base = dict(bindings or {})
    for i in range(samples):
        env = dict(base)
        for name in names:
            env[name] = 0.137 * (i + 1) + 0.011 * (hash(name) % 97)
        try:
            va = evaluate(a, env)
            vb = evaluate(b, env)
        except (KeyError, ValueError, OverflowError):
            continue
        err = abs(va - vb)
        worst = max(worst, err)
        if err > 1e-9:
            agree = False
    return agree, worst


def evaluate(expr: Expr, bindings: Optional[Dict[str, float]] = None) -> float:
    """Numerically evaluate a real expression."""
    env = bindings or {}
    node = simplify(expr)
    if node.op == "num":
        return node.value
    if node.op == "var":
        if node.name not in env:
            raise KeyError(f"unbound symbolic parameter: {node.name!r}")
        value = env[node.name]
        return value if isinstance(value, int) else float(value)
    if node.op == "add":
        # ``add`` and ``mul`` nodes may be *n-ary*: the canonicalisation in
        # :func:`simplify` rebuilds a sum of products as a single node with
        # many operands, so every operand has to be summed.  Reading only the
        # first two would silently drop the rest.
        total = 0
        for argument in node.args:
            total += evaluate(argument, env)
        return total
    if node.op == "mul":
        product = 1
        for argument in node.args:
            product *= evaluate(argument, env)
        return product
    if node.op == "pow":
        base = evaluate(node.args[0], env)
        exponent = evaluate(node.args[1], env)
        if isinstance(base, int) and isinstance(exponent, int) and exponent >= 0:
            # An integer power of an integer stays exact at any size.
            return base ** exponent
        return float(math.pow(base, exponent))
    if node.op == "exp":
        return _cexp(evaluate(node.args[0], env))
    if node.op == "sin":
        return math.sin(evaluate(node.args[0], env))
    if node.op == "cos":
        return math.cos(evaluate(node.args[0], env))
    if node.op == "log":
        value = evaluate(node.args[0], env)
        if value <= 0.0:
            raise ValueError("log of a non-positive value")
        return math.log(value)
    if node.op == "sqrt":
        value = evaluate(node.args[0], env)
        if value < 0.0:
            raise ValueError("sqrt of a negative value")
        return math.sqrt(value)
    if node.op == "mod":
        # Modular reduction is only defined on integers, and only a pair of
        # integers has an exact answer, so the exact path is taken whenever
        # both sides are integral and the float path otherwise.
        left = evaluate(node.args[0], env)
        right = evaluate(node.args[1], env)
        if isinstance(left, int) and isinstance(right, int):
            if right == 0:
                raise ZeroDivisionError("modulus of zero")
            return left % right
        return math.fmod(float(left), float(right))
    raise UnsupportedOperation(f"cannot evaluate operator {node.op!r}")


def diff(expr: Expr, name: str) -> Expr:
    """Symbolic derivative of ``expr`` with respect to the parameter ``name``."""
    node = simplify(expr)
    if node.op == "num":
        return const(0.0)
    if node.op == "var":
        return const(1.0) if node.name == name else const(0.0)
    if node.op == "add":
        # An ``add`` node may carry any number of operands, so the derivative
        # is the sum of the derivatives of all of them.
        total = const(0.0)
        for argument in node.args:
            total = add(total, diff(argument, name))
        return total
    if node.op == "mul":
        # The product rule generalised to any number of factors: the
        # derivative is the sum over each factor of that factor's derivative
        # times the product of the remaining factors.
        total = const(0.0)
        for index, argument in enumerate(node.args):
            others = const(1.0)
            for other_index, other in enumerate(node.args):
                if other_index != index:
                    others = mul(others, other)
            total = add(total, mul(diff(argument, name), others))
        return total
    if node.op == "pow":
        base, exponent = node.args
        if not exponent.is_const:
            raise UnsupportedOperation(
                "differentiation of a variable-exponent power is not supported"
            )
        power = pow_(base, const(exponent.value - 1.0))
        return mul(mul(const(exponent.value), power), diff(base, name))
    if node.op == "exp":
        return mul(exp_(node.args[0]), diff(node.args[0], name))
    if node.op == "sin":
        return mul(cos_(node.args[0]), diff(node.args[0], name))
    if node.op == "cos":
        return mul(const(-1.0), mul(sin_(node.args[0]), diff(node.args[0], name)))
    if node.op == "log":
        a = node.args[0]
        return mul(div(const(1.0), a), diff(a, name))
    if node.op == "sqrt":
        a = node.args[0]
        return mul(div(const(0.5), sqrt_(a)), diff(a, name))
    if node.op == "mod":
        # The derivative of a modular term is the derivative of its *lift*:
        # on any interval where ``a < b`` the reduction does not wrap, and
        # there ``(a mod b)`` is locally the identity in ``a``.  Naming that
        # rule is honest -- a modular expression is piecewise, and a
        # derivative that pretended otherwise would be a different kind of
        # wrong answer.
        numerator, modulus = node.args
        return mod(diff(numerator, name), modulus)
    raise UnsupportedOperation(f"cannot differentiate operator {node.op!r}")


# ---------------------------------------------------------------------------
# Complex symbolic amplitudes
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ComplexExpr:
    """A complex amplitude described symbolically.

    A complex amplitude is stored as a pair of real expressions rather than as
    a single node, because every quantum operation we support acts on the real
    and imaginary parts separately.  The pair is exactly what a symbolic state
    vector needs: a *continuous* family of amplitudes costs two expressions per
    free parameter instead of an enumeration of the family.
    """

    re: Expr
    im: Expr

    def __repr__(self) -> str:
        return f"ComplexExpr({self.re!r}, {self.im!r})"

    def variables(self) -> List[str]:
        return sorted(set(self.re.variables()) | set(self.im.variables()))

    def node_count(self) -> int:
        return self.re.node_count() + self.im.node_count()


def cconst(value: complex) -> ComplexExpr:
    """A constant complex amplitude."""
    return ComplexExpr(const(float(value.real)), const(float(value.imag)))


def cvar(name: str) -> ComplexExpr:
    """A named complex parameter."""
    return ComplexExpr(var(name), const(0.0))


def cadd(a: ComplexExpr, b: ComplexExpr) -> ComplexExpr:
    return ComplexExpr(add(a.re, b.re), add(a.im, b.im))


def csub(a: ComplexExpr, b: ComplexExpr) -> ComplexExpr:
    return ComplexExpr(sub(a.re, b.re), sub(a.im, b.im))


def cmul(a: ComplexExpr, b: ComplexExpr) -> ComplexExpr:
    return ComplexExpr(
        sub(mul(a.re, b.re), mul(a.im, b.im)),
        add(mul(a.re, b.im), mul(a.im, b.re)),
    )


def cscale(a: ComplexExpr, factor: float) -> ComplexExpr:
    """Multiply a complex amplitude by a real scalar."""
    return ComplexExpr(mul(const(float(factor)), a.re), mul(const(float(factor)), a.im))


def cexp(a: ComplexExpr) -> ComplexExpr:
    """Complex exponential ``exp(re) * (cos(im) + i sin(im))``."""
    mag = exp_(a.re)
    return ComplexExpr(mul(mag, cos_(a.im)), mul(mag, sin_(a.im)))


def cconj(a: ComplexExpr) -> ComplexExpr:
    return ComplexExpr(a.re, mul(const(-1.0), a.im))


def cabs2(a: ComplexExpr) -> Expr:
    """Squared modulus ``|a|^2`` as a real expression."""
    return add(mul(a.re, a.re), mul(a.im, a.im))


def csimplify(a: ComplexExpr) -> ComplexExpr:
    """Canonicalise both components."""
    return ComplexExpr(simplify(a.re), simplify(a.im))


def cvalue(a: ComplexExpr, bindings: Optional[Dict[str, float]] = None) -> complex:
    """Numerically evaluate a complex amplitude."""
    env = bindings or {}
    return complex(evaluate(a.re, env), evaluate(a.im, env))


def solve_linear(
    matrix: Sequence[Sequence[float]],
    rhs: Sequence[float],
) -> Optional[List[Fraction]]:
    """Solve a square linear system exactly over the rationals.

    Returns the solution as a list of :class:`~fractions.Fraction`, or ``None``
    when the system is singular.  Exact arithmetic matters here: a benchmark
    that claims an exact constraint solution should not be reporting a rounded
    floating point answer.
    """
    n = len(matrix)
    if n == 0:
        return []
    if any(len(row) != n for row in matrix):
        raise ValueError("the coefficient matrix must be square")
    if len(rhs) != n:
        raise ValueError("the right-hand side must match the matrix")
    aug = [
        [Fraction(row[j]).limit_denominator(10 ** 9) for j in range(n)]
        + [Fraction(rhs[i]).limit_denominator(10 ** 9)]
        for i, row in enumerate(matrix)
    ]
    for col in range(n):
        pivot = next((r for r in range(col, n) if aug[r][col] != 0), None)
        if pivot is None:
            return None
        aug[col], aug[pivot] = aug[pivot], aug[col]
        scale = aug[col][col]
        aug[col] = [value / scale for value in aug[col]]
        for r in range(n):
            if r == col:
                continue
            factor = aug[r][col]
            if factor == 0:
                continue
            aug[r] = [aug[r][c] - factor * aug[col][c] for c in range(n + 1)]
    return [aug[i][n] for i in range(n)]


def to_sympy(expr):
    """Convert to a SymPy expression (requires SymPy to be installed).

    Accepts either an :class:`Expr` or a string, which is passed to SymPy
    directly.
    """
    try:
        import sympy
    except ImportError as exc:
        raise UnsupportedOperation(
            "SymPy interoperability requires sympy to be installed"
        ) from exc

    if isinstance(expr, str):
        return sympy.sympify(expr)

    def rec(node: Expr):
        if node.op == "num":
            if isinstance(node.value, int):
                return sympy.Integer(node.value)
            return sympy.Float(node.value)
        if node.op == "var":
            return sympy.Symbol(node.name, real=True)
        if node.op == "add":
            # ``add`` and ``mul`` nodes may be n-ary, so every operand is
            # folded in rather than just the first two.
            total = rec(node.args[0])
            for argument in node.args[1:]:
                total = total + rec(argument)
            return total
        if node.op == "mul":
            product = rec(node.args[0])
            for argument in node.args[1:]:
                product = product * rec(argument)
            return product
        if node.op == "pow":
            return rec(node.args[0]) ** rec(node.args[1])
        if node.op == "mod":
            return sympy.Mod(rec(node.args[0]), rec(node.args[1]))
        if node.op == "exp":
            return sympy.exp(rec(node.args[0]))
        if node.op == "sin":
            return sympy.sin(rec(node.args[0]))
        if node.op == "cos":
            return sympy.cos(rec(node.args[0]))
        if node.op == "log":
            return sympy.log(rec(node.args[0]))
        if node.op == "sqrt":
            return sympy.sqrt(rec(node.args[0]))
        raise UnsupportedOperation(f"cannot convert operator {node.op!r} to SymPy")

    return rec(expr)


# ---------------------------------------------------------------------------
# A small parser for expressions written as text
# ---------------------------------------------------------------------------


def _tokenise(text: str) -> List[str]:
    """Split an expression into numbers, names and operator characters."""
    tokens: List[str] = []
    current = ""
    for character in text:
        if character.isalnum() or character in "._+-*/^%() \t":
            current += character
        else:
            if current:
                tokens.append(current)
            current = ""
    if current:
        tokens.append(current)
    out: List[str] = []
    for token in tokens:
        buffer = ""
        for character in token:
            if character.isalnum() or character in "._":
                buffer += character
            elif character.isspace():
                continue
            else:
                if buffer:
                    out.append(buffer)
                    buffer = ""
                out.append(character)
        if buffer:
            out.append(buffer)
    return out


class _Parser:
    """A recursive-descent parser for arithmetic expressions."""

    def __init__(self, tokens: List[str]) -> None:
        self.tokens = tokens
        self.position = 0

    def peek(self) -> Optional[str]:
        if self.position < len(self.tokens):
            return self.tokens[self.position]
        return None

    def take(self) -> Optional[str]:
        token = self.peek()
        if token is not None:
            self.position += 1
        return token

    def parse(self) -> Expr:
        node = self.expression()
        if self.peek() is not None:
            raise ValueError(f"unexpected token {self.peek()!r}")
        return node

    def expression(self) -> Expr:
        node = self.term()
        while True:
            token = self.peek()
            if token == "+":
                self.take()
                node = add(node, self.term())
            elif token == "-":
                self.take()
                node = sub(node, self.term())
            else:
                return node

    def term(self) -> Expr:
        node = self.power()
        while True:
            token = self.peek()
            if token == "*":
                self.take()
                node = mul(node, self.power())
            elif token == "/":
                self.take()
                node = div(node, self.power())
            elif token == "%":
                self.take()
                node = mod(node, self.power())
            else:
                return node

    def power(self) -> Expr:
        node = self.unary()
        if self.peek() == "^":
            self.take()
            return pow_(node, self.power())
        return node

    def unary(self) -> Expr:
        token = self.peek()
        if token == "-":
            self.take()
            # A sign in front of a number belongs to the number: "-1.0" is
            # the constant -1.0 and not the product of -1 and 1.0.  This is
            # what lets an expression be printed and read back unchanged.
            following = self.peek()
            try:
                value = _literal(following)
            except (TypeError, ValueError):
                value = None
            if value is not None:
                self.take()
                return const(-value)
            return neg(self.unary())
        if token == "+":
            self.take()
            following = self.peek()
            try:
                value = _literal(following)
            except (TypeError, ValueError):
                value = None
            if value is not None:
                self.take()
                return const(value)
            return self.unary()
        return self.atom()

    def atom(self) -> Expr:
        token = self.take()
        if token is None:
            raise ValueError("the expression ended unexpectedly")
        if token == "(":
            node = self.expression()
            if self.take() != ")":
                raise ValueError("a closing parenthesis is missing")
            return node
        if token in _FUNCTIONS and self.peek() == "(":
            self.take()
            argument = self.expression()
            if self.take() != ")":
                raise ValueError("a closing parenthesis is missing")
            return _FUNCTIONS[token](argument)
        try:
            return const(_literal(token))
        except ValueError:
            pass
        if token.isidentifier():
            return var(token)
        raise ValueError(f"cannot parse the token {token!r}")


#: The functions the parser understands.
_FUNCTIONS = {
    "exp": exp_,
    "sin": sin_,
    "cos": cos_,
    "log": log_,
    "sqrt": sqrt_,
}


def parse(text: str) -> Expr:
    """Parse an arithmetic expression written as text.

    The grammar covers numbers, named parameters, ``+ - * / ^``, parentheses
    and the functions ``exp``, ``sin``, ``cos``, ``log`` and ``sqrt``.  This
    is what lets an agent hand the engine an expression instead of a value.
    """
    tokens = _tokenise(text)
    parser = _Parser(tokens)
    node = parser.parse()
    return _apply_functions(node)


def _apply_functions(node: Expr) -> Expr:
    """Rewrite ``f(arg)`` nodes, which the parser left as names."""
    if node.op in ("num", "var"):
        return node
    args = [_apply_functions(a) for a in node.args]
    return Expr(node.op, tuple(args), node.value, node.name)


def to_text(expr: Expr) -> str:
    """Render an expression as text that :func:`parse` can read back.

    The ``repr`` of an expression is a structural dump (``add(x, num(1.0))``)
    which is useful for debugging but is *not* a language the parser
    accepts.  This is the language the parser accepts, so that an
    expression can be printed, stored, and read back without losing its
    meaning.
    """
    if expr.op == "num":
        if isinstance(expr.value, int):
            return str(expr.value)
        text = repr(float(expr.value))
        return text if text not in ("inf", "-inf", "nan") else "0.0"
    if expr.op == "var":
        return expr.name
    if expr.op == "add":
        return "(" + " + ".join(to_text(a) for a in expr.args) + ")"
    if expr.op == "mul":
        return "(" + " * ".join(to_text(a) for a in expr.args) + ")"
    if expr.op == "pow":
        return f"({to_text(expr.args[0])} ^ {to_text(expr.args[1])})"
    if expr.op == "mod":
        return f"({to_text(expr.args[0])} % {to_text(expr.args[1])})"
    if expr.op in ("exp", "sin", "cos", "log", "sqrt"):
        return f"{expr.op}({to_text(expr.args[0])})"
    raise UnsupportedOperation(f"cannot render operator {expr.op!r} as text")


def from_sympy(symbol):
    """Convert a SymPy expression back into the local DAG."""
    import sympy

    def rec(node) -> Expr:
        if node.is_Number:
            if getattr(node, "is_Integer", False):
                return const(int(node))
            return const(float(node))
        if node.is_Symbol:
            return var(node.name)
        if node.is_Add:
            total = rec(node.args[0])
            for argument in node.args[1:]:
                total = add(total, rec(argument))
            return total
        if node.is_Mul:
            product = rec(node.args[0])
            for argument in node.args[1:]:
                product = mul(product, rec(argument))
            return product
        if node.is_Pow:
            return pow_(rec(node.base), rec(node.exp))
        if isinstance(node, sympy.exp):
            return exp_(rec(node.args[0]))
        if isinstance(node, sympy.sin):
            return sin_(rec(node.args[0]))
        if isinstance(node, sympy.cos):
            return cos_(rec(node.args[0]))
        if isinstance(node, sympy.log):
            return log_(rec(node.args[0]))
        raise UnsupportedOperation(f"cannot convert SymPy node {node!r}")

    return rec(symbol)
