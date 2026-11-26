import numpy as np
import pytest

from sar_sim.primitives.geometry.targets import (
    along_track_position,
    relative_slow_time,
    target_closest_range,
    target_position,
    zero_doppler_time,
)

H = 10e3
G = 28239.13


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "geometry"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestTargetPosition:
    def test_offsets(self):
        # T = (10, G - 20, 0) = (10, 28219.13, 0)
        position = target_position(10.0, -20.0, G)
        assert position.shape == (3,)
        assert position.dtype == np.float64
        np.testing.assert_allclose(position, [10.0, 28219.13, 0.0])

    def test_scene_centre(self):
        np.testing.assert_allclose(target_position(0.0, 0.0, G), [0.0, G, 0.0])

    def test_metadata(self):
        _check_metadata(target_position)


class TestTargetClosestRange:
    def test_scene_centre(self):
        # R-RAW-02 (flat Earth, straight track): R0 = sqrt(10000^2 + 28239.13^2) = 29957.44
        assert target_closest_range(H, G) == pytest.approx(29957.44, rel=1e-6)

    def test_metadata(self):
        _check_metadata(target_closest_range)


class TestZeroDopplerTime:
    def test_value(self):
        # eta_ca = 500 / 250 = 2 s
        assert zero_doppler_time(500.0, 250.0) == 2.0

    def test_negative_position(self):
        assert zero_doppler_time(-250.0, 250.0) == -1.0

    def test_metadata(self):
        _check_metadata(zero_doppler_time)


class TestRelativeSlowTime:
    def test_shift(self):
        # eta = eta' - eta_ca = [0, 1] - 2
        result = relative_slow_time([0.0, 1.0], 2.0)
        assert result.dtype == np.float64
        np.testing.assert_allclose(result, [-2.0, -1.0])

    def test_scalar(self):
        assert float(relative_slow_time(3.0, 1.0)) == 2.0

    def test_metadata(self):
        _check_metadata(relative_slow_time)


class TestValidation:
    def test_position_along_track_not_finite(self):
        with pytest.raises(ValueError, match="along_track_offset"):
            target_position(float("nan"), 0.0, G)

    def test_position_cross_track_not_finite(self):
        with pytest.raises(ValueError, match="cross_track_offset"):
            target_position(0.0, float("inf"), G)

    def test_position_ground_range(self):
        with pytest.raises(ValueError, match="ground_range"):
            target_position(0.0, 0.0, 0.0)

    def test_position_behind_nadir(self):
        with pytest.raises(ValueError, match="ground range must be > 0"):
            target_position(0.0, -G, G)

    def test_closest_range_altitude(self):
        with pytest.raises(ValueError, match="altitude"):
            target_closest_range(0.0, G)

    def test_closest_range_ground_range(self):
        with pytest.raises(ValueError, match="ground_range"):
            target_closest_range(H, 0.0)

    def test_zero_doppler_along_track(self):
        with pytest.raises(ValueError, match="along_track"):
            zero_doppler_time(float("nan"), 250.0)

    def test_zero_doppler_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            zero_doppler_time(0.0, 0.0)

    def test_relative_time_not_finite(self):
        with pytest.raises(ValueError, match="zero_doppler_time"):
            relative_slow_time(0.0, float("inf"))


class TestAlongTrackPosition:
    def test_hand_value(self):
        # x = V eta = 250 * (-2) = -500 m
        assert along_track_position(-2.0, 250.0) == pytest.approx(-500.0)

    def test_shape_is_kept(self):
        assert along_track_position(np.zeros((2, 3)), 250.0).shape == (2, 3)

    def test_metadata(self):
        _check_metadata(along_track_position)


class TestAlongTrackPositionValidation:
    def test_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            along_track_position(1.0, 0.0)

    def test_slow_time_nan(self):
        with pytest.raises(ValueError, match="slow_time"):
            along_track_position(np.nan, 250.0)
