"""The tests for the audit-log contract.

The contract the server promises is that every call is recorded exactly once
and that the log can never change the answer a client gets.  These tests
pin both halves of that promise down, because a regression in either is
silent: a lost audit entry looks exactly like a quiet server, and a masked
error looks exactly like a working one.
"""

from __future__ import annotations

import json
import unittest.mock as mock
from pathlib import Path

import pytest

from vqubits.errors import AuditError, QuotaExceeded
from vqubits.mcp_server import AuditLog, ToolRegistry
from vqubits.storage import StorageManager


# ---------------------------------------------------------------------------
# The log itself
# ---------------------------------------------------------------------------


def test_a_successful_call_is_recorded_once(tmp_path: Path):
    log = AuditLog(tmp_path / "audit.jsonl")
    registry = ToolRegistry(audit=log)

    registry.call("vqubit_allocate", {"count": 2})

    entries = log.recent()
    assert len(entries) == 1
    assert entries[0]["tool"] == "vqubit_allocate"
    assert entries[0]["status"] == "ok"
    written = (tmp_path / "audit.jsonl").read_text().strip().splitlines()
    assert written == [json.dumps(entries[0], sort_keys=True, default=str)]


def test_a_failing_call_is_recorded_with_its_error(tmp_path: Path):
    log = AuditLog(tmp_path / "audit.jsonl")
    registry = ToolRegistry(audit=log)

    with pytest.raises(Exception):
        registry.call("vqubit_allocate", {"count": 2, "unknown": True})

    entries = log.recent()
    assert len(entries) == 1
    assert entries[0]["status"] == "error"
    assert "unknown" in entries[0]["detail"]["error"]


def test_a_call_for_a_missing_tool_is_still_recorded(tmp_path: Path):
    """An unknown tool is a call, and the log must show that it happened."""
    log = AuditLog(tmp_path / "audit.jsonl")
    registry = ToolRegistry(audit=log)

    with pytest.raises(Exception):
        registry.call("no_such_tool", {})

    entries = log.recent()
    assert len(entries) == 1
    assert entries[0]["status"] == "error"
    assert "no_such_tool" in entries[0]["detail"]["error"]


def test_a_timeout_is_recorded(tmp_path: Path):
    """A timeout is exactly the event the log exists to capture."""
    log = AuditLog(tmp_path / "audit.jsonl")
    registry = ToolRegistry(audit=log)
    registry.quotas.max_seconds_per_call = 0.05

    tool = registry._by_name["vqubit_allocate"]
    original = tool["handler"]

    def slow(arguments):
        import time

        time.sleep(1.0)

    tool["handler"] = slow
    try:
        with pytest.raises(QuotaExceeded):
            registry.call("vqubit_allocate", {"count": 2})
    finally:
        tool["handler"] = original

    entries = log.recent()
    assert len(entries) == 1
    assert entries[0]["status"] == "timeout"
    assert "error" in entries[0]["detail"]


# ---------------------------------------------------------------------------
# The log cannot change the answer
# ---------------------------------------------------------------------------


def test_an_unwritable_log_does_not_fail_the_call(tmp_path: Path):
    """The audit write must not replace the outcome of the call."""
    log = AuditLog(tmp_path / "audit.jsonl")
    registry = ToolRegistry(audit=log)

    with mock.patch.object(
        type(log.path), "open", side_effect=OSError("the disk is full")
    ):
        result = registry.call("vqubit_allocate", {"count": 2})

    assert result is not None
    assert log.write_failures == 1
    assert "disk is full" in log.last_write_error


def test_an_unwritable_log_does_not_mask_a_failing_call(tmp_path: Path):
    """The failing call keeps its own error, not an audit error."""
    log = AuditLog(tmp_path / "audit.jsonl")
    registry = ToolRegistry(audit=log)

    with mock.patch.object(
        type(log.path), "open", side_effect=OSError("the disk is full")
    ):
        with pytest.raises(Exception) as excinfo:
            registry.call("vqubit_allocate", {"count": 2, "unknown": True})

    assert "unknown" in str(excinfo.value)
    assert "disk is full" not in str(excinfo.value)
    assert log.write_failures == 1


def test_the_health_report_counts_the_write_failures(tmp_path: Path):
    log = AuditLog(tmp_path / "audit.jsonl")
    described = log.describe()
    assert described["write_failures"] == 0
    assert described["last_write_error"] == ""


# ---------------------------------------------------------------------------
# The fallbacks on a hosted deployment
# ---------------------------------------------------------------------------


def test_an_unwritable_audit_path_falls_back_and_says_so(tmp_path: Path):
    """A disk the container does not own must not stop the server."""
    blocker = tmp_path / "blocker"
    blocker.write_text("this is a file, not a directory")

    log = AuditLog(blocker / "audit.jsonl")

    assert log.path != log.requested_path
    assert log.fallback_reason
    assert str(blocker) in log.fallback_reason
    assert log.describe()["requested_path"] == str(blocker / "audit.jsonl")


def test_a_log_with_nowhere_to_write_refuses_to_start(tmp_path: Path, monkeypatch):
    """When neither path can be prepared, the server says so instead of
    pretending it is auditing."""
    blocker = tmp_path / "blocker"
    blocker.write_text("this is a file, not a directory")

    def refuse(*args, **kwargs):
        raise OSError("no writable directory anywhere")

    monkeypatch.setattr("pathlib.Path.mkdir", refuse)

    with pytest.raises(AuditError):
        AuditLog(blocker / "audit.jsonl")


def test_an_unwritable_storage_root_falls_back_and_says_so(tmp_path: Path):
    blocker = tmp_path / "blocker"
    blocker.write_text("this is a file, not a directory")

    storage = StorageManager(root=blocker / "storage")

    assert storage.root != storage.requested_root
    assert storage.root_fallback_reason
    usage = storage.usage()
    assert usage["persistent"] is False
    assert usage["root_fallback_reason"]


def test_a_writable_storage_root_is_reported_as_persistent(tmp_path: Path):
    storage = StorageManager(root=tmp_path / "storage")

    usage = storage.usage()
    assert usage["persistent"] is True
    assert usage["root_fallback_reason"] == ""
    assert usage["root"] == str(tmp_path / "storage")


def test_the_storage_root_comes_from_the_environment(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("VQUBIT_STORAGE_ROOT", str(tmp_path / "from-env"))
    storage = StorageManager()
    assert storage.root == tmp_path / "from-env"
