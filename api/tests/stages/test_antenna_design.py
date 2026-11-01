import math

import numpy as np
import pytest

from sar_sim.primitives.echo.antenna import plane_beam
from sar_sim.stages.antenna_design import antenna_design

LAM = 299_792_458.0 / 9.4e9
ANTENNA = dict(carrier_frequency=9.4e9, antenna_length=1.0, antenna_height=0.24)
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


class TestSinc2:
    @pytest.fixture(scope="module")
    def report(self):
        return antenna_design(**ANTENNA)

    def test_beam_and_directivity(self, report):
        az = report["azimuth"]
        assert report["wavelength"] == pytest.approx(LAM, rel=1e-12)
        assert az["beamwidth"] == pytest.approx(0.886 * LAM, rel=1e-12)
        assert az["support"] == pytest.approx(LAM, rel=1e-12)
        assert az["equivalent_length"] == 1.0
        # D = 10 log10(4 pi L W / lambda^2)
        assert report["directivity"] == pytest.approx(
            10 * math.log10(4 * math.pi * 0.24 / LAM**2), rel=1e-12
        )

    def test_no_array_fields(self, report):
        az = report["azimuth"]
        assert az["weights"] is None and az["positions"] is None and az["spacing"] is None
        assert az["spacing_wavelengths"] is None
        assert len(az["grating_lobes"]) == 0
        assert az["taper_efficiency"] == 1

    def test_first_sidelobe(self, report):
        assert report["azimuth"]["pslr"] == pytest.approx(-13.26, abs=0.05)
        assert report["elevation"]["pslr"] == pytest.approx(-13.26, abs=0.05)

    def test_cuts(self, report):
        az = report["azimuth"]
        assert len(az["angles"]) == len(az["pattern"])
        assert len(az["angles"]) % 2 == 1
        assert 1025 <= len(az["angles"]) <= 8193
        assert az["angles"][0] == pytest.approx(-math.pi / 2)
        assert len(az["main_angles"]) == len(az["main_pattern"]) == 401
        assert az["pattern"][len(az["pattern"]) // 2] == 1.0

    def test_beam_wider_than_visible_space_has_no_sidelobe_ratio(self):
        report = antenna_design(carrier_frequency=9.4e9, antenna_length=0.01, antenna_height=0.24)
        assert report["azimuth"]["pslr"] is None
        assert report["azimuth"]["islr"] is None


class TestTaylor:
    @pytest.fixture(scope="module")
    def report(self):
        return antenna_design(**ANTENNA, beam_pattern="array", array=TAYLOR)

    def test_matches_the_plane_beam(self, report):
        az = plane_beam("array", LAM, 1.0, TAYLOR["azimuth"])
        assert report["azimuth"]["beamwidth"] == az.beamwidth
        assert report["azimuth"]["support"] == az.support
        assert report["azimuth"]["equivalent_length"] == az.equivalent_length

    def test_sidelobe_level(self, report):
        assert report["azimuth"]["pslr"] == pytest.approx(-30.30, abs=0.2)

    def test_weights_and_positions(self, report):
        az = report["azimuth"]
        assert len(az["weights"]) == len(az["positions"]) == 64
        assert max(az["weights"]) == 1.0
        assert az["spacing"] == 1 / 64
        assert az["spacing_wavelengths"] == pytest.approx(1 / 64 / LAM, rel=1e-12)
        assert 0 < az["taper_efficiency"] < 1
        assert len(az["grating_lobes"]) == 0

    def test_cuts(self, report):
        az = report["azimuth"]
        assert az["pattern"][len(az["pattern"]) // 2] == pytest.approx(1.0, abs=1e-12)
        assert len(az["main_angles"]) == 401
        assert az["main_angles"][-1] == pytest.approx(3 * az["support"], rel=1e-12)

    def test_directivity_is_lower_than_the_uniform_one(self, report):
        assert report["directivity"] < antenna_design(**ANTENNA)["directivity"]


class TestGratingLobes:
    def test_wide_spacing_lists_the_lobes(self):
        d = 2 * LAM
        array = {
            "azimuth": {"num_elements": 8, "spacing": d, "taper": "uniform"},
            "elevation": {"num_elements": 15, "spacing": 0.016, "taper": "uniform"},
        }
        report = antenna_design(
            carrier_frequency=9.4e9,
            antenna_length=8 * d,
            antenna_height=15 * 0.016,
            beam_pattern="array",
            array=array,
        )
        np.testing.assert_allclose(
            report["azimuth"]["grating_lobes"],
            [-math.pi / 2, -math.pi / 6, math.pi / 6, math.pi / 2],
            atol=1e-9,
        )


class TestMetadata:
    def test_stage(self):
        meta = antenna_design.__stage__
        assert meta.name == "antenna_design"
        assert {p.name for p in meta.params} == set(ANTENNA) | {"beam_pattern", "array"}


class TestValidation:
    def test_array_mode_needs_the_array(self):
        with pytest.raises(ValueError, match="needs the array design"):
            antenna_design(**ANTENNA, beam_pattern="array")

    def test_length_must_match_the_array(self):
        with pytest.raises(ValueError, match="num_elements"):
            antenna_design(**{**ANTENNA, "antenna_length": 0.9}, beam_pattern="array", array=TAYLOR)

    def test_invalid_carrier(self):
        with pytest.raises(ValueError, match="carrier_frequency"):
            antenna_design(**{**ANTENNA, "carrier_frequency": 0.0})
