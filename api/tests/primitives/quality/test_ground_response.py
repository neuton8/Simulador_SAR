"""Tests of the expected ground resolution and cuts (docs/theory/curved-trajectories.md)."""

import math

import numpy as np

from sar_sim.primitives.quality.ground_response import (
    arc_cross_range_resolution,
    arc_ground_range_resolution,
    expected_cut,
)
from sar_sim.primitives.quality.metrics import impulse_response_width, peak_sidelobe_ratio

WAVELENGTH = 299792458.0 / 9.6e9  # 0.0312283810 m (CD)
DEPRESSION = math.atan2(200.0, 300.0)  # cos = 0.832050294
BANDWIDTH = 100e6
K_C = 4 * math.pi * math.cos(DEPRESSION) / WAVELENGTH  # 334.819 rad/m


def _cut(angles, direction, mean_k, half_width):
    """Expected cut of the CD preset for pulses at ``angles`` along ``direction``."""
    s = np.linspace(-half_width, half_width, 4001)
    g_n = np.stack([np.cos(angles), np.sin(angles)], axis=1)
    cut = expected_cut(
        s,
        np.asarray(direction, dtype=float),
        g_n,
        np.full(len(angles), DEPRESSION),
        np.ones(len(angles)),
        np.asarray(mean_k, dtype=float),
        WAVELENGTH,
        BANDWIDTH,
    )
    return s, cut


def test_ground_range_resolution():
    """R-FOC-62, eq. (15): c / (2 B cos psi) = 1.80153 m."""
    out = arc_ground_range_resolution(BANDWIDTH, DEPRESSION)
    np.testing.assert_allclose(out, 1.80153, rtol=1e-5)


def test_arc_cross_range_resolution():
    """R-FOC-62, eq. (16): lambda / (4 cos psi sin(min(span, pi) / 2))."""
    np.testing.assert_allclose(
        arc_cross_range_resolution(WAVELENGTH, DEPRESSION, math.radians(10.0)),
        0.1076574,
        rtol=1e-6,
    )
    np.testing.assert_allclose(
        arc_cross_range_resolution(WAVELENGTH, DEPRESSION, 2 * math.pi), 0.00938296, rtol=1e-6
    )


def test_expected_cut_full_circle():
    """S2.5, R-PTA-55, eq. (22): J0 cut, IRW 6.7282 mm and PSLR -7.900 dB on both cuts."""
    n = 2001
    angles = (np.arange(n) + 0.5) * (2 * math.pi / n)
    for direction in ((0.0, -1.0), (-1.0, 0.0)):  # c(pi) and g(pi)
        s, cut = _cut(angles, direction, (0.0, 0.0), 0.05)
        assert cut.shape == s.shape
        np.testing.assert_allclose(impulse_response_width(s, cut), 6.7282e-3, rtol=2e-3)
        assert abs(peak_sidelobe_ratio(cut) - (-7.900)) <= 0.05


def test_expected_cut_ten_degrees():
    """S3.6, R-PTA-55, eq. (22): 10 deg arc around pi/2, k = k_c sin(a)/a along g."""
    n = 2001
    a = math.radians(5.0)
    angles = math.pi / 2 - a + (np.arange(n) * (2 * a / n))
    mean_k = (0.0, K_C * math.sin(a) / a)
    s, across = _cut(angles, (-1.0, 0.0), mean_k, 1.0)  # c(pi/2)
    np.testing.assert_allclose(impulse_response_width(s, across), 0.09532, rtol=2e-3)
    assert abs(peak_sidelobe_ratio(across) - (-13.24)) <= 0.05
    s, along = _cut(angles, (0.0, 1.0), mean_k, 8.0)  # g(pi/2)
    np.testing.assert_allclose(impulse_response_width(s, along), 1.5065, rtol=2e-3)
    assert abs(peak_sidelobe_ratio(along) - (-17.47)) <= 0.05
