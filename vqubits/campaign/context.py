"""The context every campaign technique runs inside.

A technique is handed a :class:`Context` and returns an
:class:`~vqubits.campaign.records.Outcome`.  The context gives it:

* a *seed*, so that every experiment is reproducible;
* a *pool* and an *engine*, so that the V-Qubit side of the experiment is
  real rather than simulated in the abstract;
* a *storage manager*, so that the SSD column of the record is measured
  rather than estimated;
* a *note* channel, so that an experiment can record what it observed
  without inventing a separate reporting mechanism.

The context also carries the accounting that the project insists on: the
number of logical units is counted separately from the number of gates
actually executed.  A technique that allocates ten million units and
performs one gate has performed one gate.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..engine import VQEngine
from ..pool import VQubitPool
from ..storage import StorageManager

__all__ = ["Context"]


@dataclass
class Context:
    """The shared state of one experimental run."""

    seed: int = 20261211
    agent: str = "Unassigned"
    number: int = 0
    slug: str = ""
    pool: VQubitPool = field(default_factory=lambda: VQubitPool("campaign"))
    engine: VQEngine = field(init=False)
    storage: Optional[StorageManager] = None
    notes: List[str] = field(default_factory=list)
    _started: float = field(default_factory=time.perf_counter)

    def __post_init__(self) -> None:
        self.engine = VQEngine(self.pool, seed=self.seed, name=f"{self.slug}-engine")

    # -- reporting ---------------------------------------------------------
    def note(self, text: str) -> None:
        """Record an observation made during the experiment."""
        self.notes.append(str(text))

    def elapsed(self) -> float:
        """How long the experiment has been running."""
        return time.perf_counter() - self._started

    # -- accounting --------------------------------------------------------
    @property
    def logical_units(self) -> int:
        """How many logical V-Qubits the experiment addressed."""
        return self.pool.total_units

    @property
    def gates_executed(self) -> int:
        """How many gates actually ran."""
        return self.engine.gates_applied

    @property
    def measurements(self) -> int:
        """How many measurements actually ran."""
        return self.engine.measurements

    @property
    def state_description_bytes(self) -> int:
        """How big the mathematical description of the state is."""
        return self.pool.state_description_bytes()

    # -- storage -----------------------------------------------------------
    def ssd_bytes(self) -> int:
        """How many bytes the storage layer is holding, or zero."""
        if self.storage is None:
            return 0
        try:
            return int(self.storage.usage()["stored_bytes"])
        except Exception:
            return 0

    def describe(self) -> Dict[str, Any]:
        return {
            "seed": self.seed,
            "agent": self.agent,
            "number": self.number,
            "slug": self.slug,
            "logical_units": self.logical_units,
            "gates_executed": self.gates_executed,
            "measurements": self.measurements,
            "state_description_bytes": self.state_description_bytes,
            "notes": list(self.notes),
        }
