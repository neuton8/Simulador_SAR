"""Tests of the beam angles of a steered antenna and of a target height on a straight track.

Equation numbers refer to docs/theory/curved-trajectories.md.
"""

import math

import numpy as np

from sar_sim.primitives.echo.antenna import beam_angles
from sar_sim.primitives.geometry.trajectory import steered_beam_angles

ALTITUDE = 200.0
VELOCITY = 15.0
RADIUS = 300.0
PRF = 400.0
GROUND_RANGE = 300.0
OMEGA = VELOCITY / RADIUS
CENTRE = np.array([0.0, GROUND_RANGE, 0.0])


def test_centre_target_on_boresight():
    """R-RAW-58, eq. (9): the scene centre is on the boresight at every pulse.

    Hand calculation: d = T - p = R_c u, so d.t = 0 (t is horizontal and perpendicular to the
    radius) and d.e = 0 (e = u x t is perpendicular to u): theta_az = theta_el = 0.
    """
    phi = OMEGA * np.arange(2000) / PRF
    track = np.stack(
        [
            RADIUS * np.cos(phi),
            GROUND_RANGE + RADIUS * np.sin(phi),
            np.full(phi.shape, ALTITUDE),
        ],
        axis=1,
    )
    theta_az, theta_el = steered_beam_angles(track, phi, CENTRE, CENTRE)
    assert theta_az.shape == phi.shape
    assert theta_el.shape == phi.shape
    np.testing.assert_allclose(theta_az, 0.0, atol=1e-12)
    np.testing.assert_allclose(theta_el, 0.0, atol=1e-12)


def test_straight_beam_angles_with_height():
    """R-RAW-57 (straight track): a target at height z is seen from H - z above it.

    Hand calculation (H = 10 km, y = 28239.129 m, z = 100 m, look angle 70.5 deg):
    theta_el = arctan(28239.129 / (10000 - 100)) - look angle. With height 0 the call equals
    the call without the keyword.
    """
    look_angle = math.radians(70.5)
    squint = math.radians(1.0)
    args = (0.0, 28239.129, 0.0, 250.0, 10e3, look_angle, squint)
    reference = beam_angles(*args)
    with_zero = beam_angles(*args, height=0.0)
    np.testing.assert_allclose(with_zero[0], reference[0], rtol=1e-15)
    np.testing.assert_allclose(with_zero[1], reference[1], rtol=1e-15)
    _, theta_el = beam_angles(*args, height=100.0)
    expected = math.atan(28239.129 / 9900.0) - look_angle
    np.testing.assert_allclose(theta_el, expected, rtol=1e-12)
