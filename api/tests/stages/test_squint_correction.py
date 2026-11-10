import math

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, get_block
from sar_sim.primitives.geometry.azimuth import doppler_bandwidth
from sar_sim.primitives.processing.transforms import shifted_frequency_axis
from sar_sim.stages.point_target_analysis_2d import point_target_analysis_2d
from sar_sim.stages.range_compression import range_compression
from sar_sim.stages.raw_data import raw_data_source
from sar_sim.stages.squint_correction import squint_correction
from sar_sim.stages.transforms import range_fft, range_ifft

SQUINT_GEOMETRY = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
)
GEOMETRY = dict(**SQUINT_GEOMETRY, antenna_length=1.0)
AIRCRAFT = dict(
    **GEOMETRY,
    antenna_height=0.24,
    prf=600.0,
    pulse_duration=10e-6,
    chirp_rate=10e12,
    sampling_rate=120e6,
)


def _peak_columns(data: ProcessingData) -> tuple[int, int]:
    """Smallest and largest peak column over the rows above half the maximum."""
    magnitude = np.abs(data.data)
    rows = np.flatnonzero(magnitude.max(axis=1) > 0.5 * magnitude.max())
    columns = magnitude[rows].argmax(axis=1)
    return int(columns.min()), int(columns.max())


class TestSquintCorrection:
    @pytest.mark.slow
    def test_flag_shape_and_axes(self, squint_corrected):
        assert squint_corrected.squint_corrected
        assert squint_corrected.data.shape == (4591, 2464)
        assert squint_corrected.range.domain == "frequency"
        assert squint_corrected.azimuth.domain == "time"

    @pytest.mark.slow
    def test_walk_removed(self, squint_corrected):
        low, high = _peak_columns(range_ifft(squint_corrected))
        assert low >= 604 and high <= 606

    def test_walk_present_without_the_block(self):
        raw = raw_data_source(**AIRCRAFT, targets=[(0.0, 0.0, 1.0)])
        plain = range_ifft(range_compression(range_fft(raw), 10e-6, 10e12, 120e6))
        assert _peak_columns(plain) == (601, 612)

    def test_squint_zero_keeps_the_data(self):
        data = ProcessingData(
            np.ones((4, 5), dtype=np.complex64),
            AxisState("time", 600.0, 0, 4, 4),
            AxisState("frequency", 120e6, 0, 5, 5),
        )
        out = squint_correction(data, **{**SQUINT_GEOMETRY, "squint": 0.0})
        assert np.array_equal(out.data, data.data)
        assert out.squint_corrected

    @pytest.mark.slow
    def test_twice_raises(self, squint_corrected):
        with pytest.raises(ValueError, match="already corrected"):
            squint_correction(squint_corrected, **SQUINT_GEOMETRY)

    @pytest.mark.slow
    def test_needs_range_frequency(self, squint_corrected):
        with pytest.raises(ValueError, match="squint_correction needs range frequency"):
            squint_correction(range_ifft(squint_corrected), **SQUINT_GEOMETRY)

    @pytest.mark.slow
    def test_needs_azimuth_time(self, squint_range_doppler):
        with pytest.raises(ValueError, match="needs azimuth time"):
            squint_correction(
                ProcessingData(
                    squint_range_doppler.data,
                    squint_range_doppler.azimuth,
                    AxisState("frequency", 120e6, 0, 5, 5),
                ),
                **SQUINT_GEOMETRY,
            )


@pytest.mark.slow
class TestDownstream:
    def test_band_is_centred_on_zero(self, squint_range_doppler):
        assert squint_range_doppler.azimuth.center_bin == 0
        power = np.abs(squint_range_doppler.data) ** 2
        f = shifted_frequency_axis(
            squint_range_doppler.azimuth.length,
            squint_range_doppler.azimuth.rate,
            squint_range_doppler.azimuth.center_bin,
        )
        centroid = float((power.sum(axis=1) * f).sum() / power.sum())
        assert abs(centroid) < 1.0

    def test_rcmc_aligns_the_rows(self, squint_rcmc):
        band = doppler_bandwidth(250.0, math.radians(1.0), 1.0)
        f = shifted_frequency_axis(
            squint_rcmc.azimuth.length, squint_rcmc.azimuth.rate, squint_rcmc.azimuth.center_bin
        )
        rows = np.flatnonzero(np.abs(f) <= band / 2)
        peaks = np.abs(squint_rcmc.data[rows]).argmax(axis=1)
        assert set(peaks.tolist()) == {604}

    def test_focuses_at_the_beam_centre(self, squint_focused):
        peak = np.unravel_index(np.abs(squint_focused.data).argmax(), squint_focused.data.shape)
        assert (int(peak[0]), int(peak[1])) == (2296, 604)

    def test_point_target_analysis(self, squint_focused):
        report = point_target_analysis_2d(
            squint_focused,
            **GEOMETRY,
            pulse_duration=10e-6,
            chirp_rate=10e12,
            targets=[(0.0, 0.0, 1.0)],
        )
        t = report.targets[0]
        assert t.error is None
        assert t.expected_along_track == pytest.approx(-522.909, abs=1e-3)
        assert t.expected_range == pytest.approx(29962.006, abs=1e-3)
        assert abs(t.azimuth_error) < 0.02
        assert abs(t.range_error) < 0.03
        assert t.irw_azimuth == pytest.approx(0.646, abs=0.005)
        assert t.irw_range == pytest.approx(1.563, abs=0.005)
        assert t.pslr_azimuth == pytest.approx(-27.66, abs=0.1)
        assert t.pslr_range == pytest.approx(-20.90, abs=0.1)


class TestBlock:
    def test_metadata(self):
        meta = get_block("squint_correction")
        assert meta.category == "azimuth"
        assert meta.accepts == Domains("frequency", "time")
        assert meta.produces == Domains(None, None)
        assert meta.scenario == (
            "altitude",
            "look_angle",
            "squint",
            "velocity",
            "carrier_frequency",
        )
        assert meta.stage == "squint_correction"
