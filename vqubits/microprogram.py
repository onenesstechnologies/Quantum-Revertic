"""Capability 09 -- self-reprogramming V-Qubits.

Every V-Qubit may carry its own small program.  The program may inherit from
another, may be versioned, may be mutated under control, must validate before
it is allowed to run, and may be rolled back to an earlier version.

The memory problem is real: a million V-Qubits each with their own program
would cost a million programs.  The solution is **templates**.  A template
holds the instruction sequence once; a V-Qubit that uses the template holds
only a reference to it plus whatever it changes.  The pool then reports both
the number of V-Qubits and the number of *distinct* program bodies, so a
report cannot claim a million programs where there is one.

The rules that make mutation safe:

* a mutation is **controlled** -- it must name the agent that is making it
  and it is recorded with that name;
* a mutation must **validate** -- the proposed body is checked for a
  balanced gate sequence, known gate names, and in-range targets;
* every version is kept, so a rollback is exact rather than approximate;
* the lineage is explicit, so a reader can see which template a program
  came from and what was changed.
"""

from __future__ import annotations

import copy
import hashlib
import json
import struct
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .errors import SandboxViolation, SkillValidationError

__all__ = [
    "MicroProgram",
    "ProgramVersion",
    "ProgramTemplate",
    "Mutation",
    "MicroProgramRegistry",
    "KNOWN_GATES",
    "BYTECODE_MAGIC",
    "to_bytecode",
    "from_bytecode",
]


#: The gates a micro-program may contain.
KNOWN_GATES = (
    "h",
    "x",
    "y",
    "z",
    "s",
    "sdg",
    "t",
    "tdg",
    "rx",
    "ry",
    "rz",
    "cx",
    "cnot",
    "cz",
    "swap",
    "ccx",
    "measure",
)

#: The gates that need a measurement at the end of a reversible program.
_TERMINAL = "measure"

#: Gate aliases.  ``cnot`` is the name most circuits use for ``cx``, and a
#: body written with it used to be rejected by the validator that the bulk
#: path never called (defect D2).  The alias is resolved everywhere a body is
#: consumed, so it is a real alias rather than a name the validator tolerates.
GATE_ALIASES = {"cnot": "cx"}


def normalise_body(body: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return ``body`` with every gate alias resolved."""
    resolved: List[Dict[str, Any]] = []
    for instruction in body:
        item = dict(instruction)
        name = str(item.get("gate", ""))
        if name in GATE_ALIASES:
            item["gate"] = GATE_ALIASES[name]
        resolved.append(item)
    return resolved


# ---------------------------------------------------------------------------
# Bytecode (upgrade U4)
#
# A unit that carries a program is only useful if the program can leave the
# process it was written in.  Before this, a micro-program existed only as a
# JSON list of dictionaries: there was no serialised form at all, so a program
# could not be stored, shipped to another session, or compared byte for byte.
# The encoding below is deliberately small and completely specified:
#
#   header    magic "VQB1"  | width (uint32) | instruction count (uint32)
#   instr     opcode (uint8) | target count (uint8) | targets (uint32 each)
#             | param count (uint8) | params (float64 each)
#
# Every number is big-endian, the opcodes are the indices of KNOWN_GATES, and
# the decoder rejects anything that is not exactly consumed.  The round trip
# ``from_bytecode(to_bytecode(body))`` therefore returns the normalised body
# bit for bit, and ``to_bytecode(from_bytecode(data)) == data`` for every
# byte string this module produced.
# ---------------------------------------------------------------------------

#: The magic prefix of a serialised program body.
BYTECODE_MAGIC = b"VQB1"

#: The opcode of every gate, in the order of :data:`KNOWN_GATES`.
_OPCODE: Dict[str, int] = {name: index for index, name in enumerate(KNOWN_GATES)}
_GATE_BY_OPCODE: Dict[int, str] = {index: name for name, index in _OPCODE.items()}

_BYTECODE_HEADER = struct.Struct(">4sII")
_INSTRUCTION_HEADER = struct.Struct(">BB")
_TARGET = struct.Struct(">I")
_PARAM = struct.Struct(">d")


def _need(offset: int, size: int, total: int) -> None:
    if offset + size > total:
        raise ValueError(
            f"the bytecode ends inside an instruction: {total - offset} byte(s) "
            f"left where {size} are required"
        )


def to_bytecode(body: Sequence[Dict[str, Any]], width: int = 0) -> bytes:
    """Serialise a program body into bytes (upgrade U4).

    The body is normalised first, so ``cnot`` is stored as ``cx`` and reads
    back as ``cx``: the encoding has one name per gate, not two.  An
    instruction that carries a key other than ``gate``, ``targets`` or
    ``params`` is refused rather than silently stripped, because a
    serialisation that loses a field is not a faithful one.
    """
    width = int(width)
    if width < 0:
        raise ValueError("the register width cannot be negative")
    instructions = normalise_body(body)
    chunks = [_BYTECODE_HEADER.pack(BYTECODE_MAGIC, width, len(instructions))]
    for index, instruction in enumerate(instructions):
        extra = sorted(set(instruction) - {"gate", "targets", "params"})
        if extra:
            raise ValueError(
                f"instruction {index} carries the key(s) {extra}, which the "
                "bytecode has no field for; a body is (gate, targets, params)"
            )
        name = str(instruction.get("gate", ""))
        if name not in _OPCODE:
            raise ValueError(f"instruction {index} uses the unknown gate {name!r}")
        targets = [int(target) for target in instruction.get("targets", [])]
        params = [float(param) for param in instruction.get("params", [])]
        if len(targets) > 255:
            raise ValueError(f"instruction {index} addresses {len(targets)} targets")
        if len(params) > 255:
            raise ValueError(f"instruction {index} carries {len(params)} parameters")
        chunks.append(_INSTRUCTION_HEADER.pack(_OPCODE[name], len(targets)))
        for target in targets:
            if not 0 <= target <= 0xFFFFFFFF:
                raise ValueError(
                    f"instruction {index} targets {target}, which does not fit "
                    "in a uint32"
                )
            chunks.append(_TARGET.pack(target))
        chunks.append(bytes([len(params)]))
        for param in params:
            chunks.append(_PARAM.pack(param))
    return b"".join(chunks)

def from_bytecode(data: bytes) -> Tuple[List[Dict[str, Any]], int]:
    """Read a program body back out of bytes (upgrade U4).

    The inverse of :func:`to_bytecode`.  Returns ``(body, width)``.  Trailing
    bytes are refused: a decoder that ignores them cannot tell a valid program
    from a valid program with something appended, and that difference matters
    when the digest of the byte string is the provenance.
    """
    raw = memoryview(bytes(data))
    total = len(raw)
    if total < _BYTECODE_HEADER.size:
        raise ValueError(
            f"a bytecode program needs at least {_BYTECODE_HEADER.size} bytes, "
            f"got {total}"
        )
    magic, width, count = _BYTECODE_HEADER.unpack_from(raw, 0)
    if magic != BYTECODE_MAGIC:
        raise ValueError(
            f"the magic is {bytes(magic)!r}, not {BYTECODE_MAGIC!r}; this is not "
            "a Quantum Revertic program body"
        )
    offset = _BYTECODE_HEADER.size
    body: List[Dict[str, Any]] = []
    for index in range(count):
        _need(offset, _INSTRUCTION_HEADER.size, total)
        opcode, target_count = _INSTRUCTION_HEADER.unpack_from(raw, offset)
        offset += _INSTRUCTION_HEADER.size
        name = _GATE_BY_OPCODE.get(opcode)
        if name is None:
            raise ValueError(f"instruction {index} has the unknown opcode {opcode}")
        targets: List[int] = []
        for _ in range(target_count):
            _need(offset, _TARGET.size, total)
            targets.append(int(_TARGET.unpack_from(raw, offset)[0]))
            offset += _TARGET.size
        _need(offset, 1, total)
        param_count = int(raw[offset])
        offset += 1
        params: List[float] = []
        for _ in range(param_count):
            _need(offset, _PARAM.size, total)
            params.append(float(_PARAM.unpack_from(raw, offset)[0]))
            offset += _PARAM.size
        instruction: Dict[str, Any] = {"gate": name, "targets": targets}
        if params:
            instruction["params"] = params
        body.append(instruction)
    if offset != total:
        raise ValueError(
            f"{total - offset} trailing byte(s) after {count} instruction(s)"
        )
    return body, int(width)




@dataclass
class ProgramVersion:
    """One immutable version of a program body."""

    version: int
    body: List[Dict[str, Any]]
    author: str
    created: float
    note: str = ""
    digest: str = ""

    def __post_init__(self) -> None:
        if not self.digest:
            self.digest = hashlib.sha256(
                json.dumps(self.body, sort_keys=True).encode("utf-8")
            ).hexdigest()

    def describe(self) -> Dict[str, Any]:
        return {
            "version": self.version,
            "body": self.body,
            "author": self.author,
            "created": self.created,
            "note": self.note,
            "digest": self.digest,
        }


@dataclass
class Mutation:
    """A recorded, controlled change to a program."""

    identifier: str
    created: float
    author: str
    from_version: int
    to_version: int
    reason: str
    validated: bool
    detail: Dict[str, Any] = field(default_factory=dict)

    def describe(self) -> Dict[str, Any]:
        return {
            "id": self.identifier,
            "created": self.created,
            "author": self.author,
            "from_version": self.from_version,
            "to_version": self.to_version,
            "reason": self.reason,
            "validated": self.validated,
            "detail": dict(self.detail),
        }


@dataclass
class MicroProgram:
    """A V-Qubit's own program.

    The body may come from a template, in which case ``template`` is set and
    the local ``body`` holds only the instructions that differ from it.
    """

    name: str
    body: List[Dict[str, Any]] = field(default_factory=list)
    template: Optional[str] = None
    versions: List[ProgramVersion] = field(default_factory=list)
    lineage: List[str] = field(default_factory=list)
    current_version: int = 0

    def effective_body(self) -> List[Dict[str, Any]]:
        """The full instruction sequence, template included.

        A program built from a template holds only the instructions
        that differ from it, so the template's own body has to be
        recovered from the version the program was instantiated from.
        The current version's body is the authoritative answer, because
        a mutation replaces it with the whole body.
        """
        if self.template is not None and self.versions:
            for version in self.versions:
                if version.version == self.current_version:
                    return normalise_body(version.body)
        return normalise_body(self.body)

    def bytecode(self, width: int = 0) -> bytes:
        """The program's serialised form (upgrade U4).

        The body used is :meth:`effective_body`, so a program that was
        instantiated from a template serialises the whole instruction
        sequence rather than the (possibly empty) local diff.
        """
        return to_bytecode(self.effective_body(), width)

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "template": self.template,
            "body": list(self.body),
            "current_version": self.current_version,
            "versions": [v.describe() for v in self.versions],
            "lineage": list(self.lineage),
        }


class ProgramTemplate:
    """A shared program body used by many V-Qubits."""

    def __init__(self, name: str, body: Sequence[Dict[str, Any]] = ()) -> None:
        self.name = name
        self.body = list(body)
        self.users: List[str] = []
        self._counter = 0
        self.versions: List[ProgramVersion] = []

    def add_version(
        self,
        body: Sequence[Dict[str, Any]],
        author: str = "Metis",
        note: str = "",
    ) -> ProgramVersion:
        self._counter += 1
        version = ProgramVersion(
            version=self._counter,
            body=list(body),
            author=author,
            created=time.time(),
            note=note,
        )
        self.versions.append(version)
        self.body = list(body)
        return version

    def instantiate(self, name: str) -> MicroProgram:
        """Create a V-Qubit program that uses this template."""
        program = MicroProgram(
            name=name,
            body=[],
            template=self.name,
            lineage=[self.name],
        )
        if self.versions:
            latest = self.versions[-1]
            program.current_version = latest.version
            program.versions.append(
                ProgramVersion(
                    version=latest.version,
                    body=list(latest.body),
                    author=latest.author,
                    created=latest.created,
                    note=latest.note,
                )
            )
        else:
            program.current_version = 1
            program.versions.append(
                ProgramVersion(
                    version=1,
                    body=list(self.body),
                    author="Metis",
                    created=time.time(),
                    note="initial template",
                )
            )
        self.users.append(name)
        return program

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "users": len(self.users),
            "body": list(self.body),
            "versions": [v.describe() for v in self.versions],
        }


class MicroProgramRegistry:
    """Owns the templates and the per-V-Qubit programs."""

    def __init__(self) -> None:
        self.templates: Dict[str, ProgramTemplate] = {}
        self.programs: Dict[str, MicroProgram] = {}
        self.mutations: List[Mutation] = []
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"mutation-{self._counter:04d}"

    # -- templates ---------------------------------------------------------
    def add_template(
        self,
        name: str,
        body: Sequence[Dict[str, Any]],
    ) -> ProgramTemplate:
        if name in self.templates:
            raise ValueError(f"a template named {name!r} already exists")
        report = self.validate(body)
        if not list(body):
            raise ValueError("a template body cannot be empty")
        if not report.get("valid", False):
            raise ValueError(
                "the template body does not validate: "
                + "; ".join(report.get("problems", []))
            )
        template = ProgramTemplate(name, body)
        template.add_version(body, author="Metis", note="initial template")
        self.templates[name] = template
        return template

    def instantiate(self, template: str, name: str) -> MicroProgram:
        if template not in self.templates:
            raise KeyError(f"no template named {template!r}")
        if name in self.programs:
            raise ValueError(f"a program named {name!r} already exists")
        program = self.templates[template].instantiate(name)
        self.programs[name] = program
        return program

    def create(
        self,
        name: str,
        body: Sequence[Dict[str, Any]],
        inherit: Optional[str] = None,
    ) -> MicroProgram:
        """Create a program, optionally inheriting from another program."""
        if name in self.programs:
            raise ValueError(f"a program named {name!r} already exists")
        body_list = list(body)
        program = MicroProgram(name=name, body=body_list)
        if inherit is not None:
            if inherit not in self.programs:
                raise KeyError(f"no program named {inherit!r}")
            parent = self.programs[inherit]
            program.lineage = list(parent.lineage) + [inherit]
            program.current_version = parent.current_version
            program.versions.extend(parent.versions)
            if not body_list:
                # Inheriting without adding instructions means "run what the
                # parent runs".  Installing an empty body produced a program
                # that executed nothing while claiming to inherit (defect D9).
                body_list = list(parent.effective_body())
                program.body = list(body_list)
        if not body_list:
            raise ValueError(
                f"the program {name!r} would have an empty body; a program "
                "that executes no gate is not installed"
            )
        program.versions.append(
            ProgramVersion(
                version=program.current_version + 1,
                body=list(body_list),
                author="Metis",
                created=time.time(),
                note="created",
            )
        )
        program.current_version = program.versions[-1].version
        self.programs[name] = program
        return program

    # -- validation --------------------------------------------------------
    def validate(self, body: Sequence[Dict[str, Any]], width: int = 0) -> Dict[str, Any]:
        """Check a proposed program body.

        The checks are structural: known gates, distinct in-range targets, a
        sensible arity for each gate, and no measurement in the middle of a
        body that is supposed to stay reversible.
        """
        problems: List[str] = []
        seen_measure = False
        for index, instruction in enumerate(body):
            raw_name = str(instruction.get("gate", ""))
            name = GATE_ALIASES.get(raw_name, raw_name)
            if raw_name not in KNOWN_GATES:
                problems.append(
                    f"instruction {index} uses the unknown gate {name!r}"
                )
                continue
            targets = list(instruction.get("targets", []))
            if len(set(targets)) != len(targets):
                problems.append(f"instruction {index} repeats a target")
            if width:
                for target in targets:
                    if not 0 <= int(target) < width:
                        problems.append(
                            f"instruction {index} targets qubit {target}, which "
                            f"is outside the register of width {width}"
                        )
            arity = {
                "h": 1, "x": 1, "y": 1, "z": 1, "s": 1, "sdg": 1, "t": 1,
                "tdg": 1, "rx": 1, "ry": 1, "rz": 1, "cx": 2, "cnot": 2,
                "cz": 2, "swap": 2, "ccx": 3, "measure": 1,
            }.get(name, 0)
            if arity and len(targets) != arity:
                problems.append(
                    f"instruction {index} gives {len(targets)} target(s) to "
                    f"{name!r}, which takes {arity}"
                )
            if name == _TERMINAL:
                seen_measure = True
            elif seen_measure:
                problems.append(
                    f"instruction {index} follows a measurement, so the body "
                    "is no longer reversible"
                )
        return {
            "valid": not problems,
            "problems": problems,
            "instructions": len(body),
        }

    # -- mutation ----------------------------------------------------------
    def mutate(
        self,
        name: str,
        body: Sequence[Dict[str, Any]],
        author: str,
        reason: str,
        width: int = 0,
    ) -> MicroProgram:
        """Change a program under control, after validation.

        The mutation is refused when the proposed body does not validate;
        the previous version is untouched in that case.
        """
        if name not in self.programs:
            raise KeyError(f"no program named {name!r}")
        if not author:
            raise SandboxViolation("a mutation must name the agent making it")
        program = self.programs[name]
        report = self.validate(body, width)
        previous = program.current_version
        mutation = Mutation(
            identifier=self._next_id(),
            created=time.time(),
            author=author,
            from_version=previous,
            to_version=previous + 1,
            reason=reason,
            validated=report["valid"],
            detail=report,
        )
        self.mutations.append(mutation)
        if not report["valid"]:
            raise SkillValidationError(
                f"the proposed program was rejected: {'; '.join(report['problems'])}"
            )
        version = ProgramVersion(
            version=previous + 1,
            body=list(body),
            author=author,
            created=time.time(),
            note=reason,
        )
        program.versions.append(version)
        program.current_version = version.version
        program.body = list(body)
        return program

    def rollback(self, name: str, version: Optional[int] = None) -> MicroProgram:
        """Restore an earlier version of a program."""
        if name not in self.programs:
            raise KeyError(f"no program named {name!r}")
        program = self.programs[name]
        if not program.versions:
            raise SkillValidationError(f"the program {name!r} has no versions")
        if version is None:
            version = program.versions[-2].version if len(program.versions) > 1 else (
                program.versions[0].version
            )
        match = next((v for v in program.versions if v.version == version), None)
        if match is None:
            raise SkillValidationError(
                f"the program {name!r} has no version {version}"
            )
        program.body = list(match.body)
        program.current_version = match.version
        return program

    # -- accounting --------------------------------------------------------
    def accounting(self) -> Dict[str, Any]:
        """How many programs exist, and how many *distinct* bodies they hold.

        This is the number that matters for the memory claim: a million
        V-Qubits sharing one template hold one program body, not a million.
        """
        digests = {
            v.digest
            for program in self.programs.values()
            for v in program.versions
        }
        return {
            "programs": len(self.programs),
            "templates": len(self.templates),
            "distinct_bodies": len(digests),
            "mutations": len(self.mutations),
            "versions": sum(len(p.versions) for p in self.programs.values()),
            "note": (
                "the distinct-body count is the memory-relevant number; the "
                "program count is the address count"
            ),
        }

    def describe(self) -> Dict[str, Any]:
        return {
            "accounting": self.accounting(),
            "templates": [t.describe() for t in self.templates.values()],
            "programs": [p.describe() for p in self.programs.values()],
            "mutations": [m.describe() for m in self.mutations],
        }