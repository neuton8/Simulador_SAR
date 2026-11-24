"""The folder of data sets on the API machine: listing, validation cache and lookup."""

import os
from dataclasses import dataclass
from pathlib import Path

from sar_sim.datasets.format import DatasetError, DatasetMeta, read_meta

# Listing cache: module dict keyed by (path, st_mtime_ns, st_size); ``clear_cache()`` empties it.
_CACHE: dict[tuple[str, int, int], DatasetEntry] = {}


def clear_cache() -> None:
    """Forget every cached validation result."""
    _CACHE.clear()


def datasets_dir() -> Path:
    """SAR_SIM_DATASETS_DIR, else <repo root>/data/datasets (same depth as background.store)."""
    env = os.environ.get("SAR_SIM_DATASETS_DIR")
    return Path(env) if env else Path(__file__).resolve().parents[4] / "data" / "datasets"


@dataclass(frozen=True)
class DatasetEntry:
    """One ``*.h5`` file: exactly one of ``meta`` (valid) and ``reason`` (invalid) is set."""

    id: str
    path: Path
    meta: DatasetMeta | None
    reason: str | None


def list_datasets() -> list[DatasetEntry]:
    """Every *.h5 in datasets_dir(), sorted by id; invalid files carry the reason.

    Results are cached by (path, mtime_ns, size), so a file is hashed once until it changes.
    """
    root = datasets_dir()
    if not root.is_dir():
        return []
    entries = []
    for path in sorted(root.glob("*.h5")):
        stat = path.stat()
        key = (str(path), stat.st_mtime_ns, stat.st_size)
        entry = _CACHE.get(key)
        if entry is None:
            try:
                entry = DatasetEntry(path.stem, path, read_meta(path), None)
            except DatasetError as exc:
                entry = DatasetEntry(path.stem, path, None, str(exc))
            _CACHE[key] = entry
        entries.append(entry)
    return sorted(entries, key=lambda e: e.id)


def get_dataset(dataset_id: str) -> DatasetMeta:
    """Valid metadata of one data set.

    Raises ValueError("unknown dataset: <id>") or ValueError("invalid dataset <id>: <reason>").
    """
    for entry in list_datasets():
        if entry.id == dataset_id:
            if entry.meta is None:
                raise ValueError(f"invalid dataset {dataset_id}: {entry.reason}")
            return entry.meta
    raise ValueError(f"unknown dataset: {dataset_id}")
