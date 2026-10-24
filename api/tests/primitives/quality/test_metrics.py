import numpy as np
import pytest

from sar_sim.primitives.quality.metrics import (
    impulse_response_width,
    integrated_sidelobe_ratio,
    irw_broadening,
    peak_sidelobe_ratio,
    relative_irw_broadening,
    samples_per_resolution,
)


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


def _sinc_chip():
    t = np.arange(-256, 256) / 16
    return t, np.sinc(t)  # numpy sinc is sin(pi t)/(pi t): B = 1


class TestImpulseResponseWidth:
    def test_triangle(self):
        # h = 1 - |t|/2 crosses 1/sqrt(2) at |t| = 2 (1 - 1/sqrt(2)); width 4 - 2 sqrt(2).
        t = np.arange(-16, 17) * 0.125
        assert impulse_response_width(t, 1 - np.abs(t) / 2) == pytest.approx(
            4 - 2 * np.sqrt(2), abs=1e-12
        )

    def test_sinc(self):
        t, h = _sinc_chip()
        assert impulse_response_width(t, h) == pytest.approx(0.88589, rel=1e-3)

    def test_metadata(self):
        _check_metadata(impulse_response_width)


class TestPeakSidelobeRatio:
    def test_hand_example(self):
        # Nulls at indices 2 and 4; highest sidelobe is 0.5 -> 20 log10(0.5 / 1.0).
        chip = np.array([0.2, 0.5, 0.1, 1.0, 0.05, 0.3, 0.1])
        assert peak_sidelobe_ratio(chip) == pytest.approx(20 * np.log10(0.5))

    def test_sinc(self):
        _, h = _sinc_chip()
        assert peak_sidelobe_ratio(h) == pytest.approx(-13.26, abs=0.05)

    def test_metadata(self):
        _check_metadata(peak_sidelobe_ratio)


class TestIntegratedSidelobeRatio:
    def test_step_chip(self):
        # P_main = 16 * 1 + 2^2 = 20 over |t| <= 1; 63 sidelobe samples of 0.1^2 -> 0.63.
        t = np.arange(-40, 40) * 0.125
        h = np.where(np.abs(t) <= 1, 1.0, 0.1)
        h[t == 0] = 2.0
        value = integrated_sidelobe_ratio(t, h, irw=1.0, main_lobe_factor=2.0)
        assert value == pytest.approx(10 * np.log10(0.63 / 20), abs=1e-9)

    def test_metadata(self):
        _check_metadata(integrated_sidelobe_ratio)


class TestDerived:
    def test_irw_broadening_of_rectangular_resolution_is_one(self):
        bandwidth = 17.22e6
        # K T = B with T = 42 us
        assert irw_broadening(0.886 / bandwidth, 42e-6, bandwidth / 42e-6) == pytest.approx(1.0)

    def test_samples_per_resolution(self):
        assert samples_per_resolution(2e-8, 5e7) == pytest.approx(1.0)

    def test_metadata(self):
        _check_metadata(irw_broadening)
        _check_metadata(samples_per_resolution)


class TestRelativeIrwBroadening:
    def test_ten_percent(self):
        assert relative_irw_broadening(1.1, 1.0) == pytest.approx(10.0)

    def test_equal_is_zero(self):
        assert relative_irw_broadening(2.0, 2.0) == 0.0

    def test_metadata(self):
        _check_metadata(relative_irw_broadening)


class TestValidation:
    def test_irw_length_mismatch(self):
        with pytest.raises(ValueError, match="equal length"):
            impulse_response_width(np.arange(4.0), np.ones(5))

    def test_irw_too_short(self):
        with pytest.raises(ValueError, match="at least 3"):
            impulse_response_width(np.arange(2.0), np.ones(2))

    def test_irw_zero_peak(self):
        with pytest.raises(ValueError, match="peak"):
            impulse_response_width(np.arange(5.0), np.zeros(5))

    def test_irw_crossing_outside(self):
        with pytest.raises(ValueError, match="crossing"):
            impulse_response_width(np.arange(5.0), np.ones(5))

    def test_pslr_not_1d(self):
        with pytest.raises(ValueError, match="1D"):
            peak_sidelobe_ratio(np.ones((3, 3)))

    def test_pslr_too_short(self):
        with pytest.raises(ValueError, match="at least 3"):
            peak_sidelobe_ratio(np.ones(2))

    def test_pslr_zero_peak(self):
        with pytest.raises(ValueError, match="peak"):
            peak_sidelobe_ratio(np.zeros(5))

    def test_pslr_monotonic_has_no_sidelobe(self):
        with pytest.raises(ValueError, match="no sidelobe"):
            peak_sidelobe_ratio(np.array([0.1, 0.2, 0.4, 0.8, 1.0]))

    def test_islr_irw(self):
        with pytest.raises(ValueError, match="irw"):
            integrated_sidelobe_ratio(np.arange(5.0), np.ones(5), 0.0)

    def test_islr_factor(self):
        with pytest.raises(ValueError, match="main_lobe_factor"):
            integrated_sidelobe_ratio(np.arange(5.0), np.ones(5), 1.0, main_lobe_factor=0.0)

    def test_islr_no_side_power(self):
        with pytest.raises(ValueError, match="no power outside"):
            integrated_sidelobe_ratio(np.arange(5.0), np.ones(5), 100.0)

    def test_broadening_irw(self):
        with pytest.raises(ValueError, match="irw"):
            irw_broadening(0.0, 1.0, 1.0)

    def test_broadening_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            irw_broadening(1.0, 0.0, 1.0)

    def test_broadening_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            irw_broadening(1.0, 1.0, 0.0)

    def test_samples_irw(self):
        with pytest.raises(ValueError, match="irw"):
            samples_per_resolution(0.0, 1.0)

    def test_samples_sampling_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            samples_per_resolution(1.0, 0.0)

    def test_relative_irw(self):
        with pytest.raises(ValueError, match="irw must"):
            relative_irw_broadening(0.0, 1.0)

    def test_relative_reference_irw(self):
        with pytest.raises(ValueError, match="reference_irw"):
            relative_irw_broadening(1.0, 0.0)
