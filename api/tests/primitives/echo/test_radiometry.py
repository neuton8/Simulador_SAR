import math

import numpy as np
import pytest

from sar_sim.primitives.echo.radiometry import (
    image_snr,
    pulse_snr,
    received_power,
    system_noise_temperature,
    thermal_noise_power,
    two_way_atmospheric_loss,
)

C = 299_792_458.0
# Default airborne X-band budget (f0 = 9.4 GHz, 1 x 0.24 m aperture, sigma = 1 m^2)
LAMBDA = C / 9.4e9
GAIN = 4 * math.pi * 1.0 * 0.24 / LAMBDA**2  # 2965.0731 (34.7204 dBi)
RANGE = 29962.00648
LOSS = 10 ** (3.0 / 10)


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "echo"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestReceivedPower:
    def test_unit_values(self):
        # P_t = G = lambda = sigma = R = L = 1 leaves 1 / (4 pi)^3, so (4 pi)^3 gives 1
        assert received_power((4 * math.pi) ** 3, 1, 1, 1, 1, 1, 1) == pytest.approx(1.0)

    def test_doubling_the_range_divides_by_16(self):
        near = received_power(1000.0, GAIN, LAMBDA, 1.0, 1000.0, LOSS, 1.0)
        far = received_power(1000.0, GAIN, LAMBDA, 1.0, 2000.0, LOSS, 1.0)
        assert near / far == pytest.approx(16.0)

    def test_default_budget(self):
        # 1000 * G^2 * lambda^2 * 1 / ((4 pi)^3 * R^4 * 10^0.3 * 1.196468) = 2.342298e-15 W
        l_atm = two_way_atmospheric_loss(1.3e-5, RANGE)
        p = received_power(1000.0, GAIN, LAMBDA, 1.0, RANGE, LOSS, l_atm)
        assert p == pytest.approx(2.342298e-15, rel=1e-6)

    def test_array_range(self):
        out = received_power(1.0, 1.0, 1.0, 1.0, np.array([1.0, 2.0, 3.0]), 1.0, 1.0)
        assert out.shape == (3,)
        assert out.dtype == np.float64
        assert isinstance(received_power(1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0), float)

    def test_broadcasts_the_loss(self):
        out = received_power(1.0, 1.0, 1.0, 1.0, np.array([1.0, 2.0]), 1.0, np.array([1.0, 4.0]))
        base = received_power(1.0, 1.0, 1.0, 1.0, np.array([1.0, 2.0]), 1.0, 1.0)
        np.testing.assert_allclose(out, base / np.array([1.0, 4.0]))

    def test_metadata(self):
        _check_metadata(received_power)


class TestTwoWayAtmosphericLoss:
    def test_ten_db(self):
        # 2 * 1e-3 dB/m * 5000 m = 10 dB, a factor 10
        assert two_way_atmospheric_loss(1e-3, 5000.0) == pytest.approx(10.0)

    def test_no_attenuation(self):
        assert two_way_atmospheric_loss(0.0, 1e4) == 1.0

    def test_default_path(self):
        # 2 * 1.3e-5 * 29962.00648 = 0.7790 dB -> 10^0.07790 = 1.1964684
        assert two_way_atmospheric_loss(1.3e-5, RANGE) == pytest.approx(1.1964684, rel=1e-6)

    def test_array_keeps_the_shape(self):
        out = two_way_atmospheric_loss(1e-3, np.array([[1000.0, 5000.0], [10.0, 20.0]]))
        assert out.shape == (2, 2)
        assert out[0, 1] == pytest.approx(10.0)

    def test_metadata(self):
        _check_metadata(two_way_atmospheric_loss)


class TestSystemNoiseTemperature:
    def test_unit_noise_figure(self):
        # F = 0 dB adds no receiver noise
        assert system_noise_temperature(290.0, 0.0) == 290.0

    def test_three_db(self):
        # F = 10 log10(2) dB is a factor 2: 290 + 290 * (2 - 1) = 580 K
        assert system_noise_temperature(290.0, 10 * math.log10(2)) == pytest.approx(580.0)

    def test_cold_antenna(self):
        # 0 + 290 * (10^0.3 - 1) = 288.6261 K
        assert system_noise_temperature(0.0, 3.0) == pytest.approx(288.6261, rel=1e-6)

    def test_metadata(self):
        _check_metadata(system_noise_temperature)


class TestThermalNoisePower:
    def test_value(self):
        # k T B = 1.380649e-23 * 290 * 1e8 = 4.0038821e-13 W
        assert thermal_noise_power(290.0, 1e8) == pytest.approx(4.0038821e-13, rel=1e-7)

    def test_linear_in_bandwidth(self):
        assert thermal_noise_power(300.0, 2e6) == pytest.approx(2 * thermal_noise_power(300.0, 1e6))

    def test_metadata(self):
        _check_metadata(thermal_noise_power)


class TestPulseSnr:
    def test_value(self):
        # 10 log10(1e-12 / 1e-13) = 10 dB
        assert pulse_snr(1e-12, 1e-13) == pytest.approx(10.0)

    def test_equal_powers(self):
        assert pulse_snr(3e-13, 3e-13) == pytest.approx(0.0)

    def test_metadata(self):
        _check_metadata(pulse_snr)


class TestImageSnr:
    def test_value(self):
        # -25 + 10 log10(1000) + 10 log10(1000) = -25 + 30 + 30 = 35 dB
        assert image_snr(-25.0, 1000, 1000) == pytest.approx(35.0)

    def test_no_gain(self):
        assert image_snr(7.5, 1.0, 1) == pytest.approx(7.5)

    def test_metadata(self):
        _check_metadata(image_snr)


class TestValidation:
    def test_transmit_power(self):
        with pytest.raises(ValueError, match="transmit_power"):
            received_power(0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0)

    def test_gain(self):
        with pytest.raises(ValueError, match="gain"):
            received_power(1.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0)

    def test_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            received_power(1.0, 1.0, 0.0, 1.0, 1.0, 1.0, 1.0)

    def test_rcs(self):
        with pytest.raises(ValueError, match="rcs"):
            received_power(1.0, 1.0, 1.0, 0.0, 1.0, 1.0, 1.0)
        with pytest.raises(ValueError, match="rcs"):
            received_power(1.0, 1.0, 1.0, float("nan"), 1.0, 1.0, 1.0)

    def test_slant_range(self):
        with pytest.raises(ValueError, match="slant_range"):
            received_power(1.0, 1.0, 1.0, 1.0, np.array([1.0, 0.0]), 1.0, 1.0)

    def test_system_loss(self):
        with pytest.raises(ValueError, match="system_loss"):
            received_power(1.0, 1.0, 1.0, 1.0, 1.0, 0.5, 1.0)

    def test_atmospheric_loss(self):
        with pytest.raises(ValueError, match="atmospheric_loss"):
            received_power(1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.9)

    def test_shapes_do_not_broadcast(self):
        with pytest.raises(ValueError):
            received_power(1.0, 1.0, 1.0, 1.0, np.ones(3), 1.0, np.ones(2))

    def test_attenuation(self):
        with pytest.raises(ValueError, match="attenuation"):
            two_way_atmospheric_loss(-1.0, 1000.0)

    def test_attenuation_range(self):
        with pytest.raises(ValueError, match="slant_range"):
            two_way_atmospheric_loss(1e-3, 0.0)

    def test_antenna_temperature(self):
        with pytest.raises(ValueError, match="antenna_temperature"):
            system_noise_temperature(-1.0, 3.0)

    def test_noise_figure(self):
        with pytest.raises(ValueError, match="noise_figure"):
            system_noise_temperature(290.0, -1.0)

    def test_system_temperature(self):
        with pytest.raises(ValueError, match="system_temperature"):
            thermal_noise_power(0.0, 1e6)

    def test_bandwidth(self):
        with pytest.raises(ValueError, match="bandwidth"):
            thermal_noise_power(290.0, 0.0)

    def test_received_power_snr(self):
        with pytest.raises(ValueError, match="received_power"):
            pulse_snr(0.0, 1e-13)

    def test_noise_power(self):
        with pytest.raises(ValueError, match="noise_power"):
            pulse_snr(1e-12, 0.0)

    def test_snr_in(self):
        with pytest.raises(ValueError, match="snr_in"):
            image_snr(float("nan"), 1000.0, 1000)

    def test_time_bandwidth_product(self):
        with pytest.raises(ValueError, match="time_bandwidth_product"):
            image_snr(0.0, 0.0, 1000)

    def test_azimuth_samples(self):
        with pytest.raises(ValueError, match="azimuth_samples"):
            image_snr(0.0, 1000.0, 0)
