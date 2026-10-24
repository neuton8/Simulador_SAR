import math

import numpy as np
import pytest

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
