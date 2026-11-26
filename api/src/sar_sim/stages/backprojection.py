"""Back-projection block: time-domain azimuth focusing of range-compressed pulses, no FFT."""

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block
from sar_sim.core.quantity import field_param
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import Antenna, Platform, PointTarget
from sar_sim.primitives.echo.antenna import (
    PlaneBeam,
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
    doppler_beam_angle,
    exposure_time,
)
from sar_sim.primitives.geometry.beam import equivalent_length
from sar_sim.primitives.geometry.targets import (
    target_closest_range,
    target_position,
    zero_doppler_time,
)
from sar_sim.primitives.processing.backprojection import (
    backprojection_sum,
    sinc_interpolate_at,
)
from sar_sim.primitives.processing.correlation import replica_lags
from sar_sim.primitives.processing.snr_loss import matched_filter_snr_loss
from sar_sim.primitives.signal.chirp import instantaneous_frequency
from sar_sim.primitives.signal.window import (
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


@block(
    name="backprojection",
    title="Back-projection",
    category="azimuth",
    accepts=Domains("time", "time"),
    produces=Domains(None, None),
    scenario=("platform", "antenna", "targets"),
    chunk="matrix",
    straight_track=True,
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
    *,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
    region: str = "targets",
    patch_size: int = 128,
    interpolation_taps: int = 8,
    interpolation_beta: float = 2.5,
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
    lam = wavelength(antenna.carrier_frequency)
    az = azimuth_beam(antenna, lam)
    prf = data.azimuth.rate
    window_args = {
        "kaiser_beta": kaiser_beta,
        "taylor_nbar": taylor_nbar,
        "taylor_sidelobe_level": taylor_sidelobe_level,
    }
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
