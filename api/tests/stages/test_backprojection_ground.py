"""Tests of Back-projection on the ground grid and of the analysis of its images (S1 to S6).

Equation numbers refer to docs/theory/curved-trajectories.md; the stories and their cases are in
docs/changes/curved-trajectories-b/plan.md. Scenes CD ("circular drone"), HD ("helical drone") and
BROADSIDE are in tests/scenes.py. Every test that builds the raw data of CD or of the straight
aircraft takes seconds, hence ``slow``.
"""

import math
import re

import numpy as np
import pytest

from sar_sim.core.blocks import STRAIGHT_TRACK_WARNING, get_block, track_warning
from sar_sim.core.scenario import PointTarget
from sar_sim.schemas.raw_data import RawDataParams, scenario_groups
from sar_sim.stages.backprojection import backprojection, ground_work
from sar_sim.stages.point_target_analysis_2d import point_target_analysis_2d
from sar_sim.stages.range_correlation import range_correlation
from sar_sim.stages.raw_data import raw_data_grid, raw_data_source
from scenes import ANTENNA, BROADSIDE, CD, CHIRP, HD

CENTRE = PointTarget(0.0, 0.0)
OFF_CENTRE = PointTarget(15.0, 0.0)  # S3.8: 15 m along x
RAISED = PointTarget(0.0, 0.0, height=1.0)  # S4: 1 m above the ground plane
TEN_DEGREES = {"subaperture_center": math.pi / 2, "subaperture_span": math.radians(10.0)}
STRAIGHT = {"platform": BROADSIDE, "antenna": ANTENNA, "chirp": CHIRP}

# Expected cuts of eq. (22) of the 10 degree sub-aperture (S3.4, S3.5): cross-range and ground range
TEN_DEGREE_IRW = (95.32e-3, 1.5065)  # m, (cross-range, ground range)
PATCH_PIXELS_16 = 16 * 16  # pixels of the smallest patch, to read the pulses off ``ground_work``


def _groups(scene, targets):
    """Keyword arguments of the raw data stages and engine map of the blocks for ``scene``."""
    return scenario_groups(RawDataParams(**scene, targets=list(targets)))


def _compressed(groups):
    """Raw data of the scenario after the Range correlation (rectangular window)."""
    raw = raw_data_source(**groups)
    return range_correlation(raw, groups["chirp"], window="rectangular")


def _ground(compressed, groups, **kwargs):
    """Back-projection on the ground grid with a rectangular window (the J0 tests' setting)."""
    return backprojection(
        compressed,
        groups["platform"],
        groups["antenna"],
        groups["targets"],
        window="rectangular",
        trajectory=groups["trajectory"],
        chirp=groups["chirp"],
        grid="ground",
        **kwargs,
    )


def _analysis(image, groups, **kwargs):
    """Point-target analysis of ``image`` for the targets of ``groups``."""
    return point_target_analysis_2d(
        image,
        groups["platform"],
        groups["antenna"],
        groups["chirp"],
        groups["targets"],
        groups["trajectory"],
        **kwargs,
    )


def _work(groups, rows, **kwargs):
    """``ground_work`` of the first target of ``groups`` on a 16-pixel patch."""
    return ground_work(
        rows,
        groups["platform"],
        groups["antenna"],
        groups["chirp"],
        groups["targets"][:1],
        groups["trajectory"],
        region="targets",
        patch_size=16,
        focus_height=0.0,
        pixel_spacing=None,
        **{"subaperture_center": None, "subaperture_span": None, **kwargs},
    )


@pytest.fixture(scope="module")
def cd_centre():
    """CD with the centre target: its groups and its range-compressed raw data."""
    groups = _groups(CD, [CENTRE])
    return groups, _compressed(groups)


@pytest.fixture(scope="module")
def cd_pair():
    """CD with the centre target and one 15 m along x: groups and range-compressed raw data."""
    groups = _groups(CD, [CENTRE, OFF_CENTRE])
    return groups, _compressed(groups)


@pytest.fixture(scope="module")
def cd_raised():
    """CD with the centre target raised to z = 1 m: groups and range-compressed raw data."""
    groups = _groups(CD, [RAISED])
    return groups, _compressed(groups)


@pytest.fixture(scope="module")
def straight():
    """BROADSIDE with the centre target: groups and range-compressed raw data."""
    groups = _groups(STRAIGHT, [CENTRE])
    return groups, _compressed(groups)


def _spectral_centroids(chip):
    """Centroid, in FFT bins, of |FFT|^2 of a square chip along each axis (S3.7)."""
    power = np.abs(np.fft.fft2(chip)) ** 2
    bins = np.fft.fftfreq(chip.shape[0]) * chip.shape[0]
    return (
        float(bins @ power.sum(axis=1) / power.sum()),
        float(bins @ power.sum(axis=0) / power.sum()),
    )


@pytest.mark.slow
def test_straight_ground_matches_zero_doppler(straight):
    """S1.1 to S1.6; R-FOC-57, R-FOC-58, R-FOC-60, R-FOC-61, R-FOC-62, R-PTA-53, R-PTA-54, R-PTA-56.

    On the straight track the ground image of the centre target measures like the zero-Doppler one:
    v = x and the ground range is the slant range over cos(psi) to first order (eq. (17)).
    """
    groups, compressed = straight
    platform, antenna = groups["platform"], groups["antenna"]
    zero_doppler = backprojection(
        compressed,
        platform,
        antenna,
        groups["targets"],
        window="rectangular",
        region="targets",
    )
    reference = _analysis(zero_doppler, groups).targets[0]
    image = _ground(compressed, groups, region="targets")
    measured = _analysis(image, groups, chip_size=64).targets[0]  # 64 x 0.125 m holds the sidelobes
    assert measured.error is None
    cos_psi = math.sin(BROADSIDE.look_angle)  # S1.1: cos(depression) = sin(look angle)
    assert measured.irw_range * cos_psi == pytest.approx(reference.irw_range, rel=2e-2)  # S1.1
    assert measured.irw_azimuth == pytest.approx(reference.irw_azimuth, rel=2e-2)  # S1.2
    assert measured.pslr_azimuth == pytest.approx(reference.pslr_azimuth, abs=0.3)  # S1.3
    assert measured.pslr_range == pytest.approx(reference.pslr_range, abs=0.3)  # S1.3
    assert abs(measured.range_error) <= 0.1 * measured.irw_range  # S1.4: u
    assert abs(measured.azimuth_error) <= 0.1 * measured.irw_azimuth  # S1.4: v
    # S1.5: ground axes, phi_c = -pi/2, origin (0, G) with G = H tan(70.5 deg) = 28 239.13 m
    grid = image.ground_grid
    assert image.range.domain == "ground"
    assert image.azimuth.domain == "ground"
    assert grid.angle == pytest.approx(-math.pi / 2, rel=1e-9)
    centre_range = BROADSIDE.altitude * math.tan(BROADSIDE.look_angle)
    assert centre_range == pytest.approx(28239.13, rel=1e-6)
    assert grid.origin[0] == pytest.approx(0.0, abs=1e-9)
    assert grid.origin[1] == pytest.approx(centre_range, rel=1e-9)
    # S1.6: a quarter of min(1.5902 m, 0.5 m) = 0.125 m
    assert 1 / image.range.rate == pytest.approx(0.125, rel=1e-9)
    assert 1 / image.azimuth.rate == pytest.approx(0.125, rel=1e-9)


@pytest.mark.slow
def test_full_circle_j0(cd_centre):
    """S2.1 to S2.7; R-FOC-57, R-FOC-59, R-FOC-63, R-FOC-64, R-PTA-53, R-PTA-55 (eq. (13), (22)).

    A full circle gives the J0 response in both cuts: IRW 2 * 1.126364 / k_c = 6.7282 mm and PSLR
    -7.90 dB. A 64 x 64 patch of 2.35 mm pixels (0.15 m) holds the lobe (7.3 mm).
    """
    groups, compressed = cd_centre
    image = _ground(compressed, groups, region="targets", patch_size=64)
    grid = image.ground_grid
    assert grid.angle == pytest.approx(math.pi, rel=1e-12)  # S2.1
    assert grid.span == pytest.approx(2 * math.pi, rel=1e-12)  # S2.1
    assert 1 / image.range.rate == pytest.approx(2.34574e-3, rel=1e-5)  # S2.2
    assert 1 / image.azimuth.rate == pytest.approx(2.34574e-3, rel=1e-5)  # S2.2
    target = _analysis(image, groups).targets[0]
    assert target.error is None
    assert target.irw_azimuth == pytest.approx(6.7282e-3, rel=5e-2)  # S2.3
    assert target.irw_range == pytest.approx(6.7282e-3, rel=5e-2)  # S2.3
    assert target.pslr_azimuth == pytest.approx(-7.90, abs=0.5)  # S2.4
    assert target.pslr_range == pytest.approx(-7.90, abs=0.5)  # S2.4
    assert target.expected_irw_azimuth == pytest.approx(6.7282e-3, rel=1e-3)  # S2.5
    assert target.expected_irw_range == pytest.approx(6.7282e-3, rel=1e-3)  # S2.5
    assert target.expected_pslr_azimuth == pytest.approx(-7.900, abs=0.05)  # S2.5
    assert target.expected_pslr_range == pytest.approx(-7.900, abs=0.05)  # S2.5
    assert grid.mean_wavenumber == pytest.approx((0.0, 0.0), abs=1e-2)  # S2.6
    assert abs(target.azimuth_error) <= 0.1 * target.irw_azimuth  # S2.7
    assert abs(target.range_error) <= 0.1 * target.irw_range  # S2.7


@pytest.mark.slow
def test_ten_degree_subaperture(cd_pair):
    """S3.1 to S3.9; R-FOC-59, 60, 63, 64, R-PTA-53, 55 (eq. (12), (21), (22)).

    The 10 degree sub-aperture centred at phi_c = pi/2 (platform on +y of the scene centre) gives a
    sinc-like cross-range cut, the ground-range cut of eq. (22), and a chip at baseband. The
    patches are 320 pixels (8.6 m) and the chip 256 pixels (6.9 m) to hold the 1.5 m ground lobe.
    """
    groups, compressed = cd_pair
    pulses = _work(groups, compressed.data.shape[0], **TEN_DEGREES) / PATCH_PIXELS_16
    assert pulses in (1396, 1397)  # S3.1: floor or ceil of 10/360 * 50 266
    image = _ground(compressed, groups, region="targets", patch_size=320, **TEN_DEGREES)
    grid = image.ground_grid
    assert 1 / image.range.rate == pytest.approx(26.9144e-3, rel=1e-5)  # S3.2
    k = np.asarray(grid.mean_wavenumber)  # S3.3: (x, y) of eq. (21), along g(pi/2) = (0, 1)
    assert np.linalg.norm(k) == pytest.approx(334.394, rel=1e-4)
    assert k / np.linalg.norm(k) == pytest.approx((0.0, 1.0), abs=1e-3)
    report = _analysis(image, groups, chip_size=256, upsample_factor=8)
    target = report.targets[0]
    assert target.error is None
    cross, ground = TEN_DEGREE_IRW
    assert target.irw_azimuth == pytest.approx(cross, rel=5e-2)  # S3.4
    assert target.pslr_azimuth == pytest.approx(-13.24, abs=0.5)  # S3.4
    assert target.irw_range == pytest.approx(ground, rel=5e-2)  # S3.5
    assert target.pslr_range == pytest.approx(-17.47, abs=1.0)  # S3.5
    assert target.expected_irw_azimuth == pytest.approx(cross, rel=2e-3)  # S3.6
    assert target.expected_pslr_azimuth == pytest.approx(-13.24, abs=0.05)  # S3.6
    assert target.expected_irw_range == pytest.approx(ground, rel=2e-3)  # S3.6
    assert target.expected_pslr_range == pytest.approx(-17.47, abs=0.05)  # S3.6
    # S3.7: the carrier is removed, so the spectrum of the chip is centred (upsample_factor 1)
    chip = _analysis(image, groups, chip_size=64, upsample_factor=1).targets[0].chip
    assert all(abs(c) < 2 for c in _spectral_centroids(chip))
    # S3.8: the target 15 m along x of the same run is focused too
    off_centre = report.targets[1]
    assert off_centre.error is None
    assert abs(off_centre.azimuth_error) <= 0.1 * cross
    assert abs(off_centre.range_error) <= 0.1 * ground
    # S3.9: no straight-track warning on the ground grid
    assert track_warning(get_block("backprojection"), True, {"grid": "ground"}) is None
    assert track_warning(get_block("backprojection"), True, {}) == STRAIGHT_TRACK_WARNING


@pytest.mark.slow
def test_layover_toward_platform(cd_raised):
    """S4.1 to S4.3; R-FOC-65, R-PTA-54 (eq. (17)): z = 1 m lays over by z tan(psi) = 2/3 m.

    The raised target focuses 0.66667 m toward the platform (-u) with the image at z_f = 0 and at
    its position with z_f = 1 m. The tolerances are 0.1 of the 1.5065 m and 95.32 mm cuts.
    """
    groups, compressed = cd_raised
    flat = _ground(
        compressed, groups, region="targets", patch_size=256, focus_height=0.0, **TEN_DEGREES
    )
    layover = _analysis(flat, groups, chip_size=128, upsample_factor=8).targets[0]
    assert layover.error is None
    assert layover.range_error == pytest.approx(-0.66667, abs=0.15)  # S4.1
    assert layover.azimuth_error == pytest.approx(0.0, abs=0.01)  # S4.2
    raised = _ground(
        compressed, groups, region="targets", patch_size=256, focus_height=1.0, **TEN_DEGREES
    )
    placed = _analysis(raised, groups, chip_size=128, upsample_factor=8).targets[0]
    assert placed.error is None
    assert abs(placed.range_error) <= 0.1 * TEN_DEGREE_IRW[1]  # S4.3
    assert abs(placed.azimuth_error) <= 0.1 * TEN_DEGREE_IRW[0]  # S4.3


@pytest.mark.slow
def test_helix_subaperture():
    """S5.1, S5.2; R-FOC-45, R-FOC-59: HD defaults to the three turns; one middle turn keeps 2 pi.

    The default centre and span are the middle and the whole of the 6 pi arc; a window of 2 pi
    around 3 pi keeps floor(2 pi / 0.05 * 400) = 50 265 pulses of the 150 797 (or one more).
    """
    groups = _groups(HD, [CENTRE])
    rows = raw_data_grid(**groups).num_pulses
    kept = _work(groups, rows, subaperture_center=3 * math.pi, subaperture_span=2 * math.pi)
    assert kept in (50265 * PATCH_PIXELS_16, 50266 * PATCH_PIXELS_16)  # S5.2
    # S5.1 reads the grid of a run on the first 2000 pulses of the helix
    raw = raw_data_source(**groups, output_rows=(0, 2000), sample_limit=2**27)
    compressed = range_correlation(raw, groups["chirp"], window="rectangular")
    grid = _ground(compressed, groups, region="targets", patch_size=16).ground_grid
    assert grid.angle == pytest.approx(3 * math.pi, rel=1e-12)  # S5.1
    assert grid.span == pytest.approx(6 * math.pi, rel=1e-12)  # S5.1


@pytest.mark.slow
def test_straight_ignores_subaperture(straight):
    """S5.6; R-FOC-60: on the straight track ``subaperture_center`` is ignored (same image)."""
    groups, compressed = straight
    unset = _ground(compressed, groups, region="targets", patch_size=16)
    given = _ground(compressed, groups, region="targets", patch_size=16, subaperture_center=1.0)
    np.testing.assert_array_equal(given.data, unset.data)
    assert given.ground_grid == unset.ground_grid


@pytest.mark.slow
def test_full_region_extent(cd_centre):
    """S6.1; R-FOC-67 (eq. (19)): region full is the 2 rho_fp square, ceil(2 * 44.8918 / 1) = 90."""
    groups, compressed = cd_centre
    image = _ground(compressed, groups, region="full", pixel_spacing=1.0, **TEN_DEGREES)
    assert image.data.shape == (90, 90)


@pytest.mark.slow
def test_full_region_over_cap(cd_centre):
    """S6.4; R-FOC-68: a full image at 2.34574 mm holds (89.78 m / 2.35 mm)^2 = 1.46e9 pixels.

    The error names the pixel count and a pixel spacing at which the image fits the cap.
    """
    groups, compressed = cd_centre
    limit = 2**28
    with pytest.raises(ValueError) as caught:
        _ground(compressed, groups, region="full", sample_limit=limit)
    message = str(caught.value)
    count = re.search(r"(\d+) x (\d+) pixels", message)
    assert count is not None, message
    assert int(count[1]) * int(count[2]) == pytest.approx(1.465e9, rel=1e-2)
    fit = re.search(r"pixel spacing of ([0-9.]+(?:e[+-]?\d+)?) m", message)
    assert fit is not None, message
    side = math.ceil(2 * 44.8918 / float(fit[1]))
    assert side * side <= limit * (1 + 1e-3)
