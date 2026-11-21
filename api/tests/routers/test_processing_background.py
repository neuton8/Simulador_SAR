import dataclasses
import itertools
import json
import math
import os
import re
import time

import pytest
from fastapi.testclient import TestClient

import sar_sim.background.worker as worker_module
import sar_sim.routers.processing as processing_module
from bodies import nest
from sar_sim.background.limits import current_limits
from sar_sim.background.manager import JobManager
from sar_sim.background.store import NodeStore
from sar_sim.background.worker import run_job
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.core.machine import compute_limits, read_machine
from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_BLOCKS
from sar_sim.schemas.processing import JobOut, ProcessingRequest, graph_order

client = TestClient(app)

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
}  # 4591 x 1231 raw, 5 651 521 samples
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
TIMEOUT = 120.0


@pytest.fixture
def store(disk_tmp, monkeypatch):
    """Background mode on a disk store: the live cap is 1000 samples."""
    node_store = NodeStore(disk_tmp / "store", None)
    jobs = JobManager(node_store)
    monkeypatch.setattr(processing_module, "NODE_STORE", node_store)
    monkeypatch.setattr(processing_module, "JOBS", jobs)
    monkeypatch.setenv("SAR_SIM_LIVE_SAMPLES", "1000")
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()
    yield node_store
    jobs.cancel()  # never leave a worker behind
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


def _body(nodes, scenario=SCENARIO, **extra):
    return {"scenario": nest(scenario), "nodes": nodes, **extra}


def _run(nodes, scenario=SCENARIO):
    return client.post("/processing/run", json=_body(nodes, scenario))


def _by_id(response):
    return {n["id"]: n for n in response.json()["nodes"]}


def _image(node, nodes=CHAIN, **extra):
    return client.post("/processing/image", json=_body(nodes, node=node, **extra))


def _store_job(store, nodes, tmp_name="status.json"):
    """Run the job inline into ``store``."""
    request = ProcessingRequest.model_validate(_body(nodes))
    status = store.root.parent / tmp_name
    limits = compute_limits(read_machine(), 0, 0, os.environ)
    limits_json = json.dumps(dataclasses.asdict(limits))
    run_job(request.model_dump_json(), str(store.root), str(status), "inline", limits_json)
    return status


def _wait_for_job():
    deadline = time.monotonic() + TIMEOUT
    while time.monotonic() < deadline:
        job = client.get("/processing/jobs/current").json()
        if job["state"] != "running":
            return job
        time.sleep(0.2)
    raise AssertionError("The job did not finish in time.")


class TestLiveMode:
    @pytest.mark.slow
    def test_run_reports_the_limits(self):
        response = _run(CHAIN)
        data = response.json()
        assert data["mode"] == "live"
        assert data["raw_samples"] == 4591 * 1231
        assert data["live_limit"] == 2**24
        assert data["background_limit"] == 2**26
        assert re.fullmatch(r"[0-9a-f]{64}", data["request_key"])
        assert all(n["status"] == "done" for n in data["nodes"])

    def test_raw_data_grid_reports_the_background_limit(self):
        response = client.post("/stages/raw_data_grid", json=nest(SCENARIO))
        assert response.status_code == 200
        assert response.json()["sample_limit"] == 2**24
        assert response.json()["background_limit"] == 2**26

    def test_machine_reports_the_limits_and_the_resources(self):
        response = client.get("/processing/machine")
        assert response.status_code == 200
        data = response.json()
        assert data["live_samples"] == 2**24
        assert data["background_samples"] == 2**26
        assert data["job_threads"] == 2
        assert data["job_ram_bytes"] == 2**28
        for name in ("physical_cores", "total_ram", "available_ram", "disk_free", "store_bytes"):
            assert data[name] > 0, name

    def test_job_of_a_live_graph_is_refused(self):
        response = client.post("/processing/jobs", json=_body(CHAIN))
        assert response.status_code == 422
        assert "runs live" in response.json()["detail"]


class TestBackgroundMode:
    def test_nothing_stored_is_pending_and_nothing_is_computed(self, store):
        response = _run(CHAIN)
        assert response.json()["mode"] == "background"
        nodes = _by_id(response)
        assert {n["status"] for n in nodes.values()} == {"pending"}
        assert all(n["view"] is None for n in nodes.values())
        assert len(MATRIX_CACHE) == 0

    @pytest.mark.slow
    def test_stored_nodes_are_done(self, store):
        _store_job(store, CHAIN)
        nodes = _by_id(_run(CHAIN))
        assert {n["status"] for n in nodes.values()} == {"done"}
        assert nodes["raw"]["view"]["num_rows"] == 4591
        assert len(MATRIX_CACHE) == 0

    @pytest.mark.slow
    def test_stored_results_carry_timing(self, store, monkeypatch):
        clock = itertools.count(0, 0.5).__next__
        monkeypatch.setattr(worker_module, "perf_counter", lambda: float(clock()), raising=False)
        _store_job(store, CHAIN)
        nodes = _by_id(_run(CHAIN))
        for name, node in nodes.items():
            assert node["status"] == "done", name
            assert node.get("timing") is not None, f"{name} has no timing"
            assert node["timing"]["cached"] is True, name  # S4.5
            assert node["timing"]["compute_seconds"] == 0.5, name  # S4.5
            assert node["timing"]["measured_in"] == "job", name  # S4.5

        keys = graph_order(ProcessingRequest.model_validate(_body(CHAIN)))[1]
        (store.root / "nodes" / keys["rc"] / "timing.json").unlink()  # S4.6: an old store
        old = _by_id(_run(CHAIN))["rc"]
        assert old.get("timing") is not None, "rc has no timing"
        assert old["timing"]["cached"] is True
        assert old["timing"]["compute_seconds"] is None

    @pytest.mark.slow
    def test_stored_analysis_is_done(self, store):
        _store_job(store, RDA)
        nodes = _by_id(_run(RDA))
        assert nodes["pta"]["status"] == "done"
        assert len(nodes["pta"]["analysis"]["targets"]) == 1
        assert nodes["pta"]["view"] is None

    @pytest.mark.slow
    def test_edited_node_is_pending_with_its_descendants(self, store):
        _store_job(store, CHAIN)
        edited = [*CHAIN[:2], {**CHAIN[2], "kaiser_beta": 3.0}, CHAIN[3]]
        nodes = _by_id(_run(edited))
        assert [nodes[i]["status"] for i in ("raw", "rf", "rc", "ri")] == [
            "done",
            "done",
            "pending",
            "pending",
        ]

    @pytest.mark.slow
    def test_stored_images(self, store):
        _store_job(store, CHAIN)
        phase = _image("raw", component="phase")
        assert phase.status_code == 200
        assert phase.json()["limit"] == pytest.approx(math.pi)
        assert _image("raw", component="real").status_code == 200
        missing = _image("rf", component="real")
        assert missing.status_code == 422
        assert "no stored real image" in missing.json()["detail"]

    @pytest.mark.slow
    def test_zoom_and_magnitude_are_refused(self, store):
        _store_job(store, CHAIN)
        zoom = _image("raw", component="phase", rows=[0, 10])
        assert zoom.status_code == 422
        assert "Zoom" in zoom.json()["detail"]
        assert _image("raw", component="magnitude").status_code == 422

    def test_image_before_the_job_ran_is_refused(self, store):
        response = _image("raw", component="phase")
        assert response.status_code == 422
        assert "run the graph in the background first" in response.json()["detail"]

    @pytest.mark.slow
    def test_request_key_matches_the_job_and_follows_the_request(self, store):
        status = _store_job(store, CHAIN)
        stored = JobOut.model_validate_json(status.read_text())
        assert _run(CHAIN).json()["request_key"] == stored.request_key
        edited = [*CHAIN[:2], {**CHAIN[2], "kaiser_beta": 3.0}, CHAIN[3]]
        assert _run(edited).json()["request_key"] != stored.request_key


class TestOverTheBackgroundCap:
    @pytest.fixture(autouse=True)
    def small_cap(self, store, monkeypatch):
        monkeypatch.setenv("SAR_SIM_BACKGROUND_SAMPLES", "2000")

    def test_source_is_an_error_and_the_rest_blocked(self):
        nodes = _by_id(_run(CHAIN))
        assert nodes["raw"]["status"] == "error"
        assert "the limit is 2000" in nodes["raw"]["error"]
        assert [nodes[i]["status"] for i in ("rf", "rc", "ri")] == ["blocked"] * 3

    def test_job_is_refused(self):
        response = client.post("/processing/jobs", json=_body(CHAIN))
        assert response.status_code == 422
        assert "the limit is 2000" in response.json()["detail"]


class TestJobs:
    @pytest.mark.slow
    def test_end_to_end(self, store):
        started = client.post("/processing/jobs", json=_body(CHAIN))
        assert started.status_code == 200
        assert started.json()["state"] == "running"
        assert _wait_for_job()["state"] == "done"
        nodes = _by_id(_run(CHAIN))
        assert {n["status"] for n in nodes.values()} == {"done"}

    @pytest.mark.slow
    def test_store_info_and_clear(self, store):
        client.post("/processing/jobs", json=_body(CHAIN))
        _wait_for_job()
        processing_module.JOBS._process.join(30)
        info = client.get("/processing/store").json()
        assert info["num_nodes"] == 4
        assert info["max_bytes"] == current_limits(store).store_bytes
        assert info["total_bytes"] > 0
        assert info["path"] == str(store.root)
        cleared = client.post("/processing/store/clear")
        assert cleared.status_code == 200
        assert cleared.json()["num_nodes"] == 0

    def test_clear_while_running_is_refused(self, store):
        assert client.post("/processing/jobs", json=_body(RDA)).status_code == 200
        response = client.post("/processing/store/clear")
        assert response.status_code == 409
        assert client.post("/processing/jobs/current/cancel").json()["state"] == "cancelled"

    def test_second_job_while_running_is_refused(self, store):
        assert client.post("/processing/jobs", json=_body(RDA)).status_code == 200
        response = client.post("/processing/jobs", json=_body(RDA))
        assert response.status_code == 409
        assert "already running" in response.json()["detail"]
        client.post("/processing/jobs/current/cancel")

    def test_current_job_is_idle_on_a_fresh_manager(self, store):
        assert client.get("/processing/jobs/current").json()["state"] == "idle"
