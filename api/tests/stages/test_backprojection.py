import math
from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, get_block
from sar_sim.core.scenario import PointTarget
from sar_sim.primitives.echo.antenna import azimuth_beam
from sar_sim.primitives.echo.sampling import sample_index
from sar_sim.primitives.geometry.acquisition import (
    beam_center_range,
    closest_approach_range,
    ground_range,
    two_way_delay,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import exposure_time
from sar_sim.primitives.geometry.targets import (
    target_closest_range,
    target_position,
    zero_doppler_time,
)
from sar_sim.stages.azimuth_correlation import azimuth_correlation
from sar_sim.stages.backprojection import backprojection
from sar_sim.stages.point_target_analysis_2d import point_target_analysis_2d, target_cell
from sar_sim.stages.range_correlation import range_correlation
from sar_sim.stages.raw_data import raw_data_source
from sar_sim.stages.rcmc import rcmc
from sar_sim.stages.transforms import azimuth_fft, azimuth_ifft
from scenes import ANTENNA, BROADSIDE, CENTRE, CHIRP, PLATFORM, SCENE

# A scene small enough for the full-image tests: a longer antenna shortens the exposure and a
# short, wide-band pulse shortens the range gate.
TINY_ANTENNA = replace(ANTENNA, antenna_length=8.0)
TINY_CHIRP = replace(CHIRP, pulse_duration=2e-6, chirp_rate=50e12)
TINY_SCENE = {"platform": BROADSIDE, "antenna": TINY_ANTENNA, "chirp": TINY_CHIRP}
TINY_MAX_PULSES, TINY_MAX_SAMPLES, TINY_MAX_EXPOSURE = 600, 300, 300


def _small(range_domain="time", azimuth_domain="time"):
    return ProcessingData(
        np.ones((8, 5), dtype=np.complex64),
        AxisState(azimuth_domain, 600.0, 0, 8, 8),
        AxisState(range_domain, 120e6, 23382, 5, 5),
    )


def _analysis(image, platform=PLATFORM):
    return point_target_analysis_2d(image, platform, ANTENNA, CHIRP, targets=CENTRE).targets[0]


def _cell(data, platform=BROADSIDE):
    """Nearest image cell (row, column) of the centre target, as the point-target analysis does."""
    x, y = (
        float(v)
        for v in target_position(0.0, 0.0, ground_range(platform.altitude, platform.look_angle))[:2]
    )
    r0 = target_closest_range(platform.altitude, y)
    eta = zero_doppler_time(x, platform.velocity)
    row = round(float(sample_index(eta, data.azimuth.first_index, data.azimuth.rate)))
    col = round(float(sample_index(two_way_delay(r0), data.range.first_index, data.range.rate)))
    return row, col


def _patch(data, patch_size):
    """Rows and columns of the patch around the centre target's cell, clipped to the grid."""
    row, col = _cell(data)
    half = patch_size // 2
    rows, cols = data.data.shape
    return (
        slice(max(row - half, 0), min(row + half, rows)),
        slice(max(col - half, 0), min(col + half, cols)),
    )


@pytest.fixture(scope="module")
def default_compressed():
    """Default scene, one centre target, after the Range correlation (rectangular window)."""
    raw = raw_data_source(**SCENE, targets=CENTRE)
    return range_correlation(raw, CHIRP, window="rectangular")


@pytest.fixture(scope="module")
def tiny_compressed():
    """The tiny scene after the Range correlation; its size is asserted first."""
    raw = raw_data_source(**TINY_SCENE, targets=CENTRE)
    lam = wavelength(TINY_ANTENNA.carrier_frequency)
    length = exposure_time(
        lam,
        beam_center_range(
            closest_approach_range(BROADSIDE.altitude, BROADSIDE.look_angle), BROADSIDE.squint
        ),
        azimuth_beam(TINY_ANTENNA, lam).equivalent_length,
        BROADSIDE.velocity,
        BROADSIDE.squint,
    )
    assert raw.data.shape[0] <= TINY_MAX_PULSES
    assert raw.data.shape[1] <= TINY_MAX_SAMPLES
    assert length * BROADSIDE.prf <= TINY_MAX_EXPOSURE
    return range_correlation(raw, TINY_CHIRP, window="rectangular")


def _tiny_bp(tiny_compressed, **kwargs):
    return backprojection(
        tiny_compressed, BROADSIDE, TINY_ANTENNA, CENTRE, window="rectangular", **kwargs
    )


@pytest.fixture(scope="module")
def default_image(default_compressed):
    return backprojection(
        default_compressed, PLATFORM, ANTENNA, CENTRE, window="rectangular", region="targets"
    )


@pytest.fixture(scope="module")
def reference_image(default_compressed):
    """Range correlation, Azimuth FFT, RCMC, Azimuth IFFT, hyperbolic Azimuth correlation."""
    spectrum = azimuth_fft(default_compressed, PLATFORM, ANTENNA)
    time = azimuth_ifft(rcmc(spectrum, PLATFORM, ANTENNA))
    return azimuth_correlation(time, PLATFORM, ANTENNA, window="rectangular", replica="hyperbolic")


@pytest.mark.slow
class TestFocus:
    def test_azimuth_position_error(self, default_image):
        assert _analysis(default_image).azimuth_error == pytest.approx(0.0, abs=0.02)

    def test_range_position_error(self, default_image):
        assert _analysis(default_image).range_error == pytest.approx(0.0, abs=0.05)

    def test_range_resolution(self, default_image):
        # R-FOC-42: no range phase ramp, so the FFT-interpolated chip keeps the range IRW
        assert _analysis(default_image).irw_range == pytest.approx(1.328, rel=0.03)

    def test_range_pslr(self, default_image):
        assert _analysis(default_image).pslr_range == pytest.approx(-13.26, abs=0.4)

    def test_azimuth_resolution_matches_the_hyperbolic_correlation(
        self, default_image, reference_image
    ):
        # R-FOC-39: zero-Doppler grid, exposure T_a and the Azimuth matched filter window
        reference = _analysis(reference_image)
        assert _analysis(default_image).irw_azimuth == pytest.approx(
            reference.irw_azimuth, rel=0.03
        )

    def test_azimuth_pslr_matches_the_hyperbolic_correlation(self, default_image, reference_image):
        reference = _analysis(reference_image)
        assert _analysis(default_image).pslr_azimuth == pytest.approx(
            reference.pslr_azimuth, abs=0.5
        )

    def test_azimuth_snr_loss_of_the_rectangular_window(self, default_compressed, default_image):
        added = default_image.azimuth_snr_loss - (default_compressed.azimuth_snr_loss or 0.0)
        assert added == pytest.approx(-1.7766, abs=0.01)


@pytest.mark.slow
class TestRegion:
    def test_the_tiny_scene_is_small(self, tiny_compressed):
        assert tiny_compressed.data.shape[0] <= TINY_MAX_PULSES
        assert tiny_compressed.data.shape[1] <= TINY_MAX_SAMPLES

    def test_full_equals_targets_inside_each_patch(self, tiny_compressed):
        full = _tiny_bp(tiny_compressed, region="full")
        patches = _tiny_bp(tiny_compressed, region="targets")
        inside = _patch(tiny_compressed, 128)
        peak = float(np.abs(full.data).max())
        diff = np.abs(full.data[inside] - patches.data[inside]).max()
        assert diff <= 1e-5 * peak

    def test_targets_image_is_zero_outside_the_patches(self, tiny_compressed):
        out = _tiny_bp(tiny_compressed, region="targets")
        outside = np.ones(out.data.shape, dtype=bool)
        outside[_patch(tiny_compressed, 128)] = False
        assert np.all(out.data[outside] == 0)

    def test_patch_size_sets_the_computed_rectangle(self, tiny_compressed):
        out = _tiny_bp(tiny_compressed, region="targets", patch_size=64)
        rows, cols = _patch(tiny_compressed, 64)
        row, col = _cell(tiny_compressed)
        assert (rows.start, rows.stop) == (max(row - 32, 0), min(row + 32, out.data.shape[0]))
        assert (cols.start, cols.stop) == (max(col - 32, 0), min(col + 32, out.data.shape[1]))
        nonzero = out.data != 0
        outside = np.ones(out.data.shape, dtype=bool)
        outside[rows, cols] = False
        assert not nonzero[outside].any()
        assert nonzero[rows, cols].mean() > 0.99

    @pytest.mark.parametrize("region", ["targets", "full"])
    def test_axes_are_those_of_the_input(self, tiny_compressed, region):
        out = _tiny_bp(tiny_compressed, region=region)
        assert out.azimuth == tiny_compressed.azimuth
        assert out.range == tiny_compressed.range


@pytest.fixture(scope="module")
def overlapping_compressed():
    """Broadside default scene with two targets 36.7 m apart along track and 116.6 m across
    track (about 88 cells in each direction), after the Range correlation."""
    targets = (PointTarget(0.0, 0.0), PointTarget(36.7, 116.6))
    raw = raw_data_source(**{**SCENE, "platform": BROADSIDE}, targets=targets)
    return targets, range_correlation(raw, CHIRP, window="rectangular")


@pytest.mark.slow
class TestPixelsSummed:
    def test_one_patch(self, default_compressed, default_image):
        row, col = _cell(default_compressed)
        rows, cols = default_compressed.data.shape
        assert 64 <= row <= rows - 64 and 64 <= col <= cols - 64  # the patch is not clipped
        assert default_image.pixels_summed == 16384  # S6.1: 128 columns x two 64-row tiles

    def test_full_image(self, tiny_compressed):
        out = _tiny_bp(tiny_compressed, region="full")
        rows, cols = tiny_compressed.data.shape
        assert out.pixels_summed == rows * cols  # S6.2

    def test_overlapping_patches(self, overlapping_compressed):
        targets, compressed = overlapping_compressed
        scene_ground = ground_range(BROADSIDE.altitude, BROADSIDE.look_angle)
        scene_closest = closest_approach_range(BROADSIDE.altitude, BROADSIDE.look_angle)
        cells = [
            target_cell(
                t,
                compressed,
                scene_ground,
                BROADSIDE.altitude,
                BROADSIDE.velocity,
                BROADSIDE.squint,
                scene_closest,
            )[2:]
            for t in targets
        ]
        rows, cols = zip(*cells, strict=True)
        assert 0 < max(rows) - min(rows) < 128  # the patches overlap, diagonally
        assert 0 < max(cols) - min(cols) < 128
        assert min(rows) - 64 >= 0 and max(rows) + 64 <= compressed.data.shape[0]  # unclipped
        assert min(cols) - 64 >= 0 and max(cols) + 64 <= compressed.data.shape[1]
        col_span = max(cols) + 64 - (min(cols) - 64)
        assert col_span <= 256  # one column group
        out = backprojection(
            compressed, BROADSIDE, ANTENNA, targets, window="rectangular", region="targets"
        )
        row_span = max(rows) + 64 - (min(rows) - 64)
        assert out.pixels_summed == row_span * col_span  # S6.3

    def test_other_blocks_report_none(self, default_compressed, default_image):
        assert default_compressed.pixels_summed is None  # S6.4: the Range correlation
        assert default_image.pixels_summed is not None  # the Back-projection does


@pytest.mark.slow
class TestSquint:
    def test_a_squinted_scene_focuses_where_the_target_is(self):
        # R-FOC-43: the azimuth axis starts eq. (4) rows after the input's
        squinted = replace(PLATFORM, squint=math.radians(10))
        raw = raw_data_source(**{**SCENE, "platform": squinted}, targets=CENTRE)
        compressed = range_correlation(raw, CHIRP, window="rectangular")
        image = backprojection(
            compressed, squinted, ANTENNA, CENTRE, window="rectangular", region="targets"
        )
        quality = _analysis(image, squinted)
        assert quality.error is None
        assert quality.azimuth_error == pytest.approx(0.0, abs=0.05)
        assert quality.range_error == pytest.approx(0.0, abs=0.05)


class TestValidation:
    def test_range_must_be_time(self):
        with pytest.raises(ValueError):
            backprojection(_small("frequency"), PLATFORM, ANTENNA, CENTRE)

    def test_azimuth_must_be_time(self):
        with pytest.raises(ValueError):
            backprojection(_small(azimuth_domain="frequency"), PLATFORM, ANTENNA, CENTRE)

    def test_squint_corrected_data_are_refused(self):
        data = replace(_small(), squint_corrected=True)
        with pytest.raises(ValueError) as error:
            backprojection(data, PLATFORM, ANTENNA, CENTRE)
        assert "backprojection" in str(error.value)
        assert "squint-corrected" in str(error.value)

    def test_unknown_region(self):
        with pytest.raises(ValueError, match="region"):
            backprojection(_small(), PLATFORM, ANTENNA, CENTRE, region="nope")

    def test_patch_size_below_16(self):
        with pytest.raises(ValueError, match="patch_size"):
            backprojection(_small(), PLATFORM, ANTENNA, CENTRE, patch_size=15)

    def test_odd_interpolation_taps(self):
        with pytest.raises(ValueError, match="interpolation_taps"):
            backprojection(_small(), PLATFORM, ANTENNA, CENTRE, interpolation_taps=7)


class TestBlock:
    def test_metadata(self):
        meta = get_block("backprojection")
        assert meta.title == "Back-projection"
        assert meta.category == "azimuth"
        assert meta.chunk == "matrix"
        assert meta.accepts == Domains("time", "time")
        assert meta.produces == Domains(None, None)
        assert meta.scenario == (
            "platform",
            "antenna",
            "targets",
            "trajectory",
            "chirp",
            "sample_limit",
        )
