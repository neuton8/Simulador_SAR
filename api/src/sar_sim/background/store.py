"""On-disk store of processing results, one folder per upstream hash, evicted by recency."""

import dataclasses
import json
import os
import shutil
from collections.abc import Collection, Mapping
from pathlib import Path
from typing import Any

import numpy as np

from sar_sim.core.blocks import AxisState, GroundGrid, ProcessingData

SCRATCH_DIR = "scratch"
MATRIX_FILE = "data.npy"
AXES_FILE = "axes.json"


def data_dir() -> Path:
    """Folder of the background results: ``SAR_SIM_DATA_DIR``, else ``tmp/data`` at the repo root.

    The default sits at the repository root, three folders above ``sar_sim``.
    """
    env = os.environ.get("SAR_SIM_DATA_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[4] / "tmp" / "data"


class NodeWriter:
    """A node being written into ``<root>/nodes/.tmp-<key>-<pid>``; ``commit`` renames it."""

    def __init__(self, folder: Path, final: Path) -> None:
        self.folder = folder
        self._final = final
        self._matrices: list[np.memmap] = []

    def open_matrix(self, shape: tuple[int, int], fortran_order: bool) -> np.memmap:
        """Create ``data.npy`` (complex64, zero-filled) as a writable memmap."""
        matrix = np.lib.format.open_memmap(
            self.folder / MATRIX_FILE,
            mode="w+",
            dtype=np.complex64,
            shape=shape,
            fortran_order=fortran_order,
        )
        self._matrices.append(matrix)
        return matrix

    def write_axes(self, data: ProcessingData) -> None:
        """Write ``axes.json``: both axes, the squint and noise flags, the SNR losses and the ground
        image frame."""
        axes = {
            "azimuth": dataclasses.asdict(data.azimuth),
            "range": dataclasses.asdict(data.range),
            "squint_corrected": data.squint_corrected,
            "thermal_noise": data.thermal_noise,
            "range_snr_loss": data.range_snr_loss,
            "azimuth_snr_loss": data.azimuth_snr_loss,
            "ground_grid": dataclasses.asdict(data.ground_grid) if data.ground_grid else None,
        }
        self.write_text(AXES_FILE, json.dumps(axes))

    def write_text(self, name: str, text: str) -> None:
        """Write a text file of the node."""
        (self.folder / name).write_text(text)

    def commit(self) -> None:
        """Flush the matrices and rename the folder to its final name (dropped when the node
        already exists)."""
        for matrix in self._matrices:
            matrix.flush()
        self._matrices.clear()
        if self._final.is_dir():
            shutil.rmtree(self.folder, ignore_errors=True)
        else:
            os.replace(self.folder, self._final)

    def abort(self) -> None:
        """Remove the temporary folder."""
        self._matrices.clear()
        shutil.rmtree(self.folder, ignore_errors=True)


class NodeStore:
    """Processing results on disk, one folder per upstream hash, evicted least recently used.

    Layout: ``<root>/nodes/<key>/`` holds ``data.npy`` (complex64) and ``axes.json`` for a
    matrix, plus text files such as ``view.json``. A folder appears atomically (written under
    ``<root>/nodes/.tmp-<key>-<pid>`` and renamed), so a folder that exists is complete.
    Reading a node sets its folder's mtime, the recency used by ``evict``. Nothing is created
    until the first write. ``<root>/scratch/`` holds the temporary corner-turned copies of a
    running job.

    ``max_bytes`` fixes the budget; None lets ``current_limits`` (``limits.py``) derive it from the
    machine. The store never computes its budget: ``evict`` is given one.
    """

    def __init__(self, root: Path, max_bytes: int | None) -> None:
        if max_bytes is not None and max_bytes < 1:
            raise ValueError(f"max_bytes must be >= 1, got {max_bytes}.")
        self.root = Path(root)
        self.max_bytes = max_bytes

    @property
    def scratch(self) -> Path:
        """Folder of the temporary corner-turned copies."""
        return self.root / SCRATCH_DIR

    def begin(self, key: str) -> NodeWriter:
        """Start writing node ``key`` into its temporary folder."""
        temp = self._nodes / f".tmp-{key}-{os.getpid()}"
        shutil.rmtree(temp, ignore_errors=True)
        temp.mkdir(parents=True)
        return NodeWriter(temp, self._nodes / key)

    def clean_temporary(self) -> None:
        """Delete ``nodes/.tmp-*`` folders and ``scratch/`` (left by a cancelled job)."""
        if self._nodes.is_dir():
            for path in self._nodes.glob(".tmp-*"):
                shutil.rmtree(path, ignore_errors=True)
        shutil.rmtree(self.scratch, ignore_errors=True)

    @property
    def _nodes(self) -> Path:
        return self.root / "nodes"

    def remove(self, key: str) -> None:
        """Delete node ``key``'s folder (no error when missing)."""
        shutil.rmtree(self._nodes / key, ignore_errors=True)

    def has(self, key: str) -> bool:
        """True when the node is stored."""
        return (self._nodes / key).is_dir()

    def save(
        self, key: str, files: Mapping[str, str], matrix: ProcessingData | None = None
    ) -> None:
        """Write a node; a key already stored is left as it is."""
        if (self._nodes / key).is_dir():
            return
        writer = self.begin(key)
        try:
            for name, text in files.items():
                writer.write_text(name, text)
            if matrix is not None:
                fortran = matrix.data.flags.f_contiguous and not matrix.data.flags.c_contiguous
                writer.open_matrix(matrix.data.shape, fortran)[...] = matrix.data
                writer.write_axes(matrix)
            writer.commit()
        except BaseException:
            writer.abort()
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
        return _processing_data(data, axes)

    def open_matrix(self, key: str) -> ProcessingData:
        """The node's matrix as a read-only memmap (C or Fortran order as stored); touches it."""
        folder = self._nodes / key
        try:
            data = np.load(folder / MATRIX_FILE, mmap_mode="r")
            axes = json.loads((folder / AXES_FILE).read_text())
            os.utime(folder)
        except FileNotFoundError:
            raise FileNotFoundError(f"Node {key!r} is not stored.") from None
        return _processing_data(data, axes)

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

    def evict(self, *, budget: int, keep: Collection[str] = ()) -> None:
        """Delete the least recently used nodes until ``total_bytes() <= budget``.

        A key in ``keep`` is never deleted. Callers pass ``current_limits(store).store_bytes``
        (``limits.py``), so the store never asks the machine for its budget.
        """
        total = self.total_bytes()
        if total <= budget or not self._nodes.is_dir():
            return
        folders = []
        for p in self._nodes.iterdir():
            if p.is_dir() and not p.name.startswith(".") and p.name not in keep:
                try:
                    folders.append((p.stat().st_mtime, p))
                except FileNotFoundError:
                    continue
        for _, folder in sorted(folders, key=lambda item: item[0]):
            if total <= budget:
                break
            total -= _folder_bytes(folder)
            shutil.rmtree(folder, ignore_errors=True)

    def clear(self) -> None:
        """Delete every node (and leftover temporary folders)."""
        shutil.rmtree(self._nodes, ignore_errors=True)


def _processing_data(data: np.ndarray, axes: Mapping[str, Any]) -> ProcessingData:
    """Matrix and the contents of its ``axes.json``.

    Keys missing from an ``axes.json`` written before the image SNR (B2) get their defaults.
    """
    return ProcessingData(
        data=data,
        azimuth=AxisState(**axes["azimuth"]),
        range=AxisState(**axes["range"]),
        squint_corrected=bool(axes["squint_corrected"]),
        thermal_noise=bool(axes.get("thermal_noise", False)),
        range_snr_loss=axes.get("range_snr_loss"),
        azimuth_snr_loss=axes.get("azimuth_snr_loss"),
        ground_grid=_ground_grid(axes.get("ground_grid")),
    )


def _ground_grid(raw: Mapping[str, Any] | None) -> GroundGrid | None:
    """The ground image frame of an ``axes.json`` (lists back to tuples); None when absent."""
    if raw is None:
        return None
    return GroundGrid(
        **{
            **raw,
            "origin": tuple(raw["origin"]),
            "mean_wavenumber": tuple(raw["mean_wavenumber"]),
            "window": tuple(raw["window"]),
        }
    )


def _folder_bytes(folder: Path) -> int:
    total = 0
    for path in folder.rglob("*"):
        try:
            if path.is_file():
                total += path.stat().st_size
        except FileNotFoundError:
            continue
    return total


NODE_STORE = NodeStore(data_dir(), None)
