import numpy as np
import pytest

from sar_sim.primitives.quality.metrics import impulse_response_width, integrated_sidelobe_ratio
from sar_sim.primitives.quality.metrics_2d import integrated_sidelobe_ratio_2d, separable_islr_2d
from sar_sim.primitives.quality.peak import peak_profile


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestIntegratedSidelobeRatio2D:
    def test_matches_separable_formula(self):
        t0 = np.arange(-256, 256) / 16
        t1 = np.arange(-256, 256) / 16
        chip = np.outer(np.sinc(t0), np.sinc(2 * t1)).astype(complex)
        p0 = peak_profile(chip, 0)
        p1 = peak_profile(chip, 1)
        irw0 = impulse_response_width(t0, p0)
        irw1 = impulse_response_width(t1, p1)
        islr0 = integrated_sidelobe_ratio(t0, p0, irw0)
        islr1 = integrated_sidelobe_ratio(t1, p1, irw1)
        measured = integrated_sidelobe_ratio_2d(t0, t1, chip, irw0, irw1)
        assert measured == pytest.approx(separable_islr_2d(islr0, islr1), abs=1e-6)

    def test_metadata(self):
        _check_metadata(integrated_sidelobe_ratio_2d)


class TestSeparableIslr2D:
    def test_equal_ratios(self):
        # I = 0.01 -> 2 * 0.01 + 0.01^2 = 0.0201
        assert separable_islr_2d(-20.0, -20.0) == pytest.approx(10 * np.log10(0.0201))

    def test_close_to_plus_three_db(self):
        assert separable_islr_2d(-20.0, -20.0) == pytest.approx(-20.0 + 3.0103, abs=0.05)

    def test_metadata(self):
        _check_metadata(separable_islr_2d)


class TestValidation:
    def test_shape_mismatch(self):
        with pytest.raises(ValueError, match="must match axes"):
            integrated_sidelobe_ratio_2d(np.arange(3.0), np.arange(3.0), np.ones((3, 4)), 1, 1)

    def test_irw0(self):
        with pytest.raises(ValueError, match="irw0"):
            integrated_sidelobe_ratio_2d(np.arange(3.0), np.arange(3.0), np.ones((3, 3)), 0, 1)

    def test_irw1(self):
        with pytest.raises(ValueError, match="irw1"):
            integrated_sidelobe_ratio_2d(np.arange(3.0), np.arange(3.0), np.ones((3, 3)), 1, 0)

    def test_factor(self):
        with pytest.raises(ValueError, match="main_lobe_factor"):
            integrated_sidelobe_ratio_2d(
                np.arange(3.0), np.arange(3.0), np.ones((3, 3)), 1, 1, main_lobe_factor=0
            )

    def test_no_side_power(self):
        with pytest.raises(ValueError, match="no power outside"):
            integrated_sidelobe_ratio_2d(np.arange(3.0), np.arange(3.0), np.ones((3, 3)), 100, 100)

    def test_islr0_not_finite(self):
        with pytest.raises(ValueError, match="islr0"):
            separable_islr_2d(float("nan"), -20.0)

    def test_islr1_not_finite(self):
        with pytest.raises(ValueError, match="islr1"):
            separable_islr_2d(-20.0, float("inf"))
