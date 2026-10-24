import numpy as np
import pytest

from sar_sim.render.profiles import magnitude_db, masked_unwrapped_phase, to_list, wrapped_phase


class TestToList:
    def test_values(self):
        assert to_list(np.array([1, 2])) == [1.0, 2.0]


class TestMagnitudeDb:
    def test_relative_to_peak(self):
        # 20 log10(0.1) = -20; zero clips to the floor.
        np.testing.assert_allclose(magnitude_db([1.0, 0.1, 0.0]), [0.0, -20.0, -120.0])

    def test_complex_input(self):
        np.testing.assert_allclose(magnitude_db([2j, 0.2]), [0.0, -20.0])

    def test_all_zero_is_floor(self):
        assert magnitude_db([0.0, 0.0], floor_db=-90.0) == [-90.0, -90.0]


class TestMagnitudeDbReference:
    def test_reference(self):
        # 20 log10(0.5) = -6.0206, 20 log10(0.05) = -26.0206.
        np.testing.assert_allclose(
            magnitude_db([0.5, 0.05], reference=1.0), [-6.0206, -26.0206], atol=1e-3
        )

    def test_reference_must_be_positive(self):
        with pytest.raises(ValueError, match="reference"):
            magnitude_db([1.0], reference=0.0)


class TestMaskedUnwrappedPhase:
    def test_linear_phase_and_none_outside(self):
        n = np.arange(6)
        x = np.exp(1j * 0.9 * np.pi * n)
        mask = np.array([False, True, True, True, True, False])
        out = masked_unwrapped_phase(x, mask)
        assert out[0] is None and out[5] is None
        np.testing.assert_allclose(np.diff(out[1:5]), 0.9 * np.pi)


class TestWrappedPhase:
    def test_range(self):
        out = np.array(wrapped_phase(np.exp(1j * np.linspace(-10, 10, 50))))
        assert np.all(out > -np.pi - 1e-12) and np.all(out <= np.pi + 1e-12)


class TestValidation:
    def test_magnitude_db_empty(self):
        with pytest.raises(ValueError, match="empty"):
            magnitude_db([])

    def test_mask_shape(self):
        with pytest.raises(ValueError, match="share a shape"):
            masked_unwrapped_phase(np.ones(3), np.ones(4, dtype=bool))
