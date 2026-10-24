import numpy as np
import pytest
from scipy.signal.windows import taylor
from scipy.special import i0

from sar_sim.primitives.signal.window import (
    WINDOWS,
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)

L = 2.0
X = np.linspace(-1.5, 1.5, 61)
ALL = {
    "rectangular": lambda x: rectangular_window(x, L),
    "kaiser": lambda x: kaiser_window(x, L, 2.5),
    "hamming": lambda x: hamming_window(x, L),
    "hann": lambda x: hann_window(x, L),
    "taylor": lambda x: taylor_window(x, L),
}


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestAllWindows:
    @pytest.mark.parametrize("name", WINDOWS)
    def test_one_at_center(self, name):
        assert ALL[name](np.array([0.0]))[0] == pytest.approx(1.0)

    @pytest.mark.parametrize("name", WINDOWS)
    def test_zero_outside_support(self, name):
        out = ALL[name](X)
        assert np.all(out[(X < -L / 2) | (X >= L / 2)] == 0)

    @pytest.mark.parametrize("name", WINDOWS)
    def test_shape_dtype(self, name):
        out = ALL[name](X)
        assert out.shape == X.shape
        assert out.dtype == np.float64

    @pytest.mark.parametrize(
        "fn", [rectangular_window, kaiser_window, hamming_window, hann_window, taylor_window]
    )
    def test_metadata(self, fn):
        _check_metadata(fn)


class TestKaiser:
    def test_beta_zero_is_rectangular(self):
        np.testing.assert_allclose(kaiser_window(X, L, 0.0), rectangular_window(X, L))

    def test_edge_value(self):
        # w(-L/2) = 1 / I0(2.5) = 0.3039662
        edge = kaiser_window(np.array([-L / 2]), L, 2.5)[0]
        assert edge == pytest.approx(1 / i0(2.5))
        assert edge == pytest.approx(0.3039662, abs=1e-7)

    def test_matches_numpy_kaiser(self):
        m = 33
        x = (np.arange(m - 1) - (m - 1) / 2) / (m - 1)
        np.testing.assert_allclose(kaiser_window(x, 1.0, 2.5), np.kaiser(m, 2.5)[:-1], atol=1e-12)


class TestHammingHann:
    def test_hamming_edge(self):
        # 0.54 + 0.46 cos(-pi) = 0.08
        assert hamming_window(np.array([-L / 2]), L)[0] == pytest.approx(0.08)

    def test_hann_edge(self):
        # 0.5 + 0.5 cos(-pi) = 0
        assert hann_window(np.array([-L / 2]), L)[0] == pytest.approx(0.0, abs=1e-15)


class TestTaylor:
    def test_matches_scipy(self):
        m = 64
        x = (np.arange(m) - m / 2 + 0.5) / m
        np.testing.assert_allclose(
            taylor_window(x, 1.0, 4, 30.0), taylor(m, 4, 30, norm=True), atol=1e-12
        )

    def test_nbar_one_is_rectangular(self):
        np.testing.assert_allclose(taylor_window(X, L, 1, 30.0), rectangular_window(X, L))


class TestEvaluateWindow:
    @pytest.mark.parametrize("name", WINDOWS)
    def test_matches_primitive(self, name):
        np.testing.assert_allclose(evaluate_window(name, X, L), ALL[name](X))

    def test_unknown_name(self):
        with pytest.raises(ValueError, match="bogus"):
            evaluate_window("bogus", X, L)


class TestValidation:
    @pytest.mark.parametrize("name", WINDOWS)
    def test_length(self, name):
        fns = {
            "rectangular": lambda: rectangular_window(X, 0.0),
            "kaiser": lambda: kaiser_window(X, 0.0, 2.5),
            "hamming": lambda: hamming_window(X, 0.0),
            "hann": lambda: hann_window(X, 0.0),
            "taylor": lambda: taylor_window(X, 0.0),
        }
        with pytest.raises(ValueError, match="length"):
            fns[name]()

    def test_kaiser_beta(self):
        with pytest.raises(ValueError, match="beta"):
            kaiser_window(X, L, -1.0)

    def test_taylor_nbar(self):
        with pytest.raises(ValueError, match="nbar"):
            taylor_window(X, L, 0, 30.0)

    def test_taylor_sidelobe_level(self):
        with pytest.raises(ValueError, match="sidelobe_level"):
            taylor_window(X, L, 4, 0.0)
