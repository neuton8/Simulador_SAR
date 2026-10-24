import math

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, ProcessingData
from sar_sim.primitives.processing.transforms import padded_length
from sar_sim.stages.transforms import azimuth_fft, azimuth_ifft, range_fft, range_ifft

SQUINT = math.radians(1.0)
VELOCITY = 250.0
CARRIER = 9.4e9


def _data(rows=6, cols=5, azimuth_rate=600.0, seed=0):
    rng = np.random.default_rng(seed)
    x = (rng.standard_normal((rows, cols)) + 1j * rng.standard_normal((rows, cols))).astype(
        np.complex64
    )
    return ProcessingData(
        x,
        AxisState("time", azimuth_rate, -3, rows, rows),
        AxisState("time", 120e6, 100, cols, cols),
    )


def _close(a, b):
    np.testing.assert_allclose(a, b, atol=1e-5 * np.abs(b).max())


class TestRangeFft:
    def test_axis_state(self):
        out = range_fft(_data())
        assert out.data.shape == (6, padded_length(5, True))
        assert out.range.domain == "frequency"
        assert out.range.length == 10
        assert out.range.num_time == 5
        assert out.range.first_index == 100
        assert out.azimuth.domain == "time"

    def test_without_padding(self):
        out = range_fft(_data(), zero_padding=False)
        assert out.range.length == 5
        assert out.data.shape == (6, 5)

    def test_round_trip(self):
        data = _data()
        back = range_ifft(range_fft(data))
        assert back.range.domain == "time"
        assert back.range.length == 5
        assert back.range.center_bin == 0
        _close(back.data, data.data)

    def test_needs_range_time(self):
        with pytest.raises(ValueError, match="range_fft needs range time data"):
            range_fft(range_fft(_data()))


class TestRangeIfft:
    def test_needs_range_frequency(self):
        with pytest.raises(ValueError, match="range_ifft needs range frequency data"):
            range_ifft(_data())


class TestAzimuthFft:
    def test_default_scene_axis(self):
        data = _data(rows=4591, cols=2, azimuth_rate=600.0)
        out = azimuth_fft(data, SQUINT, VELOCITY, CARRIER)
        assert out.data.shape == (9216, 2)
        assert out.azimuth.domain == "frequency"
        assert out.azimuth.length == 9216
        assert out.azimuth.center_bin == 4203
        assert out.azimuth.num_time == 4591
        assert out.range.domain == "time"

    def test_round_trip(self):
        data = _data(rows=40, cols=3)
        back = azimuth_ifft(azimuth_fft(data, SQUINT, VELOCITY, CARRIER))
        assert back.azimuth.domain == "time"
        assert back.azimuth.length == 40
        assert back.azimuth.center_bin == 0
        _close(back.data, data.data)

    def test_commutes_with_the_range_transform(self):
        data = _data(rows=12, cols=5)
        a = range_fft(azimuth_fft(data, SQUINT, VELOCITY, CARRIER))
        b = azimuth_fft(range_fft(data), SQUINT, VELOCITY, CARRIER)
        _close(a.data, b.data)

    def test_needs_azimuth_time(self):
        spectrum = azimuth_fft(_data(), SQUINT, VELOCITY, CARRIER)
        with pytest.raises(ValueError, match="azimuth_fft needs azimuth time data"):
            azimuth_fft(spectrum, SQUINT, VELOCITY, CARRIER)

    def test_invalid_geometry(self):
        with pytest.raises(ValueError, match="velocity"):
            azimuth_fft(_data(), SQUINT, -1.0, CARRIER)


class TestAzimuthIfft:
    def test_needs_azimuth_frequency(self):
        with pytest.raises(ValueError, match="azimuth_ifft needs azimuth frequency data"):
            azimuth_ifft(_data())


class TestMetadata:
    @pytest.mark.parametrize("fn", [range_fft, range_ifft, azimuth_fft, azimuth_ifft])
    def test_stage_and_block_are_declared(self, fn):
        assert fn.__stage__.steps
        assert fn.__block__.stage == fn.__stage__.name
