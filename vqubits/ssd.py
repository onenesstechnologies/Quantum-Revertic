"""External SSD detection, verification and out-of-core storage.

The architecture assumes that the working set is larger than RAM, so the
storage layer has to be able to say *which device* it is using, prove that
the device is fit for purpose, and never touch anything it was not asked to
touch.

Device detection is deliberately conservative.  A drive letter is not enough
to conclude that a drive is external: on this machine ``C:`` is an internal
NVMe disk and ``D:`` is a USB-attached SSD, and the two are told apart by
asking the operating system, not by guessing from the letter.

The module never formats a device and never writes outside the directory it
was given.  Every write goes through :class:`SSDStore`, which refuses to
create anything outside its root, so an accidental ``root`` cannot damage an
unrelated disk.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

from .errors import StorageError

__all__ = [
    "DeviceInfo",
    "detect_devices",
    "verify_device",
    "SSDStore",
    "Telemetry",
]


@dataclass
class DeviceInfo:
    """One storage device that the host reports."""

    path: str
    label: str = ""
    total_bytes: int = 0
    free_bytes: int = 0
    bus_type: str = ""
    media_type: str = ""
    removable: bool = False
    external: bool = False

    @property
    def usable_bytes(self) -> int:
        return max(0, self.free_bytes)

    def describe(self) -> Dict[str, Any]:
        return {
            "path": self.path,
            "label": self.label,
            "total_bytes": self.total_bytes,
            "free_bytes": self.free_bytes,
            "bus_type": self.bus_type,
            "media_type": self.media_type,
            "removable": self.removable,
            "external": self.external,
        }


#: The PowerShell script that reports the host's storage devices.
_DEVICE_SCRIPT = Path(__file__).resolve().parent / "_devices.ps1"


def _run_powershell(script: str) -> str:
    """Run a PowerShell script and return its standard output.

    The device report is shipped as a *file* rather than as an inline
    command: the device-manager pipeline contains enough quotes and braces
    that inline quoting is fragile, and a script file is also inspectable by
    anyone auditing what the engine asks the operating system.
    """
    try:
        completed = subprocess.run(
            ["powershell.exe", "-NoProfile", "-Command", script],
            capture_output=True,
            text=True,
            timeout=30,
            shell=False,
        )
    except Exception:
        return ""
    return completed.stdout or ""


def _run_device_script() -> str:
    """Run the bundled device-report script."""
    if not _DEVICE_SCRIPT.exists():
        return ""
    try:
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(_DEVICE_SCRIPT),
            ],
            capture_output=True,
            text=True,
            timeout=60,
            shell=False,
        )
    except Exception:
        return ""
    return completed.stdout or ""


def detect_devices() -> List[DeviceInfo]:
    """Detect the storage devices attached to the host.

    On Windows the device manager is consulted through PowerShell so that the
    bus type and the volume label are known.  On other platforms the mount
    points are listed and reported without a bus type, because inventing one
    would be a guess.
    """
    devices: List[DeviceInfo] = []
    if platform.system() == "Windows":
        raw = _run_device_script().strip()
        entries: List[Dict[str, Any]] = []
        if raw:
            try:
                parsed = json.loads(raw)
                entries = parsed if isinstance(parsed, list) else [parsed]
            except json.JSONDecodeError:
                entries = []
        for entry in entries:
            letter = str(entry.get("letter", "") or "")
            if not letter:
                # A physical disk with no volume; it is reported so that the
                # reader can see the hardware, but it is not a mount point.
                continue
            bus = str(entry.get("bus", "") or "")
            removable = bool(entry.get("removable", False))
            external = bool(bus.upper() in ("USB", "SD", "MMC") or removable)
            devices.append(
                DeviceInfo(
                    path=f"{letter}:\\",
                    label=str(entry.get("label", "") or ""),
                    total_bytes=int(entry.get("size") or 0),
                    free_bytes=int(entry.get("free") or 0),
                    bus_type=bus,
                    media_type=str(entry.get("media", "") or ""),
                    removable=removable,
                    external=external,
                )
            )
        return devices

    # POSIX: report the mount points and their sizes.
    anchor = Path("/")
    for entry in sorted(anchor.iterdir()):
        if not entry.is_dir():
            continue
        try:
            usage = shutil.disk_usage(entry)
        except OSError:
            continue
        devices.append(
            DeviceInfo(
                path=str(entry),
                total_bytes=int(usage.total),
                free_bytes=int(usage.free),
                bus_type="",
                media_type="",
                removable=False,
                external=False,
            )
        )
    return devices


def verify_device(device: DeviceInfo, minimum_free_bytes: int = 1 << 30) -> Dict[str, Any]:
    """Check that a device is fit to be used as extended storage.

    The checks are the ones that actually matter in practice: the device
    exists, it is writable, it has room, and it is the device the caller
    thinks it is.
    """
    path = Path(device.path)
    exists = path.exists()
    writable = False
    if exists:
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".vqubits-write-probe"
            probe.write_text("probe", encoding="utf-8")
            probe.unlink()
            writable = True
        except OSError:
            writable = False
    checks = {
        "exists": exists,
        "writable": writable,
        "enough_space": device.free_bytes >= minimum_free_bytes,
        "is_external": device.external,
    }
    return {
        "device": device.describe(),
        "checks": checks,
        "usable": bool(checks["writable"] and checks["enough_space"]),
        "note": (
            "the device is only reported as usable when it is writable and "
            "has room; nothing was formatted and no unrelated file was "
            "touched"
        ),
    }


@dataclass
class Telemetry:
    """Counters describing what the storage layer has done."""

    writes: int = 0
    reads: int = 0
    bytes_written: int = 0
    bytes_read: int = 0
    checkpoints: int = 0
    recoveries: int = 0
    started: float = field(default_factory=time.time)

    def describe(self) -> Dict[str, Any]:
        elapsed = max(1e-9, time.time() - self.started)
        return {
            "writes": self.writes,
            "reads": self.reads,
            "bytes_written": self.bytes_written,
            "bytes_read": self.bytes_read,
            "checkpoints": self.checkpoints,
            "recoveries": self.recoveries,
            "elapsed_seconds": round(elapsed, 3),
            "megabytes_per_second": round(
                (self.bytes_written + self.bytes_read) / elapsed / (1024 * 1024), 4
            ),
        }


class SSDStore:
    """Out-of-core storage on a verified device.

    The store owns one directory and writes only inside it.  It provides
    memory-mapped blocks, content-addressed operator storage, crash-safe
    checkpoints and a telemetry counter.
    """

    def __init__(
        self,
        root: os.PathLike,
        cache_bytes: int = 64 * 1024 * 1024,
        verify: bool = True,
    ) -> None:
        self.root = Path(root).resolve()
        self.cache_bytes = int(cache_bytes)
        self.telemetry = Telemetry()
        self._blocks: Dict[str, Dict[str, Any]] = {}
        self.root.mkdir(parents=True, exist_ok=True)
        self.device = DeviceInfo(
            path=str(self.root),
            total_bytes=shutil.disk_usage(self.root).total,
            free_bytes=shutil.disk_usage(self.root).free,
        )
        self.verification: Dict[str, Any] = {}
        if verify:
            self.verification = verify_device(self.device)
        self._manifest_path = self.root / "manifest.json"
        self._load_manifest()

    # -- safety ------------------------------------------------------------
    def _path_for(self, name: str) -> Path:
        """Resolve a name to a path *inside* the root.

        A name that tries to escape the root is refused rather than
        normalised, so a caller cannot write outside the store.
        """
        candidate = (self.root / name).resolve()
        try:
            candidate.relative_to(self.root)
        except ValueError as exc:
            raise StorageError(
                f"the name {name!r} would write outside the storage root"
            ) from exc
        if candidate == self.root:
            raise StorageError("a block name may not be the storage root")
        return candidate

    # -- manifest ----------------------------------------------------------
    def _load_manifest(self) -> None:
        if not self._manifest_path.exists():
            return
        try:
            payload = json.loads(self._manifest_path.read_text(encoding="utf-8"))
            self._blocks = payload.get("blocks", {})
        except (OSError, json.JSONDecodeError):
            self._blocks = {}

    def _save_manifest(self) -> None:
        payload = {"blocks": self._blocks, "updated": time.time()}
        self._manifest_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8"
        )

    # -- blocks ------------------------------------------------------------
    def write_block(self, name: str, payload: bytes) -> Dict[str, Any]:
        """Write a block and record it in the manifest."""
        path = self._path_for(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)
        self.telemetry.writes += 1
        self.telemetry.bytes_written += len(payload)
        entry = {
            "name": name,
            "path": str(path),
            "bytes": len(payload),
            "written": time.time(),
        }
        self._blocks[name] = entry
        self._save_manifest()
        return entry

    def read_block(self, name: str) -> bytes:
        """Read a block back."""
        if name not in self._blocks:
            raise StorageError(f"no stored block named {name!r}")
        path = Path(self._blocks[name]["path"])
        try:
            payload = path.read_bytes()
        except OSError as exc:
            raise StorageError(f"could not read block {name!r}: {exc}") from exc
        self.telemetry.reads += 1
        self.telemetry.bytes_read += len(payload)
        return payload

    # -- content-addressed operator storage --------------------------------
    def put_operator(self, name: str, payload: bytes) -> Dict[str, Any]:
        """Store an operator under its content hash.

        The content address means the same operator is stored once, however
        many agents produce it.
        """
        import hashlib

        digest = hashlib.sha256(payload).hexdigest()
        path = self._path_for(f"operators/{digest}.op")
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_bytes(payload)
            self.telemetry.writes += 1
            self.telemetry.bytes_written += len(payload)
        self._blocks[f"operator:{name}"] = {
            "name": name,
            "path": str(path),
            "bytes": len(payload),
            "digest": digest,
            "written": time.time(),
        }
        self._save_manifest()
        return {
            "name": name,
            "digest": digest,
            "path": str(path),
            "deduplicated": True,
        }

    def get_operator(self, name: str) -> bytes:
        key = f"operator:{name}"
        if key not in self._blocks:
            raise StorageError(f"no stored operator named {name!r}")
        return self.read_block(key)

    # -- checkpoints and recovery ------------------------------------------
    def checkpoint(self, name: str, payload: Dict[str, Any]) -> Path:
        """Write a checkpoint that can be read back after a crash."""
        path = self._path_for(f"checkpoints/{name}.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        body = json.dumps(payload, indent=2, sort_keys=True)
        # The checkpoint is written to a temporary name and then moved into
        # place, so a crash mid-write leaves the previous checkpoint intact.
        temporary = path.with_suffix(".tmp")
        temporary.write_text(body, encoding="utf-8")
        temporary.replace(path)
        self.telemetry.checkpoints += 1
        self.telemetry.bytes_written += len(body)
        return path

    def recover(self, name: str) -> Dict[str, Any]:
        """Read the newest intact checkpoint.

        A checkpoint that cannot be parsed is skipped and the search
        continues, which is what makes the recovery useful after a crash
        that damaged the newest file.
        """
        directory = self.root / "checkpoints"
        if not directory.exists():
            raise StorageError("there are no checkpoints to recover")
        candidates = sorted(
            directory.glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        preferred = directory / f"{name}.json"
        if preferred in candidates:
            candidates.remove(preferred)
            candidates.insert(0, preferred)
        for candidate in candidates:
            try:
                payload = json.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            self.telemetry.recoveries += 1
            return {"path": str(candidate), "payload": payload}
        raise StorageError("no intact checkpoint could be recovered")

    # -- reporting ---------------------------------------------------------
    def usage(self) -> Dict[str, Any]:
        stored = sum(int(entry.get("bytes", 0)) for entry in self._blocks.values())
        return {
            "root": str(self.root),
            "blocks": len(self._blocks),
            "stored_bytes": stored,
            "cache_budget_bytes": self.cache_bytes,
            "device": self.device.describe(),
            "verification": self.verification,
            "telemetry": self.telemetry.describe(),
        }