"""A real data set as the source of a background job (Back-projection with region full)."""

import dataclasses
import json
import os
from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

import sar_sim.routers.processing as processing_module
from bodies import nest
from sar_sim.background.manager import JobManager
from sar_sim.background.store import NodeStore
from sar_sim.background.worker import run_job
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.machine import compute_limits, read_machine
from sar_sim.datasets import store as dataset_store
from sar_sim.datasets.format import DatasetMeta, write_dataset
from sar_sim.main import app
from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.schemas.processing import JobOut, ProcessingRequest
from sar_sim.stages.raw_data import raw_data_source
from scenes import ANTENNA, BROADSIDE, CENTRE, CHIRP

client = TestClient(app)

ANTENNA_8M = replace(ANTENNA, antenna_length=8.0)
CHIRP_2US = replace(CHIRP, pulse_duration=2e-6, chirp_rate=50e12)
SCENARIO = {
    "altitude": BROADSIDE.altitude,
    "look_angle": BROADSIDE.look_angle,
    "squint": 0.0,
    "velocity": BROADSIDE.velocity,
    "carrier_frequency": ANTENNA.carrier_frequency,
    "antenna_length": 8.0,
    "antenna_height": ANTENNA.antenna_height,
    "prf": BROADSIDE.prf,
    "pulse_duration": 2e-6,
    "chirp_rate": 50e12,
    "sampling_rate": CHIRP.sampling_rate,
    "beam_pattern": "sinc2",
    "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
}
BP = [
    {"id": "raw", "block": "real_data", "dataset": "demo"},
    {"id": "rc", "block": "range_correlation", "input": "raw", "window": "rectangular"},
    {
        "id": "bp",
        "block": "backprojection",
        "input": "rc",
        "window": "rectangular",
        "region": "full",
    },
]


@pytest.fixture
def store(disk_tmp, monkeypatch):
    """A disk store and the demo data set; the graph is a background job (full back-projection)."""
    monkeypatch.setenv("SAR_SIM_DATASETS_DIR", str(disk_tmp / "datasets"))
    (disk_tmp / "datasets").mkdir()
    dataset_store.clear_cache()
    sim = raw_data_source(platform=BROADSIDE, antenna=ANTENNA_8M, chirp=CHIRP_2US, targets=CENTRE)
    meta = DatasetMeta(
        id="demo",
        title="Demo",
        sensor="simulated",
        source="raw_data_source",
        license="test only",
        converter="api/tests/routers/test_processing_real_data_background.py",
        shape=sim.data.shape,
        sha256="",
        prf=BROADSIDE.prf,
        sampling_rate=CHIRP_2US.sampling_rate,
        wavelength=wavelength(ANTENNA_8M.carrier_frequency),
        pulse_duration=CHIRP_2US.pulse_duration,
        chirp_bandwidth=abs(CHIRP_2US.chirp_rate) * CHIRP_2US.pulse_duration,
        chirp_sign=1,
        near_range=SPEED_OF_LIGHT * sim.range.first_index / (2 * CHIRP_2US.sampling_rate),
        near_range_ref="pulse_centre",
        doppler_centroid=0.0,
        effective_velocity=BROADSIDE.velocity,
        antenna_length=8.0,
        antenna_height=ANTENNA_8M.antenna_height,
        altitude=BROADSIDE.altitude,
    )
    write_dataset(disk_tmp / "datasets" / "demo.h5", sim.data, meta)
    node_store = NodeStore(disk_tmp / "store", None)
    jobs = JobManager(node_store)
    monkeypatch.setattr(processing_module, "NODE_STORE", node_store)
    monkeypatch.setattr(processing_module, "JOBS", jobs)
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()
    yield node_store, sim
    jobs.cancel()
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()
    dataset_store.clear_cache()


@pytest.mark.slow
def test_full_backprojection_job_stores_every_node(store):
    node_store, sim = store
    body = {"scenario": nest(SCENARIO), "nodes": BP}
    response = client.post("/processing/run", json=body)
    data = response.json()
    assert data["mode"] == "background"
    assert data["background_reason"] == "full_backprojection"
    assert data["dataset"] == "demo"
    assert data["targets"] == []
    assert {n["status"] for n in data["nodes"]} == {"pending"}

    request = ProcessingRequest.model_validate(body)
    status = node_store.root.parent / "status.json"
    limits = compute_limits(read_machine(), 0, 0, os.environ)
    run_job(
        request.model_dump_json(),
        str(node_store.root),
        str(status),
        "inline",
        json.dumps(dataclasses.asdict(limits)),
    )
    job = JobOut.model_validate_json(status.read_text())
    assert job.state == "done"
    assert job.nodes == {"raw": "done", "rc": "done", "bp": "done"}

    nodes = {n["id"]: n for n in client.post("/processing/run", json=body).json()["nodes"]}
    assert {n["status"] for n in nodes.values()} == {"done"}
    assert nodes["raw"]["view"]["num_rows"] == sim.data.shape[0]
    assert nodes["raw"]["view"]["num_cols"] == sim.data.shape[1]
    real = client.post("/processing/image", json={**body, "node": "raw", "component": "real"})
    assert real.status_code == 200
