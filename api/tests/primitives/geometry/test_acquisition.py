import math

import numpy as np
import pytest

from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    beam_center_range,
    closest_approach_range,
    ground_range,
    nadir_point,
    platform_position,
    range_equation,
    slant_range_of_delay,
    two_way_delay,
    wavelength,
)

# Airborne X-band example (handout Table 2, aircraft column)
H = 10e3
THETA_L = math.radians(70.5)
SQUINT = math.radians(1.0)
V = 250.0
F0 = 9.4e9
R0 = 29957.443124
SPEED_OF_LIGHT = 299_792_458.0


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "geometry"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestWavelength:
    def test_x_band(self):
        # lambda = c / f0 = 299792458 / 9.4e9 = 0.0318928
        assert wavelength(F0) == pytest.approx(0.0318928, rel=1e-6)

    def test_metadata(self):
        _check_metadata(wavelength)


class TestPlatformPosition:
    def test_at_closest_approach(self):
        # P(0) = (V * 0, 0, H)
        np.testing.assert_allclose(platform_position(0.0, V, H), [0.0, 0.0, H])

    def test_forward_squint_time(self):
        # P(-2.09164 s) = (250 * -2.09164, 0, 10000) = (-522.91, 0, 10000)
        position = platform_position(-2.09164, V, H)
        assert position.shape == (3,)
        assert position.dtype == np.float64
        np.testing.assert_allclose(position, [-522.91, 0.0, H], rtol=1e-5)

    def test_metadata(self):
        _check_metadata(platform_position)


class TestNadirPoint:
    def test_drops_altitude(self):
        # N = (x_P, y_P, 0)
        np.testing.assert_allclose(nadir_point(np.array([-522.9, 0.0, H])), [-522.9, 0.0, 0.0])

    def test_metadata(self):
        _check_metadata(nadir_point)


class TestClosestApproachRange:
    def test_aircraft(self):
        # R0 = H / cos(70.5 deg) = 10000 / 0.333807 = 29957.4
        assert closest_approach_range(H, THETA_L) == pytest.approx(29957.4, rel=1e-5)

    def test_metadata(self):
        _check_metadata(closest_approach_range)


class TestGroundRange:
    def test_aircraft(self):
        # G = H tan(70.5 deg) = 10000 * 2.823913 = 28239.1
        assert ground_range(H, THETA_L) == pytest.approx(28239.1, rel=1e-5)

    def test_pythagoras(self):
        # R0^2 = H^2 + G^2
        r0 = closest_approach_range(H, THETA_L)
        assert r0**2 == pytest.approx(H**2 + ground_range(H, THETA_L) ** 2, rel=1e-12)

    def test_metadata(self):
        _check_metadata(ground_range)


class TestBeamCenterRange:
    def test_one_degree(self):
        # R(eta_c) = R0 / cos(1 deg) = 29957.4 / 0.9998477 = 29962.0
        assert beam_center_range(R0, SQUINT) == pytest.approx(29962.0, rel=1e-5)

    def test_zero_squint(self):
        assert beam_center_range(R0, 0.0) == R0

    def test_metadata(self):
        _check_metadata(beam_center_range)


class TestBeamCenterCrossingTime:
    def test_forward_squint(self):
        # eta_c = -R0 tan(1 deg) / V = -29957.4 * 0.0174551 / 250 = -2.09164 s
        assert beam_center_crossing_time(R0, SQUINT, V) == pytest.approx(-2.09164, rel=1e-5)

    def test_backward_squint_is_positive(self):
        assert beam_center_crossing_time(R0, -SQUINT, V) > 0

    def test_metadata(self):
        _check_metadata(beam_center_crossing_time)


class TestRangeEquation:
    def test_closest_approach(self):
        # R(0) = sqrt(R0^2) = R0
        assert range_equation(R0, V, 0.0) == pytest.approx(R0, rel=1e-12)

    def test_at_beam_center_crossing(self):
        # R(eta_c)^2 = R0^2 + (V eta_c)^2 = R0^2 (1 + tan^2) = (R0 / cos)^2
        eta_c = beam_center_crossing_time(R0, SQUINT, V)
        assert range_equation(R0, V, eta_c) == pytest.approx(
            beam_center_range(R0, SQUINT), rel=1e-12
        )

    def test_shape_and_symmetry(self):
        eta = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
        r = range_equation(R0, V, eta)
        assert r.shape == eta.shape
        assert r.dtype == np.float64
        np.testing.assert_allclose(r, r[::-1], rtol=1e-12)

    def test_metadata(self):
        _check_metadata(range_equation)


class TestValidation:
    def test_wavelength_frequency(self):
        with pytest.raises(ValueError, match="carrier_frequency"):
            wavelength(0.0)

    def test_platform_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            platform_position(0.0, 0.0, H)

    def test_platform_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            platform_position(0.0, V, -1.0)

    def test_nadir_shape(self):
        with pytest.raises(ValueError, match="shape"):
            nadir_point(np.zeros(2))

    def test_closest_range_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            closest_approach_range(0.0, THETA_L)

    def test_look_angle_zero(self):
        with pytest.raises(ValueError, match="look_angle"):
            ground_range(H, 0.0)

    def test_look_angle_horizon(self):
        with pytest.raises(ValueError, match="look_angle"):
            closest_approach_range(H, math.pi / 2)

    def test_beam_center_range_closest(self):
        with pytest.raises(ValueError, match="closest_range"):
            beam_center_range(0.0, SQUINT)

    def test_beam_center_range_squint(self):
        with pytest.raises(ValueError, match="squint"):
            beam_center_range(R0, math.pi / 2)

    def test_crossing_time_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            beam_center_crossing_time(R0, SQUINT, 0.0)

    def test_range_equation_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            range_equation(R0, -V, 0.0)

    def test_nan_rejected(self):
        with pytest.raises(ValueError, match="altitude"):
            ground_range(float("nan"), THETA_L)

    def test_ground_range_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            ground_range(0.0, THETA_L)

    def test_ground_range_horizon(self):
        with pytest.raises(ValueError, match="look_angle"):
            ground_range(H, math.pi / 2)

    def test_look_angle_negative(self):
        with pytest.raises(ValueError, match="look_angle"):
            closest_approach_range(H, -0.1)

    def test_beam_center_range_squint_negative(self):
        with pytest.raises(ValueError, match="squint"):
            beam_center_range(R0, -math.pi / 2)

    def test_crossing_time_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            beam_center_crossing_time(0.0, SQUINT, V)

    def test_crossing_time_squint(self):
        with pytest.raises(ValueError, match="squint"):
            beam_center_crossing_time(R0, math.pi / 2, V)

    def test_range_equation_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            range_equation(0.0, V, 0.0)


class TestSlantRangeOfDelay:
    def test_hand_value(self):
        # R = c tau / 2 = c * 1e-4 for tau = 2e-4 s
        assert slant_range_of_delay(2e-4) == pytest.approx(29979.2458, rel=1e-12)

    def test_shape_is_kept(self):
        assert slant_range_of_delay(np.full((2, 3), 1e-4)).shape == (2, 3)

    def test_round_trip(self):
        t = np.array([1e-4, 2e-4, 3.5e-4])
        np.testing.assert_allclose(two_way_delay(slant_range_of_delay(t)), t, rtol=1e-12)

    def test_metadata(self):
        meta = slant_range_of_delay.__primitive__
        assert meta.equation.strip() and meta.symbols
        assert meta.group == "geometry"


class TestTwoWayDelay:
    def test_hand_value(self):
        assert two_way_delay(29979.2458) == pytest.approx(2e-4, rel=1e-9)

    def test_metadata(self):
        meta = two_way_delay.__primitive__
        assert meta.equation.strip() and meta.symbols
        assert meta.group == "geometry"


class TestDelayValidation:
    def test_delay_zero(self):
        with pytest.raises(ValueError, match="delay"):
            slant_range_of_delay(0.0)

    def test_delay_nan(self):
        with pytest.raises(ValueError, match="delay"):
            slant_range_of_delay(np.nan)

    def test_slant_range_negative(self):
        with pytest.raises(ValueError, match="slant_range"):
            two_way_delay(-1.0)
