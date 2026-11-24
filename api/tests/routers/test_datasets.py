"""S4: GET /datasets lists valid data sets with their metadata and invalid ones with the reason."""

import dataclasses

import h5py
import numpy as np
import pytest
from fastapi.testclient import TestClient

from sar_sim.datasets import store
from sar_sim.datasets.format import DatasetMeta, write_dataset
from sar_sim.main import app

client = TestClient(app)

C = 299792458.0
META = DatasetMeta(
    id="demo",
    title="Demo ERS-1 like",
    sensor="ERS-1",
    source="synthetic test samples",
    license="test only",
    converter="api/tests/routers/test_datasets.py",
    shape=(8, 16),
    sha256="",
    prf=1679.902,
    sampling_rate=18.962468e6,
    wavelength=0.056666,
    pulse_duration=37.12e-6,
    chirp_bandwidth=15.5083e6,
    chirp_sign=1,
    near_range=850931.0,
    near_range_ref="window_start",
    doppler_centroid=490.51826,
    effective_velocity=7120.7327,
    antenna_length=12.0,
    antenna_height=1.0,
    altitude=785e3,
)
SAMPLES = (np.arange(128).reshape(8, 16) * (1 + 1j)).astype(np.complex64)


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("SAR_SIM_DATASETS_DIR", str(tmp_path))
    store.clear_cache()
    yield tmp_path
    store.clear_cache()


def _tamper(path):
    with h5py.File(path, "r+") as f:
        f["samples"][0, 0] = 99 + 0j


def test_lists_valid_and_invalid_datasets(folder):
    write_dataset(folder / "demo.h5", SAMPLES, META)
    write_dataset(folder / "bad.h5", SAMPLES, dataclasses.replace(META, id="bad"))
    _tamper(folder / "bad.h5")
    response = client.get("/datasets")
    assert response.status_code == 200
    bad, demo = response.json()
    assert (bad["id"], bad["valid"], bad["reason"]) == ("bad", False, "sha256: mismatch")
    assert bad["scenario"] is None
    assert demo["id"] == "demo"
    assert demo["valid"] is True
    assert demo["reason"] is None
    assert demo["title"] == "Demo ERS-1 like"
    assert demo["sensor"] == "ERS-1"
    assert demo["shape"] == [8, 16]
    assert demo["prf"] == 1679.902
    assert demo["sampling_rate"] == 18.962468e6
    assert demo["near_range"] == 850931.0
    assert demo["near_range_ref"] == "window_start"
    assert demo["doppler_centroid"] == 490.51826


def test_scenario_is_the_datasets_acquisition(folder):
    write_dataset(folder / "demo.h5", SAMPLES, META)
    scenario = client.get("/datasets").json()[0]["scenario"]
    platform, antenna, chirp = scenario["platform"], scenario["antenna"], scenario["chirp"]
    assert platform["velocity"] == 7120.7327
    assert platform["prf"] == 1679.902
    assert platform["altitude"] == 785e3
    assert platform["squint"] == pytest.approx(1.9518e-3, rel=1e-4)
    assert 0 < platform["look_angle"] < np.pi / 2
    assert antenna["carrier_frequency"] == pytest.approx(C / 0.056666, rel=1e-12)
    assert antenna["antenna_length"] == 12.0
    assert antenna["antenna_height"] == 1.0
    assert chirp["pulse_duration"] == 37.12e-6
    assert chirp["chirp_rate"] == pytest.approx(15.5083e6 / 37.12e-6, rel=1e-12)
    assert chirp["sampling_rate"] == 18.962468e6


def test_down_chirp_has_a_negative_rate(folder):
    write_dataset(folder / "demo.h5", SAMPLES, dataclasses.replace(META, chirp_sign=-1))
    chirp = client.get("/datasets").json()[0]["scenario"]["chirp"]
    assert chirp["chirp_rate"] == pytest.approx(-15.5083e6 / 37.12e-6, rel=1e-12)


def test_dataset_without_altitude_gets_a_20_degree_look_angle(folder):
    write_dataset(folder / "demo.h5", SAMPLES, dataclasses.replace(META, altitude=None))
    platform = client.get("/datasets").json()[0]["scenario"]["platform"]
    assert platform["look_angle"] == pytest.approx(np.radians(20), rel=1e-12)
    assert platform["altitude"] > 0


def test_empty_folder_lists_nothing():
    assert client.get("/datasets").json() == []
