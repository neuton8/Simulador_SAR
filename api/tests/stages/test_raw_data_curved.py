"""Tests of the Raw data stages on circular and helical tracks (stories S1, S2, S3 and S8).

Equation numbers refer to docs/theory/curved-trajectories.md. Scenarios CD ("circular drone":
altitude 200 m, 15 m/s, PRF 400 Hz, circle of radius 300 m, one turn) and HD ("helical drone":
three turns climbing 20 m per turn) are in tests/scenes.py.
"""

import math
from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.scenario import PointTarget
from sar_sim.primitives.geometry.trajectory import (
    helix_climb_rate,
    platform_track,
    range_from_track,
)
from sar_sim.schemas.raw_data import RawDataParams, scenario_groups
from sar_sim.stages.raw_data import raw_data_grid, raw_data_source
from scenes import CD, HD

RADIUS = 300.0
ALTITUDE = 200.0
VELOCITY = 15.0
PRF = 400.0
CENTRE_RANGE = 360.5551275464  # sqrt(300^2 + 200^2), eq. (8)
CENTRE_TARGET = PointTarget(0.0, 0.0)


def _groups(scene=CD, targets=(CENTRE_TARGET,), **override):
    """Keyword arguments of the raw data stages for ``scene`` and ``targets``."""
    params = RawDataParams(**{**scene, **override}, targets=list(targets))
    return scenario_groups(params)


def _range_history(scene, grid, along_track):
    """Range from each pulse of ``grid`` to a ground target at ``(along_track, G, 0)``, eq. (6).

    The track is built with the primitives of eq. (2)-(4) and the pulse count of the grid.
    """
    trajectory = scene["trajectory"]
    platform = scene["platform"]
    climb = (
        0.0
        if trajectory.pitch is None
        else helix_climb_rate(trajectory.pitch, platform.velocity, trajectory.radius)
    )
    eta = (grid.first_pulse + np.arange(grid.num_pulses)) / platform.prf
    track = platform_track(
        eta,
        trajectory.start_angle,
        platform.velocity,
        trajectory.radius,
        platform.altitude,
        climb,
        grid.scene_ground_range,
    )
    return range_from_track(track, np.array([along_track, grid.scene_ground_range, 0.0])), eta


def test_circle_pulse_count():
    """S1.1, R-RAW-56, eq. (5): CD fires floor(2 pi / 0.05 * 400) + 1 = 50266 pulses from n = 0."""
    grid = raw_data_grid(**_groups())
    assert grid.first_pulse == 0
    assert grid.num_pulses == 50266


def test_circle_centre_target_range_is_constant():
    """S1.2, S1.4, S1.5; R-RAW-54, R-RAW-57, R-RAW-64, R-API-05: the centre target keeps R_c.

    Hand calculation: every pulse of the circle is at the horizontal distance r_c = 300 m and
    the height 200 m from the centre, so R = sqrt(300^2 + 200^2) = 360.5551275 m (eq. 6 = eq. 8).
    A constant range gives a constant carrier phase 4 pi R / lambda, so the echo peak of pulses
    0 and 25 133 has the same phase.
    """
    groups = _groups()
    grid = raw_data_grid(**groups)
    # S1.2: range of every pulse
    ranges, _ = _range_history(CD, grid, 0.0)
    assert ranges.shape == (50266,)
    np.testing.assert_allclose(ranges, CENTRE_RANGE, rtol=1e-9)
    # S1.5: the nullable fields of the grid
    target = grid.targets[0]
    assert grid.flight_start is None
    assert target.zero_doppler_time is None
    assert target.aperture_fraction == 1.0
    assert target.closest_range == pytest.approx(CENTRE_RANGE, rel=1e-9)
    # S1.4: phase of the echo peak at pulses 0 and 25 133, from the Raw data block's output
    first = raw_data_source(**groups, output_rows=(0, 1)).data[0]
    middle = raw_data_source(**groups, output_rows=(25133, 25134)).data[0]
    peak = int(np.argmax(np.abs(first)))
    assert abs(middle[peak]) > 0.5 * abs(first[peak])
    phase_difference = np.angle(middle[peak] * np.conj(first[peak]))
    assert phase_difference == pytest.approx(0.0, abs=1e-6)


def test_off_centre_target_range_span():
    """S1.3, R-RAW-57, eq. (6): a target 15 m along x of the centre sees 348.1738 to 373.1287 m.

    Hand calculation: the horizontal distance runs from 300 - 15 = 285 m to 300 + 15 = 315 m, at
    the height 200 m: sqrt(285^2 + 200^2) = 348.1738 m and sqrt(315^2 + 200^2) = 373.1287 m.
    """
    grid = raw_data_grid(**_groups(targets=(PointTarget(15.0, 0.0),)))
    assert grid.num_pulses == 50266
    ranges, _ = _range_history(CD, grid, 15.0)
    assert ranges.min() == pytest.approx(348.1738, rel=1e-6)
    assert ranges.max() == pytest.approx(373.1287, rel=1e-6)


def test_helix_pulse_count():
    """S2.1, R-RAW-56, eq. (5): HD fires floor(6 pi / 0.05 * 400) + 1 = 150 797 pulses."""
    grid = raw_data_grid(**_groups(HD))
    assert grid.first_pulse == 0
    assert grid.num_pulses == 150797


def test_helix_centre_range():
    """S2.4, R-RAW-55, R-RAW-57: the centre target of HD is at sqrt(300^2 + h(eta)^2).

    Hand calculation: h(eta) = 200 + v_z eta with v_z = 20 * 0.05 / (2 pi) = 0.159155 m/s.
    """
    grid = raw_data_grid(**_groups(HD))
    assert grid.num_pulses == 150797
    ranges, eta = _range_history(HD, grid, 0.0)
    height = ALTITUDE + 20.0 * (VELOCITY / RADIUS) / (2 * math.pi) * eta
    np.testing.assert_allclose(ranges, np.hypot(RADIUS, height), rtol=1e-9)


def test_placement_radius_and_doppler_bandwidth():
    """S3.3, R-RAW-59, R-RAW-62, eq. (19), eq. (20): 44.8918 m and 239.22 Hz for CD."""
    grid = raw_data_grid(**_groups())
    assert grid.placement_radius == pytest.approx(44.8918, rel=1e-4)
    assert grid.doppler_bandwidth == pytest.approx(239.22, rel=1e-4)
    assert grid.prf_below_doppler_bandwidth is False


def test_prf_below_doppler_bandwidth():
    """S3.6, R-RAW-63: CD with PRF 200 Hz < 239.22 Hz sets the aliasing flag."""
    slow = {**CD, "platform": replace(CD["platform"], prf=200.0)}
    grid = raw_data_grid(**_groups(slow))
    assert grid.prf_below_doppler_bandwidth is True


def test_presum_centred_on_zero_doppler():
    """S8.1, S8.2, R-RAW-42, R-RAW-43, R-RAW-44: presum 2 keeps every second pulse and the peak.

    Hand calculation: ceil(50266 / 2) = 25 133 output pulses; the centre target has Doppler
    0 Hz, where the presum filter has unit gain, so the peak magnitude of the echo does not change.
    """
    groups = _groups()
    one = raw_data_source(**groups, presum=1, output_rows=(25000, 25010))
    two = raw_data_source(**groups, presum=2, output_rows=(12500, 12510))
    assert two.azimuth.num_time == 25133
    ratio = np.abs(two.data).max() / np.abs(one.data).max()
    assert ratio == pytest.approx(1.0, rel=1e-3)
