import math
import warnings

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.optimize import brentq

from sar_sim.primitives.echo.antenna import sinc_pattern
from sar_sim.primitives.echo.array import (
    ARRAY_TAPERS,
    MAX_ARRAY_ELEMENTS,
    aperture_directivity,
    array_beam_pattern,
    array_factor,
    array_main_lobe,
    array_pattern,
    array_weights,
    chebyshev_weights,
    element_factor,
    element_positions,
    grating_lobe_angles,
    pattern_sidelobe_ratios,
    taper_efficiency,
)
from sar_sim.primitives.signal.window import evaluate_window

LAM = 299_792_458.0 / 9.4e9
N = 64
D = 1 / 64  # N d = 1 m, the default X-band azimuth antenna


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "echo"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _design(taper: str, **kwargs):
    """Positions, weights of an N = 64, d = 1/64 plane with the given taper."""
    return element_positions(N, D), array_weights(taper, N, D, **kwargs)


class TestElementPositions:
    def test_even_count(self):
        # x_m = (m - 3/2) 0.5 for m = 0..3 -> -0.75, -0.25, 0.25, 0.75
        x = element_positions(4, 0.5)
        np.testing.assert_allclose(x, [-0.75, -0.25, 0.25, 0.75], atol=1e-15)
        assert x.dtype == np.float64

    def test_single_element_is_at_the_centre(self):
        np.testing.assert_array_equal(element_positions(1, 0.3), [0.0])

    def test_odd_count_is_symmetric(self):
        x = element_positions(5, 0.2)
        assert x.shape == (5,)
        np.testing.assert_allclose(x, -x[::-1], atol=1e-15)
        assert x[2] == 0.0

    def test_metadata(self):
        _check_metadata(element_positions)


class TestChebyshevWeights:
    def test_symmetric_and_normalised_without_warning(self):
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            w = chebyshev_weights(64, 30.0)
        assert w.shape == (64,)
        assert w.max() == 1.0
        np.testing.assert_allclose(w, w[::-1], atol=1e-12)

    def test_peak_sidelobe_matches_the_design_level(self):
        # d = lambda / 2: the array factor is the Dolph-Chebyshev pattern, whose equal
        # sidelobes sit at 10**(-30/20) of the peak.
        x = element_positions(64, LAM / 2)
        u = np.linspace(0.0, 1.0, 400_001)
        p = np.abs(array_factor(u, x, chebyshev_weights(64, 30.0), LAM))
        first_min = int(np.flatnonzero((p[1:-1] <= p[:-2]) & (p[1:-1] <= p[2:]))[0]) + 1
        assert p[first_min:].max() == pytest.approx(10 ** (-30 / 20), rel=1e-3)

    def test_single_element(self):
        np.testing.assert_array_equal(chebyshev_weights(1, 30.0), [1.0])

    def test_metadata(self):
        _check_metadata(chebyshev_weights)


class TestArrayWeights:
    def test_uniform_is_ones(self):
        np.testing.assert_array_equal(array_weights("uniform", 8, 0.1), np.ones(8))

    @pytest.mark.parametrize("name", ["hann", "hamming", "kaiser", "taylor"])
    def test_window_families_follow_evaluate_window(self, name):
        x = element_positions(N, D)
        ref = evaluate_window(name, x, N * D)
        np.testing.assert_allclose(array_weights(name, N, D), ref / ref.max(), rtol=1e-12)

    def test_kaiser_beta_and_taylor_options_are_forwarded(self):
        x = element_positions(N, D)
        kaiser = evaluate_window("kaiser", x, N * D, kaiser_beta=6.0)
        np.testing.assert_allclose(
            array_weights("kaiser", N, D, kaiser_beta=6.0), kaiser / kaiser.max(), rtol=1e-12
        )
        taylor = evaluate_window("taylor", x, N * D, taylor_nbar=6, taylor_sidelobe_level=40.0)
        np.testing.assert_allclose(
            array_weights("taylor", N, D, taylor_nbar=6, sidelobe_level=40.0),
            taylor / taylor.max(),
            rtol=1e-12,
        )

    def test_chebyshev_uses_the_sidelobe_level(self):
        np.testing.assert_allclose(
            array_weights("chebyshev", N, D, sidelobe_level=35.0), chebyshev_weights(N, 35.0)
        )

    def test_custom_keeps_its_shape_normalised(self):
        w = array_weights("custom", 4, 0.1, weights=[1.0, 2.0, 4.0, 2.0])
        np.testing.assert_allclose(w, [0.25, 0.5, 1.0, 0.5])

    def test_every_taper_gives_max_one(self):
        for name in ARRAY_TAPERS:
            kwargs = {"weights": [1.0] * 16} if name == "custom" else {}
            assert array_weights(name, 16, 0.1, **kwargs).max() == 1.0


class TestArrayFactor:
    def test_boresight_is_one(self):
        x, w = _design("uniform")
        af = array_factor(0.0, x, w, LAM)
        assert af.dtype == np.complex128
        assert complex(af) == pytest.approx(1 + 0j, abs=1e-15)

    def test_two_elements(self):
        # x = +/- d/2, a = 1: AF = cos(pi d u / lambda).
        d = 0.7 * LAM
        u = np.linspace(-1, 1, 41)
        af = array_factor(u, np.array([-d / 2, d / 2]), np.array([1.0, 1.0]), LAM)
        np.testing.assert_allclose(af, np.cos(math.pi * d * u / LAM), atol=1e-12)

    def test_shape_is_preserved(self):
        x, w = _design("uniform")
        assert array_factor(np.full((3, 4), 0.01), x, w, LAM).shape == (3, 4)

    @pytest.mark.slow
    def test_many_values_cross_several_chunks(self):
        x, w = _design("hann")
        u = np.linspace(-0.2, 0.2, 300_000)
        direct = np.exp(1j * 2 * math.pi / LAM * np.outer(u, x)) @ w / w.sum()
        np.testing.assert_allclose(array_factor(u, x, w, LAM), direct, atol=1e-12)

    def test_metadata(self):
        _check_metadata(array_factor)


class TestElementFactor:
    def test_peak_and_null(self):
        assert float(element_factor(0.0, 0.5, LAM)) == 1.0
        # sinc(d u / lambda) = sinc(1) = 0 at u = lambda / d
        assert float(element_factor(LAM / 0.5, 0.5, LAM)) == pytest.approx(0.0, abs=1e-12)

    def test_dtype(self):
        assert element_factor(np.zeros(3), 0.1, LAM).dtype == np.float64

    def test_metadata(self):
        _check_metadata(element_factor)


class TestArrayPattern:
    def test_uniform_equals_the_continuous_aperture(self):
        # A uniform array of N elements of width d is a uniform aperture N d wide:
        # p = |sinc(N d sin(theta) / lambda)|.
        x, w = _design("uniform")
        theta = np.linspace(-math.pi / 2, math.pi / 2, 20_001)
        ref = np.abs(np.sinc(N * D * np.sin(theta) / LAM))
        np.testing.assert_allclose(array_pattern(theta, x, w, D, LAM), ref, atol=1e-12)

    def test_peak_is_one(self):
        x, w = _design("taylor")
        assert float(array_pattern(0.0, x, w, D, LAM)) == pytest.approx(1.0, abs=1e-15)

    def test_symmetric_and_non_negative(self):
        x, w = _design("hann")
        theta = np.linspace(0.0, 1.5, 101)
        p = array_pattern(theta, x, w, D, LAM)
        assert np.all(p >= 0)
        np.testing.assert_allclose(p, array_pattern(-theta, x, w, D, LAM), atol=1e-12)

    def test_metadata(self):
        _check_metadata(array_pattern)


class TestArrayBeamPattern:
    def test_zero_outside_and_equal_inside(self):
        x, w = _design("uniform")
        support = LAM / (N * D)
        theta = np.linspace(-0.1, 0.1, 401)
        out = array_beam_pattern(theta, x, w, D, LAM, support)
        outside = np.abs(theta) >= support
        assert np.all(out[outside] == 0.0)
        np.testing.assert_allclose(
            out[~outside], array_pattern(theta[~outside], x, w, D, LAM), atol=1e-15
        )

    def test_scalar_and_shape(self):
        x, w = _design("uniform")
        assert array_beam_pattern(0.0, x, w, D, LAM, 0.03).shape == ()
        assert array_beam_pattern(np.zeros((2, 3)), x, w, D, LAM, 0.03).shape == (2, 3)

    def test_metadata(self):
        _check_metadata(array_beam_pattern)


class TestArrayMainLobe:
    def test_uniform_matches_the_sinc_closed_form(self):
        x, w = _design("uniform")
        bw, support = array_main_lobe(x, w, D, LAM)
        # sinc(x_h) = 1/sqrt(2) at x_h = 0.4429...; u_3 = x_h lambda / (N d); first null at
        # u_0 = lambda / (N d).
        x_h = brentq(lambda v: np.sinc(v) - 1 / math.sqrt(2), 0.1, 0.9)
        assert bw == pytest.approx(2 * math.asin(x_h * LAM / (N * D)), rel=1e-9)
        assert support == pytest.approx(math.asin(LAM / (N * D)), rel=1e-7)
        assert bw == pytest.approx(0.886 * LAM, rel=2e-4)

    def test_taylor_sanity_values(self):
        bw, support = array_main_lobe(*_design("taylor"), D, LAM)
        assert bw == pytest.approx(0.035868, rel=1e-3)
        assert support == pytest.approx(0.048148, rel=1e-3)

    def test_chebyshev_sanity_value(self):
        bw, _ = array_main_lobe(*_design("chebyshev"), D, LAM)
        assert bw == pytest.approx(0.034214, rel=1e-3)

    def test_taper_order(self):
        bws = {
            t: array_main_lobe(*_design(t), D, LAM)[0]
            for t in ("uniform", "taylor", "hamming", "hann")
        }
        assert bws["hann"] > bws["hamming"] > bws["taylor"] > bws["uniform"]

    def test_a_single_element_has_no_minimum(self):
        with pytest.raises(ValueError, match="no minimum"):
            array_main_lobe(np.array([0.0]), np.array([1.0]), 0.5 * LAM, LAM)

    def test_metadata(self):
        _check_metadata(array_main_lobe)


class TestPatternSidelobeRatios:
    def test_sinc_pslr_and_islr(self):
        bw = 0.01
        support = bw / 0.886
        theta = np.linspace(0.0, math.pi / 2, 200_001)
        pslr, islr = pattern_sidelobe_ratios(theta, sinc_pattern(theta, bw), support)
        assert pslr == pytest.approx(-13.2615, abs=0.01)
        x_edge = 0.886 * (math.pi / 2) / bw
        ref = 10 * math.log10(
            quad(lambda v: np.sinc(v) ** 2, 1, x_edge, limit=2000)[0]
            / quad(lambda v: np.sinc(v) ** 2, 0, 1)[0]
        )
        assert islr == pytest.approx(ref, abs=0.02)

    def test_no_sidelobe_energy_gives_none(self):
        angle = np.linspace(0.0, 1.0, 11)
        pattern = np.where(angle < 0.5, 1.0, 0.0)
        assert pattern_sidelobe_ratios(angle, pattern, 0.45) == (None, None)

    def test_metadata(self):
        _check_metadata(pattern_sidelobe_ratios)


class TestTaperEfficiency:
    def test_uniform_is_one(self):
        assert taper_efficiency(np.ones(8)) == 1.0

    def test_one_of_two_elements_lit(self):
        # (1 + 0)^2 / (2 (1 + 0)) = 0.5
        assert taper_efficiency(np.array([1.0, 0.0])) == 0.5

    def test_hann_is_close_to_two_thirds(self):
        assert 0.6 < taper_efficiency(array_weights("hann", 64, 0.1)) < 0.7

    def test_metadata(self):
        _check_metadata(taper_efficiency)


class TestApertureDirectivity:
    def test_value(self):
        assert aperture_directivity(1.0, 0.24, LAM, 1.0) == pytest.approx(
            10 * math.log10(4 * math.pi * 0.24 / LAM**2), rel=1e-12
        )

    def test_efficiency_lowers_it_in_db(self):
        full = aperture_directivity(1.0, 0.24, LAM, 1.0)
        assert aperture_directivity(1.0, 0.24, LAM, 0.5) == pytest.approx(
            full + 10 * math.log10(0.5), rel=1e-12
        )

    def test_metadata(self):
        _check_metadata(aperture_directivity)


class TestGratingLobeAngles:
    def test_half_wavelength_has_none(self):
        assert grating_lobe_angles(0.5 * LAM, LAM).size == 0

    def test_one_wavelength_reaches_the_horizon(self):
        np.testing.assert_allclose(
            grating_lobe_angles(LAM, LAM), [-math.pi / 2, math.pi / 2], atol=1e-12
        )

    def test_two_wavelengths(self):
        # sin(theta_k) = k lambda / d = k / 2 -> -90, -30, 30, 90 deg
        np.testing.assert_allclose(
            grating_lobe_angles(2 * LAM, LAM),
            [-math.pi / 2, -math.pi / 6, math.pi / 6, math.pi / 2],
            atol=1e-12,
        )

    def test_metadata(self):
        _check_metadata(grating_lobe_angles)


class TestValidation:
    def test_element_positions(self):
        with pytest.raises(ValueError, match="num_elements"):
            element_positions(0, 0.1)
        with pytest.raises(ValueError, match="num_elements"):
            element_positions(MAX_ARRAY_ELEMENTS + 1, 0.1)
        with pytest.raises(ValueError, match="integer"):
            element_positions(4.5, 0.1)
        with pytest.raises(ValueError, match="spacing"):
            element_positions(4, 0.0)
        with pytest.raises(ValueError, match="finite"):
            element_positions(4, math.inf)

    def test_chebyshev_weights(self):
        with pytest.raises(ValueError, match="num_elements"):
            chebyshev_weights(0, 30.0)
        with pytest.raises(ValueError, match="sidelobe_level"):
            chebyshev_weights(8, 0.0)

    def test_array_weights(self):
        with pytest.raises(ValueError, match="taper"):
            array_weights("rect", 8, 0.1)
        with pytest.raises(ValueError, match="needs weights"):
            array_weights("custom", 8, 0.1)
        with pytest.raises(ValueError, match="only used"):
            array_weights("uniform", 3, 0.1, weights=[1, 1, 1])
        with pytest.raises(ValueError, match="num_elements = 4"):
            array_weights("custom", 4, 0.1, weights=[1, 1, 1])
        with pytest.raises(ValueError, match=">= 0"):
            array_weights("custom", 3, 0.1, weights=[1, -1, 1])
        with pytest.raises(ValueError, match="positive sum"):
            array_weights("custom", 3, 0.1, weights=[0, 0, 0])
        with pytest.raises(ValueError, match="finite"):
            array_weights("custom", 3, 0.1, weights=[1, math.nan, 1])

    def test_array_factor(self):
        x, w = _design("uniform")
        with pytest.raises(ValueError, match="positions"):
            array_factor(0.0, np.zeros((2, 2)), np.ones((2, 2)), LAM)
        with pytest.raises(ValueError, match="positions"):
            array_factor(0.0, np.array([]), np.array([]), LAM)
        with pytest.raises(ValueError, match="weights shape"):
            array_factor(0.0, x, w[:-1], LAM)
        with pytest.raises(ValueError, match=">= 0"):
            array_factor(0.0, x, -w, LAM)
        with pytest.raises(ValueError, match="positive sum"):
            array_factor(0.0, x, np.zeros_like(w), LAM)
        with pytest.raises(ValueError, match="wavelength"):
            array_factor(0.0, x, w, 0.0)

    def test_element_factor(self):
        with pytest.raises(ValueError, match="spacing"):
            element_factor(0.0, 0.0, LAM)
        with pytest.raises(ValueError, match="wavelength"):
            element_factor(0.0, 0.1, 0.0)

    def test_array_pattern(self):
        x, w = _design("uniform")
        with pytest.raises(ValueError, match="pi/2"):
            array_pattern(1.6, x, w, D, LAM)

    def test_array_beam_pattern(self):
        x, w = _design("uniform")
        with pytest.raises(ValueError, match="support"):
            array_beam_pattern(0.0, x, w, D, LAM, 0.0)
        with pytest.raises(ValueError, match="support"):
            array_beam_pattern(0.0, x, w, D, LAM, 1.6)

    def test_array_main_lobe(self):
        x, w = _design("uniform")
        with pytest.raises(ValueError, match="spacing"):
            array_main_lobe(x, w, 0.0, LAM)
        with pytest.raises(ValueError, match="wavelength"):
            array_main_lobe(x, w, D, 0.0)

    def test_pattern_sidelobe_ratios(self):
        angle = np.linspace(0.0, 1.0, 11)
        ones = np.ones(11)
        with pytest.raises(ValueError, match=r"angle\[0\]"):
            pattern_sidelobe_ratios(angle + 0.1, ones, 0.5)
        with pytest.raises(ValueError, match="increasing"):
            pattern_sidelobe_ratios(np.array([0.0, 0.5, 0.4, 1.0]), np.ones(4), 0.45)
        with pytest.raises(ValueError, match="support"):
            pattern_sidelobe_ratios(angle, ones, 2.0)
        with pytest.raises(ValueError, match="shape"):
            pattern_sidelobe_ratios(angle, ones[:-1], 0.5)
        with pytest.raises(ValueError, match="pattern"):
            pattern_sidelobe_ratios(angle, np.zeros(11), 0.5)
        with pytest.raises(ValueError, match="pi/2"):
            pattern_sidelobe_ratios(np.linspace(0.0, 2.0, 11), ones, 0.5)

    def test_taper_efficiency(self):
        with pytest.raises(ValueError, match="1D"):
            taper_efficiency(np.ones((2, 2)))
        with pytest.raises(ValueError, match="1D"):
            taper_efficiency(np.array([]))
        with pytest.raises(ValueError, match=">= 0"):
            taper_efficiency(np.array([1.0, -1.0]))
        with pytest.raises(ValueError, match="positive sum"):
            taper_efficiency(np.zeros(3))

    def test_aperture_directivity(self):
        with pytest.raises(ValueError, match="length"):
            aperture_directivity(0.0, 0.24, LAM, 1.0)
        with pytest.raises(ValueError, match="height"):
            aperture_directivity(1.0, 0.0, LAM, 1.0)
        with pytest.raises(ValueError, match="wavelength"):
            aperture_directivity(1.0, 0.24, 0.0, 1.0)
        with pytest.raises(ValueError, match="efficiency"):
            aperture_directivity(1.0, 0.24, LAM, 1.5)
        with pytest.raises(ValueError, match="efficiency"):
            aperture_directivity(1.0, 0.24, LAM, 0.0)

    def test_grating_lobe_angles(self):
        with pytest.raises(ValueError, match="spacing"):
            grating_lobe_angles(0.0, LAM)
        with pytest.raises(ValueError, match="wavelength"):
            grating_lobe_angles(0.1, 0.0)
