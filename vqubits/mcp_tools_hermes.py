"""The Hermes tool group for the MCP server.

The group exposes the autonomous fleet: its status, its roster, the bulk
runner and the two records the runner produces -- the installed skills and
the discovery board.

The tools follow the same contract as every other group: a JSON schema, a
handler that returns a JSON-friendly dictionary, and a failure that is
raised rather than hidden.  The one difference is that a bulk run may take
as long as its budget allows, which is why the budget is bounded and
reported in the result.
"""

from __future__ import annotations

from typing import Any, Dict, List

from .errors import VQubitError

__all__ = ["extend_hermes_table"]


def extend_hermes_table(tool, tools: List[Dict[str, Any]], context: Any) -> None:
    """Add the Hermes group to the table."""
    from .mcp_tools import _int, _str

    # -- status ------------------------------------------------------------
    @tool(
        "hermes_status",
        "hermes",
        "The state of the Hermes framework: the two models and whether an "
        "API key is configured, the agent roster, the tools the agents may "
        "call, the installed skills and the discovery board.",
        {},
        [],
    )
    def hermes_status(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.hermes.status()

    @tool(
        "hermes_spawn",
        "hermes",
        "Spawn the autonomous agents, up to the ten roles of the roster.  "
        "Spawning is additive: an agent that already exists keeps its "
        "history.",
        {"count": {"type": "integer", "minimum": 1, "maximum": 10}},
        [],
    )
    def hermes_spawn(arguments: Dict[str, Any]) -> Dict[str, Any]:
        agents = context.hermes.spawn(_int(arguments, "count", 10))
        return {"spawned": len(agents), "agents": agents}

    @tool(
        "hermes_run_bulk",
        "hermes",
        "Run tasks across the fleet in parallel, fully autonomously.  Give "
        "either a list of tasks or one prompt with a count; the agents call "
        "the engine's own tools and finish with findings.  A discovery that "
        "carries a skill source is put through the seven gates and "
        "installed if it passes.",
        {
            "tasks": {"type": "array"},
            "prompt": {"type": "string"},
            "count": {"type": "integer", "minimum": 1, "maximum": 50},
            "capability": {"type": "string"},
            "auto_install": {"type": "boolean"},
            "parallelism": {"type": "integer", "minimum": 1, "maximum": 10},
            "budget_seconds": {"type": "number", "minimum": 5, "maximum": 300},
        },
        [],
    )
    def hermes_run_bulk(arguments: Dict[str, Any]) -> Dict[str, Any]:
        tasks = arguments.get("tasks")
        if not tasks:
            prompt = _str(arguments, "prompt").strip()
            if not prompt:
                raise VQubitError(
                    "give a list of tasks, or a prompt and a count; the "
                    "bulk runner has nothing to run"
                )
            tasks = context.hermes.tasks_from_prompt(
                prompt,
                _int(arguments, "count", 10),
                _str(arguments, "capability").strip(),
            )
        report = context.hermes.run_bulk(
            tasks,
            auto_install=arguments.get("auto_install"),
            parallelism=arguments.get("parallelism"),
            budget_seconds=arguments.get("budget_seconds"),
        )
        return report.describe()

    @tool(
        "hermes_skills",
        "hermes",
        "The skills the framework has installed, with the version and the "
        "metadata of each one.",
        {},
        [],
    )
    def hermes_skills(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.hermes.skills()

    @tool(
        "hermes_discoveries",
        "hermes",
        "The discovery board the bulk runner publishes to: every discovery "
        "that passed all seven gates, with its verifier and gate results.",
        {"limit": {"type": "integer", "minimum": 1, "maximum": 500}},
        [],
    )
    def hermes_discoveries(arguments: Dict[str, Any]) -> Dict[str, Any]:
        return context.hermes.discoveries(_int(arguments, "limit", 50))
