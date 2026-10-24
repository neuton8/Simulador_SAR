import numpy as np
import pytest

from sar_sim.primitives.echo.sampling import sample_times
from sar_sim.primitives.quality.chip import (
    azimuth_demodulation,
    interpolated_chip,
    interpolated_chip_2d,
    peak_index,
)


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestPeakIndex:
    def test_1d(self):
        assert peak_index(np.array([0.1, -3.0, 2.0])) == (1,)

    def test_2d(self):
        x = np.zeros((4, 5), dtype=complex)
        x[2, 3] = 1j
        assert peak_index(x) == (2, 3)

    def test_returns_python_ints(self):
        assert all(type(i) is int for i in peak_index(np.arange(6).reshape(2, 3)))

    def test_metadata(self):
        _check_metadata(peak_index)


class TestInterpolatedChip:
    def test_axis_and_shape(self):
        t = np.arange(64) * 0.25
        size, factor, center = 32, 8, 30
        axis, up = interpolated_chip(t, np.zeros(64), center, size, factor)
        assert up.shape == axis.shape == (size * factor,)
        assert axis[0] == pytest.approx(t[center - size // 2])
        assert axis[1] - axis[0] == pytest.approx(0.25 / factor)

    def test_on_grid_samples_exact_for_periodic_chip(self):
        size, factor = 32, 4
        t = np.arange(64) * 0.25
        x = np.cos(2 * np.pi * 2 * np.arange(64) / size)  # exactly 2 cycles per 32 samples
        _, up = interpolated_chip(t, x, 32, size, factor)
        np.testing.assert_allclose(up[::factor], x[16:48], atol=1e-12)

    def test_metadata(self):
        _check_metadata(interpolated_chip)


class TestInterpolatedChip2D:
    def test_on_grid_samples_preserved(self):
        size, factor = 8, 4
        n = np.arange(16)
        image = np.outer(np.cos(2 * np.pi * n / size), np.cos(2 * np.pi * 2 * n / size))
        a0, a1, up = interpolated_chip_2d(n * 0.5, n * 2.0, image, (8, 8), size, factor)
        assert up.shape == (size * factor, size * factor)
        np.testing.assert_allclose(up[::factor, ::factor], image[4:12, 4:12], atol=1e-12)
        assert a0[0] == pytest.approx(0.5 * 4)
        assert a1[1] - a1[0] == pytest.approx(2.0 / factor)

    def test_metadata(self):
        _check_metadata(interpolated_chip_2d)


class TestValidation:
    def test_peak_index_empty(self):
        with pytest.raises(ValueError, match="empty"):
            peak_index(np.zeros(0))

    def test_chip_size(self):
        with pytest.raises(ValueError, match="size"):
            interpolated_chip(np.arange(64.0), np.zeros(64), 32, size=2)

    def test_chip_factor(self):
        with pytest.raises(ValueError, match="factor"):
            interpolated_chip(np.arange(64.0), np.zeros(64), 32, factor=0)

    def test_chip_length_mismatch(self):
        with pytest.raises(ValueError, match="equal length"):
            interpolated_chip(np.arange(10.0), np.zeros(64), 32)

    def test_chip_out_of_bounds(self):
        with pytest.raises(ValueError, match="does not fit"):
            interpolated_chip(np.arange(64.0), np.zeros(64), 5, size=32)

    def test_chip_2d_shape_mismatch(self):
        with pytest.raises(ValueError, match="must match axes"):
            interpolated_chip_2d(np.arange(4.0), np.arange(5.0), np.zeros((4, 4)), (2, 2), size=4)

    def test_chip_2d_size(self):
        with pytest.raises(ValueError, match="size"):
            interpolated_chip_2d(np.arange(8.0), np.arange(8.0), np.zeros((8, 8)), (4, 4), size=2)

    def test_chip_2d_factor(self):
        with pytest.raises(ValueError, match="factor"):
            interpolated_chip_2d(
                np.arange(8.0), np.arange(8.0), np.zeros((8, 8)), (4, 4), size=4, factor=0
            )

    def test_chip_2d_out_of_bounds_axis1(self):
        with pytest.raises(ValueError, match="axis 1"):
            interpolated_chip_2d(np.arange(8.0), np.arange(8.0), np.zeros((8, 8)), (4, 0), size=4)

    def test_chip_not_1d(self):
        with pytest.raises(ValueError, match="equal length"):
            interpolated_chip(np.zeros((8, 8)), np.zeros((8, 8)), 4, size=4)

    def test_chip_2d_out_of_bounds(self):
        with pytest.raises(ValueError, match="does not fit"):
            interpolated_chip_2d(np.arange(8.0), np.arange(8.0), np.zeros((8, 8)), (0, 4), size=4)


class TestAzimuthDemodulation:
    def test_removes_the_carrier(self):
        eta = sample_times(np.arange(8), -4, 600.0)
        x = np.exp(2j * np.pi * 273.61 * eta)[:, None] * np.ones((1, 3))
        out = azimuth_demodulation(x, eta, 273.61)
        assert out.shape == (8, 3)
        assert out.dtype == np.complex64
        np.testing.assert_allclose(out, 1.0, atol=1e-5)

    def test_metadata(self):
        _check_metadata(azimuth_demodulation)


class TestAzimuthDemodulationValidation:
    def test_x_must_be_2d(self):
        with pytest.raises(ValueError, match="2D"):
            azimuth_demodulation(np.ones(4), np.zeros(4), 1.0)

    def test_slow_time_length(self):
        with pytest.raises(ValueError, match="slow_time"):
            azimuth_demodulation(np.ones((8, 3)), np.zeros(7), 1.0)

    def test_centroid_finite(self):
        with pytest.raises(ValueError, match="doppler_centroid"):
            azimuth_demodulation(np.ones((8, 3)), np.zeros(8), np.nan)
