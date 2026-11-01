"""On-disk store of processing results, one folder per upstream hash, evicted by recency."""

import dataclasses
import json
import os
import shutil
from collections.abc import Collection, Mapping
from pathlib import Path

import numpy as np

from sar_sim.core.blocks import AxisState, ProcessingData

STORE_MAX_BYTES = 50 * 2**30
MATRIX_FILE = "data.npy"
AXES_FILE = "axes.json"


def data_dir() -> Path:
    """Folder of the background results: ``SAR_SIM_DATA_DIR``, else ``tmp/data`` at the repo root.

    The default sits at the repository root, three folders above ``sar_sim``.
    """
    env = os.environ.get("SAR_SIM_DATA_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[4] / "tmp" / "data"


class NodeStore:
    """Processing results on disk, one folder per upstream hash, evicted least recently used.

    Layout: ``<root>/nodes/<key>/`` holds ``data.npy`` (complex64) and ``axes.json`` for a
    matrix, plus text files such as ``view.json``. A folder appears atomically (written under
    ``<root>/nodes/.tmp-<key>-<pid>`` and renamed), so a folder that exists is complete.
    Reading a node sets its folder's mtime, the recency used by ``evict``. Nothing is created
    until the first ``save``.
    """

    def __init__(self, root: Path, max_bytes: int) -> None:
        if max_bytes < 1:
            raise ValueError(f"max_bytes must be >= 1, got {max_bytes}.")
        self.root = Path(root)
        self.max_bytes = max_bytes

    @property
    def _nodes(self) -> Path:
        return self.root / "nodes"

    def has(self, key: str) -> bool:
        """True when the node is stored."""
        return (self._nodes / key).is_dir()

    def save(
        self, key: str, files: Mapping[str, str], matrix: ProcessingData | None = None
    ) -> None:
        """Write a node; a key already stored is left as it is."""
        final = self._nodes / key
        if final.is_dir():
            return
        temp = self._nodes / f".tmp-{key}-{os.getpid()}"
        shutil.rmtree(temp, ignore_errors=True)
        temp.mkdir(parents=True)
        try:
            for name, text in files.items():
                (temp / name).write_text(text)
            if matrix is not None:
                np.save(temp / MATRIX_FILE, matrix.data)
                axes = {
                    "azimuth": dataclasses.asdict(matrix.azimuth),
                    "range": dataclasses.asdict(matrix.range),
                    "squint_corrected": matrix.squint_corrected,
                }
                (temp / AXES_FILE).write_text(json.dumps(axes))
            if final.is_dir():
                shutil.rmtree(temp)
            else:
                os.replace(temp, final)
        except BaseException:
            shutil.rmtree(temp, ignore_errors=True)
            raise

    def load_matrix(self, key: str) -> ProcessingData:
        """Load a node's matrix into memory (raises FileNotFoundError)."""
        folder = self._nodes / key
        try:
            data = np.load(folder / MATRIX_FILE)
            axes = json.loads((folder / AXES_FILE).read_text())
            os.utime(folder)
        except FileNotFoundError:
            raise FileNotFoundError(f"Node {key!r} is not stored.") from None
        return ProcessingData(
            data=data,
            azimuth=AxisState(**axes["azimuth"]),
            range=AxisState(**axes["range"]),
            squint_corrected=bool(axes["squint_corrected"]),
        )

    def read_text(self, key: str, name: str) -> str | None:
        """Text of one file of a node, or None when the node or the file is missing."""
        folder = self._nodes / key
        try:
            text = (folder / name).read_text()
            os.utime(folder)
        except FileNotFoundError:
            return None
        return text

    def total_bytes(self) -> int:
        """Sum of the file sizes under ``nodes/`` (0 when missing)."""
        total = 0
        for path in self._nodes.rglob("*"):
            try:
                if path.is_file():
                    total += path.stat().st_size
            except FileNotFoundError:
                continue
        return total

    def num_nodes(self) -> int:
        """Complete node folders (names not starting with ".")."""
        if not self._nodes.is_dir():
            return 0
        return sum(1 for p in self._nodes.iterdir() if p.is_dir() and not p.name.startswith("."))

    def evict(self, keep: Collection[str] = ()) -> None:
        """Delete the least recently used nodes until ``total_bytes() <= max_bytes``.

        A key in ``keep`` is never deleted.
        """
        total = self.total_bytes()
        if total <= self.max_bytes or not self._nodes.is_dir():
            return
        folders = []
        for p in self._nodes.iterdir():
            if p.is_dir() and not p.name.startswith(".") and p.name not in keep:
                try:
                    folders.append((p.stat().st_mtime, p))
                except FileNotFoundError:
                    continue
        for _, folder in sorted(folders, key=lambda item: item[0]):
            if total <= self.max_bytes:
                break
            total -= _folder_bytes(folder)
            shutil.rmtree(folder, ignore_errors=True)

    def clear(self) -> None:
        """Delete every node (and leftover temporary folders)."""
        shutil.rmtree(self._nodes, ignore_errors=True)


def _folder_bytes(folder: Path) -> int:
    total = 0
    for path in folder.rglob("*"):
        try:
            if path.is_file():
                total += path.stat().st_size
        except FileNotFoundError:
            continue
    return total


NODE_STORE = NodeStore(data_dir(), STORE_MAX_BYTES)
