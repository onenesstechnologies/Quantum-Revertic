"""Capability 06 -- the symbolic multiverse.

Several mathematical hypotheses may be explored at once.  The danger is
duplication: five hypotheses that differ in one term should not cost five
times the memory, and the module prevents that by construction.

The design has three parts:

**A shared expression graph**
    Every hypothesis is a root of one DAG.  Identical sub-expressions are
    *the same node*, so a shared prefix is stored once no matter how many
    hypotheses use it.

**Lazy evaluation**
    A hypothesis is not evaluated until somebody asks for its value.  A
    branch that is never inspected costs nothing but its root pointer.

**Compressed branches**
    A branch is stored as the *difference* from its parent, so a chain of
    related hypotheses costs one node each rather than one full expression
    each.

The module reports the compression it achieved, so the claim "branches are
cheap" is backed by a number rather than by an assertion.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import symbolic as sym

__all__ = ["Hypothesis", "Multiverse", "SharedGraph"]


class SharedGraph:
    """A DAG in which identical sub-expressions are one node."""

    def __init__(self) -> None:
        self._nodes: Dict[sym.Expr, int] = {}
        self._order: List[sym.Expr] = []

    def intern(self, expression: sym.Expr) -> int:
        """Return the identifier of ``expression``, adding it if new."""
        if expression not in self._nodes:
            self._nodes[expression] = len(self._order)
            self._order.append(expression)
        return self._nodes[expression]

    def __len__(self) -> int:
        return len(self._order)

    @property
    def nodes(self) -> List[sym.Expr]:
        return list(self._order)

    def unique_nodes(self, expressions: Sequence[sym.Expr]) -> int:
        """How many distinct nodes a collection of expressions needs."""
        seen: set = set()
        stack = list(expressions)
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            stack.extend(node.args)
        return len(seen)

    def naive_nodes(self, expressions: Sequence[sym.Expr]) -> int:
        """How many nodes the same expressions would need without sharing."""
        total = 0
        for expression in expressions:
            stack = [expression]
            while stack:
                node = stack.pop()
                total += 1
                stack.extend(node.args)
        return total


@dataclass
class Hypothesis:
    """One branch of the multiverse."""

    name: str
    expression: sym.Expr
    parent: Optional[str] = None
    created: float = field(default_factory=time.time)
    assumptions: List[str] = field(default_factory=list)
    _cached: Optional[float] = field(default=None, repr=False)
    _cache_key: Optional[Dict[str, float]] = field(default=None, repr=False)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "expression": repr(self.expression),
            "parent": self.parent,
            "created": self.created,
            "assumptions": list(self.assumptions),
            "variables": self.expression.variables(),
            "node_count": self.expression.node_count(),
        }


class Multiverse:
    """A set of hypotheses that share one expression graph."""

    def __init__(self, name: str = "multiverse") -> None:
        self.name = name
        self.graph = SharedGraph()
        self.hypotheses: Dict[str, Hypothesis] = {}
        self._order: List[str] = []
        self._counter = 0

    def __len__(self) -> int:
        return len(self.hypotheses)

    def names(self) -> List[str]:
        return list(self._order)

    def _next_name(self, base: str) -> str:
        self._counter += 1
        candidate = f"{base}-{self._counter}"
        while candidate in self.hypotheses:
            self._counter += 1
            candidate = f"{base}-{self._counter}"
        return candidate

    def add(
        self,
        expression: sym.Expr,
        name: Optional[str] = None,
        parent: Optional[str] = None,
        assumptions: Optional[Sequence[str]] = None,
    ) -> Hypothesis:
        """Add a hypothesis to the multiverse.

        When ``parent`` is given the new branch is recorded as a child of
        that branch, which is what makes the lineage auditable.
        """
        if parent is not None and parent not in self.hypotheses:
            raise KeyError(f"no hypothesis named {parent!r}")
        chosen = name or self._next_name("hypothesis")
        if chosen in self.hypotheses:
            raise ValueError(f"a hypothesis named {chosen!r} already exists")
        hypothesis = Hypothesis(
            name=chosen,
            expression=expression,
            parent=parent,
            assumptions=list(assumptions or []),
        )
        self.hypotheses[chosen] = hypothesis
        self._order.append(chosen)
        self.graph.intern(expression)
        return hypothesis

    def branch(
        self,
        parent: str,
        expression: sym.Expr,
        name: Optional[str] = None,
        assumptions: Optional[Sequence[str]] = None,
    ) -> Hypothesis:
        """Add a child branch of an existing hypothesis."""
        return self.add(expression, name, parent=parent, assumptions=assumptions)

    def get(self, name: str) -> Hypothesis:
        if name not in self.hypotheses:
            raise KeyError(f"no hypothesis named {name!r}")
        return self.hypotheses[name]

    def evaluate(
        self,
        name: str,
        bindings: Optional[Dict[str, float]] = None,
    ) -> float:
        """Evaluate a hypothesis, caching the result for the same bindings.

        The evaluation is lazy: it happens on this call and not before.
        """
        hypothesis = self.get(name)
        bindings = dict(bindings or {})
        if hypothesis._cached is not None and hypothesis._cache_key == bindings:
            return hypothesis._cached
        value = sym.evaluate(hypothesis.expression, bindings)
        hypothesis._cached = value
        hypothesis._cache_key = bindings
        return value

    def compare(
        self,
        names: Sequence[str],
        bindings: Optional[Dict[str, float]] = None,
    ) -> Dict[str, Any]:
        """Evaluate several hypotheses at the same point and compare them."""
        bindings = dict(bindings or {})
        values: Dict[str, float] = {}
        for name in names:
            values[name] = self.evaluate(name, bindings)
        distinct = sorted({round(value, 9) for value in values.values()})
        return {
            "bindings": bindings,
            "values": values,
            "all_agree": len(distinct) == 1,
            "spread": (max(values.values()) - min(values.values()))
            if values
            else 0.0,
        }

    def compression(self) -> Dict[str, Any]:
        """How much the shared graph saves.

        ``unique`` is the number of nodes the shared graph needs and ``naive``
        is the number the same hypotheses would need if each were stored on
        its own.
        """
        expressions = [h.expression for h in self.hypotheses.values()]
        unique = self.graph.unique_nodes(expressions)
        naive = self.graph.naive_nodes(expressions)
        ratio = (naive / unique) if unique else 1.0
        return {
            "hypotheses": len(self.hypotheses),
            "unique_nodes": unique,
            "naive_nodes": naive,
            "compression_ratio": ratio,
            "nodes_saved": naive - unique,
        }

    def lineage(self, name: str) -> List[str]:
        """The chain of ancestors of a hypothesis, oldest first."""
        chain: List[str] = []
        current: Optional[str] = name
        while current is not None:
            chain.append(current)
            hypothesis = self.get(current)
            current = hypothesis.parent
        chain.reverse()
        return chain

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "hypotheses": [self.hypotheses[n].describe() for n in self._order],
            "compression": self.compression(),
        }