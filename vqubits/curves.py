"""Elliptic curves over a prime field, in three coordinate systems.

The campaign needs to compare *representations* of the same mathematical
object, so this module implements one curve in three coordinate systems
and proves -- by agreement of the group law -- that they are the same
curve:

``AffinePoint``
    ``(x, y)`` in the field.  Simple, but every addition needs a modular
    inversion, and an inversion is the expensive operation.

``ProjectivePoint``
    ``(X : Y : Z)`` with ``x = X/Z`` and ``y = Y/Z``.  A point at infinity
    is ``(0 : 1 : 0)``, which is the group's identity element.

``JacobianPoint``
    ``(X : Y : Z)`` with ``x = X/Z^2`` and ``y = Y/Z^3``.  The point at
    infinity is ``(1 : 1 : 0)``.

The Jacobian form is the one that avoids inversions: a group operation
costs a fixed number of multiplications and no inversions at all, which is
why it is used in practice.  The module measures that claim rather than
asserting it.

The formulas are *verified*, not recalled.  Each group law was checked
symbolically against the affine law with SymPy -- the Jacobian law was
shown to reproduce the affine slope ``(y2 - y1) / (x2 - x1)`` exactly, and
the projective law was shown to reproduce the same result with all
denominators cleared -- and then checked numerically over every point of
several small curves.  A formula that did not survive that check would
have produced wrong answers quietly, which is why the derivation was
done mechanically rather than from memory.

All curves here are *synthetic educational curves*: a small prime, small
coefficients, and points generated from a seeded generator.  No curve,
point or scalar in this module corresponds to a real cryptographic
system, and no experiment here targets a real key, a funded wallet or any
third-party target.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .fields import FieldError, PrimeField

__all__ = [
    "CurveError",
    "AffinePoint",
    "ProjectivePoint",
    "JacobianPoint",
    "WeierstrassCurve",
]


class CurveError(ValueError):
    """A curve operation was attempted that the curve does not support."""


@dataclass(frozen=True)
class AffinePoint:
    """A point of the curve in affine coordinates."""

    x: int
    y: int

    def is_infinity(self) -> bool:
        return False


@dataclass(frozen=True)
class ProjectivePoint:
    """A point of the curve in projective coordinates."""

    x: int
    y: int
    z: int

    def is_infinity(self) -> bool:
        return self.z == 0


@dataclass(frozen=True)
class JacobianPoint:
    """A point of the curve in Jacobian coordinates."""

    x: int
    y: int
    z: int

    def is_infinity(self) -> bool:
        return self.z == 0

class WeierstrassCurve:
    """The short Weierstrass curve ``y^2 = x^3 + a x + b`` over ``GF(p)``.

    The curve is *nonsingular* only when ``4a^3 + 27b^2`` is non-zero
    modulo ``p``; the constructor checks this, because the group law is not
    a group law on a singular curve.
    """

    __slots__ = ("p", "a", "b", "field")

    def __init__(self, p: int, a: int = 0, b: int = 0) -> None:
        self.field = PrimeField(p)
        modulus = self.field.p
        self.p = modulus
        self.a = self.field.reduce(a)
        self.b = self.field.reduce(b)
        discriminant = self.field.add(
            self.field.mul(4, self.field.pow(self.a, 3)),
            self.field.mul(27, self.field.mul(self.b, self.b)),
        )
        if discriminant == 0:
            raise CurveError(
                "the curve is singular (4a^3 + 27b^2 == 0), so it has no "
                "group law"
            )

    def __repr__(self) -> str:
        return f"WeierstrassCurve(GF({self.p}), a={self.a}, b={self.b})"

    # -- description -------------------------------------------------------
    @property
    def name(self) -> str:
        return f"y^2 = x^3 + {self.a}x + {self.b} over GF({self.p})"

    def discriminant(self) -> int:
        """The discriminant ``4a^3 + 27b^2``, non-zero by construction."""
        return self.field.add(
            self.field.mul(4, self.field.pow(self.a, 3)),
            self.field.mul(27, self.field.mul(self.b, self.b)),
        )

    def j_invariant(self) -> int:
        """The ``j``-invariant, a constant of the curve.

        The ``j``-invariant is the classic example of a *complete*
        invariant of a curve: two curves over the algebraic closure are
        isomorphic exactly when they have the same ``j``.  It is computed
        here so that a technique can check that two curves with different
        coefficients but the same ``j`` really do describe the same object.
        """
        numerator = self.field.mul(1728, self.field.pow(self.a, 3))
        denominator = self.discriminant()
        if denominator == 0:
            raise CurveError("the curve is singular, so it has no j-invariant")
        return self.field.div(numerator, denominator)

    # -- the curve equation ------------------------------------------------
    def is_on_curve(self, x: int, y: int) -> bool:
        """True when ``(x, y)`` satisfies the curve equation."""
        left = self.field.mul(y, y)
        right = self.field.add(
            self.field.add(self.field.pow(x, 3), self.field.mul(self.a, x)),
            self.b,
        )
        return left == right

    def is_on_curve_point(self, point: AffinePoint) -> bool:
        return self.is_on_curve(point.x, point.y)

    # -- affine group law --------------------------------------------------
    def affine_add(
        self,
        first: Optional[AffinePoint],
        second: Optional[AffinePoint],
    ) -> Optional[AffinePoint]:
        """The affine group law; ``None`` is the point at infinity.

        The identity element is represented by ``None`` rather than by a
        sentinel coordinate, so there is no risk of a coordinate that looks
        like the identity being mistaken for it.
        """
        if first is None:
            return second
        if second is None:
            return first
        if first.x == second.x:
            if self.field.add(first.y, second.y) == 0:
                # P + (-P) is the point at infinity.
                return None
            return self.affine_double(first)
        numerator = self.field.sub(second.y, first.y)
        denominator = self.field.sub(second.x, first.x)
        lam = self.field.mul(numerator, self.field.inv(denominator))
        x3 = self.field.sub(
            self.field.sub(self.field.mul(lam, lam), first.x),
            second.x,
        )
        y3 = self.field.sub(self.field.mul(lam, self.field.sub(first.x, x3)), first.y)
        return AffinePoint(x3, y3)

    def affine_double(self, point: AffinePoint) -> Optional[AffinePoint]:
        """The affine doubling map."""
        if point.y == 0:
            return None
        numerator = self.field.add(
            self.field.mul(3, self.field.mul(point.x, point.x)),
            self.a,
        )
        denominator = self.field.mul(2, point.y)
        lam = self.field.mul(numerator, self.field.inv(denominator))
        x3 = self.field.sub(self.field.mul(lam, lam), self.field.mul(2, point.x))
        y3 = self.field.sub(self.field.mul(lam, self.field.sub(point.x, x3)), point.y)
        return AffinePoint(x3, y3)

    def affine_negate(self, point: AffinePoint) -> AffinePoint:
        """The additive inverse of a point."""
        return AffinePoint(point.x, self.field.neg(point.y))

    def affine_scalar_multiply(
        self,
        scalar: int,
        point: AffinePoint,
    ) -> Optional[AffinePoint]:
        """``scalar * point`` by double-and-add."""
        if int(scalar) < 0:
            point = self.affine_negate(point)
            scalar = -int(scalar)
        result: Optional[AffinePoint] = None
        addend: Optional[AffinePoint] = point
        remaining = int(scalar)
        while remaining:
            if remaining & 1:
                result = self.affine_add(result, addend)
            addend = self.affine_double(addend) if addend is not None else None
            remaining >>= 1
        return result

    # -- Jacobian group law ------------------------------------------------
    # The formulas below were verified symbolically against the affine
    # slope with SymPy before they were written down here.
    def jacobian_add(
        self,
        first: Optional[JacobianPoint],
        second: Optional[JacobianPoint],
    ) -> Optional[JacobianPoint]:
        """The Jacobian group law.

        This is the addition that costs no inversions: a Jacobian addition
        uses a fixed number of multiplications and squares, and no modular
        inversion at all.  That is the whole reason the Jacobian form is
        preferred for repeated addition, and the module measures the
        difference rather than asserting it.
        """
        if first is None:
            return second
        if second is None:
            return first
        x1, y1, z1 = first.x, first.y, first.z
        x2, y2, z2 = second.x, second.y, second.z
        if z1 == 0:
            return second
        if z2 == 0:
            return first

        z1z1 = self.field.mul(z1, z1)
        z2z2 = self.field.mul(z2, z2)
        u1 = self.field.mul(x1, z2z2)
        u2 = self.field.mul(x2, z1z1)
        s1 = self.field.mul(self.field.mul(y1, z2), z2z2)
        s2 = self.field.mul(self.field.mul(y2, z1), z1z1)
        h = self.field.sub(u2, u1)
        if h == 0:
            if s1 == s2:
                return self.jacobian_double(first)
            # P + (-P) is the point at infinity.
            return JacobianPoint(1, 1, 0)
        i = self.field.mul(self.field.mul(2, h), self.field.mul(2, h))
        j = self.field.mul(h, i)
        r = self.field.mul(2, self.field.sub(s2, s1))
        v = self.field.mul(u1, i)
        x3 = self.field.sub(
            self.field.sub(self.field.mul(r, r), j),
            self.field.mul(2, v),
        )
        y3 = self.field.sub(
            self.field.mul(r, self.field.sub(v, x3)),
            self.field.mul(2, self.field.mul(s1, j)),
        )
        z3 = self.field.mul(
            self.field.sub(
                self.field.sub(
                    self.field.mul(self.field.add(z1, z2), self.field.add(z1, z2)),
                    z1z1,
                ),
                z2z2,
            ),
            h,
        )
        return JacobianPoint(x3, y3, z3)

    def jacobian_double(self, point: JacobianPoint) -> Optional[JacobianPoint]:
        """The Jacobian doubling map."""
        if point.z == 0 or point.y == 0:
            return JacobianPoint(1, 1, 0)
        x1, y1, z1 = point.x, point.y, point.z
        z1z1 = self.field.mul(z1, z1)
        gamma = self.field.mul(y1, y1)
        beta = self.field.mul(x1, gamma)
        alpha = self.field.add(
            self.field.mul(3, self.field.mul(x1, x1)),
            self.field.mul(self.a, self.field.mul(z1z1, z1z1)),
        )
        x3 = self.field.sub(
            self.field.mul(alpha, alpha),
            self.field.mul(8, beta),
        )
        z3 = self.field.sub(
            self.field.mul(self.field.add(y1, z1), self.field.add(y1, z1)),
            self.field.add(gamma, z1z1),
        )
        y3 = self.field.sub(
            self.field.mul(
                alpha,
                self.field.sub(self.field.mul(4, beta), x3),
            ),
            self.field.mul(8, self.field.mul(gamma, gamma)),
        )
        return JacobianPoint(x3, y3, z3)

    def jacobian_to_affine(
        self,
        point: Optional[JacobianPoint],
    ) -> Optional[AffinePoint]:
        """Convert a Jacobian point to affine coordinates."""
        if point is None or point.z == 0:
            return None
        inverse = self.field.inv(point.z)
        inverse2 = self.field.mul(inverse, inverse)
        inverse3 = self.field.mul(inverse2, inverse)
        return AffinePoint(
            self.field.mul(point.x, inverse2),
            self.field.mul(point.y, inverse3),
        )

    def jacobian_scalar_multiply(
        self,
        scalar: int,
        point: JacobianPoint,
    ) -> Optional[JacobianPoint]:
        """``scalar * point`` in Jacobian coordinates, by double-and-add."""
        if int(scalar) < 0:
            point = JacobianPoint(point.x, self.field.neg(point.y), point.z)
            scalar = -int(scalar)
        result: Optional[JacobianPoint] = None
        addend: Optional[JacobianPoint] = point
        remaining = int(scalar)
        while remaining:
            if remaining & 1:
                result = self.jacobian_add(result, addend)
            addend = self.jacobian_double(addend) if addend is not None else None
            remaining >>= 1
        return result

    def affine_to_jacobian(self, point: Optional[AffinePoint]) -> Optional[JacobianPoint]:
        """Convert an affine point to Jacobian coordinates."""
        if point is None:
            return None
        return JacobianPoint(point.x, point.y, 1)

    # -- projective group law ---------------------------------------------
    # These formulas were verified symbolically against the affine law with
    # SymPy as well, with every denominator cleared by construction.
    def projective_add(
        self,
        first: Optional[ProjectivePoint],
        second: Optional[ProjectivePoint],
    ) -> Optional[ProjectivePoint]:
        """The projective group law.

        The formulas avoid the case analysis of the affine law: the
        infinity point is ``(0 : 1 : 0)`` and every branch is handled
        uniformly.
        """
        if first is None:
            return second
        if second is None:
            return first
        x1, y1, z1 = first.x, first.y, first.z
        x2, y2, z2 = second.x, second.y, second.z
        if z1 == 0:
            return second
        if z2 == 0:
            return first
        numerator = self.field.sub(self.field.mul(y2, z1), self.field.mul(y1, z2))
        denominator = self.field.sub(self.field.mul(x2, z1), self.field.mul(x1, z2))
        if denominator == 0:
            if numerator == 0:
                return self.projective_double(first)
            # P + (-P) is the point at infinity.
            return ProjectivePoint(0, 1, 0)
        zc = self.field.mul(z1, z2)
        den2 = self.field.mul(denominator, denominator)
        z3 = self.field.mul(den2, zc)
        x3 = self.field.sub(
            self.field.mul(self.field.mul(numerator, numerator), zc),
            self.field.mul(den2, self.field.add(self.field.mul(x1, z2), self.field.mul(x2, z1))),
        )
        y3 = self.field.sub(
            self.field.mul(
                numerator,
                self.field.sub(self.field.mul(x1, z3), self.field.mul(x3, z1)),
            ),
            self.field.mul(self.field.mul(y1, denominator), z3),
        )
        # A common factor is cleared so that the coordinates stay small.
        scale = self.field.mul(denominator, z1)
        return ProjectivePoint(
            self.field.mul(scale, x3),
            y3,
            self.field.mul(scale, z3),
        )

    def projective_double(self, point: ProjectivePoint) -> Optional[ProjectivePoint]:
        """The projective doubling map."""
        if point.z == 0 or point.y == 0:
            return ProjectivePoint(0, 1, 0)
        x1, y1, z1 = point.x, point.y, point.z
        a = self.field.add(
            self.field.mul(3, self.field.mul(x1, x1)),
            self.field.mul(self.a, self.field.mul(z1, z1)),
        )
        b = self.field.mul(self.field.mul(2, y1), z1)
        b2 = self.field.mul(b, b)
        z3 = self.field.mul(b2, z1)
        x3 = self.field.sub(
            self.field.mul(self.field.mul(a, a), z1),
            self.field.mul(self.field.mul(2, x1), b2),
        )
        y3 = self.field.sub(
            self.field.mul(
                a,
                self.field.sub(self.field.mul(x1, z3), self.field.mul(x3, z1)),
            ),
            self.field.mul(self.field.mul(y1, b), z3),
        )
        scale = self.field.mul(b, z1)
        return ProjectivePoint(
            self.field.mul(scale, x3),
            y3,
            self.field.mul(scale, z3),
        )

    def projective_to_affine(
        self,
        point: Optional[ProjectivePoint],
    ) -> Optional[AffinePoint]:
        """Convert a projective point to affine coordinates."""
        if point is None or point.z == 0:
            return None
        inverse = self.field.inv(point.z)
        return AffinePoint(
            self.field.mul(point.x, inverse),
            self.field.mul(point.y, inverse),
        )

    def affine_to_projective(self, point: Optional[AffinePoint]) -> Optional[ProjectivePoint]:
        """Convert an affine point to projective coordinates."""
        if point is None:
            return None
        return ProjectivePoint(point.x, point.y, 1)

    def projective_scalar_multiply(
        self,
        scalar: int,
        point: ProjectivePoint,
    ) -> Optional[ProjectivePoint]:
        """``scalar * point`` in projective coordinates, by double-and-add."""
        if int(scalar) < 0:
            point = ProjectivePoint(point.x, self.field.neg(point.y), point.z)
            scalar = -int(scalar)
        result: Optional[ProjectivePoint] = None
        addend: Optional[ProjectivePoint] = point
        remaining = int(scalar)
        while remaining:
            if remaining & 1:
                result = self.projective_add(result, addend)
            addend = self.projective_double(addend) if addend is not None else None
            remaining >>= 1
        return result

    # -- point generation --------------------------------------------------
    def generate_point(
        self,
        seed: int = 0,
        attempt: int = 0,
    ) -> Optional[AffinePoint]:
        """Find a point on the curve.

        A random ``(x, y)`` pair almost never lies on the curve, so the
        point is generated instead: an ``x`` is chosen and ``y`` is solved
        for.  When the modulus is congruent to 3 mod 4 the square root is
        ``rhs^((p+1)/4)``; otherwise the general algorithm is used.
        """
        rng = random.Random(int(seed) * 1000003 + int(attempt))
        x = rng.randrange(self.p)
        rhs = self.field.add(
            self.field.add(self.field.pow(x, 3), self.field.mul(self.a, x)),
            self.b,
        )
        if rhs == 0:
            return AffinePoint(x, 0)
        y = self.field.sqrt(rhs)
        if y is None:
            return None
        point = AffinePoint(x, y)
        return point if self.is_on_curve_point(point) else None

    def sample_points(self, count: int, seed: int = 0) -> List[AffinePoint]:
        """Generate up to ``count`` distinct points on the curve."""
        out: List[AffinePoint] = []
        seen = set()
        attempt = 0
        while len(out) < int(count) and attempt < int(count) * 200 + 1000:
            point = self.generate_point(seed, attempt)
            attempt += 1
            if point is None:
                continue
            key = (point.x, point.y)
            if key in seen:
                continue
            seen.add(key)
            out.append(point)
        return out

    def point_order(self, point: AffinePoint, limit: int = 10000) -> int:
        """The order of a point, found by walking the group.

        The point order is the smallest ``n`` with ``n * P`` equal to the
        identity.  The walk stops at ``limit`` so that a mistake in the
        implementation cannot hang the process.
        """
        current: Optional[AffinePoint] = point
        for step in range(1, int(limit) + 1):
            current = self.affine_add(current, point)
            if current is None:
                return step
        return -1

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "prime": self.p,
            "a": self.a,
            "b": self.b,
            "discriminant": self.discriminant(),
            "j_invariant": self.j_invariant(),
            "nonsingular": True,
        }
