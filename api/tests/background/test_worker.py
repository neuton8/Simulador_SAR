import dataclasses
import errno
import itertools
import json
import os

import numpy as np
import pytest

import sar_sim.background.worker as worker_module
import sar_sim.core.blocks as blocks_module
from bodies import nest
from sar_sim.background.store import NodeStore
from sar_sim.background.worker import run_job
from sar_sim.core.blocks import get_block
from sar_sim.core.cache import LruCache
from sar_sim.core.graph import evaluate
from sar_sim.core.machine import compute_limits, read_machine
from sar_sim.pipelines.rda import RDA_BLOCKS, RDA_SQUINT_BLOCKS
from sar_sim.render.views import render_analysis
from sar_sim.schemas.processing import (
    JobOut,
    NodeView,
    PointTargetAnalysisOut,
    ProcessingRequest,
    graph_order,
    request_key,
)
from sar_sim.schemas.raw_data import scenario_groups
from sar_sim.stages.backprojection import backprojection
from sar_sim.stages.range_correlation import range_correlation
from sar_sim.stages.raw_data import raw_data_source

SCENARIO = {
    "altitude": 10e3,
    "look_angle": 1.230457,  # 70.5 deg
    "squint": 0.01745329,  # 1 deg
    "velocity": 250.0,
    "carrier_frequency": 9.4e9,
    "antenna_length": 1.0,
    "antenna_height": 0.24,
    "prf": 600.0,
    "pulse_duration": 10e-6,
    "chirp_rate": 10e12,
    "sampling_rate": 120e6,
    "beam_pattern": "sinc2",
    "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
}
TINY_SCENARIO = {
    **SCENARIO,
    "antenna_length": 8.0,
    "pulse_duration": 2e-6,
    "chirp_rate": 50e12,
    "squint": 0.0,
}  # 575 pulses x 246 samples
BACKPROJECTION = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rcorr", "block": "range_correlation", "input": "raw", "window": "rectangular"},
    {
        "id": "bp",
        "block": "backprojection",
        "input": "rcorr",
        "window": "rectangular",
        "region": "full",
    },
]
CHAIN = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rf", "block": "range_fft", "input": "raw"},
    {"id": "rc", "block": "range_compression", "input": "rf"},
    {"id": "ri", "block": "range_ifft", "input": "rc"},
]


def _rda(blocks):
    return [
        {"id": "raw", "block": "raw_data"},
        *[
            {"id": name, "block": name, "input": "raw" if i == 0 else blocks[i - 1]}
            for i, name in enumerate(blocks)
        ],
        {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_ifft"},
    ]


RDA = _rda(RDA_BLOCKS)
RDA_SQUINT = _rda(RDA_SQUINT_BLOCKS)


def _limits(**overrides):
    """Limits with a small job RAM (many chunks) and 3 threads."""
    env = {
        **os.environ,
        "SAR_SIM_JOB_RAM_BYTES": "8388608",
        "SAR_SIM_JOB_THREADS": "3",
        **overrides,
    }
    return compute_limits(read_machine(), 0, 0, env)


def _job(disk_tmp, nodes, store=None, limits=None, scenario=SCENARIO, fresh=False):
    """Run a job inline; returns its final status and the store."""
    request = ProcessingRequest.model_validate({"scenario": nest(scenario), "nodes": nodes})
    store = store or NodeStore(disk_tmp / "store", None)
    status_path = disk_tmp / "status.json"
    limits_json = json.dumps(dataclasses.asdict(limits or _limits()))
    run_job(
        request.model_dump_json(), str(store.root), str(status_path), "job1", limits_json, fresh
    )
    return JobOut.model_validate_json(status_path.read_text()), store


def _keys(nodes, scenario=SCENARIO):
    request = ProcessingRequest.model_validate({"scenario": nest(scenario), "nodes": nodes})
    return graph_order(request)[1]


def _live(nodes, scenario=SCENARIO):
    """Evaluate every node of the graph in memory, as the live mode does."""
    request = ProcessingRequest.model_validate({"scenario": nest(scenario), "nodes": nodes})
    order, keys = graph_order(request)
    by_id = {n.id: n for n in order}
    scenario = scenario_groups(request.scenario) | {
        "sample_limit": 2**24,
        "presum_input_limit": 2**27,
        "output_rows": None,
    }
    cache = LruCache(64, 2**33, lambda d: getattr(d, "nbytes", 0))
    return {n.id: evaluate(n.id, by_id, keys, scenario, cache) for n in order}


@pytest.mark.slow
class TestChain:
    def test_every_node_is_stored(self, disk_tmp):
        status, store = _job(disk_tmp, CHAIN)
        assert status.state == "done"
        assert status.id == "job1"
        assert status.nodes == {"raw": "done", "rf": "done", "rc": "done", "ri": "done"}
        assert status.errors == {}
        assert status.current_title is None
        assert status.progress is None
        assert status.started_at is not None
        assert status.finished_at is not None
        assert status.request_key == request_key(
            ProcessingRequest.model_validate({"scenario": nest(SCENARIO), "nodes": CHAIN})
        )
        assert store.num_nodes() == 4

    def test_views_are_saved(self, disk_tmp):
        _, store = _job(disk_tmp, CHAIN)
        keys = _keys(CHAIN)
        view = NodeView.model_validate_json(store.read_text(keys["raw"], "view.json"))
        assert (view.num_rows, view.num_cols) == (4591, 1231)
        assert store.read_text(keys["raw"], "phase.json") is not None
        assert store.read_text(keys["raw"], "real.json") is not None
        assert store.read_text(keys["rf"], "phase.json") is not None
        assert store.read_text(keys["rf"], "real.json") is None

    def test_rerun_saves_nothing(self, disk_tmp, monkeypatch):
        _, store = _job(disk_tmp, CHAIN)
        calls = []
        monkeypatch.setattr(NodeStore, "begin", lambda *args, **kwargs: calls.append(args))
        status, _ = _job(disk_tmp, CHAIN, store)
        assert calls == []
        assert status.state == "done"
        assert set(status.nodes.values()) == {"done"}

    def test_chunked_chain_equals_the_live_run(self, disk_tmp):
        _, store = _job(disk_tmp, CHAIN)
        keys = _keys(CHAIN)
        live = _live(CHAIN)
        for node in CHAIN:
            stored = store.open_matrix(keys[node["id"]])
            peak = float(np.abs(live[node["id"]].data).max())
            np.testing.assert_allclose(
                stored.data, live[node["id"]].data, rtol=1e-4, atol=1e-5 * peak
            )
            assert stored.azimuth == live[node["id"]].azimuth
            assert stored.range == live[node["id"]].range


@pytest.mark.slow
class TestRda:
    def test_stored_matrices_equal_the_live_run(self, disk_tmp):
        status, store = _job(disk_tmp, RDA)
        assert status.state == "done"
        assert set(status.nodes.values()) == {"done"}
        keys = _keys(RDA)
        live = _live(RDA)
        stored = store.open_matrix(keys["azimuth_ifft"])
        peak = float(np.abs(live["azimuth_ifft"].data).max())
        np.testing.assert_allclose(
            stored.data, live["azimuth_ifft"].data, rtol=1e-4, atol=1e-5 * peak
        )

        report = PointTargetAnalysisOut.model_validate_json(
            store.read_text(keys["pta"], "analysis.json")
        )
        expected = render_analysis(live["pta"])
        assert len(report.targets) == len(expected.targets) == 1
        errors = {}
        for name, value in report.targets[0].model_dump(exclude={"chip_png"}).items():
            reference = getattr(expected.targets[0], name)
            if isinstance(value, float):
                errors[name] = abs(value - reference) / max(abs(reference), 1e-12)
        # The matrices agree to a few float32 ulps of the peak, which moves the ISLR (a ratio of
        # tiny sidelobe energies) by about 1e-6 relative.
        assert errors
        assert max(errors.values()) < 1e-5, errors
        assert not (store.root / "nodes" / keys["pta"] / "data.npy").exists()

    def test_storage_order_follows_the_block_axis(self, disk_tmp):
        _, store = _job(disk_tmp, RDA)
        keys = _keys(RDA)
        for name in ("azimuth_fft", "azimuth_ifft"):
            flags = store.open_matrix(keys[name]).data.flags
            assert flags.f_contiguous and not flags.c_contiguous, name
        for name in ("raw", "range_fft", "range_compression", "range_ifft", "rcmc"):
            flags = store.open_matrix(keys[name]).data.flags
            assert flags.c_contiguous and not flags.f_contiguous, name
        assert not store.scratch.exists() or list(store.scratch.iterdir()) == []

    def test_squinted_rda_equals_the_live_run(self, disk_tmp):
        status, store = _job(disk_tmp, RDA_SQUINT)
        assert set(status.nodes.values()) == {"done"}
        keys = _keys(RDA_SQUINT)
        live = _live(RDA_SQUINT)
        for name in ("squint_correction", "azimuth_ifft"):
            stored = store.open_matrix(keys[name])
            peak = float(np.abs(live[name].data).max())
            np.testing.assert_allclose(stored.data, live[name].data, rtol=1e-4, atol=1e-5 * peak)
        assert store.open_matrix(keys["squint_correction"]).squint_corrected


@pytest.mark.slow
class TestProgress:
    def test_progress_is_reported_while_a_block_runs_and_cleared_after(self, disk_tmp, monkeypatch):
        seen = []
        original = worker_module._write_status

        def record(path, status):
            seen.append((status.current_title, status.progress))
            original(path, status)

        monkeypatch.setattr(worker_module, "PROGRESS_INTERVAL", 0)
        monkeypatch.setattr(worker_module, "_write_status", record)
        status, _ = _job(disk_tmp, CHAIN)
        fractions = [p for title, p in seen if title == "Range FFT" and p is not None]
        assert len(fractions) > 2
        assert fractions[-1] == 1.0
        assert fractions == sorted(fractions)
        assert status.progress is None


@pytest.mark.slow
class TestBackprojection:
    def test_backprojection_whole_input(self, disk_tmp, monkeypatch):
        seen = []
        original = worker_module._write_status

        def record(path, status):
            seen.append((status.current_title, status.progress))
            original(path, status)

        monkeypatch.setattr(worker_module, "PROGRESS_INTERVAL", 0)
        monkeypatch.setattr(worker_module, "_write_status", record)
        status, store = _job(disk_tmp, BACKPROJECTION, scenario=TINY_SCENARIO)
        assert status.state == "done"
        assert status.nodes == {"raw": "done", "rcorr": "done", "bp": "done"}

        request = ProcessingRequest.model_validate(
            {"scenario": nest(TINY_SCENARIO), "nodes": BACKPROJECTION}
        )
        groups = scenario_groups(request.scenario)
        compressed = range_correlation(
            raw_data_source(**groups), groups["chirp"], window="rectangular"
        )
        expected = backprojection(
            compressed,
            groups["platform"],
            groups["antenna"],
            groups["targets"],
            window="rectangular",
            region="full",
        )
        stored = store.open_matrix(_keys(BACKPROJECTION, TINY_SCENARIO)["bp"])
        peak = float(np.abs(expected.data).max())
        assert stored.data.shape == expected.data.shape
        assert np.abs(stored.data - expected.data).max() <= 1e-6 * peak
        assert stored.azimuth == expected.azimuth
        assert stored.range == expected.range

        fractions = [p for title, p in seen if title == "Back-projection" and p is not None]
        assert fractions
        assert fractions == sorted(fractions)
        assert fractions[-1] == 1.0


class TestFailures:
    def test_failing_block_blocks_its_descendants(self, disk_tmp, monkeypatch):
        def boom(*args, **kwargs):
            raise ValueError("boom")

        meta = get_block("range_fft")
        monkeypatch.setitem(
            blocks_module._BLOCKS, "range_fft", dataclasses.replace(meta, function=boom)
        )
        status, store = _job(disk_tmp, CHAIN)
        assert status.state == "done"
        assert status.nodes == {"raw": "done", "rf": "error", "rc": "blocked", "ri": "blocked"}
        assert status.errors == {"rf": "boom"}
        assert store.num_nodes() == 1
        assert [p.name for p in (store.root / "nodes").iterdir() if p.name.startswith(".")] == []

    def test_background_cap_stops_the_source(self, disk_tmp):
        limits = _limits(SAR_SIM_BACKGROUND_SAMPLES="1000")
        status, store = _job(disk_tmp, CHAIN, limits=limits)
        assert status.nodes == {"raw": "error", "rf": "blocked", "rc": "blocked", "ri": "blocked"}
        assert "the limit is 1000" in status.errors["raw"]
        assert store.num_nodes() == 0

    def test_presum_input_cap_stops_the_source(self, disk_tmp):
        nodes = [{"id": "raw", "block": "raw_data", "presum": 2}, *CHAIN[1:]]
        limits = _limits(SAR_SIM_PRESUM_INPUT_SAMPLES="1000")
        status, _ = _job(disk_tmp, nodes, limits=limits)
        assert status.nodes["raw"] == "error"
        assert "before presumming" in status.errors["raw"]
        assert "the limit is 1000" in status.errors["raw"]

    def test_unexpected_exception_ends_the_job(self, disk_tmp, monkeypatch):
        def crash(*args, **kwargs):
            raise RuntimeError("crash")

        meta = get_block("range_fft")
        monkeypatch.setitem(
            blocks_module._BLOCKS, "range_fft", dataclasses.replace(meta, function=crash)
        )
        status, _ = _job(disk_tmp, CHAIN)
        assert status.state == "error"
        assert status.error == "RuntimeError: crash"
        assert status.finished_at is not None

    def test_no_disk_space_fails_the_node(self, disk_tmp, monkeypatch):
        monkeypatch.setattr(worker_module, "disk_free", lambda path: 0)
        status, store = _job(disk_tmp, CHAIN)
        assert status.nodes == {"raw": "error", "rf": "blocked", "rc": "blocked", "ri": "blocked"}
        assert status.errors["raw"].startswith("Not enough disk space for Raw data: needs ")
        assert store.num_nodes() == 0

    def test_disk_full_while_writing_fails_the_node(self, disk_tmp, monkeypatch):
        def full(*args, **kwargs):
            raise OSError(errno.ENOSPC, "No space left on device")

        meta = get_block("range_fft")
        monkeypatch.setitem(
            blocks_module._BLOCKS, "range_fft", dataclasses.replace(meta, function=full)
        )
        status, store = _job(disk_tmp, CHAIN)
        assert status.state == "done"
        assert status.nodes["rf"] == "error"
        assert status.errors["rf"] == "Disk full while writing Range FFT."
        assert status.nodes["rc"] == "blocked"
        assert [p.name for p in (store.root / "nodes").iterdir() if p.name.startswith(".")] == []

    def test_other_os_errors_end_the_job(self, disk_tmp, monkeypatch):
        def denied(*args, **kwargs):
            raise PermissionError(errno.EACCES, "denied")

        meta = get_block("range_fft")
        monkeypatch.setitem(
            blocks_module._BLOCKS, "range_fft", dataclasses.replace(meta, function=denied)
        )
        status, _ = _job(disk_tmp, CHAIN)
        assert status.state == "error"
        assert status.error.startswith("PermissionError")


class TestGraphs:
    @pytest.mark.slow
    def test_fan_out_turns_the_parent_for_a_column_block(self, disk_tmp):
        nodes = [
            {"id": "raw", "block": "raw_data"},
            {"id": "rf", "block": "range_fft", "input": "raw"},
            {"id": "af", "block": "azimuth_fft", "input": "raw"},
        ]
        status, store = _job(disk_tmp, nodes)
        assert status.nodes == {"raw": "done", "rf": "done", "af": "done"}
        view = NodeView.model_validate_json(store.read_text(_keys(nodes)["af"], "view.json"))
        assert view.num_rows > 4591
        assert not store.scratch.exists() or list(store.scratch.iterdir()) == []


@pytest.mark.slow
class TestNoise:
    @pytest.mark.parametrize("presum", [1, 2])
    def test_chunked_noisy_raw_data_equals_the_live_run(self, disk_tmp, presum):
        scenario = {**SCENARIO, "radiometry": "radar_equation"}
        nodes = [
            {
                "id": "raw",
                "block": "raw_data",
                "presum": presum,
                "noise": "gaussian",
                "noise_seed": 1,
            }
        ]
        status, store = _job(disk_tmp, nodes, scenario=scenario)
        assert status.state == "done"
        stored = store.open_matrix(_keys(nodes, scenario)["raw"])
        live = _live(nodes, scenario)["raw"]
        peak = float(np.abs(live.data).max())
        np.testing.assert_allclose(stored.data, live.data, rtol=1e-5, atol=1e-6 * peak)


@pytest.fixture
def fake_clock(monkeypatch):
    """``perf_counter`` of the worker reads 0.0, 0.5, 1.0, ... so a timed call lasts 0.5 s."""
    clock = itertools.count(0, 0.5).__next__
    monkeypatch.setattr(worker_module, "perf_counter", lambda: float(clock()), raising=False)


def _timings(status):
    """The timing of every node of the status; fails when the worker wrote none."""
    assert set(status.timings) == set(status.nodes), status.timings
    return status.timings


@pytest.mark.slow
class TestTiming:
    @pytest.mark.parametrize("nodes", [RDA, BACKPROJECTION], ids=["rda", "backprojection"])
    def test_job_times_each_node(self, disk_tmp, fake_clock, nodes):
        status, store = _job(disk_tmp, nodes, scenario=TINY_SCENARIO)
        assert status.state == "done"
        assert all(isinstance(v, str) for v in status.nodes.values())  # S4.4
        assert set(status.nodes.values()) == {"done"}
        for node, timing in _timings(status).items():
            assert timing.compute_seconds == 0.5, node  # S4.1
            assert timing.cached is False, node  # S4.2
            assert timing.measured_in == "job", node  # S4.2
        keys = _keys(nodes, TINY_SCENARIO)
        for node in status.nodes:
            assert (store.root / "nodes" / keys[node] / "timing.json").is_file(), node

        again, _ = _job(disk_tmp, nodes, store, scenario=TINY_SCENARIO)  # S4.3
        for node, timing in _timings(again).items():
            assert timing.cached is True, node
            assert timing.compute_seconds == 0.5, node

    def test_fresh_job_recomputes(self, disk_tmp, fake_clock):
        unrelated = disk_tmp / "store" / "nodes" / "unrelated"
        unrelated.mkdir(parents=True)
        (unrelated / "note.txt").write_text("kept")
        _, store = _job(disk_tmp, CHAIN, scenario=TINY_SCENARIO)
        keys = _keys(CHAIN, TINY_SCENARIO)

        status, _ = _job(disk_tmp, CHAIN, store, scenario=TINY_SCENARIO, fresh=True)
        assert set(status.nodes.values()) == {"done"}
        timings = _timings(status)
        assert timings["raw"].cached is True  # S5.1
        assert (store.root / "nodes" / keys["raw"]).is_dir()  # S5.1
        for node in ("rf", "rc", "ri"):
            assert timings[node].cached is False, node  # S5.2
            assert timings[node].compute_seconds == 0.5, node
        assert (unrelated / "note.txt").read_text() == "kept"  # S5.3
