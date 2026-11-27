"""Tests of the processing routes with a ground Back-projection on a circle (S4.4, S5, S6, S7).

Scenario CD ("circular drone") is in tests/scenes.py. Equation numbers refer to
docs/theory/curved-trajectories.md; the stories are in docs/changes/curved-trajectories-b/plan.md.
"""

import dataclasses
import math

import pytest
from fastapi.testclient import TestClient

from sar_sim.core.blocks import Domains, domain_mismatch, get_block
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.main import app
from scenes import CD

client = TestClient(app)

WARNING = (
    "Assumes a straight track; on a circular or helical trajectory the result shows the model "
    "mismatch."
)
PTA_ERROR = "A curved trajectory needs Back-projection with grid = ground."
TEN_DEGREES = {"subaperture_center": math.pi / 2, "subaperture_span": math.radians(10.0)}


def _scenario(height=0.0):
    """JSON scenario of CD with one centre target at ``height`` (m)."""
    body = {name: dataclasses.asdict(value) for name, value in CD.items()}
    target = {"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0, "rcs": 10.0}
    return {**body, "targets": [{**target, "height": height}]}


def _graph(*tail, **backprojection):
    """Raw data, Range correlation and a Back-projection node with ``backprojection`` fields."""
    return [
        {"id": "raw", "block": "raw_data"},
        {"id": "rc", "block": "range_correlation", "input": "raw"},
        {"id": "bp", "block": "backprojection", "input": "rc", **backprojection},
        *tail,
    ]


def _run(nodes):
    return client.post("/processing/run", json={"scenario": _scenario(), "nodes": nodes})


def _by_id(response):
    return {node["id"]: node for node in response.json()["nodes"]}


@pytest.fixture(autouse=True)
def clear_caches():
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


def test_focus_height_near_platform_is_422():
    """S4.4; R-FOC-66: a focus height at or above h - 10 m (190 m on CD) is refused."""
    for height in (190.0, 250.0):
        response = _run(_graph(grid="ground", focus_height=height))
        assert response.status_code == 422, height


def test_subaperture_validation():
    """S5.3, S5.4, S5.5; R-FOC-66: the sub-aperture and spacing bounds of the ground grid.

    CD's arc is [0, 2 pi]: a centre of 7 rad and a span of 7 rad or 0 are outside it, and a pixel
    spacing is bounded to [1e-4, 10] m.
    """
    for fields in (
        {"subaperture_center": 7.0},  # S5.3
        {"subaperture_span": 7.0},  # S5.4
        {"subaperture_span": 0.0},  # S5.4
        {"pixel_spacing": 5e-5},  # S5.5
        {"pixel_spacing": 11.0},  # S5.5
    ):
        response = _run(_graph(grid="ground", **fields))
        assert response.status_code == 422, fields


@pytest.mark.slow
def test_background_reasons():
    """S6.2, S6.3; R-BG-88: the work cap 2^27 of pixels times the pulses of the sub-aperture.

    A full circle on a 128-pixel patch is 16 384 * 50 266 = 8.24e8 > 2^27 (background); the 10
    degree sub-aperture is 16 384 * 1 397 = 2.29e7 (live).
    """
    long = _run(_graph(grid="ground", region="targets", patch_size=128))
    assert long.status_code == 200
    assert long.json()["mode"] == "background"
    assert long.json()["background_reason"] == "long_backprojection"
    short = _run(_graph(grid="ground", region="targets", patch_size=128, **TEN_DEGREES))
    assert short.status_code == 200
    assert short.json()["mode"] == "live"
    assert short.json()["background_reason"] is None


@pytest.mark.parametrize("grid", ["zero_doppler", "ground"])
def test_full_backprojection_reason_unchanged(grid):
    """S6.5; R-BG-08: region full is a background job for `full_backprojection`, on either grid."""
    response = _run(_graph(grid=grid, region="full"))
    assert response.status_code == 200
    assert response.json()["mode"] == "background"
    assert response.json()["background_reason"] == "full_backprojection"


def test_downstream_domain_error():
    """S7.1; R-FOC-69: Azimuth FFT after a ground Back-projection is refused with 422 and the
    domain-mismatch text."""
    response = _run(_graph({"id": "af", "block": "azimuth_fft", "input": "bp"}, grid="ground"))
    assert response.status_code == 422
    text = domain_mismatch(get_block("azimuth_fft"), Domains("ground", "ground"))
    assert text is not None
    assert text in str(response.json()["detail"])


@pytest.mark.slow
def test_zero_doppler_curved_unchanged():
    """S7.2, S7.3; R-FOC-56, R-PTA-52: the zero-Doppler grid keeps its warning and its PTA error."""
    pta = {"id": "pta", "block": "point_target_analysis_2d", "input": "bp"}
    response = _run(_graph(pta, grid="zero_doppler"))
    assert response.status_code == 200
    nodes = _by_id(response)
    assert nodes["bp"]["status"] == "done"
    assert nodes["bp"]["warning"] == WARNING  # S7.2
    assert [t["error"] for t in nodes["pta"]["analysis"]["targets"]] == [PTA_ERROR]  # S7.3
