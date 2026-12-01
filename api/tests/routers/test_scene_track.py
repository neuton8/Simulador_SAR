"""Tests of the scene_geometry route on curved tracks (R-SCN-54, R-SCN-57, R-API-31, R-RAW-60).

Equation numbers refer to docs/theory/curved-trajectories.md. The body is scenario CD
("circular drone") of tests/scenes.py in JSON.
"""

import math

import pytest
from fastapi.testclient import TestClient

from bodies import nest
from sar_sim.main import app
from sar_sim.schemas.scene import SceneGeometryParams

client = TestClient(app)

FLAT = {
    "altitude": 200.0,
    "look_angle": 1.0,
    "squint": 0.0,
    "velocity": 15.0,
    "prf": 400.0,
    "carrier_frequency": 9.6e9,
    "antenna_length": 0.1,
    "antenna_height": 0.1,
    "beam_pattern": "sinc2",
    "pulse_duration": 2e-6,
    "chirp_rate": 50e12,
    "sampling_rate": 120e6,
}
CIRCLE = {"kind": "circular", "radius": 300.0, "start_angle": 0.0, "arc_span": 2 * math.pi}
CD_BODY = nest(FLAT) | {"trajectory": CIRCLE}
TARGET = {"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0, "rcs": 10.0}


def test_disc_matches_raw_data_grid():
    """R-SCN-57, docs/theory/curved-trajectories.md eq. (19), (20): disc and B_D as in the grid."""
    response = client.post("/stages/scene_geometry", json=CD_BODY)
    assert response.status_code == 200
    assert "track" in response.json()
    track = response.json()["track"]
    grid = client.post("/stages/raw_data_grid", json=CD_BODY | {"targets": [TARGET]})
    assert grid.status_code == 200
    grid = grid.json()
    assert track["placement_radius"] == pytest.approx(grid["placement_radius"], rel=1e-12)
    assert track["doppler_bandwidth"] == pytest.approx(grid["doppler_bandwidth"], rel=1e-12)
    assert track["prf_below_doppler_bandwidth"] == grid["prf_below_doppler_bandwidth"]


def test_straight_cards_use_the_equivalent_platform():
    """R-SCN-54: the straight cards of a curved scene equal those of the equivalent platform."""
    curved = client.post("/stages/scene_geometry", json=CD_BODY)
    assert curved.status_code == 200
    flat = FLAT | {"look_angle": math.atan(300 / 200), "squint": 0.0}
    straight = client.post("/stages/scene_geometry", json=nest(flat))
    assert straight.status_code == 200
    for key in ("closest_range", "ground_range", "exposure_time", "slant_swath"):
        assert curved.json()[key] == pytest.approx(straight.json()[key], rel=1e-12)


def test_straight_request_unchanged():
    """R-API-31: a straight request answers the same with or without a trajectory, track is None."""
    plain = nest(FLAT)
    straight = plain | {"trajectory": CIRCLE | {"kind": "straight"}}
    first = client.post("/stages/scene_geometry", json=plain)
    second = client.post("/stages/scene_geometry", json=straight)
    assert first.status_code == 200
    assert second.status_code == 200
    assert "track" in first.json()
    assert first.json()["track"] is None
    assert first.json() == second.json()
    dump_plain = SceneGeometryParams.model_validate(plain).model_dump_json()
    dump_straight = SceneGeometryParams.model_validate(straight).model_dump_json()
    assert dump_plain == dump_straight
    assert "trajectory" not in dump_plain


def test_radius_below_bound_is_422():
    """R-RAW-60: a track radius below the lower bound is rejected."""
    body = nest(FLAT) | {"trajectory": CIRCLE | {"radius": 5.0}}
    assert client.post("/stages/scene_geometry", json=body).status_code == 422
