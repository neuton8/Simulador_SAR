"""Back-projection block: time-domain azimuth focusing of range-compressed pulses, no FFT."""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from sar_sim.core.blocks import AxisState, Domains, GroundGrid, ProcessingData, block
from sar_sim.core.quantity import field_param
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import Antenna, Chirp, Platform, PointTarget, Trajectory
from sar_sim.primitives.echo.antenna import (
    PlaneBeam,
    antenna_beams,
    azimuth_beam,
    sinc_beam_pattern,
    two_way_pattern,
)
from sar_sim.primitives.echo.array import array_beam_pattern, array_main_lobe
from sar_sim.primitives.echo.sampling import sample_index, sample_times
from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    beam_center_range,
    closest_approach_range,
    ground_range,
    range_equation,
    slant_range_of_delay,
    two_way_delay,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import (
    azimuth_fm_rate,
    azimuth_resolution,
    doppler_beam_angle,
    exposure_time,
)
from sar_sim.primitives.geometry.beam import beam_edge_angles, equivalent_length
from sar_sim.primitives.geometry.targets import (
    target_closest_range,
    target_position,
    zero_doppler_time,
)
from sar_sim.primitives.geometry.trajectory import (
    arc_pulse_count,
    centre_range,
    depression_angle,
    helix_climb_rate,
    placement_radius,
    platform_track,
    track_angle,
)
from sar_sim.primitives.processing.backprojection import (
    backprojection_sum,
    sinc_interpolate_at,
)
from sar_sim.primitives.processing.correlation import replica_lags
from sar_sim.primitives.processing.ground_backprojection import (
    cut_directions,
    ground_image_grid,
    mean_wavenumber,
    subaperture_mask,
    wavenumber_reference,
)
from sar_sim.primitives.processing.snr_loss import matched_filter_snr_loss
from sar_sim.primitives.quality.ground_response import (
    arc_cross_range_resolution,
    arc_ground_range_resolution,
)
from sar_sim.primitives.signal.chirp import instantaneous_frequency
from sar_sim.primitives.signal.parameters import bandwidth
from sar_sim.primitives.signal.window import (
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)
from sar_sim.stages.azimuth_correlation import azimuth_aperture, scene_centre_azimuth_loss
from sar_sim.stages.point_target_analysis_2d import target_cell
from sar_sim.stages.rcmc import bin_closest_ranges

BACKPROJECTION_REGIONS: tuple[str, ...] = ("targets", "full")
ROW_TILE = 64  # output rows computed (and reported to ``progress``) at a time
GROUP_COLUMNS = 256  # most output columns summed together (bounds the (pulses x columns) arrays)
PULSE_PIXELS = 2**20  # most (pulses x pixels) evaluated at once on the ground grid


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    """Half-open ``(start, stop)`` of every run of True in a 1D mask; helper."""
    idx = np.flatnonzero(mask)
    if idx.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(idx) > 1)
    starts = idx[np.r_[0, breaks + 1]]
    stops = idx[np.r_[breaks, idx.size - 1]] + 1
    return [(int(a), int(b)) for a, b in zip(starts, stops, strict=True)]


def _pixels_to_sum(
    data: ProcessingData,
    platform: Platform,
    targets: Sequence[PointTarget],
    region: str,
    patch_size: int,
) -> np.ndarray:
    """Boolean ``(rows, columns)`` mask of the pixels to sum: every one, or the target patches."""
    rows, cols = data.data.shape
    if region == "full":
        return np.ones((rows, cols), dtype=bool)
    need = np.zeros((rows, cols), dtype=bool)
    altitude, look_angle = platform.altitude, platform.look_angle
    scene_ground_range = ground_range(altitude, look_angle)
    scene_closest_range = closest_approach_range(altitude, look_angle)
    half = patch_size // 2
    for target in targets:
        _, _, row, col = target_cell(
            target,
            data,
            scene_ground_range,
            altitude,
            platform.velocity,
            platform.squint,
            scene_closest_range,
        )
        row, col = row - data.row_offset, col - data.col_offset
        r_lo, r_hi = np.clip([row - half, row + half], 0, rows)
        c_lo, c_hi = np.clip([col - half, col + half], 0, cols)
        need[r_lo:r_hi, c_lo:c_hi] = True
    return need


def _column_groups(need: np.ndarray) -> list[tuple[int, int, list[tuple[int, int]]]]:
    """Column groups (at most ``GROUP_COLUMNS`` wide, in the columns to sum) with their row tiles
    (at most ``ROW_TILE`` rows, in the rows to sum of that group); helper."""
    groups = []
    for start, stop in _runs(need.any(axis=0)):
        for first in range(start, stop, GROUP_COLUMNS):
            last = min(first + GROUP_COLUMNS, stop)
            tiles = [
                (t0, min(t0 + ROW_TILE, r1))
                for r0, r1 in _runs(need[:, first:last].any(axis=1))
                for t0 in range(r0, r1, ROW_TILE)
            ]
            groups.append((first, last, tiles))
    return groups


class _GroupGeometry:
    """Pulse geometry shared by every row of one group of columns (it depends on the column and
    the pulse offset only): the union of the columns' pulse offsets, their ranges, read
    positions, window weights and gains; helper."""

    def __init__(
        self,
        data: ProcessingData,
        closest_ranges: np.ndarray,
        platform: Platform,
        wavelength: float,
        azimuth: PlaneBeam,
        prf: float,
        window: str,
        window_args: Mapping[str, Any],
    ) -> None:
        apertures = [
            azimuth_aperture(
                float(r),
                wavelength,
                platform.velocity,
                platform.squint,
                azimuth.equivalent_length,
                prf,
                window,
                window_args,
            )
            for r in closest_ranges
        ]
        self.first_lag = min(int(a[2][0]) for a in apertures)
        last_lag = max(int(a[2][-1]) for a in apertures)
        eta = (np.arange(self.first_lag, last_lag + 1)) / prf  # eta_n - eta_a (s)
        shape = (eta.size, len(apertures))
        self.weights = np.zeros(shape)
        self.ranges = np.empty(shape)
        for k, (r, (_, _, lags, _, w)) in enumerate(zip(closest_ranges, apertures, strict=True)):
            self.weights[int(lags[0]) - self.first_lag : int(lags[-1]) + 1 - self.first_lag, k] = w
            self.ranges[:, k] = range_equation(float(r), platform.velocity, eta)
        # The carrier phase that stays in the image is that of R_0 cos(theta) (the Doppler
        # centroid removed), which makes the image smooth along range.
        reference = np.asarray(closest_ranges, dtype=float) * math.cos(platform.squint)
        self.excess = self.ranges - reference[None, :]
        self.gains = np.sqrt([a[0] for a in apertures]) / prf
        self.positions = (
            sample_index(two_way_delay(self.ranges), data.range.first_index, data.range.rate)
            - data.col_offset
        )

    def sum_row(
        self,
        data: ProcessingData,
        row: int,
        shift: int,
        wavelength: float,
        taps: int,
        beta: float,
    ) -> np.ndarray:
        """Pixels of the group's columns in output row ``row``: the sum of its pulses.

        ``shift`` rows is how much later the output azimuth axis starts than the input's.
        """
        total = data.data.shape[0]
        count = self.weights.shape[0]
        start = row + shift + self.first_lag
        first, last = max(0, -start), min(count, total - start)
        width = self.weights.shape[1]
        if last <= first:
            return np.zeros(width, dtype=np.complex64)
        samples = self.positions[first:last]
        # Only the columns that the kernel can reach are copied; outside them the data count as 0.
        cols = data.data.shape[1]
        low = int(np.clip(np.floor(samples.min()) - taps, 0, cols))
        high = int(np.clip(np.ceil(samples.max()) + taps + 1, 0, cols))
        if high <= low:
            return np.zeros(width, dtype=np.complex64)
        lines = data.data[start + first : start + last, low:high]
        pulses = sinc_interpolate_at(lines, samples - low, taps, beta)
        unit = backprojection_sum(
            pulses, self.excess[first:last], self.weights[first:last], wavelength, 1.0
        )
        return (unit * self.gains).astype(np.complex64)


def _is_curved(trajectory: Trajectory | None) -> bool:
    """True for a circular or helical trajectory; helper."""
    return trajectory is not None and trajectory.is_curved()


def _track_positions(
    eta: np.ndarray, platform: Platform, trajectory: Trajectory | None
) -> np.ndarray:
    """Platform position (N, 3) at the slow times ``eta`` (s) on either track; helper."""
    eta = np.atleast_1d(np.asarray(eta, dtype=float))
    if _is_curved(trajectory):
        climb = (
            0.0
            if trajectory.pitch is None
            else helix_climb_rate(trajectory.pitch, platform.velocity, trajectory.radius)
        )
        return np.atleast_2d(
            platform_track(
                eta,
                trajectory.start_angle,
                platform.velocity,
                trajectory.radius,
                platform.altitude,
                climb,
                trajectory.radius,
            )
        )
    return np.column_stack(
        [platform.velocity * eta, np.zeros_like(eta), np.full_like(eta, platform.altitude)]
    )


def _row_times(data: ProcessingData) -> np.ndarray:
    """Slow time (s) of every row of ``data`` on the input azimuth axis; helper."""
    rows = np.arange(data.data.shape[0]) + data.row_offset
    return (data.azimuth.first_index + rows) / data.azimuth.rate


def pulse_positions(
    data: ProcessingData, platform: Platform, trajectory: Trajectory | None
) -> np.ndarray:
    """Platform position of every input row (R-FOC-58); the one source of pulse positions.

    Plan D replaces it for measured tracks. On a curved track the position is that of
    docs/theory/curved-trajectories.md eq. (2) around the scene centre (0, r_c); on the straight
    track it is (V_r eta, 0, H) of docs/theory/raw-echo.md.

    Parameters
    ----------
    data : ProcessingData
        Input matrix; row ``i`` is the pulse at slow time
        ``(azimuth.first_index + row_offset + i) / azimuth.rate`` (s).
    platform : Platform
        Reads the altitude H (m), the velocity V_r (m/s) and the look angle (rad).
    trajectory : Trajectory or None
        The platform path; None is the straight track (V_r eta, 0, H).

    Returns
    -------
    numpy.ndarray
        Shape (N, 3), float64, meters: the platform position of each of the N rows of ``data``.
    """
    return _track_positions(_row_times(data), platform, trajectory)


class _GroundFrame:
    """Frame of a ground image: phi_c, the span, q_0, psi and the pixel spacing; helper."""

    def __init__(
        self,
        platform: Platform,
        antenna: Antenna,
        chirp: Chirp | None,
        trajectory: Trajectory | None,
        subaperture_center: float | None,
        subaperture_span: float | None,
        focus_height: float,
        pixel_spacing: float | None,
    ) -> None:
        if chirp is None:
            raise ValueError("Back-projection on the ground grid needs the chirp.")
        self.curved = _is_curved(trajectory)
        self.wavelength = wavelength(antenna.carrier_frequency)
        self.azimuth = azimuth_beam(antenna, self.wavelength)
        self.focus_height = float(focus_height)
        bw = bandwidth(chirp.pulse_duration, chirp.chirp_rate)
        altitude = platform.altitude
        if self.curved:
            start, arc = trajectory.start_angle, trajectory.arc_span
            self.angle = float(
                start + arc / 2 if subaperture_center is None else subaperture_center
            )
            self.span: float | None = float(arc if subaperture_span is None else subaperture_span)
            self.origin = np.array([0.0, trajectory.radius, self.focus_height])
            eta_c = (self.angle - start) * trajectory.radius / platform.velocity
            p_c = _track_positions(np.array([eta_c]), platform, trajectory)[0]
            horizontal = math.hypot(p_c[0] - self.origin[0], p_c[1] - self.origin[1])
            self.depression = math.atan2(p_c[2] - self.focus_height, horizontal)
            finest = min(
                arc_ground_range_resolution(bw, self.depression),
                arc_cross_range_resolution(self.wavelength, self.depression, self.span),
            )
        else:
            centre = ground_range(altitude, platform.look_angle)
            self.angle = -math.pi / 2
            self.span = None
            self.origin = np.array([0.0, centre, self.focus_height])
            self.depression = math.atan2(altitude - self.focus_height, centre)
            finest = min(
                arc_ground_range_resolution(bw, self.depression),
                azimuth_resolution(self.azimuth.equivalent_length),
            )
        self.spacing = float(finest / 4 if pixel_spacing is None else pixel_spacing)
        self.g, self.c = cut_directions(self.angle)

    def coordinates(self, position: np.ndarray) -> tuple[float, float]:
        """(u, v) of a world position: u = -g . (q - q_0), v = c . (q - q_0) (eq. (18))."""
        d = np.asarray(position, dtype=float)[:2] - self.origin[:2]
        return float(-self.g @ d), float(self.c @ d)


def _target_ground_position(
    target: PointTarget, platform: Platform, trajectory: Trajectory | None
) -> np.ndarray:
    """True (x, y, z) of a target around the scene centre of either track; helper."""
    centre = (
        trajectory.radius
        if _is_curved(trajectory)
        else ground_range(platform.altitude, platform.look_angle)
    )
    return target_position(target.along_track, target.cross_track, centre, target.height)


def _footprint_radius(platform: Platform, antenna: Antenna, trajectory: Trajectory) -> float:
    """rho_fp of eq. (19) as the raw data grid of a curved track computes it; helper."""
    lam = wavelength(antenna.carrier_frequency)
    az, el = antenna_beams(antenna, lam)
    psi = float(depression_angle(trajectory.radius, platform.altitude))
    return float(
        placement_radius(
            float(centre_range(trajectory.radius, platform.altitude)),
            az.beamwidth,
            el.beamwidth,
            psi,
        )
    )


def _ground_extent(
    frame: _GroundFrame,
    platform: Platform,
    antenna: Antenna,
    targets: Sequence[PointTarget],
    trajectory: Trajectory | None,
    region: str,
    patch_size: int,
    footprint: tuple[float, float, float, float] | None,
) -> tuple[int, int, int, int, list[tuple[int, int, int, int]]]:
    """Pixel box of a ground image and its patches (R-FOC-67); helper.

    Returns ``(first_row, n_rows, first_col, n_cols, patches)``: absolute pixel indices
    (u = index * spacing, v likewise) and the half-open ``(r0, r1, c0, c1)`` rectangles to sum,
    relative to the box. ``footprint`` is ``(u_min, u_max, v_min, v_max)`` (m) of the input on
    the straight track.
    """
    spacing = frame.spacing
    if region == "full":
        if frame.curved:
            n = math.ceil(2 * _footprint_radius(platform, antenna, trajectory) / spacing)
            first = -(n // 2)
            return first, n, first, n, [(0, n, 0, n)]
        u_min, u_max, v_min, v_max = footprint
        first_col = math.ceil(u_min / spacing)
        n_cols = max(1, math.floor(u_max / spacing) - first_col + 1)
        first_row = math.ceil(v_min / spacing)
        n_rows = max(1, math.floor(v_max / spacing) - first_row + 1)
        return first_row, n_rows, first_col, n_cols, [(0, n_rows, 0, n_cols)]
    half = patch_size // 2
    centres = []
    for target in targets:
        u, v = frame.coordinates(_target_ground_position(target, platform, trajectory))
        centres.append((round(v / spacing), round(u / spacing)))
    first_row = min(r for r, _ in centres) - half
    first_col = min(c for _, c in centres) - half
    n_rows = max(r for r, _ in centres) + half - first_row
    n_cols = max(c for _, c in centres) + half - first_col
    patches = [
        (r - half - first_row, r + half - first_row, c - half - first_col, c + half - first_col)
        for r, c in centres
    ]
    return first_row, n_rows, first_col, n_cols, patches


def _round_up(value: float, digits: int = 3) -> float:
    """``value`` rounded up to ``digits`` significant digits; helper."""
    step = 10.0 ** (math.floor(math.log10(value)) - (digits - 1))
    return math.ceil(value / step) * step


def check_ground_parameters(
    platform: Platform,
    trajectory: Trajectory | None,
    *,
    subaperture_center: float | None,
    subaperture_span: float | None,
    focus_height: float,
) -> None:
    """Check the scenario-dependent bounds of the ground grid parameters (R-FOC-66).

    Parameters
    ----------
    platform : Platform
        Reads the altitude H (m).
    trajectory : Trajectory or None
        The platform path; the sub-aperture bounds apply to a curved one only.
    subaperture_center : float or None
        Sub-aperture centre phi_c (rad); on a curved track it must lie in the arc.
    subaperture_span : float or None
        Sub-aperture span (rad); on a curved track it must lie in (0, arc span].
    focus_height : float
        Focus height z_f (m); it must lie below the lowest altitude of the track minus 10 m.

    Raises
    ------
    ValueError
        If a bound above is broken.
    """
    if _is_curved(trajectory):
        start, arc = trajectory.start_angle, trajectory.arc_span
        if subaperture_center is not None and not start <= subaperture_center <= start + arc:
            raise ValueError(
                f"subaperture_center must lie in the arc [{start:.6g}, {start + arc:.6g}] rad, "
                f"got {subaperture_center}."
            )
        if subaperture_span is not None and subaperture_span > arc:
            raise ValueError(
                f"subaperture_span must be at most the arc span {arc:.6g} rad, "
                f"got {subaperture_span}."
            )
    # A helix only climbs, so the lowest altitude of either track is the start altitude.
    ceiling = platform.altitude - 10.0
    if focus_height >= ceiling:
        raise ValueError(
            f"focus_height must lie below the lowest altitude of the track minus 10 m "
            f"({ceiling:.6g} m), got {focus_height}."
        )


def ground_work(
    data_rows: int,
    platform: Platform,
    antenna: Antenna,
    chirp: Chirp,
    targets: Sequence[PointTarget],
    trajectory: Trajectory | None,
    *,
    region: str,
    patch_size: int,
    subaperture_center: float | None,
    subaperture_span: float | None,
    focus_height: float,
    pixel_spacing: float | None,
) -> int:
    """Pixels times summed pulses of a ground image, the quantity the work cap limits (R-BG-88).

    Parameters
    ----------
    data_rows : int
        Rows (pulses) of the Back-projection input, >= 1.
    platform : Platform
        Reads the altitude, the velocity and the PRF.
    antenna : Antenna
        Reads the carrier and the beam (the exposure on the straight track).
    chirp : Chirp
        Reads the bandwidth (the default pixel spacing).
    targets : sequence of PointTarget
        The scenario's targets (one patch each for ``region="targets"``).
    trajectory : Trajectory or None
        The platform path.
    region : str
        ``"targets"`` or ``"full"``.
    patch_size : int
        Side of a patch in pixels.
    subaperture_center, subaperture_span : float or None
        Sub-aperture centre and span (rad); None is the default of the arc.
    focus_height : float
        Focus height z_f (m).
    pixel_spacing : float or None
        Pixel spacing (m); None is the default of eq. (15) and (16).

    Returns
    -------
    int
        Pixels of the image times the pulses of the sub-aperture.
    """
    frame = _GroundFrame(
        platform,
        antenna,
        chirp,
        trajectory,
        subaperture_center,
        subaperture_span,
        focus_height,
        pixel_spacing,
    )
    prf = platform.prf
    if region == "full":
        if frame.curved:
            n = math.ceil(2 * _footprint_radius(platform, antenna, trajectory) / frame.spacing)
            pixels = n * n
        else:
            # The input footprint: the recorded along-track length times the elevation swath.
            _, el = antenna_beams(antenna, frame.wavelength)
            near, far = beam_edge_angles(platform.look_angle, el.beamwidth)
            swath = platform.altitude * (math.tan(far) - math.tan(near))
            rows = math.ceil(data_rows * platform.velocity / prf / frame.spacing)
            pixels = rows * math.ceil(swath / frame.spacing)
    else:
        pixels = len(targets) * patch_size**2
    if frame.curved:
        # The rows span the whole arc; with presumming they are fewer at a lower rate.
        arc_pulses = arc_pulse_count(trajectory.arc_span, platform.velocity, trajectory.radius, prf)
        eta = np.arange(data_rows) / (prf * data_rows / arc_pulses)
        angles = track_angle(eta, trajectory.start_angle, platform.velocity, trajectory.radius)
        pulses = int(np.count_nonzero(subaperture_mask(angles, frame.angle, frame.span)))
    else:
        closest = math.hypot(frame.origin[1], platform.altitude - frame.focus_height)
        lags = azimuth_aperture(
            closest,
            frame.wavelength,
            platform.velocity,
            platform.squint,
            frame.azimuth.equivalent_length,
            prf,
            "rectangular",
            {},
        )[2]
        pulses = int(lags.size)
    return int(pixels) * pulses


def _sum_pixels(
    data: ProcessingData,
    positions: np.ndarray,
    rows: np.ndarray,
    weights_of: Callable[[np.ndarray], np.ndarray],
    pixels: np.ndarray,
    wavelength: float,
    taps: int,
    beta: float,
) -> np.ndarray:
    """Eq. (11) at ``pixels`` (P, 3) over the input ``rows``, in blocks of pulses; helper.

    ``weights_of(chunk)`` gives the (len(chunk), P) weights of a block of those rows.
    """
    count = pixels.shape[0]
    total = np.zeros(count, dtype=np.complex128)
    cols = data.data.shape[1]
    step = max(1, PULSE_PIXELS // count)
    gain = 1.0 / data.azimuth.rate
    for first in range(0, rows.size, step):
        chunk = rows[first : first + step]
        weights = weights_of(chunk)
        if not np.any(weights):
            continue
        ranges = np.linalg.norm(positions[chunk][:, None, :] - pixels[None, :, :], axis=2)
        samples = (
            sample_index(two_way_delay(ranges), data.range.first_index, data.range.rate)
            - data.col_offset
        )
        low = int(np.clip(np.floor(samples.min()) - taps, 0, cols))
        high = int(np.clip(np.ceil(samples.max()) + taps + 1, 0, cols))
        if high <= low:
            continue
        pulses = sinc_interpolate_at(data.data[chunk, low:high], samples - low, taps, beta)
        total += backprojection_sum(pulses, ranges, weights, wavelength, gain)
    return total


def _ground_backprojection(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    targets: Sequence[PointTarget],
    trajectory: Trajectory | None,
    chirp: Chirp | None,
    sample_limit: int | None,
    *,
    window: str,
    window_args: Mapping[str, Any],
    region: str,
    patch_size: int,
    interpolation_taps: int,
    interpolation_beta: float,
    subaperture_center: float | None,
    subaperture_span: float | None,
    focus_height: float,
    pixel_spacing: float | None,
    progress: Callable[[float], None] | None,
) -> ProcessingData:
    """Back-projection on the ground grid (R-FOC-58 ... R-FOC-68); helper of the block."""
    frame = _GroundFrame(
        platform,
        antenna,
        chirp,
        trajectory,
        subaperture_center,
        subaperture_span,
        focus_height,
        pixel_spacing,
    )
    lam, spacing, origin = frame.wavelength, frame.spacing, frame.origin
    velocity, altitude, prf = platform.velocity, platform.altitude, data.azimuth.rate
    footprint = None
    if region == "full" and not frame.curved:
        delays = (data.range.first_index + np.arange(data.range.length)) / data.range.rate
        slant = np.asarray(slant_range_of_delay(delays), dtype=float)
        height = altitude - frame.focus_height
        ground = np.sqrt(np.clip(slant**2 - height**2, 0.0, None))
        along = velocity * (data.azimuth.first_index + np.arange(data.azimuth.length)) / prf
        footprint = (
            float(ground.min() - origin[1]),
            float(ground.max() - origin[1]),
            float(along.min()),
            float(along.max()),
        )
    first_row, n_rows, first_col, n_cols, patches = _ground_extent(
        frame, platform, antenna, targets, trajectory, region, patch_size, footprint
    )
    if sample_limit is not None and n_rows * n_cols > sample_limit:
        fit = _round_up(spacing * math.sqrt(n_rows * n_cols / sample_limit))
        raise ValueError(
            f"The ground image would hold {n_rows} x {n_cols} pixels; the limit is "
            f"{sample_limit}. A pixel spacing of {fit:.3g} m fits."
        )
    positions = pulse_positions(data, platform, trajectory)
    if frame.curved:
        angles = track_angle(_row_times(data), trajectory.start_angle, velocity, trajectory.radius)
        selected = np.flatnonzero(subaperture_mask(angles, frame.angle, frame.span))
        if selected.size == 0:
            raise ValueError("The sub-aperture holds no pulse of the arc.")
        angle_weights = evaluate_window(
            window, angles[selected] - frame.angle, frame.span, **window_args
        )
        k_bar = mean_wavenumber(positions[selected], origin, angle_weights, lam)
    else:
        closest = math.hypot(origin[1], altitude - frame.focus_height)
        _, _, _, eta, w = azimuth_aperture(
            closest,
            lam,
            velocity,
            platform.squint,
            frame.azimuth.equivalent_length,
            prf,
            window,
            window_args,
        )
        k_bar = mean_wavenumber(_track_positions(eta, platform, None), origin, w, lam)
    need = np.zeros((n_rows, n_cols), dtype=bool)
    for r0, r1, c0, c1 in patches:
        need[max(r0, 0) : r1, max(c0, 0) : c1] = True
    u = (first_col + np.arange(n_cols)) * spacing
    v = (first_row + np.arange(n_rows)) * spacing
    out = np.zeros((n_rows, n_cols), dtype=np.complex64)
    groups = _column_groups(need)
    total = sum((c1 - c0) * (t1 - t0) for c0, c1, tiles in groups for t0, t1 in tiles)
    times = _row_times(data)
    done = 0
    for first_c, last_c, tiles in groups:
        if not frame.curved:
            # Exposure of each column (one closest range per column: rows are along x).
            y = origin[1] + u[first_c:last_c]
            closest_ranges = np.hypot(y, altitude - frame.focus_height)
            centres = np.array(
                [
                    beam_center_crossing_time(float(r), platform.squint, velocity)
                    for r in closest_ranges
                ]
            )
            lengths = np.array(
                [
                    exposure_time(
                        lam,
                        beam_center_range(float(r), platform.squint),
                        frame.azimuth.equivalent_length,
                        velocity,
                        platform.squint,
                    )
                    for r in closest_ranges
                ]
            )
        for first_r, last_r in tiles:
            pixels = ground_image_grid(origin, frame.angle, u[first_c:last_c], v[first_r:last_r])
            flat = pixels.reshape(-1, 3)
            if frame.curved:
                rows = selected

                def weights_of(chunk: np.ndarray, size: int = flat.shape[0]) -> np.ndarray:
                    w = angle_weights[np.searchsorted(selected, chunk)]
                    return np.broadcast_to(w[:, None], (chunk.size, size))

            else:
                x = flat[:, 0] / velocity  # zero-Doppler time of each pixel (s)
                centre = np.tile(centres, last_r - first_r)
                length = np.tile(lengths, last_r - first_r)
                lo = float(np.min(x + centre - length / 2))
                hi = float(np.max(x + centre + length / 2))
                start = data.azimuth.first_index + data.row_offset
                i0 = max(0, math.floor(lo * prf) - start)
                i1 = min(data.data.shape[0], math.ceil(hi * prf) - start + 1)
                rows = np.arange(i0, max(i0, i1))

                def weights_of(chunk: np.ndarray, x=x, centre=centre, length=length) -> np.ndarray:
                    offset = (times[chunk][:, None] - x[None, :] - centre[None, :]) / length
                    return evaluate_window(window, offset, 1.0, **window_args)

            if rows.size:
                sums = _sum_pixels(
                    data,
                    positions,
                    rows,
                    weights_of,
                    flat,
                    lam,
                    interpolation_taps,
                    interpolation_beta,
                ).reshape(pixels.shape[:2])
                image = wavenumber_reference(sums, pixels, origin, k_bar)
                block_need = need[first_r:last_r, first_c:last_c]
                out[first_r:last_r, first_c:last_c] = np.where(block_need, image, 0)
            done += (last_c - first_c) * (last_r - first_r)
            if progress is not None:
                progress(done / total)
    if progress is not None:
        progress(1.0)
    columns = AxisState("ground", 1.0 / spacing, first_col, n_cols, n_cols)
    lines = AxisState("ground", 1.0 / spacing, first_row, n_rows, n_rows)
    grid = GroundGrid(
        origin=(float(origin[0]), float(origin[1]), float(origin[2])),
        angle=frame.angle,
        span=frame.span,
        focus_height=frame.focus_height,
        depression=frame.depression,
        mean_wavenumber=(float(k_bar[0]), float(k_bar[1])),
        curved=frame.curved,
        window=(
            window,
            float(window_args["kaiser_beta"]),
            int(window_args["taylor_nbar"]),
            float(window_args["taylor_sidelobe_level"]),
        ),
    )
    return replace(
        data,
        data=out,
        range=columns,
        azimuth=lines,
        row_offset=0,
        col_offset=0,
        pixels_summed=total,
        ground_grid=grid,
    )


@block(
    name="backprojection",
    title="Back-projection",
    category="azimuth",
    accepts=Domains("time", "time"),
    produces=Domains(None, None),
    scenario=("platform", "antenna", "targets", "trajectory", "chirp", "sample_limit"),
    chunk="matrix",
    straight_track=True,
    straight_track_unless=("grid", "ground"),
    produces_when=("grid", "ground", Domains("ground", "ground")),
)
@stage(
    name="backprojection",
    title="Back-projection",
    params=[
        field_param(Platform, "altitude"),
        field_param(Platform, "look_angle"),
        field_param(Platform, "squint"),
        field_param(Platform, "velocity"),
        field_param(Antenna, "carrier_frequency"),
        field_param(Antenna, "antenna_length"),
        field_param(Antenna, "beam_pattern"),
        field_param(Antenna, "array"),
        Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
        Param("window", unit="", description="rectangular, kaiser, hamming, hann or taylor"),
        Param("kaiser_beta", unit="", symbol="\\beta"),
        Param("taylor_nbar", unit="", symbol="\\bar{n}"),
        Param("taylor_sidelobe_level", unit="dB", symbol="\\mathrm{SLL}"),
        Param("region", unit="", description="targets (patches around each target) or full"),
        Param("patch_size", unit="samples", symbol="P"),
        Param("interpolation_taps", unit="", symbol="L"),
        Param("interpolation_beta", unit="", symbol="\\beta_{h}"),
        Param("grid", unit="", description="zero_doppler or ground"),
        Param("subaperture_center", unit="rad", symbol="\\varphi_c"),
        Param("subaperture_span", unit="rad", symbol="\\Delta\\varphi_s"),
        Param("focus_height", unit="m", symbol="z_f"),
        Param("pixel_spacing", unit="m", symbol="\\Delta"),
    ],
    primitives=[
        wavelength,
        array_main_lobe,
        equivalent_length,
        sample_times,
        sample_index,
        ground_range,
        two_way_delay,
        slant_range_of_delay,
        range_equation,
        closest_approach_range,
        target_position,
        target_closest_range,
        zero_doppler_time,
        azimuth_fm_rate,
        beam_center_crossing_time,
        beam_center_range,
        exposure_time,
        replica_lags,
        rectangular_window,
        kaiser_window,
        hamming_window,
        hann_window,
        taylor_window,
        sinc_interpolate_at,
        backprojection_sum,
        instantaneous_frequency,
        doppler_beam_angle,
        sinc_beam_pattern,
        array_beam_pattern,
        two_way_pattern,
        matched_filter_snr_loss,
        subaperture_mask,
        cut_directions,
        ground_image_grid,
        mean_wavenumber,
        wavenumber_reference,
        arc_ground_range_resolution,
        arc_cross_range_resolution,
        platform_track,
        track_angle,
    ],
    steps=(
        Step(
            title="Aperture of each pixel",
            text=(
                r"Pixel $(a, j)$ sums the pulses of the 3 dB exposure $T_a$ around the beam-centre "
                r"crossing $\eta_c$ of its closest range $R_0$, the same pulses and window as the "
                r"Azimuth correlation and the Azimuth matched filter. The pixel grid is the "
                r"input's (see the zero-Doppler grid below): row $a$ is the zero-Doppler time "
                r"$\eta_a$, column $j$ the closest "
                r"range $R_0 = c\tau_j/2$."
            ),
            equation=(
                r"\eta_c = -\frac{R_0\tan\theta_{r,c}}{V_r}, \quad "
                r"T_a = \frac{0.886\,\lambda\,R(\eta_c)}{L_a V_r\cos\theta_{r,c}} = "
                r"\frac{\Delta f_{dop}}{K_a}"
            ),
            primitives=(
                beam_center_crossing_time,
                beam_center_range,
                exposure_time,
                azimuth_fm_rate,
                replica_lags,
                sample_times,
                slant_range_of_delay,
                kaiser_window,
            ),
        ),
        Step(
            title="Range to each pulse",
            text=(
                r"The exact hyperbolic range from the antenna at slow time $\eta_n$ to the pixel "
                r"at zero-Doppler time $\eta_a$: no parabolic approximation and no range-cell "
                r"migration correction, because every pulse is read where the target really is."
            ),
            equation=r"R_n = \sqrt{R_0^{2} + V_r^{2}(\eta_n-\eta_a)^{2}}",
            primitives=(range_equation,),
        ),
        Step(
            title="Read the pulse at 2R_n/c",
            text=(
                r"The range-compressed pulse is sampled at the delay $2R_n/c$, which falls between "
                r"two samples: the Kaiser-sinc kernel of the RCMC (8 taps, $\beta = 2.5$ by "
                r"default) reads it, without an FFT."
            ),
            equation=(
                r"g_n = \sum_{i=0}^{L-1} s_{rc}[n, m+i]\, h(u_n - m - i),\quad "
                r"u_n = \tau_n f_s - m_0,\quad \tau_n = \frac{2R_n}{c}"
            ),
            primitives=(two_way_delay, sample_index, sinc_interpolate_at),
        ),
        Step(
            title="Coherent sum",
            text=(
                r"Each pulse is multiplied by its window weight and by the carrier phase of its "
                r"range, $e^{+j4\pi R_n/\lambda}$, referred to $R_0\cos\theta_{r,c}$: the phase "
                r"$e^{-j4\pi R_0\cos\theta_{r,c}/\lambda}$ of the pixel's own range stays in the "
                r"image, as it does in the RDA image. It is the carrier left once the Doppler "
                r"centroid is removed, so the image is smooth along range. The "
                r"gain $G = \sqrt{K_a}/\mathrm{PRF}$ is that of the Azimuth correlation, so the "
                r"images and their SNR compare. The SNR loss of the window and the beam is that "
                r"of the Azimuth matched filter, taken at the scene-centre $R_0$."
            ),
            equation=(
                r"I(a, j) = G \sum_{n} w_n\, g_n\, "
                r"e^{+j\frac{4\pi}{\lambda}(R_n - R_0\cos\theta_{r,c})},\quad "
                r"G = \frac{\sqrt{K_a}}{\mathrm{PRF}}"
            ),
            primitives=(
                backprojection_sum,
                instantaneous_frequency,
                doppler_beam_angle,
                sinc_beam_pattern,
                array_beam_pattern,
                two_way_pattern,
                matched_filter_snr_loss,
            ),
        ),
        Step(
            title="Zero-Doppler grid",
            text=(
                r"The image is on the zero-Doppler grid: its azimuth axis starts "
                r"$\mathrm{round}(R_0\tan\theta_{r,c}\,\mathrm{PRF}/V_r)$ rows later than the "
                r"input, so squinted targets focus inside it without squint correction. Pixel row "
                r"$a$ is at $\eta_a$ and takes the pulses at $\eta_a + l/\mathrm{PRF}$ of the "
                r"input; pulses outside the input count as zero."
            ),
            equation=r"\eta_a = \eta_{in,0} + \Delta\eta + \frac{a}{\mathrm{PRF}}, \quad "
            r"\Delta\eta = \frac{R_0\tan\theta_{r,c}}{V_r}",
            primitives=(beam_center_crossing_time, closest_approach_range),
        ),
        Step(
            title="Region",
            text=(
                r"With the region set to target patches, only a square of $P \times P$ pixels "
                r"around the expected cell of every target is summed (zeros elsewhere), which "
                r"takes seconds. The full image sums every pixel and always runs as a background "
                r"job."
            ),
        ),
    ),
)
def backprojection(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    targets: Sequence[PointTarget],
    trajectory: Trajectory | None = None,
    chirp: Chirp | None = None,
    sample_limit: int | None = None,
    *,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
    region: str = "targets",
    patch_size: int = 128,
    interpolation_taps: int = 8,
    interpolation_beta: float = 2.5,
    grid: str = "zero_doppler",
    subaperture_center: float | None = None,
    subaperture_span: float | None = None,
    focus_height: float = 0.0,
    pixel_spacing: float | None = None,
    progress: Callable[[float], None] | None = None,
) -> ProcessingData:
    """Focus range-compressed pulses by time-domain back-projection (no FFT).

    For each pixel (row at slow time ``eta_a``, column at closest range ``R0_j = c tau_j / 2``,
    the grid of ``data``) it sums the range-compressed pulses of that pixel's exposure, the same
    pulses and window as the Azimuth matched filter and the Azimuth correlation (3 dB exposure
    ``T_a`` centred on the beam-centre crossing ``eta_c``). Each pulse is read at the exact
    range ``R_n`` by sinc interpolation and multiplied by
    ``exp(+j 4 pi (R_n - R_0 cos(theta)) / lambda)``, with gain ``sqrt(K_a) / PRF``. The phase
    ``exp(-j 4 pi R_0 cos(theta) / lambda)`` of the pixel's own range stays in the image, as in
    the RDA image: it is the carrier left once the Doppler centroid is removed, so the image is
    smooth along range and the point-target analysis can interpolate it.

    Parameters
    ----------
    data : ProcessingData
        Range-compressed matrix with range and azimuth time axes (after the Range correlation).
    platform : Platform
        Reads the altitude H (m, > 0), the look angle theta_l (rad, in (0, pi/2)), the squint
        theta_{r,c} (rad) and the velocity V_r (m/s, > 0).
    antenna : Antenna
        Reads the carrier f_0 (Hz, > 0), the length L_a (m, > 0) and the beam pattern; its
        azimuth beam sets the exposure time and the SNR loss.
    targets : sequence of PointTarget
        The scenario's targets; ``region="targets"`` computes a patch around each target's
        expected cell.
    trajectory : Trajectory or None, default None
        The platform path; read by ``grid="ground"`` only.
    chirp : Chirp or None, default None
        The transmitted pulse (its bandwidth sets the default ground pixel spacing); read by
        ``grid="ground"`` only.
    sample_limit : int or None, default None
        Most pixels a ground image may hold; None is no limit. Read by ``grid="ground"`` only.
    window : str, default "kaiser"
        One of rectangular, kaiser, hamming, hann, taylor.
    kaiser_beta : float, default 2.5
        Kaiser roll-off of the window, >= 0.
    taylor_nbar : int, default 4
        Taylor nbar, >= 1.
    taylor_sidelobe_level : float, default 30.0
        Taylor sidelobe level in dB, > 0.
    region : str, default "targets"
        ``"targets"`` (patches of ``patch_size`` x ``patch_size`` centred on each target's
        expected cell, zeros elsewhere) or ``"full"`` (every pixel).
    patch_size : int, default 128
        Side of a patch in samples, >= 16.
    interpolation_taps : int, default 8
        Taps of the sinc interpolation, even and >= 2.
    interpolation_beta : float, default 2.5
        Kaiser roll-off of the interpolation kernel, >= 0.
    grid : str, default "zero_doppler"
        ``"zero_doppler"`` (the image on the zero-Doppler grid of the input) or ``"ground"``
        (a ground image at the focus height, docs/theory/curved-trajectories.md eq. (11), (12),
        (18), (21); R-FOC-58 ... R-FOC-68).
    subaperture_center : float or None, default None
        Ground grid: sub-aperture centre phi_c (rad); None is the middle of the arc.
    subaperture_span : float or None, default None
        Ground grid: sub-aperture span (rad), > 0; None is the whole arc.
    focus_height : float, default 0.0
        Ground grid: height z_f (m) of the image plane.
    pixel_spacing : float or None, default None
        Ground grid: pixel spacing (m) in [1e-4, 10]; None is a quarter of the finer of the
        ground-range and cross-range resolutions.
    progress : callable or None, default None
        Called with the fraction of the work done, in [0, 1]; nondecreasing.

    Returns
    -------
    ProcessingData
        Matrix with the same shape and range axis as ``data``, focused in azimuth, with
        ``azimuth_snr_loss`` increased by the window and beam-taper SNR loss (dB). The image is
        on the zero-Doppler grid: its azimuth axis is that of ``data`` with ``first_index``
        increased by ``round(R_0 tan(theta) PRF / V_r)`` (``R_0`` at the scene centre), so a
        squinted target focuses inside the matrix at its zero-Doppler time without squint
        correction; with no squint the axes are those of ``data``.

    Raises
    ------
    ValueError
        If the range or azimuth axis is not in the time domain, the data are squint-corrected,
        ``region`` or ``window`` is unknown, ``patch_size`` < 16, ``interpolation_taps`` is odd
        or < 2, ``interpolation_beta`` or ``kaiser_beta`` < 0, the phased array is invalid or the
        geometry is invalid.
        On the ground grid also: the chirp is missing, the sub-aperture holds no pulse of the
        arc, or the image would hold more than ``sample_limit`` pixels.
    """
    if data.range.domain != "time":
        raise ValueError(f"backprojection needs range time data, got range {data.range.domain}.")
    if data.azimuth.domain != "time":
        raise ValueError(
            f"backprojection needs azimuth time data, got azimuth {data.azimuth.domain}."
        )
    if data.squint_corrected:
        raise ValueError(
            "backprojection does not take squint-corrected data; "
            "connect it before the Squint correction."
        )
    if region not in BACKPROJECTION_REGIONS:
        raise ValueError(f"region must be one of {BACKPROJECTION_REGIONS}, got {region!r}.")
    if not 16 <= patch_size <= 512:
        raise ValueError(f"patch_size must be in [16, 512], got {patch_size}.")
    if interpolation_taps < 2 or interpolation_taps % 2:
        raise ValueError(f"interpolation_taps must be even and >= 2, got {interpolation_taps}.")
    if interpolation_beta < 0:
        raise ValueError(f"interpolation_beta must be >= 0, got {interpolation_beta}.")
    window_args = {
        "kaiser_beta": kaiser_beta,
        "taylor_nbar": taylor_nbar,
        "taylor_sidelobe_level": taylor_sidelobe_level,
    }
    if grid == "ground":
        return _ground_backprojection(
            data,
            platform,
            antenna,
            targets,
            trajectory,
            chirp,
            sample_limit,
            window=window,
            window_args=window_args,
            region=region,
            patch_size=patch_size,
            interpolation_taps=interpolation_taps,
            interpolation_beta=interpolation_beta,
            subaperture_center=subaperture_center,
            subaperture_span=subaperture_span,
            focus_height=focus_height,
            pixel_spacing=pixel_spacing,
            progress=progress,
        )
    lam = wavelength(antenna.carrier_frequency)
    az = azimuth_beam(antenna, lam)
    prf = data.azimuth.rate
    # The SNR loss is taken at the scene-centre R0; this also validates the window.
    loss = scene_centre_azimuth_loss(platform, lam, az, prf, window, window_args)
    r0 = bin_closest_ranges(
        data, "per_bin", platform.altitude, platform.look_angle, platform.squint
    )
    # The image is on the zero-Doppler grid: its azimuth axis starts later than the input's by
    # the beam-centre crossing time of the scene-centre range, so squinted targets focus inside it.
    scene_closest_range = closest_approach_range(platform.altitude, platform.look_angle)
    shift = round(
        -beam_center_crossing_time(scene_closest_range, platform.squint, platform.velocity) * prf
    )
    azimuth = replace(data.azimuth, first_index=data.azimuth.first_index + shift)
    need = _pixels_to_sum(replace(data, azimuth=azimuth), platform, targets, region, patch_size)
    out = np.zeros(data.data.shape, dtype=np.complex64)
    groups = _column_groups(need)
    total = sum((c1 - c0) * (t1 - t0) for c0, c1, tiles in groups for t0, t1 in tiles)
    done = 0
    for first_col, last_col, tiles in groups:
        geometry = _GroupGeometry(
            data, r0[first_col:last_col], platform, lam, az, prf, window, window_args
        )
        for first_row, last_row in tiles:
            for a in range(first_row, last_row):
                sums = geometry.sum_row(data, a, shift, lam, interpolation_taps, interpolation_beta)
                out[a, first_col:last_col] = np.where(need[a, first_col:last_col], sums, 0)
            done += (last_col - first_col) * (last_row - first_row)
            if progress is not None:
                progress(done / total)
    if progress is not None:
        progress(1.0)
    return replace(
        data,
        data=out,
        azimuth=azimuth,
        azimuth_snr_loss=(data.azimuth_snr_loss or 0.0) + loss,
        pixels_summed=total,
    )
