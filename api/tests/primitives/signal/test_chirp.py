import numpy as np
import pytest

from sar_sim.primitives.signal.axes import time_axis
from sar_sim.primitives.signal.chirp import chirp, chirp_phase, instantaneous_frequency
from sar_sim.primitives.signal.parameters import chirp_num_samples

T = 10e-6
K = 2e12
FS = 24e6


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestChirp:
    def test_shape_dtype(self):
        t = time_axis(512, FS)
        out = chirp(t, T, K)
        assert out.shape == t.shape
        assert out.dtype == np.complex128

    def test_unit_magnitude_inside_zero_outside(self):
        t = time_axis(512, FS)
        out = chirp(t, T, K)
        inside = (t >= -T / 2) & (t < T / 2)
        np.testing.assert_allclose(np.abs(out[inside]), 1.0)
        assert np.all(out[~inside] == 0)

    def test_half_open_support(self):
        out = chirp(np.array([-T / 2, T / 2]), T, K)
        assert abs(out[0]) == pytest.approx(1.0)
        assert out[1] == 0

    def test_analytic_value(self):
        # s(T/4) = exp(j pi K (T/4)^2) = exp(j pi K T^2 / 16)
        out = chirp(np.array([T / 4]), T, K)
        np.testing.assert_allclose(out[0], np.exp(1j * np.pi * K * T**2 / 16))

    def test_delay_shifts_pulse(self):
        t = time_axis(512, FS)
        d = 1.5e-6
        np.testing.assert_allclose(chirp(t, T, K, delay=d), chirp(t - d, T, K))

    def test_zero_crossings_about_half_tbp(self):
        # Lecture example: T = 7.24 us, B = 5.8 MHz -> TBP = 42, 5x oversampled.
        bw = 5.8e6
        t_pulse = 7.24e-6
        rate = bw / t_pulse
        fs = 5 * bw
        t = time_axis(chirp_num_samples(t_pulse, fs), fs)
        real = np.real(chirp(t, t_pulse, rate))
        crossings = np.count_nonzero(np.signbit(real[1:]) != np.signbit(real[:-1]))
        tbp = rate * t_pulse**2
        assert abs(crossings - tbp / 2) <= 1

    def test_metadata(self):
        _check_metadata(chirp)


class TestChirpPhase:
    def test_value(self):
        # pi * K * t^2 = pi * 3 * 4 = 12 pi
        assert chirp_phase(np.array(2.0), 3.0) == pytest.approx(12 * np.pi)

    def test_metadata(self):
        _check_metadata(chirp_phase)


class TestInstantaneousFrequency:
    def test_linear_in_time(self):
        t = np.array([-1.0, 0.0, 2.0])
        np.testing.assert_allclose(instantaneous_frequency(t, 3.0), [-3.0, 0.0, 6.0])

    def test_matches_phase_derivative(self):
        t = time_axis(512, FS)
        numeric = np.gradient(chirp_phase(t, K), t) / (2 * np.pi)
        np.testing.assert_allclose(
            instantaneous_frequency(t, K)[2:-2], numeric[2:-2], rtol=1e-6, atol=1.0
        )

    def test_metadata(self):
        _check_metadata(instantaneous_frequency)


class TestValidation:
    def test_chirp_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            chirp(np.zeros(3), 0.0, K)

    def test_chirp_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            chirp(np.zeros(3), T, 0.0)

    def test_chirp_delay(self):
        with pytest.raises(ValueError, match="delay"):
            chirp(np.zeros(3), T, K, delay=float("nan"))

    def test_phase_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            chirp_phase(np.zeros(3), 0.0)

    def test_frequency_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            instantaneous_frequency(np.zeros(3), 0.0)
