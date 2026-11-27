"""Ground domain of the Back-projection output: the static domain check and the track warning.

Cites R-FOC-69 (only Point-target analysis (2D) takes ground data), R-FOC-57 (the `grid`
parameter) and R-FOC-56 (the straight-track warning), docs/changes/curved-trajectories-b/plan.md.
"""

import pytest

import sar_sim.main  # noqa: F401  (registers the blocks)
from bodies import nest
from sar_sim.core.blocks import (
    STRAIGHT_TRACK_WARNING,
    AxisState,
    Domains,
    domain_mismatch,
    get_block,
    output_domains,
    track_warning,
)
from sar_sim.render.views import axis_out
from sar_sim.schemas.processing import AxisOut, ProcessingRequest, graph_order

TIME = Domains("time", "time")
GROUND = Domains("ground", "ground")
SCENARIO = {
    "altitude": 10e3,
    "look_angle": 1.230457,
    "squint": 0.01745329,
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


def _request(*tail: dict) -> ProcessingRequest:
    nodes = [
        {"id": "raw", "block": "raw_data"},
        {"id": "rc", "block": "range_correlation", "input": "raw"},
        {"id": "bp", "block": "backprojection", "input": "rc", "grid": "ground"},
        *tail,
    ]
    return ProcessingRequest.model_validate({"scenario": nest(SCENARIO), "nodes": nodes})


def test_ground_refused_by_time_block():
    """R-FOC-69, S7.1: a block that takes time axes on both (Azimuth correlation) refuses ground."""
    assert domain_mismatch(get_block("azimuth_correlation"), GROUND) == (
        "needs range time, got range ground; needs azimuth time, got azimuth ground"
    )


def test_pta_accepts_ground():
    """R-FOC-69: Point-target analysis (2D) takes ground axes."""
    assert domain_mismatch(get_block("point_target_analysis_2d"), GROUND) is None


def test_backprojection_produces_ground():
    """R-FOC-57: grid = ground makes Back-projection produce ground axes."""
    meta = get_block("backprojection")
    assert output_domains(meta, TIME, {"grid": "ground"}) == GROUND
    assert output_domains(meta, TIME, {"grid": "zero_doppler"}) == TIME
    assert output_domains(meta, TIME, None) == TIME


def test_graph_order_flags_block_after_ground():
    """R-FOC-69, S7.1: a time-domain block after the ground image is a domain mismatch."""
    with pytest.raises(ValueError, match="needs range time, got range ground"):
        graph_order(_request({"id": "ac", "block": "azimuth_correlation", "input": "bp"}))
    order, _ = graph_order(
        _request({"id": "pta", "block": "point_target_analysis_2d", "input": "bp"})
    )
    assert [n.id for n in order] == ["raw", "rc", "bp", "pta"]


def test_ground_backprojection_has_no_warning():
    """R-FOC-56, S3.9, S7.2: the straight-track warning is for the zero-Doppler grid only."""
    meta = get_block("backprojection")
    assert track_warning(meta, True, {"grid": "ground"}) is None
    assert track_warning(meta, True, {"grid": "zero_doppler"}) == STRAIGHT_TRACK_WARNING
    assert track_warning(get_block("rcmc"), True, {}) == STRAIGHT_TRACK_WARNING


def test_ground_axis_out():
    """R-FOC-61: a ground axis starts at first_index / rate and steps 1 / rate (m)."""
    axis = axis_out(AxisState("ground", 400.0, -64, 128, 128))
    expected = AxisOut(domain="ground", start=-0.16, step=0.0025, count=128)
    assert axis.domain == expected.domain
    assert axis.count == expected.count
    assert axis.start == pytest.approx(expected.start, rel=1e-12)
    assert axis.step == pytest.approx(expected.step, rel=1e-12)
