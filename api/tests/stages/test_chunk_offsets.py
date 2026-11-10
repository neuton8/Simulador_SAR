"""A block run on row or column chunks (with offsets) equals the run on the whole matrix."""

import math
from dataclasses import replace

import numpy as np
import pytest

from sar_sim.stages.azimuth_compression import azimuth_compression
from sar_sim.stages.azimuth_correlation import azimuth_correlation
from sar_sim.stages.range_compression import range_compression
from sar_sim.stages.range_correlation import range_correlation
from sar_sim.stages.raw_data import raw_data_source
from sar_sim.stages.rcmc import rcmc
from sar_sim.stages.squint_correction import squint_correction
from sar_sim.stages.transforms import azimuth_fft, azimuth_ifft, range_fft, range_ifft

AIRCRAFT = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
    antenna_height=0.24,
    prf=600.0,
    pulse_duration=10e-6,
    chirp_rate=10e12,
    sampling_rate=120e6,
)
GEOMETRY = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
)
SQUINT_GEOMETRY = {k: v for k, v in GEOMETRY.items() if k != "antenna_length"}
LOOK = math.radians(70.5)
SQUINT = math.radians(1.0)
CENTRE = [(0.0, 0.0, 1.0)]


@pytest.fixture(scope="module")
def raw():
    return raw_data_source(**AIRCRAFT, targets=CENTRE)


def _splits(n):
    """Three consecutive spans of unequal size covering ``[0, n)``."""
    return [(0, n // 3), (n // 3, 2 * n // 3), (2 * n // 3, n)]


def _chunks(data, axis):
    for start, stop in _splits(data.data.shape[0 if axis == "rows" else 1]):
        if axis == "rows":
            yield replace(data, data=data.data[start:stop].copy(), row_offset=start)
        else:
            yield replace(data, data=data.data[:, start:stop].copy(), col_offset=start)


def _assert_chunked(function, source, axis, *args, **kwargs):
    """Run ``function`` on the whole ``source`` and on its chunks; compare the matrices."""
    whole = function(source, *args, **kwargs).data
    parts = [function(chunk, *args, **kwargs).data for chunk in _chunks(source, axis)]
    joined = np.concatenate(parts, axis=0 if axis == "rows" else 1)
    assert joined.shape == whole.shape
    peak = float(np.abs(whole).max())
    np.testing.assert_allclose(joined, whole, rtol=1e-5, atol=1e-6 * peak)


class TestRowChunks:
    @pytest.mark.slow
    def test_range_fft(self, raw):
        _assert_chunked(range_fft, raw, "rows")

    def test_range_ifft(self, raw):
        _assert_chunked(range_ifft, range_fft(raw), "rows")

    def test_range_compression(self, raw):
        _assert_chunked(range_compression, range_fft(raw), "rows", 10e-6, 10e12, 120e6)

    @pytest.mark.slow
    def test_range_correlation(self, raw):
        _assert_chunked(range_correlation, raw, "rows", 10e-6, 10e12, 120e6)

    @pytest.mark.slow
    def test_squint_correction(self, raw):
        compressed = range_compression(range_fft(raw), 10e-6, 10e12, 120e6)
        _assert_chunked(squint_correction, compressed, "rows", **SQUINT_GEOMETRY)

    @pytest.mark.slow
    @pytest.mark.parametrize("reference", ["per_bin", "scene_centre"])
    def test_rcmc(self, range_doppler_rect, reference):
        _assert_chunked(
            rcmc, range_doppler_rect, "rows", 10e3, LOOK, 250.0, 9.4e9, reference_range=reference
        )

    @pytest.mark.slow
    @pytest.mark.parametrize("reference", ["per_bin", "scene_centre"])
    def test_azimuth_compression(self, rcmc_rect, reference):
        _assert_chunked(
            azimuth_compression, rcmc_rect, "rows", **GEOMETRY, reference_range=reference
        )

    @pytest.mark.slow
    def test_rcmc_after_the_squint_correction(self, squint_range_doppler):
        _assert_chunked(rcmc, squint_range_doppler, "rows", 10e3, LOOK, 250.0, 9.4e9, squint=SQUINT)

    @pytest.mark.slow
    def test_azimuth_compression_after_the_squint_correction(self, squint_rcmc):
        _assert_chunked(azimuth_compression, squint_rcmc, "rows", **GEOMETRY)


@pytest.mark.slow
class TestColumnChunks:
    def test_azimuth_fft(self, raw):
        _assert_chunked(azimuth_fft, raw, "columns", SQUINT, 250.0, 9.4e9)

    def test_azimuth_ifft(self, range_doppler_rect):
        _assert_chunked(azimuth_ifft, range_doppler_rect, "columns")

    def test_azimuth_correlation(self, rcmc_time_rect):
        _assert_chunked(
            azimuth_correlation, rcmc_time_rect, "columns", **GEOMETRY, window="rectangular"
        )


class TestRawDataRows:
    @pytest.mark.slow
    @pytest.mark.parametrize("presum", [1, 4])
    def test_output_rows_equal_the_rows_of_the_whole_output(self, presum):
        whole = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=presum)
        rows = whole.data.shape[0]
        for a, b in [(0, 7), (7, rows // 2), (rows // 2, rows)]:
            part = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=presum, output_rows=(a, b))
            assert part.row_offset == a
            assert part.data.shape == (b - a, whole.data.shape[1])
            assert part.azimuth == whole.azimuth
            assert part.range == whole.range
            peak = float(np.abs(whole.data).max())
            np.testing.assert_allclose(part.data, whole.data[a:b], rtol=1e-5, atol=1e-6 * peak)

    @pytest.mark.parametrize("rows", [(5, 5), (-1, 3), (0, 10**6), (9, 3)])
    def test_empty_or_outside_output_rows_raise(self, rows):
        with pytest.raises(ValueError, match="output_rows"):
            raw_data_source(**AIRCRAFT, targets=CENTRE, output_rows=rows)
