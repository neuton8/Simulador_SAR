import numpy as np
import pytest

from sar_sim.primitives.geometry.azimuth import azimuth_fm_rate
from sar_sim.primitives.processing.correlation import (
    AZIMUTH_REPLICAS,
    hyperbolic_azimuth_replica,
    parabolic_azimuth_replica,
    replica_correlation,
    replica_lags,
)


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _brute_force(x, r, w, first_lag, fs):
    """y[n] = sum_i x[n + l0 + i] w[i] conj(r[i]) / fs, with x = 0 outside."""
    out = np.zeros(x.size, dtype=complex)
    for n in range(x.size):
        for i in range(r.size):
            k = n + first_lag + i
            if 0 <= k < x.size:
                out[n] += x[k] * w[i] * np.conj(r[i])
    return out / fs


class TestReplicaLags:
    def test_range_replica(self):
        lags = replica_lags(0.0, 10e-6, 120e6)
        # T f_s = 1200 samples, from -600 to 599
        assert lags[0] == -600
        assert lags[-1] == 599
        assert lags.size == 1200
        assert lags.dtype == np.int64

    def test_hand_case(self):
        # l / 4 - 0.25 in [-0.5, 0.5) -> l in [-1, 3) -> -1, 0, 1, 2
        np.testing.assert_array_equal(replica_lags(0.25, 1.0, 4.0), [-1, 0, 1, 2])

    def test_lower_edge_in_upper_edge_out(self):
        # l / 2 in [-0.5, 0.5) -> -1 (x = -0.5, in) and 0 (x = 0); l = 1 gives 0.5 (out)
        np.testing.assert_array_equal(replica_lags(0.0, 1.0, 2.0), [-1, 0])

    def test_metadata(self):
        _check_metadata(replica_lags)


class TestReplicaCorrelation:
    @pytest.mark.parametrize("first_lag", [-7, -2, 0, 3, 18, 30])
    def test_matches_the_brute_force_sum(self, first_lag):
        rng = np.random.default_rng(0)
        x = rng.standard_normal(20) + 1j * rng.standard_normal(20)
        r = rng.standard_normal(5) + 1j * rng.standard_normal(5)
        w = np.array([1.0, 0.5, 2.0, 1.0, 0.25])
        out = replica_correlation(x, r, w, first_lag, 1.0)
        np.testing.assert_allclose(out, _brute_force(x, r, w, first_lag, 1.0), atol=1e-5)

    def test_replica_longer_than_the_signal(self):
        rng = np.random.default_rng(1)
        x = rng.standard_normal(4) + 1j * rng.standard_normal(4)
        r = rng.standard_normal(9) + 1j * rng.standard_normal(9)
        w = np.linspace(0.5, 1.5, 9)
        out = replica_correlation(x, r, w, -4, 1.0)
        np.testing.assert_allclose(out, _brute_force(x, r, w, -4, 1.0), atol=1e-5)

    def test_delta_registers_at_the_replica_lag(self):
        # y[n] = x[n - 1] * conj(1) + x[n] * conj(2j) with first_lag = -1: the delta at 5 gives
        # y[6] = 1 (i = 0, k = n - 1 = 5) and y[5] = -2j (i = 1, k = n = 5).
        x = np.zeros(10, dtype=complex)
        x[5] = 1.0
        out = replica_correlation(x, np.array([1.0, 2j]), np.array([1.0, 1.0]), -1, 1.0)
        expected = np.zeros(10, dtype=complex)
        expected[6] = 1.0
        expected[5] = -2j
        np.testing.assert_allclose(out, expected, atol=1e-12)

    def test_sampling_rate_scales_the_output(self):
        rng = np.random.default_rng(2)
        x = rng.standard_normal(12) + 1j * rng.standard_normal(12)
        r = rng.standard_normal(3) + 1j * rng.standard_normal(3)
        w = np.ones(3)
        one = replica_correlation(x, r, w, 0, 1.0)
        two = replica_correlation(x, r, w, 0, 2.0)
        np.testing.assert_allclose(two, one / 2, atol=1e-6)

    def test_shape_and_dtype(self):
        out = replica_correlation(np.ones(17, np.complex64), np.ones(4), np.ones(4), -2, 1.0)
        assert out.shape == (17,)
        assert out.dtype == np.complex64

    def test_metadata(self):
        _check_metadata(replica_correlation)


class TestParabolicAzimuthReplica:
    def test_hand_values(self):
        # K_a = 4: r(0) = 2 and r(0.5) = 2 exp(-j pi 4 0.25) = 2 exp(-j pi) = -2
        out = parabolic_azimuth_replica(np.array([0.0, 0.5]), 4.0)
        np.testing.assert_allclose(out, [2.0, -2.0], atol=1e-12)

    def test_shape_and_dtype(self):
        out = parabolic_azimuth_replica(np.linspace(-1, 1, 7), 3.0)
        assert out.shape == (7,)
        assert out.dtype == np.complex128

    def test_metadata(self):
        _check_metadata(parabolic_azimuth_replica)


class TestHyperbolicAzimuthReplica:
    def test_hand_values(self):
        # R_0 = 3, V = 4, eta = 1: R = 5, R - R_0 = 2 m, phase -4 pi 2 / 8 = -pi; gain sqrt(9)
        out = hyperbolic_azimuth_replica(np.array([0.0, 1.0]), 3.0, 8.0, 4.0, 9.0)
        np.testing.assert_allclose(out, [3.0, -3.0], atol=1e-12)

    def test_follows_the_parabolic_phase_near_the_centre(self):
        lam = 299_792_458.0 / 9.4e9
        r0 = 29957.4
        fm = azimuth_fm_rate(250.0, 0.0, lam, r0)
        eta = np.linspace(-0.1, 0.1, 201)
        hyper = hyperbolic_azimuth_replica(eta, r0, lam, 250.0, fm)
        parab = parabolic_azimuth_replica(eta, fm)
        assert np.max(np.abs(np.angle(hyper / parab))) < 1e-3

    def test_shape_and_dtype(self):
        out = hyperbolic_azimuth_replica(np.linspace(-1, 1, 5), 1e4, 0.03, 250.0, 100.0)
        assert out.shape == (5,)
        assert out.dtype == np.complex128

    def test_metadata(self):
        _check_metadata(hyperbolic_azimuth_replica)


def test_azimuth_replica_names():
    assert AZIMUTH_REPLICAS == ("parabolic", "hyperbolic")


class TestValidation:
    def test_lags_center_not_finite(self):
        with pytest.raises(ValueError, match="center must be finite"):
            replica_lags(float("nan"), 1.0, 1.0)

    def test_lags_length_not_positive(self):
        with pytest.raises(ValueError, match="length"):
            replica_lags(0.0, 0.0, 1.0)

    def test_lags_sampling_rate_not_positive(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            replica_lags(0.0, 1.0, -1.0)

    def test_lags_empty_support(self):
        with pytest.raises(ValueError, match="holds no sample"):
            replica_lags(0.1, 0.01, 1.0)

    def test_correlation_signal_not_1d(self):
        with pytest.raises(ValueError, match="signal must be 1D"):
            replica_correlation(np.ones((2, 3)), np.ones(2), np.ones(2), 0, 1.0)

    def test_correlation_empty_replica(self):
        with pytest.raises(ValueError, match="replica must not be empty"):
            replica_correlation(np.ones(4), np.ones(0), np.ones(0), 0, 1.0)

    def test_correlation_window_shape(self):
        with pytest.raises(ValueError, match="window must have the shape"):
            replica_correlation(np.ones(4), np.ones(3), np.ones(2), 0, 1.0)

    def test_correlation_first_lag_not_integer(self):
        with pytest.raises(ValueError, match="first_lag must be an integer"):
            replica_correlation(np.ones(4), np.ones(2), np.ones(2), 1.5, 1.0)

    def test_correlation_sampling_rate_not_positive(self):
        with pytest.raises(ValueError, match="sampling_rate must be > 0"):
            replica_correlation(np.ones(4), np.ones(2), np.ones(2), 0, 0.0)

    def test_parabolic_fm_rate_not_positive(self):
        with pytest.raises(ValueError, match="fm_rate"):
            parabolic_azimuth_replica(np.zeros(3), 0.0)

    def test_hyperbolic_fm_rate_not_positive(self):
        with pytest.raises(ValueError, match="fm_rate"):
            hyperbolic_azimuth_replica(np.zeros(3), 1e4, 0.03, 250.0, 0.0)

    @pytest.mark.parametrize("function", [parabolic_azimuth_replica, hyperbolic_azimuth_replica])
    def test_replica_eta_empty(self, function):
        with pytest.raises(ValueError, match="eta must not be empty"):
            _call(function, np.zeros(0))

    @pytest.mark.parametrize("function", [parabolic_azimuth_replica, hyperbolic_azimuth_replica])
    def test_replica_eta_not_finite(self, function):
        with pytest.raises(ValueError, match="eta must be finite"):
            _call(function, np.array([0.0, np.nan]))

    @pytest.mark.parametrize("function", [parabolic_azimuth_replica, hyperbolic_azimuth_replica])
    def test_replica_eta_not_1d(self, function):
        with pytest.raises(ValueError, match="eta must be 1D"):
            _call(function, np.zeros((2, 2)))

    @pytest.mark.parametrize(
        "name, args",
        [
            ("closest_range", (0.0, 0.03, 250.0, 1.0)),
            ("wavelength", (1e4, 0.0, 250.0, 1.0)),
            ("velocity", (1e4, 0.03, 0.0, 1.0)),
        ],
    )
    def test_hyperbolic_scalar_not_positive(self, name, args):
        with pytest.raises(ValueError, match=name):
            hyperbolic_azimuth_replica(np.zeros(3), *args)


def _call(function, eta):
    if function is parabolic_azimuth_replica:
        return function(eta, 1.0)
    return function(eta, 1e4, 0.03, 250.0, 1.0)
