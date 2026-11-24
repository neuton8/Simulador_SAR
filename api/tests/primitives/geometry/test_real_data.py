import math

import pytest

from sar_sim.primitives.geometry.acquisition import closest_approach_range
from sar_sim.primitives.geometry.azimuth import doppler_centroid
from sar_sim.primitives.geometry.real_data import (
    look_angle_from_range,
    near_range_sample_index,
    pulse_centre_near_range,
    squint_from_doppler_centroid,
)

C = 299792458.0
F_DC = 490.51826
V = 7120.7327
LAMBDA = 0.056666
FS = 18.962468e6
T = 37.12e-6
NEAR = 850931.0


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "geometry"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestSquintFromDopplerCentroid:
    def test_ers1_value_and_round_trip(self):
        """S1.4: squint = asin(f_dc lambda / (2 V_r)); the app's f_dc from it is the note's."""
        squint = squint_from_doppler_centroid(F_DC, V, LAMBDA)
        assert squint == pytest.approx(math.asin(F_DC * LAMBDA / (2 * V)), rel=1e-9)
        assert squint == pytest.approx(1.9518e-3, rel=1e-4)
        assert doppler_centroid(V, squint, LAMBDA) == pytest.approx(F_DC, rel=1e-9)

    def test_rejects_non_positive_and_large_squint(self):
        with pytest.raises(ValueError):
            squint_from_doppler_centroid(F_DC, 0.0, LAMBDA)
        with pytest.raises(ValueError):
            squint_from_doppler_centroid(F_DC, V, -LAMBDA)
        with pytest.raises(ValueError):
            squint_from_doppler_centroid(2 * V / LAMBDA, V, LAMBDA)

    def test_metadata(self):
        _check_metadata(squint_from_doppler_centroid)


class TestPulseCentreNearRange:
    def test_ers1_effective_near_range(self):
        """S1.5: R_near,eff = R_near - c T / 4 = 848 148.9 m."""
        value = pulse_centre_near_range(NEAR, T)
        assert value == pytest.approx(NEAR - C * T / 4, rel=0, abs=1e-6)
        assert value == pytest.approx(848148.93, abs=0.01)

    def test_rejects_non_positive(self):
        with pytest.raises(ValueError):
            pulse_centre_near_range(0.0, T)
        with pytest.raises(ValueError):
            pulse_centre_near_range(NEAR, -T)

    def test_metadata(self):
        _check_metadata(pulse_centre_near_range)


class TestNearRangeSampleIndex:
    def test_rounds_the_round_trip_delay_in_samples(self):
        value = near_range_sample_index(848148.93, FS)
        assert value == round(2 * 848148.93 * FS / C)
        assert isinstance(value, int)

    def test_rejects_non_positive(self):
        with pytest.raises(ValueError):
            near_range_sample_index(-1.0, FS)
        with pytest.raises(ValueError):
            near_range_sample_index(NEAR, 0.0)

    def test_metadata(self):
        _check_metadata(near_range_sample_index)


class TestLookAngleFromRange:
    def test_closest_approach_range_returns_the_mid_swath_range(self):
        """S1.6: closest_approach_range(H, theta_l) equals R_mid."""
        m0 = near_range_sample_index(pulse_centre_near_range(NEAR, T), FS)
        r_mid = C * (m0 + 1024) / (2 * FS)
        theta = look_angle_from_range(785e3, r_mid)
        assert theta == pytest.approx(math.acos(785e3 / r_mid), rel=1e-9)
        assert closest_approach_range(785e3, theta) == pytest.approx(r_mid, rel=1e-6)

    def test_rejects_invalid_geometry(self):
        with pytest.raises(ValueError):
            look_angle_from_range(9e5, 8e5)
        with pytest.raises(ValueError):
            look_angle_from_range(0.0, 8e5)
        with pytest.raises(ValueError):
            look_angle_from_range(-1.0, 8e5)

    def test_metadata(self):
        _check_metadata(look_angle_from_range)
