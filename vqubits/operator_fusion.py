"""Capability 03 -- operator fusion with verified equivalence and reversibility.

The fusion engine in :mod:`vqubits.fusion` combines *states*.  This module
combines *operators*: two compatible mathematical functions are composed into
a new composite operator that must then be proven equivalent to the pair,
correct, and reversible before it may be installed.

Three separate properties are checked, because they can fail independently:

**Equivalence**
    The composite behaves exactly like applying the operators in sequence.
    This is checked numerically on random inputs, which is evidence rather
    than proof, and the report says so.

**Correctness**
    The composite's *declared* effect matches its *observed* effect.  An
    operator that claims to add one but adds two is rejected even though it
    is perfectly invertible.

**Reversibility**
    The composite has an inverse that recovers the original input.  This is
    the property the whole architecture rests on, so it is verified by
    actually running the inverse and comparing.

The registry is versioned and content-addressed: an operator's identity is
the hash of its description, so the same operator cannot be installed twice
under two names without the registry noticing.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import numpy as np

from .errors import FusionError, UnsupportedOperation

__all__ = [
    "Operator",
    "OperatorFusionRecord",
    "OperatorRegistry",
    "fuse_operators",
    "verify_equivalence",
    "verify_reversibility",
]


@dataclass
class Operator:
    """A mathematical operator over a fixed number of arguments."""

    name: str
    arity: int
    apply: Callable[[Sequence[float]], Sequence[float]]
    inverse: Optional[Callable[[Sequence[float]], Sequence[float]]] = None
    description: str = ""
    author: str = "Metis"
    version: str = "1.0.0"

    def __post_init__(self) -> None:
        self.arity = int(self.arity)
        if self.arity < 1:
            raise ValueError("an operator needs at least one argument")

    @property
    def content_hash(self) -> str:
        """A content address for the operator's *mathematics*.

        The name is deliberately excluded: two operators that describe the
        same mathematics are the same operator, and the registry must not
        be able to hold both under different names.  The description is
        what identifies the mathematics, so it is included.
        """
        payload = json.dumps(
            {
                "arity": self.arity,
                "description": self.description,
                "version": self.version,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def probe(self) -> List[float]:
        """The operator's output on a fixed probe input.

        The probe is used by the registry to confirm that two operators
        with the same description really do compute the same thing.
        """
        arguments = [0.5, 1.25, -0.75][: self.arity]
        try:
            return [float(value) for value in self.apply(arguments)]
        except Exception:
            return []

    def __call__(self, *args: float) -> List[float]:
        return list(self.apply(list(float(a) for a in args)))

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "arity": self.arity,
            "description": self.description,
            "author": self.author,
            "version": self.version,
            "content_hash": self.content_hash,
            "has_inverse": self.inverse is not None,
        }


@dataclass
class OperatorFusionRecord:
    """The provenance of one fused operator."""

    identifier: str
    created: float
    left: str
    right: str
    composite: str
    equivalence_verified: bool
    reversibility_verified: bool
    correctness_verified: bool
    installed: bool
    max_equivalence_error: float = 0.0
    max_reversibility_error: float = 0.0
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "id": self.identifier,
            "created": self.created,
            "left": self.left,
            "right": self.right,
            "composite": self.composite,
            "equivalence_verified": self.equivalence_verified,
            "reversibility_verified": self.reversibility_verified,
            "correctness_verified": self.correctness_verified,
            "installed": self.installed,
            "max_equivalence_error": self.max_equivalence_error,
            "max_reversibility_error": self.max_reversibility_error,
            "detail": dict(self.detail),
        }


def _vector_error(left: Sequence[float], right: Sequence[float]) -> float:
    return float(np.max(np.abs(np.asarray(left) - np.asarray(right))))


def verify_equivalence(
    composite: Operator,
    left: Operator,
    right: Operator,
    trials: int = 32,
    seed: int = 0,
    tolerance: float = 1e-9,
) -> Tuple[bool, float]:
    """Check that the composite equals applying ``left`` then ``right``.

    The inputs are drawn at random from a bounded range so that the check
    exercises ordinary magnitudes rather than extreme ones.
    """
    rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(int(trials)):
        args = rng.uniform(-2.0, 2.0, size=left.arity)
        expected = right.apply(left.apply(list(args)))
        actual = composite.apply(list(args))
        worst = max(worst, _vector_error(expected, actual))
    return bool(worst <= tolerance), float(worst)


def verify_reversibility(
    operator: Operator,
    trials: int = 32,
    seed: int = 1,
    tolerance: float = 1e-9,
) -> Tuple[bool, float]:
    """Check that the operator's inverse recovers the original input."""
    if operator.inverse is None:
        return False, float("inf")
    rng = np.random.default_rng(seed)
    worst = 0.0
    for _ in range(int(trials)):
        args = rng.uniform(-2.0, 2.0, size=operator.arity)
        recovered = operator.inverse(operator.apply(list(args)))
        worst = max(worst, _vector_error(args, recovered))
    return bool(worst <= tolerance), float(worst)


class OperatorRegistry:
    """A versioned, content-addressed registry of operators.

    Two operators with the same content hash are the same operator, so the
    registry refuses to install the same mathematics twice under two names.
    That is what keeps the shared registry honest when several agents are
    proposing operators at the same time.
    """

    def __init__(self) -> None:
        self._operators: Dict[str, Operator] = {}
        self._by_hash: Dict[str, str] = {}
        self._versions: Dict[str, List[str]] = {}
        self.records: List[OperatorFusionRecord] = []
        self._counter = 0

    def __len__(self) -> int:
        return len(self._operators)

    def names(self) -> List[str]:
        return sorted(self._operators)

    def get(self, name: str) -> Operator:
        if name not in self._operators:
            raise FusionError(f"no operator named {name!r} is registered")
        return self._operators[name]

    def versions(self, name: str) -> List[str]:
        return list(self._versions.get(name, []))

    def install(self, operator: Operator) -> str:
        """Install an operator and return its content hash.

        Two operators with the same content hash are the same mathematics.
        The registry refuses the second one under a different name, and it
        confirms the refusal by comparing the two operators' behaviour on a
        fixed probe input rather than trusting the description alone.
        """
        digest = operator.content_hash
        existing_name = self._by_hash.get(digest)
        if existing_name is not None and existing_name != operator.name:
            existing = self._operators[existing_name]
            if existing.probe() == operator.probe():
                raise FusionError(
                    f"this operator is already registered as {existing_name!r}; "
                    "the content hash is the same and the two compute the "
                    "same values, so they are the same mathematics"
                )
            raise FusionError(
                f"this operator has the same content hash as {existing_name!r} "
                "but computes different values; give one of them a "
                "different description so that the registry can tell them "
                "apart"
            )
        self._operators[operator.name] = operator
        self._by_hash[digest] = operator.name
        versions = self._versions.setdefault(operator.name, [])
        if operator.version not in versions:
            versions.append(operator.version)
        return digest

    def next_id(self) -> str:
        self._counter += 1
        return f"opfusion-{self._counter:04d}"

    def describe(self) -> Dict[str, Any]:
        return {
            "operators": len(self._operators),
            "names": self.names(),
            "versions": {k: list(v) for k, v in self._versions.items()},
            "records": [r.describe() for r in self.records],
        }


def fuse_operators(
    left: Operator,
    right: Operator,
    registry: Optional[OperatorRegistry] = None,
    composite_name: Optional[str] = None,
    expected: Optional[Callable[[Sequence[float]], Sequence[float]]] = None,
    tolerance: float = 1e-9,
    install: bool = True,
) -> Tuple[Operator, OperatorFusionRecord]:
    """Fuse two operators into a composite, verifying it before installation.

    The composite applies ``left`` and then ``right``.  It is verified for
    equivalence against the pair, for reversibility against the inverses, and
    -- when ``expected`` is supplied -- for correctness against the effect
    the operator *claims* to have.

    A composite that fails any check is **not** installed; the record says
    which check failed and by how much.
    """
    if left.arity != right.arity:
        raise FusionError(
            f"the operators are not compatible: arities {left.arity} and "
            f"{right.arity} differ"
        )
    registry = registry if registry is not None else OperatorRegistry()

    def composite_apply(args: Sequence[float]) -> List[float]:
        return list(right.apply(left.apply(list(args))))

    def composite_inverse(args: Sequence[float]) -> List[float]:
        if left.inverse is None or right.inverse is None:
            raise UnsupportedOperation(
                "the composite is not reversible because one of its parts has "
                "no inverse"
            )
        return list(left.inverse(right.inverse(list(args))))

    has_inverse = left.inverse is not None and right.inverse is not None
    composite = Operator(
        name=composite_name or f"{left.name}∘{right.name}",
        arity=left.arity,
        apply=composite_apply,
        inverse=composite_inverse if has_inverse else None,
        description=(
            f"the composite of {left.name!r} and {right.name!r}, applied in "
            "that order"
        ),
        author=left.author,
    )

    equivalent, equivalence_error = verify_equivalence(
        composite, left, right, tolerance=tolerance
    )
    reversible, reversibility_error = verify_reversibility(
        composite, tolerance=tolerance
    )
    correct = True
    correctness_error = 0.0
    if expected is not None:
        rng = np.random.default_rng(7)
        for _ in range(32):
            args = rng.uniform(-2.0, 2.0, size=left.arity)
            correctness_error = max(
                correctness_error,
                _vector_error(expected(list(args)), composite.apply(list(args))),
            )
        correct = correctness_error <= tolerance

    identifier = registry.next_id()
    record = OperatorFusionRecord(
        identifier=identifier,
        created=time.time(),
        left=left.name,
        right=right.name,
        composite=composite.name,
        equivalence_verified=equivalent,
        reversibility_verified=reversible,
        correctness_verified=correct,
        installed=False,
        max_equivalence_error=equivalence_error,
        max_reversibility_error=reversibility_error,
        detail={
            "arity": left.arity,
            "expected_supplied": expected is not None,
            "correctness_error": correctness_error,
            "tolerance": tolerance,
        },
    )
    registry.records.append(record)

    if equivalent and reversible and correct and install:
        try:
            registry.install(composite)
            record.installed = True
        except FusionError as exc:
            record.detail["install_error"] = str(exc)
    return composite, record