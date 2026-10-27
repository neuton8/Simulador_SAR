import numpy as np
import pytest

from sar_sim.primitives.geometry.acquisition import range_equation, wavelength
from sar_sim.primitives.geometry.azimuth import azimuth_fm_rate
from sar_sim.primitives.processing.matched_filter import (
    ROW_BLOCK,
    analytic_matched_filter,
    azimuth_matched_filter,
    azimuth_matched_filtering,
    pulse_compression,
    quadratic_phase_error,
    quadratic_phase_error_filter,
    range_matched_filtering,
    replica_matched_filter,
)
from sar_sim.primitives.signal.axes import frequency_axis, time_axis
from sar_sim.primitives.signal.chirp import chirp
from sar_sim.primitives.signal.spectrum import fourier_transform, inverse_fourier_transform
from sar_sim.primitives.signal.window import kaiser_window, rectangular_window

T = 10e-6
K = 2e12
FS = 24e6
N = 512


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestPulseCompression:
    def test_unit_filter_is_identity(self):
        rng = np.random.default_rng(0)
        x = rng.standard_normal(64) + 1j * rng.standard_normal(64)
        out = pulse_compression(fourier_transform(x, FS), np.ones(64), FS)
        np.testing.assert_allclose(out, x, atol=1e-9)

    def test_rect_chirp_compression(self):
        t = time_axis(N, FS)
        s = chirp(t, T, K)
        ones = np.ones(N)
        h = replica_matched_filter(s, ones, FS)
        y = pulse_compression(fourier_transform(s, FS), h, FS)
        # Peak at the center index, value T (integral of |s|^2), zero phase.
        assert np.argmax(np.abs(y)) == N // 2
        assert np.abs(y[N // 2]) == pytest.approx(T, rel=1e-9)
        assert np.angle(y[N // 2]) == pytest.approx(0.0, abs=1e-9)

    def test_metadata(self):
        _check_metadata(pulse_compression)


class TestReplicaMatchedFilter:
    def test_centered_delta_with_unit_window(self):
        delta = np.zeros(N, dtype=complex)
        delta[N // 2] = 1.0
        # FT of a centered delta is the constant 1/fs, real, so the conjugate is unchanged.
        np.testing.assert_allclose(
            replica_matched_filter(delta, np.ones(N), FS), np.full(N, 1 / FS), atol=1e-15
        )

    def test_metadata(self):
        _check_metadata(replica_matched_filter)


class TestAnalyticMatchedFilter:
    def test_magnitude_is_window_and_center_value(self):
        f = frequency_axis(N, FS)
        w = kaiser_window(f, K * T, 2.5)
        h = analytic_matched_filter(f, K, w)
        np.testing.assert_allclose(np.abs(h), w, atol=1e-15)
        assert h[N // 2] == pytest.approx(w[N // 2])

    def test_metadata(self):
        _check_metadata(analytic_matched_filter)


class TestQuadraticPhaseError:
    def test_hand_value(self):
        # pi * 2e10 * (5e-6)^2 = pi * 2e10 * 2.5e-11 = 0.5 pi.
        assert quadratic_phase_error(2e10, T) == pytest.approx(0.5 * np.pi, rel=1e-12)

    def test_negative(self):
        assert quadratic_phase_error(-2e10, T) == pytest.approx(-0.5 * np.pi, rel=1e-12)

    def test_zero(self):
        assert quadratic_phase_error(0.0, T) == 0.0

    def test_returns_float(self):
        assert isinstance(quadratic_phase_error(2e10, T), float)

    def test_metadata(self):
        _check_metadata(quadratic_phase_error)


class TestQuadraticPhaseErrorFilter:
    def test_hand_value(self):
        # f = -1, 0, 1 with B = 2: (2f/B)^2 = 1, 0, 1 -> exp(-j pi/2) = -j at the edges.
        out = quadratic_phase_error_filter(np.array([-1.0, 0.0, 1.0]), np.ones(3), 2.0, np.pi / 2)
        np.testing.assert_allclose(out, [-1j, 1, -1j], atol=1e-12)

    def test_zero_qpe_is_identity(self):
        h = np.array([1 + 2j, 3 - 1j, 0.5j])
        out = quadratic_phase_error_filter(np.array([-1.0, 0.0, 1.0]), h, 2.0, 0.0)
        np.testing.assert_allclose(out, h, atol=1e-12)
        assert out.dtype == np.complex128

    def test_magnitude_preserved(self):
        rng = np.random.default_rng(0)
        h = rng.standard_normal(64) + 1j * rng.standard_normal(64)
        out = quadratic_phase_error_filter(np.linspace(-1, 1, 64), h, 2.0, 1.3)
        np.testing.assert_allclose(np.abs(out), np.abs(h), atol=1e-12)

    def test_matches_mismatched_analytic_filter(self):
        f = frequency_axis(N, FS)
        w = rectangular_window(f, K * T)
        dk = 2e10
        eroded = quadratic_phase_error_filter(
            f, analytic_matched_filter(f, K, w), K * T, quadratic_phase_error(dk, T)
        )
        reference = analytic_matched_filter(f, K + dk, w)
        band = w > 0
        residual = np.angle(eroded[band] * np.conj(reference[band]))
        # Second-order residual: QPE * dK / K ~ 0.016 rad.
        assert np.max(np.abs(residual)) < 0.02

    def test_metadata(self):
        _check_metadata(quadratic_phase_error_filter)


class TestRangeMatchedFiltering:
    def test_product_per_row(self):
        rng = np.random.default_rng(0)
        spectrum = rng.standard_normal((3, 8)) + 1j * rng.standard_normal((3, 8))
        h = rng.standard_normal(8) + 1j * rng.standard_normal(8)
        out = range_matched_filtering(spectrum, h)
        assert out.shape == (3, 8)
        assert out.dtype == np.complex64
        np.testing.assert_allclose(out, spectrum * h[None, :], rtol=1e-5)

    def test_complex64_spectrum_with_a_complex128_filter(self):
        rng = np.random.default_rng(3)
        spectrum = (rng.standard_normal((4, 6)) + 1j * rng.standard_normal((4, 6))).astype(
            np.complex64
        )
        h = rng.standard_normal(6) + 1j * rng.standard_normal(6)
        out = range_matched_filtering(spectrum, h)
        assert out.dtype == np.complex64
        np.testing.assert_allclose(out, spectrum.astype(complex) * h[None, :], rtol=1e-5)

    def test_metadata(self):
        _check_metadata(range_matched_filtering)


class TestRangeMatchedFilteringValidation:
    def test_spectrum_must_be_2d(self):
        with pytest.raises(ValueError, match="2D"):
            range_matched_filtering(np.ones(4), np.ones(4))

    def test_filter_must_be_1d(self):
        with pytest.raises(ValueError, match="1D"):
            range_matched_filtering(np.ones((2, 4)), np.ones((2, 4)))

    def test_filter_length_must_match(self):
        with pytest.raises(ValueError, match="columns"):
            range_matched_filtering(np.ones((2, 4)), np.ones(3))


class TestValidation:
    def test_replica_shape_mismatch(self):
        with pytest.raises(ValueError, match="share one shape"):
            replica_matched_filter(np.ones(4), np.ones(5), FS)

    def test_replica_not_1d(self):
        with pytest.raises(ValueError, match="1D"):
            replica_matched_filter(np.ones((2, 2)), np.ones((2, 2)), FS)

    def test_replica_empty(self):
        with pytest.raises(ValueError, match="empty"):
            replica_matched_filter(np.ones(0), np.ones(0), FS)

    def test_compression_not_1d(self):
        with pytest.raises(ValueError, match="1D"):
            pulse_compression(np.ones((2, 2)), np.ones((2, 2)), FS)

    def test_replica_sampling_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            replica_matched_filter(np.ones(4), np.ones(4), 0.0)

    def test_analytic_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            analytic_matched_filter(np.zeros(4), 0.0, np.ones(4))

    def test_analytic_shape_mismatch(self):
        with pytest.raises(ValueError, match="share one shape"):
            analytic_matched_filter(np.zeros(4), K, np.ones(5))

    def test_compression_shape_mismatch(self):
        with pytest.raises(ValueError, match="share one shape"):
            pulse_compression(np.ones(4), np.ones(5), FS)

    def test_compression_sampling_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            pulse_compression(np.ones(4), np.ones(4), 0.0)

    def test_qpe_error_not_finite(self):
        with pytest.raises(ValueError, match="chirp_rate_error"):
            quadratic_phase_error(np.inf, T)

    def test_qpe_pulse_duration(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            quadratic_phase_error(1e10, 0.0)

    def test_qpe_filter_shape_mismatch(self):
        with pytest.raises(ValueError, match="share one shape"):
            quadratic_phase_error_filter(np.zeros(4), np.ones(5), 1.0, 0.1)

    def test_qpe_filter_bandwidth(self):
        with pytest.raises(ValueError, match="bandwidth"):
            quadratic_phase_error_filter(np.zeros(4), np.ones(4), 0.0, 0.1)

    def test_qpe_filter_qpe_not_finite(self):
        with pytest.raises(ValueError, match="qpe"):
            quadratic_phase_error_filter(np.zeros(4), np.ones(4), 1.0, np.nan)


class TestAzimuthMatchedFilter:
    def test_shape_and_dtype(self):
        h = azimuth_matched_filter(np.array([0.0, 1.0]), np.array([1.0, 2.0, 3.0]), np.ones(2))
        assert h.shape == (2, 3)
        assert h.dtype == np.complex64

    def test_phase_hand_value(self):
        # exp(-j pi 10^2 / 100) = exp(-j pi) = -1
        h = azimuth_matched_filter(np.array([10.0]), np.array([100.0]), np.array([1.0]))
        np.testing.assert_allclose(h, [[-1.0]], atol=1e-6)

    def test_magnitude_is_the_window(self):
        h = azimuth_matched_filter(
            np.array([10.0, 0.0]), np.array([100.0, 50.0]), np.array([0.5, 1.0])
        )
        np.testing.assert_allclose(np.abs(h), [[0.5, 0.5], [1.0, 1.0]], atol=1e-6)

    def test_matches_the_closed_form_across_row_blocks(self):
        n = 2 * ROW_BLOCK + 3
        f = np.linspace(-300.0, 300.0, n)
        k = np.array([100.0, 130.0, 150.0])
        w = np.random.default_rng(2).uniform(0.5, 1.0, n)
        expected = w[:, None] * np.exp(-1j * np.pi * f[:, None] ** 2 / k[None, :])
        h = azimuth_matched_filter(f, k, w)
        assert h.dtype == np.complex64
        np.testing.assert_allclose(h, expected, rtol=0, atol=1e-6)

    def test_focuses_the_carrier_phase_of_the_raw_data(self):
        n, fs = 4096, 1200.0
        lam = wavelength(9.4e9)
        eta = time_axis(n, fs)
        s = np.exp(-4j * np.pi * range_equation(29957.443, 250.0, eta) / lam) * (np.abs(eta) < 1.0)
        spectrum = fourier_transform(s, fs)
        ka = azimuth_fm_rate(250.0, 0.0, lam, 29957.443)
        h = azimuth_matched_filter(frequency_axis(n, fs), np.array([ka]), np.ones(n))[:, 0]
        out = inverse_fourier_transform(spectrum * h, fs)
        assert int(np.argmax(np.abs(out))) == n // 2
        # stationary phase: peak = T_a sqrt(K_a) for an exposure of T_a = 2 s
        assert np.abs(out).max() == pytest.approx(2.0 * np.sqrt(ka), rel=1e-3)
        wrong = inverse_fourier_transform(spectrum * np.conj(h), fs)
        assert np.abs(wrong).max() < 0.1 * np.abs(out).max()

    def test_metadata(self):
        _check_metadata(azimuth_matched_filter)


class TestAzimuthMatchedFiltering:
    def test_product(self):
        rng = np.random.default_rng(0)
        s = rng.standard_normal((3, 4)) + 1j * rng.standard_normal((3, 4))
        h = rng.standard_normal((3, 4)) + 1j * rng.standard_normal((3, 4))
        out = azimuth_matched_filtering(s, h)
        assert out.dtype == np.complex64
        np.testing.assert_allclose(out, s * h, rtol=1e-5)

    def test_metadata(self):
        _check_metadata(azimuth_matched_filtering)


class TestAzimuthFilterValidation:
    def test_frequency_must_be_1d(self):
        with pytest.raises(ValueError, match="doppler_frequency"):
            azimuth_matched_filter(np.ones((2, 2)), np.ones(2), np.ones(2))

    def test_frequency_must_be_finite(self):
        with pytest.raises(ValueError, match="finite"):
            azimuth_matched_filter(np.array([np.nan, 0.0]), np.ones(2), np.ones(2))

    def test_fm_rate_positive(self):
        with pytest.raises(ValueError, match="fm_rate"):
            azimuth_matched_filter(np.ones(2), np.array([0.0, 1.0]), np.ones(2))

    def test_fm_rate_1d(self):
        with pytest.raises(ValueError, match="fm_rate"):
            azimuth_matched_filter(np.ones(2), np.ones((2, 2)), np.ones(2))

    def test_window_shape(self):
        with pytest.raises(ValueError, match="window"):
            azimuth_matched_filter(np.ones(2), np.ones(2), np.ones(3))

    def test_filtering_needs_2d(self):
        with pytest.raises(ValueError, match="2D"):
            azimuth_matched_filtering(np.ones(4), np.ones(4))

    def test_filtering_shape_mismatch(self):
        with pytest.raises(ValueError, match="shape"):
            azimuth_matched_filtering(np.ones((2, 4)), np.ones((2, 3)))
