import math

import numpy as np
import pytest

from sar_sim.primitives.geometry.beam import (
    beam_edge_angles,
    beamwidth,
    equivalent_length,
    footprint_boundary,
    real_aperture_resolution,
)

H = 10e3
THETA_L = math.radians(70.5)
SQUINT = math.radians(1.0)
LAMBDA = 0.0318928
THETA_AZ = 0.028257
THETA_EL = 0.117738
R_CENTER = 29962.0


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "geometry"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestBeamwidth:
    def test_azimuth(self):
        # theta_bw = 0.886 * 0.0318928 / 1 = 0.028257 rad
        assert beamwidth(LAMBDA, 1.0) == pytest.approx(0.028257, rel=1e-4)

    def test_elevation(self):
        # theta_el = 0.886 * 0.0318928 / 0.24 = 0.117738 rad
        assert beamwidth(LAMBDA, 0.24) == pytest.approx(0.117738, rel=1e-4)

    def test_metadata(self):
        _check_metadata(beamwidth)


class TestEquivalentLength:
    def test_inverts_beamwidth(self):
        # L_eq = 0.886 lambda / (0.886 lambda / L) = L
        assert equivalent_length(LAMBDA, beamwidth(LAMBDA, 1.0)) == pytest.approx(1.0, rel=1e-15)

    def test_value(self):
        # 0.886 * 0.0318928 / 0.035868 = 0.78785 m
        assert equivalent_length(LAMBDA, 0.035868) == pytest.approx(0.78784, rel=1e-4)

    def test_metadata(self):
        _check_metadata(equivalent_length)


class TestBeamEdgeAngles:
    def test_aircraft(self):
        # theta_near, theta_far = 70.5 deg -/+ 6.7459/2 deg = 67.1271 deg, 73.8729 deg
        near, far = beam_edge_angles(THETA_L, THETA_EL)
        assert math.degrees(near) == pytest.approx(67.1271, abs=1e-3)
        assert math.degrees(far) == pytest.approx(73.8729, abs=1e-3)

    def test_symmetric_about_look_angle(self):
        near, far = beam_edge_angles(THETA_L, THETA_EL)
        assert (near + far) / 2 == pytest.approx(THETA_L, rel=1e-12)

    def test_metadata(self):
        _check_metadata(beam_edge_angles)


class TestFootprintBoundary:
    def _footprint(self, **overrides):
        args = dict(
            altitude=H,
            look_angle=THETA_L,
            squint=SQUINT,
            azimuth_beamwidth=THETA_AZ,
            elevation_beamwidth=THETA_EL,
            platform_x=-522.909,
        )
        args.update(overrides)
        return footprint_boundary(**args)

    def test_shape_and_dtype(self):
        x, y = self._footprint()
        assert x.shape == y.shape == (64,)
        assert x.dtype == y.dtype == np.float64

    def test_forward_point(self):
        # k = 0: theta = theta_l, theta_sq = theta_rc + theta_bw/2
        # x = x_P1 + R0 tan(theta_sq), y = G0
        x, y = self._footprint()
        r0 = H / math.cos(THETA_L)
        assert x[0] == pytest.approx(-522.909 + r0 * math.tan(SQUINT + THETA_AZ / 2), rel=1e-12)
        assert y[0] == pytest.approx(H * math.tan(THETA_L), rel=1e-12)

    def test_far_point(self):
        # k = n/4: phi = pi/2, theta = theta_far, y = H tan(theta_far)
        x, y = self._footprint()
        _, far = beam_edge_angles(THETA_L, THETA_EL)
        assert y[16] == pytest.approx(H * math.tan(far), rel=1e-12)

    def test_near_point(self):
        # k = 3n/4: phi = 3 pi/2, theta = theta_near
        _, y = self._footprint()
        near, _ = beam_edge_angles(THETA_L, THETA_EL)
        assert y[48] == pytest.approx(H * math.tan(near), rel=1e-12)

    def test_centered_on_target_at_zero_squint(self):
        # squint 0, platform_x 0: x(phi) is odd in cos(phi), so the contour straddles x = 0
        x, _ = self._footprint(squint=0.0, platform_x=0.0)
        assert x.min() < 0 < x.max()

    def test_num_points(self):
        x, y = self._footprint(num_points=8)
        assert x.shape == y.shape == (8,)

    def test_metadata(self):
        _check_metadata(footprint_boundary)


class TestRealApertureResolution:
    def test_aircraft(self):
        # rho'_a = R(eta_c) theta_bw = 29962.0 * 0.028257 = 846.6 m
        assert real_aperture_resolution(R_CENTER, THETA_AZ) == pytest.approx(846.64, rel=1e-4)

    def test_metadata(self):
        _check_metadata(real_aperture_resolution)


class TestValidation:
    def test_beamwidth_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            beamwidth(0.0, 1.0)

    def test_beamwidth_dimension(self):
        with pytest.raises(ValueError, match="antenna_dimension"):
            beamwidth(LAMBDA, -1.0)

    def test_edge_angles_look_angle(self):
        with pytest.raises(ValueError, match="look_angle"):
            beam_edge_angles(0.0, THETA_EL)

    def test_edge_angles_beamwidth(self):
        with pytest.raises(ValueError, match="elevation_beamwidth"):
            beam_edge_angles(THETA_L, 0.0)

    def test_beam_includes_nadir(self):
        with pytest.raises(ValueError, match="nadir"):
            beam_edge_angles(math.radians(2.0), THETA_EL)

    def test_far_edge_above_horizon(self):
        with pytest.raises(ValueError, match="horizon"):
            beam_edge_angles(math.radians(88.0), THETA_EL)

    def test_footprint_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            footprint_boundary(0.0, THETA_L, SQUINT, THETA_AZ, THETA_EL, 0.0)

    def test_footprint_squint(self):
        with pytest.raises(ValueError, match="squint"):
            footprint_boundary(H, THETA_L, math.pi / 2, THETA_AZ, THETA_EL, 0.0)

    def test_footprint_azimuth_beamwidth(self):
        with pytest.raises(ValueError, match="azimuth_beamwidth"):
            footprint_boundary(H, THETA_L, SQUINT, 0.0, THETA_EL, 0.0)

    def test_footprint_beam_past_horizon_in_azimuth(self):
        with pytest.raises(ValueError, match="pi/2"):
            footprint_boundary(H, THETA_L, math.radians(80.0), math.radians(40.0), THETA_EL, 0.0)

    def test_footprint_num_points(self):
        with pytest.raises(ValueError, match="num_points"):
            footprint_boundary(H, THETA_L, SQUINT, THETA_AZ, THETA_EL, 0.0, num_points=4)

    def test_equivalent_length_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            equivalent_length(0.0, THETA_AZ)

    def test_equivalent_length_beamwidth(self):
        with pytest.raises(ValueError, match="beamwidth"):
            equivalent_length(LAMBDA, 0.0)

    def test_real_aperture_range(self):
        with pytest.raises(ValueError, match="beam_center_range"):
            real_aperture_resolution(0.0, THETA_AZ)

    def test_real_aperture_beamwidth(self):
        with pytest.raises(ValueError, match="azimuth_beamwidth"):
            real_aperture_resolution(R_CENTER, 0.0)

    def test_footprint_look_angle(self):
        with pytest.raises(ValueError, match="look_angle"):
            footprint_boundary(H, 0.0, SQUINT, THETA_AZ, THETA_EL, 0.0)

    def test_footprint_elevation_beamwidth(self):
        with pytest.raises(ValueError, match="elevation_beamwidth"):
            footprint_boundary(H, THETA_L, SQUINT, THETA_AZ, 0.0, 0.0)

    def test_footprint_beam_includes_nadir(self):
        with pytest.raises(ValueError, match="nadir"):
            footprint_boundary(H, math.radians(2.0), SQUINT, THETA_AZ, THETA_EL, 0.0)

    def test_footprint_far_edge_above_horizon(self):
        with pytest.raises(ValueError, match="horizon"):
            footprint_boundary(H, math.radians(88.0), SQUINT, THETA_AZ, THETA_EL, 0.0)
