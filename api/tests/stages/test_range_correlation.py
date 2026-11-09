import math
from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, get_block
from sar_sim.stages.range_compression import range_compression
from sar_sim.stages.range_correlation import range_correlation
from sar_sim.stages.raw_data import raw_data, raw_data_source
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
def raw():
    return raw_data_source(**AIRCRAFT, targets=CENTRE)


@pytest.fixture(scope="module")
def sub(raw):
    """200 rows around the beam centre, as a chunk of the whole matrix."""
    return replace(raw, data=raw.data[2200:2400].copy(), row_offset=2200)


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


class TestRangeCorrelation:
    @pytest.mark.parametrize("window", ["rectangular", "kaiser"])
    def test_equals_the_frequency_path(self, sub, window):
        time = range_correlation(sub, T, K, FS, window=window).data
        frequency = range_ifft(range_compression(range_fft(sub), T, K, FS, window=window)).data
        peak = float(np.abs(frequency).max())
        np.testing.assert_allclose(time, frequency, rtol=0, atol=1e-5 * peak)

    def test_registers_at_the_delay(self, beam_centre_row):
        data, expected = beam_centre_row
        y = np.abs(range_correlation(data, T, K, FS, window="rectangular").data[0])
        assert int(y.argmax()) == round(expected) == 604
        # measured 0.955 T: the sample grid misses the peak by 0.2 sample
        assert y.max() == pytest.approx(0.955 * T, rel=5e-3)

    def test_keeps_shape_axes_and_dtype(self, sub):
        out = range_correlation(sub, T, K, FS)
        assert out.data.shape == sub.data.shape
        assert out.data.dtype == np.complex64
        assert out.range == sub.range
        assert out.azimuth == sub.azimuth
        assert out.row_offset == 2200


class TestValidation:
    def test_needs_range_time(self, sub):
        with pytest.raises(ValueError, match="needs range time"):
            range_correlation(range_fft(sub), T, K, FS)

    def test_sampling_rate_must_match(self, sub):
        with pytest.raises(ValueError, match="differs from the data rate"):
            range_correlation(sub, T, K, 60e6)

    def test_unknown_window(self, sub):
        with pytest.raises(ValueError, match="window"):
            range_correlation(sub, T, K, FS, window="nope")


class TestSnrLoss:
    def test_rectangular_window_has_no_loss(self, sub):
        out = range_correlation(sub, T, K, FS, window="rectangular")
        assert out.range_snr_loss == pytest.approx(0.0, abs=1e-12)

    def test_kaiser_loss_equals_the_matched_filter_loss(self, sub):
        out = range_correlation(sub, T, K, FS)
        frequency = range_compression(range_fft(sub), T, K, FS)
        assert out.range_snr_loss == pytest.approx(-0.3646, abs=1e-3)
        assert out.range_snr_loss == pytest.approx(frequency.range_snr_loss, abs=1e-9)

    def test_a_second_correlation_adds(self, sub):
        out = range_correlation(replace(sub, range_snr_loss=-1.0), T, K, FS)
        assert out.range_snr_loss == pytest.approx(-1.3646, abs=1e-3)


class TestBlock:
    def test_metadata(self):
        meta = get_block("range_correlation")
        assert meta.title == "Range correlation"
        assert meta.category == "range"
        assert meta.chunk == "rows"
        assert meta.accepts == Domains("time", None)
        assert meta.produces == Domains(None, None)
        assert meta.scenario == ("pulse_duration", "chirp_rate", "sampling_rate")
