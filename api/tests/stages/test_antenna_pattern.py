import math

import numpy as np
import pytest

from sar_sim.primitives.echo.antenna import antenna_planes
from sar_sim.stages.antenna_pattern import antenna_pattern

AIRCRAFT = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
    antenna_height=0.24,
)
G = 10e3 * math.tan(math.radians(70.5))
LAM = 299_792_458.0 / 9.4e9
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


class TestAntennaPattern:
    def test_shapes(self):
        r = antenna_pattern(**AIRCRAFT)
        for key in ("azimuth_angles", "elevation_angles", "ground_x", "ground_y"):
            assert r[key].shape == (101,)
        assert r["pattern"].shape == (101, 101)
        assert r["ground_pattern"].shape == (101, 101)

    def test_peak_at_the_centre(self):
        r = antenna_pattern(**AIRCRAFT)
        assert r["pattern"][50, 50] == 1.0
        # beyond 1.0 x the first null the main-lobe-only pattern is exactly zero
        assert r["pattern"][0, 0] == 0.0
        assert r["pattern"][0, 100] == 0.0

    def test_supports(self):
        r = antenna_pattern(**AIRCRAFT)
        # theta_s = lambda / D: 0.0318928 / 1 and 0.0318928 / 0.24
        assert r["azimuth_support"] == pytest.approx(0.0318928, rel=1e-6)
        assert r["elevation_support"] == pytest.approx(0.1328867, rel=1e-6)
        assert r["azimuth_angles"][-1] == pytest.approx(1.5 * r["azimuth_support"])

    def test_pattern_is_separable(self):
        r = antenna_pattern(**AIRCRAFT)
        p = r["pattern"]
        np.testing.assert_allclose(p, np.outer(p[:, 50], p[50, :]), atol=1e-12)

    def test_ground_pattern_peaks_at_the_scene_centre(self):
        r = antenna_pattern(**AIRCRAFT)
        j = int(np.argmin(np.abs(r["ground_y"] - G)))
        i = int(np.argmin(np.abs(r["ground_x"] - 0.0)))
        assert r["ground_pattern"][j, i] > 0.99
        assert r["ground_pattern"].max() <= 1.0 + 1e-12

    def test_ground_pattern_covers_the_footprint(self):
        r = antenna_pattern(**AIRCRAFT)
        assert r["ground_y"][0] < G < r["ground_y"][-1]
        assert np.count_nonzero(r["ground_pattern"]) > 100

    def test_unknown_pattern(self):
        with pytest.raises(ValueError, match="beam_pattern"):
            antenna_pattern(**AIRCRAFT, beam_pattern="rect")

    def test_phased_array_supports_and_peak(self):
        az, el = antenna_planes("array", LAM, 1.0, 0.24, TAYLOR)
        r = antenna_pattern(**AIRCRAFT, beam_pattern="array", array=TAYLOR)
        assert r["azimuth_support"] == az.support
        assert r["elevation_support"] == el.support
        assert r["azimuth_beamwidth"] == az.beamwidth
        # The array factor sums the weights in a different order than its normalisation.
        assert r["pattern"][50][50] == pytest.approx(1.0, abs=1e-12)
        assert r["pattern"][0, 0] == 0.0
        assert r["azimuth_support"] > 0.0318928

    def test_array_without_design(self):
        with pytest.raises(ValueError, match="needs the array design"):
            antenna_pattern(**AIRCRAFT, beam_pattern="array")
