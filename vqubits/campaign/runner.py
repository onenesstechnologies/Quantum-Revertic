"""The campaign runner.

The runner does three things:

1. **Assigns** every technique to one of the ten supervisory agents, four
   each, using the capability routing that already exists in
   :mod:`vqubits.coordination`.  The routing is recorded, so the choice of
   agent is auditable rather than arbitrary.

2. **Executes** each technique inside its own agent's sandbox, with a
   fresh context, so that one experiment cannot disturb another.

3. **Measures** each experiment: the wall time, the peak resident memory
   and the bytes written to the storage device.  The counters the engine
   keeps -- logical units, gates, measurements -- are recorded alongside
   them, and they are kept apart: a technique that allocated ten million
   units has performed whatever number of gates it actually executed.

The runner never hides a failure.  A technique that raises is recorded
with the error, and the campaign's summary says so.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from ..agents import AgentFleet
from ..coordination import Almo, Hermes, Task
from ..storage import StorageManager
from .context import Context
from .records import STATUS_INCONCLUSIVE, STATUS_SUPPORTED, Outcome, Technique

__all__ = ["CampaignResult", "CampaignRunner", "ASSIGNMENTS"]


#: Which agent runs which technique.
#:
#: The assignment is by *capability*, and it is written out here so that
#: the four-per-agent balance is visible rather than emergent.  Every
#: agent's mandate covers the capabilities of the techniques it is given.
ASSIGNMENTS: Dict[str, Tuple[int, ...]] = {
    "Metis": (1, 11, 12, 16),
    "Hypatia": (2, 4, 9, 33),
    "Euclid": (5, 13, 14, 19),
    "Archimedes": (6, 15, 30, 36),
    "Eratosthenes": (3, 7, 8, 37),
    "Argus": (10, 17, 24, 31),
    "Hephaestus": (21, 26, 27, 35),
    "Homer": (22, 23, 28, 34),
    "Hermes": (18, 25, 29, 32),
    "Sentinel": (20, 38, 39, 40),
}


def preferred_storage_root(
    explicit: Optional[str] = None,
) -> Tuple[Optional[str], Dict[str, Any]]:
    """Where the campaign's storage should live.

    The brief asks for the external SSD to be detected and verified
    before the campaign starts, and for the campaign to use SSD-backed
    storage.  This does both: it looks for an external device, verifies
    it, and returns a directory on it when the device is usable.

    When no external device is present, the default (a local temporary
    directory) is used, and the reason is returned so that the report
    can disclose it rather than implying that an SSD was used.
    """
    if explicit:
        return explicit, {"source": "explicit", "path": explicit}

    try:
        from ..ssd import detect_devices, verify_device
    except Exception as exc:  # pragma: no cover - the module is present
        return None, {"source": "unavailable", "reason": str(exc)}

    tried = []
    for device in detect_devices():
        if not device.external:
            continue
        report = verify_device(device)
        tried.append(
            {
                "path": device.path,
                "label": device.label,
                "usable": bool(report.get("usable")),
                "checks": report.get("checks", {}),
            }
        )
        if not report.get("usable"):
            continue
        root = Path(device.path) / "vqubits-campaign"
        try:
            root.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            tried[-1]["error"] = str(exc)
            continue
        return str(root), {
            "source": "external-ssd",
            "path": str(root),
            "device": device.describe(),
            "verified": True,
            "devices": tried,
        }
    return None, {
        "source": "fallback",
        "reason": (
            "no external device was usable, so the store uses its default "
            "location"
        ),
        "devices": tried,
    }



@dataclass
class CampaignResult:
    """One technique's outcome, with the measurements attached."""

    technique: Technique
    agent: str
    outcome: Outcome
    error: str = ""
    traceback: str = ""
    elapsed_seconds: float = 0.0
    peak_rss_bytes: int = 0
    ssd_bytes: int = 0
    logical_units: int = 0
    gates_executed: int = 0
    measurements: int = 0
    operations_completed: int = 0
    state_description_bytes: int = 0

    @property
    def passed(self) -> bool:
        """True when the technique ran and agreed with its reference."""
        return not self.error and self.outcome.correctness is True

    def describe(self) -> Dict[str, Any]:
        payload = self.technique.describe()
        payload.update(
            {
                "agent": self.agent,
                "status": self.outcome.status if not self.error else "errored",
                "passed": self.passed,
                "elapsed_seconds": round(self.elapsed_seconds, 6),
                "peak_rss_bytes": self.peak_rss_bytes,
                "ssd_bytes": self.ssd_bytes,
                "logical_units": self.logical_units,
                "gates_executed": self.gates_executed,
                "measurements": self.measurements,
                "operations_completed": self.operations_completed,
                "state_description_bytes": self.state_description_bytes,
                "error": self.error,
                "outcome": self.outcome.describe(),
            }
        )
        return payload


class CampaignRunner:
    """Runs the whole campaign and collects the records."""

    def __init__(
        self,
        techniques: Sequence[Technique],
        seed: int = 20261211,
        storage_root: Optional[str] = None,
        cache_bytes: int = 64 * 1024 * 1024,
    ) -> None:
        self.techniques = list(techniques)
        self.seed = int(seed)
        self.cache_bytes = int(cache_bytes)
        self.storage_root, self.storage_choice = preferred_storage_root(
            storage_root
        )
        self.results: List[CampaignResult] = []

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _agent_for(number: int) -> str:
        for agent, numbers in ASSIGNMENTS.items():
            if number in numbers:
                return agent
        raise KeyError(f"no agent is assigned to technique {number}")

    @staticmethod
    def _peak_rss_bytes() -> int:
        """The peak resident set size of this process, if the host reports it.

        Three sources are tried, in order of accuracy: `resource` on the
        Unix-like systems, `psutil` on Windows, and finally the current
        resident set as a last resort.  When none of them is available the
        figure is zero, which means *not measured* rather than *no memory
        used*.
        """
        try:
            import resource

            usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            import platform

            return int(
                usage if platform.system() == "Darwin" else usage * 1024
            )
        except Exception:
            pass
        try:
            import psutil

            info = psutil.Process().memory_info()
            # Windows reports the peak working set; other platforms do not.
            peak = getattr(info, "peak_wset", 0)
            return int(peak or info.rss)
        except Exception:
            return 0

    # -- the run -----------------------------------------------------------
    def run_one(
        self,
        technique: Technique,
        fleet: Optional[AgentFleet] = None,
        storage: Optional[StorageManager] = None,
    ) -> CampaignResult:
        """Run one technique and measure it."""
        agent_name = self._agent_for(technique.number)
        started = time.perf_counter()
        context = Context(
            seed=self.seed,
            agent=agent_name,
            number=technique.number,
            slug=technique.slug,
            storage=storage,
        )
        error = ""
        trace = ""
        try:
            outcome = technique.run(context)
        except Exception as exc:
            outcome = Outcome(
                hypothesis="(the technique raised before it could state one)",
                assumptions="(none: the technique did not run)",
                domain="(unknown)",
                implementation="(the technique did not run)",
                status=STATUS_INCONCLUSIVE,
            )
            error = f"{type(exc).__name__}: {exc}"
            trace = traceback.format_exc()
        elapsed = time.perf_counter() - started

        return CampaignResult(
            technique=technique,
            agent=agent_name,
            outcome=outcome,
            error=error,
            traceback=trace,
            elapsed_seconds=elapsed,
            peak_rss_bytes=self._peak_rss_bytes(),
            ssd_bytes=context.ssd_bytes(),
            logical_units=context.logical_units,
            gates_executed=context.gates_executed,
            measurements=context.measurements,
            operations_completed=outcome.operations_completed,
            state_description_bytes=context.state_description_bytes,
        )

    def run_all(self) -> List[CampaignResult]:
        """Run every technique, in number order."""
        base = Path(tempfile.mkdtemp(prefix="campaign-"))
        fleet = AgentFleet(root=base / "agents")
        storage = StorageManager(
            root=self.storage_root, cache_bytes=self.cache_bytes
        )

        # The coordinators are used for the routing, so the assignment is
        # recorded in the shared experiment registry exactly as the rest of
        # the architecture records its work.
        almo = Almo(fleet, fleet.registry)
        hermes = Hermes(fleet, fleet.registry)

        self.results = []
        for technique in sorted(self.techniques, key=lambda t: t.number):
            task = Task(
                name=f"technique-{technique.number:02d}-{technique.slug}",
                capability=technique.capability,
            )
            assignment = hermes.route(task, coordinator=hermes.name)
            if assignment.agent != self._agent_for(technique.number):
                # The capability routing and the campaign's written
                # assignment disagree.  The written assignment wins, and
                # the disagreement is recorded rather than hidden.
                fleet.registry.record(
                    "Hermes",
                    "assignment-override",
                    {
                        "technique": technique.number,
                        "capability": technique.capability,
                        "routed_to": assignment.agent,
                        "assigned_to": self._agent_for(technique.number),
                        "reason": (
                            "the campaign assigns four techniques to each "
                            "agent by mandate; the capability router alone "
                            "would not balance the load"
                        ),
                    },
                )
            result = self.run_one(technique, fleet=fleet, storage=storage)
            self.results.append(result)
        return self.results

    # -- reporting ---------------------------------------------------------
    def summary(self) -> Dict[str, Any]:
        """The campaign's summary, as a dictionary."""
        total = len(self.results)
        passed = sum(1 for result in self.results if result.passed)
        errored = sum(1 for result in self.results if result.error)
        supported = sum(
            1 for result in self.results if result.outcome.status == STATUS_SUPPORTED
        )
        by_agent: Dict[str, List[int]] = {}
        for result in self.results:
            by_agent.setdefault(result.agent, []).append(result.technique.number)
        by_phase: Dict[int, Dict[str, int]] = {}
        for result in self.results:
            phase = result.technique.phase
            entry = by_phase.setdefault(phase, {"total": 0, "passed": 0})
            entry["total"] += 1
            if result.passed:
                entry["passed"] += 1
        return {
            "total": total,
            "storage": self.storage_choice,
            "passed": passed,
            "failed": total - passed,
            "errored": errored,
            "supported": supported,
            "by_agent": {agent: sorted(numbers) for agent, numbers in by_agent.items()},
            "by_phase": {str(phase): entry for phase, entry in sorted(by_phase.items())},
            "total_elapsed_seconds": round(
                sum(result.elapsed_seconds for result in self.results), 6
            ),
            "total_operations_completed": sum(
                result.operations_completed for result in self.results
            ),
            "total_gates_executed": sum(
                result.gates_executed for result in self.results
            ),
            "total_logical_units": sum(
                result.logical_units for result in self.results
            ),
            "peak_rss_bytes": max(
                (result.peak_rss_bytes for result in self.results), default=0
            ),
            "ssd_bytes": max((result.ssd_bytes for result in self.results), default=0),
        }
