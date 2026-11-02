import math
from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, ProcessingData
from sar_sim.stages.range_compression import range_compression
from sar_sim.stages.raw_data import RAW_DATA_FIELDS, raw_data, raw_data_source
from sar_sim.stages.transforms import range_fft, range_ifft

C = 299_792_458.0
T = 10e-6
K = 10e12
FS = 120e6
AIRCRAFT = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
    antenna_height=0.24,
    prf=600.0,
    pulse_duration=T,
    chirp_rate=K,
    sampling_rate=FS,
)
CENTRE = [(0.0, 0.0, 1.0)]
ROW = 2296  # beam-centre row of the single centre target


@pytest.fixture(scope="module")
def beam_centre_row():
    r = raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=[ROW])
    data = ProcessingData(
        r["data"],
        AxisState("time", 600.0, r["first_pulse"] + ROW, 1, 1),
        AxisState("time", FS, r["first_sample"], 1231, 1231),
    )
    eta = float(r["slow_time"][0])
    r0 = float(r["target_closest_range"][0])
    expected = 2 * math.hypot(r0, 250.0 * eta) * FS / C - r["first_sample"]
    return data, expected


def _compress(data, **kwargs):
    spectrum = range_fft(data)
    args = dict(pulse_duration=T, chirp_rate=K, sampling_rate=FS) | kwargs
    return range_ifft(range_compression(spectrum, **args)).data[0]


class TestRangeCompression:
    def test_rectangular_replica_registers_at_the_delay(self, beam_centre_row):
        data, expected = beam_centre_row
        y = np.abs(_compress(data, window="rectangular"))
        assert abs(int(y.argmax()) - expected) <= 0.5
        # measured 0.955 T: the sample grid misses the peak by 0.2 sample
        assert 0.9 * T <= y.max() <= T

    def test_kaiser_peak_is_lower(self, beam_centre_row):
        data, expected = beam_centre_row
        y = np.abs(_compress(data, window="kaiser", kaiser_beta=2.5))
        assert abs(int(y.argmax()) - expected) <= 0.5
        # measured 0.711 T: the window removes energy
        assert 0.6 * T < y.max() < 0.8 * T

    def test_analytic_filter_registers_at_the_same_sample(self, beam_centre_row):
        data, _ = beam_centre_row
        rect = np.abs(_compress(data, window="rectangular")).argmax()
        analytic = np.abs(_compress(data, window="rectangular", filter_design="analytic")).argmax()
        assert analytic == rect

    def test_shape_and_dtype_are_kept(self, beam_centre_row):
        data, _ = beam_centre_row
        spectrum = range_fft(data)
        out = range_compression(spectrum, T, K, FS)
        assert out.data.shape == spectrum.data.shape
        assert out.data.dtype == np.complex64
        assert out.range == spectrum.range


class TestValidation:
    def test_needs_range_frequency(self, beam_centre_row):
        data, _ = beam_centre_row
        with pytest.raises(ValueError, match="range_compression needs range frequency"):
            range_compression(data, T, K, FS)

    def test_sampling_rate_must_match(self, beam_centre_row):
        data, _ = beam_centre_row
        with pytest.raises(ValueError, match="differs from the data rate"):
            range_compression(range_fft(data), T, K, 60e6)

    def test_unknown_filter_design(self, beam_centre_row):
        data, _ = beam_centre_row
        with pytest.raises(ValueError, match="filter_design"):
            range_compression(range_fft(data), T, K, FS, filter_design="nope")

    def test_unknown_window(self, beam_centre_row):
        data, _ = beam_centre_row
        with pytest.raises(ValueError, match="window"):
            range_compression(range_fft(data), T, K, FS, window="nope")

    def test_line_shorter_than_the_pulse(self, beam_centre_row):
        data, _ = beam_centre_row
        short = ProcessingData(
            data.data[:, :10],
            data.azimuth,
            AxisState("frequency", FS, 0, 10, 10),
        )
        with pytest.raises(ValueError, match="fewer than the pulse"):
            range_compression(short, T, K, FS)


class TestSnrLoss:
    def test_rectangular_window_has_no_loss(self, beam_centre_row):
        data, _ = beam_centre_row
        out = range_compression(range_fft(data), T, K, FS, window="rectangular")
        assert out.range_snr_loss == pytest.approx(0.0, abs=1e-12)

    def test_kaiser_loss(self, beam_centre_row):
        data, _ = beam_centre_row
        spectrum = range_fft(data)
        replica = range_compression(spectrum, T, K, FS)
        analytic = range_compression(spectrum, T, K, FS, filter_design="analytic")
        assert replica.range_snr_loss == pytest.approx(-0.364613, abs=1e-4)
        assert analytic.range_snr_loss == pytest.approx(-0.3645, abs=1e-3)

    def test_a_second_compression_adds(self, beam_centre_row):
        data, _ = beam_centre_row
        spectrum = replace(range_fft(data), range_snr_loss=-1.0)
        assert range_compression(spectrum, T, K, FS).range_snr_loss == pytest.approx(
            -1.364613, abs=1e-4
        )

    def test_the_raw_input_has_no_loss(self, beam_centre_row):
        data, _ = beam_centre_row
        assert data.range_snr_loss is None


class TestRawDataSource:
    def test_axes_and_shape(self):
        out = raw_data_source(**AIRCRAFT, targets=CENTRE)
        assert out.data.shape == (4591, 1231)
        assert out.data.dtype == np.complex64
        assert out.azimuth == AxisState("time", 600.0, -3551, 4591, 4591)
        assert out.range == AxisState("time", FS, 23382, 1231, 1231)

    def test_block_metadata(self):
        meta = raw_data_source.__block__
        assert meta.stage == "raw_data_source"
        assert meta.scenario == (
            *RAW_DATA_FIELDS,
            "sample_limit",
            "presum_input_limit",
            "output_rows",
        )
