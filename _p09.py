

# ---------------------------------------------------------------------------
# OpenQASM 3.0 export.
# ---------------------------------------------------------------------------

#: Gate names understood by the emitter and their QASM3 spelling.
QASM_GATES = {
    "x": "x",
    "y": "y",
    "z": "z",
    "h": "h",
    "s": "s",
    "sdg": "sdg",
    "t": "t",
    "tdg": "tdg",
    "cx": "cx",
    "cz": "cz",
    "swap": "swap",
    "ccx": "ccx",
}


@dataclass
class QASMOp:
    """One OpenQASM 3.0 statement."""

    kind: str  # "gate" | "measure" | "conditional"
    name: str = ""
    qubits: List[int] = field(default_factory=list)
    params: List[float] = field(default_factory=list)
    bit: Optional[int] = None
    value: Optional[int] = None


class QASM3Circuit:
    """Builder for an OpenQASM 3.0 program.

    The emitted dialect is the one Cirq's ``circuit_from_qasm`` accepts:
    standard gate names from ``stdgates.inc``, ``qubit[n] q;`` / ``bit[m] c;``
    declarations, ``measure q[i] -> c[j];`` and brace-less single-statement
    conditionals such as ``if (c[0] == 1) x q[2];``.
    """

    def __init__(self, nqubits: int, nbits: int = 0) -> None:
        if nqubits < 1:
            raise ValueError("a QASM circuit needs at least one qubit")
        self.nqubits = nqubits
        self.nbits = nbits
        self.ops: List[QASMOp] = []
        self.header: List[str] = []

    def add_header(self, line: str) -> "QASM3Circuit":
        """Append a comment line to the program header."""
        self.header.append(line)
        return self

    def add_agent_provenance(self, agents: Sequence[Dict[str, Any]]) -> "QASM3Circuit":
        """Record provisioned agents in the header (provenance only)."""
        for agent in agents:
            self.add_header(
                "agent: {agent} model={model} role={role} steps={steps}".format(**agent)
            )
        return self

    def gate(self, name: str, *qubits: int, params: Sequence[float] = ()) -> "QASM3Circuit":
        """Append a gate statement."""
        if name in ("rx", "ry", "rz"):
            self.ops.append(
                QASMOp(kind="gate", name=name, qubits=list(qubits), params=list(params))
            )
            return self
        if name not in QASM_GATES:
            raise ReverticError(f"gate {name!r} has no QASM3 spelling")
        self.ops.append(QASMOp(kind="gate", name=name, qubits=list(qubits)))
        return self

    def measure(self, qubit: int, bit: int) -> "QASM3Circuit":
        """Append a measurement into a classical bit."""
        if not 0 <= bit < self.nbits:
            raise ValueError(f"classical bit {bit} outside the declared register")
        self.ops.append(QASMOp(kind="measure", qubits=[qubit], bit=bit))
        return self

    def conditional(
        self, bit: int, value: int, name: str, *qubits: int
    ) -> "QASM3Circuit":
        """Append a classically controlled gate.

        OpenQASM 3.0 allows a brace-less single statement, which is what the
        emitter emits so that the program stays inside Cirq's accepted subset.
        """
        if not 0 <= bit < self.nbits:
            raise ValueError(f"classical bit {bit} outside the declared register")
        self.ops.append(
            QASMOp(kind="conditional", name=name, qubits=list(qubits), bit=bit, value=value)
        )
        return self

    def to_qasm3(self) -> str:
        """Render the program as OpenQASM 3.0 text."""
        lines: List[str] = []
        for line in self.header:
            lines.append(f"// {line}")
        lines.append("OPENQASM 3.0;")
        lines.append('include "stdgates.inc";')
        lines.append(f"qubit[{self.nqubits}] q;")
        if self.nbits:
            lines.append(f"bit[{self.nbits}] c;")
        for op in self.ops:
            if op.kind == "gate":
                targets = ", ".join(f"q[{q}]" for q in op.qubits)
                if op.params:
                    args = ", ".join(f"{p:.17g}" for p in op.params)
                    lines.append(f"{op.name}({args}) {targets};")
                else:
                    lines.append(f"{op.name} {targets};")
            elif op.kind == "measure":
                lines.append(f"measure q[{op.qubits[0]}] -> c[{op.bit}];")
            else:
                targets = ", ".join(f"q[{q}]" for q in op.qubits)
                lines.append(f"if (c[{op.bit}] == {op.value}) {op.name} {targets};")
        return "\n".join(lines) + "\n"


def _qiskit_dialect(text: str) -> str:
    """Rewrite bit conditions into the spelling Qiskit's importer expects.

    Cirq accepts ``if (c[0] == 1)`` while Qiskit's OpenQASM 3 importer insists
    on a boolean comparison, ``if (c[0] == true)``.  The two spellings mean
    the same thing; this helper lets the same program be checked by both
    tools so that a genuine syntax error is not masked by the difference.
    """
    return re.sub(r"(==\s*)\d+(\s*\))", r"\1true\2", text)


def validate_qasm3(text: str) -> Dict[str, Any]:
    """Validate OpenQASM 3.0 text with Cirq (preferred) or Qiskit.

    Returns a report describing which backend accepted the program.  Cirq's
    ``circuit_from_qasm`` understands the OpenQASM 3.0 dialect used here.

    Qiskit is checked against a dialect-adjusted copy of the program, because
    the two importers spell bit conditions differently; see
    :func:`_qiskit_dialect`.
    """
    report: Dict[str, Any] = {"text": text, "cirq": None, "qiskit": None}
    try:
        from cirq.contrib.qasm_import import circuit_from_qasm  # type: ignore

        circuit = circuit_from_qasm(text)
        ops = sum(len(m.operations) for m in circuit)
        report["cirq"] = {
            "ok": True,
            "moments": len(circuit),
            "operations": ops,
            "version": getattr(__import__("cirq"), "__version__", "unknown"),
        }
    except Exception as exc:  # pragma: no cover - depends on environment
        report["cirq"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}

    try:
        from qiskit import qasm3  # type: ignore

        circuit = qasm3.loads(_qiskit_dialect(text))
        report["qiskit"] = {"ok": True, "qubits": circuit.num_qubits}
    except Exception as exc:  # pragma: no cover - depends on environment
        report["qiskit"] = {"ok": False, "error": f"{type(exc).__name__}: {exc}"}
    return report
