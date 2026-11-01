import dataclasses

import sar_sim.background.worker as worker_module
import sar_sim.core.blocks as blocks_module
from sar_sim.background.store import NodeStore
from sar_sim.background.worker import run_job
from sar_sim.core.blocks import get_block
from sar_sim.pipelines.rda import RDA_BLOCKS
from sar_sim.schemas.processing import (
    JobOut,
    NodeView,
    PointTargetAnalysisOut,
    ProcessingRequest,
    graph_order,
    request_key,
)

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
CHAIN = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rf", "block": "range_fft", "input": "raw"},
    {"id": "rc", "block": "range_compression", "input": "rf"},
    {"id": "ri", "block": "range_ifft", "input": "rc"},
]
RDA = [
    {"id": "raw", "block": "raw_data"},
    *[
        {"id": name, "block": name, "input": "raw" if i == 0 else RDA_BLOCKS[i - 1]}
        for i, name in enumerate(RDA_BLOCKS)
    ],
    {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_ifft"},
]


def _job(disk_tmp, nodes, store=None):
    """Run a job inline; returns its final status and the store."""
    request = ProcessingRequest.model_validate({"scenario": SCENARIO, "nodes": nodes})
    store = store or NodeStore(disk_tmp / "store", 2**30)
    status_path = disk_tmp / "status.json"
    run_job(request.model_dump_json(), str(store.root), store.max_bytes, str(status_path), "job1")
    return JobOut.model_validate_json(status_path.read_text()), store


def _keys(nodes):
    request = ProcessingRequest.model_validate({"scenario": SCENARIO, "nodes": nodes})
    return graph_order(request)[1]


class TestChain:
    def test_every_node_is_stored(self, disk_tmp):
        status, store = _job(disk_tmp, CHAIN)
        assert status.state == "done"
        assert status.id == "job1"
        assert status.nodes == {"raw": "done", "rf": "done", "rc": "done", "ri": "done"}
        assert status.errors == {}
        assert status.current_title is None
        assert status.started_at is not None
        assert status.finished_at is not None
        assert status.request_key == request_key(
            ProcessingRequest.model_validate({"scenario": SCENARIO, "nodes": CHAIN})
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
        monkeypatch.setattr(NodeStore, "save", lambda *args, **kwargs: calls.append(args))
        status, _ = _job(disk_tmp, CHAIN, store)
        assert calls == []
        assert status.state == "done"
        assert set(status.nodes.values()) == {"done"}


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

    def test_background_cap_stops_the_source(self, disk_tmp, monkeypatch):
        monkeypatch.setattr(worker_module, "BACKGROUND_SAMPLE_LIMIT", 1000)
        status, store = _job(disk_tmp, CHAIN)
        assert status.nodes == {"raw": "error", "rf": "blocked", "rc": "blocked", "ri": "blocked"}
        assert "the limit is 1000" in status.errors["raw"]
        assert store.num_nodes() == 0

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


class TestGraphs:
    def test_fan_out_loads_the_parent_from_disk(self, disk_tmp):
        nodes = [
            {"id": "raw", "block": "raw_data"},
            {"id": "rf", "block": "range_fft", "input": "raw"},
            {"id": "af", "block": "azimuth_fft", "input": "raw"},
        ]
        status, store = _job(disk_tmp, nodes)
        assert status.nodes == {"raw": "done", "rf": "done", "af": "done"}
        view = NodeView.model_validate_json(store.read_text(_keys(nodes)["af"], "view.json"))
        assert view.num_rows > 4591

    def test_rda_with_point_target_analysis(self, disk_tmp):
        status, store = _job(disk_tmp, RDA)
        assert status.state == "done"
        assert set(status.nodes.values()) == {"done"}
        key = _keys(RDA)["pta"]
        report = PointTargetAnalysisOut.model_validate_json(store.read_text(key, "analysis.json"))
        assert len(report.targets) == 1
        assert not (store.root / "nodes" / key / "data.npy").exists()
