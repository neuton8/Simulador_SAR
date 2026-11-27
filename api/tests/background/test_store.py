import json
import os
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from sar_sim.background.store import NodeStore, data_dir
from sar_sim.core.blocks import AxisState, GroundGrid, ProcessingData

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


class TestWriter:
    @pytest.mark.parametrize("fortran", [False, True])
    def test_round_trip_keeps_the_order(self, disk_tmp, fortran):
        store = NodeStore(disk_tmp, 2**30)
        matrix = _matrix(40, 30)
        writer = store.begin("k")
        out = writer.open_matrix(matrix.data.shape, fortran_order=fortran)
        assert out.flags.f_contiguous == fortran
        out[...] = matrix.data
        writer.write_axes(matrix)
        writer.write_text("view.json", "{}")
        assert not store.has("k")  # invisible until commit
        writer.commit()
        assert store.has("k")
        loaded = store.open_matrix("k")
        assert isinstance(loaded.data, np.memmap)
        assert not loaded.data.flags.writeable
        assert loaded.data.flags.f_contiguous == fortran
        assert loaded.data.flags.c_contiguous == (not fortran)
        np.testing.assert_array_equal(loaded.data, matrix.data)
        assert loaded.azimuth == matrix.azimuth
        assert loaded.range == matrix.range
        assert not [p for p in (store.root / "nodes").iterdir() if p.name.startswith(".tmp-")]

    def test_round_trip_keeps_the_noise_flag_and_losses(self, disk_tmp):
        store = NodeStore(disk_tmp, 2**30)
        matrix = replace(
            _matrix(), thermal_noise=True, range_snr_loss=-0.36, azimuth_snr_loss=-1.67
        )
        writer = store.begin("k")
        writer.open_matrix(matrix.data.shape, fortran_order=False)[...] = matrix.data
        writer.write_axes(matrix)
        writer.commit()
        for loaded in (store.open_matrix("k"), store.load_matrix("k")):
            assert loaded.thermal_noise is True
            assert loaded.range_snr_loss == -0.36
            assert loaded.azimuth_snr_loss == -1.67

    def test_axes_written_before_b2_load_with_defaults(self, disk_tmp):
        store = NodeStore(disk_tmp, 2**30)
        store.save("k", {}, _matrix())
        axes_file = disk_tmp / "nodes" / "k" / "axes.json"
        old = {key: json.loads(axes_file.read_text())[key] for key in ("azimuth", "range")}
        axes_file.write_text(json.dumps({**old, "squint_corrected": False}))
        for loaded in (store.open_matrix("k"), store.load_matrix("k")):
            assert loaded.thermal_noise is False
            assert loaded.range_snr_loss is None
            assert loaded.azimuth_snr_loss is None

    def test_ground_grid_round_trip(self, disk_tmp):
        """R-BG-89: the ground image frame survives the store."""
        store = NodeStore(disk_tmp, 2**30)
        grid = GroundGrid(
            origin=(0.0, 300.0, 1.5),
            angle=0.25,
            span=0.5,
            focus_height=1.5,
            depression=0.6,
            mean_wavenumber=(402.1, 12.5),
            curved=True,
            window=("kaiser", 2.5, 4, 30.0),
        )
        base = _matrix()
        matrix = replace(
            base,
            azimuth=AxisState("ground", 400.0, -3, 4, 4),
            range=AxisState("ground", 400.0, -3, 6, 6),
            ground_grid=grid,
        )
        writer = store.begin("k")
        writer.open_matrix(matrix.data.shape, fortran_order=False)[...] = matrix.data
        writer.write_axes(matrix)
        writer.commit()
        for loaded in (store.open_matrix("k"), store.load_matrix("k")):
            assert loaded.ground_grid == grid
            assert loaded.azimuth == matrix.azimuth

    def test_old_axes_json_reads_null_ground_grid(self, disk_tmp):
        """R-BG-89, S7.5: an axes.json without the key reads ground_grid as None."""
        store = NodeStore(disk_tmp, 2**30)
        store.save("k", {}, _matrix())
        axes_file = disk_tmp / "nodes" / "k" / "axes.json"
        old = {key: json.loads(axes_file.read_text())[key] for key in ("azimuth", "range")}
        axes_file.write_text(json.dumps({**old, "squint_corrected": False}))
        for loaded in (store.open_matrix("k"), store.load_matrix("k")):
            assert loaded.ground_grid is None

    def test_matrix_is_zero_filled(self, disk_tmp):
        writer = NodeStore(disk_tmp, 2**30).begin("k")
        assert not np.any(writer.open_matrix((5, 7), fortran_order=False))
        writer.abort()

    def test_abort_leaves_nothing(self, disk_tmp):
        store = NodeStore(disk_tmp, 2**30)
        writer = store.begin("k")
        writer.open_matrix((5, 7), fortran_order=False)
        writer.abort()
        assert not store.has("k")
        assert list((store.root / "nodes").iterdir()) == []

    def test_commit_of_an_existing_node_keeps_the_first(self, disk_tmp):
        store = NodeStore(disk_tmp, 2**30)
        store.save("k", {"view.json": "first"})
        writer = store.begin("k")
        writer.write_text("view.json", "second")
        writer.commit()
        assert store.read_text("k", "view.json") == "first"
        assert list((store.root / "nodes").iterdir()) == [store.root / "nodes" / "k"]

    def test_open_matrix_of_a_missing_node(self, disk_tmp):
        with pytest.raises(FileNotFoundError):
            NodeStore(disk_tmp, 2**30).open_matrix("nope")

    def test_clean_temporary_removes_temporary_folders_and_scratch(self, disk_tmp):
        store = NodeStore(disk_tmp, 2**30)
        store.save("keep", {"view.json": "{}"})
        store.begin("running")  # left behind, like a cancelled job
        (store.scratch).mkdir()
        (store.scratch / "turned.npy").write_text("x")
        store.clean_temporary()
        assert [p.name for p in (store.root / "nodes").iterdir()] == ["keep"]
        assert not store.scratch.exists()

    def test_clean_temporary_on_an_empty_store(self, disk_tmp):
        NodeStore(disk_tmp / "missing", 2**30).clean_temporary()

    def test_scratch_is_under_the_root(self, disk_tmp):
        assert NodeStore(disk_tmp, 2**30).scratch == disk_tmp / "scratch"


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
    def test_evict_uses_the_given_budget(self, tmp_path):
        store = NodeStore(tmp_path, 2**30)  # roomy, so only the argument can evict
        for i, key in enumerate("abc"):
            _blob(store, key, mtime=1_000_000 + i)
        store.evict(budget=int(2.5 * MIB))
        assert [store.has(k) for k in "abc"] == [False, True, True]

    def test_removes_the_least_recently_used(self, tmp_path):
        store = NodeStore(tmp_path, int(2.5 * MIB))
        for i, key in enumerate("abc"):
            _blob(store, key, mtime=1_000_000 + i)
        store.evict(budget=int(2.5 * MIB))
        assert [store.has(k) for k in "abc"] == [False, True, True]

    def test_keep_protects_a_key(self, tmp_path):
        store = NodeStore(tmp_path, int(2.5 * MIB))
        for i, key in enumerate("bac"):
            _blob(store, key, mtime=1_000_000 + i)  # b is the oldest
        store.evict(budget=int(2.5 * MIB), keep={"b"})
        assert [store.has(k) for k in "abc"] == [False, True, True]

    def test_reading_refreshes_recency(self, tmp_path):
        store = NodeStore(tmp_path, int(2.5 * MIB))
        for i, key in enumerate("abc"):
            _blob(store, key, mtime=1_000_000 + i)
        assert store.read_text("a", "blob.txt") is not None
        store.evict(budget=int(2.5 * MIB))
        assert [store.has(k) for k in "abc"] == [True, False, True]

    def test_nothing_to_do_under_budget(self, store):
        _blob(store, "a")
        store.evict(budget=2**30)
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
