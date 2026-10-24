import math

import numpy as np
import pytest

from sar_sim.primitives.echo.antenna import (
    beam_angles,
    beam_support_angle,
    evaluate_beam_pattern,
    ground_grid,
    main_lobe_interval,
    sinc_beam_pattern,
    sinc_support_angle,
    two_way_pattern,
)

# Airborne X-band example (handout Table 2, aircraft column), squint 1 deg
H = 10e3
THETA_L = math.radians(70.5)
SQUINT = math.radians(1.0)
V = 250.0
G = H * math.tan(THETA_L)
R0 = H / math.cos(THETA_L)
ETA_C = -2.09164
# theta_s = theta_bw / 0.886 = lambda / L_a, with lambda = c / 9.4 GHz and L_a = 1 m
AZ_SUPPORT = 299_792_458.0 / 9.4e9


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "echo"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestBeamAngles:
    def test_scene_centre_from_p1_is_on_boresight(self):
        # From P1 the scene centre (0, G) is at the beam centre: both angles are ~0.
        az, el = beam_angles(0.0, G, ETA_C, V, H, THETA_L, SQUINT)
        assert float(az) == pytest.approx(0.0, abs=1e-6)
        assert float(el) == pytest.approx(0.0, abs=1e-6)

    def test_elevation_does_not_depend_on_slow_time(self):
        _, el = beam_angles(0.0, G + 500.0, np.array([-3.0, 0.0, 3.0]), V, H, THETA_L, SQUINT)
        assert el.shape == (3,)
        assert np.ptp(el) == 0.0
        # theta_el = arctan((G + 500) / H) - theta_l
        assert el[0] == pytest.approx(math.atan((G + 500.0) / H) - THETA_L, rel=1e-12)

    def test_azimuth_at_zero_doppler_is_minus_squint(self):
        # At eta' = 0 the platform is abeam of x = 0: arctan(0) - squint = -squint.
        az, _ = beam_angles(0.0, G, 0.0, V, H, THETA_L, SQUINT)
        assert float(az) == pytest.approx(-SQUINT, rel=1e-12)

    def test_broadcast_shape_and_dtype(self):
        az, el = beam_angles(np.zeros((1, 4)), np.full((3, 1), G), 0.0, V, H, THETA_L, SQUINT)
        assert az.shape == el.shape == (3, 4)
        assert az.dtype == el.dtype == np.float64

    def test_metadata(self):
        _check_metadata(beam_angles)


class TestSincBeamPattern:
    def test_peak(self):
        assert float(sinc_beam_pattern(0.0, 0.03)) == 1.0

    def test_half_power_edge(self):
        # u = 0.886 (bw/2) / bw = 0.443, p = sinc(0.443) = sin(pi 0.443) / (pi 0.443) = 0.70704
        bw = 0.03
        assert float(sinc_beam_pattern(bw / 2, bw)) == pytest.approx(np.sinc(0.443), rel=1e-9)
        assert float(sinc_beam_pattern(bw / 2, bw)) == pytest.approx(0.707043, rel=1e-5)

    def test_zero_from_the_first_null(self):
        bw = 0.03
        null = bw / 0.886
        # sinc(1) = 0 up to rounding; beyond the null the pattern is cut to exactly 0
        assert float(sinc_beam_pattern(null, bw)) == pytest.approx(0.0, abs=1e-12)
        assert float(sinc_beam_pattern(1.01 * null, bw)) == 0.0
        assert float(sinc_beam_pattern(1.5 * null, bw)) == 0.0
        assert float(sinc_beam_pattern(0.99 * null, bw)) > 0.0

    def test_symmetric(self):
        angles = np.linspace(-0.05, 0.05, 11)
        np.testing.assert_allclose(
            sinc_beam_pattern(angles, 0.03), sinc_beam_pattern(-angles, 0.03)
        )

    def test_shape_dtype(self):
        result = sinc_beam_pattern(np.zeros((2, 3)), 0.03)
        assert result.shape == (2, 3)
        assert result.dtype == np.float64

    def test_metadata(self):
        _check_metadata(sinc_beam_pattern)


class TestTwoWayPattern:
    def test_product_of_squares(self):
        # 0.5^2 * 0.8^2 = 0.25 * 0.64 = 0.16
        assert float(two_way_pattern(0.5, 0.8)) == pytest.approx(0.16, rel=1e-12)

    def test_broadcast(self):
        result = two_way_pattern(np.ones((3, 1)), np.ones((1, 4)) * 0.5)
        assert result.shape == (3, 4)
        np.testing.assert_allclose(result, 0.25)

    def test_metadata(self):
        _check_metadata(two_way_pattern)


class TestSincSupportAngle:
    def test_value(self):
        # theta_s = 0.886 / 0.886 = 1
        assert sinc_support_angle(0.886) == pytest.approx(1.0, rel=1e-12)

    def test_is_the_first_null(self):
        bw = 0.0318928
        assert float(sinc_beam_pattern(sinc_support_angle(bw), bw)) == pytest.approx(0.0, abs=1e-12)

    def test_metadata(self):
        _check_metadata(sinc_support_angle)


class TestMainLobeInterval:
    def test_defaults(self):
        # eta' = -(R0 / V) tan(squint -/+ ... ) : start = -119.83 tan(1 deg + 1.8273 deg) ...
        start, end = main_lobe_interval(0.0, R0, V, SQUINT, AZ_SUPPORT)
        assert start == pytest.approx(-5.917937, abs=1e-5)
        assert end == pytest.approx(1.730405, abs=1e-5)

    def test_edges_are_the_first_nulls(self):
        start, end = main_lobe_interval(0.0, R0, V, SQUINT, AZ_SUPPORT)
        az_start, _ = beam_angles(0.0, G, start, V, H, THETA_L, SQUINT)
        az_end, _ = beam_angles(0.0, G, end, V, H, THETA_L, SQUINT)
        assert float(az_start) == pytest.approx(AZ_SUPPORT, abs=1e-9)
        assert float(az_end) == pytest.approx(-AZ_SUPPORT, abs=1e-9)

    def test_shifts_with_the_zero_doppler_time(self):
        a, b = main_lobe_interval(0.0, R0, V, SQUINT, AZ_SUPPORT)
        c, d = main_lobe_interval(2.0, R0, V, SQUINT, AZ_SUPPORT)
        assert c - a == pytest.approx(2.0, rel=1e-12)
        assert d - b == pytest.approx(2.0, rel=1e-12)

    def test_metadata(self):
        _check_metadata(main_lobe_interval)


class TestGroundGrid:
    def test_shapes_and_order(self):
        x, y = ground_grid(H, THETA_L, SQUINT, -522.9, AZ_SUPPORT, 0.1328867, 11)
        assert x.shape == y.shape == (11,)
        assert x.dtype == y.dtype == np.float64
        assert np.all(np.diff(x) > 0)
        assert np.all(np.diff(y) > 0)

    def test_small_case_endpoints(self):
        # H = 1000, theta_l = 45 deg, no squint, supports 0.1 rad, margin 1: theta = 45 deg -/+ 0.1
        theta_l = math.pi / 4
        x, y = ground_grid(1000.0, theta_l, 0.0, 0.0, 0.1, 0.1, 3, margin=1.0)
        y_lo = 1000.0 * math.tan(theta_l - 0.1)
        y_hi = 1000.0 * math.tan(theta_l + 0.1)
        slant = math.hypot(1000.0, y_hi)
        assert y[0] == pytest.approx(y_lo, rel=1e-12)
        assert y[-1] == pytest.approx(y_hi, rel=1e-12)
        assert x[0] == pytest.approx(slant * math.tan(-0.1), rel=1e-12)
        assert x[-1] == pytest.approx(slant * math.tan(0.1), rel=1e-12)

    def test_covers_the_main_lobe(self):
        x, y = ground_grid(H, THETA_L, SQUINT, -522.9, AZ_SUPPORT, 0.1328867, 101)
        assert y[0] < G < y[-1]
        assert x[0] < 0.0 < x[-1]

    def test_metadata(self):
        _check_metadata(ground_grid)


class TestPatternDispatch:
    def test_sinc2(self):
        np.testing.assert_allclose(
            evaluate_beam_pattern("sinc2", np.array([0.0, 0.01]), 0.03),
            sinc_beam_pattern(np.array([0.0, 0.01]), 0.03),
        )
        assert beam_support_angle("sinc2", 0.886) == pytest.approx(1.0)

    def test_unknown_pattern(self):
        with pytest.raises(ValueError, match="beam_pattern"):
            evaluate_beam_pattern("rect", 0.0, 0.03)
        with pytest.raises(ValueError, match="beam_pattern"):
            beam_support_angle("rect", 0.03)


class TestValidation:
    def test_angles_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            beam_angles(0.0, G, 0.0, 0.0, H, THETA_L, SQUINT)

    def test_angles_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            beam_angles(0.0, G, 0.0, V, 0.0, THETA_L, SQUINT)

    def test_angles_look_angle(self):
        with pytest.raises(ValueError, match="look_angle"):
            beam_angles(0.0, G, 0.0, V, H, 0.0, SQUINT)

    def test_angles_squint(self):
        with pytest.raises(ValueError, match="squint"):
            beam_angles(0.0, G, 0.0, V, H, THETA_L, math.pi / 2)

    def test_angles_negative_ground_range(self):
        with pytest.raises(ValueError, match="y must be >= 0"):
            beam_angles(0.0, -1.0, 0.0, V, H, THETA_L, SQUINT)

    def test_pattern_beamwidth(self):
        with pytest.raises(ValueError, match="beamwidth"):
            sinc_beam_pattern(0.0, 0.0)

    def test_two_way_negative(self):
        with pytest.raises(ValueError, match="azimuth_pattern"):
            two_way_pattern(-0.1, 0.5)

    def test_two_way_not_finite(self):
        with pytest.raises(ValueError, match="elevation_pattern"):
            two_way_pattern(0.5, float("nan"))

    def test_support_beamwidth(self):
        with pytest.raises(ValueError, match="beamwidth"):
            sinc_support_angle(-1.0)

    def test_interval_time(self):
        with pytest.raises(ValueError, match="zero_doppler_time"):
            main_lobe_interval(float("nan"), R0, V, SQUINT, AZ_SUPPORT)

    def test_interval_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            main_lobe_interval(0.0, 0.0, V, SQUINT, AZ_SUPPORT)

    def test_interval_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            main_lobe_interval(0.0, R0, 0.0, SQUINT, AZ_SUPPORT)

    def test_interval_support(self):
        with pytest.raises(ValueError, match="support_angle"):
            main_lobe_interval(0.0, R0, V, SQUINT, 0.0)

    def test_interval_horizon(self):
        with pytest.raises(ValueError, match="pi/2"):
            main_lobe_interval(0.0, R0, V, SQUINT, 1.6)

    def test_grid_points(self):
        with pytest.raises(ValueError, match="num_points"):
            ground_grid(H, THETA_L, SQUINT, 0.0, AZ_SUPPORT, 0.13, 1)

    def test_grid_margin(self):
        with pytest.raises(ValueError, match="margin"):
            ground_grid(H, THETA_L, SQUINT, 0.0, AZ_SUPPORT, 0.13, 11, margin=0.0)

    def test_grid_supports(self):
        with pytest.raises(ValueError, match="azimuth_support"):
            ground_grid(H, THETA_L, SQUINT, 0.0, 0.0, 0.13, 11)
        with pytest.raises(ValueError, match="elevation_support"):
            ground_grid(H, THETA_L, SQUINT, 0.0, AZ_SUPPORT, 0.0, 11)

    def test_grid_horizon(self):
        with pytest.raises(ValueError, match="pi/2"):
            ground_grid(H, THETA_L, SQUINT, 0.0, 1.3, 0.13, 11)

    def test_grid_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            ground_grid(0.0, THETA_L, SQUINT, 0.0, AZ_SUPPORT, 0.13, 11)
