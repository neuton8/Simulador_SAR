import math

import pytest

from sar_sim.primitives.geometry.swath import (
    echo_duration,
    ground_range_resolution,
    pulses_in_flight,
    receive_window,
    samples_in_window,
    slant_range_resolution,
    swath_samples,
    swath_width,
    window_slant_extent,
)

# Airborne X-band example (handout Table 2, aircraft column)
PRF = 600.0
T = 10e-6
FS = 120e6
R_NEAR = 25731.4
R_FAR = 36006.7
T_WIN = 1656.67e-6
T_ECHO = 78.549e-6


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "geometry"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestSwathWidth:
    def test_slant(self):
        # W = R_far - R_near = 36006.7 - 25731.4 = 10275.3
        assert swath_width(R_NEAR, R_FAR) == pytest.approx(10275.3, rel=1e-9)

    def test_metadata(self):
        _check_metadata(swath_width)


class TestReceiveWindow:
    def test_aircraft(self):
        # T_win = 1/600 - 10e-6 = 1.656667e-3 s
        assert receive_window(PRF, T) == pytest.approx(1656.67e-6, rel=1e-5)

    def test_metadata(self):
        _check_metadata(receive_window)


class TestWindowSlantExtent:
    def test_aircraft(self):
        # dR_max = c T_win / 2 = 299792458 * 1.65667e-3 / 2 = 248328 m
        assert window_slant_extent(T_WIN) == pytest.approx(248328.0, rel=1e-5)

    def test_metadata(self):
        _check_metadata(window_slant_extent)


class TestEchoDuration:
    def test_aircraft(self):
        # T_echo = 2 * 10275.3 / c + 10e-6 = 68.549e-6 + 10e-6 = 78.549e-6 s
        assert echo_duration(R_NEAR, R_FAR, T) == pytest.approx(78.549e-6, rel=1e-5)

    def test_metadata(self):
        _check_metadata(echo_duration)


class TestSamplesInWindow:
    def test_aircraft(self):
        # N_max = floor(1.65667e-3 * 120e6) = floor(198800.4)
        n = samples_in_window(T_WIN, FS)
        assert isinstance(n, int)
        assert n == pytest.approx(198800, abs=1)

    def test_exact_value(self):
        # floor(0.5e-6 * 3e6) = floor(1.5)
        assert samples_in_window(0.5e-6, 3e6) == 1

    def test_metadata(self):
        _check_metadata(samples_in_window)


class TestSwathSamples:
    def test_aircraft(self):
        # N_swath = ceil(78.549e-6 * 120e6) = ceil(9425.9) = 9426
        n = swath_samples(T_ECHO, FS)
        assert isinstance(n, int)
        assert n == pytest.approx(9426, abs=1)

    def test_exact_value(self):
        # ceil(0.5e-6 * 3e6) = ceil(1.5)
        assert swath_samples(0.5e-6, 3e6) == 2

    def test_metadata(self):
        _check_metadata(swath_samples)


class TestPulsesInFlight:
    def test_aircraft_is_zero(self):
        # n = floor(2 * 25731.4 * 600 / c) = floor(0.103)
        assert pulses_in_flight(R_NEAR, PRF) == 0

    def test_satellite(self):
        # n = floor(2 * 850e3 * 1700 / c) = floor(9.64) = 9
        assert pulses_in_flight(850e3, 1700.0) == 9

    def test_metadata(self):
        _check_metadata(pulses_in_flight)


class TestSlantRangeResolution:
    def test_aircraft(self):
        # rho_r = c * 8.86e-9 / 2 = 1.32808 m
        assert slant_range_resolution(8.86e-9) == pytest.approx(1.32808, rel=1e-5)

    def test_metadata(self):
        _check_metadata(slant_range_resolution)


class TestGroundRangeResolution:
    def test_center(self):
        # rho_g = 1.32808 / sin(70.5 deg) = 1.32808 / 0.942641 = 1.40889
        assert ground_range_resolution(1.32808, math.radians(70.5)) == pytest.approx(
            1.40889, rel=1e-5
        )

    def test_near_is_worse_than_far(self):
        near = ground_range_resolution(1.0, math.radians(67.1271))
        far = ground_range_resolution(1.0, math.radians(73.8729))
        assert near > far

    def test_nadir_limit_is_slant(self):
        # sin(pi/2) = 1
        assert ground_range_resolution(1.5, math.pi / 2) == pytest.approx(1.5, rel=1e-12)

    def test_metadata(self):
        _check_metadata(ground_range_resolution)


class TestValidation:
    def test_swath_near(self):
        with pytest.raises(ValueError, match="near_range"):
            swath_width(0.0, 10.0)

    def test_swath_far_not_beyond_near(self):
        with pytest.raises(ValueError, match="far_range"):
            swath_width(10.0, 10.0)

    def test_receive_window_prf(self):
        with pytest.raises(ValueError, match="prf"):
            receive_window(0.0, T)

    def test_receive_window_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            receive_window(PRF, 0.0)

    def test_pulse_fills_the_period(self):
        with pytest.raises(ValueError, match="no receive window"):
            receive_window(1e5, 10e-6)

    def test_window_extent(self):
        with pytest.raises(ValueError, match="receive_window"):
            window_slant_extent(0.0)

    def test_echo_duration_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            echo_duration(R_NEAR, R_FAR, 0.0)

    def test_samples_in_window_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            samples_in_window(T_WIN, 0.0)

    def test_swath_samples_duration(self):
        with pytest.raises(ValueError, match="echo_duration"):
            swath_samples(0.0, FS)

    def test_pulses_prf(self):
        with pytest.raises(ValueError, match="prf"):
            pulses_in_flight(R_NEAR, 0.0)

    def test_slant_resolution(self):
        with pytest.raises(ValueError, match="time_resolution"):
            slant_range_resolution(0.0)

    def test_ground_resolution_slant(self):
        with pytest.raises(ValueError, match="slant_resolution"):
            ground_range_resolution(0.0, 1.0)

    def test_ground_resolution_angle_zero(self):
        with pytest.raises(ValueError, match="incidence_angle"):
            ground_range_resolution(1.0, 0.0)

    def test_ground_resolution_angle_past_vertical(self):
        with pytest.raises(ValueError, match="incidence_angle"):
            ground_range_resolution(1.0, 2.0)

    def test_echo_duration_near(self):
        with pytest.raises(ValueError, match="near_range"):
            echo_duration(0.0, R_FAR, T)

    def test_echo_duration_far_not_beyond_near(self):
        with pytest.raises(ValueError, match="far_range"):
            echo_duration(R_NEAR, R_NEAR, T)

    def test_samples_in_window_window(self):
        with pytest.raises(ValueError, match="receive_window"):
            samples_in_window(0.0, FS)

    def test_swath_samples_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            swath_samples(T_ECHO, 0.0)

    def test_pulses_near_range(self):
        with pytest.raises(ValueError, match="near_range"):
            pulses_in_flight(0.0, PRF)

    def test_ground_resolution_angle_negative(self):
        with pytest.raises(ValueError, match="incidence_angle"):
            ground_range_resolution(1.0, -0.1)
