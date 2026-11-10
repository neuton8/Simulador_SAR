import math

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, get_block
from sar_sim.primitives.geometry.acquisition import closest_approach_range
from sar_sim.primitives.processing.transforms import shifted_frequency_axis
from sar_sim.stages.rcmc import bin_closest_ranges, rcmc

C = 299_792_458.0
LOOK = math.radians(70.5)


def _small(range_domain="time", azimuth_domain="frequency"):
    return ProcessingData(
        np.ones((4, 5), dtype=np.complex64),
        AxisState(azimuth_domain, 600.0, 0, 4, 4),
        AxisState(range_domain, 120e6, 23382, 5, 5),
    )


@pytest.mark.slow
class TestRcmc:
    def test_keeps_shape_dtype_and_axes(self, range_doppler_rect, rcmc_rect):
        assert rcmc_rect.data.shape == (9216, 1231)
        assert rcmc_rect.data.dtype == np.complex64
        assert rcmc_rect.azimuth == range_doppler_rect.azimuth
        assert rcmc_rect.range == range_doppler_rect.range

    def test_straightens_the_migration_in_the_doppler_band(self, range_doppler_rect, rcmc_rect):
        f = shifted_frequency_axis(9216, 600.0, 4203)
        band = np.abs(f - 273.6103) < 442.9325 / 2
        before = np.argmax(np.abs(range_doppler_rect.data[band]), axis=1)
        after = np.argmax(np.abs(rcmc_rect.data[band]), axis=1)
        assert before.max() - before.min() >= 10
        assert np.all(after == 601)

    def test_scene_centre_reference_also_straightens_the_centre_target(self, range_doppler_rect):
        out = rcmc(range_doppler_rect, 10e3, LOOK, 250.0, 9.4e9, "scene_centre")
        f = shifted_frequency_axis(9216, 600.0, 4203)
        band = np.abs(f - 273.6103) < 442.9325 / 2
        assert np.all(np.argmax(np.abs(out.data[band]), axis=1) == 601)


class TestBinClosestRanges:
    def test_per_bin(self):
        out = bin_closest_ranges(_small(), "per_bin", 10e3, LOOK)
        np.testing.assert_allclose(out, C * (23382 + np.arange(5)) / (2 * 120e6), rtol=1e-12)

    def test_scene_centre(self):
        out = bin_closest_ranges(_small(), "scene_centre", 10e3, LOOK)
        np.testing.assert_allclose(out, closest_approach_range(10e3, LOOK))
        assert out.shape == (5,)

    def test_unknown_name(self):
        with pytest.raises(ValueError, match="reference_range"):
            bin_closest_ranges(_small(), "centre", 10e3, LOOK)


class TestValidation:
    def test_range_must_be_time(self):
        with pytest.raises(ValueError, match="rcmc needs range time"):
            rcmc(_small("frequency"), 10e3, LOOK, 250.0, 9.4e9)

    def test_azimuth_must_be_frequency(self):
        with pytest.raises(ValueError, match="rcmc needs azimuth frequency"):
            rcmc(_small(azimuth_domain="time"), 10e3, LOOK, 250.0, 9.4e9)

    def test_reference_range(self):
        with pytest.raises(ValueError, match="reference_range must be one of"):
            rcmc(_small(), 10e3, LOOK, 250.0, 9.4e9, reference_range="centre")


class TestBlock:
    def test_metadata(self):
        import sar_sim.stages.rcmc  # noqa: F401

        meta = get_block("rcmc")
        assert meta.category == "azimuth"
        assert meta.accepts == Domains("time", "frequency")
        assert meta.produces == Domains(None, None)
        assert meta.scenario == (
            "altitude",
            "look_angle",
            "squint",
            "velocity",
            "carrier_frequency",
        )
        assert meta.stage == "rcmc"
