import math

import numpy as np
import pytest

from sar_sim.primitives.geometry.azimuth import (
    azimuth_fm_rate,
    azimuth_oversampling,
    azimuth_resolution,
    azimuth_samples,
    doppler_bandwidth,
    doppler_beam_angle,
    doppler_centroid,
    exposure_time,
    synthetic_aperture_endpoints,
    synthetic_aperture_length,
)

# Airborne X-band example (handout Table 2, aircraft column)
V = 250.0
SQUINT = math.radians(1.0)
LAMBDA = 0.0318928
LA = 1.0
PRF = 600.0
R0 = 29957.443
R_CENTER = 29962.0
THETA_AZ = 0.028257
ETA_C = -2.09164
T_A = 3.38707
H = 10e3


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "geometry"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestDopplerCentroid:
    def test_forward_squint(self):
        # f = 2 V sin(1 deg) / lambda = 2 * 250 * 0.0174524 / 0.0318928 = 273.61 Hz
        assert doppler_centroid(V, SQUINT, LAMBDA) == pytest.approx(273.61, rel=1e-4)

    def test_zero_squint(self):
        assert doppler_centroid(V, 0.0, LAMBDA) == 0.0

    def test_backward_squint_is_negative(self):
        assert doppler_centroid(V, -SQUINT, LAMBDA) < 0

    def test_metadata(self):
        _check_metadata(doppler_centroid)


class TestDopplerBeamAngle:
    def test_zero_offset_is_the_beam_centre(self):
        assert doppler_beam_angle(np.array([0.0]), LAMBDA, V, SQUINT)[0] == pytest.approx(
            0.0, abs=1e-15
        )

    def test_broadside(self):
        # squint 0: sin(theta) = lambda df / (2 V), so df = 2 V sin(0.01) / lambda gives 0.01 rad
        offset = np.array([2 * V * math.sin(0.01) / LAMBDA])
        assert doppler_beam_angle(offset, LAMBDA, V, 0.0)[0] == pytest.approx(0.01, rel=1e-12)

    def test_squinted(self):
        # the offset between the centroids of squint theta and theta + 0.02 is 0.02 rad off centre
        offset = np.array(
            [doppler_centroid(V, SQUINT + 0.02, LAMBDA) - doppler_centroid(V, SQUINT, LAMBDA)]
        )
        assert doppler_beam_angle(offset, LAMBDA, V, SQUINT)[0] == pytest.approx(0.02, rel=1e-12)

    def test_shape_and_dtype(self):
        angle = doppler_beam_angle(np.zeros((3, 2)), LAMBDA, V, SQUINT)
        assert angle.shape == (3, 2)
        assert angle.dtype == np.float64

    def test_metadata(self):
        _check_metadata(doppler_beam_angle)

    def test_validation(self):
        offset = np.array([0.0])
        with pytest.raises(ValueError, match="wavelength"):
            doppler_beam_angle(offset, 0.0, V, SQUINT)
        with pytest.raises(ValueError, match="velocity"):
            doppler_beam_angle(offset, LAMBDA, 0.0, SQUINT)
        with pytest.raises(ValueError, match="squint"):
            doppler_beam_angle(offset, LAMBDA, V, math.pi / 2)
        with pytest.raises(ValueError, match="must be < 1"):
            doppler_beam_angle(np.array([2 * V / LAMBDA]), LAMBDA, V, SQUINT)


class TestDopplerBandwidth:
    def test_aircraft(self):
        # df = 0.886 * 2 * 250 * cos(1 deg) / 1 = 442.933 Hz
        assert doppler_bandwidth(V, SQUINT, LA) == pytest.approx(442.933, rel=1e-5)

    def test_metadata(self):
        _check_metadata(doppler_bandwidth)


class TestAzimuthOversampling:
    def test_aircraft(self):
        # alpha = 600 / 442.933 = 1.35461
        assert azimuth_oversampling(PRF, 442.933) == pytest.approx(1.35461, rel=1e-5)

    def test_metadata(self):
        _check_metadata(azimuth_oversampling)


class TestExposureTime:
    def test_aircraft(self):
        # T_a = 0.886 * 0.0318928 * 29962.0 / (1 * 250 * cos(1 deg)) = 3.38707 s
        assert exposure_time(LAMBDA, R_CENTER, LA, V, SQUINT) == pytest.approx(3.38707, rel=1e-5)

    def test_metadata(self):
        _check_metadata(exposure_time)


class TestAzimuthFmRate:
    def test_aircraft(self):
        # K_a = 2 * 250^2 * cos(1 deg)^3 / (0.0318928 * 29957.4) = 130.772 Hz/s
        assert azimuth_fm_rate(V, SQUINT, LAMBDA, R0) == pytest.approx(130.772, rel=1e-5)

    def test_metadata(self):
        _check_metadata(azimuth_fm_rate)


class TestSyntheticApertureLength:
    def test_aircraft(self):
        # L_s = R0 theta_bw / cos(1 deg) = 29957.4 * 0.028257 / 0.99985 = 846.64 m
        assert synthetic_aperture_length(R0, THETA_AZ, SQUINT) == pytest.approx(846.64, rel=1e-5)

    def test_metadata(self):
        _check_metadata(synthetic_aperture_length)


class TestSyntheticApertureEndpoints:
    def test_endpoints(self):
        # P(eta_c -/+ T_a/2) = (250 * (-2.09164 -/+ 1.693535), 0, 10000)
        #                    = (250 * -3.785175, 0, H), (250 * -0.398105, 0, H)
        start, end = synthetic_aperture_endpoints(ETA_C, T_A, V, H)
        assert start.shape == end.shape == (3,)
        np.testing.assert_allclose(start, [-946.29, 0.0, H], rtol=1e-4)
        np.testing.assert_allclose(end, [-99.53, 0.0, H], rtol=1e-4)

    def test_length_is_v_times_exposure(self):
        start, end = synthetic_aperture_endpoints(ETA_C, T_A, V, H)
        assert end[0] - start[0] == pytest.approx(V * T_A, rel=1e-12)

    def test_metadata(self):
        _check_metadata(synthetic_aperture_endpoints)


class TestAzimuthResolution:
    def test_half_antenna(self):
        # rho_a = La / 2 * 1 = 0.5 m
        assert azimuth_resolution(LA) == pytest.approx(0.5, rel=1e-12)

    def test_window_broadening(self):
        # 0.5 * 1.2 = 0.6
        assert azimuth_resolution(LA, 1.2) == pytest.approx(0.6, rel=1e-12)

    def test_metadata(self):
        _check_metadata(azimuth_resolution)


class TestAzimuthSamples:
    def test_aircraft(self):
        # N_a = ceil(3.38707 * 600) = ceil(2032.24) = 2033
        n = azimuth_samples(T_A, PRF)
        assert isinstance(n, int)
        assert n == 2033

    def test_metadata(self):
        _check_metadata(azimuth_samples)


class TestValidation:
    def test_centroid_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            doppler_centroid(0.0, SQUINT, LAMBDA)

    def test_centroid_squint(self):
        with pytest.raises(ValueError, match="squint"):
            doppler_centroid(V, math.pi / 2, LAMBDA)

    def test_centroid_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            doppler_centroid(V, SQUINT, 0.0)

    def test_bandwidth_antenna(self):
        with pytest.raises(ValueError, match="antenna_length"):
            doppler_bandwidth(V, SQUINT, 0.0)

    def test_oversampling_bandwidth(self):
        with pytest.raises(ValueError, match="doppler_bandwidth"):
            azimuth_oversampling(PRF, 0.0)

    def test_oversampling_prf(self):
        with pytest.raises(ValueError, match="prf"):
            azimuth_oversampling(0.0, 400.0)

    def test_exposure_range(self):
        with pytest.raises(ValueError, match="beam_center_range"):
            exposure_time(LAMBDA, 0.0, LA, V, SQUINT)

    def test_fm_rate_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            azimuth_fm_rate(V, SQUINT, LAMBDA, 0.0)

    def test_aperture_beamwidth(self):
        with pytest.raises(ValueError, match="azimuth_beamwidth"):
            synthetic_aperture_length(R0, 0.0, SQUINT)

    def test_endpoints_exposure(self):
        with pytest.raises(ValueError, match="exposure_time"):
            synthetic_aperture_endpoints(ETA_C, 0.0, V, H)

    def test_resolution_antenna(self):
        with pytest.raises(ValueError, match="antenna_length"):
            azimuth_resolution(0.0)

    def test_resolution_broadening(self):
        with pytest.raises(ValueError, match="broadening_factor"):
            azimuth_resolution(LA, 0.0)

    def test_samples_exposure(self):
        with pytest.raises(ValueError, match="exposure_time"):
            azimuth_samples(0.0, PRF)

    def test_samples_prf(self):
        with pytest.raises(ValueError, match="prf"):
            azimuth_samples(T_A, 0.0)

    def test_bandwidth_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            doppler_bandwidth(0.0, SQUINT, LA)

    def test_bandwidth_squint(self):
        with pytest.raises(ValueError, match="squint"):
            doppler_bandwidth(V, math.pi / 2, LA)

    def test_exposure_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            exposure_time(0.0, R_CENTER, LA, V, SQUINT)

    def test_exposure_antenna(self):
        with pytest.raises(ValueError, match="antenna_length"):
            exposure_time(LAMBDA, R_CENTER, 0.0, V, SQUINT)

    def test_exposure_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            exposure_time(LAMBDA, R_CENTER, LA, 0.0, SQUINT)

    def test_exposure_squint(self):
        with pytest.raises(ValueError, match="squint"):
            exposure_time(LAMBDA, R_CENTER, LA, V, math.pi / 2)

    def test_fm_rate_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            azimuth_fm_rate(0.0, SQUINT, LAMBDA, R0)

    def test_fm_rate_squint(self):
        with pytest.raises(ValueError, match="squint"):
            azimuth_fm_rate(V, math.pi / 2, LAMBDA, R0)

    def test_fm_rate_wavelength(self):
        with pytest.raises(ValueError, match="wavelength"):
            azimuth_fm_rate(V, SQUINT, 0.0, R0)

    def test_aperture_closest_range(self):
        with pytest.raises(ValueError, match="closest_range"):
            synthetic_aperture_length(0.0, THETA_AZ, SQUINT)

    def test_aperture_squint(self):
        with pytest.raises(ValueError, match="squint"):
            synthetic_aperture_length(R0, THETA_AZ, math.pi / 2)

    def test_endpoints_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            synthetic_aperture_endpoints(ETA_C, T_A, 0.0, H)

    def test_endpoints_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            synthetic_aperture_endpoints(ETA_C, T_A, V, 0.0)
