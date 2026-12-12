

# ---------------------------------------------------------------------------
# Runner and command line interface.
# ---------------------------------------------------------------------------

#: The six demos, in order.
DEMOS: Dict[str, Any] = {
    "1": demo_1_teleport,
    "2": demo_2_ghz,
    "3": demo_3_bytes,
    "4": demo_4_ecdlp,
    "5": demo_5_agents,
    "6": demo_6_qasm3,
}


def run_demos(
    which: str = "all",
    curve: str = "f40961",
    seed: int = DEFAULT_SEED,
) -> Dict[str, Any]:
    """Run the requested demos and return a report.

    ``which`` is ``"all"`` or a comma separated list of demo numbers.
    """
    if which.strip().lower() == "all":
        selected = list(DEMOS)
    else:
        selected = [part.strip() for part in which.split(",") if part.strip()]
        unknown = [name for name in selected if name not in DEMOS]
        if unknown:
            raise ReverticError(
                f"unknown demo(s) {unknown}; choose from {sorted(DEMOS)} or 'all'"
            )

    results: Dict[str, Any] = {}
    for name in selected:
        demo = DEMOS[name]
        if name in ("4", "5"):
            results[name] = demo(curve_name=curve, seed=seed)
        else:
            results[name] = demo(seed=seed) if name == "6" else demo()
    return results


def _summary(results: Dict[str, Any]) -> str:
    """One-line-per-demo pass/fail summary."""
    checks = {
        "1": ("exact", "state restored exactly"),
        "2": ("exact", "unwound to |0...0>"),
        "3": ("exact", "byte-exact recovery"),
        "4": ("verified", "Grover answer verified"),
        "5": ("digest_ok", "secret digest verified"),
        "6": ("agreement", "Cirq agrees with local"),
    }
    lines = []
    for name in sorted(results):
        result = results[name]
        key, label = checks.get(name, (None, ""))
        if key is None:
            status = "ok"
        else:
            status = "PASS" if result.get(key) else "FAIL"
        lines.append(f"  demo {name}  {status:4s}  {label}")
    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="quantum_revertic",
        description=(
            "Quantum Revertic -- reversible-first quantum middleware. "
            "Every operation is a bijection with an automatic inverse."
        ),
    )
    parser.add_argument(
        "--demo",
        default="all",
        help="which demo(s) to run: 'all' or a list such as '1,4,6'",
    )
    parser.add_argument(
        "--curve",
        default="f40961",
        choices=sorted(CURVES),
        help="curve used by the elliptic-curve demos",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=DEFAULT_SEED,
        help="seed for every random choice",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the report as JSON instead of the human-readable summary",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="run the internal invariant checks instead of the demos",
    )
    args = parser.parse_args(argv)

    print(f"Quantum Revertic {__version__} -- {__license__} licence")

    if args.self_test:
        report = self_test()
        for name, ok, detail in report["checks"]:
            print(f"  {'PASS' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))
        print()
        print(f"  {report['passed']}/{report['total']} checks passed")
        return 0 if report["passed"] == report["total"] else 1

    try:
        results = run_demos(args.demo, args.curve, args.seed)
    except ReverticError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        printable = {
            name: {
                key: value
                for key, value in result.items()
                if isinstance(value, (str, int, float, bool, type(None)))
            }
            for name, result in results.items()
        }
        print(json.dumps(printable, indent=2, sort_keys=True))
    else:
        print()
        print(_summary(results))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
