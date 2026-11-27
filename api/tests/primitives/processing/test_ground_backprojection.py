"""Tests of the ground back-projection helpers (docs/theory/curved-trajectories.md)."""

import math

import numpy as np

from sar_sim.primitives.geometry.trajectory import platform_track
from sar_sim.primitives.processing.ground_backprojection import (
    cut_directions,
    ground_image_grid,
    mean_wavenumber,
    subaperture_mask,
    wavenumber_reference,
)

WAVELENGTH = 299792458.0 / 9.6e9  # 0.0312283810 m (CD)


def test_subaperture_mask():
    """R-FOC-59, eq. (12): center - span/2 <= phi < center + span/2, half-open."""
    phi = np.array([0.0, 0.1, 0.2, 0.3])
    out = subaperture_mask(phi, center=0.2, span=0.2)
    assert out.dtype == bool
    assert out.shape == phi.shape
    np.testing.assert_array_equal(out, [False, True, True, False])


def test_cut_directions():
    """R-FOC-61, eq. (18): g = (cos phi_c, sin phi_c), c = (-sin phi_c, cos phi_c)."""
    g, c = cut_directions(math.pi / 2)
    np.testing.assert_allclose(g, [0.0, 1.0], atol=1e-12)
    np.testing.assert_allclose(c, [-1.0, 0.0], atol=1e-12)
    g, c = cut_directions(-math.pi / 2)
    np.testing.assert_allclose(g, [0.0, -1.0], atol=1e-12)
    np.testing.assert_allclose(c, [1.0, 0.0], atol=1e-12)


def test_ground_image_grid():
    """R-FOC-61, eq. (18): q = origin + (-u g + v c, 0); on the straight track g = (0, -1)."""
    origin = np.array([0.0, 28239.13, 0.0])
    q = ground_image_grid(origin, -math.pi / 2, np.array([0.0, 1.0]), np.array([0.0, 2.0]))
    assert q.shape == (2, 2, 3)
    np.testing.assert_allclose(q[0, 1], [0.0, 28240.13, 0.0], atol=1e-9)
    np.testing.assert_allclose(q[1, 0], [2.0, 28239.13, 0.0], atol=1e-9)


def test_mean_wavenumber():
    """S2.6, S3.3, R-FOC-63, eq. (21): zero on a full circle, 334.394 rad/m on a 10 deg arc."""
    eta = np.arange(50266) / 400.0
    track = platform_track(eta, 0.0, 15.0, 300.0, 200.0, 0.0, 300.0)
    origin = np.array([0.0, 300.0, 0.0])
    full = mean_wavenumber(track, origin, np.ones(len(track)), WAVELENGTH)
    assert full.shape == (2,)
    # Tolerance 1e-2 instead of 1e-3: the 50 266 pulses overshoot one turn by 0.5 pulse, which
    # leaves |k| = 4 pi cos(psi) / lambda * 1.03e-5 = 3.5e-3 rad/m by hand.
    np.testing.assert_allclose(full, [0.0, 0.0], atol=1e-2)

    angle = np.mod(np.arctan2(track[:, 1] - 300.0, track[:, 0]), 2 * math.pi)
    a = math.radians(5.0)
    arc = (angle >= math.pi / 2 - a) & (angle < math.pi / 2 + a)
    k = mean_wavenumber(track[arc], origin, np.ones(int(arc.sum())), WAVELENGTH)
    magnitude = float(np.hypot(k[0], k[1]))
    assert abs(magnitude - 334.394) <= 334.394 * 1e-4
    np.testing.assert_allclose(k / magnitude, [0.0, 1.0], atol=1e-3)


def test_wavenumber_reference():
    """R-FOC-63, eq. (21): image * exp(+j k . (q - q0)_xy)."""
    image = np.ones(2, dtype=complex)
    pixels = np.array([[0.0, 300.0, 0.0], [0.01, 300.0, 0.0]])
    origin = np.array([0.0, 300.0, 0.0])
    out = wavenumber_reference(image, pixels, origin, np.array([100.0, 0.0]))
    assert out.dtype == np.complex64
    assert out.shape == image.shape
    np.testing.assert_allclose(out, [1.0, np.exp(1j)], atol=1e-6)
