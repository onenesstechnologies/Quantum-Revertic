"""The tests for the Hermes framework.

The tests run the whole bulk path without a network: the model is a
scripted gateway, the tools are a recorder, and the skill installer runs
against a temporary library.  What is being pinned down is the behaviour
the framework promises -- ten agents, a fallback chain, a refusal for a
tool an agent may not call, and an install only after every gate passes.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from vqubits.agents import ROLES
from vqubits.errors import VQubitError
from vqubits.hermes import (
    BulkTask,
    ChatGateway,
    HermesConfig,
    HermesFramework,
    ModelReply,
    _parse_action,
    tool_allowed,
)


# ---------------------------------------------------------------------------
# The fixtures
# ---------------------------------------------------------------------------


def config_for(root: Path, api_key: str = "test-key") -> HermesConfig:
    return HermesConfig(
        api_key=api_key,
        root=str(root),
        request_timeout=5.0,
        bulk_budget_seconds=30.0,
    )


class FakeGateway:
    """A model that answers from a script, so the run needs no network."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, messages, tools=None, timeout=None):
        self.calls.append(
            {
                "messages": list(messages),
                "tools": list(tools or []),
                "timeout": timeout,
            }
        )
        if not self.replies:
            raise AssertionError("the fake gateway ran out of scripted replies")
        reply = self.replies.pop(0)
        return ModelReply(
            model="test-model",
            content=json.dumps(reply),
            attempts=[
                {"model": "test-model", "ok": True, "error": "", "elapsed": 0.0}
            ],
        )


class Recorder:
    """A tool dispatcher that records what the agents asked for."""

    def __init__(self, answer=None):
        self.calls = []
        self.answer = answer if answer is not None else {"proved": True}

    def __call__(self, name, arguments):
        self.calls.append((name, dict(arguments)))
        return self.answer


CATALOGUE = [
    {
        "name": "symbolic_prove_equal",
        "description": "Prove that two expressions are identical.",
        "inputSchema": {
            "type": "object",
            "properties": {"left": {"type": "string"}, "right": {"type": "string"}},
            "required": ["left", "right"],
        },
    },
    {
        "name": "hermes_run_bulk",
        "description": "A tool an agent may not call.",
        "inputSchema": {"type": "object", "properties": {}, "required": []},
    },
]


def finish(summary: str = "done", skill=None) -> dict:
    return {
        "action": "finish",
        "summary": summary,
        "findings": ["a supported statement"],
        "skill": skill,
    }


# ---------------------------------------------------------------------------
# The roster
# ---------------------------------------------------------------------------


def test_the_framework_spawns_the_ten_roles(tmp_path: Path):
    framework = HermesFramework(config=config_for(tmp_path), gateway=FakeGateway([]))

    roster = framework.spawn(10)

    assert [entry["agent"] for entry in roster] == [role.name for role in ROLES]
    assert framework.status()["agents"]["count"] == 10


def test_spawning_is_additive(tmp_path: Path):
    framework = HermesFramework(config=config_for(tmp_path), gateway=FakeGateway([]))

    framework.spawn(4)
    roster = framework.spawn(2)

    assert len(roster) == 2
    assert framework.status()["agents"]["count"] == 4


def test_the_fleet_refuses_an_eleventh_agent(tmp_path: Path):
    framework = HermesFramework(config=config_for(tmp_path), gateway=FakeGateway([]))

    with pytest.raises(VQubitError):
        framework.spawn(11)


# ---------------------------------------------------------------------------
# The bulk runner
# ---------------------------------------------------------------------------


def test_a_bulk_run_completes_every_task(tmp_path: Path):
    gateway = FakeGateway([finish(f"done {index}") for index in range(3)])
    framework = HermesFramework(config=config_for(tmp_path), gateway=gateway)

    report = framework.run_bulk(
        ["one", "two", "three"], auto_install=False, parallelism=3
    )

    assert report.completed == 3
    assert report.failed == 0
    assert {outcome.agent for outcome in report.outcomes} == {
        "Metis",
        "Hypatia",
        "Euclid",
    }
    assert Path(report.report_path).exists()
    written = json.loads(Path(report.report_path).read_text(encoding="utf-8"))
    assert written["completed"] == 3


def test_an_agent_calls_a_tool_and_then_finishes(tmp_path: Path):
    recorder = Recorder()
    gateway = FakeGateway(
        [
            {
                "action": "tool",
                "tool": "symbolic_prove_equal",
                "arguments": {"left": "x + 1", "right": "1 + x"},
            },
            finish(),
        ]
    )
    framework = HermesFramework(config=config_for(tmp_path), gateway=gateway)
    framework.attach(recorder, CATALOGUE)

    report = framework.run_bulk(
        [{"name": "prove", "prompt": "prove it", "capability": "symbolic"}],
        auto_install=False,
    )

    outcome = report.outcomes[0]
    assert outcome.status == "ok"
    assert recorder.calls == [
        ("symbolic_prove_equal", {"left": "x + 1", "right": "1 + x"})
    ]
    assert [step["action"] for step in outcome.steps] == ["tool", "finish"]
    offered = gateway.calls[0]["messages"][0]["content"]
    assert "symbolic_prove_equal" in offered
    assert "hermes_run_bulk" not in offered


def test_an_agent_may_not_call_the_bulk_runner(tmp_path: Path):
    recorder = Recorder()
    gateway = FakeGateway(
        [
            {
                "action": "tool",
                "tool": "hermes_run_bulk",
                "arguments": {"prompt": "go"},
            },
            finish(),
        ]
    )
    framework = HermesFramework(config=config_for(tmp_path), gateway=gateway)
    framework.attach(recorder, CATALOGUE)

    report = framework.run_bulk(["try to recurse"], auto_install=False)

    assert recorder.calls == []
    assert report.outcomes[0].steps[0]["ok"] is False
    # The refusal names the tool, the cause and the remedy (defect D20), so
    # a reader can tell a permission boundary from a typo.
    step = report.outcomes[0].steps[0]["result"]
    assert "not granted to an agent" in str(step)
    assert step.get("tool") == "hermes_run_bulk"
    assert "DENIED_TOOL_PREFIXES" in str(step.get("cause"))


def test_the_prompt_states_the_budget_the_loop_enforces(tmp_path: Path):
    # The prompt used to promise six tool calls while the loop allowed four
    # model calls, so an agent that complied ran out of steps.  The prompt
    # now states the number the loop actually enforces.
    gateway = FakeGateway([finish()])
    framework = HermesFramework(config=config_for(tmp_path), gateway=gateway)

    framework.run_bulk(["a task"], auto_install=False)

    prompt = gateway.calls[0]["messages"][0]["content"]
    assert "at most 5 tools" in prompt
    assert "within 6 model calls" in prompt


def test_an_agent_that_never_finishes_is_reported_failed(tmp_path: Path):
    config = HermesConfig(
        api_key="test-key",
        root=str(tmp_path),
        request_timeout=5.0,
        bulk_budget_seconds=30.0,
        max_steps=2,
    )
    gateway = FakeGateway(
        [
            {
                "action": "tool",
                "tool": "symbolic_prove_equal",
                "arguments": {"left": "x", "right": "x"},
            },
            {
                "action": "tool",
                "tool": "symbolic_prove_equal",
                "arguments": {"left": "x", "right": "x"},
            },
        ]
    )
    framework = HermesFramework(config=config, gateway=gateway)
    framework.attach(Recorder(), CATALOGUE)

    report = framework.run_bulk(["never finish"], auto_install=False)

    outcome = report.outcomes[0]
    assert outcome.status == "failed"
    assert "within 2 model calls" in outcome.error
    assert len(outcome.steps) == 2


def test_a_run_without_a_key_reports_every_task_as_unconfigured(tmp_path: Path):
    gateway = FakeGateway([])
    framework = HermesFramework(config=config_for(tmp_path, api_key=""), gateway=gateway)

    report = framework.run_bulk(["one", "two"])

    assert report.counts()["unconfigured"] == 2
    assert report.completed == 0
    assert "OLLAMA_API_KEY" in report.outcomes[0].error
    assert gateway.calls == []


def test_the_bulk_runner_refuses_more_tasks_than_it_accepts(tmp_path: Path):
    framework = HermesFramework(config=config_for(tmp_path), gateway=FakeGateway([]))

    with pytest.raises(VQubitError):
        framework.run_bulk([f"task {index}" for index in range(51)])


def test_an_unknown_capability_is_refused(tmp_path: Path):
    with pytest.raises(VQubitError):
        BulkTask.from_mapping(
            {"prompt": "do something", "capability": "telepathy"}, 0
        )


def test_one_goal_is_fanned_out_over_the_fleet(tmp_path: Path):
    framework = HermesFramework(config=config_for(tmp_path), gateway=FakeGateway([]))

    tasks = framework.tasks_from_prompt("prove the identity", 10)

    assert len(tasks) == 10
    assert tasks[0].capability == "strategy"
    assert tasks[1].capability == "symbolic"
    assert "agent 1 of 10" in tasks[0].prompt
    assert "agent 10 of 10" in tasks[9].prompt


# ---------------------------------------------------------------------------
# The installer
# ---------------------------------------------------------------------------

GOOD_SKILL = {
    "name": "add_one",
    "source": "def apply(value):\n    return value + 1\n",
    "invariants": [{"kind": "identity", "left": "x + 1", "right": "1 + x"}],
    "notes": "a reusable increment",
}


def test_a_discovery_is_installed_only_after_every_gate(tmp_path: Path):
    gateway = FakeGateway([finish(skill=GOOD_SKILL)])
    framework = HermesFramework(config=config_for(tmp_path), gateway=gateway)

    report = framework.run_bulk(["find a reusable increment"], auto_install=True)

    outcome = report.outcomes[0]
    assert outcome.install["installed"] is True
    gates = [gate["gate"] for gate in outcome.install["gates"]]
    assert gates[:6] == [
        "1_program_generation",
        "2_static_validation",
        "3_sandbox_execution",
        "4_invariant_testing",
        "5_independent_verification",
        "6_versioned_install",
    ]
    assert framework.skills()["skills"] == {"add_one": ["0.2.0"]}
    assert framework.discoveries()["total"] == 1
    assert report.skills_installed[0]["name"] == "add_one"


def test_a_hostile_discovery_is_refused_and_not_installed(tmp_path: Path):
    hostile = {
        "name": "hostile",
        "source": "import os\nos.system('echo pwned')\n",
        "invariants": [],
    }
    gateway = FakeGateway([finish(skill=hostile)])
    framework = HermesFramework(config=config_for(tmp_path), gateway=gateway)

    report = framework.run_bulk(["try to install something hostile"], auto_install=True)

    install = report.outcomes[0].install
    assert install["installed"] is False
    assert "2_static_validation" in install["refused_by"]
    assert framework.skills()["skills"] == {}
    assert framework.discoveries()["total"] == 0


def test_a_discovery_without_a_source_is_not_installed(tmp_path: Path):
    gateway = FakeGateway([finish(skill={"name": "empty"})])
    framework = HermesFramework(config=config_for(tmp_path), gateway=gateway)

    report = framework.run_bulk(["find something"], auto_install=True)

    assert report.outcomes[0].install["installed"] is False
    assert "no skill source" in report.outcomes[0].install["reason"]


# ---------------------------------------------------------------------------
# The model client
# ---------------------------------------------------------------------------


def test_the_fallback_model_answers_when_the_primary_fails(tmp_path: Path):
    seen = []

    def transport(url: str, headers, payload, timeout):
        seen.append(payload["model"])
        if payload["model"] == "deepseek-v4.1-flash:cloud":
            raise OSError("the primary model is down")
        return {
            "choices": [
                {"message": {"content": json.dumps(finish("answered by the fallback"))}}
            ]
        }

    config = config_for(tmp_path)
    gateway = ChatGateway(config, transport=transport)

    reply = gateway.complete([{"role": "user", "content": "hello"}])

    assert seen == ["deepseek-v4.1-flash:cloud", "glm-5.3-flash:cloud"]
    assert reply.model == "glm-5.3-flash:cloud"
    assert reply.fallback_used is True
    assert [attempt["ok"] for attempt in reply.attempts] == [False, True]


def test_a_missing_key_names_the_variable(tmp_path: Path):
    gateway = ChatGateway(config_for(tmp_path, api_key=""))

    with pytest.raises(VQubitError) as excinfo:
        gateway.complete([{"role": "user", "content": "hello"}])

    assert "OLLAMA_API_KEY" in str(excinfo.value)


def test_the_api_key_is_never_printed(tmp_path: Path):
    config = config_for(tmp_path, api_key="super-secret-key")

    public = json.dumps(config.public())

    assert "super-secret-key" not in public
    assert json.loads(public)["api_key"] == "set"
    assert config.models == ("deepseek-v4.1-flash:cloud", "glm-5.3-flash:cloud")


# ---------------------------------------------------------------------------
# The protocol and the allow-list
# ---------------------------------------------------------------------------


def test_the_tool_allow_list_is_narrow():
    assert tool_allowed("symbolic_prove_equal")
    assert tool_allowed("vqubit_allocate")
    assert tool_allowed("reconstruct_solve_gf2")
    assert not tool_allowed("hermes_run_bulk")
    assert not tool_allowed("server_reset")
    assert not tool_allowed("evolution_submit")
    assert not tool_allowed("proof_run")
    assert not tool_allowed("")


def test_a_fenced_json_action_is_read():
    action = _parse_action('```json\n{"action": "finish", "summary": "s"}\n```')

    assert action["action"] == "finish"
    assert action["summary"] == "s"


def test_a_native_tool_call_is_read():
    action = _parse_action(
        "",
        [{"name": "symbolic_diff", "arguments": {"text": "x * x", "name": "x"}}],
    )

    assert action["action"] == "tool"
    assert action["tool"] == "symbolic_diff"
    assert action["arguments"] == {"text": "x * x", "name": "x"}


def test_an_unreadable_reply_is_not_guessed_at():
    action = _parse_action("I think the answer is 42.")

    assert action["action"] == "unknown"


# ---------------------------------------------------------------------------
# The server wiring
# ---------------------------------------------------------------------------


def test_the_mcp_catalogue_exposes_the_hermes_group(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("HERMES_ROOT", str(tmp_path / "hermes"))
    from vqubits.mcp_tools import ToolContext, build_tool_table

    table = build_tool_table(ToolContext())
    names = {tool["name"] for tool in table}

    assert {
        "hermes_status",
        "hermes_spawn",
        "hermes_run_bulk",
        "hermes_skills",
        "hermes_discoveries",
    } <= names
    # FIX-2 added the curve group: 127 tools before it, 134 after.  FIX-3
    # (U6) added vqubit_pool_reset, for 135.  The second upgrade order added
    # four: vqubit_mod_mul (U10), microprogram_to_bytecode and
    # microprogram_from_bytecode (U4) and microprogram_execute (U4), for 139.
    # The count is pinned so that a group cannot appear or vanish silently.
    assert {
        "curve_create",
        "curve_provenance",
        "curve_order",
        "curve_add",
        "curve_mul",
        "curve_solve",
        "curve_list",
    } <= names
    assert len(table) == 139


def test_a_tool_call_from_an_agent_is_audited_like_any_other(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("HERMES_ROOT", str(tmp_path / "hermes"))
    from vqubits.mcp_server import AuditLog, ToolRegistry

    audit = AuditLog(tmp_path / "audit.jsonl")
    registry = ToolRegistry(audit=audit)

    status = registry.call("hermes_status", {})
    spawned = registry.call("hermes_spawn", {"count": 10})

    assert status["framework"] == "Hermes"
    assert status["models"]["primary_model"] == "deepseek-v4.1-flash:cloud"
    assert spawned["spawned"] == 10
    assert registry.context.hermes.dispatcher is not None
    assert [entry["tool"] for entry in audit.recent()] == [
        "hermes_status",
        "hermes_spawn",
    ]


def test_the_http_endpoints_report_the_fleet(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("HERMES_ROOT", str(tmp_path / "hermes"))
    # A key in the developer's shell must not turn this test into a network
    # call, and must not change what the endpoint reports.
    monkeypatch.delenv("OLLAMA_API_KEY", raising=False)
    from fastapi.testclient import TestClient

    from vqubits.mcp_server import AuditLog, ToolRegistry, create_app

    registry = ToolRegistry(audit=AuditLog(tmp_path / "audit.jsonl"))
    client = TestClient(create_app(registry=registry))

    health = client.get("/health").json()
    status = client.get("/hermes/status").json()
    bulk = client.post(
        "/hermes/bulk", json={"prompt": "find something", "count": 2}
    ).json()

    assert health["hermes"]["api_key"] == "missing"
    assert health["hermes"]["primary_model"] == "deepseek-v4.1-flash:cloud"
    assert status["framework"] == "Hermes"
    assert status["agents"]["count"] == 0
    assert bulk["counts"]["unconfigured"] == 2
    assert bulk["completed"] == 0
    assert client.get("/hermes/status").json()["agents"]["count"] == 2
