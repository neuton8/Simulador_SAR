"""Point-target analysis block: quality of every focused point target of the scenario."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block
from sar_sim.core.registry import Param, Step, stage
from sar_sim.primitives.echo.antenna import plane_beam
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
from sar_sim.primitives.processing.squint import squint_corrected_position
from sar_sim.primitives.quality.chip import (
    azimuth_demodulation,
    interpolated_chip_2d,
    peak_index,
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
from sar_sim.primitives.signal.parameters import resolution_3db

SEARCH_RADIUS = 32  # samples searched on each side of the expected position, per axis


@dataclass(frozen=True, eq=False)
class TargetQuality:
    """Quality of one focused point target; measured fields are None when not measurable."""

    index: int  # position in the scenario target list (0-based)
    expected_along_track: (
        float  # x where the target should focus (m): x, or x_w on squint-corrected data
    )
    expected_range: float  # R_0, or R_w on squint-corrected data (m)
    error: str | None = None  # why the target could not be analysed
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


def _analyse_target(
    index: int,
    target: tuple[float, float, float],
    data: ProcessingData,
    scene_ground_range: float,
    altitude: float,
    velocity: float,
    squint: float,
    scene_closest_range: float,
    centroid: float,
    chip_size: int,
    upsample_factor: int,
    main_lobe_factor: float,
) -> TargetQuality:
    """Locate one target in the image and measure it."""
    dx, dy, _ = target
    x, y = (float(v) for v in target_position(dx, dy, scene_ground_range)[:2])
    r0 = target_closest_range(altitude, y)
    if data.squint_corrected:
        # The target focuses at its beam-centre crossing (squint_correction block upstream).
        x, r0 = squint_corrected_position(x, r0, scene_closest_range, squint)
    eta = zero_doppler_time(x, velocity)
    row = round(float(sample_index(eta, data.azimuth.first_index, data.azimuth.rate)))
    col = round(float(sample_index(two_way_delay(r0), data.range.first_index, data.range.rate)))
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
    sub = azimuth_demodulation(
        data.data[a0 : a0 + chip_size, b0 : b0 + chip_size], eta_sub, centroid
    )
    axis_az, axis_rg, chip = interpolated_chip_2d(
        along_track_position(eta_sub, velocity),
        slant_range_of_delay(tau_sub),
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
    return TargetQuality(
        index,
        x,
        r0,
        error=None,
        peak_along_track=x_peak,
        peak_range=r_peak,
        azimuth_error=x_peak - x,
        range_error=r_peak - r0,
        peak_magnitude=peak_magnitude(chip),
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
        chip_along_track=axis_az,
        chip_range=axis_rg,
        chip=chip,
        cut_azimuth=cut_az,
        cut_range=cut_rg,
    )


@block(
    name="point_target_analysis_2d",
    title="Point-target analysis",
    category="analysis",
    accepts=Domains("time", "time"),
    produces=Domains(None, None),
    scenario=(
        "altitude",
        "look_angle",
        "squint",
        "velocity",
        "carrier_frequency",
        "antenna_length",
        "pulse_duration",
        "chirp_rate",
        "targets",
        "beam_pattern",
        "array",
    ),
    chunk="whole",
)
@stage(
    name="point_target_analysis_2d",
    title="Point-target analysis (2D)",
    params=[
        Param("altitude", unit="m", symbol="H"),
        Param("look_angle", unit="rad", symbol="\\theta_l"),
        Param("squint", unit="rad", symbol="\\theta_{r,c}"),
        Param("velocity", unit="m/s", symbol="V_r"),
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
        Param("antenna_length", unit="m", symbol="L_a"),
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
        Param("chip_size", unit="samples", symbol="M"),
        Param("upsample_factor", unit="", symbol="U"),
        Param("main_lobe_factor", unit="", symbol="\\alpha"),
        Param("beam_pattern", unit="", description="sinc2 (ideal aperture) or array"),
        Param(
            "array",
            unit="",
            description="phased-array planes (azimuth, elevation) when beam_pattern is 'array'",
        ),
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
    ),
)
def point_target_analysis_2d(
    data: ProcessingData,
    altitude: float,
    look_angle: float,
    squint: float,
    velocity: float,
    carrier_frequency: float,
    antenna_length: float,
    pulse_duration: float,
    chirp_rate: float,
    targets: Sequence[tuple[float, float, float]],
    chip_size: int = 32,
    upsample_factor: int = 16,
    main_lobe_factor: float = 2.8,
    beam_pattern: str = "sinc2",
    array: Mapping[str, Any] | None = None,
) -> PointTargetReport:
    """Find every scenario target in a focused image and measure its quality.

    For each target: the interpolated chip, the cuts through the peak, IRW, PSLR and ISLR per
    axis, the 2D ISLR and the position error.

    Parameters
    ----------
    data : ProcessingData
        Focused image, time domain on both axes.
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.
    antenna_length : float
        Antenna length L_a in meters, > 0 (for a phased array, its equivalent length
        ``0.886 lambda / theta_3dB`` sets the unweighted azimuth resolution).
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Signed chirp rate K in Hz/s, nonzero.
    targets : sequence of tuple of float
        ``(along_track_offset, cross_track_offset, amplitude)`` of each target, as in the
        scenario.
    chip_size : int, default 32
        Chip side M in samples, >= 4.
    upsample_factor : int, default 16
        Chip upsampling factor U, >= 1.
    main_lobe_factor : float, default 2.8
        ISLR main-lobe width as a multiple of the IRW, > 0.
    beam_pattern : str, default "sinc2"
        ``"sinc2"`` (ideal aperture) or ``"array"`` (phased array).
    array : mapping, optional
        ``{"azimuth": plane, "elevation": plane}`` of the phased array, required when
        ``beam_pattern`` is ``"array"``; only the azimuth plane is used.

    Returns
    -------
    PointTargetReport
        The unweighted resolutions and one :class:`TargetQuality` per target.

    Raises
    ------
    ValueError
        If an axis of ``data`` is not in the time domain, there is no target, an argument is
        out of range, ``beam_pattern`` is unknown, ``array`` does not match it or the geometry
        is invalid.
    """
    if data.range.domain != "time":
        raise ValueError(
            f"point_target_analysis_2d needs range time data, got range {data.range.domain}."
        )
    if data.azimuth.domain != "time":
        raise ValueError(
            f"point_target_analysis_2d needs azimuth time data, got azimuth {data.azimuth.domain}."
        )
    if not targets:
        raise ValueError("At least one target is required.")
    if chip_size < 4:
        raise ValueError(f"chip_size must be >= 4, got {chip_size}.")
    if upsample_factor < 1:
        raise ValueError(f"upsample_factor must be >= 1, got {upsample_factor}.")
    if main_lobe_factor <= 0:
        raise ValueError(f"main_lobe_factor must be > 0, got {main_lobe_factor}.")
    lam = wavelength(carrier_frequency)
    az = plane_beam(beam_pattern, lam, antenna_length, None if array is None else array["azimuth"])
    centroid = 0.0 if data.squint_corrected else doppler_centroid(velocity, squint, lam)
    scene_ground_range = ground_range(altitude, look_angle)
    scene_closest_range = closest_approach_range(altitude, look_angle)
    quality = tuple(
        _analyse_target(
            i,
            target,
            data,
            scene_ground_range,
            altitude,
            velocity,
            squint,
            scene_closest_range,
            centroid,
            chip_size,
            upsample_factor,
            main_lobe_factor,
        )
        for i, target in enumerate(targets)
    )
    return PointTargetReport(
        slant_range_resolution(resolution_3db(pulse_duration, chirp_rate)),
        azimuth_resolution(az.equivalent_length),
        quality,
    )
