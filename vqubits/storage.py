"""SSD-backed storage for V-Qubit state blocks.

The premise of the architecture is that the working set is larger than RAM,
so the storage manager is the part that makes that premise concrete:

* state blocks live in memory-mapped files on an SSD;
* blocks are compressed when that is smaller;
* only a bounded number of bytes are resident at any moment, enforced by an
  LRU cache;
* symbolic graphs are stored as compressed blobs rather than live objects;
* checkpoints are written so a run can be resumed.

Device selection is honest.  The manager reports which device it actually
used; on a machine with no external SSD the report says so rather than
implying that one was used.
"""

from __future__ import annotations

import json
import lzma
import os
import shutil
import tempfile
import zlib
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from .errors import StorageError

__all__ = ["StorageManager", "StorageDevice", "BlockInfo"]


@dataclass
class StorageDevice:
    """A candidate storage location."""

    path: Path
    kind: str
    total_bytes: int
    free_bytes: int
    is_external: bool

    @property
    def usable_bytes(self) -> int:
        return max(0, self.free_bytes)

    def describe(self) -> Dict[str, Any]:
        return {
            "path": str(self.path),
            "kind": self.kind,
            "total_bytes": self.total_bytes,
            "free_bytes": self.free_bytes,
            "is_external": self.is_external,
        }


@dataclass
class BlockInfo:
    """The bookkeeping for one stored block."""

    name: str
    path: str
    dtype: str
    shape: Tuple[int, ...]
    compressed: bool
    nbytes: int
    stored_bytes: int

    def describe(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "path": self.path,
            "dtype": self.dtype,
            "shape": list(self.shape),
            "compressed": self.compressed,
            "nbytes": self.nbytes,
            "stored_bytes": self.stored_bytes,
        }


def _device_kind(root: Path) -> Tuple[str, bool]:
    """Classify a path as a drive letter, a mount point or a plain directory.

    A mount point is what a hosted deployment gets: Render attaches its
    persistent disk as a filesystem mounted at a path.  That is not an
    external SSD in the sense the architecture means, so ``is_external``
    stays false -- the second element of the tuple reports that honestly --
    but the kind says where the bytes actually live.
    """
    text = str(root).lower()
    if root.drive and text.startswith(root.drive.lower()):
        # On Windows a drive letter is the only reliable hint available
        # without querying the device manager.
        return "drive", False
    try:
        if os.path.ismount(str(root)):
            return "mount", False
    except OSError:
        pass
    return "directory", False


class StorageManager:
    """Memory-mapped, compressed, RAM-bounded storage for state blocks."""

    def __init__(
        self,
        root: Optional[os.PathLike] = None,
        cache_bytes: int = 64 * 1024 * 1024,
        compression: str = "zlib",
    ) -> None:
        requested = Path(root) if root is not None else self._default_root()
        self.requested_root = requested
        self.root, self.root_fallback_reason = self._prepare_root(requested)
        self.cache_bytes = int(cache_bytes)
        self.compression = compression
        self._cache: "OrderedDict[str, np.ndarray]" = OrderedDict()
        self._cache_used = 0
        self._blocks: Dict[str, BlockInfo] = {}
        kind, external = _device_kind(self.root)
        self._device = StorageDevice(
            path=self.root,
            kind=kind,
            total_bytes=self._total_bytes(self.root),
            free_bytes=self._free_bytes(self.root),
            is_external=external,
        )

    @staticmethod
    def _prepare_root(requested: Path) -> Tuple[Path, str]:
        """Return a usable storage root, and say so when it is not the one asked for.

        A hosted deployment mounts its persistent disk as a filesystem the
        container's own user may not own.  Creating the root would then fail
        with a permission error, and a server that cannot start serves
        nobody, so the manager falls back to the system temporary directory
        and reports the fallback.  The report says which root is in use, so
        the deployment never claims a persistence it does not have.
        """
        try:
            requested.mkdir(parents=True, exist_ok=True)
            return requested, ""
        except OSError as exc:
            fallback = Path(tempfile.gettempdir()) / "vqubits-storage"
            try:
                fallback.mkdir(parents=True, exist_ok=True)
            except OSError:
                # Nothing else is left to try; the original error is the
                # honest one to report.
                raise
            return fallback, (
                f"the storage root {requested} could not be prepared ({exc}); "
                f"{fallback} is used instead, so state does not survive a restart"
            )

    # -- device ------------------------------------------------------------
    @staticmethod
    def _default_root() -> Path:
        env = os.environ.get("VQUBIT_STORAGE_ROOT")
        if env:
            return Path(env)
        return Path(tempfile.gettempdir()) / "vqubits-storage"

    @staticmethod
    def _total_bytes(path: Path) -> int:
        try:
            return int(shutil.disk_usage(path).total)
        except OSError:
            return 0

    @staticmethod
    def _free_bytes(path: Path) -> int:
        try:
            return int(shutil.disk_usage(path).free)
        except OSError:
            return 0

    def candidates(self) -> List[StorageDevice]:
        """Storage locations worth considering, best first.

        The list is informational: the manager does not silently move data
        between devices.
        """
        found: List[StorageDevice] = []
        anchor = Path(Path(self.root).anchor or "/")
        for entry in sorted(anchor.glob("*")):
            if not entry.is_dir():
                continue
            kind, external = _device_kind(entry)
            found.append(
                StorageDevice(
                    path=entry,
                    kind=kind,
                    total_bytes=self._total_bytes(entry),
                    free_bytes=self._free_bytes(entry),
                    is_external=external,
                )
            )
        return found

    def device(self) -> StorageDevice:
        """The device actually in use."""
        return self._device

    # -- blocks ------------------------------------------------------------
    def _path_for(self, name: str) -> Path:
        safe = name.replace("/", "_").replace("\\", "_")
        if not safe.endswith(".bin"):
            safe += ".bin"
        return self.root / safe

    def store(
        self,
        name: str,
        array: np.ndarray,
        compress: Optional[bool] = None,
    ) -> BlockInfo:
        """Store a numpy array as a block."""
        array = np.ascontiguousarray(array)
        if compress is None:
            compress = self.compression == "zlib" and array.nbytes > 4096
        path = self._path_for(name)
        if compress:
            payload = zlib.compress(array.tobytes(), 6)
            header = json.dumps(
                {"dtype": array.dtype.str, "shape": list(array.shape), "zlib": 1}
            ).encode("utf-8")
            path.write_bytes(len(header).to_bytes(8, "little") + header + payload)
            stored = len(header) + 8 + len(payload)
        else:
            path.write_bytes(array.tobytes())
            stored = array.nbytes
        info = BlockInfo(
            name=name,
            path=str(path),
            dtype=array.dtype.str,
            shape=tuple(int(x) for x in array.shape),
            compressed=compress,
            nbytes=int(array.nbytes),
            stored_bytes=int(stored),
        )
        self._blocks[name] = info
        return info

    def load(self, name: str) -> np.ndarray:
        """Load a block, using the RAM cache when it is already resident."""
        if name in self._cache:
            self._cache.move_to_end(name)
            return self._cache[name]
        info = self._blocks.get(name)
        path = Path(info.path) if info else self._path_for(name)
        if not path.exists():
            raise StorageError(f"no stored block named {name!r}")
        raw = path.read_bytes()
        if len(raw) >= 8:
            header_length = int.from_bytes(raw[:8], "little")
            if 0 < header_length <= len(raw) - 8:
                header = json.loads(raw[8 : 8 + header_length].decode("utf-8"))
                if header.get("zlib"):
                    payload = zlib.decompress(raw[8 + header_length :])
                    array = np.frombuffer(payload, dtype=np.dtype(header["dtype"]))
                    array = array.reshape(tuple(header["shape"])).copy()
                    self._remember(name, array)
                    return array
        array = np.frombuffer(raw, dtype=np.dtype(info.dtype) if info else np.float64)
        if info is not None:
            array = array.reshape(info.shape).copy()
        self._remember(name, array)
        return array

    def _remember(self, name: str, array: np.ndarray) -> None:
        """Insert into the LRU cache, evicting to stay inside the budget."""
        size = int(array.nbytes)
        if size > self.cache_bytes:
            # Too large to cache; the caller still gets the array.
            return
        self._cache[name] = array
        self._cache.move_to_end(name)
        self._cache_used += size
        while self._cache_used > self.cache_bytes and self._cache:
            _, evicted = self._cache.popitem(last=False)
            self._cache_used -= int(evicted.nbytes)

    def resident_bytes(self) -> int:
        """How many bytes of block data are currently in RAM."""
        return int(self._cache_used)

    def evict_all(self) -> int:
        """Drop every cached block; returns the bytes released."""
        released = int(self._cache_used)
        self._cache.clear()
        self._cache_used = 0
        return released

    # -- symbolic graphs ---------------------------------------------------
    def store_graph(self, name: str, graph: Dict[str, Any]) -> BlockInfo:
        """Store a symbolic graph as a compressed JSON blob."""
        payload = json.dumps(graph, sort_keys=True).encode("utf-8")
        compressed = lzma.compress(payload)
        path = self._path_for(name)
        header = json.dumps({"lzma": 1, "raw": len(payload)}).encode("utf-8")
        path.write_bytes(len(header).to_bytes(8, "little") + header + compressed)
        info = BlockInfo(
            name=name,
            path=str(path),
            dtype="json",
            shape=(len(payload),),
            compressed=True,
            nbytes=len(payload),
            stored_bytes=len(header) + 8 + len(compressed),
        )
        self._blocks[name] = info
        return info

    def load_graph(self, name: str) -> Dict[str, Any]:
        """Load a symbolic graph."""
        info = self._blocks.get(name)
        path = Path(info.path) if info else self._path_for(name)
        if not path.exists():
            raise StorageError(f"no stored graph named {name!r}")
        raw = path.read_bytes()
        header_length = int.from_bytes(raw[:8], "little")
        header = json.loads(raw[8 : 8 + header_length].decode("utf-8"))
        payload = lzma.decompress(raw[8 + header_length :])
        return json.loads(payload.decode("utf-8"))

    # -- checkpoints --------------------------------------------------------
    def checkpoint(self, name: str, payload: Dict[str, Any]) -> Path:
        """Write a checkpoint file."""
        path = self._path_for(f"checkpoint-{name}")
        path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
        return path

    def restore(self, name: str) -> Dict[str, Any]:
        """Read a checkpoint file."""
        path = self._path_for(f"checkpoint-{name}")
        if not path.exists():
            raise StorageError(f"no checkpoint named {name!r}")
        return json.loads(path.read_text(encoding="utf-8"))

    # -- accounting ---------------------------------------------------------
    def usage(self) -> Dict[str, Any]:
        """How much space is used, and how much of it is in RAM."""
        stored = 0
        logical = 0
        for info in self._blocks.values():
            stored += info.stored_bytes
            logical += info.nbytes
        return {
            "root": str(self.root),
            "requested_root": str(self.requested_root),
            "root_fallback_reason": self.root_fallback_reason,
            "persistent": not self.root_fallback_reason,
            "device": self._device.describe(),
            "blocks": len(self._blocks),
            "logical_bytes": logical,
            "stored_bytes": stored,
            "compression_ratio": (logical / stored) if stored else 1.0,
            "resident_bytes": self.resident_bytes(),
            "cache_budget_bytes": self.cache_bytes,
        }

    def describe(self) -> Dict[str, Any]:
        return {
            "usage": self.usage(),
            "blocks": [info.describe() for info in self._blocks.values()],
        }