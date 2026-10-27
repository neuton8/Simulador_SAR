import math

import numpy as np
import pytest
import scipy.fft

from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.primitives.geometry.azimuth import doppler_centroid
from sar_sim.primitives.processing.transforms import (
    fourier_transform_axis,
    frequency_center_bin,
    inverse_fourier_transform_axis,
    padded_length,
    shifted_frequency_axis,
)
from sar_sim.primitives.signal.axes import frequency_axis
from sar_sim.primitives.signal.spectrum import fourier_transform


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _signal(shape, seed=0):
    rng = np.random.default_rng(seed)
    return (rng.standard_normal(shape) + 1j * rng.standard_normal(shape)).astype(np.complex64)


def _reference_forward(x, fs, axis, length, kc):
    shape = list(x.shape)
    shape[axis] = length
    padded = np.zeros(shape, dtype=np.complex64)
    index = [slice(None)] * x.ndim
    index[axis] = slice(0, x.shape[axis])
    padded[tuple(index)] = x
    spectrum = np.fft.fftshift(
        scipy.fft.fft(np.fft.ifftshift(padded, axes=axis), axis=axis), axes=axis
    )
    return np.roll(spectrum, -kc, axis=axis) / fs


def _reference_inverse(spectrum, fs, axis, length, kc):
    signal = np.fft.fftshift(
        scipy.fft.ifft(np.fft.ifftshift(np.roll(spectrum, kc, axis=axis), axes=axis), axis=axis),
        axes=axis,
    )
    index = [slice(None)] * spectrum.ndim
    index[axis] = slice(0, length)
    return signal[tuple(index)] * fs


def _is_smooth(m):
    for p in (2, 3, 5, 7, 11):
        while m % p == 0:
            m //= p
    return m == 1


class TestPaddedLength:
    def test_defaults_values(self):
        assert padded_length(1231, True) == 2464
        assert padded_length(4591, True) == 9216

    def test_no_padding_keeps_length(self):
        assert padded_length(1231, False) == 1231

    def test_shortest_smooth_length_of_at_least_twice(self):
        for n in range(1, 201):
            result = padded_length(n, True)
            assert result >= 2 * n
            assert _is_smooth(result)
            assert not any(_is_smooth(m) for m in range(2 * n, result))

    def test_metadata(self):
        _check_metadata(padded_length)


class TestFrequencyCenterBin:
    def test_default_scene_doppler_centroid(self):
        centroid = doppler_centroid(250.0, math.radians(1.0), wavelength(9.4e9))
        assert frequency_center_bin(centroid, 600.0, 9216) == 4203

    def test_rounding(self):
        # 2.5 * 8 / 8 = 2.5 -> floor(3.0) = 3; -2.5 -> floor(-2.0) = -2
        assert frequency_center_bin(2.5, 8.0, 8) == 3
        assert frequency_center_bin(-2.5, 8.0, 8) == -2

    def test_zero(self):
        assert frequency_center_bin(0.0, 600.0, 9216) == 0

    def test_metadata(self):
        _check_metadata(frequency_center_bin)


class TestShiftedFrequencyAxis:
    def test_values(self):
        # (k + 3 - 4) * 8 / 8 for k = 0..7
        np.testing.assert_allclose(shifted_frequency_axis(8, 8.0, 3), [-1, 0, 1, 2, 3, 4, 5, 6])

    @pytest.mark.parametrize("n", [8, 9])
    def test_zero_center_bin_is_the_fftshift_axis(self, n):
        np.testing.assert_allclose(shifted_frequency_axis(n, 8.0, 0), frequency_axis(n, 8.0))

    def test_metadata(self):
        _check_metadata(shifted_frequency_axis)


class TestFourierTransformAxis:
    def test_shape_and_dtype(self):
        out = fourier_transform_axis(_signal((3, 5)), 4.0, 1, 12)
        assert out.shape == (3, 12)
        assert out.dtype == np.complex64

    @pytest.mark.parametrize("axis", [0, 1])
    def test_impulse_gives_a_phase_ramp(self, axis):
        n, length, fs, kc = 5, 12, 4.0, 2
        x = np.zeros((n, 3) if axis == 0 else (3, n))
        index = [slice(None)] * 2
        index[axis] = 1
        x[tuple(index)] = 1.0
        out = fourier_transform_axis(x, fs, axis, length, kc)
        f = shifted_frequency_axis(length, fs, kc)
        t0 = (1 - length // 2) / fs
        # impulse at n0 = 1 -> (1 / f_s) exp(-j 2 pi f_k t_n0)
        expected = np.exp(-2j * np.pi * f * t0) / fs
        got = out[:, 0] if axis == 0 else out[0, :]
        np.testing.assert_allclose(got, expected, atol=1e-6)

    def test_matches_fourier_transform(self):
        x = _signal(7)
        expected = fourier_transform(x, 3.0)
        out = fourier_transform_axis(x[None, :], 3.0, 1, 7)[0]
        np.testing.assert_allclose(out, expected, atol=1e-5 * np.abs(expected).max())

    @pytest.mark.parametrize("shape", [(7, 10), (10, 7), (1, 3)])
    @pytest.mark.parametrize("axis", [0, 1])
    @pytest.mark.parametrize("extra", [0, 1, 4, 9])
    @pytest.mark.parametrize("kc", [0, -3, 5, 40])
    def test_matches_the_shift_formula(self, shape, axis, extra, kc):
        x = _signal(shape)
        length = shape[axis] + extra
        ref = _reference_forward(x, 8.0, axis, length, kc)
        out = fourier_transform_axis(x, 8.0, axis, length, kc)
        assert out.dtype == np.complex64
        np.testing.assert_allclose(out, ref, rtol=0, atol=1e-6 * np.abs(ref).max())

    def test_real_input(self):
        x = np.arange(12.0).reshape(3, 4)
        ref = _reference_forward(x, 2.0, 1, 9, 2)
        out = fourier_transform_axis(x, 2.0, 1, 9, 2)
        assert out.dtype == np.complex64
        np.testing.assert_allclose(out, ref, rtol=0, atol=1e-6 * np.abs(ref).max())

    def test_input_is_not_modified(self):
        x = _signal((4, 6))
        copy = x.copy()
        fourier_transform_axis(x, 2.0, 1, 12, 3)
        np.testing.assert_array_equal(x, copy)

    def test_metadata(self):
        _check_metadata(fourier_transform_axis)


class TestInverseFourierTransformAxis:
    @pytest.mark.parametrize("shape", [(7, 10), (10, 7)])
    @pytest.mark.parametrize("axis", [0, 1])
    @pytest.mark.parametrize("extra", [0, 3])
    @pytest.mark.parametrize("kc", [0, -3, 5])
    def test_round_trip(self, shape, axis, extra, kc):
        x = _signal(shape)
        n = shape[axis]
        length = n + extra if extra == 0 else 2 * n + extra
        spectrum = fourier_transform_axis(x, 8.0, axis, length, kc)
        back = inverse_fourier_transform_axis(spectrum, 8.0, axis, n, kc)
        assert back.shape == shape
        np.testing.assert_allclose(back, x, atol=1e-5 * np.abs(x).max())

    def test_output_is_cropped_to_length(self):
        out = inverse_fourier_transform_axis(_signal((2, 12)), 4.0, 1, 5)
        assert out.shape == (2, 5)
        assert out.dtype == np.complex64

    @pytest.mark.parametrize("n", [1, 7, 8, 12])
    @pytest.mark.parametrize("axis", [0, 1])
    @pytest.mark.parametrize("kc", [0, -3, 5, 40])
    @pytest.mark.parametrize("dtype", [np.complex64, np.complex128])
    def test_matches_the_shift_formula(self, n, axis, kc, dtype):
        shape = (n, 3) if axis == 0 else (3, n)
        s = _signal(shape).astype(dtype)
        for length in sorted({1, max(1, n // 2), n // 2 + 1 if n > 1 else 1, n}):
            ref = _reference_inverse(s, 8.0, axis, length, kc)
            out = inverse_fourier_transform_axis(s, 8.0, axis, length, kc)
            assert out.dtype == np.complex64
            np.testing.assert_allclose(out, ref, rtol=0, atol=1e-6 * np.abs(ref).max())

    def test_input_is_not_modified(self):
        s = _signal((4, 12))
        copy = s.copy()
        inverse_fourier_transform_axis(s, 2.0, 1, 5, 3)
        np.testing.assert_array_equal(s, copy)

    def test_metadata(self):
        _check_metadata(inverse_fourier_transform_axis)


class TestValidation:
    def test_padded_length_needs_a_sample(self):
        with pytest.raises(ValueError, match="num_samples"):
            padded_length(0, True)

    def test_center_bin_needs_a_finite_frequency(self):
        with pytest.raises(ValueError, match="center_frequency"):
            frequency_center_bin(float("nan"), 600.0, 8)

    def test_center_bin_needs_a_positive_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            frequency_center_bin(1.0, 0.0, 8)

    def test_center_bin_needs_samples(self):
        with pytest.raises(ValueError, match="num_samples"):
            frequency_center_bin(1.0, 600.0, 0)

    def test_axis_needs_samples(self):
        with pytest.raises(ValueError, match="num_samples"):
            shifted_frequency_axis(0, 8.0, 0)

    def test_axis_needs_a_positive_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            shifted_frequency_axis(8, -1.0, 0)

    def test_forward_rejects_empty_input(self):
        with pytest.raises(ValueError, match="empty"):
            fourier_transform_axis(np.zeros((0, 3)), 1.0, 0, 4)

    def test_forward_rejects_a_bad_axis(self):
        with pytest.raises(ValueError, match="axis"):
            fourier_transform_axis(np.ones((2, 3)), 1.0, 2, 4)

    def test_forward_rejects_a_bad_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            fourier_transform_axis(np.ones((2, 3)), 0.0, 1, 4)

    def test_forward_rejects_a_short_length(self):
        with pytest.raises(ValueError, match="length"):
            fourier_transform_axis(np.ones((2, 3)), 1.0, 1, 2)

    def test_inverse_rejects_a_zero_length(self):
        with pytest.raises(ValueError, match="length"):
            inverse_fourier_transform_axis(np.ones((2, 4)), 1.0, 1, 0)

    def test_inverse_rejects_a_long_length(self):
        with pytest.raises(ValueError, match="length"):
            inverse_fourier_transform_axis(np.ones((2, 4)), 1.0, 1, 5)


def test_scipy_is_the_fast_length_source():
    assert scipy.fft.next_fast_len(2462) == 2464
