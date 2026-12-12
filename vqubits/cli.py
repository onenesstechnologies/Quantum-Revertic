"""The command line for the V-Qubit engine.

::

    python -m vqubits --help
    python -m vqubits self-test
    python -m vqubits bench --scales 100 1000 10000 --report docs
    python -m vqubits agents
    python -m vqubits fusion
    python -m vqubits evolution
    python -m vqubits storage
    python -m vqubits program

Every subcommand prints JSON unless ``--markdown`` is given, so the output can
be piped into another tool.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

from . import __version__
from .bench import SCALES, BenchmarkSuite
from .errors import VQubitError

__all__ = ["main"]


def _print(payload: Any, as_json: bool = True) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, sort_keys=True, default=str))
    else:
        print(payload)


def _default_port() -> int:
    """The port the HTTP transport binds to when none is given.

    A hosted platform publishes the port it forwards traffic to in the
    ``PORT`` environment variable -- Render sets it to 10000 by default.
    Binding to a fixed port instead means the platform either fails to
    detect the service or routes traffic to the wrong place, so the
    environment variable is honoured first and 8000 is the local fallback.
    """
    raw = os.environ.get("PORT", "").strip()
    if not raw:
        return 8000
    try:
        port = int(raw)
    except ValueError:
        return 8000
    return port if 1 <= port <= 65535 else 8000


def _cmd_self_test(args: argparse.Namespace) -> int:
    """Run the built-in checks over every layer of the engine."""
    from .selftest import run_self_test

    report = run_self_test()
    if args.json:
        _print(report)
    else:
        for check in report["checks"]:
            status = "PASS" if check["passed"] else "FAIL"
            print(f"  {status}  {check['name']}  {check['detail']}")
        print(f"\n{report['passed']}/{report['total']} checks passed")
    return 0 if report["passed"] == report["total"] else 1


def _cmd_bench(args: argparse.Namespace) -> int:
    """Run the progressive benchmarks and write the report."""
    from .report import write_report
    from .storage import StorageManager

    scales = [int(s) for s in args.scales] if args.scales else list(SCALES)
    storage = StorageManager(root=args.storage, cache_bytes=args.cache_bytes)
    suite = BenchmarkSuite(storage=storage)
    suite.run_all(scales=scales)
    suite.dense_exponential_curve()
    extra: Dict[str, Any] = {
        "storage": storage.usage(),
        "device": storage.device().describe(),
        "external_ssd_present": storage.device().is_external,
    }
    paths = write_report(suite, Path(args.report), extra)
    if args.json:
        payload = {
            "report": {k: str(v) for k, v in paths.items()},
            "rows": [r.describe() for r in suite.results],
            "findings": suite.findings(),
            "extra": extra,
        }
        _print(payload)
    else:
        print(suite.table())
        print()
        for finding in suite.findings():
            print(f"- {finding}")
        print()
        print(f"report written to {paths['markdown']}")
        print(f"raw data written to {paths['json']}")
    return 0


def _cmd_agents(args: argparse.Namespace) -> int:
    """Show the ten supervisory agents and what they cost."""
    from .agents import AgentFleet

    fleet = AgentFleet()
    group = fleet.agent("Metis").manage(1_000_000, "uniform_product")
    payload = fleet.describe()
    payload["example"] = {
        "agent": "Metis",
        "units_managed": len(group),
        "api_calls": fleet.agent("Metis").api_calls,
        "state_description_bytes": fleet.pool.state_description_bytes(),
    }
    _print(payload, not args.json)
    return 0


def _cmd_fusion(args: argparse.Namespace) -> int:
    """Demonstrate the fusion engine and its reversible separation."""
    from .fusion import FusionEngine
    from .pool import VQubitPool

    pool = VQubitPool("fusion-demo")
    engine = FusionEngine(pool)
    first = pool.allocate(2, "dense", name="first")
    second = pool.allocate(2, "dense", name="second")
    record = engine.fuse_groups(first, second)
    separation = engine.separate(record.identifier)
    payload = {
        "ledger": engine.describe(),
        "separation": separation,
    }
    _print(payload, not args.json)
    return 0


def _cmd_evolution(args: argparse.Namespace) -> int:
    """Run a proposal through the seven validation gates."""
    from .evolution import EvolutionPipeline, Proposal

    pipeline = EvolutionPipeline()
    proposal = Proposal(
        name="example-skill",
        source="def apply(x):\n    return x + 1\n",
        author="Hephaestus",
        invariants=[{"kind": "identity", "left": "x + 1", "right": "1 + x"}],
    )
    payload = pipeline.submit(proposal)
    _print(payload, not args.json)
    return 0


def _cmd_storage(args: argparse.Namespace) -> int:
    """Report the storage device in use and its utilisation."""
    from .storage import StorageManager

    storage = StorageManager(root=args.storage, cache_bytes=args.cache_bytes)
    payload = {
        "device": storage.device().describe(),
        "candidates": [c.describe() for c in storage.candidates()],
        "usage": storage.usage(),
        "note": (
            "no external SSD was detected on this host, so the local drive is "
            "used; the report says so rather than implying otherwise"
        ),
    }
    _print(payload, not args.json)
    return 0


def _cmd_program(args: argparse.Namespace) -> int:
    """Show the four views of one agent program."""
    from .engine import VQEngine
    from .pool import VQubitPool
    from .program import Program

    program = Program("bell")
    program.expression("theta * exp(-i * phi)")
    program.gate("h", 0)
    program.gate("cx", 0, 1)
    program.measure(0)
    pool = VQubitPool("program-demo")
    pool.allocate(2, "dense")
    engine = VQEngine(pool, seed=3)
    trace = program.execute(engine)
    payload = {
        "view": program.view().describe(),
        "trace": [entry.describe() for entry in trace],
    }
    _print(payload, not args.json)
    return 0


def _cmd_mcp(args: argparse.Namespace) -> int:
    """Serve the V-Qubit tools over the Model Context Protocol."""
    if getattr(args, "http", False):
        from .mcp_server import serve_http

        serve_http(host=args.host, port=args.port)
        return 0
    from .mcp_server import serve_stdio

    serve_stdio()
    return 0



def _cmd_campaign(args: argparse.Namespace) -> int:
    """Run the forty experimental techniques and write the report."""
    from .campaign import TECHNIQUES
    from .campaign.report import write_campaign
    from .campaign.runner import CampaignRunner

    techniques = list(TECHNIQUES)
    if getattr(args, "technique", None):
        wanted = set(int(value) for value in args.technique)
        techniques = [t for t in techniques if t.number in wanted]
        if not techniques:
            print("error: no technique matched", file=sys.stderr)
            return 2
    if getattr(args, "phase", None):
        phase = int(args.phase)
        techniques = [t for t in techniques if t.phase == phase]
        if not techniques:
            print("error: no technique matched that phase", file=sys.stderr)
            return 2

    runner = CampaignRunner(
        techniques,
        seed=int(args.seed),
        storage_root=args.storage,
        cache_bytes=int(args.cache_bytes),
    )
    results = runner.run_all()
    summary = runner.summary()
    paths = write_campaign(results, summary, args.report)

    if args.json:
        _print(
            {
                "summary": summary,
                "results": [result.describe() for result in results],
                "report": {key: str(value) for key, value in paths.items()},
            }
        )
    else:
        print(
            f"{summary['passed']}/{summary['total']} techniques agreed with "
            "their independent reference"
        )
        for result in results:
            mark = "ok  " if result.passed else "FAIL"
            print(
                f"  {mark} {result.technique.number:02d} "
                f"{result.technique.slug:<32} {result.agent:<14} "
                f"{result.outcome.status}"
            )
            if result.error:
                print(f"        {result.error}")
        print()
        print(f"report written to {paths['index']}")
    return 0 if summary["failed"] == 0 else 1


def _cmd_verify_skill(args: argparse.Namespace) -> int:
    """Run every example from the installed skill."""
    from .verify_skill import main as verify

    return verify()


def _cmd_qrv(args: argparse.Namespace) -> int:
    """Run, check or list Quantum Revertic language programs."""
    from .qrl.cli import check_file, run_examples, run_file
    from .qrl.errors import QRLanguageError

    if args.qrv_command == "check":
        try:
            payload = check_file(args.file)
        except QRLanguageError as exc:
            _print({"valid": False, **exc.describe()}, not args.json)
            return 1
        _print(payload, not args.json)
        return 0
    if args.qrv_command == "examples":
        payload = run_examples()
        _print(payload, not args.json)
        return 0 if payload.get("passed", 0) == payload.get("total", 0) else 1
    try:
        payload = run_file(args.file)
    except QRLanguageError as exc:
        _print({"ok": False, **exc.describe()}, not args.json)
        return 1
    payload["ok"] = True
    _print(payload, not args.json)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="vqubits",
        description="Quantum Revertic V-Qubits: agent-managed virtual qubits.",
    )
    parser.add_argument("--version", action="version", version=f"vqubits {__version__}")
    parser.add_argument(
        "--json",
        action="store_true",
        help="print JSON (the default for most subcommands)",
    )
    subparsers = parser.add_subparsers(dest="command")

    test = subparsers.add_parser("self-test", help="run the built-in checks")
    test.set_defaults(func=_cmd_self_test)

    bench = subparsers.add_parser("bench", help="run the progressive benchmarks")
    bench.add_argument("--scales", nargs="*", help="the logical-unit scales to test")
    bench.add_argument("--report", default="docs", help="where to write the report")
    bench.add_argument("--storage", default=None, help="the storage root")
    bench.add_argument("--cache-bytes", type=int, default=64 * 1024 * 1024)
    bench.set_defaults(func=_cmd_bench)

    agents = subparsers.add_parser("agents", help="describe the supervisory fleet")
    agents.set_defaults(func=_cmd_agents)

    fusion = subparsers.add_parser("fusion", help="demonstrate the fusion engine")
    fusion.set_defaults(func=_cmd_fusion)

    evolution = subparsers.add_parser("evolution", help="run the seven gates")
    evolution.set_defaults(func=_cmd_evolution)

    storage = subparsers.add_parser("storage", help="report the storage device")
    storage.add_argument("--storage", default=None)
    storage.add_argument("--cache-bytes", type=int, default=64 * 1024 * 1024)
    storage.set_defaults(func=_cmd_storage)

    program = subparsers.add_parser("program", help="show the program views")
    program.set_defaults(func=_cmd_program)

    mcp = subparsers.add_parser(
        "mcp",
        help="serve the MCP tools over stdio or Streamable HTTP",
    )
    mcp.add_argument(
        "--http",
        action="store_true",
        help="serve over Streamable HTTP instead of stdio",
    )
    mcp.add_argument("--host", default="127.0.0.1", help="the HTTP bind address")
    mcp.add_argument(
        "--port",
        type=int,
        default=_default_port(),
        help=(
            "the HTTP port; defaults to the PORT environment variable when it "
            "is set, and to 8000 otherwise.  Render sets PORT to 10000 by "
            "default and forwards traffic to that port, so a hosted "
            "deployment needs the environment variable to be honoured"
        ),
    )
    mcp.set_defaults(func=_cmd_mcp)


    campaign = subparsers.add_parser(
        "campaign",
        help="run the forty experimental techniques and write the report",
    )
    campaign.add_argument(
        "--report", default="docs/campaign", help="where to write the report"
    )
    campaign.add_argument(
        "--technique", nargs="*", help="run only these technique numbers"
    )
    campaign.add_argument(
        "--phase", type=int, default=None, help="run only this phase"
    )
    campaign.add_argument(
        "--seed", type=int, default=20261211, help="the experiment seed"
    )
    campaign.add_argument("--storage", default=None, help="the storage root")
    campaign.add_argument("--cache-bytes", type=int, default=64 * 1024 * 1024)
    campaign.set_defaults(func=_cmd_campaign)

    verify = subparsers.add_parser(
        "verify-skill", help="run every example from the installed skill"
    )
    verify.set_defaults(func=_cmd_verify_skill)

    qrv = subparsers.add_parser(
        "qrv", help="run Quantum Revertic language programs"
    )
    qrv.add_argument(
        "qrv_command",
        choices=["run", "check", "examples"],
        help="what to do with the language programs",
    )
    qrv.add_argument("file", nargs="?", help="the source file to run or check")
    qrv.set_defaults(func=_cmd_qrv)

    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    if not getattr(args, "func", None):
        parser.print_help()
        return 1
    try:
        return int(args.func(args))
    except VQubitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
