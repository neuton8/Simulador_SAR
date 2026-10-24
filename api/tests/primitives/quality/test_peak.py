import numpy as np
import pytest

from sar_sim.primitives.quality.peak import (
    peak_magnitude,
    peak_phase,
    peak_position,
    peak_position_2d,
    peak_profile,
)

AXIS = np.array([10.0, 11.0, 12.0])
CHIP = np.array([1.0, 2.0 * np.exp(0.7j), 1.0])


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestPeak1D:
    def test_position(self):
        assert peak_position(AXIS, CHIP) == 11.0

    def test_magnitude(self):
        assert peak_magnitude(CHIP) == pytest.approx(2.0)

    def test_phase(self):
        assert peak_phase(CHIP) == pytest.approx(0.7)

    def test_metadata(self):
        for fn in (peak_position, peak_magnitude, peak_phase):
            _check_metadata(fn)


class TestPeak2D:
    def setup_method(self):
        self.a0 = np.array([0.0, 1.0, 2.0, 3.0])
        self.a1 = np.array([10.0, 20.0, 30.0])
        self.chip = np.outer([0.1, 1.0, 0.5, 0.2], [0.3, 1.0, 0.4]).astype(complex)

    def test_position(self):
        assert peak_position_2d(self.a0, self.a1, self.chip) == (1.0, 20.0)

    def test_magnitude_and_phase(self):
        assert peak_magnitude(self.chip) == pytest.approx(1.0)
        assert peak_phase(self.chip) == pytest.approx(0.0)

    def test_profiles(self):
        np.testing.assert_allclose(peak_profile(self.chip, 0), [0.1, 1.0, 0.5, 0.2])
        np.testing.assert_allclose(peak_profile(self.chip, 1), [0.3, 1.0, 0.4])

    def test_metadata(self):
        for fn in (peak_position_2d, peak_profile):
            _check_metadata(fn)


class TestValidation:
    def test_position_length_mismatch(self):
        with pytest.raises(ValueError, match="equal length"):
            peak_position(AXIS, CHIP[:2])

    def test_position_empty(self):
        with pytest.raises(ValueError, match="equal length"):
            peak_position(np.zeros(0), np.zeros(0))

    def test_position_2d_empty(self):
        with pytest.raises(ValueError, match="empty"):
            peak_position_2d(np.zeros(0), np.zeros(0), np.zeros((0, 0)))

    def test_position_2d_shape_mismatch(self):
        with pytest.raises(ValueError, match="must match axes"):
            peak_position_2d(np.arange(3.0), np.arange(3.0), np.zeros((3, 4)))

    def test_magnitude_empty(self):
        with pytest.raises(ValueError, match="empty"):
            peak_magnitude(np.zeros(0))

    def test_phase_empty(self):
        with pytest.raises(ValueError, match="empty"):
            peak_phase(np.zeros(0))

    def test_profile_not_2d(self):
        with pytest.raises(ValueError, match="2D"):
            peak_profile(np.zeros(4), 0)

    def test_profile_axis(self):
        with pytest.raises(ValueError, match="axis"):
            peak_profile(np.zeros((2, 2)), 2)
