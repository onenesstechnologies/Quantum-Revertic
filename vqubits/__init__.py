"""V-Qubits: agent-managed virtual qubits for Quantum Revertic.

Research concept: OneNess Technologies, developed with assistance from
ChatGPT.

The idea is that a *logical* quantum unit need not be backed by a physical
qubit or by an enumerated state vector.  A V-Qubit is an addressable slot in
a *compressed mathematical representation*, and several V-Qubits may share
one representation when their states are correlated.

The modules here are:

``symbolic``
    An expression DAG with simplification, differentiation and identity proofs.
``reps``
    The state backends: dense, product, uniform product, GHZ family, Bell
    pair family, symbolic, and (in ``stabilizer``) Clifford states.
``stabilizer``
    An exact Clifford simulator over sparse generator tableaux.
``pool``
    The address space: up to ten million individually addressable V-Qubits
    with shared representations.
``engine``
    Gates, entanglement, measurement, checkpoints, uncomputation, teleportation
    and reversible arithmetic over a pool.
``fusion``
    The fusion engine, with a provenance ledger and reversible separation.
``storage``
    The SSD-backed storage manager with bounded RAM caching.
``program``
    Agent-to-algorithm transformation: symbolic, reversible, graph and
    V-Qubit instruction views of one program.
``fields``
    Exact arithmetic in GF(p) and GF(2^k), with the primality of the
    modulus and the irreducibility of the polynomial checked.
``curves``
    Elliptic curves over a prime field, in affine, projective and
    Jacobian coordinates, with one group law in each.
``invariants``
    Conserved quadratic forms, exact consistency checking of constraint
    systems, and the decomposition of expressions.
``campaign``
    The 0.2.0 experimental campaign: forty techniques in four phases,
    each with a hypothesis, an independent reference and a measured
    verdict.
``agents``
    The ten supervisory agents with isolated workspaces and resource limits.
``hermes``
    The autonomous fleet: ten agents on a language model, working in bulk.
``evolution``
    The seven-gate self-programming pipeline and the discovery board.
``mcp``
    An MCP server exposing the engine as tools.

The central research question is whether agent-managed symbolic computation
can reproduce useful quantum mathematical results at substantially lower
resource cost than conventional dense simulation.  The honest answer, as
recorded in the benchmark report, is *sometimes*: for states with structure
that compresses, dramatically; for arbitrary states, not at all.
"""

from __future__ import annotations

__version__ = "0.2.0"
__license__ = "MIT"

from .errors import (
    FusionError,
    RegistryError,
    RepresentationMismatch,
    ResourceLimitExceeded,
    SandboxViolation,
    SkillValidationError,
    StorageError,
    UnsupportedOperation,
    VQubitError,
)

__all__ = [
    "__version__",
    "VQubitError",
    "UnsupportedOperation",
    "ResourceLimitExceeded",
    "RepresentationMismatch",
    "FusionError",
    "SandboxViolation",
    "SkillValidationError",
    "RegistryError",
    "StorageError",
    "VQubit",
    "VQubitGroup",
    "VQubitPool",
    "VQEngine",
    "Representation",
    "build",
    "FusionEngine",
    "FusionRecord",
    "Program",
    "Instruction",
]

from .engine import VQEngine
from .fusion import FusionEngine, FusionRecord
from .pool import VQubit, VQubitGroup, VQubitPool
from .program import Instruction, Program
from .reps import Representation, build
