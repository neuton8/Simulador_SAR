"""Point-target analysis block: quality of every focused point target of the scenario."""

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block
from sar_sim.core.quantity import field_param
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import Antenna, Chirp, Platform, PointTarget, Trajectory
from sar_sim.primitives.echo.antenna import azimuth_beam
from sar_sim.primitives.echo.array import array_main_lobe
from sar_sim.primitives.echo.sampling import sample_index, sample_times
from sar_sim.primitives.geometry.acquisition import (
    closest_approach_range,
    ground_range,
    slant_range_of_delay,
    two_way_delay,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import (
    azimuth_resolution,
    doppler_centroid,
)
from sar_sim.primitives.geometry.beam import equivalent_length
from sar_sim.primitives.geometry.swath import slant_range_resolution
from sar_sim.primitives.geometry.targets import (
    along_track_position,
    target_closest_range,
    target_position,
    zero_doppler_time,
)
from sar_sim.primitives.geometry.trajectory import (
    arc_pulse_count,
    helix_climb_rate,
    platform_track,
    track_angle,
)
from sar_sim.primitives.processing.ground_backprojection import cut_directions, subaperture_mask
from sar_sim.primitives.processing.squint import squint_corrected_position
from sar_sim.primitives.quality.chip import (
    azimuth_demodulation,
    interpolated_chip_2d,
    peak_index,
)
from sar_sim.primitives.quality.ground_response import (
    arc_cross_range_resolution,
    arc_ground_range_resolution,
    expected_cut,
)
from sar_sim.primitives.quality.metrics import (
    impulse_response_width,
    integrated_sidelobe_ratio,
    peak_sidelobe_ratio,
)
from sar_sim.primitives.quality.metrics_2d import integrated_sidelobe_ratio_2d
from sar_sim.primitives.quality.peak import (
    peak_magnitude,
    peak_phase,
    peak_position_2d,
    peak_profile,
)
from sar_sim.primitives.quality.snr import measured_image_snr, noise_floor
from sar_sim.primitives.signal.parameters import bandwidth, resolution_3db
from sar_sim.primitives.signal.window import evaluate_window

CURVED_TRACK_ERROR = "A curved trajectory needs Back-projection with grid = ground."
SEARCH_RADIUS = 32  # samples searched on each side of the expected position, per axis
NOISE_BOX = 64  # half side (samples per axis) of the box around a peak that holds the noise floor
NOISE_CROSS = 16  # half width of the bands left out through every target's row and column


@dataclass(frozen=True, eq=False)
class TargetQuality:
    """Quality of one focused point target; measured fields are None when not measurable."""

    index: int  # position in the scenario target list (0-based)
    expected_along_track: (
        float  # x where the target should focus (m): x, or x_w on squint-corrected data
    )
    expected_range: float  # R_0, or R_w on squint-corrected data (m)
    error: str | None = None  # why the target could not be analysed
    expected_irw_azimuth: float | None = None  # m, ground images only
    expected_irw_range: float | None = None  # m
    expected_pslr_azimuth: float | None = None  # dB, curved ground images only
    expected_pslr_range: float | None = None  # dB
    peak_along_track: float | None = None  # m
    peak_range: float | None = None  # m
    azimuth_error: float | None = None  # peak minus expected (m)
    range_error: float | None = None  # m
    peak_magnitude: float | None = None
    peak_phase: float | None = None  # rad
    irw_azimuth: float | None = None  # m
    irw_range: float | None = None  # m
    pslr_azimuth: float | None = None  # dB
    pslr_range: float | None = None  # dB
    islr_azimuth: float | None = None  # dB
    islr_range: float | None = None  # dB
    islr_2d: float | None = None  # dB
    measured_snr: float | None = None  # dB, with receiver noise only
    chip_along_track: np.ndarray | None = field(default=None, repr=False)  # (M U,) m
    chip_range: np.ndarray | None = field(default=None, repr=False)  # (M U,) m
    chip: np.ndarray | None = field(default=None, repr=False)  # (M U, M U) complex
    cut_azimuth: np.ndarray | None = field(default=None, repr=False)  # (M U,) complex
    cut_range: np.ndarray | None = field(default=None, repr=False)  # (M U,) complex

    @property
    def nbytes(self) -> int:
        """Bytes of the arrays (the cache size)."""
        arrays = (
            self.chip_along_track,
            self.chip_range,
            self.chip,
            self.cut_azimuth,
            self.cut_range,
        )
        return sum(int(a.nbytes) for a in arrays if a is not None)


@dataclass(frozen=True, eq=False)
class PointTargetReport:
    """Output of the analysis block: the unweighted resolutions and one entry per target."""

    range_resolution: float  # rho_r (m)
    azimuth_resolution: float  # rho_a (m)
    targets: tuple[TargetQuality, ...]
    range_snr_loss: float | None = None  # dB, from the data
    azimuth_snr_loss: float | None = None  # dB, from the data
    grid: str = "time"  # "ground" when the data have ground axes (u, v in m)

    @property
    def nbytes(self) -> int:
        """Bytes of the arrays of every target."""
        return sum(t.nbytes for t in self.targets)


def _metric(fn: Callable[..., float], *args: Any) -> float | None:
    """Value of a quality metric, or None when it cannot be measured inside the chip."""
    try:
        return fn(*args)
    except ValueError:
        return None


def target_cell(
    target: PointTarget,
    data: ProcessingData,
    scene_ground_range: float,
    altitude: float,
    velocity: float,
    squint: float,
    scene_closest_range: float,
) -> tuple[float, float, int, int]:
    """Expected focus (x, R) of a target and its nearest image cell (row, column); helper."""
    x, y = (
        float(v)
        for v in target_position(target.along_track, target.cross_track, scene_ground_range)[:2]
    )
    r0 = target_closest_range(altitude, y)
    if data.squint_corrected:
        # The target focuses at its beam-centre crossing (squint_correction block upstream).
        x, r0 = squint_corrected_position(x, r0, scene_closest_range, squint)
    eta = zero_doppler_time(x, velocity)
    row = round(float(sample_index(eta, data.azimuth.first_index, data.azimuth.rate)))
    col = round(float(sample_index(two_way_delay(r0), data.range.first_index, data.range.rate)))
    return x, r0, row, col


def ground_cell(target: PointTarget, data: ProcessingData) -> tuple[float, float, int, int]:
    """Expected (v, u) of a target on a ground image and its nearest cell (row, column); helper.

    The target sits at its true (x, y) (z ignored): u = -g . (q - q_0), v = c . (q - q_0) of
    docs/theory/curved-trajectories.md eq. (18), and the cell is the nearest pixel (R-PTA-53).
    """
    grid = data.ground_grid
    g, c = cut_directions(grid.angle)
    q = target_position(target.along_track, target.cross_track, grid.origin[1])[:2]
    d = np.asarray(q, dtype=float) - np.asarray(grid.origin[:2])
    u, v = float(-g @ d), float(c @ d)
    row = round(float(sample_index(v, data.azimuth.first_index, data.azimuth.rate)))
    col = round(float(sample_index(u, data.range.first_index, data.range.rate)))
    return v, u, row, col


def _local_noise_floor(
    image: np.ndarray, peak: tuple[int, int], others: Sequence[tuple[int, int]]
) -> float | None:
    """Noise floor around a peak, without the bands through it and through the other targets."""
    rows, cols = image.shape
    r, c = peak
    r0, r1 = max(r - NOISE_BOX, 0), min(r + NOISE_BOX + 1, rows)
    c0, c1 = max(c - NOISE_BOX, 0), min(c + NOISE_BOX + 1, cols)
    keep = np.ones((r1 - r0, c1 - c0), dtype=bool)
    for rr, cc in (peak, *others):
        keep[max(rr - NOISE_CROSS - r0, 0) : max(rr + NOISE_CROSS + 1 - r0, 0), :] = False
        keep[:, max(cc - NOISE_CROSS - c0, 0) : max(cc + NOISE_CROSS + 1 - c0, 0)] = False
    if not keep.any():
        return None
    return noise_floor(image[r0:r1, c0:c1][keep])


def _analyse_target(
    index: int,
    cell: tuple[float, float, int, int],
    others: Sequence[tuple[int, int]],
    data: ProcessingData,
    velocity: float,
    centroid: float,
    chip_size: int,
    upsample_factor: int,
    main_lobe_factor: float,
    ground: bool = False,
) -> TargetQuality:
    """Locate one target in the image and measure it.

    With ``ground`` the data are at baseband on axes in metres (u, v): no Doppler demodulation
    and no conversion of the chip axes (R-PTA-53).
    """
    x, r0, row, col = cell
    rows, cols = data.data.shape
    r_lo, r_hi = max(row - SEARCH_RADIUS, 0), min(row + SEARCH_RADIUS + 1, rows)
    c_lo, c_hi = max(col - SEARCH_RADIUS, 0), min(col + SEARCH_RADIUS + 1, cols)
    if r_lo >= r_hi or c_lo >= c_hi:
        return TargetQuality(index, x, r0, error="The expected position lies outside the image.")
    i, j = peak_index(data.data[r_lo:r_hi, c_lo:c_hi])
    peak_row, peak_col = r_lo + i, c_lo + j
    a0, b0 = peak_row - chip_size // 2, peak_col - chip_size // 2
    if a0 < 0 or b0 < 0 or a0 + chip_size > rows or b0 + chip_size > cols:
        return TargetQuality(
            index,
            x,
            r0,
            error=f"The {chip_size}-sample chip around the peak does not fit in the image.",
        )
    eta_sub = sample_times(
        np.arange(a0, a0 + chip_size), data.azimuth.first_index, data.azimuth.rate
    )
    tau_sub = sample_times(np.arange(b0, b0 + chip_size), data.range.first_index, data.range.rate)
    window = data.data[a0 : a0 + chip_size, b0 : b0 + chip_size]
    if ground:
        sub, rows_axis, cols_axis = window, eta_sub, tau_sub  # sample_times gives v and u in m
    else:
        sub = azimuth_demodulation(window, eta_sub, centroid)
        rows_axis = along_track_position(eta_sub, velocity)
        cols_axis = slant_range_of_delay(tau_sub)
    axis_az, axis_rg, chip = interpolated_chip_2d(
        rows_axis,
        cols_axis,
        sub,
        (chip_size // 2, chip_size // 2),
        chip_size,
        upsample_factor,
    )
    x_peak, r_peak = peak_position_2d(axis_az, axis_rg, chip)
    cut_az = peak_profile(chip, 0)
    cut_rg = peak_profile(chip, 1)
    irw_az = _metric(impulse_response_width, axis_az, cut_az)
    irw_rg = _metric(impulse_response_width, axis_rg, cut_rg)
    magnitude = peak_magnitude(chip)
    measured = None
    if data.thermal_noise:
        floor = _local_noise_floor(data.data, (int(peak_row), int(peak_col)), others)
        if floor is not None:
            measured = _metric(measured_image_snr, magnitude**2, floor)
    return TargetQuality(
        index,
        x,
        r0,
        error=None,
        peak_along_track=x_peak,
        peak_range=r_peak,
        azimuth_error=x_peak - x,
        range_error=r_peak - r0,
        peak_magnitude=magnitude,
        peak_phase=peak_phase(chip),
        irw_azimuth=irw_az,
        irw_range=irw_rg,
        pslr_azimuth=_metric(peak_sidelobe_ratio, cut_az),
        pslr_range=_metric(peak_sidelobe_ratio, cut_rg),
        islr_azimuth=(
            None
            if irw_az is None
            else _metric(integrated_sidelobe_ratio, axis_az, cut_az, irw_az, main_lobe_factor)
        ),
        islr_range=(
            None
            if irw_rg is None
            else _metric(integrated_sidelobe_ratio, axis_rg, cut_rg, irw_rg, main_lobe_factor)
        ),
        islr_2d=(
            None
            if irw_az is None or irw_rg is None
            else _metric(
                integrated_sidelobe_ratio_2d,
                axis_az,
                axis_rg,
                chip,
                irw_az,
                irw_rg,
                main_lobe_factor,
            )
        ),
        measured_snr=measured,
        chip_along_track=axis_az,
        chip_range=axis_rg,
        chip=chip,
        cut_azimuth=cut_az,
        cut_range=cut_rg,
    )


def _arc_pulses(
    data: ProcessingData, platform: Platform, trajectory: Trajectory
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Positions (N, 3), track angles (N,) and window weights (N,) of the sub-aperture pulses.

    Rebuilds the pulses of the whole arc (pulse n at n / PRF) and keeps those the Back-projection
    summed, with its window weights (R-PTA-55); helper.
    """
    grid = data.ground_grid
    count = arc_pulse_count(trajectory.arc_span, platform.velocity, trajectory.radius, platform.prf)
    eta = np.arange(count) / platform.prf
    # The positions of stages/backprojection.py's pulse_positions, from the same primitives (that
    # module imports this one, so it cannot be imported here).
    climb = (
        0.0
        if trajectory.pitch is None
        else helix_climb_rate(trajectory.pitch, platform.velocity, trajectory.radius)
    )
    positions = platform_track(
        eta,
        trajectory.start_angle,
        platform.velocity,
        trajectory.radius,
        platform.altitude,
        climb,
        trajectory.radius,
    )
    angles = track_angle(eta, trajectory.start_angle, platform.velocity, trajectory.radius)
    selected = np.flatnonzero(subaperture_mask(angles, grid.angle, grid.span))
    name, beta, nbar, level = grid.window
    weights = evaluate_window(
        name,
        angles[selected] - grid.angle,
        grid.span,
        kaiser_beta=beta,
        taylor_nbar=nbar,
        taylor_sidelobe_level=level,
    )
    return positions[selected], angles[selected], weights


def _expected_curved(
    quality: TargetQuality,
    target: PointTarget,
    data: ProcessingData,
    arc: tuple[np.ndarray, np.ndarray, np.ndarray],
    lam: float,
    bw: float,
) -> TargetQuality:
    """Add the IRW and PSLR of eq. (22) on the chip's axes to a measured target (R-PTA-55)."""
    if quality.chip is None:
        return quality
    grid = data.ground_grid
    positions, angles, weights = arc
    ground_dirs = np.column_stack([np.cos(angles), np.sin(angles)])
    q = target_position(target.along_track, target.cross_track, grid.origin[1], target.height)
    horizontal = np.hypot(positions[:, 0] - q[0], positions[:, 1] - q[1])
    depressions = np.arctan2(positions[:, 2] - q[2], horizontal)
    g, c = cut_directions(grid.angle)
    mean_k = np.asarray(grid.mean_wavenumber)
    cuts = []
    for axis, centre, direction in (
        (quality.chip_along_track, quality.expected_along_track, c),
        (quality.chip_range, quality.expected_range, -g),
    ):
        s = axis - centre
        cut = expected_cut(s, direction, ground_dirs, depressions, weights, mean_k, lam, bw)
        cuts.append((_metric(impulse_response_width, s, cut), _metric(peak_sidelobe_ratio, cut)))
    (irw_az, pslr_az), (irw_rg, pslr_rg) = cuts
    return replace(
        quality,
        expected_irw_azimuth=irw_az,
        expected_irw_range=irw_rg,
        expected_pslr_azimuth=pslr_az,
        expected_pslr_range=pslr_rg,
    )


def _ground_report(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    chirp: Chirp,
    targets: Sequence[PointTarget],
    trajectory: Trajectory | None,
    chip_size: int,
    upsample_factor: int,
    main_lobe_factor: float,
) -> PointTargetReport:
    """Analysis of a ground image: chips on (u, v) in m and the expected resolutions."""
    grid = data.ground_grid
    lam = wavelength(antenna.carrier_frequency)
    bw = bandwidth(chirp.pulse_duration, chirp.chirp_rate)
    cells = [ground_cell(target, data) for target in targets]
    quality = tuple(
        _analyse_target(
            i,
            cell,
            [c[2:] for j, c in enumerate(cells) if j != i],
            data,
            platform.velocity,
            0.0,
            chip_size,
            upsample_factor,
            main_lobe_factor,
            ground=True,
        )
        for i, cell in enumerate(cells)
    )
    if grid.curved:
        arc = _arc_pulses(data, platform, trajectory)
        quality = tuple(
            _expected_curved(q, target, data, arc, lam, bw)
            for q, target in zip(quality, targets, strict=True)
        )
        range_resolution = arc_ground_range_resolution(bw, grid.depression)
        azimuth_res = arc_cross_range_resolution(lam, grid.depression, grid.span)
        expected_range = expected_azimuth = None
    else:
        az = azimuth_beam(antenna, lam)
        range_resolution = slant_range_resolution(
            resolution_3db(chirp.pulse_duration, chirp.chirp_rate)
        ) / math.cos(grid.depression)
        azimuth_res = azimuth_resolution(az.equivalent_length)
        expected_range, expected_azimuth = range_resolution, azimuth_res
        quality = tuple(
            replace(q, expected_irw_range=expected_range, expected_irw_azimuth=expected_azimuth)
            for q in quality
        )
    return PointTargetReport(
        range_resolution,
        azimuth_res,
        quality,
        range_snr_loss=data.range_snr_loss,
        azimuth_snr_loss=data.azimuth_snr_loss,
        grid="ground",
    )


@block(
    name="point_target_analysis_2d",
    title="Point-target analysis",
    category="analysis",
    accepts=Domains("time", "time"),
    produces=Domains(None, None),
    scenario=("platform", "antenna", "chirp", "targets", "trajectory"),
    chunk="whole",
    accepts_ground=True,
)
@stage(
    name="point_target_analysis_2d",
    title="Point-target analysis (2D)",
    params=[
        field_param(Platform, "altitude"),
        field_param(Platform, "look_angle"),
        field_param(Platform, "squint"),
        field_param(Platform, "velocity"),
        field_param(Antenna, "carrier_frequency"),
        field_param(Antenna, "antenna_length"),
        field_param(Chirp, "pulse_duration"),
        field_param(Chirp, "chirp_rate"),
        Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
        Param("chip_size", unit="samples", symbol="M"),
        Param("upsample_factor", unit="", symbol="U"),
        Param("main_lobe_factor", unit="", symbol="\\alpha"),
        field_param(Antenna, "beam_pattern"),
        field_param(Antenna, "array"),
    ],
    primitives=[
        ground_range,
        target_position,
        target_closest_range,
        zero_doppler_time,
        two_way_delay,
        sample_index,
        peak_index,
        wavelength,
        doppler_centroid,
        array_main_lobe,
        equivalent_length,
        closest_approach_range,
        squint_corrected_position,
        sample_times,
        azimuth_demodulation,
        along_track_position,
        slant_range_of_delay,
        interpolated_chip_2d,
        peak_position_2d,
        peak_profile,
        peak_magnitude,
        peak_phase,
        impulse_response_width,
        peak_sidelobe_ratio,
        integrated_sidelobe_ratio,
        integrated_sidelobe_ratio_2d,
        resolution_3db,
        slant_range_resolution,
        azimuth_resolution,
        noise_floor,
        measured_image_snr,
        expected_cut,
    ],
    steps=(
        Step(
            title="Where each target should be",
            text=(
                r"From the scenario, target $i$ should focus at its zero-Doppler time "
                r"$\eta_{ca} = x/V_r$ and at the delay $2R_0/c$. The brightest sample within 32 "
                r"samples of that position, on each axis, is taken as its peak."
            ),
            equation=r"\eta_{ca} = \frac{x}{V_r}, \qquad \tau_0 = \frac{2R_0}{c}",
            primitives=(
                ground_range,
                target_position,
                target_closest_range,
                zero_doppler_time,
                two_way_delay,
                sample_index,
                peak_index,
            ),
        ),
        Step(
            title="On squint-corrected data",
            text=(
                r"After the Squint correction block a target focuses at its beam-centre "
                r"crossing, so the expected position is $(x_w, R_w)$, and the Doppler centroid "
                r"is already 0 Hz."
            ),
            equation=(
                r"x_w = x - R_0\tan\theta_{r,c}, \quad R_w = R_0\cos\theta_{r,c} + "
                r"\frac{R_{0c}\sin^{2}\theta_{r,c}}{\cos\theta_{r,c}} + x\sin\theta_{r,c}"
            ),
            primitives=(closest_approach_range, squint_corrected_position),
        ),
        Step(
            title="Remove the Doppler centroid",
            text=(
                r"The focused target still carries the azimuth carrier "
                r"$e^{j2\pi f_{\eta c}\eta}$; its band straddles $+\mathrm{PRF}/2$ and would "
                r"break the FFT interpolation, so the chip is moved to baseband first."
            ),
            equation=r"\tilde{s}(\eta_n, \tau) = s(\eta_n, \tau)\,e^{-j2\pi f_{\eta c}\eta_n}",
            primitives=(wavelength, doppler_centroid, azimuth_demodulation),
        ),
        Step(
            title="Interpolated chip",
            text=(
                r"A chip of $M \times M$ samples around the peak ($M = 32$ by default) is "
                r"interpolated $U$ times (16) on both axes by FFT zero padding, on axes in "
                r"metres: along-track $x = V_r\eta$ and slant range $R = c\tau/2$."
            ),
            equation=r"x = V_r\,\eta, \qquad R = \frac{c\,\tau}{2}",
            primitives=(
                sample_times,
                along_track_position,
                slant_range_of_delay,
                interpolated_chip_2d,
            ),
        ),
        Step(
            title="Quality per axis",
            text=(
                r"The cuts through the peak give the IRW, PSLR and ISLR in azimuth and range. "
                r"They are compared with the unweighted $\rho_r = (c/2)\,0.886/(|K|T)$ and "
                r"$\rho_a = L_a/2$; the antenna pattern and the windows widen them. The peak "
                r"position minus the expected one is the geometric error."
            ),
            equation=r"\Delta x = x_p - x, \qquad \Delta R = R_p - R_0",
            primitives=(
                peak_position_2d,
                peak_profile,
                peak_magnitude,
                peak_phase,
                impulse_response_width,
                peak_sidelobe_ratio,
                integrated_sidelobe_ratio,
                integrated_sidelobe_ratio_2d,
                resolution_3db,
                slant_range_resolution,
                azimuth_resolution,
            ),
        ),
        Step(
            title="Image SNR",
            text=(
                r"With receiver noise, the noise floor $\hat{N}$ is the median of $|s|^2$ over "
                r"$\pm 64$ samples per axis around the peak, without the 33-sample bands through "
                r"every target, divided by $\ln 2$ ($|s|^2$ of circular Gaussian noise is "
                r"exponential). The measured SNR compares the chip's peak power with it. The "
                r"expected SNR is the ideal image SNR of the link budget plus the losses "
                r"recorded by the range and azimuth compression blocks (matched filter or "
                r"correlation; about $-0.36$ and $-1.67$ dB with Kaiser 2.5). A cut aperture "
                r"and the RCMC interpolation are not "
                r"included."
            ),
            equation=(
                r"\hat{N} = \frac{\operatorname{median}|s|^{2}}{\ln 2}, \quad "
                r"\mathrm{SNR}_{meas} = 10\log_{10}\frac{|h_p|^{2} - \hat{N}}{\hat{N}}, \quad "
                r"\mathrm{SNR}_{exp} = \mathrm{SNR}_{img} + L_r + L_a"
            ),
            primitives=(noise_floor, measured_image_snr),
        ),
    ),
)
def point_target_analysis_2d(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    chirp: Chirp,
    targets: Sequence[PointTarget],
    trajectory: Trajectory | None = None,
    *,
    chip_size: int = 32,
    upsample_factor: int = 16,
    main_lobe_factor: float = 2.8,
) -> PointTargetReport:
    """Find every scenario target in a focused image and measure its quality.

    For each target: the interpolated chip, the cuts through the peak, IRW, PSLR and ISLR per
    axis, the 2D ISLR, the position error and, with receiver noise, the measured image SNR
    (peak power over the local noise floor). The report also carries the SNR losses that the range
    and azimuth compression blocks (matched filter or correlation) recorded on the data.

    Parameters
    ----------
    data : ProcessingData
        Focused image, time domain on both axes, or a ground image (``data.ground_grid`` set,
        ground axes u, v in m): the chips, errors and cuts are then in m, the targets are found
        at their true (x, y), and the report holds ``grid = "ground"`` and the expected IRW and
        PSLR of docs/theory/curved-trajectories.md eq. (22) (curved track) or the expected
        resolutions slant-range resolution / cos(psi) and azimuth resolution (straight track).
    platform : Platform
        Reads the altitude H (m, > 0), the look angle theta_l (rad, in (0, pi/2)), the squint
        theta_{r,c} (rad) and the velocity V_r (m/s, > 0).
    antenna : Antenna
        Reads the carrier f_0 (Hz, > 0), the length L_a (m, > 0) and the beam pattern; the
        azimuth beam's equivalent length (L_a for sinc2, ``0.886 lambda / theta_3dB`` for a
        phased array, whose azimuth plane only is used) sets the unweighted azimuth resolution.
    chirp : Chirp
        Reads T (s, > 0) and the signed K (Hz/s, nonzero), which set the unweighted range
        resolution.
    targets : sequence of PointTarget
        The scenario's targets; their offsets (m) from the scene centre set where each should
        focus (amplitude and RCS unused).
    trajectory : Trajectory or None, default None
        The platform path; on a circular or helical one, data without ground axes are not on the
        straight-track grid, so the report holds ``CURVED_TRACK_ERROR`` for every target and no
        metrics. A curved ground image rebuilds the sub-aperture pulses from it (pulse n at
        n / PRF of the whole arc).
    chip_size : int, default 32
        Chip side M in samples, >= 4.
    upsample_factor : int, default 16
        Chip upsampling factor U, >= 1.
    main_lobe_factor : float, default 2.8
        ISLR main-lobe width as a multiple of the IRW, > 0.

    Returns
    -------
    PointTargetReport
        The unweighted resolutions, one :class:`TargetQuality` per target (``measured_snr`` is
        None without ``data.thermal_noise``) and the data's ``range_snr_loss`` and
        ``azimuth_snr_loss`` in dB.

    Raises
    ------
    ValueError
        If an axis of ``data`` is not in the time domain, there is no target, an argument is
        out of range, the phased array is invalid or the geometry is invalid.
    """
    altitude, look_angle, squint, velocity = (
        platform.altitude,
        platform.look_angle,
        platform.squint,
        platform.velocity,
    )
    pulse_duration, chirp_rate = chirp.pulse_duration, chirp.chirp_rate
    domain = "time" if data.ground_grid is None else "ground"  # R-PTA-53: ground axes in m
    if data.range.domain != domain:
        raise ValueError(
            f"point_target_analysis_2d needs range {domain} data, got range {data.range.domain}."
        )
    if data.azimuth.domain != domain:
        raise ValueError(
            f"point_target_analysis_2d needs azimuth {domain} data, got azimuth "
            f"{data.azimuth.domain}."
        )
    if not targets:
        raise ValueError("At least one target is required.")
    if chip_size < 4:
        raise ValueError(f"chip_size must be >= 4, got {chip_size}.")
    if upsample_factor < 1:
        raise ValueError(f"upsample_factor must be >= 1, got {upsample_factor}.")
    if main_lobe_factor <= 0:
        raise ValueError(f"main_lobe_factor must be > 0, got {main_lobe_factor}.")
    lam = wavelength(antenna.carrier_frequency)
    az = azimuth_beam(antenna, lam)
    if data.ground_grid is not None:
        # Ground axes (u, v) in m: R-PTA-53 to R-PTA-56.
        return _ground_report(
            data,
            platform,
            antenna,
            chirp,
            targets,
            trajectory,
            chip_size,
            upsample_factor,
            main_lobe_factor,
        )
    if trajectory is not None and trajectory.is_curved():
        quality = tuple(
            TargetQuality(
                i,
                target.along_track,
                target_closest_range(
                    altitude,
                    float(
                        target_position(
                            target.along_track,
                            target.cross_track,
                            ground_range(altitude, look_angle),
                        )[1]
                    ),
                ),
                error=CURVED_TRACK_ERROR,
            )
            for i, target in enumerate(targets)
        )
        return PointTargetReport(
            slant_range_resolution(resolution_3db(pulse_duration, chirp_rate)),
            azimuth_resolution(az.equivalent_length),
            quality,
            range_snr_loss=data.range_snr_loss,
            azimuth_snr_loss=data.azimuth_snr_loss,
        )
    centroid = 0.0 if data.squint_corrected else doppler_centroid(velocity, squint, lam)
    scene_ground_range = ground_range(altitude, look_angle)
    scene_closest_range = closest_approach_range(altitude, look_angle)
    cells = [
        target_cell(
            target, data, scene_ground_range, altitude, velocity, squint, scene_closest_range
        )
        for target in targets
    ]
    quality = tuple(
        _analyse_target(
            i,
            cell,
            [c[2:] for j, c in enumerate(cells) if j != i],
            data,
            velocity,
            centroid,
            chip_size,
            upsample_factor,
            main_lobe_factor,
        )
        for i, cell in enumerate(cells)
    )
    return PointTargetReport(
        slant_range_resolution(resolution_3db(pulse_duration, chirp_rate)),
        azimuth_resolution(az.equivalent_length),
        quality,
        range_snr_loss=data.range_snr_loss,
        azimuth_snr_loss=data.azimuth_snr_loss,
    )
