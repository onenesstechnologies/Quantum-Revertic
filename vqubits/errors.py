"""Exception hierarchy for the V-Qubit engine.

Every failure mode that a benchmark might hit is a distinct class, so that a
report can say *why* something was refused instead of silently degrading.
"""

from __future__ import annotations


class VQubitError(Exception):
    """Base class for every error raised by the V-Qubit engine."""


class UnsupportedOperation(VQubitError):
    """The requested operation has no faithful representation.

    Raised instead of silently approximating.  The message always names the
    operation and the reason it cannot be honoured.
    """


class ResourceLimitExceeded(VQubitError):
    """A resource budget (RAM, amplitude count, support size) was exhausted."""


class RepresentationMismatch(VQubitError):
    """Two V-Qubits live in incompatible representations."""


class FusionError(VQubitError):
    """A fusion could not be performed or could not be reversed."""


class SandboxViolation(VQubitError):
    """A proposed skill modification violated the sandbox policy."""


class SkillValidationError(VQubitError):
    """A proposed skill failed one of the seven validation gates."""


class RegistryError(VQubitError):
    """The shared experiment registry could not be read or written."""


class StorageError(VQubitError):
    """The SSD-backed storage manager could not satisfy a request."""


class InformationLossError(VQubitError):
    """A transformation destroyed information that could not be recovered.

    Raised when a caller demands a reversible result from a map that has a
    null space, rather than returning a plausible-looking approximation.
    """


class VerificationError(VQubitError):
    """An independent check disagreed with the primary result.

    Raised by the convergence, fusion and proof machinery when two
    implementations of the same mathematics do not agree.
    """


class LanguageError(VQubitError):
    """A Quantum Revertic source file could not be parsed or executed."""


class QuotaExceeded(VQubitError):
    """A resource quota (units, calls, bytes, time) was exhausted."""


class AuditError(VQubitError):
    """The audit log could not be written or read."""


class ModelUnavailable(VQubitError):
    """No model in the chain produced an answer.

    Raised when the deployment has no API key, when the endpoint cannot be
    reached, or when every model in the fallback chain failed.  The
    message names every attempt, so a failed run says why it failed
    instead of looking like a task that produced no result.
    """


__all__ = [
    "VQubitError",
    "UnsupportedOperation",
    "ResourceLimitExceeded",
    "RepresentationMismatch",
    "FusionError",
    "SandboxViolation",
    "SkillValidationError",
    "RegistryError",
    "StorageError",
    "InformationLossError",
    "VerificationError",
    "LanguageError",
    "QuotaExceeded",
    "AuditError",
    "ModelUnavailable",
]
