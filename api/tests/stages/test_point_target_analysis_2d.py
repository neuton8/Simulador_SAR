import math
from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, get_block
from sar_sim.core.scenario import PointTarget
from sar_sim.primitives.echo.antenna import plane_beam
from sar_sim.primitives.echo.sampling import sample_times
from sar_sim.primitives.geometry.acquisition import ground_range, two_way_delay, wavelength
from sar_sim.primitives.geometry.azimuth import doppler_bandwidth, doppler_centroid
from sar_sim.primitives.geometry.targets import target_closest_range
from sar_sim.stages.point_target_analysis_2d import point_target_analysis_2d
from scenes import CENTRE

C = 299_792_458.0
T = 10e-6
K = 10e12
FS = 120e6
GEOMETRY = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
)
ANALYSIS = dict(**GEOMETRY, pulse_duration=T, chirp_rate=K)

LAM = wavelength(9.4e9)
FC = doppler_centroid(250.0, math.radians(1.0), LAM)
BD = doppler_bandwidth(250.0, math.radians(1.0), 1.0)
R0 = target_closest_range(10e3, ground_range(10e3, math.radians(70.5)))
TAU0 = 2 * R0 / C  # 23982.546 range samples


def _sinc_image(first_az=-64, first_rg=23919, rows=128, cols=128):
    eta = sample_times(np.arange(rows), first_az, 600.0)
    tau = sample_times(np.arange(cols), first_rg, FS)
    img = (
        np.sinc(BD * eta)[:, None]
        * np.sinc(100e6 * (tau - TAU0))[None, :]
        * np.exp(2j * np.pi * FC * eta)[:, None]
    )
    return ProcessingData(
        img.astype(np.complex64),
        AxisState("time", 600.0, first_az, rows, rows),
        AxisState("time", FS, first_rg, cols, cols),
    )


def _noisy_image(offsets, noise_power, cross=0.0, seed=3):
    """256 x 256 image of unit sinc targets at ``(dx, dy)`` offsets in circular Gaussian noise.

    With ``cross`` > 0 a constant is added to the rows and columns within 16 samples of every
    target's rounded expected cell, as a stand-in for the processor sidelobes.
    """
    rows = cols = 256
    first_az, first_rg = -128, 23854
    eta = sample_times(np.arange(rows), first_az, 600.0)
    tau = sample_times(np.arange(cols), first_rg, FS)
    ground = ground_range(10e3, math.radians(70.5))
    img = np.zeros((rows, cols), dtype=complex)
    for dx, dy in offsets:
        eta_t = dx / 250.0
        tau_t = two_way_delay(target_closest_range(10e3, ground + dy))
        img += (
            np.sinc(BD * (eta - eta_t))[:, None]
            * np.sinc(100e6 * (tau - tau_t))[None, :]
            * np.exp(2j * np.pi * FC * eta)[:, None]
        )
        if cross > 0:
            row, col = round(eta_t * 600.0 - first_az), round(tau_t * FS - first_rg)
            img[max(row - 16, 0) : row + 17, :] += cross
            img[:, max(col - 16, 0) : col + 17] += cross
    rng = np.random.default_rng(seed)
    img += (rng.standard_normal(img.shape) + 1j * rng.standard_normal(img.shape)) * math.sqrt(
        noise_power / 2
    )
    return ProcessingData(
        img.astype(np.complex64),
        AxisState("time", 600.0, first_az, rows, rows),
        AxisState("time", FS, first_rg, cols, cols),
        thermal_noise=True,
    )


def _expected_snr(t, noise_power=1e-4):
    return 10 * math.log10(t.peak_magnitude**2 / noise_power - 1)


class TestImageSnr:
    def test_without_noise_it_is_not_measured(self):
        report = point_target_analysis_2d(_sinc_image(), **ANALYSIS, targets=CENTRE)
        assert report.targets[0].measured_snr is None
        assert report.range_snr_loss is None
        assert report.azimuth_snr_loss is None

    def test_one_target(self):
        t = point_target_analysis_2d(
            _noisy_image([(0, 0)], 1e-4), **ANALYSIS, targets=CENTRE
        ).targets[0]
        assert t.measured_snr == pytest.approx(_expected_snr(t), abs=0.2)
        assert t.measured_snr == pytest.approx(40.0, abs=0.5)

    def test_bands_through_the_peak_are_left_out(self):
        # the bands are 20 dB above the noise and would bias the floor high if they were kept
        t = point_target_analysis_2d(
            _noisy_image([(0, 0)], 1e-4, cross=0.1), **ANALYSIS, targets=CENTRE
        ).targets[0]
        assert t.measured_snr == pytest.approx(_expected_snr(t), abs=0.2)

    def test_bands_through_the_other_targets_are_left_out(self):
        # about 38 range samples apart: inside each other's floor box (64) but outside each
        # other's peak search (32), which at 30 samples could pick the neighbour's equal peak
        targets = (PointTarget(0.0, 0.0), PointTarget(0.0, 50.0))
        report = point_target_analysis_2d(
            _noisy_image([(0, 0), (0, 50)], 1e-4, cross=0.1), **ANALYSIS, targets=targets
        )
        for t in report.targets:
            assert t.measured_snr == pytest.approx(_expected_snr(t), abs=0.3)

    def test_the_report_carries_the_losses(self):
        image = replace(_sinc_image(), range_snr_loss=-0.36, azimuth_snr_loss=-1.67)
        report = point_target_analysis_2d(image, **ANALYSIS, targets=CENTRE)
        assert report.range_snr_loss == -0.36
        assert report.azimuth_snr_loss == -1.67


class TestSyntheticTarget:
    @pytest.fixture(scope="module")
    def report(self):
        return point_target_analysis_2d(_sinc_image(), **ANALYSIS, targets=CENTRE)

    def test_unweighted_resolutions(self, report):
        assert report.range_resolution == pytest.approx(1.328081, rel=1e-6)
        assert report.azimuth_resolution == 0.5

    def test_expected_position(self, report):
        t = report.targets[0]
        assert t.index == 0
        assert t.error is None
        assert t.expected_along_track == 0.0
        assert t.expected_range == pytest.approx(29957.443, rel=1e-8)

    def test_position_error(self, report):
        t = report.targets[0]
        assert abs(t.azimuth_error) < 1e-3
        assert abs(t.range_error) < 0.03

    def test_resolution(self, report):
        t = report.targets[0]
        assert t.irw_azimuth == pytest.approx(0.886 * 250 / BD, rel=5e-3)
        assert t.irw_range == pytest.approx(0.886 * C / 2 / 100e6, rel=5e-3)

    def test_sidelobes(self, report):
        t = report.targets[0]
        assert t.pslr_azimuth == pytest.approx(-13.26, abs=0.2)
        assert t.pslr_range == pytest.approx(-13.26, abs=0.2)
        assert t.islr_2d is not None
        assert t.peak_magnitude == pytest.approx(1.0, abs=0.01)

    def test_chip_and_cuts(self, report):
        t = report.targets[0]
        assert t.chip.shape == (512, 512)
        assert len(t.chip_along_track) == len(t.chip_range) == 512
        assert t.chip_along_track[1] - t.chip_along_track[0] == pytest.approx(250 / 600 / 16)
        assert t.chip_range[1] - t.chip_range[0] == pytest.approx(C / (2 * FS) / 16)
        assert len(t.cut_azimuth) == len(t.cut_range) == 512

    def test_chip_size_and_factor(self):
        t = point_target_analysis_2d(
            _sinc_image(), **ANALYSIS, targets=CENTRE, chip_size=16, upsample_factor=8
        ).targets[0]
        assert t.chip.shape == (128, 128)

    def test_nbytes_counts_the_arrays(self, report):
        t = report.targets[0]
        arrays = (t.chip_along_track, t.chip_range, t.chip, t.cut_azimuth, t.cut_range)
        assert t.nbytes == sum(a.nbytes for a in arrays)
        assert report.nbytes == t.nbytes

    def test_the_doppler_centroid_is_removed_before_interpolating(self):
        t = point_target_analysis_2d(
            _sinc_image(), **{**ANALYSIS, "squint": 0.0}, targets=CENTRE
        ).targets[0]
        assert t.pslr_azimuth > -8  # measured -5.0 without the demodulation


class TestTargetErrors:
    def test_chip_that_does_not_fit(self):
        t = point_target_analysis_2d(_sinc_image(first_az=-5), **ANALYSIS, targets=CENTRE).targets[
            0
        ]
        assert t.error == "The 32-sample chip around the peak does not fit in the image."
        assert t.irw_azimuth is None and t.peak_magnitude is None
        assert t.chip is None

    def test_expected_position_outside_the_image(self):
        t = point_target_analysis_2d(
            _sinc_image(first_az=1000), **ANALYSIS, targets=CENTRE
        ).targets[0]
        assert t.error == "The expected position lies outside the image."

    def test_one_target_can_fail_while_another_works(self):
        report = point_target_analysis_2d(
            _sinc_image(), **ANALYSIS, targets=(PointTarget(0.0, 0.0), PointTarget(1000.0, 0.0))
        )
        assert report.targets[0].error is None
        assert report.targets[1].error == "The expected position lies outside the image."


class TestValidation:
    def test_range_must_be_time(self):
        d = _sinc_image()
        bad = ProcessingData(d.data, d.azimuth, AxisState("frequency", FS, 0, 128, 128))
        with pytest.raises(ValueError, match="needs range time"):
            point_target_analysis_2d(bad, **ANALYSIS, targets=CENTRE)

    def test_azimuth_must_be_time(self):
        d = _sinc_image()
        bad = ProcessingData(d.data, AxisState("frequency", 600.0, 0, 128, 128), d.range)
        with pytest.raises(ValueError, match="needs azimuth time"):
            point_target_analysis_2d(bad, **ANALYSIS, targets=CENTRE)

    def test_targets(self):
        with pytest.raises(ValueError, match="At least one target"):
            point_target_analysis_2d(_sinc_image(), **ANALYSIS, targets=())

    def test_chip_size(self):
        with pytest.raises(ValueError, match="chip_size"):
            point_target_analysis_2d(_sinc_image(), **ANALYSIS, targets=CENTRE, chip_size=3)

    def test_upsample_factor(self):
        with pytest.raises(ValueError, match="upsample_factor"):
            point_target_analysis_2d(_sinc_image(), **ANALYSIS, targets=CENTRE, upsample_factor=0)

    def test_main_lobe_factor(self):
        with pytest.raises(ValueError, match="main_lobe_factor"):
            point_target_analysis_2d(_sinc_image(), **ANALYSIS, targets=CENTRE, main_lobe_factor=0)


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


@pytest.mark.slow
class TestPhasedArray:
    def test_unweighted_azimuth_resolution_follows_the_equivalent_length(self, focused_rect):
        report = point_target_analysis_2d(
            focused_rect, **ANALYSIS, targets=CENTRE, beam_pattern="array", array=TAYLOR
        )
        expected = plane_beam("array", LAM, 1.0, TAYLOR["azimuth"]).equivalent_length / 2
        assert report.azimuth_resolution == pytest.approx(expected, rel=1e-12)
        assert report.azimuth_resolution < 0.5

    def test_sinc2_gives_half_the_antenna_length(self, focused_rect):
        report = point_target_analysis_2d(focused_rect, **ANALYSIS, targets=CENTRE)
        assert report.azimuth_resolution == 0.5

    def test_array_mode_needs_the_array(self, focused_rect):
        with pytest.raises(ValueError, match="needs the array design"):
            point_target_analysis_2d(focused_rect, **ANALYSIS, targets=CENTRE, beam_pattern="array")


@pytest.mark.slow
class TestDefaultScene:
    @pytest.fixture(scope="module")
    def report(self, focused_rect):
        return point_target_analysis_2d(focused_rect, **ANALYSIS, targets=CENTRE)

    def test_position(self, report):
        t = report.targets[0]
        assert t.error is None
        assert abs(t.azimuth_error) < 0.2
        assert abs(t.range_error) < 0.05

    def test_resolution_against_the_unweighted_values(self, report):
        t = report.targets[0]
        assert t.irw_range == pytest.approx(report.range_resolution, rel=0.01)
        assert 0.5 < t.irw_azimuth < 0.6

    def test_sidelobes(self, report):
        t = report.targets[0]
        assert t.pslr_range == pytest.approx(-13.24, abs=0.3)
        assert t.pslr_azimuth < -14
        assert t.islr_range == pytest.approx(-10.57, abs=0.5)
        assert t.islr_2d is not None


class TestBlock:
    def test_metadata(self):
        meta = get_block("point_target_analysis_2d")
        assert meta.category == "analysis"
        assert meta.sink is True
        assert meta.accepts == Domains("time", "time")
        assert meta.stage == "point_target_analysis_2d"
