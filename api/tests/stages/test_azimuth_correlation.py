import math
from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, get_block
from sar_sim.core.scenario import PointTarget
from sar_sim.stages.azimuth_correlation import azimuth_correlation
from sar_sim.stages.point_target_analysis_2d import point_target_analysis_2d

GEOMETRY = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
)
TARGETS = (PointTarget(0.0, 0.0),)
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


def _columns(d, start, stop):
    return replace(d, data=d.data[:, start:stop].copy(), col_offset=start)


def _small(range_domain="time", azimuth_domain="time"):
    return ProcessingData(
        np.ones((8, 5), dtype=np.complex64),
        AxisState(azimuth_domain, 600.0, 0, 8, 8),
        AxisState(range_domain, 120e6, 23382, 5, 5),
    )


def _analysis(image):
    return point_target_analysis_2d(
        image, **GEOMETRY, pulse_duration=10e-6, chirp_rate=10e12, targets=TARGETS
    ).targets[0]


@pytest.fixture(scope="module")
def hyperbolic_image(rcmc_time_rect):
    return azimuth_correlation(
        rcmc_time_rect, **GEOMETRY, window="rectangular", replica="hyperbolic"
    )


@pytest.mark.slow
class TestAzimuthCorrelation:
    def test_parabolic_matches_the_matched_filter_path(self, rcmc_time_rect, focused_rect):
        out = azimuth_correlation(
            _columns(rcmc_time_rect, 590, 613), **GEOMETRY, window="rectangular"
        )
        ref = focused_rect.data[:, 590:613]
        p_out = np.unravel_index(np.argmax(np.abs(out.data)), out.data.shape)
        p_ref = np.unravel_index(np.argmax(np.abs(ref)), ref.shape)
        assert tuple(int(i) for i in p_out) == tuple(int(i) for i in p_ref) == (3551, 11)
        assert abs(out.data[p_out]) / abs(ref[p_ref]) == pytest.approx(1.0, abs=2e-3)
        # the frequency filter drops the stationary-phase constant: pi/4 below
        assert np.angle(out.data[p_out] / ref[p_ref]) == pytest.approx(math.pi / 4, abs=0.01)
        chip = (slice(3519, 3584), slice(None))
        diff = np.abs(np.abs(out.data[chip]) - np.abs(ref[chip])).max()
        assert diff / np.abs(ref).max() < 3e-3

    def test_hyperbolic_focuses_at_the_zero_doppler_time(self, hyperbolic_image, focused_rect):
        assert abs(_analysis(hyperbolic_image).azimuth_error) < 0.02
        assert _analysis(focused_rect).azimuth_error == pytest.approx(0.13, abs=0.03)

    def test_hyperbolic_peak_is_higher(self, rcmc_time_rect):
        columns = _columns(rcmc_time_rect, 590, 613)
        parabolic = azimuth_correlation(columns, **GEOMETRY, window="rectangular")
        hyperbolic = azimuth_correlation(
            columns, **GEOMETRY, window="rectangular", replica="hyperbolic"
        )
        assert np.abs(hyperbolic.data).max() / np.abs(parabolic.data).max() > 1.03

    def test_scene_centre_reference(self, rcmc_time_rect):
        out = azimuth_correlation(
            _columns(rcmc_time_rect, 590, 613),
            **GEOMETRY,
            window="rectangular",
            reference_range="scene_centre",
        )
        row = np.unravel_index(np.argmax(np.abs(out.data)), out.data.shape)[0]
        assert int(row) == 3551

    def test_keeps_shape_axes_and_dtype(self, rcmc_time_rect):
        columns = _columns(rcmc_time_rect, 590, 613)
        out = azimuth_correlation(columns, **GEOMETRY)
        assert out.data.shape == columns.data.shape
        assert out.data.dtype == np.complex64
        assert out.azimuth == columns.azimuth
        assert out.range == columns.range
        assert out.col_offset == 590


@pytest.mark.slow
class TestSnrLoss:
    def test_rectangular_window(self, rcmc_time_rect):
        out = azimuth_correlation(
            _columns(rcmc_time_rect, 600, 603), **GEOMETRY, window="rectangular"
        )
        assert out.azimuth_snr_loss == pytest.approx(-1.7776, abs=2e-3)
        # within 5e-3 of the Azimuth matched filter's loss
        assert out.azimuth_snr_loss == pytest.approx(-1.776639, abs=5e-3)

    def test_kaiser_window(self, rcmc_time_rect):
        out = azimuth_correlation(_columns(rcmc_time_rect, 600, 603), **GEOMETRY)
        assert out.azimuth_snr_loss == pytest.approx(-1.6671, abs=2e-3)
        assert out.azimuth_snr_loss == pytest.approx(-1.666257, abs=5e-3)

    def test_the_range_loss_is_kept(self, rcmc_time_rect):
        data = replace(_columns(rcmc_time_rect, 600, 603), range_snr_loss=-0.5)
        out = azimuth_correlation(data, **GEOMETRY, window="rectangular")
        assert out.range_snr_loss == pytest.approx(-0.5, abs=1e-12)


class TestValidation:
    def test_range_must_be_time(self):
        with pytest.raises(ValueError, match="needs range time"):
            azimuth_correlation(_small("frequency"), **GEOMETRY)

    def test_azimuth_must_be_time(self):
        with pytest.raises(ValueError, match="needs azimuth time"):
            azimuth_correlation(_small(azimuth_domain="frequency"), **GEOMETRY)

    @pytest.mark.slow
    def test_squint_corrected_data_are_refused(self, rcmc_time_rect):
        data = replace(_columns(rcmc_time_rect, 600, 603), squint_corrected=True)
        with pytest.raises(ValueError, match="squint-corrected"):
            azimuth_correlation(data, **GEOMETRY)

    def test_unknown_replica(self):
        with pytest.raises(ValueError, match="replica"):
            azimuth_correlation(_small(), **GEOMETRY, replica="nope")

    def test_unknown_window(self):
        with pytest.raises(ValueError, match="window"):
            azimuth_correlation(_small(), **GEOMETRY, window="nope")

    def test_unknown_reference_range(self):
        with pytest.raises(ValueError, match="reference_range"):
            azimuth_correlation(_small(), **GEOMETRY, reference_range="centre")

    def test_array_mode_needs_the_array(self):
        with pytest.raises(ValueError, match="needs the array design"):
            azimuth_correlation(_small(), **GEOMETRY, beam_pattern="array")


@pytest.mark.slow
class TestPhasedArray:
    def test_array_beam_runs(self, rcmc_time_rect):
        out = azimuth_correlation(
            _columns(rcmc_time_rect, 600, 603), **GEOMETRY, beam_pattern="array", array=TAYLOR
        )
        assert out.data.shape == (rcmc_time_rect.data.shape[0], 3)
        assert out.azimuth_snr_loss < 0


class TestBlock:
    def test_metadata(self):
        meta = get_block("azimuth_correlation")
        assert meta.title == "Azimuth correlation"
        assert meta.category == "azimuth"
        assert meta.chunk == "columns"
        assert meta.accepts == Domains("time", "time")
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
