import math

import numpy as np
import pytest

import sar_sim.stages.azimuth_compression as azimuth_compression_module
from sar_sim.core.blocks import AxisState, Domains, ProcessingData, get_block
from sar_sim.primitives.echo.antenna import plane_beam
from sar_sim.stages.azimuth_compression import azimuth_compression
from sar_sim.stages.transforms import azimuth_ifft

GEOMETRY = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
)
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


def _small(range_domain="time", azimuth_domain="frequency"):
    return ProcessingData(
        np.ones((8, 5), dtype=np.complex64),
        AxisState(azimuth_domain, 600.0, 0, 8, 8),
        AxisState(range_domain, 120e6, 23382, 5, 5),
    )


@pytest.mark.slow
class TestAzimuthCompression:
    def test_keeps_shape_and_axes(self, rcmc_rect):
        out = azimuth_compression(rcmc_rect, **GEOMETRY)
        assert out.data.shape == (9216, 1231)
        assert out.data.dtype == np.complex64
        assert out.azimuth == rcmc_rect.azimuth
        assert out.range == rcmc_rect.range

    def test_focuses_the_target_at_its_zero_doppler_cell(self, focused_rect):
        assert focused_rect.azimuth.domain == "time"
        assert focused_rect.data.shape[0] == 4591
        assert focused_rect.azimuth.first_index == -3551
        peak = np.unravel_index(np.argmax(np.abs(focused_rect.data)), focused_rect.data.shape)
        assert tuple(int(i) for i in peak) == (3551, 601)

    def test_kaiser_window_lowers_the_peak(self, rcmc_rect, focused_rect):
        kaiser = azimuth_ifft(azimuth_compression(rcmc_rect, **GEOMETRY))
        assert np.abs(kaiser.data).max() < np.abs(focused_rect.data).max()

    def test_rcmc_raises_the_peak(self, range_doppler_rect, focused_rect):
        without = azimuth_ifft(
            azimuth_compression(range_doppler_rect, **GEOMETRY, window="rectangular")
        )
        assert 3 * np.abs(without.data).max() < np.abs(focused_rect.data).max()


@pytest.mark.slow
class TestPhasedArray:
    @pytest.fixture
    def seen(self, monkeypatch):
        """Record the antenna length that ``doppler_bandwidth`` receives."""
        calls = []
        original = azimuth_compression_module.doppler_bandwidth

        def spy(velocity, squint, antenna_length):
            calls.append(antenna_length)
            return original(velocity, squint, antenna_length)

        monkeypatch.setattr(azimuth_compression_module, "doppler_bandwidth", spy)
        return calls

    def test_the_band_follows_the_equivalent_length(self, rcmc_rect, seen):
        azimuth_compression(rcmc_rect, **GEOMETRY, beam_pattern="array", array=TAYLOR)
        expected = plane_beam("array", LAM, 1.0, TAYLOR["azimuth"]).equivalent_length
        assert seen == [pytest.approx(expected, rel=1e-12)]
        assert expected < 1.0

    def test_sinc2_keeps_the_antenna_length(self, rcmc_rect, seen):
        azimuth_compression(rcmc_rect, **GEOMETRY)
        assert seen == [1.0]

    def test_array_mode_needs_the_array(self, rcmc_rect):
        with pytest.raises(ValueError, match="needs the array design"):
            azimuth_compression(rcmc_rect, **GEOMETRY, beam_pattern="array")


class TestValidation:
    def test_range_must_be_time(self):
        with pytest.raises(ValueError, match="needs range time"):
            azimuth_compression(_small("frequency"), **GEOMETRY)

    def test_azimuth_must_be_frequency(self):
        with pytest.raises(ValueError, match="needs azimuth frequency"):
            azimuth_compression(_small(azimuth_domain="time"), **GEOMETRY)

    def test_unknown_window(self):
        with pytest.raises(ValueError, match="window"):
            azimuth_compression(_small(), **GEOMETRY, window="nope")

    def test_unknown_reference_range(self):
        with pytest.raises(ValueError, match="reference_range"):
            azimuth_compression(_small(), **GEOMETRY, reference_range="centre")


@pytest.mark.slow
class TestSnrLoss:
    def test_rectangular_window_loses_the_beam_taper_only(self, rcmc_rect):
        out = azimuth_compression(rcmc_rect, **GEOMETRY, window="rectangular")
        assert out.azimuth_snr_loss == pytest.approx(-1.776639, abs=1e-3)

    def test_kaiser_window(self, rcmc_rect):
        out = azimuth_compression(rcmc_rect, **GEOMETRY)
        assert out.azimuth_snr_loss == pytest.approx(-1.666257, abs=1e-3)

    def test_the_range_loss_is_kept(self, rcmc_rect):
        out = azimuth_compression(rcmc_rect, **GEOMETRY, window="rectangular")
        assert out.range_snr_loss == pytest.approx(0.0, abs=1e-12)


class TestBlock:
    def test_metadata(self):
        meta = get_block("azimuth_compression")
        assert meta.category == "azimuth"
        assert meta.accepts == Domains("time", "frequency")
        assert meta.produces == Domains(None, None)
        assert meta.scenario == (
            "altitude",
            "look_angle",
            "squint",
            "velocity",
            "carrier_frequency",
            "antenna_length",
            "beam_pattern",
            "array",
        )
