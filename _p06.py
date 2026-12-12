

# ---------------------------------------------------------------------------
# Curve arithmetic.  Affine coordinates over F_p, modular inverse via Fermat.
# ---------------------------------------------------------------------------


def factorize(n: int) -> List[int]:
    """Distinct prime factors of ``n`` (trial division, fine for our sizes)."""
    factors: List[int] = []
    d = 2
    while d * d <= n:
        while n % d == 0:
            factors.append(d)
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        factors.append(n)
    return sorted(set(factors))


def modinv(a: int, p: int) -> int:
    """Modular inverse modulo a prime ``p`` via Fermat's little theorem."""
    a %= p
    if a == 0:
        raise ZeroDivisionError("0 has no inverse modulo p")
    return pow(a, p - 2, p)


class Curve:
    """Short Weierstrass curve ``y^2 = x^3 + a*x + b`` over ``F_p``."""

    def __init__(self, p: int, a: int, b: int, name: str = "curve") -> None:
        self.p = p
        self.a = a % p
        self.b = b % p
        self.name = name
        if (4 * self.a ** 3 + 27 * self.b ** 2) % p == 0:
            raise ReverticError("the curve is singular over this field")

    # -- group law ---------------------------------------------------------
    def is_on_curve(self, point: Optional[Tuple[int, int]]) -> bool:
        if point is None:
            return True
        x, y = point
        return (y * y - (x * x * x + self.a * x + self.b)) % self.p == 0

    def neg(self, point: Tuple[int, int]) -> Tuple[int, int]:
        x, y = point
        return (x, (-y) % self.p)

    def add(
        self, p1: Optional[Tuple[int, int]], p2: Optional[Tuple[int, int]]
    ) -> Optional[Tuple[int, int]]:
        """Affine point addition; ``None`` denotes the point at infinity."""
        if p1 is None:
            return p2
        if p2 is None:
            return p1
        x1, y1 = p1
        x2, y2 = p2
        if x1 == x2:
            if (y1 + y2) % self.p == 0:
                return None
            lam = (3 * x1 * x1 + self.a) * modinv(2 * y1, self.p) % self.p
        else:
            lam = (y2 - y1) * modinv((x2 - x1) % self.p, self.p) % self.p
        x3 = (lam * lam - x1 - x2) % self.p
        return (x3, (lam * (x1 - x3) - y1) % self.p)

    def double(self, point: Optional[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        return self.add(point, point)

    def mul(self, k: int, point: Optional[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        """Scalar multiplication by repeated doubling.

        ``k`` is used exactly as given; callers that know the subgroup order
        reduce it first.  ``k = 0`` yields the point at infinity.
        """
        k = int(k)
        if k < 0:
            k = -k
            point = self.neg(point) if point is not None else None
        acc: Optional[Tuple[int, int]] = None
        addend = point
        while k:
            if k & 1:
                acc = self.add(acc, addend)
            addend = self.double(addend)
            k >>= 1
        return acc

    # -- group invariants --------------------------------------------------
    def order_of(self, point: Tuple[int, int], group_order: int) -> int:
        """Exact order of ``point`` inside a group of order ``group_order``."""
        order = group_order
        for q in factorize(group_order):
            while order % q == 0:
                if self.mul(order // q, point) is None:
                    order //= q
                else:
                    break
        return order

    def point_count(self) -> int:
        """Number of affine points, computed with the character sum."""
        p = self.p
        x = np.arange(p, dtype=np.int64)
        rhs = (x * x % p * x + self.a * x + self.b) % p
        squares = np.zeros(p, dtype=bool)
        squares[(np.arange(p, dtype=np.int64) ** 2) % p] = True
        qr = int(np.count_nonzero(squares[rhs]))
        zeros = int(np.count_nonzero(rhs == 0))
        return 2 * qr - zeros + 1


class PointSlot:
    """A curve point held in a reversible slot.

    ``mul(k)`` multiplies the stored point by ``k``.  It is a bijection of the
    slot whenever ``k`` is invertible modulo the group order, and its inverse
    is ``mul(k^-1)``.
    """

    def __init__(
        self,
        curve: Curve,
        point: Optional[Tuple[int, int]],
        trail: Optional[Trail] = None,
        name: str = "P",
    ) -> None:
        self.curve = curve
        self.point = point
        self.trail = trail if trail is not None else Trail(name)

    def mul(self, k: int, group_order: int) -> "PointSlot":
        """Multiply the stored point by ``k``; journalled with its inverse."""
        try:
            k_inv = pow(int(k), -1, int(group_order))
        except ValueError as exc:
            raise NonInvertibleError(
                f"k={k} is not invertible modulo {group_order}"
            ) from exc
        curve = self.curve
        forward = self.point
        self.point = curve.mul(k, forward)
        self.trail.record(
            f"mul(P, {k})",
            lambda: setattr(self, "point", curve.mul(k, forward)),
            lambda: setattr(self, "point", curve.mul(k_inv, curve.mul(k, forward))),
            op="mul",
            k=k,
            k_inv=k_inv,
            group_order=group_order,
        )
        return self
