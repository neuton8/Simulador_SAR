import os
from pathlib import Path

import numpy as np
import pytest

from sar_sim.background.store import NodeStore, data_dir
from sar_sim.core.blocks import AxisState, ProcessingData

MIB = 2**20


def _matrix(rows=4, cols=6, squint_corrected=False) -> ProcessingData:
    rng = np.random.default_rng(1)
    data = (rng.standard_normal((rows, cols)) + 1j * rng.standard_normal((rows, cols))).astype(
        np.complex64
    )
    return ProcessingData(
        data=data,
        azimuth=AxisState("frequency", 600.0, -3551, rows, rows, center_bin=3),
        range=AxisState("time", 120e6, 23382, cols, cols),
        squint_corrected=squint_corrected,
    )


@pytest.fixture
def store(tmp_path):
    return NodeStore(tmp_path / "data", 2**30)


def _blob(store, key, size=MIB, mtime=None):
    """Save a node of about ``size`` bytes and optionally set its recency."""
    store.save(key, {"blob.txt": "x" * size})
    if mtime is not None:
        os.utime(store.root / "nodes" / key, (mtime, mtime))


class TestSaveAndLoad:
    def test_round_trip(self, store):
        matrix = _matrix(squint_corrected=True)
        store.save("k", {"view.json": '{"a": 1}'}, matrix)
        loaded = store.load_matrix("k")
        assert np.array_equal(loaded.data, matrix.data)
        assert loaded.data.dtype == np.complex64
        assert loaded.azimuth == matrix.azimuth
        assert loaded.range == matrix.range
        assert loaded.squint_corrected is True
        assert store.has("k")
        assert store.read_text("k", "view.json") == '{"a": 1}'

    def test_missing_node_or_file(self, store):
        assert not store.has("nope")
        assert store.read_text("nope", "view.json") is None
        store.save("k", {"view.json": "{}"})
        assert store.read_text("k", "other.json") is None
        with pytest.raises(FileNotFoundError):
            store.load_matrix("nope")

    def test_nothing_is_created_before_the_first_save(self, store):
        assert not store.root.exists()
        assert store.total_bytes() == 0
        assert store.num_nodes() == 0

    def test_existing_key_keeps_the_first_content(self, store):
        store.save("k", {"view.json": "first"})
        store.save("k", {"view.json": "second"})
        assert store.read_text("k", "view.json") == "first"
        assert not [p for p in (store.root / "nodes").iterdir() if p.name.startswith(".tmp-")]

    def test_max_bytes_must_be_positive(self, tmp_path):
        with pytest.raises(ValueError, match="max_bytes"):
            NodeStore(tmp_path, 0)


class TestSizes:
    def test_total_bytes_sums_file_sizes(self, store):
        store.save("a", {"view.json": "x" * 100}, _matrix())
        store.save("b", {"view.json": "y" * 50})
        expected = sum(p.stat().st_size for p in (store.root / "nodes").rglob("*") if p.is_file())
        assert store.total_bytes() == expected > 150

    def test_num_nodes_counts_complete_folders_only(self, store):
        store.save("a", {"view.json": "{}"})
        store.save("b", {"view.json": "{}"})
        (store.root / "nodes" / ".tmp-c-1").mkdir()
        assert store.num_nodes() == 2


class TestEvict:
    def test_removes_the_least_recently_used(self, tmp_path):
        store = NodeStore(tmp_path, int(2.5 * MIB))
        for i, key in enumerate("abc"):
            _blob(store, key, mtime=1_000_000 + i)
        store.evict()
        assert [store.has(k) for k in "abc"] == [False, True, True]

    def test_keep_protects_a_key(self, tmp_path):
        store = NodeStore(tmp_path, int(2.5 * MIB))
        for i, key in enumerate("bac"):
            _blob(store, key, mtime=1_000_000 + i)  # b is the oldest
        store.evict(keep={"b"})
        assert [store.has(k) for k in "abc"] == [False, True, True]

    def test_reading_refreshes_recency(self, tmp_path):
        store = NodeStore(tmp_path, int(2.5 * MIB))
        for i, key in enumerate("abc"):
            _blob(store, key, mtime=1_000_000 + i)
        assert store.read_text("a", "blob.txt") is not None
        store.evict()
        assert [store.has(k) for k in "abc"] == [True, False, True]

    def test_nothing_to_do_under_budget(self, store):
        _blob(store, "a")
        store.evict()
        assert store.has("a")


class TestClear:
    def test_clear_empties_the_store(self, store):
        store.save("a", {"view.json": "{}"}, _matrix())
        (store.root / "nodes" / ".tmp-b-1").mkdir()
        store.clear()
        assert store.num_nodes() == 0
        assert store.total_bytes() == 0
        assert not store.has("a")


class TestDataDir:
    def test_environment_overrides(self, monkeypatch, tmp_path):
        monkeypatch.setenv("SAR_SIM_DATA_DIR", str(tmp_path))
        assert data_dir() == tmp_path

    def test_default_is_tmp_data_at_the_repository_root(self, monkeypatch):
        monkeypatch.delenv("SAR_SIM_DATA_DIR", raising=False)
        path = data_dir()
        assert path.parts[-2:] == ("tmp", "data")
        assert (path.parent.parent / "api").is_dir()
        assert isinstance(path, Path)
