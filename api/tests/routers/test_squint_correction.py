"""The Squinted RDA through the processing API: the scenes of the squint-correction analysis."""

import math

import pytest
from fastapi.testclient import TestClient

from bodies import nest
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_BLOCKS, RDA_SQUINT_BLOCKS

client = TestClient(app)

DEFAULT = {
    "altitude": 10e3,
    "look_angle": math.radians(70.5),
    "squint": math.radians(1.0),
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
OUTSIDE = "The expected position lies outside the image."


@pytest.fixture(autouse=True)
def clear_caches():
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


def _chain(blocks):
    nodes = [{"id": "raw", "block": "raw_data"}]
    previous = "raw"
    for name in blocks:
        nodes.append({"id": name, "block": name, "input": previous})
        previous = name
    nodes.append({"id": "pta", "block": "point_target_analysis_2d", "input": previous})
    return nodes


SQUINT_RDA = _chain(RDA_SQUINT_BLOCKS)
PLAIN_RDA = _chain(RDA_BLOCKS)


def _target(scenario, nodes=SQUINT_RDA):
    response = client.post("/processing/run", json={"scenario": nest(scenario), "nodes": nodes})
    assert response.status_code == 200
    by_id = {n["id"]: n for n in response.json()["nodes"]}
    assert {n["status"] for n in by_id.values()} == {"done"}, by_id
    return by_id["pta"]["analysis"]["targets"]


def _table(duration, rate, sampling, prf, squint_deg, look_deg):
    return {
        "altitude": 10e3,
        "look_angle": math.radians(look_deg),
        "squint": math.radians(squint_deg),
        "velocity": 150.0,
        "carrier_frequency": 5.3e9,
        "antenna_length": 3.32,
        "antenna_height": 0.3,
        "prf": prf,
        "pulse_duration": duration,
        "chirp_rate": rate,
        "sampling_rate": sampling,
        "beam_pattern": "sinc2",
        "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
    }


@pytest.mark.slow
def test_default_scene():
    (t,) = _target(DEFAULT)
    assert t["error"] is None
    assert abs(t["azimuth_error"]) < 0.02
    assert abs(t["range_error"]) < 0.03
    assert t["irw_azimuth"] == pytest.approx(0.646, abs=0.005)
    assert t["irw_range"] == pytest.approx(1.563, abs=0.005)
    assert t["pslr_azimuth"] == pytest.approx(-27.66, abs=0.1)
    assert t["pslr_range"] == pytest.approx(-20.90, abs=0.1)


@pytest.mark.slow
def test_four_targets():
    scenario = {
        **DEFAULT,
        "targets": [
            {"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0},
            {"along_track": 300.0, "cross_track": 0.0, "amplitude": 1.0},
            {"along_track": -300.0, "cross_track": 300.0, "amplitude": 1.0},
            {"along_track": 200.0, "cross_track": -300.0, "amplitude": 0.5},
        ],
    }
    targets = _target(scenario)
    assert len(targets) == 4
    for t in targets:
        assert t["error"] is None
        assert abs(t["azimuth_error"]) < 0.02
        assert abs(t["range_error"]) < 0.04


@pytest.mark.slow
def test_squint_3_degrees():
    scenario = {**DEFAULT, "squint": math.radians(3.0)}
    plain = client.post("/processing/run", json={"scenario": nest(scenario), "nodes": PLAIN_RDA})
    plain_pta = {n["id"]: n for n in plain.json()["nodes"]}["pta"]
    assert plain_pta["analysis"]["targets"][0]["error"] == OUTSIDE
    (t,) = _target(scenario)
    assert t["error"] is None
    assert abs(t["azimuth_error"]) < 0.02
    assert t["irw_azimuth"] == pytest.approx(0.647, abs=0.005)
    assert t["pslr_azimuth"] == pytest.approx(-27.67, abs=0.1)


def test_table6_3_5():
    (t,) = _target(_table(2.5e-6, 20e12, 60e6, 100.0, 3.5, 59.9))
    assert t["error"] is None
    assert t["irw_range"] == pytest.approx(3.141, abs=0.01)
    assert t["irw_azimuth"] == pytest.approx(2.148, abs=0.01)
    assert t["pslr_range"] == pytest.approx(-20.60, abs=0.1)
    assert t["pslr_azimuth"] == pytest.approx(-28.33, abs=0.15)
    assert abs(t["azimuth_error"]) < 0.05
    assert abs(t["range_error"]) < 0.1


def test_table6_21_9():
    (t,) = _target(_table(2.5e-6, 20e12, 60e6, 100.0, 21.9, 57.4))
    assert t["error"] is None
    assert t["irw_range"] == pytest.approx(3.141, abs=0.01)
    assert t["irw_azimuth"] == pytest.approx(2.311, abs=0.01)
    assert t["pslr_azimuth"] == pytest.approx(-28.24, abs=0.15)


def test_table5_22_8():
    (t,) = _target(_table(25e-6, 0.25e12, 7.5e6, 104.0, 22.8, 57.2))
    assert t["error"] is None
    assert t["irw_range"] == pytest.approx(25.08, abs=0.05)
    assert t["irw_azimuth"] == pytest.approx(2.331, abs=0.01)
    assert t["pslr_azimuth"] == pytest.approx(-28.52, abs=0.15)
    assert abs(t["azimuth_error"]) < 0.06
    assert abs(t["range_error"]) < 0.15


@pytest.mark.slow
def test_radarsat1():
    scenario = {
        "altitude": 798e3,
        "look_angle": math.radians(37.8),
        "squint": math.radians(-1.584),
        "velocity": 7062.0,
        "carrier_frequency": 5.3e9,
        "antenna_length": 15.0,
        "antenna_height": 1.5,
        "prf": 1256.98,
        "pulse_duration": 41.75e-6,
        "chirp_rate": 0.72135e12,
        "sampling_rate": 32.317e6,
        "beam_pattern": "sinc2",
        "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
    }
    (t,) = _target(scenario)
    assert t["error"] is None
    assert t["irw_range"] == pytest.approx(5.197, abs=0.02)
    assert t["irw_azimuth"] == pytest.approx(9.70, abs=0.05)
    assert t["pslr_azimuth"] == pytest.approx(-28.29, abs=0.15)
    assert abs(t["azimuth_error"]) < 0.2
    assert abs(t["range_error"]) < 0.1


@pytest.mark.slow
def test_two_corrections():
    nodes = [
        {"id": "raw", "block": "raw_data"},
        {"id": "rf", "block": "range_fft", "input": "raw"},
        {"id": "rc", "block": "range_compression", "input": "rf"},
        {"id": "sq1", "block": "squint_correction", "input": "rc"},
        {"id": "sq2", "block": "squint_correction", "input": "sq1"},
    ]
    response = client.post("/processing/run", json={"scenario": nest(DEFAULT), "nodes": nodes})
    assert response.status_code == 200
    by_id = {n["id"]: n for n in response.json()["nodes"]}
    assert by_id["sq1"]["status"] == "done"
    assert by_id["sq2"]["status"] == "error"
    assert "already corrected" in by_id["sq2"]["error"]
