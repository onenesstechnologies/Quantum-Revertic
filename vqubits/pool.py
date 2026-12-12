"""The V-Qubit address space.

Ten million individually addressable virtual units must not cost ten million
Python objects, so the pool stores *groups*: contiguous ranges of V-Qubits
that share one mathematical representation.  A V-Qubit is then a small handle
-- a global index -- and the pool maps that index to a group and a slot
inside it with a binary search.

This has a consequence that the architecture must be honest about: because a
group shares one representation, a gate on one member may not be expressible.
The engine refuses such gates rather than silently approximating.

The accounting that matters for the research question is kept separate here:

``total_units``
    Logical units allocated.  Cheap.
``state_description_bytes``
    Memory used by the mathematical descriptions.  This is what makes a
    large unit count meaningful or meaningless.
``quantum_work``
    The actual computation performed, counted by the engine.
"""

from __future__ import annotations

import bisect
import os
from typing import Any, Dict, List, Optional, Tuple

from .errors import RepresentationMismatch, ResourceLimitExceeded
from .reps import Representation, build

__all__ = ["VQubit", "VQubitGroup", "VQubitPool"]


class VQubit:
    """A handle on one logical unit.

    A handle is deliberately tiny: it holds the pool and a global index.  It
    is *not* the state; the state lives in the group's representation.
    """

    __slots__ = ("_pool", "_index")

    def __init__(self, pool: "VQubitPool", index: int) -> None:
        self._pool = pool
        self._index = int(index)

    @property
    def index(self) -> int:
        """The global address of this unit."""
        return self._index

    @property
    def pool(self) -> "VQubitPool":
        return self._pool

    @property
    def group(self) -> "VQubitGroup":
        """The group whose representation holds this unit."""
        return self._pool.group_of(self._index)

    @property
    def slot(self) -> int:
        """The index of this unit inside its group."""
        return self._pool.slot_of(self._index)

    def __int__(self) -> int:
        return self._index

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, VQubit):
            return NotImplemented
        return self._pool is other._pool and self._index == other._index

    def __hash__(self) -> int:
        return hash((id(self._pool), self._index))

    def __repr__(self) -> str:
        return f"VQubit(#{self._index} in {self._pool.name})"


class VQubitGroup:
    """A contiguous range of V-Qubits sharing one representation."""

    __slots__ = ("name", "start", "length", "representation", "_pool")

    def __init__(
        self,
        pool: "VQubitPool",
        name: str,
        start: int,
        length: int,
        representation: Representation,
    ) -> None:
        self._pool = pool
        self.name = name
        self.start = int(start)
        self.length = int(length)
        self.representation = representation

    def __len__(self) -> int:
        return self.length

    def __repr__(self) -> str:
        return (
            f"VQubitGroup({self.name!r}, start={self.start}, "
            f"length={self.length}, kind={self.representation.kind})"
        )

    def describe(self) -> Dict[str, Any]:
        out = {"name": self.name, "start": self.start, "length": self.length}
        out.update(self.representation.describe())
        return out


class VQubitPool:
    """A pool of individually addressable V-Qubits."""

    #: The largest pool the engine will provision.  The default is what the
    #: hosted service runs with; a deployment that has the memory for a
    #: larger pool raises it with ``VQUBIT_MAX_UNITS`` rather than patching
    #: the source, so the limit stays one number in one place.
    MAX_UNITS = int(os.environ.get("VQUBIT_MAX_UNITS", "10000000"))

    def __init__(self, name: str = "pool") -> None:
        self.name = name
        self._groups: List[VQubitGroup] = []
        self._starts: List[int] = []
        self._next = 0
        self._unit_count = 0

    # -- allocation --------------------------------------------------------
    def allocate(
        self,
        count: int,
        kind: str = "dense",
        name: Optional[str] = None,
        **kwargs: Any,
    ) -> VQubitGroup:
        """Allocate ``count`` V-Qubits backed by one shared representation."""
        if count < 1:
            raise ValueError("a group needs at least one V-Qubit")
        if self._unit_count + count > self.MAX_UNITS:
            raise ResourceLimitExceeded(
                f"the pool already holds {self._unit_count} units and cannot "
                f"take {count} more (the limit is {self.MAX_UNITS})"
            )
        representation = build(kind, count, **kwargs)
        group = VQubitGroup(
            self,
            name or f"{kind}_{len(self._groups)}",
            self._next,
            count,
            representation,
        )
        self._groups.append(group)
        self._starts.append(self._next)
        self._next += count
        self._unit_count += count
        return group

    def allocate_one(
        self, kind: str = "dense", name: Optional[str] = None, **kwargs: Any
    ) -> VQubit:
        """Allocate a single V-Qubit and return a handle to it."""
        group = self.allocate(1, kind, name, **kwargs)
        return VQubit(self, group.start)

    # -- release -----------------------------------------------------------
    def reset(self) -> Dict[str, Any]:
        """Free every unit and report what was released (defect D25).

        The quota is a session-wide ceiling, so a run that allocates ten
        million units once cannot allocate them again -- every later
        experiment meets a pool that is already full and the refusal reads
        like a limit on the experiment rather than on the session.  A reset
        returns the counters it is replacing, so the caller can record what
        the freed pool held instead of losing it.
        """
        released = {
            "units": self._unit_count,
            "groups": len(self._groups),
            "state_description_bytes": self.state_description_bytes(),
            "names": [group.name for group in self._groups],
        }
        self._groups = []
        self._starts = []
        self._next = 0
        self._unit_count = 0
        return released

    # -- addressing --------------------------------------------------------
    @property
    def total_units(self) -> int:
        """The number of logical units allocated."""
        return self._unit_count

    @property
    def group_count(self) -> int:
        return len(self._groups)

    @property
    def groups(self) -> Tuple[VQubitGroup, ...]:
        return tuple(self._groups)

    def group_of(self, index: int) -> VQubitGroup:
        """The group containing the global address ``index``."""
        if not 0 <= index < self._unit_count:
            raise IndexError(f"no V-Qubit with address {index}")
        position = bisect.bisect_right(self._starts, index) - 1
        return self._groups[position]

    def slot_of(self, index: int) -> int:
        """The index of the unit inside its group."""
        group = self.group_of(index)
        return index - group.start

    def qubit(self, index: int) -> VQubit:
        """A handle on the unit at the global address ``index``."""
        if not 0 <= index < self._unit_count:
            raise IndexError(f"no V-Qubit with address {index}")
        return VQubit(self, index)

    def locate(self, qubit: VQubit) -> Tuple[VQubitGroup, int]:
        """The group and slot of a handle."""
        if qubit.pool is not self:
            raise RepresentationMismatch("that V-Qubit belongs to a different pool")
        group = self.group_of(qubit.index)
        return group, qubit.index - group.start

    def same_group(self, a: VQubit, b: VQubit) -> bool:
        return self.group_of(a.index) is self.group_of(b.index)

    # -- accounting --------------------------------------------------------
    def state_description_bytes(self) -> int:
        """Memory used by the mathematical state descriptions."""
        return sum(g.representation.memory_bytes() for g in self._groups)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "total_units": self._unit_count,
            "group_count": len(self._groups),
            "state_description_bytes": self.state_description_bytes(),
            "quota": {
                "max_total_units": self.MAX_UNITS,
                "remaining_units": max(self.MAX_UNITS - self._unit_count, 0),
            },
            "groups": [g.describe() for g in self._groups],
        }