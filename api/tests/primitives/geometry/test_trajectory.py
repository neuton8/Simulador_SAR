"""Tests of the circular and helical trajectory primitives.

Equation numbers refer to docs/theory/curved-trajectories.md. Scenario CD ("circular drone"):
altitude 200 m, velocity 15 m/s, PRF 400 Hz, X-band 9.6 GHz, circle of radius 300 m, one turn.
"""

import math

import numpy as np
import pytest

from sar_sim.primitives.geometry.trajectory import (
    arc_pulse_count,
    boresight,
    centre_range,
    depression_angle,
    disc_doppler_bandwidth,
    helix_climb_rate,
    placement_radius,
    platform_track,
    range_from_track,
    track_altitude,
    track_angle,
    track_doppler,
)

ALTITUDE = 200.0
VELOCITY = 15.0
RADIUS = 300.0
PRF = 400.0
GROUND_RANGE = 300.0  # scene centre (0, G); any value, the geometry is relative to it
WAVELENGTH = 0.0312283810  # c / 9.6 GHz
OMEGA = VELOCITY / RADIUS  # 0.05 rad/s
CENTRE = np.array([0.0, GROUND_RANGE, 0.0])
CIRCLE_PULSES = 50266  # floor(2 pi 300 / 15 * 400) + 1


def _circle_track(n_pulses: int = CIRCLE_PULSES) -> np.ndarray:
    """CD positions built with plain NumPy, independent of the primitives under test."""
    phi = OMEGA * np.arange(n_pulses) / PRF
    return np.stack(
        [
            RADIUS * np.cos(phi),
            GROUND_RANGE + RADIUS * np.sin(phi),
            np.full(n_pulses, ALTITUDE),
        ],
        axis=1,
    )


def test_track_angle():
    """R-RAW-54, eq. (1): phi = phi_0 + (V_r / r_c) eta.

    Hand calculation: omega = 15 / 300 = 0.05 rad/s, so phi(1 s) = 0.05 rad.
    """
    phi = track_angle(1.0, 0.0, VELOCITY, RADIUS)
    np.testing.assert_allclose(phi, 0.05, rtol=1e-12)


def test_arc_pulse_count():
    """R-RAW-56, eq. (5): N = floor(T_arc PRF) + 1 with T_arc = arc r_c / V_r.

    Hand calculation: one turn is 125.664 s, 50265.48 -> 50266 pulses; three turns (6 pi) are
    376.991 s, 150796.45 -> 150797 pulses.
    """
    assert arc_pulse_count(2 * math.pi, VELOCITY, RADIUS, PRF) == 50266
    assert arc_pulse_count(6 * math.pi, VELOCITY, RADIUS, PRF) == 150797


def test_helix_climb_rate():
    """R-RAW-55, eq. (4): v_z = P omega / (2 pi).

    Hand calculation: 20 * 0.05 / (2 pi) = 0.159154943 m/s.
    """
    v_z = helix_climb_rate(20.0, VELOCITY, RADIUS)
    assert v_z == pytest.approx(0.159154943, rel=1e-9)


def test_helix_altitude():
    """R-RAW-55, eq. (3): h = H_0 + v_z eta.

    Hand calculation: one turn lasts 2 pi / 0.05 s and climbs the pitch, 200 -> 220 m; at
    eta = 150796 / 400 = 376.99 s the altitude is 200 + 0.159154943 * 376.99
    = 259.9998220 m (exact 259.99982199621).
    """
    v_z = helix_climb_rate(20.0, VELOCITY, RADIUS)
    one_turn = track_altitude(2 * math.pi / OMEGA, ALTITUDE, v_z)
    np.testing.assert_allclose(one_turn, 220.0, rtol=1e-12)
    last = track_altitude(150796 / PRF, ALTITUDE, v_z)
    np.testing.assert_allclose(last, 259.9998220, rtol=1e-9)


def test_circle_positions():
    """R-RAW-54, eq. (2): p = (r_c cos phi, G + r_c sin phi, h) for phi_0 = 0.

    Hand calculation: eta = 0 gives (300, 300, 200); a quarter turn, eta = (pi / 2) / 0.05,
    gives (0, 600, 200).
    """
    eta = np.array([0.0, (math.pi / 2) / OMEGA])
    track = platform_track(eta, 0.0, VELOCITY, RADIUS, ALTITUDE, 0.0, 300.0)
    assert track.shape == (2, 3)
    np.testing.assert_allclose(track[0], [300.0, 300.0, 200.0], atol=1e-9)
    np.testing.assert_allclose(track[1], [0.0, 600.0, 200.0], atol=1e-9)


def test_range_from_track():
    """R-RAW-57, eq. (6): R = |p - T|.

    Hand calculation: the centre target is sqrt(300^2 + 200^2) = 360.5551275 m from every
    position; a target 15 m along x of the centre sees horizontal distances 285 to 315 m, so
    R runs from sqrt(285^2 + 200^2) = 348.1738072 m to sqrt(315^2 + 200^2) = 373.1286641 m.
    """
    track = _circle_track()
    centre_ranges = range_from_track(track, CENTRE)
    assert centre_ranges.shape == (CIRCLE_PULSES,)
    np.testing.assert_allclose(centre_ranges, 360.5551275, rtol=1e-9)
    offset = range_from_track(track, np.array([15.0, GROUND_RANGE, 0.0]))
    assert offset.min() == pytest.approx(348.1738072, rel=1e-6)
    assert offset.max() == pytest.approx(373.1286641, rel=1e-6)


def test_depression_and_centre_range():
    """R-RAW-64, eq. (8): psi = arctan(h / r_c), R_c = sqrt(r_c^2 + h^2).

    Hand calculation: arctan(200 / 300) = 33.6900675 deg = 0.5880026 rad (7 digits, so the
    radian check uses rtol 1e-8); sqrt(300^2 + 200^2) = 360.5551275 m.
    """
    psi = depression_angle(RADIUS, ALTITUDE)
    assert math.degrees(psi) == pytest.approx(33.6900675, rel=1e-9)
    assert psi == pytest.approx(0.5880026, rel=1e-8)
    assert centre_range(RADIUS, ALTITUDE) == pytest.approx(360.5551275, rel=1e-9)


def test_centre_doppler_is_zero():
    """R-RAW-57, eq. (10): a constant range gives f_D = 0 Hz.

    The centre target of CD is at the same range from every position of the circle.
    """
    ranges = range_from_track(_circle_track(), CENTRE)
    doppler = track_doppler(ranges, PRF, WAVELENGTH)
    assert doppler.shape == ranges.shape
    # float noise: 1 ulp of 360 m is 7.3e-10 Hz after np.gradient
    np.testing.assert_allclose(doppler, 0.0, atol=1e-8)


def test_placement_radius():
    """R-RAW-59, eq. (19): rho_fp = 0.9 min(R_c th_az / 2, R_c th_el / (2 sin psi)).

    Hand calculation: azimuth half-axis 360.5551275 * 0.276683456 / 2 = 49.8798 m (the
    smaller), times 0.9 = 44.8918 m.
    """
    radius = placement_radius(360.5551275, 0.276683456, 0.276683456, 0.5880026)
    assert radius == pytest.approx(44.8918, rel=1e-4)


def test_disc_doppler_bandwidth():
    """R-RAW-62, eq. (20): B_D = 4 omega rho_fp cos(psi) / lambda.

    Hand calculation: 4 * 0.05 * 44.8918 * cos(0.5880026) / 0.0312283810 = 239.22 Hz.
    """
    bandwidth = disc_doppler_bandwidth(VELOCITY, RADIUS, 44.8918, 0.5880026, WAVELENGTH)
    assert bandwidth == pytest.approx(239.22, rel=1e-4)


def test_boresight_points_at_centre():
    """R-RAW-58, eq. (7): u = (C - p) / |C - p|.

    Hand calculation: from every position of CD, p + R_c u = C with R_c = sqrt(300^2 + 200^2).
    """
    track = _circle_track(2000)
    u = boresight(track, CENTRE)
    assert u.shape == (2000, 3)
    np.testing.assert_allclose(np.linalg.norm(u, axis=1), 1.0, atol=1e-12)
    reached = track + math.hypot(RADIUS, ALTITUDE) * u
    np.testing.assert_allclose(reached, np.broadcast_to(CENTRE, reached.shape), atol=1e-9)
