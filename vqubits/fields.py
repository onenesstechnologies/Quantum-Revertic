"""Finite fields, computed exactly.

Several of the campaign's techniques need arithmetic in a field rather than
in the integers: an identity that holds over the rationals need not hold in
characteristic ``p``.  This module provides the two fields that the
campaign uses, and it provides them *exactly* -- every element is a Python
``int`` and every operation is an integer operation, so no rounding can
enter.

Two fields are provided:

``PrimeField(p)``
    The integers modulo a prime ``p``.  Addition and multiplication are
    reduction modulo ``p``; inversion uses Fermat's little theorem,
    ``a^(p-2) mod p``, which is the inverse of ``a`` for every non-zero
    ``a``.

``BinaryField(k)``
    The field ``GF(2^k)``, implemented as bit-packed polynomials modulo an
    irreducible polynomial.  Addition is exclusive-or; multiplication is a
    carry-less product followed by reduction.

Both fields are *checked*, not assumed.  A prime modulus is verified with a
deterministic Miller-Rabin test before the field is built, and the
irreducible polynomial of a binary field is verified by the standard
factorisation criterion.  A field that cannot be constructed is refused
rather than silently used.

The workloads here are benign: the moduli are small primes chosen for
teaching, and no experiment targets a real cryptographic key, a funded
wallet or any third-party system.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Iterator, List, Optional, Tuple

__all__ = [
    "FieldError",
    "PrimeField",
    "BinaryField",
    "is_prime",
    "irreducible_polynomial",
    "is_irreducible_binary",
]


class FieldError(ValueError):
    """A field could not be constructed, or an operation left the field."""


# ---------------------------------------------------------------------------
# Primality
# ---------------------------------------------------------------------------

#: The bases that make Miller-Rabin deterministic below 3.3 * 10^24.
_MILLER_RABIN_BASES: Tuple[int, ...] = (
    2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37,
)


def _small_primes(limit: int) -> Tuple[int, ...]:
    """The primes up to ``limit``, by trial division."""
    out: List[int] = []
    candidate = 2
    while candidate <= limit:
        prime = True
        for known in out:
            if known * known > candidate:
                break
            if candidate % known == 0:
                prime = False
                break
        if prime:
            out.append(candidate)
        candidate += 1
    return tuple(out)


#: The primes below 1000, used to divide small candidates quickly.
_TRIAL_DIVISORS: Tuple[int, ...] = _small_primes(1000)


def is_prime(value: int) -> bool:
    """True when ``value`` is prime.

    The test is deterministic rather than probabilistic: for every modulus
    this project uses the Miller-Rabin bases below are known to be
    conclusive, so the answer does not depend on a random draw.
    """
    number = int(value)
    if number < 2:
        return False
    for prime in _TRIAL_DIVISORS:
        if number == prime:
            return True
        if number % prime == 0:
            return False
    exponent = number - 1
    trailing = 0
    while exponent % 2 == 0:
        exponent //= 2
        trailing += 1
    for base in _MILLER_RABIN_BASES:
        if base % number == 0:
            continue
        witness = pow(base, exponent, number)
        if witness in (1, number - 1):
            continue
        for _ in range(trailing - 1):
            witness = witness * witness % number
            if witness == number - 1:
                break
        else:
            return False
    return True


# ---------------------------------------------------------------------------
# Binary polynomials
# ---------------------------------------------------------------------------


def _gf2_degree(value: int) -> int:
    """The degree of a bit-packed polynomial over GF(2)."""
    return int(value).bit_length() - 1


def _gf2_mod(value: int, modulus: int) -> int:
    """Reduce a bit-packed polynomial modulo ``modulus``."""
    remainder = int(value)
    degree = _gf2_degree(modulus)
    while remainder and _gf2_degree(remainder) >= degree:
        remainder ^= modulus << (_gf2_degree(remainder) - degree)
    return remainder


def _gf2_mulmod(left: int, right: int, modulus: int) -> int:
    """The carry-less product of two polynomials, reduced modulo ``modulus``."""
    product = 0
    left = int(left)
    right = int(right)
    while right:
        if right & 1:
            product ^= left
        right >>= 1
        left <<= 1
    return _gf2_mod(product, modulus)


def _gf2_powmod(base: int, exponent: int, modulus: int) -> int:
    """``base ** exponent`` in the ring ``GF(2)[x] / modulus``."""
    result = 1
    base = _gf2_mod(base, modulus)
    power = int(exponent)
    while power:
        if power & 1:
            result = _gf2_mulmod(result, base, modulus)
        base = _gf2_mulmod(base, base, modulus)
        power >>= 1
    return result


def _gf2_gcd(left: int, right: int) -> int:
    """The greatest common divisor of two bit-packed polynomials."""
    a = int(left)
    b = int(right)
    while b:
        a, b = b, _gf2_mod(a, b)
    return a


def is_irreducible_binary(polynomial: int) -> bool:
    """True when a bit-packed polynomial is irreducible over GF(2).

    The criterion is the standard one: a polynomial of degree ``n`` is
    irreducible when it divides ``x^(2^n) - x`` and shares no factor with
    ``x^(2^(n/q)) - x`` for every prime divisor ``q`` of ``n``.
    """
    modulus = int(polynomial)
    degree = _gf2_degree(modulus)
    if degree < 1:
        return False
    if not modulus & 1:
        # A polynomial with an even constant term has the factor ``x``.
        return False
    if _gf2_powmod(2, 1 << degree, modulus) != 2:
        return False
    n = degree
    divisor = 2
    remaining = n
    factors: List[int] = []
    while divisor * divisor <= remaining:
        if remaining % divisor == 0:
            factors.append(divisor)
            while remaining % divisor == 0:
                remaining //= divisor
        divisor += 1
    if remaining > 1:
        factors.append(remaining)
    for q in factors:
        common = _gf2_gcd(modulus, _gf2_powmod(2, 1 << (n // q), modulus) ^ 2)
        if common != 1:
            return False
    return True


def irreducible_polynomial(degree: int) -> int:
    """The bit-packed irreducible polynomial of degree ``degree`` over GF(2).

    The search starts from ``x^degree + x + 1`` and walks upwards.  The
    result is *verified* before it is returned.
    """
    wanted = int(degree)
    if wanted < 1:
        raise FieldError("a binary field needs a degree of at least one")
    if wanted == 1:
        # The only irreducible polynomial of degree one is x + 1.
        return 0b11
    candidate = (1 << wanted) | 0b11
    limit = 1 << (wanted + 1)
    while candidate < limit:
        if is_irreducible_binary(candidate):
            return candidate
        candidate += 2
    raise FieldError(f"no irreducible polynomial of degree {wanted} was found")


# ---------------------------------------------------------------------------
# The fields
# ---------------------------------------------------------------------------


class PrimeField:
    """The integers modulo a prime.

    Every element is represented by an integer in ``[0, p)``.  The
    constructor refuses a modulus that is not prime, because arithmetic
    modulo a composite is not a field and every field axiom below would
    then be false.
    """

    __slots__ = ("p", "_inverse_cache")

    def __init__(self, p: int) -> None:
        modulus = int(p)
        if modulus < 2:
            raise FieldError(f"{modulus} is not a prime modulus")
        if not is_prime(modulus):
            raise FieldError(f"{modulus} is not a prime, so the field is not a field")
        self.p = modulus
        self._inverse_cache: Dict[int, int] = {}

    def __repr__(self) -> str:
        return f"PrimeField({self.p})"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, PrimeField) and other.p == self.p

    def __hash__(self) -> int:
        return hash(("PrimeField", self.p))

    @property
    def characteristic(self) -> int:
        """The characteristic of the field, which is its modulus."""
        return self.p

    @property
    def cardinality(self) -> int:
        """How many elements the field has."""
        return self.p

    def elements(self) -> Iterator[int]:
        """Every element, in increasing order."""
        return iter(range(self.p))

    def reduce(self, value: int) -> int:
        """Bring an integer into the field."""
        return int(value) % self.p

    # -- arithmetic --------------------------------------------------------
    def add(self, left: int, right: int) -> int:
        return (int(left) + int(right)) % self.p

    def sub(self, left: int, right: int) -> int:
        return (int(left) - int(right)) % self.p

    def mul(self, left: int, right: int) -> int:
        return (int(left) * int(right)) % self.p

    def neg(self, value: int) -> int:
        return (-int(value)) % self.p

    def inv(self, value: int) -> int:
        """The multiplicative inverse of a non-zero element."""
        element = int(value) % self.p
        if element == 0:
            raise FieldError("zero has no multiplicative inverse")
        cached = self._inverse_cache.get(element)
        if cached is not None:
            return cached
        # Fermat's little theorem: a^(p-1) == 1, so a^(p-2) == a^-1.
        inverse = pow(element, self.p - 2, self.p)
        self._inverse_cache[element] = inverse
        return inverse

    def div(self, left: int, right: int) -> int:
        """The exact quotient ``left / right`` inside the field."""
        return self.mul(left, self.inv(right))

    def pow(self, base: int, exponent: int) -> int:
        """``base ** exponent`` inside the field."""
        return pow(int(base) % self.p, int(exponent), self.p)

    def sqrt(self, value: int) -> Optional[int]:
        """A square root of ``value``, or ``None`` when it has none.

        The square root of a quadratic residue modulo a prime congruent to
        3 mod 4 is ``value^((p+1)/4)``; for other primes that exponent does
        not apply, so the general Tonelli-Shanks method is used instead.
        """
        element = int(value) % self.p
        if element == 0:
            return 0
        if self.p % 4 == 3:
            candidate = self.pow(element, (self.p + 1) // 4)
            if self.mul(candidate, candidate) == element:
                return candidate
            return None
        return self._tonelli_shanks(element)

    def _tonelli_shanks(self, element: int) -> Optional[int]:
        """The general square-root algorithm for a prime modulus."""
        p = self.p
        if self.pow(element, (p - 1) // 2) != 1:
            return None
        # Write p - 1 as q * 2^s with q odd.
        q = p - 1
        s = 0
        while q % 2 == 0:
            q //= 2
            s += 1
        # Find a quadratic non-residue.
        z = 2
        while self.pow(z, (p - 1) // 2) != p - 1:
            z += 1
        m = s
        c = self.pow(z, q)
        t = self.pow(element, q)
        r = self.pow(element, (q + 1) // 2)
        while t != 1:
            i = 0
            temp = t
            while temp != 1:
                temp = self.mul(temp, temp)
                i += 1
                if i == m:
                    return None
            b = self.pow(c, 1 << (m - i - 1))
            m = i
            c = self.mul(b, b)
            t = self.mul(t, c)
            r = self.mul(r, b)
        return r

    # -- verification ------------------------------------------------------
    def check_axioms(self, samples: int = 64, seed: int = 0) -> Dict[str, Any]:
        """Check the field axioms on sampled elements.

        The checks are the ones that distinguish a field from a ring: the
        existence of an inverse for every non-zero element, and the
        cancellation law.  A modulus that is not prime fails the inverse
        check, which is why the constructor refuses it in the first place.
        """
        import random

        rng = random.Random(int(seed))
        failures: List[str] = []
        checked = 0
        for _ in range(int(samples)):
            a = rng.randrange(self.p)
            b = rng.randrange(self.p)
            c = rng.randrange(self.p)
            if self.add(a, b) != self.add(b, a):
                failures.append("addition is not commutative")
            if self.mul(a, b) != self.mul(b, a):
                failures.append("multiplication is not commutative")
            if self.add(a, self.neg(a)) != 0:
                failures.append("the additive inverse failed")
            if self.mul(a, self.add(b, c)) != self.add(self.mul(a, b), self.mul(a, c)):
                failures.append("multiplication is not distributive")
            if a != 0 and self.mul(a, self.inv(a)) != 1:
                failures.append("the multiplicative inverse failed")
            if a != 0:
                # Cancellation: a * b == a * c implies b == c.
                if self.mul(a, b) == self.mul(a, c) and b != c:
                    failures.append("cancellation failed")
            checked += 1
        return {
            "field": f"GF({self.p})",
            "checked": checked,
            "failures": failures,
            "is_field": not failures,
        }


class BinaryField:
    """The field ``GF(2^k)``, as bit-packed polynomials.

    An element is an integer whose bits are the polynomial's coefficients.
    Addition is exclusive-or because the characteristic is two; addition and
    subtraction are the same operation, which is a property of every field
    of characteristic two and is checked by the axioms below.
    """

    __slots__ = ("k", "modulus")

    def __init__(self, k: int, modulus: Optional[int] = None) -> None:
        degree = int(k)
        if degree < 1:
            raise FieldError("a binary field needs a degree of at least one")
        if degree == 1:
            # GF(2): the field with one bit.
            self.k = 1
            self.modulus = 0b11
            return
        chosen = (
            int(modulus)
            if modulus is not None
            else irreducible_polynomial(degree)
        )
        if _gf2_degree(chosen) != degree:
            raise FieldError(
                f"the polynomial has degree {_gf2_degree(chosen)}, not {degree}"
            )
        if not is_irreducible_binary(chosen):
            raise FieldError(
                f"0b{chosen:b} is not irreducible, so the quotient is not a field"
            )
        self.k = degree
        self.modulus = chosen

    def __repr__(self) -> str:
        return f"BinaryField(2^{self.k}, modulus=0b{self.modulus:b})"

    @property
    def characteristic(self) -> int:
        return 2

    @property
    def cardinality(self) -> int:
        return 1 << self.k

    def elements(self) -> Iterator[int]:
        return iter(range(1 << self.k))

    def reduce(self, value: int) -> int:
        return int(value) & ((1 << self.k) - 1)

    # -- arithmetic --------------------------------------------------------
    def add(self, left: int, right: int) -> int:
        return self.reduce(int(left) ^ int(right))

    def sub(self, left: int, right: int) -> int:
        return self.add(left, right)

    def mul(self, left: int, right: int) -> int:
        return _gf2_mulmod(self.reduce(left), self.reduce(right), self.modulus)

    def neg(self, value: int) -> int:
        # In characteristic two, -x == x.
        return self.reduce(value)

    def inv(self, value: int) -> int:
        element = self.reduce(value)
        if element == 0:
            raise FieldError("zero has no multiplicative inverse")
        # GF(2^k)^* is cyclic of order 2^k - 1, so a^(2^k - 2) == a^-1.
        return _gf2_powmod(element, (1 << self.k) - 2, self.modulus)

    def div(self, left: int, right: int) -> int:
        return self.mul(left, self.inv(right))

    def pow(self, base: int, exponent: int) -> int:
        return _gf2_powmod(self.reduce(base), int(exponent), self.modulus)

    def check_axioms(self, samples: int = 64, seed: int = 0) -> Dict[str, Any]:
        """Check the field axioms on sampled elements."""
        import random

        rng = random.Random(int(seed))
        failures: List[str] = []
        for _ in range(int(samples)):
            a = rng.randrange(self.cardinality)
            b = rng.randrange(self.cardinality)
            c = rng.randrange(self.cardinality)
            if self.add(a, b) != self.add(b, a):
                failures.append("addition is not commutative")
            if self.mul(a, b) != self.mul(b, a):
                failures.append("multiplication is not commutative")
            if self.add(a, self.neg(a)) != 0:
                failures.append("the additive inverse failed")
            if self.mul(a, self.add(b, c)) != self.add(self.mul(a, b), self.mul(a, c)):
                failures.append("multiplication is not distributive")
            if a != 0 and self.mul(a, self.inv(a)) != 1:
                failures.append("the multiplicative inverse failed")
        return {
            "field": f"GF(2^{self.k})",
            "checked": int(samples),
            "failures": failures,
            "is_field": not failures,
        }
