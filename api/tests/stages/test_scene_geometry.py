import dataclasses
import math

import numpy as np
import pytest

from sar_sim.schemas.scene import SceneGeometryOut
from sar_sim.stages.scene_geometry import SceneGeometry, scene_geometry

# Airborne X-band example (handout Table 2, aircraft column) with the aircraft chirp
AIRCRAFT = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
    antenna_height=0.24,
    prf=600.0,
    pulse_duration=10e-6,
    chirp_rate=10e12,
    sampling_rate=120e6,
)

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
LAM = 299_792_458.0 / 9.4e9


class TestSceneGeometry:
    def test_worked_values(self):
        r = scene_geometry(**AIRCRAFT)
        assert r.wavelength == pytest.approx(0.0318928, rel=1e-6)
        assert r.closest_range == pytest.approx(29957.4, rel=1e-5)
        assert r.ground_range == pytest.approx(28239.1, rel=1e-5)
        assert r.beam_center_range == pytest.approx(29962.0, rel=1e-5)
        assert r.beam_center_time == pytest.approx(-2.09164, rel=1e-5)
        assert r.slant_swath == pytest.approx(10275.2, rel=1e-5)
        assert r.ground_swath == pytest.approx(10879.9, rel=1e-5)
        assert r.receive_window == pytest.approx(1656.67e-6, rel=1e-5)
        assert r.echo_duration == pytest.approx(78.549e-6, rel=1e-5)
        assert r.max_samples == pytest.approx(198800, abs=1)
        assert r.swath_samples == pytest.approx(9426, abs=1)
        assert r.pulses_in_flight == 0
        assert r.slant_resolution == pytest.approx(1.32808, rel=1e-5)
        assert r.ground_resolution_near == pytest.approx(1.44142, rel=1e-5)
        assert r.ground_resolution_center == pytest.approx(1.40889, rel=1e-5)
        assert r.ground_resolution_far == pytest.approx(1.38248, rel=1e-5)
        assert r.doppler_centroid == pytest.approx(273.61, rel=1e-4)
        assert r.doppler_bandwidth == pytest.approx(442.933, rel=1e-5)
        assert r.azimuth_oversampling == pytest.approx(1.35461, rel=1e-5)
        assert r.exposure_time == pytest.approx(3.38707, rel=1e-5)
        assert r.azimuth_fm_rate == pytest.approx(130.772, rel=1e-5)
        assert r.synthetic_aperture == pytest.approx(846.637, rel=1e-5)
        assert r.azimuth_resolution == pytest.approx(0.5, rel=1e-12)
        assert r.azimuth_samples == 2033
        assert r.real_aperture_resolution == pytest.approx(846.637, rel=1e-5)

    def test_positions(self):
        r = scene_geometry(**AIRCRAFT)
        np.testing.assert_allclose(r.p2, [0.0, 0.0, 10e3])
        np.testing.assert_allclose(r.p1, [-522.91, 0.0, 10e3], rtol=1e-5)
        np.testing.assert_allclose(r.nadir_p1, [-522.91, 0.0, 0.0], rtol=1e-5)
        np.testing.assert_allclose(r.target, [0.0, 28239.13, 0.0], rtol=1e-6)
        assert r.footprint_x.shape == r.footprint_y.shape == (64,)

    def test_exposure_and_aperture_differ_by_cos_squint(self):
        # Handout eq. 5.38 gives V_r T_a = R(eta_c) theta_bw / cos(theta_rc); eq. 5.51 gives
        # L_s = R_0 theta_bw / cos(theta_rc) = R(eta_c) theta_bw. They differ by 1/cos(theta_rc).
        r = scene_geometry(**AIRCRAFT)
        ratio = AIRCRAFT["velocity"] * r.exposure_time / r.synthetic_aperture
        assert ratio == pytest.approx(1 / math.cos(AIRCRAFT["squint"]), rel=1e-9)

    def test_zero_squint(self):
        r = scene_geometry(**{**AIRCRAFT, "squint": 0.0})
        np.testing.assert_allclose(r.p1, r.p2)
        assert r.beam_center_range == r.closest_range
        assert r.doppler_centroid == 0.0
        assert AIRCRAFT["velocity"] * r.exposure_time == pytest.approx(
            r.synthetic_aperture, rel=1e-9
        )

    def test_broadening_factor_scales_range_resolution(self):
        base = scene_geometry(**AIRCRAFT)
        broad = scene_geometry(**AIRCRAFT, broadening_factor=1.18)
        assert broad.slant_resolution == pytest.approx(1.18 * base.slant_resolution)

    def test_chirp_does_not_change_azimuth(self):
        a = scene_geometry(**AIRCRAFT)
        b = scene_geometry(**{**AIRCRAFT, "chirp_rate": 5e12})
        assert b.azimuth_resolution == a.azimuth_resolution
        assert b.slant_resolution == pytest.approx(2 * a.slant_resolution)

    def test_beam_below_nadir_rejected(self):
        with pytest.raises(ValueError, match="nadir"):
            scene_geometry(**{**AIRCRAFT, "look_angle": math.radians(3.0)})

    def test_no_receive_window_rejected(self):
        with pytest.raises(ValueError, match="receive window"):
            scene_geometry(**{**AIRCRAFT, "prf": 1e5})


class TestPhasedArray:
    def test_uniform_array_follows_the_ideal_aperture(self):
        ideal = scene_geometry(**AIRCRAFT)
        arr = scene_geometry(**AIRCRAFT, beam_pattern="array", array=UNIFORM)
        assert arr.azimuth_beamwidth == pytest.approx(ideal.azimuth_beamwidth, rel=1e-3)
        assert arr.elevation_beamwidth == pytest.approx(ideal.elevation_beamwidth, rel=1e-3)
        assert arr.near_ground_range == pytest.approx(ideal.near_ground_range, rel=1e-4)

    def test_taylor_taper_widens_the_beam(self):
        ideal = scene_geometry(**AIRCRAFT)
        r = scene_geometry(**AIRCRAFT, beam_pattern="array", array=TAYLOR)
        bw = r.azimuth_beamwidth
        assert bw == pytest.approx(0.035868, rel=1e-3)
        # A wider beam sweeps more Doppler: B_D = 2 V cos(theta_rc) theta_bw / lambda.
        assert r.doppler_bandwidth == pytest.approx(
            2 * 250 * math.cos(math.radians(1.0)) * bw / LAM, rel=1e-9
        )
        # rho_a = L_eq / 2 = 0.886 lambda / (2 theta_bw): about 0.394 m, finer than L_a / 2.
        assert r.azimuth_resolution == pytest.approx(0.886 * LAM / (2 * bw), rel=1e-12)
        assert r.azimuth_resolution < 0.5
        assert r.azimuth_oversampling < ideal.azimuth_oversampling
        assert r.exposure_time > ideal.exposure_time
        assert r.ground_swath > ideal.ground_swath

    def test_array_is_required_in_array_mode(self):
        with pytest.raises(ValueError, match="needs the array design"):
            scene_geometry(**AIRCRAFT, beam_pattern="array")

    def test_array_is_rejected_in_sinc2_mode(self):
        with pytest.raises(ValueError, match="only used with"):
            scene_geometry(**AIRCRAFT, array=UNIFORM)


class TestSceneGeometryMetadata:
    def test_metadata(self):
        meta = scene_geometry.__stage__
        assert meta.name == "scene_geometry"
        assert meta.primitives
        assert {p.name for p in meta.params} == set(AIRCRAFT) | {
            "broadening_factor",
            "beam_pattern",
            "array",
        }

    def test_output_fields_match_schema(self):
        # SceneGeometryOut reads the result with model_validate(..., from_attributes=True)
        names = {f.name for f in dataclasses.fields(SceneGeometry)}
        # `track` comes from scene_track on a curved trajectory (R-SCN-55), not from this dataclass.
        assert names | {"track"} == set(SceneGeometryOut.model_fields)


class TestValidation:
    @pytest.mark.parametrize(
        "name, value",
        [
            ("altitude", 0.0),
            ("look_angle", 0.0),
            ("look_angle", math.pi / 2),
            ("squint", math.pi / 2),
            ("velocity", 0.0),
            ("carrier_frequency", 0.0),
            ("antenna_length", 0.0),
            ("antenna_height", 0.0),
            ("prf", 0.0),
            ("pulse_duration", 0.0),
            ("chirp_rate", 0.0),
            ("sampling_rate", 0.0),
            ("broadening_factor", 0.0),
        ],
    )
    def test_invalid_argument_rejected(self, name, value):
        with pytest.raises(ValueError):
            scene_geometry(**{**AIRCRAFT, name: value})

    def test_beam_above_horizon_rejected(self):
        with pytest.raises(ValueError, match="horizon"):
            scene_geometry(**{**AIRCRAFT, "look_angle": math.radians(88.0)})
