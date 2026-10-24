import math

import numpy as np
import pytest

from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.primitives.geometry.azimuth import doppler_centroid
from sar_sim.primitives.processing.presum import presum_filter, presum_lines, presum_window

PRF = 2400.0
FC = doppler_centroid(250.0, math.radians(1.0), wavelength(9.4e9))


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _response(h, f, prf):
    m = np.arange(-(h.size // 2), h.size // 2 + 1)
    return abs(np.sum(h * np.exp(-2j * np.pi * f * m / prf)))


class TestPresumWindow:
    def test_default_scene_at_2400_hz(self):
        # ceil(-14204 / 4) = -3551; floor(4153 / 4) = 1038; 1038 + 3551 + 1 = 4590
        assert presum_window(-14204, 18358, 4) == (-3551, 4590)
        assert presum_window(-14204, 18358, 2) == (-7102, 9179)

    def test_factor_one_is_identity(self):
        assert presum_window(-3551, 4591, 1) == (-3551, 4591)

    def test_no_pulse(self):
        assert presum_window(1, 2, 4) == (1, 0)

    def test_metadata(self):
        _check_metadata(presum_window)


class TestPresumFilter:
    def test_length_and_dtype(self):
        h = presum_filter(4, FC, PRF)
        assert h.shape == (129,)
        assert h.dtype == np.complex128

    def test_unit_gain_at_the_centre(self):
        h = presum_filter(4, FC, PRF)
        assert _response(h, FC, PRF) == pytest.approx(1.0, abs=1e-12)

    @pytest.mark.parametrize("k", [2, 4, 8])
    def test_flat_pass_band(self, k):
        h = presum_filter(k, FC, PRF)
        for x in np.linspace(-0.8, 0.8, 401):
            assert abs(_response(h, FC + x * PRF / (2 * k), PRF) - 1) < 1e-4

    def test_half_gain_at_the_edge(self):
        h = presum_filter(4, FC, PRF)
        assert _response(h, FC + 300.0, PRF) == pytest.approx(0.5, abs=1e-3)

    @pytest.mark.parametrize("k", [2, 4, 8])
    def test_stop_band(self, k):
        h = presum_filter(k, FC, PRF)
        edge = PRF / (2 * k)
        for off in np.linspace(1.3 * edge, PRF - 1.3 * edge, 2001):
            assert _response(h, FC + off, PRF) < 10 ** (-80 / 20)

    def test_conjugate_symmetric(self):
        h = presum_filter(4, FC, PRF)
        assert np.allclose(h[::-1], np.conj(h))

    def test_factor_one_is_a_delta(self):
        h = presum_filter(1, FC, 600.0)
        assert abs(h[16] - 1) < 1e-12
        assert np.all(np.abs(np.delete(h, 16)) < 1e-12)

    def test_metadata(self):
        _check_metadata(presum_filter)


def _tone(f, rows=1000):
    n = np.arange(rows)[:, None]
    return np.exp(2j * np.pi * f * n / PRF) * np.ones((1, 2))


class TestPresumLines:
    def test_picks_the_centre_tap(self):
        x = np.arange(10, dtype=np.complex64).reshape(10, 1)
        y = presum_lines(x, np.array([0, 1, 0], dtype=complex), 2)
        np.testing.assert_allclose(y, [[1], [3], [5], [7]], atol=1e-5)
        assert y.dtype == np.complex64

    def test_hand_convolution(self):
        # y_i = x_{2i+2} + 2 x_{2i+1} + 3 x_{2i} = 12 i + 4
        x = np.arange(10, dtype=np.complex64).reshape(10, 1)
        y = presum_lines(x, np.array([1, 2, 3], dtype=complex), 2)
        np.testing.assert_allclose(y.ravel(), [4, 16, 28, 40], atol=1e-5)

    def test_shape(self):
        x = np.zeros((137, 3), dtype=np.complex64)
        assert presum_lines(x, presum_filter(4, FC, PRF), 4).shape == (3, 3)

    def test_tone_in_the_band_passes(self):
        x = _tone(FC + 100.0)
        y = presum_lines(x, presum_filter(4, FC, PRF), 4)
        i = np.arange(y.shape[0])
        np.testing.assert_allclose(y, x[4 * i + 64], rtol=1e-3, atol=1e-3)

    def test_tone_out_of_the_band_is_removed(self):
        y = presum_lines(_tone(FC + 600.0), presum_filter(4, FC, PRF), 4)
        assert np.abs(y).max() < 1e-4

    def test_metadata(self):
        _check_metadata(presum_lines)


class TestValidation:
    def test_window_num_pulses(self):
        with pytest.raises(ValueError, match="num_pulses"):
            presum_window(0, 0, 2)

    def test_window_factor(self):
        with pytest.raises(ValueError, match="factor"):
            presum_window(0, 10, 0)

    def test_filter_factor(self):
        with pytest.raises(ValueError, match="factor"):
            presum_filter(0, FC, PRF)

    def test_filter_centre_frequency(self):
        with pytest.raises(ValueError, match="center_frequency"):
            presum_filter(2, float("nan"), PRF)

    def test_filter_prf(self):
        with pytest.raises(ValueError, match="prf"):
            presum_filter(2, FC, 0.0)

    def test_filter_half_length(self):
        with pytest.raises(ValueError, match="half_length"):
            presum_filter(2, FC, PRF, half_length=0)

    def test_filter_beta(self):
        with pytest.raises(ValueError, match="kaiser_beta"):
            presum_filter(2, FC, PRF, kaiser_beta=-1.0)

    def test_lines_1d(self):
        with pytest.raises(ValueError, match="2D"):
            presum_lines(np.zeros(5), np.ones(3), 1)

    def test_lines_empty(self):
        with pytest.raises(ValueError, match="empty"):
            presum_lines(np.zeros((0, 3)), np.ones(3), 1)

    def test_lines_even_taps(self):
        with pytest.raises(ValueError, match="odd length"):
            presum_lines(np.zeros((5, 3)), np.ones(4), 1)

    def test_lines_factor(self):
        with pytest.raises(ValueError, match="factor"):
            presum_lines(np.zeros((5, 3)), np.ones(3), 0)

    def test_lines_too_few_rows(self):
        with pytest.raises(ValueError, match="at least"):
            presum_lines(np.zeros((2, 3)), np.ones(3), 1)
