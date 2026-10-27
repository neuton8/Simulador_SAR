import math

import numpy as np
import pytest

from sar_sim.primitives.geometry.acquisition import closest_approach_range
from sar_sim.primitives.geometry.azimuth import doppler_bandwidth
from sar_sim.primitives.processing.squint import (
    ROW_BLOCK,
    _sine_instantaneous,
    range_walk_correction,
    squint_corrected_azimuth_matched_filter,
    squint_corrected_closest_range,
    squint_corrected_position,
    squint_corrected_range_migration,
)
from sar_sim.primitives.processing.transforms import (
    fourier_transform_axis,
    inverse_fourier_transform_axis,
    shifted_frequency_axis,
)

C = 299_792_458.0
LAM = C / 9.4e9
SQ = math.radians(1.0)
R0C = closest_approach_range(10e3, math.radians(70.5))


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "processing"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestRangeWalkCorrection:
    def test_identity_at_squint_zero(self):
        x = (np.arange(12).reshape(3, 4) + 1j).astype(np.complex64)
        f = np.array([-2e6, -1e6, 0.0, 1e6])
        eta = np.array([-1.0, 0.0, 1.0])
        out = range_walk_correction(x, f, eta, 9.4e9, 250.0, 0.0, 0.0)
        assert np.array_equal(out, x)
        assert out.dtype == np.complex64
        assert out.shape == (3, 4)

    def test_phase_value(self):
        f = np.array([-1e6, 0.0, 1e6])
        eta = np.array([0.0, 0.5])
        out = range_walk_correction(np.ones((2, 3)), f, eta, 5e9, 100.0, 0.1, 0.0)
        expected = np.exp(-1j * 4 * np.pi * (5e9 + f) * 100.0 * math.sin(0.1) * eta[:, None] / C)
        assert np.all(np.abs(np.angle(out * np.conj(expected))) < 1e-5)
        assert np.angle(out[1]) == pytest.approx([-2.95885, 3.11510, 2.90586], abs=1e-4)

    def test_reference_row_unchanged(self):
        x = (np.arange(6).reshape(2, 3) + 1j).astype(np.complex64)
        out = range_walk_correction(
            x, np.array([-1e6, 0.0, 1e6]), np.array([0.2, 0.7]), 5e9, 100.0, 0.1, 0.7
        )
        assert np.allclose(out[1], x[1], atol=1e-6)

    def test_removes_the_centroid(self):
        eta = np.arange(64) / 600
        fdc = 2 * 250 * math.sin(SQ) / LAM
        assert fdc == pytest.approx(273.61, abs=0.01)
        x = np.exp(2j * np.pi * fdc * eta)[:, None]
        out = range_walk_correction(x, np.array([0.0]), eta, 9.4e9, 250.0, SQ, 0.0)
        assert np.allclose(out, 1, atol=1e-5)

    def test_metadata(self):
        _check_metadata(range_walk_correction)


class TestSquintCorrectedClosestRange:
    def test_squint_zero_returns_the_input(self):
        r = np.array([1e4, 2e4])
        assert np.array_equal(squint_corrected_closest_range(r, R0C, 0.0), r)

    def test_scene_centre(self):
        assert squint_corrected_closest_range(R0C / math.cos(SQ), R0C, SQ) == pytest.approx(
            R0C, rel=1e-12
        )

    def test_hand_value(self):
        assert squint_corrected_closest_range(30000.0, R0C, SQ) == pytest.approx(
            29995.44242876652, rel=1e-12
        )

    def test_inverts_the_position(self):
        _, r_w = squint_corrected_position(0.0, 31000.0, R0C, SQ)
        assert squint_corrected_closest_range(r_w, R0C, SQ) == pytest.approx(31000.0, rel=1e-12)

    def test_shape(self):
        assert squint_corrected_closest_range(np.full((3, 2), 3e4), R0C, SQ).shape == (3, 2)

    def test_metadata(self):
        _check_metadata(squint_corrected_closest_range)


class TestSquintCorrectedPosition:
    def test_scene_centre(self):
        x_w, r_w = squint_corrected_position(0.0, R0C, R0C, SQ)
        assert x_w == pytest.approx(-522.9091148182036, rel=1e-12)
        assert r_w == pytest.approx(29962.006483020865, rel=1e-12)

    def test_along_track_offset(self):
        x_w, r_w = squint_corrected_position(300.0, R0C, R0C, SQ)
        assert x_w == pytest.approx(-222.90911481820365, rel=1e-12)
        assert r_w == pytest.approx(29967.24220495205, rel=1e-12)

    def test_off_centre(self):
        x_w, r_w = squint_corrected_position(-300.0, 31000.0, R0C, SQ)
        assert x_w == pytest.approx(-841.1070127747452, rel=1e-12)
        assert r_w == pytest.approx(30999.16885031851, rel=1e-12)

    def test_squint_zero(self):
        assert squint_corrected_position(12.0, 3e4, R0C, 0.0) == (12.0, 3e4)

    def test_python_floats(self):
        x_w, r_w = squint_corrected_position(0.0, R0C, R0C, SQ)
        assert type(x_w) is float and type(r_w) is float

    def test_metadata(self):
        _check_metadata(squint_corrected_position)


class TestSquintCorrectedRangeMigration:
    def test_zero_at_zero_hz(self):
        assert squint_corrected_range_migration(0.0, 3e4, LAM, 250.0, SQ) == pytest.approx(
            0.0, abs=1e-9
        )

    def test_band_edges_of_the_default_scene(self):
        band = doppler_bandwidth(250.0, SQ, 1.0)
        assert band == pytest.approx(442.93252895428134)
        up = squint_corrected_range_migration(band / 2, 29957.443, LAM, 250.0, SQ)
        down = squint_corrected_range_migration(-band / 2, 29957.443, LAM, 250.0, SQ)
        assert up == pytest.approx(2.9923566648, rel=1e-6)
        assert down == pytest.approx(2.9894058482, rel=1e-6)

    def test_parabolic_limit(self):
        got = squint_corrected_range_migration(1.0, 29957.443, LAM, 250.0, SQ)
        assert got == pytest.approx(6.0970512e-5, rel=1e-6)
        parabolic = LAM**2 * 29957.443 / (8 * 250**2 * math.cos(SQ) ** 3)
        assert got == pytest.approx(parabolic, rel=1e-4)

    def test_squint_zero_is_hyperbolic(self):
        got = squint_corrected_range_migration(100.0, 1e4, 0.032, 250.0, 0.0)
        assert got == pytest.approx(
            1e4 * (1 / math.sqrt(1 - (0.032 * 100 / 500) ** 2) - 1), rel=1e-12
        )
        assert got == pytest.approx(0.20480629167, rel=1e-9)

    def test_table_5_squint(self):
        got = squint_corrected_range_migration(
            73.805 / 2, 18460.1226, C / 5.3e9, 150.0, math.radians(22.8)
        )
        assert got == pytest.approx(0.5740452, rel=1e-5)

    def test_broadcast(self):
        f = np.linspace(-100, 100, 5)
        r0 = np.array([1e4, 2e4, 3e4])
        got = squint_corrected_range_migration(f[:, None], r0[None, :], LAM, 250.0, SQ)
        assert got.shape == (5, 3)

    def test_metadata(self):
        _check_metadata(squint_corrected_range_migration)


class TestSquintCorrectedAzimuthMatchedFilter:
    def test_shape_dtype_and_magnitude(self):
        f = np.linspace(-200, 200, 9)
        w = np.hanning(9)
        h = squint_corrected_azimuth_matched_filter(f, np.array([2e4, 3e4]), LAM, 250.0, SQ, w)
        assert h.shape == (9, 2)
        assert h.dtype == np.complex64
        assert np.allclose(np.abs(h), w[:, None], rtol=1e-6)
        assert np.allclose(h[4], w[4])

    def test_matches_the_closed_form_across_row_blocks(self):
        n = 2 * ROW_BLOCK + 3
        f = np.linspace(-300.0, 300.0, n) + 10.0
        r0 = np.array([2.9e4, 3.0e4, 3.1e4])
        w = np.random.default_rng(4).uniform(0.5, 1.0, n)
        v = 250.0
        sine = _sine_instantaneous(f, LAM, v, SQ)
        bracket = np.sqrt(1 - sine**2) - math.cos(SQ) + LAM * f * math.tan(SQ) / (2 * v)
        expected = w[:, None] * np.exp(1j * 4 * np.pi * r0[None, :] * bracket[:, None] / LAM)
        h = squint_corrected_azimuth_matched_filter(f, r0, LAM, v, SQ, w)
        assert h.dtype == np.complex64
        np.testing.assert_allclose(h, expected, rtol=0, atol=1e-6)

    def test_quadratic_limit(self):
        f = np.linspace(-5, 5, 11)
        h = squint_corrected_azimuth_matched_filter(f, np.array([R0C]), LAM, 250.0, SQ, np.ones(11))
        ka = 2 * 250**2 * math.cos(SQ) ** 3 / (LAM * R0C)
        assert np.max(np.abs(np.angle(h[:, 0]) + np.pi * f**2 / ka)) < 1e-4

    def test_squint_zero_equals_hyperbolic(self):
        f = np.linspace(-20, 20, 9)
        r0 = np.array([1e4])
        h = squint_corrected_azimuth_matched_filter(f, r0, 0.032, 250.0, 0.0, np.ones(9))
        expected = 4 * np.pi * 1e4 * (np.sqrt(1 - (0.032 * f / 500) ** 2) - 1) / 0.032
        assert np.allclose(h[:, 0], np.exp(1j * expected), atol=1e-6)

    def test_focuses_at_the_beam_centre(self):
        r0, lam, v, th, prf, n = 1e4, 0.032, 250.0, math.radians(5), 2000.0, 4096
        eta_c = -r0 * math.tan(th) / v
        eta = (np.arange(n) - n // 2) / prf + eta_c
        s = np.exp(
            -1j
            * 4
            * np.pi
            / lam
            * (np.sqrt(r0**2 + v**2 * eta**2) + v * math.sin(th) * (eta - eta_c))
        )
        spec = fourier_transform_axis(s[:, None], prf, 0, n)
        f = shifted_frequency_axis(n, prf, 0)
        h = squint_corrected_azimuth_matched_filter(f, np.array([r0]), lam, v, th, np.ones(n))
        y = inverse_fourier_transform_axis(spec * h, prf, 0, n)
        assert int(np.argmax(np.abs(y[:, 0]))) == 2048

    def test_metadata(self):
        _check_metadata(squint_corrected_azimuth_matched_filter)


class TestValidation:
    X = np.ones((2, 3))
    F = np.zeros(3)
    ETA = np.zeros(2)

    def _walk(self, **kw):
        args = dict(
            spectrum=self.X,
            range_frequency=self.F,
            slow_time=self.ETA,
            carrier_frequency=9.4e9,
            velocity=250.0,
            squint=SQ,
            reference_time=0.0,
        )
        args.update(kw)
        return range_walk_correction(**args)

    def test_walk_spectrum_1d(self):
        with pytest.raises(ValueError, match="non-empty 2D"):
            self._walk(spectrum=np.ones(3))

    def test_walk_range_frequency_shape(self):
        with pytest.raises(ValueError, match="range_frequency must have shape"):
            self._walk(range_frequency=np.zeros(4))

    def test_walk_slow_time_shape(self):
        with pytest.raises(ValueError, match="slow_time must have shape"):
            self._walk(slow_time=np.zeros(3))

    def test_walk_non_finite_frequency(self):
        with pytest.raises(ValueError, match="range_frequency must be finite"):
            self._walk(range_frequency=np.array([0.0, np.nan, 0.0]))

    def test_walk_non_finite_time(self):
        with pytest.raises(ValueError, match="slow_time must be finite"):
            self._walk(slow_time=np.array([0.0, np.inf]))

    def test_walk_carrier(self):
        with pytest.raises(ValueError, match="carrier_frequency"):
            self._walk(carrier_frequency=0.0)

    def test_walk_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            self._walk(velocity=0.0)

    def test_walk_squint(self):
        with pytest.raises(ValueError, match="squint"):
            self._walk(squint=math.pi / 2)

    def test_walk_reference_time(self):
        with pytest.raises(ValueError, match="reference_time must be finite"):
            self._walk(reference_time=float("nan"))

    @pytest.mark.parametrize("slant", [0.0, -1.0, float("nan")])
    def test_closest_range_slant(self, slant):
        with pytest.raises(ValueError, match="slant_range"):
            squint_corrected_closest_range(slant, R0C, SQ)

    def test_closest_range_scene(self):
        with pytest.raises(ValueError, match="scene_closest_range"):
            squint_corrected_closest_range(3e4, 0.0, SQ)

    def test_closest_range_squint(self):
        with pytest.raises(ValueError, match="squint"):
            squint_corrected_closest_range(3e4, R0C, math.pi / 2)

    def test_position_along_track(self):
        with pytest.raises(ValueError, match="along_track"):
            squint_corrected_position(float("nan"), R0C, R0C, SQ)

    def test_position_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            squint_corrected_position(0.0, 0.0, R0C, SQ)

    def test_migration_frequency(self):
        with pytest.raises(ValueError, match="doppler_frequency"):
            squint_corrected_range_migration(float("inf"), 1e4, LAM, 250.0, SQ)

    def test_migration_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            squint_corrected_range_migration(0.0, 0.0, LAM, 250.0, SQ)

    def test_migration_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            squint_corrected_range_migration(0.0, 1e4, 0.0, 250.0, SQ)

    def test_migration_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            squint_corrected_range_migration(0.0, 1e4, LAM, 0.0, SQ)

    def test_migration_beyond_the_unit_sine(self):
        with pytest.raises(ValueError, match="must be < 1"):
            squint_corrected_range_migration(1e5, 1e4, 0.032, 250.0, 0.0)

    def test_filter_2d_frequency(self):
        with pytest.raises(ValueError, match="doppler_frequency"):
            squint_corrected_azimuth_matched_filter(
                np.zeros((2, 2)), np.array([1e4]), LAM, 250.0, SQ, np.ones(2)
            )

    def test_filter_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            squint_corrected_azimuth_matched_filter(
                np.zeros(2), np.array([0.0]), LAM, 250.0, SQ, np.ones(2)
            )

    def test_filter_window_shape(self):
        with pytest.raises(ValueError, match="window"):
            squint_corrected_azimuth_matched_filter(
                np.zeros(2), np.array([1e4]), LAM, 250.0, SQ, np.ones(3)
            )

    def test_filter_beyond_the_unit_sine(self):
        with pytest.raises(ValueError, match="must be < 1"):
            squint_corrected_azimuth_matched_filter(
                np.array([1e5]), np.array([1e4]), 0.032, 250.0, 0.0, np.ones(1)
            )
