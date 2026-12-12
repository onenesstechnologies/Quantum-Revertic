

# ---------------------------------------------------------------------------
# Agents: provisioned workers that own a slice of a search and can be fused.
# ---------------------------------------------------------------------------


@dataclass
class HermesAgent:
    """A provisioned worker.

    The agent records the model it was provisioned with (provenance only --
    this module never contacts a model provider).  Each agent owns a slice of
    the search space, keeps its state to itself, and can be re-coded mid-run
    by swapping its step function; the swap is journalled and reversible.
    """

    name: str
    model: str = DEFAULT_AGENT_MODEL
    role: str = "worker"
    step_fn: Optional[Callable[["HermesAgent"], None]] = None
    state: Dict[str, Any] = field(default_factory=dict)
    trail: Trail = field(default_factory=lambda: Trail("agent"))
    records: List[Dict[str, Any]] = field(default_factory=list)

    def recode(self, fn: Callable[["HermesAgent"], None], note: str = "") -> "HermesAgent":
        """Replace the agent's step function; the swap is journalled."""
        previous = self.step_fn
        self.step_fn = fn
        self.trail.record(
            f"recode({self.name})",
            lambda: setattr(self, "step_fn", fn),
            lambda: setattr(self, "step_fn", previous),
            op="recode",
            note=note,
        )
        self.records.append({"event": "recode", "note": note})
        return self

    def run_steps(self, count: int) -> "HermesAgent":
        """Execute ``count`` steps of the agent's current step function."""
        if self.step_fn is None:
            raise ReverticError(f"agent {self.name} has no step function")
        for _ in range(count):
            self.step_fn(self)
        return self

    def record_event(self, **fields: Any) -> None:
        self.records.append(fields)

    def provenance(self) -> Dict[str, Any]:
        """Provenance block for the QASM3 export header."""
        return {
            "agent": self.name,
            "model": self.model,
            "role": self.role,
            "steps": len(self.records),
        }


def spawn_agents(
    count: int,
    factory: Callable[[int], HermesAgent],
    role: str = "worker",
) -> List[HermesAgent]:
    """Spawn between 3 and 20 agents, each owning its own slice of state."""
    if not 3 <= count <= 20:
        raise ReverticError(f"agent count must be between 3 and 20, got {count}")
    return [factory(i) for i in range(count)]


class AgentFleet:
    """A team of agents that can be fused into a single answer."""

    def __init__(self, agents: Sequence[HermesAgent], task: str = "") -> None:
        if not 3 <= len(agents) <= 20:
            raise ReverticError(
                f"a fleet needs between 3 and 20 agents, got {len(agents)}"
            )
        self.agents = list(agents)
        self.task = task
        self.trail = Trail("fleet")

    def provenance(self) -> List[Dict[str, Any]]:
        return [a.provenance() for a in self.agents]

    def fuse(self, join: Callable[[Sequence[HermesAgent]], Any]) -> Any:
        """Join the per-agent state into one result.

        ``join`` receives the agents in order and is the fusion primitive: it
        may inspect any agent's private state and may consult each agent in
        turn, but the answer is only assembled here.
        """
        result = join(self.agents)
        self.trail.record(
            f"fuse({self.task})",
            lambda: None,
            lambda: None,
            op="fuse",
            task=self.task,
            agents=[a.name for a in self.agents],
        )
        return result


def meet_in_the_middle(
    curve: Curve,
    generator: Tuple[int, int],
    target: Tuple[int, int],
    order: int,
    agents: Sequence[HermesAgent],
) -> Optional[int]:
    """Solve a discrete log by fusing per-agent baby-step tables.

    Each agent owns a contiguous slice of the baby-step table ``j*G``; the
    fusion step walks the giant steps ``Q - i*m*G`` and asks every agent for
    its slice.  The first collision yields the discrete log.
    """
    m = math.isqrt(order) + 1
    table: Dict[Any, int] = {}
    for agent in agents:
        steps = agent.state.setdefault("baby_steps", {})
        start = agent.state.get("start", 0)
        stop = agent.state.get("stop", m)
        for j in range(start, stop):
            point = curve.mul(j, generator)
            steps[point] = j
            table[point] = j
    if not table:
        return None
    giant_step = curve.mul(m, generator)
    current = target
    for i in range(order // m + 2):
        if current in table:
            j = table[current]
            k = i * m + j
            if k < order and curve.mul(k, generator) == target:
                return k
        current = curve.add(current, curve.neg(giant_step))
    return None
