import numpy as np
import pytest

from sar_sim.primitives.processing.backprojection import backprojection_sum, sinc_interpolate_at
from sar_sim.primitives.processing.rcmc import sinc_interpolation

WAVELENGTH = 0.03
RANGE = 1000.0


def _check_metadata(fn, name):
    meta = fn.__primitive__
    assert meta.name == name
    assert meta.group == "processing"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestSincInterpolateAt:
    def test_integer_positions_return_the_samples(self):
        # S6.1: a ramp read at integer positions gives back the samples
        lines = np.arange(32).astype(complex)[None, :]
        out = sinc_interpolate_at(lines, np.array([[5.0, 10.0, 20.0]]))
        assert out.shape == (1, 3)
        assert out.dtype == np.complex64
        np.testing.assert_allclose(out, [[5.0, 10.0, 20.0]], atol=1e-6)

    def test_tone_at_fractional_positions(self):
        # S6.2: a 0.2 cycles/sample tone read at fractional positions follows the tone
        n = np.arange(256)
        lines = np.exp(2j * np.pi * 0.2 * n)[None, :]
        p = np.array([100.25, 128.5, 150.75])
        out = sinc_interpolate_at(lines, p[None, :])
        assert np.max(np.abs(out[0] - np.exp(2j * np.pi * 0.2 * p))) <= 1.5e-2

    def test_outside_the_line_is_zero(self):
        # S6.3: positions below 0 and above N - 1 read nothing
        lines = np.exp(2j * np.pi * 0.2 * np.arange(256))[None, :]
        out = sinc_interpolate_at(lines, np.array([[-10.0, 300.0]]))
        np.testing.assert_array_equal(out, np.zeros((1, 2), dtype=complex))

    def test_matches_sinc_interpolation_with_a_constant_shift(self):
        # S6.4: positions j + 0.37 equal the RCMC interpolation with shift 0.37
        rng = np.random.default_rng(0)
        line = rng.standard_normal(64) + 1j * rng.standard_normal(64)
        j = np.arange(8, 56)
        out = sinc_interpolate_at(line[None, :], (j + 0.37)[None, :])
        expected = sinc_interpolation(line[None, :], np.full((1, 64), 0.37))[0, 8:56]
        np.testing.assert_allclose(out[0], expected, atol=1e-6)

    def test_metadata(self):
        _check_metadata(sinc_interpolate_at, "sinc_interpolate_at")


class TestBackprojectionSum:
    def test_pulses_in_phase_add(self):
        # S7.1: 10 unit pulses at the same range sum to 10 exp(j 4 pi R / lambda)
        samples = np.ones((10, 1), dtype=complex)
        ranges = np.full((10, 1), RANGE)
        out = backprojection_sum(samples, ranges, np.ones((10, 1)), WAVELENGTH, 1.0)
        assert out.shape == (1,)
        assert out.dtype == np.complex64
        expected = 10 * np.exp(1j * 4 * np.pi * RANGE / WAVELENGTH)
        np.testing.assert_allclose(out, [expected], rtol=1e-5)

    def test_pulses_in_antiphase_cancel(self):
        # S7.2: ranges R and R + lambda/4 differ by pi in phase, so the sum is 0
        samples = np.ones((2, 1), dtype=complex)
        ranges = np.array([[RANGE], [RANGE + WAVELENGTH / 4]])
        out = backprojection_sum(samples, ranges, np.ones((2, 1)), WAVELENGTH, 1.0)
        np.testing.assert_allclose(out, [0.0], atol=1e-5)

    def test_zero_weights_drop_the_pulses(self):
        # S7.3: weights [0, 1, 1, 0] keep two of the four pulses
        samples = np.ones((4, 1), dtype=complex)
        ranges = np.full((4, 1), RANGE)
        weights = np.array([[0.0], [1.0], [1.0], [0.0]])
        out = backprojection_sum(samples, ranges, weights, WAVELENGTH, 1.0)
        expected = 2 * np.exp(1j * 4 * np.pi * RANGE / WAVELENGTH)
        np.testing.assert_allclose(out, [expected], rtol=1e-5)

    def test_gain_scales_the_sum(self):
        # S7.4: gain 0.5 on S7.1 gives 5 exp(j 4 pi R / lambda)
        samples = np.ones((10, 1), dtype=complex)
        ranges = np.full((10, 1), RANGE)
        out = backprojection_sum(samples, ranges, np.ones((10, 1)), WAVELENGTH, 0.5)
        expected = 5 * np.exp(1j * 4 * np.pi * RANGE / WAVELENGTH)
        np.testing.assert_allclose(out, [expected], rtol=1e-5)

    def test_metadata(self):
        _check_metadata(backprojection_sum, "backprojection_sum")


def _sum_args(**overrides):
    args = {
        "samples": np.ones((3, 2), dtype=complex),
        "ranges": np.full((3, 2), RANGE),
        "weights": np.ones((3, 2)),
        "wavelength": WAVELENGTH,
        "gain": 1.0,
    }
    args.update(overrides)
    return args


class TestValidation:
    def test_interpolate_lines_not_2d(self):
        with pytest.raises(ValueError, match="lines"):
            sinc_interpolate_at(np.ones(8), np.ones((1, 2)))

    def test_interpolate_lines_empty(self):
        with pytest.raises(ValueError, match="lines"):
            sinc_interpolate_at(np.ones((1, 0)), np.ones((1, 2)))

    def test_interpolate_positions_not_2d(self):
        with pytest.raises(ValueError, match="positions"):
            sinc_interpolate_at(np.ones((1, 8)), np.ones(2))

    def test_interpolate_positions_rows(self):
        with pytest.raises(ValueError, match="positions"):
            sinc_interpolate_at(np.ones((2, 8)), np.ones((3, 2)))

    def test_interpolate_positions_not_finite(self):
        with pytest.raises(ValueError, match="positions"):
            sinc_interpolate_at(np.ones((1, 8)), np.array([[1.0, np.nan]]))

    def test_interpolate_taps_odd(self):
        with pytest.raises(ValueError, match="taps"):
            sinc_interpolate_at(np.ones((1, 8)), np.ones((1, 2)), taps=3)

    def test_interpolate_taps_below_2(self):
        with pytest.raises(ValueError, match="taps"):
            sinc_interpolate_at(np.ones((1, 8)), np.ones((1, 2)), taps=0)

    def test_interpolate_beta_negative(self):
        with pytest.raises(ValueError, match="beta"):
            sinc_interpolate_at(np.ones((1, 8)), np.ones((1, 2)), beta=-1.0)

    def test_sum_ranges_shape(self):
        with pytest.raises(ValueError, match="ranges"):
            backprojection_sum(**_sum_args(ranges=np.full((3, 3), RANGE)))

    def test_sum_weights_shape(self):
        with pytest.raises(ValueError, match="weights"):
            backprojection_sum(**_sum_args(weights=np.ones((2, 2))))

    def test_sum_samples_not_2d(self):
        with pytest.raises(ValueError, match="samples"):
            backprojection_sum(
                **_sum_args(samples=np.ones(3), ranges=np.full(3, RANGE), weights=np.ones(3))
            )

    def test_sum_empty(self):
        with pytest.raises(ValueError, match="samples"):
            backprojection_sum(
                **_sum_args(
                    samples=np.ones((0, 2)), ranges=np.ones((0, 2)), weights=np.ones((0, 2))
                )
            )

    def test_sum_ranges_not_finite(self):
        ranges = np.full((3, 2), RANGE)
        ranges[1, 1] = np.inf
        with pytest.raises(ValueError, match="ranges"):
            backprojection_sum(**_sum_args(ranges=ranges))

    def test_sum_weights_not_finite(self):
        weights = np.ones((3, 2))
        weights[0, 0] = np.nan
        with pytest.raises(ValueError, match="weights"):
            backprojection_sum(**_sum_args(weights=weights))

    @pytest.mark.parametrize("value", [0.0, -0.03, float("nan"), float("inf")])
    def test_sum_wavelength_not_positive_finite(self, value):
        with pytest.raises(ValueError, match="wavelength"):
            backprojection_sum(**_sum_args(wavelength=value))

    @pytest.mark.parametrize("value", [0.0, -1.0, float("nan"), float("inf")])
    def test_sum_gain_not_positive_finite(self, value):
        with pytest.raises(ValueError, match="gain"):
            backprojection_sum(**_sum_args(gain=value))
