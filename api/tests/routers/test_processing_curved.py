"""Tests of the processing and stage routes on circular and helical tracks (S3, S4, S5, S6).

Scenario CD ("circular drone") is in tests/scenes.py; the bodies below are its JSON.
"""

import dataclasses

import pytest
from fastapi.testclient import TestClient

from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_BLOCKS
from scenes import CD, SCENE

client = TestClient(app)

WARNING = (
    "Assumes a straight track; on a circular or helical trajectory the result shows the model "
    "mismatch."
)
PTA_ERROR = "A curved trajectory needs Back-projection with grid = ground."
RDA = [
    {"id": "raw", "block": "raw_data"},
    *[
        {"id": name, "block": name, "input": "raw" if i == 0 else RDA_BLOCKS[i - 1]}
        for i, name in enumerate(RDA_BLOCKS)
    ],
    {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_ifft"},
]


def _target(along_track=0.0, cross_track=0.0, height=0.0):
    return {
        "along_track": along_track,
        "cross_track": cross_track,
        "amplitude": 1.0,
        "rcs": 10.0,
        "height": height,
    }


def _scenario(scene, targets):
    """JSON scenario of ``scene`` (a dict of parameter objects, as in tests/scenes.py)."""
    body = {name: dataclasses.asdict(value) for name, value in scene.items()}
    return {**body, "targets": targets}


def _run(scenario, nodes):
    return client.post("/processing/run", json={"scenario": scenario, "nodes": nodes})


def _grid(scenario):
    return client.post("/stages/raw_data_grid", json=scenario)


@pytest.fixture(autouse=True)
def clear_caches():
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


@pytest.fixture(scope="module")
def curved_rda():
    """The default RDA graph of CD, run once: the nodes by id."""
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()
    response = _run(_scenario(CD, [_target()]), RDA)
    assert response.status_code == 200
    return {node["id"]: node for node in response.json()["nodes"]}


def test_target_outside_placement_disc_is_422():
    """S3.4, S3.5; R-RAW-59, R-RAW-60: 44 m is inside the 44.8918 m disc, 46 m is refused."""
    inside = _grid(_scenario(CD, [_target(along_track=44.0)]))
    assert inside.status_code == 200
    assert inside.json()["placement_radius"] == pytest.approx(44.8918, rel=1e-4)
    outside = _run(_scenario(CD, [_target(along_track=46.0)]), RDA[:1])
    assert outside.status_code == 422
    assert "placement radius" in str(outside.json())


def test_target_near_the_platform_height_is_422():
    """S5.3, R-RAW-61: z = 191 m leaves h - z = 9 m < 10 m below the platform of CD."""
    response = _grid(_scenario(CD, [_target(height=191.0)]))
    assert response.status_code == 422


def test_target_beyond_the_far_edge_is_422_on_the_straight_track():
    """S4.4, R-RAW-65: a straight-track target at +7000 m is past the far edge (+6345.4 m)."""
    scene = {name: SCENE[name] for name in ("platform", "antenna", "chirp")}
    response = _grid(_scenario(scene, [_target(cross_track=7000.0)]))
    assert response.status_code == 422


@pytest.mark.slow
def test_rda_blocks_warn_on_curved_track(curved_rda):
    """S6.1, S6.2; R-FOC-56, R-PRC-83: straight-track blocks run with the amber warning."""
    for name in ("rcmc", "azimuth_compression"):
        assert curved_rda[name]["status"] == "done"
        assert curved_rda[name].get("warning") == WARNING
    for name in ("range_fft", "range_compression", "range_ifft", "azimuth_fft", "azimuth_ifft"):
        assert curved_rda[name]["status"] == "done"
        assert "warning" in curved_rda[name]
        assert curved_rda[name]["warning"] is None


@pytest.mark.slow
def test_pta_on_curved_track_reports(curved_rda):
    """S6.3, R-PTA-52: the point-target analysis says a curved track needs the ground grid."""
    analysis = curved_rda["pta"]["analysis"]
    assert analysis is not None
    assert [t["error"] for t in analysis["targets"]] == [PTA_ERROR]


@pytest.mark.slow
def test_straight_track_has_no_warning():
    """S6.4, R-PRC-83: the same graph on the default straight scenario warns nowhere."""
    scene = {name: SCENE[name] for name in ("platform", "antenna", "chirp")}
    response = _run(_scenario(scene, [_target()]), RDA)
    assert response.status_code == 200
    nodes = response.json()["nodes"]
    assert [n["status"] for n in nodes] == ["done"] * len(RDA)
    assert all("warning" in n and n["warning"] is None for n in nodes)
