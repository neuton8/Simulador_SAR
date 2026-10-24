import numpy as np
import pytest

from sar_sim.primitives.signal.axes import frequency_axis, time_axis


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestTimeAxis:
    def test_even_length(self):
        # n - 4//2 = [-2..1] over fs = 2 -> [-1, -0.5, 0, 0.5]
        np.testing.assert_allclose(time_axis(4, 2.0), [-1, -0.5, 0, 0.5])

    def test_odd_length(self):
        np.testing.assert_allclose(time_axis(5, 1.0), [-2, -1, 0, 1, 2])

    def test_shape_and_dtype(self):
        out = time_axis(7, 3.0)
        assert out.shape == (7,)
        assert out.dtype == np.float64

    def test_metadata(self):
        _check_metadata(time_axis)


class TestFrequencyAxis:
    def test_matches_fftshift_fftfreq_odd(self):
        np.testing.assert_allclose(
            frequency_axis(7, 3.5), np.fft.fftshift(np.fft.fftfreq(7, 1 / 3.5))
        )

    def test_even_length(self):
        np.testing.assert_allclose(frequency_axis(4, 8.0), [-4, -2, 0, 2])

    def test_metadata(self):
        _check_metadata(frequency_axis)


class TestValidation:
    def test_time_axis_num_samples(self):
        with pytest.raises(ValueError, match="num_samples"):
            time_axis(0, 1.0)

    def test_time_axis_sampling_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            time_axis(4, 0.0)

    def test_frequency_axis_num_samples(self):
        with pytest.raises(ValueError, match="num_samples"):
            frequency_axis(0, 1.0)

    def test_frequency_axis_sampling_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            frequency_axis(4, -1.0)
