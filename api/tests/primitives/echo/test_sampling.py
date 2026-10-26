import math

import numpy as np
import pytest

from sar_sim.primitives.echo.sampling import (
    flight_pulse_window,
    pulse_support,
    pulse_window,
    range_gate,
    sample_index,
    sample_times,
)

C = 299_792_458.0
T = 10e-6
FS = 120e6
PRF = 600.0


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.group == "echo"
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestPulseWindow:
    def test_defaults(self):
        # n0 = floor(-5.917937 * 600) = floor(-3550.76) = -3551
        # Na = ceil(1.730405 * 600) - n0 + 1 = ceil(1038.24) + 3551 + 1 = 1039 + 3552 = 4591
        assert pulse_window(-5.917937047, 1.730404920, PRF) == (-3551, 4591)

    def test_returns_ints(self):
        first, count = pulse_window(0.0, 1.0, 10.0)
        assert isinstance(first, int)
        assert isinstance(count, int)
        # pulses 0..10 inclusive
        assert (first, count) == (0, 11)

    def test_metadata(self):
        _check_metadata(pulse_window)


class TestFlightPulseWindow:
    def test_hand_values(self):
        # ceil(-3600.0) = -3600, floor(1200.0) = 1200, 1200 + 3600 + 1
        assert flight_pulse_window(-1500.0, 500.0, 250.0, PRF) == (-3600, 4801)

    def test_matches_the_auto_grid(self):
        # ceil(-3551.04) = -3551, floor(1039.2) = 1039
        assert flight_pulse_window(-1479.6, 433.0, 250.0, PRF) == (-3551, 4591)

    def test_shorter_than_the_pulse_spacing(self):
        assert flight_pulse_window(0.1, 0.3, 250.0, PRF) == (1, 0)

    def test_returns_ints(self):
        first, count = flight_pulse_window(-1.0, 1.0, 250.0, PRF)
        assert isinstance(first, int)
        assert isinstance(count, int)

    def test_metadata(self):
        _check_metadata(flight_pulse_window)


class TestRangeGate:
    def test_defaults(self):
        # m0 = floor((2 * 29957.443124 / c - 5e-6) * 120e6) = floor(23382.7...) = 23382
        assert range_gate(29957.443124, 29993.938264, T, FS) == (23382, 1231)

    def test_single_range(self):
        first, count = range_gate(30e3, 30e3, T, FS)
        # the gate holds at least the pulse length
        assert count >= math.ceil(T * FS)

    def test_metadata(self):
        _check_metadata(range_gate)


class TestSampleTimes:
    def test_values(self):
        # t = (-2 + n) / 4 = [-0.5, -0.25, 0]
        result = sample_times(np.arange(3), -2, 4.0)
        assert result.dtype == np.float64
        np.testing.assert_allclose(result, [-0.5, -0.25, 0.0])

    def test_shape(self):
        assert sample_times(np.zeros((2, 5), dtype=int), 0, 10.0).shape == (2, 5)

    def test_metadata(self):
        _check_metadata(sample_times)


class TestPulseSupport:
    def test_shape_and_consecutive_columns(self):
        columns = pulse_support(np.array([29957.443, 29960.0]), 23382, T, FS)
        assert columns.shape == (2, 1202)
        assert columns.dtype == np.int64
        assert np.all(np.diff(columns, axis=1) == 1)

    def test_first_column(self):
        # floor((2 * 30000 / c - 5e-6) * 120e6) = floor(24019.6 - 600) = 23419 ; minus gate start
        r = 30000.0
        expected = math.floor((2 * r / C - T / 2) * FS) - 23382
        assert pulse_support(np.array([r]), 23382, T, FS)[0, 0] == expected

    def test_covers_every_sample_of_the_pulse(self):
        r = np.array([30000.123])
        columns = pulse_support(r, 0, T, FS)[0]
        delay = 2 * r[0] / C
        inside = [m for m in range(columns[0] - 5, columns[-1] + 5) if abs(m / FS - delay) < T / 2]
        assert set(inside) <= set(columns.tolist())

    def test_output_grid(self):
        r = np.array([30000.123, 30001.5])
        columns = pulse_support(r, 0, T, FS, grid_start=3, grid_stride=4)
        # K = ceil((ceil(T fs) + 2) / s) = ceil(1202 / 4) = 301
        assert columns.shape == (2, 301)
        assert np.all(columns % 4 == 3)
        assert np.all(np.diff(columns, axis=1) == 4)
        for row, rng in enumerate(r):
            delay = 2 * rng / C
            lattice = range(3, int(columns[row, -1]) + 8, 4)
            inside = [m for m in lattice if abs(m / FS - delay) < T / 2]
            assert set(inside) <= set(columns[row].tolist())

    def test_default_grid_is_every_column(self):
        r = np.array([30000.123])
        np.testing.assert_array_equal(
            pulse_support(r, 7, T, FS, grid_start=0, grid_stride=1), pulse_support(r, 7, T, FS)
        )

    def test_metadata(self):
        _check_metadata(pulse_support)


class TestValidation:
    def test_window_start(self):
        with pytest.raises(ValueError, match="start_time"):
            pulse_window(float("nan"), 1.0, PRF)

    def test_window_end(self):
        with pytest.raises(ValueError, match="end_time must be finite"):
            pulse_window(0.0, float("inf"), PRF)

    def test_window_order(self):
        with pytest.raises(ValueError, match="end_time must be >= start_time"):
            pulse_window(1.0, 0.0, PRF)

    def test_window_prf(self):
        with pytest.raises(ValueError, match="prf"):
            pulse_window(0.0, 1.0, 0.0)

    def test_flight_start(self):
        with pytest.raises(ValueError, match="start must be finite"):
            flight_pulse_window(float("nan"), 1.0, 250.0, PRF)

    def test_flight_stop(self):
        with pytest.raises(ValueError, match="stop must be finite"):
            flight_pulse_window(0.0, float("inf"), 250.0, PRF)

    def test_flight_order(self):
        with pytest.raises(ValueError, match="stop must be > start"):
            flight_pulse_window(1.0, 1.0, 250.0, PRF)

    def test_flight_velocity(self):
        with pytest.raises(ValueError, match="velocity"):
            flight_pulse_window(0.0, 1.0, 0.0, PRF)

    def test_flight_prf(self):
        with pytest.raises(ValueError, match="prf"):
            flight_pulse_window(0.0, 1.0, 250.0, 0.0)

    def test_gate_min_range(self):
        with pytest.raises(ValueError, match="min_range"):
            range_gate(0.0, 1.0, T, FS)

    def test_gate_order(self):
        with pytest.raises(ValueError, match="max_range"):
            range_gate(2.0, 1.0, T, FS)

    def test_gate_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            range_gate(1.0, 2.0, 0.0, FS)

    def test_gate_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            range_gate(1.0, 2.0, T, 0.0)

    def test_times_rate(self):
        with pytest.raises(ValueError, match="rate"):
            sample_times(np.arange(3), 0, 0.0)

    def test_support_ndim(self):
        with pytest.raises(ValueError, match="1D"):
            pulse_support(np.ones((2, 2)), 0, T, FS)

    def test_support_empty(self):
        with pytest.raises(ValueError, match="empty"):
            pulse_support(np.array([]), 0, T, FS)

    def test_support_range(self):
        with pytest.raises(ValueError, match="> 0"):
            pulse_support(np.array([0.0]), 0, T, FS)

    def test_support_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            pulse_support(np.array([1.0]), 0, 0.0, FS)

    def test_support_rate(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            pulse_support(np.array([1.0]), 0, T, 0.0)

    def test_support_grid_stride(self):
        with pytest.raises(ValueError, match="grid_stride"):
            pulse_support(np.array([1.0]), 0, T, FS, grid_stride=0)


class TestSampleIndex:
    def test_hand_value(self):
        # n = t r - n_0 = 0 * 600 + 3551
        assert sample_index(0.0, -3551, PRF) == pytest.approx(3551.0)

    def test_inverse_of_sample_times(self):
        idx = np.arange(5)
        np.testing.assert_allclose(
            sample_index(sample_times(idx, 23382, FS), 23382, FS), idx, atol=1e-9
        )

    def test_metadata(self):
        _check_metadata(sample_index)


class TestSampleIndexValidation:
    def test_rate(self):
        with pytest.raises(ValueError, match="rate"):
            sample_index(0.0, 0, 0.0)

    def test_time_nan(self):
        with pytest.raises(ValueError, match="time"):
            sample_index(np.nan, 0, PRF)
