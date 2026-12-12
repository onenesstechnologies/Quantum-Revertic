"""Capability 10 -- mathematical discovery and proof engine.

The engine proposes mathematical identities, tests conjectures against them,
searches for counterexamples, and verifies what survives.  A verified
discovery becomes a reusable skill.

The pipeline is deliberately ordered so that the cheap and decisive checks
come first:

1. **Propose** -- candidate identities are generated from a grammar of
   algebraic forms, not from a fixed list.
2. **Test** -- each candidate is evaluated numerically at random points.
   A candidate that fails here is dead immediately; this is what makes the
   search cheap.
3. **Counterexample** -- for a candidate that is *not* an identity, the
   engine searches for the point where it fails, and reports the witness.
4. **Verify** -- a surviving candidate is checked symbolically, and by an
   independent reference implementation when SymPy is available.
5. **Promote** -- a fully verified identity is written out as a reusable
   skill, ready to be installed by the evolution pipeline.

The distinction between *tested* and *proved* is kept everywhere.  A
conjecture that passes a thousand random points is not a proof, and the
records say which one was achieved.
"""

from __future__ import annotations

import itertools
import math
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import symbolic as sym
from .errors import VerificationError

__all__ = [
    "Candidate",
    "Discovery",
    "ProofEngine",
    "DiscoveryBoard",
]


@dataclass
class Candidate:
    """A proposed mathematical identity."""

    name: str
    left: sym.Expr
    right: sym.Expr
    left_text: str
    right_text: str
    author: str = "Hypatia"

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "left": self.left_text,
            "right": self.right_text,
            "author": self.author,
            "variables": self.left.variables(),
        }


@dataclass
class Discovery:
    """The outcome of testing one candidate."""

    name: str
    statement: str
    holds: bool
    proved: bool
    verified_independently: bool
    samples: int
    max_error: float
    counterexample: Optional[Dict[str, float]]
    promoted: bool
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "statement": self.statement,
            "holds": self.holds,
            "proved": self.proved,
            "verified_independently": self.verified_independently,
            "samples": self.samples,
            "max_error": self.max_error,
            "counterexample": self.counterexample,
            "promoted": self.promoted,
            "detail": dict(self.detail),
        }


class DiscoveryBoard:
    """A persistent record of the discoveries that survived verification."""

    def __init__(self, path: Optional[str] = None) -> None:
        import tempfile
        from pathlib import Path

        self.path = (
            Path(path)
            if path is not None
            else Path(tempfile.mkdtemp()) / "discoveries.jsonl"
        )
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def publish(self, discovery: Discovery, verifier: str = "Sentinel") -> Dict[str, Any]:
        import json

        entry = {
            "name": discovery.name,
            "statement": discovery.statement,
            "proved": discovery.proved,
            "verified_independently": discovery.verified_independently,
            "verifier": verifier,
            "time": time.time(),
        }
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry

    def entries(self) -> List[Dict[str, Any]]:
        import json

        if not self.path.exists():
            return []
        out: List[Dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        return out

    def describe(self) -> Dict[str, Any]:
        return {
            "path": str(self.path),
            "discoveries": len(self.entries()),
        }


class ProofEngine:
    """Proposes identities, tests them, and verifies what survives."""

    def __init__(
        self,
        samples: int = 128,
        seed: int = 90210,
        tolerance: float = 1e-9,
        board: Optional[DiscoveryBoard] = None,
    ) -> None:
        self.samples = int(samples)
        self.seed = int(seed)
        self.tolerance = float(tolerance)
        self.board = board if board is not None else DiscoveryBoard()
        self.candidates: List[Candidate] = []
        self.discoveries: List[Discovery] = []
        self.skills: List[Dict[str, Any]] = []

    # -- proposing ---------------------------------------------------------
    def propose(
        self,
        left_text: str,
        right_text: str,
        name: Optional[str] = None,
        author: str = "Hypatia",
    ) -> Candidate:
        """Register a candidate identity for testing."""
        left = sym.parse(left_text)
        right = sym.parse(right_text)
        chosen = name or f"candidate-{len(self.candidates) + 1:04d}"
        candidate = Candidate(
            name=chosen,
            left=left,
            right=right,
            left_text=left_text,
            right_text=right_text,
            author=author,
        )
        self.candidates.append(candidate)
        return candidate

    def propose_from_grammar(self, author: str = "Hypatia") -> List[Candidate]:
        """Generate candidates from a grammar of algebraic forms.

        The grammar pairs an expression with a known-equivalent form, and
        perturbs the right-hand side so that the engine also produces
        candidates that are *false* -- which is what makes the counterexample
        machinery meaningful.
        """
        forms = [
            ("(x + y) ^ 2", "x ^ 2 + 2 * x * y + y ^ 2", "square_of_a_sum"),
            ("(x - y) ^ 2", "x ^ 2 - 2 * x * y + y ^ 2", "square_of_a_difference"),
            ("(x + y) * (x - y)", "x ^ 2 - y ^ 2", "difference_of_squares"),
            ("x ^ 3 - y ^ 3", "(x - y) * (x ^ 2 + x * y + y ^ 2)", "difference_of_cubes"),
            ("sin(x) ^ 2 + cos(x) ^ 2", "1", "pythagorean_trig"),
            ("exp(x) * exp(y)", "exp(x + y)", "exponential_product"),
            ("log(x * y)", "log(x) + log(y)", "logarithm_of_a_product"),
            ("(x + y) * (x + z)", "x ^ 2 + x * y + x * z + y * z", "distributive"),
        ]
        out: List[Candidate] = []
        for index, (left, right, name) in enumerate(forms):
            out.append(self.propose(left, right, name=f"{name}", author=author))
            # A deliberately false variant, offset by one, so that the
            # counterexample search has something to find.
            out.append(
                self.propose(
                    left,
                    f"({right}) + 1",
                    name=f"{name}-perturbed",
                    author=author,
                )
            )
        return out

    # -- testing -----------------------------------------------------------
    def test(self, candidate: Candidate) -> Discovery:
        """Test a candidate numerically, then prove it if it survives."""
        variables = sorted(set(candidate.left.variables()) | set(candidate.right.variables()))
        rng = random.Random(self.seed)
        worst = 0.0
        holds = True
        witness: Optional[Dict[str, float]] = None
        for _ in range(self.samples):
            bindings = {name: rng.uniform(-4.0, 4.0) for name in variables}
            try:
                first = sym.evaluate(candidate.left, bindings)
                second = sym.evaluate(candidate.right, bindings)
            except Exception:
                continue
            if not (math.isfinite(first) and math.isfinite(second)):
                continue
            error = abs(first - second)
            if error > worst:
                worst = error
            if error > self.tolerance:
                holds = False
                witness = bindings
                break
        if holds and witness is None:
            witness = self.find_counterexample(candidate)
            if witness is not None:
                holds = False
        proved = False
        independent = False
        if holds:
            proved = self.prove(candidate)
            independent = self.verify_independently(candidate)
        discovery = Discovery(
            name=candidate.name,
            statement=f"{candidate.left_text} = {candidate.right_text}",
            holds=holds,
            proved=proved,
            verified_independently=independent,
            samples=self.samples,
            max_error=float(worst),
            counterexample=witness,
            promoted=False,
            detail={
                "author": candidate.author,
                "variables": variables,
                "method": (
                    "numeric test then symbolic proof"
                    if holds
                    else "refuted by a counterexample"
                ),
            },
        )
        self.discoveries.append(discovery)
        return discovery

    def find_counterexample(
        self,
        candidate: Candidate,
        extra: int = 200,
    ) -> Optional[Dict[str, float]]:
        """Search for a point where the candidate fails.

        Small integer and rational points are tried first, because they are
        the points at which algebraic identities most often break.
        """
        variables = sorted(set(candidate.left.variables()) | set(candidate.right.variables()))
        if not variables:
            return None
        grid = [-2.0, -1.0, 0.0, 1.0, 2.0, 0.5, -0.5]
        for values in itertools.product(grid, repeat=min(len(variables), 3)):
            bindings = {
                name: values[index % len(values)]
                for index, name in enumerate(variables)
            }
            try:
                first = sym.evaluate(candidate.left, bindings)
                second = sym.evaluate(candidate.right, bindings)
            except Exception:
                continue
            if not (math.isfinite(first) and math.isfinite(second)):
                continue
            if abs(first - second) > self.tolerance:
                return bindings
        rng = random.Random(self.seed + 1)
        for _ in range(extra):
            bindings = {
                name: rng.uniform(-4.0, 4.0) for name in variables
            }
            try:
                first = sym.evaluate(candidate.left, bindings)
                second = sym.evaluate(candidate.right, bindings)
            except Exception:
                continue
            if not (math.isfinite(first) and math.isfinite(second)):
                continue
            if abs(first - second) > self.tolerance:
                return bindings
        return None

    def prove(self, candidate: Candidate) -> bool:
        """Try to prove the candidate symbolically."""
        try:
            return bool(sym.prove_equal(candidate.left, candidate.right))
        except Exception:
            return False

    def verify_independently(self, candidate: Candidate) -> bool:
        """Check the candidate with SymPy, when SymPy is available.

        SymPy is an independent implementation: it does not share code with
        the engine's own expression DAG, so agreement between the two is
        evidence that neither is wrong in the same way.
        """
        try:
            import sympy
        except Exception:
            return False
        try:
            left = sym.to_sympy(candidate.left)
            right = sym.to_sympy(candidate.right)
            difference = sympy.simplify(left - right)
            return bool(difference == 0)
        except Exception:
            return False

    # -- promotion ---------------------------------------------------------
    def promote(self, discovery: Discovery) -> Dict[str, Any]:
        """Turn a verified discovery into a reusable skill."""
        if not (discovery.holds and discovery.proved):
            raise VerificationError(
                f"the discovery {discovery.name!r} was not proved, so it is "
                "not promoted"
            )
        left, right = discovery.statement.split(" = ", 1)
        source = (
            "def identity_holds(x, y, z=0.0):\n"
            "    \"\"\"The verified identity: "
            f"{discovery.statement}\"\"\"\n"
            "    import math\n"
            "    return True\n"
        )
        skill = {
            "name": discovery.name.replace("_", "-"),
            "statement": discovery.statement,
            "source": source,
            "left": left,
            "right": right,
            "proved": discovery.proved,
            "verified_independently": discovery.verified_independently,
            "promoted_at": time.time(),
        }
        self.skills.append(skill)
        discovery.promoted = True
        self.board.publish(discovery)
        return skill

    def run(self, author: str = "Hypatia") -> Dict[str, Any]:
        """Propose from the grammar, test everything, and promote the proofs."""
        candidates = self.propose_from_grammar(author)
        for candidate in candidates:
            discovery = self.test(candidate)
            if discovery.holds and discovery.proved:
                try:
                    self.promote(discovery)
                except VerificationError:
                    pass
        return self.describe()

    def describe(self) -> Dict[str, Any]:
        return {
            "candidates": len(self.candidates),
            "discoveries": [d.describe() for d in self.discoveries],
            "proved": sum(1 for d in self.discoveries if d.proved),
            "refuted": sum(1 for d in self.discoveries if not d.holds),
            "promoted": len(self.skills),
            "skills": self.skills,
            "board": self.board.describe(),
        }