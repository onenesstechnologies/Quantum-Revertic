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

from math import isqrt
from typing import Any, Dict, List, Optional, Tuple

from .curves import AffinePoint, CurveError, WeierstrassCurve
from .fields import is_prime

__all__ = [
    "BAR_MIN_EMBEDDING_DEGREE",
    "BAR_MIN_FIELD_BITS",
    "bsgs",
    "embedding_degree",
    "hasse_bounds",
    "order_by_counting",
    "order_by_legendre",
    "parse_point",
    "point_payload",
    "provenance",
    "solve",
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
