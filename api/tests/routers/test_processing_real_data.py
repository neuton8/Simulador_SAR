"""S4.5, S5.1, S5.2: a real_data source in a processing request."""

from dataclasses import replace

import pytest
from fastapi.testclient import TestClient

from bodies import nest
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.datasets import store
from sar_sim.datasets.format import DatasetMeta, write_dataset
from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_BLOCKS
from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.stages.raw_data import raw_data_source
from scenes import ANTENNA, BROADSIDE, CENTRE, CHIRP

client = TestClient(app)

# The tiny scene of the back-projection tests (T = 2 us, L_a = 8 m, broadside).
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
SOURCE = {"id": "raw", "block": "real_data", "dataset": "demo"}
RDA = [
    SOURCE,
    *[
        {"id": name, "block": name, "input": "raw" if i == 0 else RDA_BLOCKS[i - 1]}
        for i, name in enumerate(RDA_BLOCKS)
    ],
]


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("SAR_SIM_DATASETS_DIR", str(tmp_path))
    store.clear_cache()
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()
    yield tmp_path
    store.clear_cache()
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


@pytest.fixture
def demo(folder):
    """The simulated raw data of the tiny scene, stored as data set ``demo``."""
    sim = raw_data_source(platform=BROADSIDE, antenna=ANTENNA_8M, chirp=CHIRP_2US, targets=CENTRE)
    meta = DatasetMeta(
        id="demo",
        title="Demo",
        sensor="simulated",
        source="raw_data_source",
        license="test only",
        converter="api/tests/routers/test_processing_real_data.py",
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
    write_dataset(folder / "demo.h5", sim.data, meta)
    return sim


def _run(nodes, scenario=SCENARIO):
    return client.post("/processing/run", json={"scenario": nest(scenario), "nodes": nodes})


def test_unknown_dataset_is_refused():
    """S4.5."""
    response = _run([{"id": "raw", "block": "real_data", "dataset": "nope"}])
    assert response.status_code == 422
    assert "unknown dataset: nope" in response.text


def test_invalid_dataset_is_refused(folder):
    (folder / "bad.h5").write_text("not hdf5")
    response = _run([{"id": "raw", "block": "real_data", "dataset": "bad"}])
    assert response.status_code == 422
    assert "invalid dataset bad: not an HDF5 file" in response.text


def test_point_target_analysis_is_refused(demo):
    """S5.1."""
    nodes = [*RDA, {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_ifft"}]
    response = _run(nodes)
    assert response.status_code == 422
    assert "point-target analysis needs simulated targets" in response.text


def test_backprojection_on_targets_is_refused(demo):
    """S5.2."""
    nodes = [
        SOURCE,
        {"id": "rc", "block": "range_correlation", "input": "raw"},
        {"id": "bp", "block": "backprojection", "input": "rc", "region": "targets"},
    ]
    response = _run(nodes)
    assert response.status_code == 422
    assert "region targets needs simulated targets" in response.text


def test_mismatched_prf_is_refused(demo):
    response = _run(RDA, {**SCENARIO, "prf": SCENARIO["prf"] * 1.01})
    assert response.status_code == 422
    assert "prf" in response.text


def test_plain_rda_runs_on_the_dataset(demo):
    response = _run(RDA)
    assert response.status_code == 200
    body = response.json()
    assert [n["status"] for n in body["nodes"]] == ["done"] * len(RDA)
    assert body["dataset"] == "demo"
    assert body["targets"] == []
    assert body["noise_power"] is None
    assert body["num_pulses"] == demo.data.shape[0]
    assert body["num_samples"] == demo.data.shape[1]
    assert body["first_sample"] == demo.range.first_index
    assert body["prf"] == BROADSIDE.prf
    assert body["sampling_rate"] == CHIRP_2US.sampling_rate
