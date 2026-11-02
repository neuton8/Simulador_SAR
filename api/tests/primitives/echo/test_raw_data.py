import cmath
import math

import numpy as np
import pytest

from sar_sim.primitives.echo.raw_data import point_target_echo

C = 299_792_458.0
T = 10e-6
K = 10e12
F0 = 9.4e9
FS = 120e6


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "echo"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _lines(ranges, weights=None, num_samples=1300, first=23382):
    ranges = np.asarray(ranges, dtype=float)
    fast = (first + np.arange(num_samples))[None, :] / FS + np.zeros((ranges.size, 1))
    weights = np.ones(ranges.size) if weights is None else np.asarray(weights, dtype=float)
    return fast, ranges, weights


class TestPointTargetEcho:
    def test_zero_outside_the_pulse(self):
        fast, r, w = _lines([29957.443])
        echo = point_target_echo(fast, r, w, 1.0, T, K, F0)
        delay = 2 * r[0] / C
        outside = np.abs(fast[0] - delay) >= T / 2
        assert outside.any()
        assert np.all(echo[0][outside] == 0)

    def test_magnitude_is_amplitude_times_weight(self):
        fast, r, w = _lines([29957.443, 29958.0], [0.25, 1.0])
        echo = point_target_echo(fast, r, w, 2.0, T, K, F0)
        for row, weight in enumerate(w):
            inside = np.abs(fast[row] - 2 * r[row] / C) < T / 2
            np.testing.assert_allclose(np.abs(echo[row][inside]), 2.0 * weight, rtol=1e-12)

    def test_sample_matches_the_equation(self):
        # s0 = A0 w exp(-j 4 pi f0 R / c) exp(j pi K (tau - 2R/c)^2), by hand for one sample
        fast, r, w = _lines([29957.443], [0.5])
        echo = point_target_echo(fast, r, w, 3.0, T, K, F0)
        tau = fast[0][600]
        delay = 2 * r[0] / C
        expected = (
            3.0
            * 0.5
            * cmath.exp(-1j * 4 * math.pi * F0 * r[0] / C)
            * cmath.exp(1j * math.pi * K * (tau - delay) ** 2)
        )
        assert abs(tau - delay) < T / 2
        assert echo[0, 600] == pytest.approx(expected, rel=1e-9)

    def test_linear_in_amplitude(self):
        fast, r, w = _lines([29957.443])
        one = point_target_echo(fast, r, w, 1.0, T, K, F0)
        three = point_target_echo(fast, r, w, 3.0, T, K, F0)
        np.testing.assert_allclose(three, 3 * one)

    def test_amplitude_per_line(self):
        # amplitudes 1 and 2 at equal weight: the second row is twice the first in magnitude
        fast, r, w = _lines([29957.443, 29957.443])
        echo = point_target_echo(fast, r, w, np.array([1.0, 2.0]), T, K, F0)
        inside = np.abs(fast[0] - 2 * r[0] / C) < T / 2
        np.testing.assert_allclose(np.abs(echo[1][inside]), 2 * np.abs(echo[0][inside]), rtol=1e-12)
        np.testing.assert_allclose(np.abs(echo[0][inside]), 1.0, rtol=1e-12)

    def test_scalar_equals_constant_array(self):
        fast, r, w = _lines([29957.443, 29960.0], [0.5, 1.0], num_samples=50)
        scalar = point_target_echo(fast, r, w, 2.0, T, K, F0)
        array = point_target_echo(fast, r, w, np.array([2.0, 2.0]), T, K, F0)
        np.testing.assert_array_equal(scalar, array)

    def test_shape_and_dtype(self):
        fast, r, w = _lines([29957.443, 29960.0, 29962.0], num_samples=50)
        echo = point_target_echo(fast, r, w, 1.0, T, K, F0)
        assert echo.shape == (3, 50)
        assert echo.dtype == np.complex128

    def test_metadata(self):
        _check_metadata(point_target_echo)


class TestValidation:
    def test_fast_time_ndim(self):
        with pytest.raises(ValueError, match="fast_time must be 2D"):
            point_target_echo(np.zeros(5), np.ones(1), np.ones(1), 1.0, T, K, F0)

    def test_range_shape(self):
        with pytest.raises(ValueError, match="range_history"):
            point_target_echo(np.zeros((2, 5)), np.ones(3), np.ones(2), 1.0, T, K, F0)

    def test_weight_shape(self):
        with pytest.raises(ValueError, match="beam_weight"):
            point_target_echo(np.zeros((2, 5)), np.ones(2), np.ones(3), 1.0, T, K, F0)

    def test_range_positive(self):
        with pytest.raises(ValueError, match="range_history"):
            point_target_echo(np.zeros((1, 5)), np.zeros(1), np.ones(1), 1.0, T, K, F0)

    def test_amplitude(self):
        with pytest.raises(ValueError, match="amplitude"):
            point_target_echo(np.zeros((1, 5)), np.ones(1), np.ones(1), 0.0, T, K, F0)
        with pytest.raises(ValueError, match="amplitude"):
            point_target_echo(np.zeros((1, 5)), np.ones(1), np.ones(1), float("nan"), T, K, F0)

    def test_amplitude_shape(self):
        with pytest.raises(ValueError, match="amplitude"):
            point_target_echo(np.zeros((2, 5)), np.ones(2), np.ones(2), np.ones(3), T, K, F0)
        with pytest.raises(ValueError, match="amplitude"):
            point_target_echo(np.zeros((2, 5)), np.ones(2), np.ones(2), np.ones((2, 1)), T, K, F0)

    def test_amplitude_array_values(self):
        with pytest.raises(ValueError, match="amplitude"):
            point_target_echo(
                np.zeros((2, 5)), np.ones(2), np.ones(2), np.array([1.0, 0.0]), T, K, F0
            )

    def test_pulse_duration(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            point_target_echo(np.zeros((1, 5)), np.ones(1), np.ones(1), 1.0, 0.0, K, F0)

    def test_chirp_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            point_target_echo(np.zeros((1, 5)), np.ones(1), np.ones(1), 1.0, T, 0.0, F0)

    def test_carrier_frequency(self):
        with pytest.raises(ValueError, match="carrier_frequency"):
            point_target_echo(np.zeros((1, 5)), np.ones(1), np.ones(1), 1.0, T, K, 0.0)
