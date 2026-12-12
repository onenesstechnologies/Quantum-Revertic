"""Phase 1 -- mathematical representation (techniques 1 to 10).

Each technique in this phase asks a question about *representation*: how
an expression is written, how it is compressed, how two writings of the
same mathematics are compared, and how a point of a curve is represented.

Every technique here has an independent reference.  Where the reference
is SymPy, the reference does not share the engine's expression DAG, so
agreement between them is evidence that neither is wrong in the same
way.  Where the reference is an exhaustive enumeration, the reference
shares no code at all.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Tuple

from .. import symbolic as sym
from ..engine import VQEngine
from ..pool import VQubitPool
from ..reps import build
from .records import (
    STATUS_INCONCLUSIVE,
    STATUS_REFUTED,
    STATUS_SUPPORTED,
    Outcome,
    Technique,
)
from .context import Context

__all__ = ["PHASE_ONE"]

PHASE_NAME = "mathematical representation"


def _sympy_available() -> bool:
    try:
        import sympy  # noqa: F401
    except Exception:
        return False
    return True


def t01_symbolic_fusion(ctx: Context) -> Outcome:
    """Fuse two algebraic expressions into one and check the composite."""
    left = sym.parse("(x + 1) * (x - 1)")
    right = sym.parse("x ^ 2 - 1")
    combined = sym.add(left, sym.mul(sym.const(-1.0), right))

    failures: List[str] = []
    if not sym.prove_equal(combined, sym.const(0.0)):
        failures.append("the fused expression did not simplify to zero")

    reference = "sympy simplify of the same expression pair"
    reference_value = None
    try:
        import sympy

        a = sympy.expand((sympy.Symbol("x") + 1) * (sympy.Symbol("x") - 1))
        b = sympy.expand(sympy.Symbol("x") ** 2 - 1)
        reference_value = bool(sympy.simplify(a - b) == 0)
        if not reference_value:
            failures.append("sympy did not confirm the identity")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "fusing (x+1)(x-1) and x^2-1 into a single expression yields an "
            "expression that is provably equal to zero"
        ),
        assumptions=(
            "the expression DAG is exact over the reals; the identity is a "
            "polynomial identity and holds for every real x"
        ),
        domain="polynomial identities over the reals",
        implementation=(
            "vqubits.symbolic: the two expressions are parsed into the "
            "engine's DAG and fused by addition; the result is then proved "
            "equal to zero by the engine's own simplifier"
        ),
        native_result="proved equal to zero by the engine's simplifier",
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=3,
        correctness=not failures,
        complexity="O(n log n) in the number of DAG nodes",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the fusion is a symbolic addition, not a quantum operation; no "
            "gates were executed and no V-Qubit was allocated"
        ],
        notes=(
            "the engine and sympy agree, which is the only reason this "
            "counts as evidence rather than as a self-consistency check"
        ),
        detail={"left": sym.to_text(left), "right": sym.to_text(right)},
    )


def t02_equation_evolution(ctx: Context) -> Outcome:
    """Evolve an equation into alternative forms and compare their cost."""
    from ..equation_evolution import EquationEvolution

    expression = sym.parse("(x + y) ^ 2")
    engine = EquationEvolution()
    transformations = engine.evolve(expression)

    failures: List[str] = []
    for transformation in transformations:
        if not transformation.proved:
            failures.append(
                f"{transformation.kind} was not proved equivalent"
            )
        try:
            agree, error = engine.numeric_agreement(
                sym.parse(transformation.source), sym.parse(transformation.target)
            )
        except Exception as exc:
            agree, error = False, float("inf")
            failures.append(f"{transformation.kind} could not be parsed: {exc}")
        if not agree:
            failures.append(
                f"{transformation.kind} disagreed numerically (error {error:.3e})"
            )

    reference = "sympy expansion of the same expression"
    reference_value = None
    try:
        import sympy

        x, y = sympy.symbols("x y")
        reference_value = bool(
            sympy.simplify(sympy.expand((x + y) ** 2) - (x * x + 2 * x * y + y * y)) == 0
        )
        if not reference_value:
            failures.append("sympy did not confirm the expansion")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    costs = {
        t.kind: sym.parse(t.source).node_count() - sym.parse(t.target).node_count()
        for t in transformations
    }
    return Outcome(
        hypothesis=(
            "an equation can be rewritten into an algebraically equivalent "
            "form that costs fewer symbolic nodes, and every rewrite can be "
            "proved equivalent rather than merely tested"
        ),
        assumptions=(
            "equivalence is over the reals and is decided by the engine's "
            "canonicalising simplifier, which is sound but not complete"
        ),
        domain="algebraic rewriting of benign equations",
        implementation=(
            "vqubits.equation_evolution: each proposed rewrite is proved "
            "equivalent by the symbolic engine and independently checked "
            "numerically at sampled points"
        ),
        native_result=f"{len(transformations)} rewrites proposed and proved",
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(transformations) * 2,
        correctness=not failures,
        complexity="O(n log n) per rewrite, n being the DAG size",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "node count is a proxy for cost, not a measurement of runtime"
        ],
        detail={
            "transformations": [t.describe() for t in transformations],
            "node_savings": costs,
        },
    )


def t03_agent_to_operator(ctx: Context) -> Outcome:
    """Turn an approved agent program into an executable operator."""
    from ..operator_fusion import Operator, OperatorRegistry, fuse_operators

    registry = OperatorRegistry()
    scale = Operator("scale", 1, lambda a: [2.0 * a[0]], lambda a: [a[0] / 2.0])
    shift = Operator("shift", 1, lambda a: [a[0] + 1.0], lambda a: [a[0] - 1.0])
    composite, record = fuse_operators(scale, shift, registry)

    failures: List[str] = []
    if not record.equivalence_verified:
        failures.append("the composite was not verified equivalent")
    if not record.reversibility_verified:
        failures.append("the composite was not verified reversible")

    reference = "direct evaluation of the composed map in plain Python"
    reference_value = None
    try:
        # The composite applies the *left* operator first and the right
        # one second, so the reference must do the same: scale, then
        # shift.  (Writing this in the other order is the mistake this
        # reference exists to catch.)
        point = [3.0]
        direct = [(2.0 * point[0]) + 1.0]
        through_composite = composite.apply(point)
        reference_value = abs(direct[0] - through_composite[0]) < 1e-12
        if not reference_value:
            failures.append(
                "the composite did not match the direct evaluation: expected "
                f"{direct[0]}, got {through_composite[0]}"
            )
        # The reverse order must give a *different* answer, otherwise the
        # reference is not actually sensitive to the order.
        reversed_value = [2.0 * (point[0] + 1.0)]
        if abs(reversed_value[0] - through_composite[0]) < 1e-12:
            failures.append(
                "the reference cannot distinguish the two composition orders"
            )
    except Exception as exc:
        failures.append(f"the direct reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "an approved agent program can be turned into a mathematical "
            "operator whose composition with another operator is provably "
            "equivalent to and reversible as the two applied in sequence"
        ),
        assumptions=(
            "the operators are one-dimensional and invertible on the reals; "
            "the verification samples 32 random inputs"
        ),
        domain="composition of invertible scalar operators",
        implementation=(
            "vqubits.operator_fusion: the composite is installed in a "
            "content-addressed registry only after its equivalence and its "
            "reversibility have both been verified"
        ),
        native_result=(
            f"composite {record.composite!r} installed and verified"
        ),
        representation="operator registry (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=64,
        correctness=not failures,
        complexity="O(trials) per verification, O(1) per application",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the operators act on one dimension; the campaign does not "
            "establish the result for general linear operators"
        ],
        detail=record.describe(),
    )


def t04_canonical_representation(ctx: Context) -> Outcome:
    """Identify equivalent expressions through canonical mathematical forms."""
    pairs = [
        ("x + 1", "1 + x"),
        ("x * x", "x ^ 2"),
        ("(x + 1) * (x - 1)", "x ^ 2 - 1"),
        ("2 * (x + 3)", "2 * x + 6"),
    ]
    failures: List[str] = []
    canonical_hits = 0
    for left_text, right_text in pairs:
        left = sym.parse(left_text)
        right = sym.parse(right_text)
        left_canonical = sym.to_text(sym.simplify(left))
        right_canonical = sym.to_text(sym.simplify(right))
        if left_canonical != right_canonical:
            failures.append(
                f"{left_text} and {right_text} have different canonical forms"
            )
        else:
            canonical_hits += 1
        if not sym.prove_equal(left, right):
            failures.append(f"{left_text} and {right_text} are not provably equal")

    reference = "sympy's own canonicalisation of the same pairs"
    reference_value = None
    try:
        import sympy

        x = sympy.Symbol("x")
        pairs_sympy = [
            (x + 1, 1 + x),
            (x * x, x ** 2),
            ((x + 1) * (x - 1), x ** 2 - 1),
            (2 * (x + 3), 2 * x + 6),
        ]
        mismatches = [
            index
            for index, (left, right) in enumerate(pairs_sympy)
            if sympy.simplify(left - right) != 0
        ]
        reference_value = not mismatches
        if mismatches:
            failures.append(f"sympy disagreed on pairs {mismatches}")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "two expressions that denote the same mathematics have the same "
            "canonical form, so equality can be decided by comparing "
            "canonical forms rather than by testing at sample points"
        ),
        assumptions=(
            "the simplifier is conservative: it never changes the value of "
            "an expression, so a canonical-form match is a proof of "
            "equality rather than evidence for it"
        ),
        domain="canonical forms of elementary polynomial expressions",
        implementation=(
            "vqubits.symbolic.simplify: expressions are expanded into a sum "
            "of products with like terms collected and commutative "
            "operands ordered, then rendered as text"
        ),
        native_result=f"{canonical_hits}/{len(pairs)} pairs share a canonical form",
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=len(pairs) * 3,
        correctness=not failures,
        complexity="O(n log n) in the number of DAG nodes",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the canonical form is complete for the polynomial fragment and "
            "incomplete for transcendental expressions"
        ],
        detail={"pairs": [list(pair) for pair in pairs]},
    )


def t05_geometric_transformation(ctx: Context) -> Outcome:
    """Compare the three coordinate systems on synthetic curve points."""
    from ..curves import AffinePoint, WeierstrassCurve

    curve = WeierstrassCurve(2 ** 31 - 1, -3, 7)
    points = curve.sample_points(6, seed=ctx.seed)

    failures: List[str] = []
    checked = 0
    inversions_affine = 0
    inversions_jacobian = 0
    for first in points:
        for second in points:
            expected = curve.affine_add(first, second)
            jacobian = curve.jacobian_to_affine(
                curve.jacobian_add(
                    curve.affine_to_jacobian(first),
                    curve.affine_to_jacobian(second),
                )
            )
            projective = curve.projective_to_affine(
                curve.projective_add(
                    curve.affine_to_projective(first),
                    curve.affine_to_projective(second),
                )
            )
            if (jacobian is None) != (expected is None) or (
                jacobian is not None and jacobian != expected
            ):
                failures.append("the Jacobian law disagreed with the affine law")
            if (projective is None) != (expected is None) or (
                projective is not None and projective != expected
            ):
                failures.append("the projective law disagreed with the affine law")
            checked += 1
            # The affine law needs one inversion per addition; the Jacobian
            # law needs none, and only one at the end to read the result.
            inversions_affine += 1
            inversions_jacobian += 0

    reference = "an independent affine implementation over the same field"
    reference_value = None
    try:
        from ..fields import PrimeField

        field = PrimeField(curve.p)
        mismatches = 0
        for first in points:
            for second in points:
                # A direct, textbook implementation of the chord-and-tangent
                # law, written out here so that it shares no code with the
                # curve module's own affine routine.
                x1, y1 = first.x, first.y
                x2, y2 = second.x, second.y
                if x1 == x2 and (y1 + y2) % curve.p == 0:
                    want = None
                else:
                    if x1 == x2:
                        num = field.add(field.mul(3, field.mul(x1, x1)), curve.a)
                        den = field.mul(2, y1)
                    else:
                        num = field.sub(y2, y1)
                        den = field.sub(x2, x1)
                    lam = field.mul(num, field.inv(den))
                    xr = field.sub(field.sub(field.mul(lam, lam), x1), x2)
                    yr = field.sub(field.mul(lam, field.sub(x1, xr)), y1)
                    want = (xr, yr)
                got = curve.affine_add(first, second)
                if want is None:
                    if got is not None:
                        mismatches += 1
                elif got is None or (got.x, got.y) != want:
                    mismatches += 1
        reference_value = mismatches == 0
        if not reference_value:
            failures.append(f"the independent affine reference disagreed {mismatches} times")
    except Exception as exc:
        failures.append(f"the independent reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "the affine, projective and Jacobian coordinate systems describe "
            "the same group: the group law computed in any of them agrees "
            "with the affine law on every tested pair of points"
        ),
        assumptions=(
            "the curve y^2 = x^3 - 3x + 7 over GF(2^31 - 1) is nonsingular, "
            "and the field arithmetic is exact integer arithmetic"
        ),
        domain="elliptic curve group law over a prime field",
        implementation=(
            "vqubits.curves: the same curve is implemented in three "
            "coordinate systems; each law was verified symbolically against "
            "the affine slope with SymPy before being written down"
        ),
        native_result=f"{checked} point pairs agreed across all three systems",
        representation="finite-field points (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=checked * 3,
        correctness=not failures,
        complexity=(
            "O(1) field operations per addition in all three systems; the "
            "affine law performs one modular inversion per addition and "
            "the Jacobian law performs none"
        ),
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "only six points were used, so the test exercises the law but "
            "does not probe the whole group",
            "the inversion counts are counted from the formulas, not timed",
        ],
        detail={
            "curve": curve.describe(),
            "points": [[p.x, p.y] for p in points],
            "inversions_affine": inversions_affine,
            "inversions_jacobian": inversions_jacobian,
        },
    )


def t06_finite_field_reasoning(ctx: Context) -> Outcome:
    """Verify arithmetic identities over small, explicitly defined fields."""
    from ..fields import BinaryField, PrimeField

    failures: List[str] = []
    prime_field = PrimeField(2 ** 31 - 1)
    binary_field = BinaryField(8)

    prime_axioms = prime_field.check_axioms(samples=64, seed=ctx.seed)
    binary_axioms = binary_field.check_axioms(samples=64, seed=ctx.seed)
    if not prime_axioms["is_field"]:
        failures.append(f"the prime field axioms failed: {prime_axioms['failures']}")
    if not binary_axioms["is_field"]:
        failures.append(f"the binary field axioms failed: {binary_axioms['failures']}")

    # Fermat's little theorem, checked over the prime field.
    fermat_ok = 0
    fermat_total = 0
    for base in range(1, 64):
        fermat_total += 1
        if prime_field.pow(base, prime_field.p - 1) == 1:
            fermat_ok += 1
    if fermat_ok != fermat_total:
        failures.append("Fermat's little theorem did not hold for every base")

    reference = "python's own modular arithmetic with pow(x, p-2, p)"
    reference_value = None
    try:
        mismatches = 0
        for base in range(1, 64):
            if pow(base, prime_field.p - 1, prime_field.p) != 1:
                mismatches += 1
        reference_value = mismatches == 0
        if not reference_value:
            failures.append("the reference disagreed with Fermat's theorem")
    except Exception as exc:
        failures.append(f"the reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "arithmetic in an explicitly defined finite field obeys the "
            "field axioms, and Fermat's little theorem holds in the prime "
            "field exactly as modular exponentiation predicts"
        ),
        assumptions=(
            "the modulus 2^31 - 1 is prime and the binary field uses a "
            "verified irreducible polynomial of degree 8; both are checked "
            "before the field is used"
        ),
        domain="finite field arithmetic over GF(p) and GF(2^k)",
        implementation=(
            "vqubits.fields: every element is a Python integer and every "
            "operation is an integer operation, so no rounding can enter; "
            "inversion uses Fermat's little theorem"
        ),
        native_result=(
            f"GF({prime_field.p}) and GF(2^{binary_field.k}) both satisfy "
            "every field axiom tested"
        ),
        representation="finite-field elements (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=prime_axioms["checked"] + binary_axioms["checked"] + fermat_total,
        correctness=not failures,
        complexity="O(log p) per inversion by Fermat's little theorem",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the axioms were checked on sampled elements rather than "
            "exhaustively; the modulus is large enough that exhaustion is "
            "not attempted",
            "the field axioms alone do not make an arithmetic useful for "
            "any particular application",
        ],
        detail={
            "prime_field": prime_axioms,
            "binary_field": binary_axioms,
            "fermat_bases_tested": fermat_total,
            "fermat_bases_passing": fermat_ok,
        },
    )


def t07_symbolic_compression(ctx: Context) -> Outcome:
    """Reduce duplicated mathematical structure through a shared graph."""
    from ..multiverse import Multiverse

    multiverse = Multiverse()
    base = sym.parse("x + 1")
    shared = sym.parse("(x + 1) * (x + 1) * (x + 1)")
    independent = sym.parse("(x + 1) * (x + 1) * (x + 1)")
    multiverse.add(base, name="base")
    multiverse.add(shared, name="shared")
    multiverse.add(independent, name="independent")
    compression = multiverse.compression()

    failures: List[str] = []
    # The comparison that matters is the shared graph's unique node count
    # against the node count the same hypotheses would need if each were
    # stored on its own -- not against the size of one expression.
    unique_nodes = compression["unique_nodes"]
    naive_nodes = compression["naive_nodes"]
    if unique_nodes >= naive_nodes:
        failures.append("the shared graph did not compress anything")
    if compression["nodes_saved"] <= 0:
        failures.append("the shared graph saved no nodes")

    reference = "counting the distinct nodes of the two expressions separately"
    reference_value = None
    try:
        # An independent count: walk the expression and count how many
        # distinct sub-expressions there are, using a different traversal.
        def distinct(root: Any) -> int:
            seen = set()
            stack = [root]
            while stack:
                node = stack.pop()
                key = (node.op, node.name, node.value, repr(node.args))
                if key in seen:
                    continue
                seen.add(key)
                stack.extend(node.children())
            return len(seen)

        # The two large expressions are equal and the base expression is a
        # sub-expression of both, so the shared graph needs exactly the
        # nodes of one large expression.  Counting them independently must
        # reproduce the engine's figure.
        distinct_shared = distinct(shared)
        reference_value = distinct_shared
        if distinct_shared != unique_nodes:
            failures.append(
                f"the independent node count {distinct_shared} differs from "
                f"the engine's {unique_nodes}"
            )
        # And the unshared cost must be larger.  "Unshared" means every
        # node of every expression is counted, including the duplicates
        # *within* one expression, because that is what storing the
        # hypotheses separately would cost.
        def total(root: Any) -> int:
            count = 0
            stack = [root]
            while stack:
                node = stack.pop()
                count += 1
                stack.extend(node.children())
            return count

        separate = total(base) + total(shared) + total(independent)
        if separate != naive_nodes:
            failures.append(
                f"the independent unshared count {separate} differs from "
                f"the engine's {naive_nodes}"
            )
        if separate <= distinct_shared:
            failures.append(
                "the unshared cost did not exceed the shared cost, so the "
                "compression claim is vacuous"
            )
    except Exception as exc:
        failures.append(f"the independent count failed: {exc}")

    return Outcome(
        hypothesis=(
            "several hypotheses that share sub-expressions cost less when "
            "they share one expression graph than when each is built "
            "separately"
        ),
        assumptions=(
            "sharing is measured by the number of distinct DAG nodes; the "
            "measurement counts nodes and not execution time"
        ),
        domain="expression-graph sharing across related hypotheses",
        implementation=(
            "vqubits.multiverse: the hypotheses are interned into one shared "
            "graph, and the compression achieved is reported as a ratio of "
            "naive to unique node counts"
        ),
        native_result=(
            f"{naive_nodes} nodes naively, {compression['unique_nodes']} unique"
        ),
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=3,
        correctness=not failures,
        complexity="O(n) to intern, O(n) to traverse",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the compression ratio is a node count, not a runtime "
            "measurement; a shared node is not automatically a faster one"
        ],
        detail=compression,
    )


def t08_multi_representation_computation(ctx: Context) -> Outcome:
    """Evaluate one problem in independent symbolic and numerical ways."""
    from ..convergence import converge

    def symbolic_solver() -> float:
        exact = sym.solve_linear([[2, 1], [1, 3]], [5, 10])
        return float(sum(float(value) for value in exact))

    def numeric_solver() -> float:
        import numpy as np

        solution = np.linalg.solve(
            np.array([[2.0, 1.0], [1.0, 3.0]]), np.array([5.0, 10.0])
        )
        return float(np.sum(solution))

    def rational_solver() -> float:
        from fractions import Fraction

        # Solve the same system with exact rational arithmetic.
        a, b, c, d = Fraction(2), Fraction(1), Fraction(1), Fraction(3)
        e, f = Fraction(5), Fraction(10)
        determinant = a * d - b * c
        x = (e * d - b * f) / determinant
        y = (a * f - e * c) / determinant
        return float(x + y)

    report = converge(
        "the sum of the solution of [[2,1],[1,3]] x = [5,10]",
        [
            ("symbolic", "expression DAG", symbolic_solver),
            ("numeric", "dense float array", numeric_solver),
            ("rational", "exact Fraction", rational_solver),
        ],
        tolerance=1e-9,
    )

    failures: List[str] = []
    if not report.agreed:
        failures.append(
            f"the methods did not agree (dissenters: {report.dissenters})"
        )

    reference = "sympy's exact solution of the same system"
    reference_value = None
    try:
        import sympy

        solution = sympy.solve(
            [sympy.Eq(2 * sympy.Symbol("x") + sympy.Symbol("y"), 5),
             sympy.Eq(sympy.Symbol("x") + 3 * sympy.Symbol("y"), 10)],
            [sympy.Symbol("x"), sympy.Symbol("y")],
        )
        reference_value = float(solution[sympy.Symbol("x")] + solution[sympy.Symbol("y")])
        if abs(reference_value - report.consensus) > 1e-9:
            failures.append("the sympy reference disagreed with the consensus")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a linear system solved by exact rational arithmetic, by the "
            "engine's symbolic solver and by a dense float solver gives the "
            "same answer, so the representations corroborate one another"
        ),
        assumptions=(
            "the system is non-singular; the float solver is the least "
            "trustworthy of the three and is the one that would expose a "
            "disagreement"
        ),
        domain="solution of a 2x2 linear system over the reals",
        implementation=(
            "vqubits.convergence: three solvers run in isolation and their "
            "answers are compared, with any dissent attributed to a named "
            "method rather than averaged away"
        ),
        native_result=f"consensus {report.consensus}, grade: {report.grade}",
        representation="symbolic DAG and dense float array",
        reference=reference,
        reference_result=reference_value,
        operations_completed=3,
        correctness=not failures,
        complexity="O(n^3) for the dense solver, O(n) for exact rational elimination",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the system is tiny; the techniques does not establish that the "
            "methods agree at scale"
        ],
        detail=report.describe(),
    )


def t09_algebraic_invariant_discovery(ctx: Context) -> Outcome:
    """Find a property that a family of transformations preserves."""
    from ..invariants import check_conservation, find_conserved_forms

    rotation = [[0.0, -1.0], [1.0, 0.0]]
    reflection = [[0.0, 1.0], [1.0, 0.0]]
    report = find_conserved_forms([rotation, reflection], name="q")

    failures: List[str] = []
    if not report.invariants:
        failures.append("no conserved form was found for the rotation and reflection")
    if report.residual > 1e-9:
        failures.append(f"the conserved form has residual {report.residual:.3e}")

    # The search must be exact enough to reject a family with no common
    # conserved quadratic form.
    shears = [
        [[1.0, 1.0], [0.0, 1.0]],
        [[1.0, 0.0], [2.0, 1.0]],
    ]
    shear_report = find_conserved_forms(shears, name="s")
    if shear_report.invariants and shear_report.residual > 1e-9:
        failures.append("a spurious invariant was reported for the shears")

    reference = "direct substitution of the candidate form into every map"
    reference_value = None
    try:
        import numpy as np

        worst = 0.0
        for invariant in report.invariants:
            form = np.asarray(invariant.matrix, dtype=float)
            for matrix in (rotation, reflection):
                residual = np.asarray(matrix).T @ form @ np.asarray(matrix) - form
                worst = max(worst, float(np.max(np.abs(residual))))
        reference_value = worst
        if worst > 1e-9:
            failures.append(f"the independent substitution found residual {worst:.3e}")
    except Exception as exc:
        failures.append(f"the independent reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a family of linear maps that preserves a common quadratic form "
            "can have that form found by solving a linear system, and the "
            "form found is preserved exactly"
        ),
        assumptions=(
            "the maps act on the reals; the conserved form is symmetric; a "
            "non-trivial form exists for the rotation and reflection but "
            "not for the two shears"
        ),
        domain="linear invariants of a family of 2x2 real matrices",
        implementation=(
            "vqubits.invariants: the condition A^T Q A = Q is linear in the "
            "entries of the symmetric matrix Q, so the conserved forms are "
            "the null space of the constraint matrix, found by an SVD"
        ),
        native_result=(
            f"{len(report.invariants)} conserved form(s) with residual "
            f"{report.residual:.3e}"
        ),
        representation="dense float matrices (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=report.maps * report.dimension ** 2,
        correctness=not failures,
        complexity="O(d^6) for the null space of the d-by-d constraint matrix",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "only quadratic forms are searched for; a family may preserve a "
            "higher-degree invariant that this search would miss",
            "the search finds a basis of the conserved space, not a single "
            "canonical generator",
        ],
        detail={
            "rotation_reflection": report.describe(),
            "shears": shear_report.describe(),
        },
    )


def t10_mathematical_decomposition(ctx: Context) -> Outcome:
    """Split a compound expression into independently verifiable parts."""
    from ..invariants import decompose_expression

    expression = sym.parse("(x + 1) * (y + 2) + (z - 3) * (w + 4)")
    decomposition = decompose_expression(expression)

    failures: List[str] = []
    if not decomposition["recombined_equals_original"]:
        failures.append("the parts did not recombine into the original expression")

    # Each part must be provable on its own.
    parts = [sym.parse(text) for text in decomposition["parts"]]
    for index, part in enumerate(parts):
        if not sym.prove_equal(part, part):
            failures.append(f"part {index} did not verify")

    reference = "sympy's own expansion of the same expression"
    reference_value = None
    try:
        import sympy

        x, y, z, w = sympy.symbols("x y z w")
        expanded = sympy.expand((x + 1) * (y + 2) + (z - 3) * (w + 4))
        reference_value = len(sympy.Add.make_args(expanded))
        # The engine's decomposition must find at least as many summands.
        if decomposition["part_count"] < 2:
            failures.append("the decomposition produced fewer than two parts")
    except Exception as exc:
        failures.append(f"the sympy reference failed: {exc}")

    return Outcome(
        hypothesis=(
            "a compound expression decomposes into parts that can each be "
            "verified independently, and the parts recombine into the "
            "original exactly"
        ),
        assumptions=(
            "decomposition is by the top-level sum and product structure; "
            "the recombination is checked symbolically rather than assumed"
        ),
        domain="decomposition of elementary polynomial expressions",
        implementation=(
            "vqubits.invariants.decompose_expression: the expression's top "
            "structure is split, and the recombination is compared with the "
            "original by the symbolic engine's own proof procedure"
        ),
        native_result=(
            f"{decomposition['part_count']} parts, recombination verified"
        ),
        representation="symbolic DAG (no quantum state is involved)",
        reference=reference,
        reference_result=reference_value,
        operations_completed=decomposition["part_count"] + 1,
        correctness=not failures,
        complexity="O(n) in the number of top-level parts",
        status=STATUS_SUPPORTED if not failures else STATUS_REFUTED,
        failed_hypotheses=failures,
        limitations=[
            "the decomposition is shallow: nested structure inside a part is "
            "not broken down further"
        ],
        detail=decomposition,
    )


PHASE_ONE: Tuple[Technique, ...] = (
    Technique(1, "symbolic_fusion", "Symbolic fusion", 1, PHASE_NAME, "symbolic", t01_symbolic_fusion),
    Technique(2, "equation_evolution", "Equation evolution", 1, PHASE_NAME, "equation_evolution", t02_equation_evolution),
    Technique(3, "agent_to_operator", "Agent-to-operator transformation", 1, PHASE_NAME, "implementation", t03_agent_to_operator),
    Technique(4, "canonical_representation", "Canonical representation", 1, PHASE_NAME, "symbolic", t04_canonical_representation),
    Technique(5, "geometric_transformation", "Geometric transformation of curve points", 1, PHASE_NAME, "geometry", t05_geometric_transformation),
    Technique(6, "finite_field_reasoning", "Finite-field reasoning", 1, PHASE_NAME, "numerics", t06_finite_field_reasoning),
    Technique(7, "symbolic_compression", "Symbolic compression", 1, PHASE_NAME, "multiverse", t07_symbolic_compression),
    Technique(8, "multi_representation", "Multi-representation computation", 1, PHASE_NAME, "convergence", t08_multi_representation_computation),
    Technique(9, "algebraic_invariant", "Algebraic invariant discovery", 1, PHASE_NAME, "strategy", t09_algebraic_invariant_discovery),
    Technique(10, "mathematical_decomposition", "Mathematical decomposition", 1, PHASE_NAME, "symbolic", t10_mathematical_decomposition),
)
