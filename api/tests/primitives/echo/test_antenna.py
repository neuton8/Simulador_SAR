import dataclasses
import math

import numpy as np
import pytest

import scenes
from sar_sim.primitives.echo.antenna import (
    _array_main_lobe,
    antenna_beams,
    antenna_directivity,
    antenna_planes,
    azimuth_beam,
    beam_angles,
    evaluate_plane,
    full_plane_pattern,
    ground_grid,
    main_lobe_interval,
    plane_beam,
    sinc_beam_pattern,
    sinc_pattern,
    sinc_support_angle,
    two_way_pattern,
)
from sar_sim.primitives.echo.array import array_beam_pattern, array_pattern
from sar_sim.primitives.geometry.beam import beamwidth
from sar_sim.stages.antenna_design import antenna_design

# Airborne X-band example (handout Table 2, aircraft column), squint 1 deg
H = 10e3
THETA_L = math.radians(70.5)
SQUINT = math.radians(1.0)
V = 250.0
G = H * math.tan(THETA_L)
R0 = H / math.cos(THETA_L)
ETA_C = -2.09164
# theta_s = theta_bw / 0.886 = lambda / L_a, with lambda = c / 9.4 GHz and L_a = 1 m
LAM = 299_792_458.0 / 9.4e9
AZ_SUPPORT = LAM
UNIFORM = {
    "azimuth": {"num_elements": 64, "spacing": 1 / 64, "taper": "uniform"},
    "elevation": {"num_elements": 15, "spacing": 0.016, "taper": "uniform"},
}
TAYLOR = {
    "azimuth": {
        "num_elements": 64,
        "spacing": 1 / 64,
        "taper": "taylor",
        "taylor_nbar": 4,
        "sidelobe_level": 30.0,
    },
    "elevation": {
        "num_elements": 15,
        "spacing": 0.016,
        "taper": "taylor",
        "taylor_nbar": 4,
        "sidelobe_level": 30.0,
    },
}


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


class TestSincPattern:
    def test_equals_the_main_lobe_pattern_inside_it(self):
        bw = 0.03
        theta = np.linspace(-bw / 0.886, bw / 0.886, 101)[1:-1]
        np.testing.assert_allclose(
            sinc_pattern(theta, bw), sinc_beam_pattern(theta, bw), atol=1e-15
        )

    def test_first_sidelobe(self):
        # |sinc(u)| peaks near u = 1.43 at 0.2172 -> -13.26 dB
        bw = 0.03
        theta = np.linspace(bw / 0.886, 3 * bw / 0.886, 20001)
        peak = float(sinc_pattern(theta, bw).max())
        assert 20 * math.log10(peak) == pytest.approx(-13.26, abs=0.01)

    def test_shape_and_dtype(self):
        out = sinc_pattern(np.zeros((2, 3)), 0.03)
        assert out.shape == (2, 3)
        assert out.dtype == np.float64

    def test_metadata(self):
        _check_metadata(sinc_pattern)


class TestPlaneBeam:
    def test_sinc2_is_exact(self):
        b = plane_beam("sinc2", LAM, 1.0)
        assert b.pattern == "sinc2"
        assert b.beamwidth == beamwidth(LAM, 1.0)
        assert b.support == sinc_support_angle(beamwidth(LAM, 1.0))
        assert b.equivalent_length == 1.0
        assert b.positions == () and b.weights == ()

    def test_uniform_array_matches_the_aperture(self):
        b = plane_beam("array", LAM, 1.0, UNIFORM["azimuth"])
        assert b.pattern == "array"
        assert b.equivalent_length == pytest.approx(1.0, rel=2e-4)
        assert b.beamwidth == pytest.approx(beamwidth(LAM, 1.0), rel=2e-4)
        assert len(b.positions) == len(b.weights) == 64
        assert b.spacing == 1 / 64

    def test_taylor_is_wider(self):
        uniform = plane_beam("array", LAM, 1.0, UNIFORM["azimuth"])
        taylor = plane_beam("array", LAM, 1.0, TAYLOR["azimuth"])
        assert taylor.beamwidth > uniform.beamwidth
        assert taylor.support > uniform.support
        assert taylor.equivalent_length < 1.0

    def test_evaluate_plane_sinc2(self):
        b = plane_beam("sinc2", LAM, 1.0)
        theta = np.linspace(-0.05, 0.05, 101)
        np.testing.assert_array_equal(
            evaluate_plane(b, theta), sinc_beam_pattern(theta, b.beamwidth)
        )

    def test_evaluate_plane_array(self):
        b = plane_beam("array", LAM, 1.0, TAYLOR["azimuth"])
        theta = np.linspace(-0.08, 0.08, 101)
        expected = array_beam_pattern(
            theta, np.array(b.positions), np.array(b.weights), b.spacing, LAM, b.support
        )
        np.testing.assert_array_equal(evaluate_plane(b, theta), expected)
        assert float(evaluate_plane(b, 0.0)) == pytest.approx(1.0, abs=1e-15)
        assert float(evaluate_plane(b, 1.01 * b.support)) == 0.0

    def test_full_plane_pattern_has_sidelobes(self):
        sinc = plane_beam("sinc2", LAM, 1.0)
        arr = plane_beam("array", LAM, 1.0, TAYLOR["azimuth"])
        theta = 2.0 * arr.support
        assert float(full_plane_pattern(sinc, 1.5 * sinc.support)) > 0
        expected = array_pattern(
            theta, np.array(arr.positions), np.array(arr.weights), arr.spacing, LAM
        )
        assert float(full_plane_pattern(arr, theta)) == pytest.approx(float(expected), rel=1e-15)
        assert float(full_plane_pattern(arr, theta)) > 0

    def test_planes_come_azimuth_first(self):
        az, el = antenna_planes("array", LAM, 1.0, 0.24, UNIFORM)
        assert az.length == 1.0 and el.length == 0.24
        assert az.beamwidth < el.beamwidth
        az2, el2 = antenna_planes("sinc2", LAM, 1.0, 0.24)
        assert az2.beamwidth == beamwidth(LAM, 1.0)
        assert el2.beamwidth == beamwidth(LAM, 0.24)

    def test_main_lobe_measurement_is_cached(self):
        plane = {"num_elements": 33, "spacing": 0.0301, "taper": "hamming"}
        plane_beam("array", LAM, 33 * 0.0301, plane)
        hits = _array_main_lobe.cache_info().hits
        plane_beam("array", LAM, 33 * 0.0301, plane)
        assert _array_main_lobe.cache_info().hits == hits + 1


class TestAntennaDirectivity:
    def test_sinc2(self):
        # D = 10 log10(4 pi * 1 * 0.24 / lambda^2) = 34.7204 dBi, taper efficiency 1
        az, el = antenna_planes("sinc2", LAM, 1.0, 0.24)
        assert antenna_directivity(az, el) == pytest.approx(34.7204, abs=1e-4)
        design = antenna_design(carrier_frequency=9.4e9, antenna_length=1.0, antenna_height=0.24)
        assert antenna_directivity(az, el) == pytest.approx(design["directivity"], abs=1e-12)

    def test_taylor_array_matches_the_antenna_design(self):
        az, el = antenna_planes("array", LAM, 1.0, 0.24, TAYLOR)
        design = antenna_design(
            carrier_frequency=9.4e9,
            antenna_length=1.0,
            antenna_height=0.24,
            beam_pattern="array",
            array=TAYLOR,
        )
        assert antenna_directivity(az, el) == pytest.approx(design["directivity"], abs=1e-12)
        sinc_az, sinc_el = antenna_planes("sinc2", LAM, 1.0, 0.24)
        assert antenna_directivity(az, el) < antenna_directivity(sinc_az, sinc_el)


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

    def test_sinc_pattern_beamwidth(self):
        with pytest.raises(ValueError, match="beamwidth"):
            sinc_pattern(0.0, 0.0)

    def test_plane_beam_array_without_plane(self):
        with pytest.raises(ValueError, match="needs the array design"):
            plane_beam("array", LAM, 1.0)

    def test_plane_beam_sinc2_with_plane(self):
        with pytest.raises(ValueError, match="only used with"):
            plane_beam("sinc2", LAM, 1.0, UNIFORM["azimuth"])

    def test_plane_beam_unknown_pattern(self):
        with pytest.raises(ValueError, match="beam_pattern"):
            plane_beam("rect", LAM, 1.0)

    def test_plane_beam_length_mismatch(self):
        with pytest.raises(ValueError, match="num_elements"):
            plane_beam("array", LAM, 0.9, UNIFORM["azimuth"])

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


class TestParameterObjectBeams:
    def test_antenna_beams_of_the_sinc2_antenna(self):
        assert antenna_beams(scenes.ANTENNA, LAM) == antenna_planes("sinc2", LAM, 1.0, 0.24)

    def test_antenna_beams_of_the_array_antenna(self):
        expected = antenna_planes("array", LAM, 1.0, 0.24, dataclasses.asdict(scenes.TAYLOR))
        assert antenna_beams(scenes.ARRAY_ANTENNA, LAM) == expected

    def test_azimuth_beam_of_the_sinc2_antenna(self):
        assert azimuth_beam(scenes.ANTENNA, LAM) == plane_beam("sinc2", LAM, 1.0)

    def test_azimuth_beam_of_the_array_antenna(self):
        assert (
            azimuth_beam(scenes.ARRAY_ANTENNA, LAM) == antenna_beams(scenes.ARRAY_ANTENNA, LAM)[0]
        )
