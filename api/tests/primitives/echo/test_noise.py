import math
import typing

import numpy as np
import pytest
import scipy.fft

from sar_sim.primitives.echo.noise import (
    MAX_NOISE_SEED,
    NOISE_DISTRIBUTIONS,
    NOISE_MODELS,
    complex_gaussian_noise,
    ideal_receiver_filter,
)
from sar_sim.schemas.processing import NoiseModel


def _line(seed, pulse, length):
    """Hand construction of one line: (x + jy) / sqrt(2) from the generator (seed, pulse)."""
    x = np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(pulse,))).standard_normal(
        (2, length)
    )
    return (x[0] + 1j * x[1]) / math.sqrt(2)


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "echo"
    assert meta.equation.strip()
    assert meta.symbols
    assert meta.params
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestComplexGaussianNoise:
    def test_shape_and_dtype(self):
        out = complex_gaussian_noise(7, [5, -2], 64)
        assert out.shape == (2, 64)
        assert out.dtype == np.complex128

    def test_matches_the_hand_construction(self):
        out = complex_gaussian_noise(7, [5, -2], 64)
        np.testing.assert_array_equal(out[0], _line(7, 5, 64))
        # A negative pulse wraps modulo 2^64
        np.testing.assert_array_equal(out[1], _line(7, 2**64 - 2, 64))

    def test_a_pulse_does_not_depend_on_the_others(self):
        both = complex_gaussian_noise(7, [5, -2], 64)
        alone = complex_gaussian_noise(7, [-2], 64)
        np.testing.assert_array_equal(both[1], alone[0])

    def test_seed_and_pulse_change_the_line(self):
        base = complex_gaussian_noise(7, [5], 64)[0]
        assert not np.allclose(base, complex_gaussian_noise(8, [5], 64)[0])
        assert not np.allclose(base, complex_gaussian_noise(7, [6], 64)[0])

    def test_statistics(self):
        # 200 x 4096 = 819 200 samples: every estimate below has a standard deviation of ~0.0011
        w = complex_gaussian_noise(3, np.arange(-100, 100), 4096)
        assert np.mean(np.abs(w) ** 2) == pytest.approx(1.0, abs=0.01)
        assert np.mean(w.real**2) == pytest.approx(0.5, abs=0.01)
        assert np.mean(w.imag**2) == pytest.approx(0.5, abs=0.01)
        assert abs(np.mean(w**2)) < 0.01  # circular
        assert abs(np.mean(w)) < 0.01
        assert abs(np.mean(w[:, 1:] * np.conj(w[:, :-1]))) < 0.01  # white

    def test_metadata(self):
        _check_metadata(complex_gaussian_noise)


class TestIdealReceiverFilter:
    def test_tones_inside_and_outside_the_band(self):
        # L = 12, f_s = 120 MHz, B = 105 MHz: the bins are 0, 10, ..., 50, -60, -50, ..., -10 MHz
        # and |f| <= 52.5 MHz keeps 11 of them (all but -60 MHz), so L_B = 11
        m = np.arange(12)
        tone = np.exp(2j * np.pi * 3 * m / 12)
        out = ideal_receiver_filter(tone, 105e6, 120e6)
        np.testing.assert_allclose(out, math.sqrt(12 / 11) * tone, atol=1e-12)
        # The (-1)^m tone sits at bin 6 (-60 MHz), outside the band
        out = ideal_receiver_filter((-1.0) ** m, 105e6, 120e6)
        np.testing.assert_allclose(out, 0, atol=1e-12)

    def test_shape_and_dtype(self):
        rng = np.random.default_rng(0)
        noise = rng.standard_normal((3, 16)) + 1j * rng.standard_normal((3, 16))
        out = ideal_receiver_filter(noise, 100e6, 120e6)
        assert out.shape == (3, 16)
        assert out.dtype == np.complex128
        np.testing.assert_allclose(ideal_receiver_filter(noise[1], 100e6, 120e6), out[1])

    def test_does_not_overwrite_the_input(self):
        noise = complex_gaussian_noise(1, [0], 32)
        before = noise.copy()
        ideal_receiver_filter(noise, 50e6, 120e6)
        np.testing.assert_array_equal(noise, before)

    def test_keeps_the_mean_power(self):
        out = ideal_receiver_filter(complex_gaussian_noise(3, np.arange(200), 4096), 100e6, 120e6)
        assert np.mean(np.abs(out) ** 2) == pytest.approx(1.0, abs=0.01)

    def test_out_of_band_bins_are_empty(self):
        out = ideal_receiver_filter(complex_gaussian_noise(3, np.arange(20), 4096), 100e6, 120e6)
        spectrum = np.abs(scipy.fft.fft(out, axis=-1))
        outside = np.abs(scipy.fft.fftfreq(4096, 1 / 120e6)) > 50e6
        assert outside.any()
        assert spectrum[:, outside].max() < 1e-9 * spectrum.max()

    def test_a_sampling_rate_below_the_bandwidth_changes_nothing(self):
        noise = complex_gaussian_noise(3, np.arange(4), 100)
        out = ideal_receiver_filter(noise, 200e6, 120e6)
        np.testing.assert_allclose(out, noise, atol=1e-12)

    def test_metadata(self):
        _check_metadata(ideal_receiver_filter)


class TestRegistry:
    def test_models(self):
        assert NOISE_MODELS == ("none", "gaussian")
        assert NOISE_DISTRIBUTIONS["gaussian"] is complex_gaussian_noise

    def test_schema_literal_matches_the_registry(self):
        assert typing.get_args(NoiseModel) == NOISE_MODELS


class TestValidation:
    def test_seed_below_range(self):
        with pytest.raises(ValueError, match="seed must lie in"):
            complex_gaussian_noise(-1, [0], 8)

    def test_seed_above_range(self):
        with pytest.raises(ValueError, match="seed must lie in"):
            complex_gaussian_noise(MAX_NOISE_SEED + 1, [0], 8)

    def test_pulses_not_1d(self):
        with pytest.raises(ValueError, match="non-empty 1D"):
            complex_gaussian_noise(0, [[1, 2]], 8)

    def test_pulses_empty(self):
        with pytest.raises(ValueError, match="non-empty 1D"):
            complex_gaussian_noise(0, [], 8)

    def test_pulses_not_integers(self):
        with pytest.raises(ValueError, match="integers"):
            complex_gaussian_noise(0, [1.5], 8)

    def test_length_below_one(self):
        with pytest.raises(ValueError, match="length must be >= 1"):
            complex_gaussian_noise(0, [0], 0)

    def test_bandwidth_not_positive(self):
        with pytest.raises(ValueError, match="bandwidth must be > 0"):
            ideal_receiver_filter(np.ones(8, complex), 0.0, 120e6)

    def test_sampling_rate_not_positive(self):
        with pytest.raises(ValueError, match="sampling_rate must be > 0"):
            ideal_receiver_filter(np.ones(8, complex), 100e6, 0.0)

    def test_noise_zero_dimensional(self):
        with pytest.raises(ValueError, match="non-empty last axis"):
            ideal_receiver_filter(np.complex128(1), 100e6, 120e6)

    def test_noise_without_samples(self):
        with pytest.raises(ValueError, match="non-empty last axis"):
            ideal_receiver_filter(np.zeros((3, 0), complex), 100e6, 120e6)
