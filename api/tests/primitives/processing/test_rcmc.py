import numpy as np
import pytest

from sar_sim.primitives.processing.rcmc import (
    migration_samples,
    range_cell_migration,
    sinc_interpolation,
)

C = 299_792_458.0
LAM = C / 9.4e9


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "processing"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _x(rows=4, cols=64):
    rng = np.random.default_rng(0)
    return (rng.standard_normal((rows, cols)) + 1j * rng.standard_normal((rows, cols))).astype(
        np.complex64
    )


class TestRangeCellMigration:
    def test_hand_value(self):
        # lambda^2 R0 f^2 / (8 V^2) = 0.0318928^2 * 29957.443 * 273.61^2 / (8 * 250^2)
        assert range_cell_migration(273.61, 29957.443, LAM, 250.0) == pytest.approx(
            4.562306, rel=1e-6
        )

    def test_broadcast_shape(self):
        out = range_cell_migration(np.ones((3, 1)), np.ones(4) * 1e4, LAM, 250.0)
        assert out.shape == (3, 4)

    def test_scaling(self):
        base = range_cell_migration(100.0, 1e4, LAM, 250.0)
        assert range_cell_migration(0.0, 1e4, LAM, 250.0) == 0.0
        assert range_cell_migration(200.0, 1e4, LAM, 250.0) == pytest.approx(4 * base)
        assert range_cell_migration(100.0, 2e4, LAM, 250.0) == pytest.approx(2 * base)

    def test_metadata(self):
        _check_metadata(range_cell_migration)


class TestMigrationSamples:
    def test_one_cell(self):
        assert migration_samples(C / (2 * 120e6), 120e6) == pytest.approx(1.0, rel=1e-12)

    def test_shape_is_kept(self):
        assert migration_samples(np.ones((2, 3)), 120e6).shape == (2, 3)

    def test_metadata(self):
        _check_metadata(migration_samples)


class TestSincInterpolation:
    def test_shape_and_dtype(self):
        out = sinc_interpolation(_x(), np.zeros((4, 64)))
        assert out.shape == (4, 64)
        assert out.dtype == np.complex64

    def test_zero_shift_is_identity(self):
        x = _x()
        np.testing.assert_allclose(sinc_interpolation(x, np.zeros((4, 64))), x, atol=1e-6)

    def test_integer_shifts(self):
        x = _x()
        up = sinc_interpolation(x, np.full((4, 64), 3.0))
        np.testing.assert_allclose(up[:, :61], x[:, 3:], atol=1e-6)
        np.testing.assert_allclose(up[:, 61:], 0.0, atol=1e-6)
        down = sinc_interpolation(x, np.full((4, 64), -2.0))
        np.testing.assert_allclose(down[:, 2:], x[:, :-2], atol=1e-6)
        np.testing.assert_allclose(down[:, :2], 0.0, atol=1e-6)

    def test_outside_the_array_is_zero(self):
        x = _x()
        np.testing.assert_allclose(sinc_interpolation(x, np.full((4, 64), 64.0)), 0.0, atol=1e-6)
        np.testing.assert_allclose(sinc_interpolation(x, np.full((4, 64), -70.0)), 0.0, atol=1e-6)

    def test_each_row_has_its_own_shift(self):
        x = _x()
        shift = np.tile(np.arange(4.0)[:, None], (1, 64))
        out = sinc_interpolation(x, shift)
        for k in range(4):
            np.testing.assert_allclose(out[k, : 64 - k], x[k, k:], atol=1e-6)

    @pytest.mark.parametrize("nu", [0.05, 0.25])
    def test_half_sample_shift_of_a_tone(self, nu):
        n = np.arange(64)
        x = np.exp(2j * np.pi * nu * n)[None, :]
        out = sinc_interpolation(x, np.full((1, 64), 0.5))
        expected = np.exp(2j * np.pi * nu * (n + 0.5))
        assert np.abs(out[0, 8:56] - expected[8:56]).max() < 0.03

    def test_metadata(self):
        _check_metadata(sinc_interpolation)


class TestValidation:
    def test_x_must_be_2d(self):
        with pytest.raises(ValueError, match="2D"):
            sinc_interpolation(np.ones(4), np.zeros(4))

    def test_shift_shape(self):
        with pytest.raises(ValueError, match="shape"):
            sinc_interpolation(_x(), np.zeros((4, 63)))

    def test_shift_finite(self):
        shift = np.zeros((4, 64))
        shift[0, 0] = np.nan
        with pytest.raises(ValueError, match="finite"):
            sinc_interpolation(_x(), shift)

    @pytest.mark.parametrize("taps", [7, 0])
    def test_taps(self, taps):
        with pytest.raises(ValueError, match="taps"):
            sinc_interpolation(_x(), np.zeros((4, 64)), taps=taps)

    def test_beta(self):
        with pytest.raises(ValueError, match="beta"):
            sinc_interpolation(_x(), np.zeros((4, 64)), beta=-1.0)

    def test_migration_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            range_cell_migration(1.0, 0.0, LAM, 250.0)

    def test_migration_frequency_nan(self):
        with pytest.raises(ValueError, match="doppler_frequency"):
            range_cell_migration(np.nan, 1e4, LAM, 250.0)

    def test_migration_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            range_cell_migration(1.0, 1e4, 0.0, 250.0)

    def test_migration_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            range_cell_migration(1.0, 1e4, LAM, 0.0)

    def test_samples_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            migration_samples(1.0, 0.0)

    def test_samples_nan(self):
        with pytest.raises(ValueError, match="range_migration"):
            migration_samples(np.nan, 120e6)
