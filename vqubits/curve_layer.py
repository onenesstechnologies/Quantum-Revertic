"""The curve layer the wire was missing (FIX-2).

The engine has carried ``curves.WeierstrassCurve`` since 0.1.0, but no MCP
tool ever exposed it, so every curve claim made through the server in the
DIRECTIVE 20-KEY run was void: there was nothing on the wire that accepted
``p``, ``a``, ``b``, ``G`` or ``Q``.  This module is the surface those tools
call, and it exists to make one rule mechanical:

    a recovered scalar without curve provenance is not a result.

Provenance means the facts that decide whether an ECDLP instance is easy for
a reason that has nothing to do with the attack: the field size, whether the
order is prime, whether the curve is supersingular, whether it is anomalous
(``#E == p``, the Smart case), and the embedding degree of the subgroup.
The DIRECTIVE 20-KEY run died here: every curve it instantiated was
``y^2 = x^3 + x`` over ``p == 3 mod 4``, which is supersingular with
``#E == p + 1`` and a smooth order, so Pohlig-Hellman dismantled it and
nothing about the engine was measured.

Order verification is the delicate part.  Counting ``#E`` by summing Legendre
symbols is exact but linear in ``p``, so it is only usable on fixtures.  For
a real curve the caller supplies ``n`` and this module either proves it or
refuses:

* Hasse's bound puts ``#E`` in ``[p + 1 - 2 sqrt(p), p + 1 + 2 sqrt(p)]``;
* if ``n`` is prime, lies in that interval, and ``n * G == O`` for sampled
  points ``G``, then ``n`` divides ``#E`` and is the only multiple of ``n``
  in the interval, so ``#E == n``.  That is a proof, not a sample.

Nothing above 48 bits is claimed here and no key is recovered.  The
``meets_bar`` verdict is the bar of PART 3 applied to the curve alone:
field >= 48 bits, order prime, not supersingular, not anomalous, embedding
degree >= 1000.
"""

from __future__ import annotations

import random
from math import gcd, isqrt
from typing import Any, Dict, List, Optional, Tuple

from .curves import AffinePoint, CurveError, WeierstrassCurve
from .fields import is_prime

__all__ = [
    "BAR_MIN_EMBEDDING_DEGREE",
    "BAR_MIN_FIELD_BITS",
    "bsgs",
    "challenge_curve",
    "challenge_ladder",
    "embedding_degree",
    "hasse_bounds",
    "order_by_counting",
    "order_by_legendre",
    "parse_point",
    "point_payload",
    "provenance",
    "rho_walk",
    "secp256k1",
    "solve",
    "symmetry",
    "twist",
    "verify_supplied_order",
]

#: The bar of PART 3, kept in one place so a tool cannot soften it.
BAR_MIN_FIELD_BITS = 48
BAR_MIN_EMBEDDING_DEGREE = 1000

#: A counting order check is linear in ``p``; past this it refuses instead
#: of pretending to be Schoof.
COUNTING_LIMIT = 1 << 21


def parse_point(value: Any, curve: WeierstrassCurve) -> Optional[AffinePoint]:
    """Read a point from a tool argument.

    Accepts ``[x, y]``, ``{"x": x, "y": y}`` and ``"O"``/``None`` for the
    point at infinity.  A point that is not on the curve is refused, because
    the group law applied to an off-curve pair silently produces nonsense.
    """
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if text in ("", "O", "0", "infinity", "Inf"):
            return None
        if "," in text:
            left, right = text.replace("(", "").replace(")", "").split(",", 1)
            value = [int(left.strip()), int(right.strip())]
    if isinstance(value, dict):
        if "x" not in value or "y" not in value:
            raise CurveError("a point object needs both 'x' and 'y'")
        value = [value["x"], value["y"]]
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise CurveError("a point is [x, y], {'x': .., 'y': ..}, or 'O'")
    x, y = int(value[0]), int(value[1])
    if not curve.is_on_curve(x, y):
        raise CurveError(f"the point ({x}, {y}) is not on {curve.name}")
    return AffinePoint(x, y)


def point_payload(point: Optional[AffinePoint]) -> Optional[Dict[str, Any]]:
    """The wire form of a point; the identity is ``None``."""
    if point is None:
        return None
    return {"x": int(point.x), "y": int(point.y)}


def hasse_bounds(p: int) -> Tuple[int, int]:
    """``#E`` lies in ``[p + 1 - 2 sqrt(p), p + 1 + 2 sqrt(p)]``."""
    spread = isqrt(4 * int(p))
    return int(p) + 1 - spread, int(p) + 1 + spread


def order_by_legendre(
    p: int, a: int, b: int, limit: int = COUNTING_LIMIT
) -> int:
    """``#E`` by summing ``chi(x^3 + a x + b)`` -- exact, and linear in p."""
    p = int(p)
    if p > int(limit):
        raise CurveError(
            f"counting the order of a {p.bit_length()}-bit field is linear in "
            f"p; the limit is {int(limit)}.  Supply the order instead and it "
            f"will be proved against Hasse's bound"
        )
    total = 0
    for x in range(p):
        rhs = (x * x * x + a * x + b) % p
        if rhs:
            legendre = pow(rhs, (p - 1) // 2, p)
            total += 1 if legendre == 1 else -1
    return p + 1 + total


#: The name the tool layer uses; both spellings mean the same thing.
order_by_counting = order_by_legendre


def verify_supplied_order(
    curve: WeierstrassCurve,
    order: int,
    samples: int = 8,
    seed: int = 0,
) -> Dict[str, Any]:
    """Prove a supplied ``#E`` or refuse it.

    The proof is Hasse uniqueness: a prime ``n`` inside Hasse's interval that
    annihilates sampled points is the only multiple of ``n`` in that
    interval, so it is the group order.  When ``n`` is composite the same
    argument fails, and the verdict says so rather than guessing.
    """
    p = curve.p
    n = int(order)
    if n <= 1:
        raise CurveError("an order must exceed 1")
    low, high = hasse_bounds(p)
    inside = low <= n <= high
    prime = bool(is_prime(n))
    annihilated = 0
    checked: List[Dict[str, Any]] = []
    attempt = 0
    while annihilated < int(samples) and attempt < int(samples) * 40 + 40:
        point = curve.generate_point(int(seed), attempt)
        attempt += 1
        if point is None:
            continue
        reached = curve.affine_scalar_multiply(n, point)
        checked.append(
            {
                "x": int(point.x),
                "y": int(point.y),
                "n_times": "O" if reached is None else "not O",
            }
        )
        if reached is not None:
            return {
                "order": n,
                "hasse_interval": [low, high],
                "inside_hasse": bool(inside),
                "order_is_prime": prime,
                "points_checked": checked,
                "proved": False,
                "reason": (
                    f"{n} * P is not the identity for a point on the curve, "
                    f"so {n} is not the group order"
                ),
            }
        annihilated += 1
    proved = bool(inside and prime and annihilated >= 1)
    if not inside:
        reason = f"{n} lies outside Hasse's interval [{low}, {high}]"
    elif not prime:
        reason = (
            f"{n} is composite, so Hasse uniqueness does not apply and this "
            f"module will not assert it as the order"
        )
    elif annihilated < 1:
        reason = "no point was available to test"
    else:
        reason = (
            f"{n} is prime, lies in [{low}, {high}], and annihilates "
            f"{annihilated} sampled point(s), so it is the unique multiple of "
            f"itself in that interval"
        )
    return {
        "order": n,
        "hasse_interval": [low, high],
        "inside_hasse": bool(inside),
        "order_is_prime": prime,
        "points_checked": checked,
        "proved": proved,
        "reason": reason,
    }


def embedding_degree(p: int, r: int, cap: int = 10000) -> Optional[int]:
    """The smallest ``k >= 1`` with ``p^k == 1 (mod r)``."""
    p, r = int(p), int(r)
    if r <= 1:
        raise CurveError("an embedding degree needs a subgroup order above 1")
    if p % r == 0:
        return None
    value = p % r
    for k in range(1, int(cap) + 1):
        if value == 1:
            return k
        value = (value * p) % r
    return None


def provenance(
    p: int,
    a: int,
    b: int,
    order: Optional[int] = None,
    limit: int = COUNTING_LIMIT,
    embedding_cap: int = 10000,
) -> Dict[str, Any]:
    """The provenance block: the facts that decide what a recovery means.

    ``meets_bar`` is the PART 3 bar applied to the curve alone.  A curve
    that fails it can still be attacked and is reported as CALIBRATION; the
    point is that the label is computed here, from the curve, rather than
    chosen by whoever is writing the result up.
    """
    curve = WeierstrassCurve(int(p), int(a), int(b))
    p = curve.p
    order_source = "none"
    order_proof: Dict[str, Any] = {}
    if order is None:
        counted = order_by_legendre(p, curve.a, curve.b, limit)
        order_source = "counted"
        order_proof = {
            "proved": True,
            "reason": "#E counted exactly by the Legendre sum, x = 0 .. p-1",
        }
    elif p <= int(limit):
        counted = order_by_legendre(p, curve.a, curve.b, limit)
        order_source = "counted"
        if int(order) != counted:
            raise CurveError(
                f"the supplied order {int(order)} is not the counted order "
                f"{counted} for {curve.name}"
            )
        order_proof = {
            "proved": True,
            "reason": "the supplied order equals the exact Legendre count",
        }
    else:
        order_proof = verify_supplied_order(curve, int(order))
        order_source = "supplied"
        if not order_proof.get("proved"):
            raise CurveError(
                "the supplied order could not be proved: "
                + str(order_proof.get("reason"))
            )
        counted = int(order)
    n = int(counted)

    # -- supersingularity: decided by the trace whenever the order is known
    trace = p + 1 - n
    reasons: List[str] = []
    if order_proof.get("proved"):
        supersingular = trace == 0
        supersingular_basis = (
            f"trace t = p + 1 - #E = {trace}; for p >= 5 a curve is "
            f"supersingular exactly when t == 0"
        )
        if supersingular:
            reasons.append(
                f"supersingular, #E == p + 1 == {n}: the order is the "
                f"additive-group order, and Pohlig-Hellman applies if p + 1 "
                f"is smooth"
            )
    elif curve.a == 0 and p % 3 == 2:
        supersingular = True
        supersingular_basis = (
            "theorem: y^2 = x^3 + b is supersingular over p == 2 mod 3, "
            "because x -> x^3 is then a bijection"
        )
        reasons.append("supersingular by theorem (a == 0, p == 2 mod 3)")
    elif curve.b == 0 and curve.a != 0 and p % 4 == 3:
        supersingular = True
        supersingular_basis = (
            "theorem: y^2 = x^3 + a x is supersingular over p == 3 mod 4, "
            "which is the family every curve in DIRECTIVE 20-KEY fell into"
        )
        reasons.append("supersingular by theorem (b == 0, p == 3 mod 4)")
    else:
        supersingular = False
        supersingular_basis = "not established supersingular by any test applied"

    anomalous = n == p
    if anomalous:
        reasons.append(
            "anomalous, #E == p: the Smart/Semaev additive transfer applies; "
            "the engine has no Q_p arithmetic and does not claim that break"
        )
    prime_order = bool(is_prime(n))
    if not prime_order:
        reasons.append(
            f"the order {n} is composite, so a subgroup order is needed "
            f"before any claim about a key is meaningful"
        )
    field_bits = p.bit_length()
    if field_bits < BAR_MIN_FIELD_BITS:
        reasons.append(
            f"the field is {field_bits} bits, below the {BAR_MIN_FIELD_BITS}-"
            f"bit bar: CALIBRATION"
        )
    degree = embedding_degree(p, n, embedding_cap) if prime_order else None
    if prime_order and degree is not None and degree < BAR_MIN_EMBEDDING_DEGREE:
        reasons.append(
            f"embedding degree {degree} < {BAR_MIN_EMBEDDING_DEGREE}: a "
            f"pairing transfer may apply"
        )
    elif prime_order and degree is None:
        reasons.append(
            f"no embedding degree below {embedding_cap} was found for the "
            f"subgroup order"
        )
    meets_bar = bool(
        field_bits >= BAR_MIN_FIELD_BITS
        and prime_order
        and not supersingular
        and not anomalous
        and (degree is None or degree >= BAR_MIN_EMBEDDING_DEGREE)
    )
    return {
        "curve": curve.describe(),
        "field_bits": field_bits,
        "order": n,
        "order_source": order_source,
        "order_proof": order_proof,
        "trace": trace,
        "order_is_prime": prime_order,
        "is_supersingular": bool(supersingular),
        "supersingular_basis": supersingular_basis,
        "is_anomalous": bool(anomalous),
        "embedding_degree": degree,
        "meets_bar": meets_bar,
        "verdict": "BAR" if meets_bar else "CALIBRATION",
        "reasons": reasons,
        "bar": {
            "field_bits": BAR_MIN_FIELD_BITS,
            "min_embedding_degree": BAR_MIN_EMBEDDING_DEGREE,
            "prime_order": True,
            "not_supersingular": True,
            "not_anomalous": True,
        },
    }


def bsgs(
    curve: WeierstrassCurve,
    generator: AffinePoint,
    target: AffinePoint,
    order: int,
    cap: int = 1 << 22,
) -> Dict[str, Any]:
    """``k`` with ``k G == Q`` by baby-step giant-step, refused above the cap.

    The cap counts table entries, which is the resource that actually runs
    out: ``sqrt(n)`` group elements held at once.
    """
    n = int(order)
    if n <= 0:
        raise CurveError("the order must be positive")
    width = isqrt(n) + 1
    if width > int(cap):
        raise CurveError(
            f"baby-step giant-step on a subgroup of order {n} needs {width} "
            f"table entries, above the cap of {int(cap)}.  Refused rather "
            f"than run past the memory the call is allowed"
        )
    table: Dict[Tuple[int, int], int] = {}
    current: Optional[AffinePoint] = None
    for j in range(width):
        if current is not None:
            table[(int(current.x), int(current.y))] = j
        current = curve.affine_add(current, generator)
    giant = curve.affine_scalar_multiply(width, generator)
    step = curve.affine_negate(giant) if giant is not None else None
    walk = target
    operations = width
    for i in range(width + 1):
        if walk is None:
            candidate = (i * width) % n
            if candidate:
                return {
                    "k": candidate,
                    "found": True,
                    "operations": operations,
                    "table_entries": width,
                    "method": "bsgs",
                }
            break
        key = (int(walk.x), int(walk.y))
        if key in table:
            candidate = (i * width + table[key]) % n
            if candidate:
                return {
                    "k": candidate,
                    "found": True,
                    "operations": operations,
                    "table_entries": width,
                    "method": "bsgs",
                }
        walk = curve.affine_add(walk, step)
        operations += 1
    return {
        "k": None,
        "found": False,
        "operations": operations,
        "table_entries": width,
        "method": "bsgs",
        "reason": (
            "no collision inside one period: either Q is not in the subgroup "
            "generated by G, or the order supplied is not its order"
        ),
    }


def solve(
    p: int,
    a: int,
    b: int,
    generator: Any,
    target: Any,
    order: Optional[int] = None,
    cap: int = 1 << 22,
    limit: int = COUNTING_LIMIT,
) -> Dict[str, Any]:
    """Recover ``k`` and attach the provenance block to the answer.

    ``status`` is the honest label: ``PASS`` only when the curve meets the
    bar *and* ``k G == Q`` exactly; ``CALIBRATION`` when the recovery is real
    but the curve is below the bar; ``REFUSED`` when the tool declined to
    run.  A ``PASS`` on a supersingular curve is not expressible here on
    purpose.
    """
    block = provenance(p, a, b, order, limit)
    curve = WeierstrassCurve(int(p), int(a), int(b))
    point = parse_point(generator, curve)
    if point is None:
        raise CurveError("the generator cannot be the point at infinity")
    destination = parse_point(target, curve)
    if destination is None:
        raise CurveError("the target cannot be the point at infinity")
    found = bsgs(curve, point, destination, block["order"], cap)
    verified = False
    if found.get("k") is not None:
        left = curve.affine_scalar_multiply(int(found["k"]), point)
        verified = point_payload(left) == point_payload(destination)
    status = "REFUSED"
    if found.get("k") is not None:
        status = "PASS" if (verified and block["meets_bar"]) else "CALIBRATION"
    return {
        "status": status,
        "k": found.get("k"),
        "verified_kG_equals_Q": bool(verified),
        "method": found.get("method"),
        "operations": found.get("operations"),
        "table_entries": found.get("table_entries"),
        "reason": found.get("reason", ""),
        "provenance": block,
        "note": (
            "a scalar is reported only beside the provenance block that says "
            "what it is worth; PASS requires meets_bar and kG == Q exactly"
        ),
    }


# ---------------------------------------------------------------------------
# FIX-F -- the exact-order challenge ladder
# ---------------------------------------------------------------------------
#
# A curve is only a fixture if its order is proved.  Counting #E by the
# Legendre sum is exact but linear in p, so it cannot reach the 48-bit bar.
# The ladder therefore *constructs* curves whose order is known by complex
# multiplication and then proves it the way any supplied order is proved:
# the order is prime, it lies in Hasse's interval, and it annihilates a
# point.
#
# The construction is the classical j = 0 family ``y^2 = x^3 + b`` over a
# prime ``p == 1 (mod 3)``.  For such a p there are integers ``t, s`` with
# ``4p = t^2 + 3 s^2``, and the six sextic twists have orders
# ``p + 1 - tau`` for ``tau`` in
# ``{+-t, +-(t + 3s)/2, +-(t - 3s)/2}``.  ``t`` and ``s`` come from
# Cornacchia's algorithm on ``x^2 + 3 y^2 = p``; which ``b`` realises a
# candidate order is then checked against the group law, not assumed.


def _sqrt_mod(value: int, p: int) -> int:
    """A square root of ``value`` modulo the odd prime ``p`` (Tonelli-Shanks)."""
    value %= p
    if value == 0:
        return 0
    if pow(value, (p - 1) // 2, p) != 1:
        raise CurveError(f"{value} is not a quadratic residue modulo {p}")
    if p % 4 == 3:
        return pow(value, (p + 1) // 4, p)
    q = p - 1
    shift = 0
    while q % 2 == 0:
        q //= 2
        shift += 1
    z = 2
    while pow(z, (p - 1) // 2, p) != p - 1:
        z += 1
    m = shift
    c = pow(z, q, p)
    t = pow(value, q, p)
    r = pow(value, (q + 1) // 2, p)
    while t != 1:
        i = 1
        probe = (t * t) % p
        while probe != 1:
            probe = (probe * probe) % p
            i += 1
        b = pow(c, 1 << (m - i - 1), p)
        r = (r * b) % p
        t = (t * b * b) % p
        c = (b * b) % p
        m = i
    return r


def _cornacchia_three(p: int) -> Optional[Tuple[int, int]]:
    """Solve ``x^2 + 3 y^2 = p`` for a prime ``p == 1 (mod 3)``.

    Cornacchia's algorithm: take a square root of ``-3`` modulo ``p``, run
    the Euclidean algorithm until the remainder drops below ``sqrt(p)``, and
    test whether the remainder's complement is three times a square.
    """
    root = _sqrt_mod(p - 3, p)
    for candidate in (root, p - root):
        a, b = p, candidate
        limit = isqrt(p)
        while b > limit:
            a, b = b, a % b
        x = b
        rest = p - x * x
        if rest > 0 and rest % 3 == 0:
            y = isqrt(rest // 3)
            if 3 * y * y == rest:
                return x, y
    return None


def _j0_traces(p: int) -> List[int]:
    """The six possible Frobenius traces of the sextic twists of j = 0."""
    solution = _cornacchia_three(p)
    if solution is None:
        return []
    x, y = solution
    t, s = 2 * x, 2 * y
    traces = {
        t,
        -t,
        (t + 3 * s) // 2,
        -(t + 3 * s) // 2,
        (t - 3 * s) // 2,
        -(t - 3 * s) // 2,
    }
    low, high = hasse_bounds(p)
    return [tau for tau in sorted(traces) if low <= p + 1 - tau <= high]


#: The ladder rungs DIRECTIVE 49-KEY names, plus the endgame curve.
LADDER_RUNGS: Tuple[int, ...] = (40, 44, 48, 56, 64)

_LADDER_CACHE: Dict[int, Dict[str, Any]] = {}
_SECP_CACHE: Dict[str, Any] = {}


def challenge_curve(
    bits: int,
    seed: int = 0,
    max_candidates: int = 600,
) -> Dict[str, Any]:
    """A prime-order j = 0 curve of exactly ``bits`` field bits.

    The order is published in the result and proved by Hasse uniqueness: it
    is prime, it lies inside ``[p + 1 - 2 sqrt(p), p + 1 + 2 sqrt(p)]``, and
    a sampled point is annihilated by it.  That is the same proof
    ``curve_provenance`` applies to a supplied order, so a ladder curve is
    not trusted for a different reason than any other curve.
    """
    bits = int(bits)
    if bits < 12:
        raise CurveError("the ladder starts at 12 bits")
    if bits in _LADDER_CACHE:
        return _LADDER_CACHE[bits]

    start = (1 << (bits - 1)) + 1
    if start % 2 == 0:
        start += 1
    while start % 3 != 1:  # p == 1 (mod 3), and +2 keeps it odd
        start += 2
    candidate = start
    examined = 0
    while examined < int(max_candidates):
        examined += 1
        p = candidate
        candidate += 6
        if p.bit_length() != bits or not is_prime(p):
            continue
        for trace in _j0_traces(p):
            order = p + 1 - trace
            if order <= 1 or order.bit_length() < bits - 1:
                continue
            if not is_prime(order) or order == p:
                continue  # composite, or anomalous (Smart's transfer applies)
            degree = embedding_degree(p, order, 10000)
            if degree is not None and degree < BAR_MIN_EMBEDDING_DEGREE:
                continue
            for b in range(1, 61):
                curve = WeierstrassCurve(p, 0, b)
                point = None
                for attempt in range(6):
                    found = curve.generate_point(seed, attempt)
                    if found is None:
                        continue
                    if curve.affine_scalar_multiply(order, found) is None:
                        point = found
                        break
                if point is None:
                    continue
                block = provenance(p, 0, b, order)
                entry = {
                    "name": f"ladder-{bits}",
                    "bits": bits,
                    "p": p,
                    "a": 0,
                    "b": b,
                    "order": order,
                    "trace": trace,
                    "generator": point_payload(point),
                    "construction": (
                        "j = 0 sextic twist; 4p = t^2 + 3 s^2 by Cornacchia, "
                        "order = p + 1 - trace, proved by Hasse uniqueness"
                    ),
                    "order_proof": block["order_proof"],
                    "provenance": block,
                    "searched_fields": examined,
                }
                _LADDER_CACHE[bits] = entry
                return entry
    raise CurveError(
        f"no prime-order curve of {bits} bits was found in "
        f"{int(max_candidates)} candidate fields"
    )


def secp256k1() -> Dict[str, Any]:
    """The endgame curve, with its published parameters and a proved order.

    The order is not taken on faith: it is prime, it lies in Hasse's
    interval, and it annihilates the standard generator, so Hasse uniqueness
    makes it the group order.
    """
    if _SECP_CACHE:
        return _SECP_CACHE
    p = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
    n = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
    gx = 0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798
    gy = 0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8
    block = provenance(p, 0, 7, n)
    point = AffinePoint(gx, gy)
    curve = WeierstrassCurve(p, 0, 7)
    if not curve.is_on_curve_point(point):
        raise CurveError("the secp256k1 generator is not on the curve")
    if curve.affine_scalar_multiply(n, point) is not None:
        raise CurveError("n * G is not the identity on secp256k1")
    _SECP_CACHE.update(
        {
            "name": "secp256k1",
            "bits": 256,
            "p": p,
            "a": 0,
            "b": 7,
            "order": n,
            "trace": p + 1 - n,
            "generator": point_payload(point),
            "construction": "the standard secp256k1 parameters",
            "order_proof": block["order_proof"],
            "generator_check": "n * G == O and G is on the curve",
            "provenance": block,
        }
    )
    return _SECP_CACHE


def challenge_ladder(bits: Optional[int] = None) -> Dict[str, Any]:
    """The whole ladder, or one rung, with provenance attached to each."""
    if bits is not None and int(bits) == 256:
        return {"count": 1, "curves": [secp256k1()]}
    rungs = [int(bits)] if bits is not None else list(LADDER_RUNGS)
    curves = [challenge_curve(rung) for rung in rungs]
    return {
        "count": len(curves),
        "curves": curves,
        "note": (
            "every order here is prime, inside Hasse's interval, and "
            "annihilates a sampled point, so it is proved rather than "
            "assumed; the 40- and 44-bit rungs are CALIBRATION under the bar"
        ),
    }


# ---------------------------------------------------------------------------
# FIX-I -- the structure radar
# ---------------------------------------------------------------------------


def rho_walk(
    curve: WeierstrassCurve,
    generator: AffinePoint,
    target: AffinePoint,
    order: int,
    fold: bool = False,
    cap: int = 1 << 22,
    seed: int = 0,
    step_count: int = 32,
    stop_at_repeat: bool = False,
) -> Dict[str, Any]:
    """A Pollard rho walk, with or without the negation fold.

    The walk is the measurement instrument behind the orbit claims: it is
    deterministic given ``seed``, it records the number of steps to a
    collision, and when the collision solves the discrete logarithm it
    verifies ``k G == Q`` before reporting ``k``.  With ``fold`` the walk
    canonicalises ``P`` and ``-P`` to one representative, which is the
    negation map applied to the *state* rather than merely mentioned.
    """
    n = int(order)
    rng = random.Random(int(seed) * 1000003 + (1 if fold else 0))
    steps: List[Tuple[AffinePoint, int, int]] = []
    while len(steps) < int(step_count):
        a = rng.randrange(1, n)
        b = rng.randrange(1, n)
        point = curve.affine_add(
            curve.affine_scalar_multiply(a, generator),
            curve.affine_scalar_multiply(b, target),
        )
        if point is not None:
            steps.append((point, a, b))
    if not steps:
        raise CurveError("the walk could not build a single step")

    p = curve.p
    current: Optional[AffinePoint] = generator
    a_coefficient, b_coefficient = 1, 0
    table: Dict[Any, Tuple[int, int]] = {}
    restarts = 0
    for step in range(int(cap)):
        if current is None:
            current, a_coefficient, b_coefficient = generator, 1, 0
        # The negation map lives in the *key*, not in the state: the walk
        # still moves by group translations, but P and -P share one entry.
        # Flipping the state instead would make the transitions fail to be
        # translations and the walk collapses into short cycles.
        key: Any = int(current.x) if fold else (int(current.x), int(current.y))
        previous = table.get(key)
        if previous is not None:
            a_previous, b_previous = previous
            candidates: List[int] = []
            denominator = (b_coefficient - b_previous) % n
            if denominator:
                candidates.append(
                    ((a_previous - a_coefficient) * pow(denominator, -1, n)) % n
                )
            if fold:
                total = (b_coefficient + b_previous) % n
                if total:
                    candidates.append(
                        (-(a_coefficient + a_previous) * pow(total, -1, n)) % n
                    )
            found = None
            for candidate in candidates:
                if candidate and point_payload(
                    curve.affine_scalar_multiply(candidate, generator)
                ) == point_payload(target):
                    found = candidate
                    break
            if found is not None or stop_at_repeat:
                return {
                    "found": found is not None,
                    "k": found,
                    "steps": step,
                    "fold": bool(fold),
                    "table_entries": len(table),
                    "restarts": restarts,
                    "verified": found is not None,
                    "stopped_at_repeat": bool(stop_at_repeat and found is None),
                }
            # A collision that does not solve the logarithm is a cycle on the
            # wrong pair of coefficients.  The classical remedy is to restart
            # the walk with a fresh history; the steps already spent are part
            # of the cost and are not hidden.
            restarts += 1
            if restarts > 8:
                return {
                    "found": False,
                    "k": None,
                    "steps": step,
                    "fold": bool(fold),
                    "table_entries": len(table),
                    "restarts": restarts,
                    "verified": False,
                    "reason": "eight collisions without a solving pair",
                }
            table.clear()
            current, a_coefficient, b_coefficient = generator, 1, 0
            continue
        table[key] = (a_coefficient, b_coefficient)
        mixed = (
            int(current.x) * 0x9E3779B97F4A7C15 + int(current.y)
        ) & 0xFFFFFFFFFFFFFFFF
        step_point, step_a, step_b = steps[mixed % len(steps)]
        current = curve.affine_add(current, step_point)
        a_coefficient = (a_coefficient + step_a) % n
        b_coefficient = (b_coefficient + step_b) % n
    return {
        "found": False,
        "k": None,
        "steps": int(cap),
        "fold": bool(fold),
        "table_entries": len(table),
        "restarts": restarts,
        "verified": False,
        "reason": "step cap reached before a solving collision",
    }


def _gauss_reduce(
    first: Tuple[int, int], second: Tuple[int, int]
) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    """Gauss reduction of a two-dimensional integer lattice basis."""
    while True:
        if first[0] ** 2 + first[1] ** 2 > second[0] ** 2 + second[1] ** 2:
            first, second = second, first
        norm = first[0] ** 2 + first[1] ** 2
        if norm == 0:
            return first, second
        mu = int(round((first[0] * second[0] + first[1] * second[1]) / norm))
        if mu == 0:
            return first, second
        second = (second[0] - mu * first[0], second[1] - mu * first[1])


def _glv_decompose(k: int, lam: int, n: int) -> Dict[str, Any]:
    """Write ``k = k1 + lam * k2 (mod n)`` with both halves about sqrt(n)."""
    first, second = _gauss_reduce((int(n), 0), ((-int(lam)) % n, 1))
    det = first[0] * second[1] - first[1] * second[0]
    if det == 0:
        return {"verified": False, "reason": "the reduced basis is singular"}
    best = None
    base_m1 = (k * second[1]) / det
    base_m2 = (first[0] * 0 - first[1] * k) / det
    for d1 in (-1, 0, 1):
        for d2 in (-1, 0, 1):
            m1 = round(base_m1) + d1
            m2 = round(base_m2) + d2
            k1 = k - (m1 * first[0] + m2 * second[0])
            k2 = -(m1 * first[1] + m2 * second[1])
            if (k1 + lam * k2 - k) % n != 0:
                continue
            size = max(abs(k1), abs(k2))
            if best is None or size < best[0]:
                best = (size, k1, k2)
    if best is None:
        return {"verified": False, "reason": "no decomposition satisfied the congruence"}
    return {
        "k1": best[1],
        "k2": best[2],
        "max_bits": max(abs(best[1]), abs(best[2])).bit_length(),
        "order_bits": n.bit_length(),
        "verified": True,
    }


def symmetry(
    p: int,
    a: int,
    b: int,
    order: Optional[int] = None,
    trials: int = 2,
    cap: int = 1 << 22,
    seed: int = 0,
) -> Dict[str, Any]:
    """Discover a curve's automorphism structure from its data alone.

    Nothing structural is supplied.  The j-invariant is computed; for
    ``j = 0`` a cube root of unity is found in the field and the map
    ``psi(x, y) = (zeta x, y)`` is checked onto the curve; for
    ``j = 1728`` a square root of -1 plays the same role.  The eigenvalue of
    the map modulo the subgroup order is found and verified by
    ``lam * G == psi(G)``, and the negation map is verified by
    ``P + (-P) == O``.  The predicted reduction is ``sqrt(d)``; the measured
    reduction comes from the same rho walk run with and without the fold.
    """
    block = provenance(p, a, b, order)
    n = int(block["order"])
    curve = WeierstrassCurve(int(p), int(a), int(b))
    generator = None
    for attempt in range(40):
        candidate_point = curve.generate_point(seed, attempt)
        if candidate_point is None:
            continue
        if curve.affine_scalar_multiply(n, candidate_point) is None:
            generator = candidate_point
            break
    if generator is None:
        raise CurveError("no point of the full order was found to test")

    negation_map = {
        "map": "(x, y) -> (x, -y)",
        "verified": curve.affine_add(
            generator, curve.affine_negate(generator)
        )
        is None,
        "quotient_size": 2,
        "predicted_reduction": float(2 ** 0.5),
    }

    automorphism_order = 2
    endomorphism: Optional[Dict[str, Any]] = None
    eigenvalues: List[int] = []
    if int(a) % int(p) == 0 and int(p) % 3 == 1:
        root = _sqrt_mod(int(p) - 3, int(p))
        zeta = ((-1 + root) * pow(2, -1, int(p))) % int(p)
        if pow(zeta, 3, int(p)) == 1 and zeta != 1:
            image = AffinePoint((zeta * generator.x) % int(p), generator.y)
            if curve.is_on_curve_point(image) and image != generator:
                automorphism_order = 6
                try:
                    lam_root = _sqrt_mod(n - 3, n)
                except CurveError:
                    lam_root = None
                if lam_root is not None:
                    for lam in (
                        ((-1 + lam_root) * pow(2, -1, n)) % n,
                        ((-1 - lam_root) * pow(2, -1, n)) % n,
                    ):
                        if (lam * lam + lam + 1) % n == 0 and point_payload(
                            curve.affine_scalar_multiply(lam, generator)
                        ) == point_payload(image):
                            eigenvalues.append(int(lam))
                endomorphism = {
                    "name": "psi(x, y) = (zeta * x, y), zeta^3 = 1",
                    "zeta": int(zeta),
                    "image_of_G": point_payload(image),
                    "image_is_on_curve": True,
                    "discovered_from": (
                        "j = 0 and p == 1 (mod 3); zeta by Tonelli-Shanks"
                    ),
                }
    elif int(b) % int(p) == 0 and int(p) % 4 == 1:
        i_root = _sqrt_mod(int(p) - 1, int(p))
        image = AffinePoint(
            (-generator.x) % int(p), (i_root * generator.y) % int(p)
        )
        if curve.is_on_curve_point(image) and image != generator:
            automorphism_order = 4
            try:
                lam_root = _sqrt_mod(n - 1, n)
            except CurveError:
                lam_root = None
            if lam_root is not None:
                for lam in (lam_root, n - lam_root):
                    if (lam * lam + 1) % n == 0 and point_payload(
                        curve.affine_scalar_multiply(lam, generator)
                    ) == point_payload(image):
                        eigenvalues.append(int(lam))
            endomorphism = {
                "name": "psi(x, y) = (-x, i * y), i^2 = -1",
                "i": int(i_root),
                "image_of_G": point_payload(image),
                "image_is_on_curve": True,
                "discovered_from": (
                    "j = 1728 and p == 1 (mod 4); i by Tonelli-Shanks"
                ),
            }

    decomposition = None
    if eigenvalues:
        decomposition = _glv_decompose(123456789 % n, eigenvalues[0], n)

    measured: Optional[Dict[str, Any]] = None
    if trials:
        target_scalar = (int(seed) * 2654435761 + 12345) % (n - 1) + 1
        target = curve.affine_scalar_multiply(target_scalar, generator)
        plain: List[int] = []
        folded: List[int] = []
        for trial in range(int(trials)):
            plain_walk = rho_walk(
                curve,
                generator,
                target,
                n,
                fold=False,
                cap=cap,
                seed=seed + trial,
                stop_at_repeat=True,
            )
            fold_walk = rho_walk(
                curve,
                generator,
                target,
                n,
                fold=True,
                cap=cap,
                seed=seed + trial,
                stop_at_repeat=True,
            )
            plain.append(int(plain_walk["steps"]))
            folded.append(int(fold_walk["steps"]))

        def _median(values: List[int]) -> int:
            ordered = sorted(values)
            return ordered[len(ordered) // 2]

        plain_median = _median(plain)
        fold_median = _median(folded)
        measured = {
            "plain_steps": plain,
            "folded_steps": folded,
            "plain_median": plain_median,
            "folded_median": fold_median,
            "median_reduction": (plain_median / fold_median) if fold_median else None,
            "trials": int(trials),
            "method": (
                "first repeat of the walk's stored state, median over trials; "
                "the walk is identical except that the folded one canonicalises "
                "P and -P"
            ),
        }

    return {
        "curve": curve.describe(),
        "order": n,
        "j_invariant": int(curve.j_invariant()),
        "negation_map": negation_map,
        "automorphism_order": automorphism_order,
        "endomorphism": endomorphism,
        "eigenvalues": eigenvalues,
        "eigenvalue_verified": bool(eigenvalues),
        "glv": decomposition,
        "predicted_reduction": float(automorphism_order) ** 0.5,
        "measured": measured,
        "detection_source": (
            "curve coefficients and field arithmetic only; no structure was "
            "supplied to the detector"
        ),
        "provenance": block,
    }


def twist(
    p: int,
    a: int,
    b: int,
    order: Optional[int] = None,
) -> Dict[str, Any]:
    """The quadratic twist of ``E``, its order, and whether it is usable.

    For a non-residue ``c`` the twist is ``y^2 = x^3 + a c^2 x + b c^3`` and
    its order is ``2p + 2 - #E``.  The point count is checked against the
    group law, and the twist is only called usable when its order is prime:
    a composite twist order is a Pohlig-Hellman invitation, not a target.
    """
    block = provenance(int(p), int(a), int(b), order)
    q = int(p)
    n = int(block["order"])
    c = 2
    while pow(c, (q - 1) // 2, q) != q - 1:
        c += 1
        if c > 1000:
            raise CurveError("no small quadratic non-residue was found")
    a2 = (int(a) * c * c) % q
    b2 = (int(b) * c * c * c) % q
    twin = WeierstrassCurve(q, a2, b2)
    twin_order = 2 * q + 2 - n
    sample_ok = False
    if twin_order > 1:
        for attempt in range(20):
            point = twin.generate_point(0, attempt)
            if point is None:
                continue
            sample_ok = twin.affine_scalar_multiply(twin_order, point) is None
            break
    prime = bool(is_prime(twin_order)) if twin_order > 1 else False
    return {
        "curve": twin.describe(),
        "non_residue": int(c),
        "order": twin_order,
        "order_is_prime": prime,
        "order_is_composite": bool(twin_order > 1 and not prime),
        "order_relation": "2p + 2 - #E",
        "sample_annihilated": bool(sample_ok),
        "usable_for_a_bar_recovery": bool(prime and twin_order != q),
        "reason": (
            "the twist order is prime, so it is a legitimate curve"
            if prime
            else "the twist order is composite: Pohlig-Hellman would dismantle "
            "it, so a solve there measures the factorisation, not the curve"
        ),
        "source_provenance": block,
    }






