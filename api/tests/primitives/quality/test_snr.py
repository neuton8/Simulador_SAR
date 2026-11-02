import math

import numpy as np
import pytest

from sar_sim.primitives.quality.snr import measured_image_snr, noise_floor


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "quality"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _gaussian(power: float, size: int = 200_000, seed: int = 1) -> np.ndarray:
    """Circular complex Gaussian samples of mean power ``power``."""
    rng = np.random.default_rng(seed)
    return (rng.standard_normal(size) + 1j * rng.standard_normal(size)) * math.sqrt(power / 2)


class TestNoiseFloor:
    def test_analytic_value(self):
        # |s|^2 = [1, 2, 3], median 2, so N = 2 / ln 2 = 2.8853901
        samples = np.array([1.0, 1.4142136, 1.7320508])
        assert noise_floor(samples) == pytest.approx(2.8853901, rel=1e-6)

    def test_gaussian_noise(self):
        assert noise_floor(_gaussian(2.5)) == pytest.approx(2.5, rel=0.02)

    def test_outliers_barely_move_it(self):
        samples = _gaussian(2.5)
        samples[::100] *= 1e3  # 1 % bright samples
        assert noise_floor(samples) == pytest.approx(2.5, rel=0.03)

    def test_2d_input_returns_float(self):
        result = noise_floor(_gaussian(1.0, size=400).reshape(20, 20))
        assert isinstance(result, float)

    def test_metadata(self):
        _check_metadata(noise_floor)


class TestMeasuredImageSnr:
    def test_ratio_of_one_hundred(self):
        # (101 - 1) / 1 = 100, so 10 log10(100) = 20 dB
        assert measured_image_snr(101.0, 1.0) == pytest.approx(20.0, abs=1e-12)

    def test_peak_twice_the_floor(self):
        # (2 - 1) / 1 = 1, so 0 dB
        assert measured_image_snr(2.0, 1.0) == pytest.approx(0.0, abs=1e-12)

    def test_metadata(self):
        _check_metadata(measured_image_snr)


class TestValidation:
    def test_empty_samples(self):
        with pytest.raises(ValueError, match="at least one"):
            noise_floor(np.array([]))

    def test_non_finite_sample(self):
        with pytest.raises(ValueError, match="finite"):
            noise_floor(np.array([1.0, np.nan]))

    @pytest.mark.parametrize("floor", [0.0, -1.0, math.inf])
    def test_bad_floor(self, floor):
        with pytest.raises(ValueError, match="floor_power"):
            measured_image_snr(10.0, floor)

    def test_peak_equal_to_floor(self):
        with pytest.raises(ValueError, match="peak_power"):
            measured_image_snr(1.0, 1.0)

    def test_nan_peak(self):
        with pytest.raises(ValueError, match="peak_power"):
            measured_image_snr(math.nan, 1.0)
