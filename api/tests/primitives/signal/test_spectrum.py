import numpy as np
import pytest

from sar_sim.primitives.signal.axes import frequency_axis, time_axis
from sar_sim.primitives.signal.chirp import chirp
from sar_sim.primitives.signal.spectrum import (
    fourier_transform,
    inverse_fourier_transform,
    posp_spectrum,
)

FS = 8.0


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _posp_error(tbp):
    """RMS of |G - POSP| * sqrt|K| over |f| <= 0.4 B at 1.25x oversampling."""
    bw = 20e6
    t_pulse = tbp / bw
    rate = bw / t_pulse
    fs = 1.25 * bw
    n = round(t_pulse * fs)
    t = time_axis(n, fs)
    f = frequency_axis(n, fs)
    g = fourier_transform(chirp(t, t_pulse, rate), fs)
    p = posp_spectrum(f, t_pulse, rate)
    band = np.abs(f) <= 0.4 * bw
    return np.sqrt(np.mean((np.abs(g[band] - p[band]) * np.sqrt(rate)) ** 2))


class TestFourierTransform:
    def test_centered_delta_is_flat(self):
        n = 16
        x = np.zeros(n)
        x[n // 2] = 1.0
        np.testing.assert_allclose(fourier_transform(x, FS), np.full(n, 1 / FS), atol=1e-15)

    def test_shifted_delta_is_linear_phase(self):
        n = 16
        x = np.zeros(n)
        x[n // 2 + 1] = 1.0
        f = frequency_axis(n, FS)
        np.testing.assert_allclose(
            fourier_transform(x, FS), np.exp(-2j * np.pi * f / FS) / FS, atol=1e-15
        )

    def test_round_trip(self):
        rng = np.random.default_rng(0)
        x = rng.standard_normal(33) + 1j * rng.standard_normal(33)
        np.testing.assert_allclose(
            inverse_fourier_transform(fourier_transform(x, FS), FS), x, atol=1e-12
        )

    def test_parseval(self):
        rng = np.random.default_rng(1)
        n = 32
        x = rng.standard_normal(n) + 1j * rng.standard_normal(n)
        g = fourier_transform(x, FS)
        df = FS / n
        assert np.sum(np.abs(x) ** 2) / FS == pytest.approx(np.sum(np.abs(g) ** 2) * df)

    def test_metadata(self):
        _check_metadata(fourier_transform)
        _check_metadata(inverse_fourier_transform)


class TestPospSpectrum:
    def test_magnitude_inside_and_outside(self):
        rate, t_pulse = 4.0, 2.0
        f = np.array([-5.0, 0.0, 3.0, 4.0, 10.0])
        out = posp_spectrum(f, t_pulse, rate)
        # band = |K| T = 8, support [-4, 4)
        np.testing.assert_allclose(np.abs(out), [0, 0.5, 0.5, 0, 0])

    def test_phase_at_zero_follows_sign(self):
        assert np.angle(posp_spectrum(np.array([0.0]), 1.0, 2.0)[0]) == pytest.approx(np.pi / 4)
        assert np.angle(posp_spectrum(np.array([0.0]), 1.0, -2.0)[0]) == pytest.approx(-np.pi / 4)

    def test_accuracy_improves_with_tbp(self):
        assert _posp_error(720) < 0.03
        assert _posp_error(20) > 0.15

    def test_metadata(self):
        _check_metadata(posp_spectrum)


class TestValidation:
    def test_fourier_not_1d(self):
        with pytest.raises(ValueError, match="1D"):
            fourier_transform(np.zeros((2, 2)), FS)

    def test_fourier_empty(self):
        with pytest.raises(ValueError, match="empty"):
            fourier_transform(np.zeros(0), FS)

    def test_fourier_sampling_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            fourier_transform(np.zeros(4), 0.0)

    def test_inverse_not_1d(self):
        with pytest.raises(ValueError, match="1D"):
            inverse_fourier_transform(np.zeros((2, 2)), FS)

    def test_inverse_sampling_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            inverse_fourier_transform(np.zeros(4), -1.0)

    def test_posp_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            posp_spectrum(np.zeros(3), 0.0, 1.0)

    def test_posp_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            posp_spectrum(np.zeros(3), 1.0, 0.0)
