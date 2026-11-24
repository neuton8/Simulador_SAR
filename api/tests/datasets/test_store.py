import dataclasses

import h5py
import pytest

from sar_sim.datasets.format import write_dataset
from sar_sim.datasets.store import datasets_dir, get_dataset, list_datasets


def _fill(root, samples, meta):
    write_dataset(root / "demo.h5", samples, meta)
    write_dataset(root / "bad.h5", samples, dataclasses.replace(meta, id="bad"))
    with h5py.File(root / "bad.h5", "r+") as f:
        f["samples"][0, 0] = 99 + 0j


def test_list_datasets_marks_invalid_files(datasets_root, samples, ers_like_meta):
    _fill(datasets_root, samples, ers_like_meta)
    entries = list_datasets()
    assert [e.id for e in entries] == ["bad", "demo"]
    bad, demo = entries
    assert bad.meta is None
    assert bad.reason == "sha256: mismatch"
    assert demo.meta is not None
    assert demo.reason is None


def test_get_dataset_reasons(datasets_root, samples, ers_like_meta):
    _fill(datasets_root, samples, ers_like_meta)
    assert get_dataset("demo").id == "demo"
    with pytest.raises(ValueError, match="^unknown dataset: nope$"):
        get_dataset("nope")
    with pytest.raises(ValueError, match="^invalid dataset bad: sha256: mismatch$"):
        get_dataset("bad")


def test_datasets_dir_default(monkeypatch):
    monkeypatch.delenv("SAR_SIM_DATASETS_DIR", raising=False)
    assert datasets_dir().as_posix().endswith("data/datasets")


def test_datasets_dir_from_environment(datasets_root):
    assert datasets_dir() == datasets_root
