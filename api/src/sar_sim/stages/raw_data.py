"""Raw data stage: demodulated baseband echo of point targets over one flight (stop-and-go)."""

import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np
import scipy.fft

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, block
from sar_sim.core.registry import Param, Step, stage
from sar_sim.primitives.echo.antenna import (
    antenna_directivity,
    antenna_planes,
    beam_angles,
    evaluate_plane,
    main_lobe_interval,
    sinc_beam_pattern,
    sinc_support_angle,
    two_way_pattern,
)
from sar_sim.primitives.echo.array import aperture_directivity, array_beam_pattern, array_main_lobe
from sar_sim.primitives.echo.noise import (
    MAX_NOISE_SEED,
    NOISE_DISTRIBUTIONS,
    NOISE_MODELS,
    complex_gaussian_noise,
    ideal_receiver_filter,
)
from sar_sim.primitives.echo.radiometry import (
    image_snr,
    pulse_snr,
    received_power,
    system_noise_temperature,
    thermal_noise_power,
    two_way_atmospheric_loss,
)
from sar_sim.primitives.echo.raw_data import point_target_echo
from sar_sim.primitives.echo.sampling import (
    flight_pulse_window,
    pulse_support,
    pulse_window,
    range_gate,
    sample_times,
)
from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    beam_center_range,
    ground_range,
    platform_position,
    range_equation,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import azimuth_samples, doppler_centroid, exposure_time
from sar_sim.primitives.geometry.beam import beam_edge_angles, beamwidth, equivalent_length
from sar_sim.primitives.geometry.swath import receive_window, samples_in_window
from sar_sim.primitives.geometry.targets import (
    relative_slow_time,
    target_closest_range,
    target_position,
    zero_doppler_time,
)
from sar_sim.primitives.processing.presum import presum_filter, presum_lines, presum_window
from sar_sim.primitives.signal.chirp import chirp
from sar_sim.primitives.signal.parameters import bandwidth, time_bandwidth_product
from sar_sim.stages.link_budget import (
    DEFAULT_ANTENNA_TEMPERATURE,
    DEFAULT_ATMOSPHERIC_ATTENUATION,
    DEFAULT_NOISE_FIGURE,
    DEFAULT_SYSTEM_LOSS,
    DEFAULT_TRANSMIT_POWER,
    RADIOMETRIES,
)

MAX_TARGETS = 16
MAX_RAW_SAMPLES = 2**24
MAX_PRESUM = 16
PRESUM_HALF_LENGTH = 16  # D: half length of the presum filter in presummed pulses
PRESUM_KAISER_BETA = 8.0
PRESUM_CHUNK_SAMPLES = 2**22  # full-rate samples simulated per chunk
MAX_PRESUM_INPUT_SAMPLES = 2**27  # full-rate grid streamed through the presum
NOISE_CHUNK_SAMPLES = 2**20  # noise samples drawn and filtered at once

RADIOMETRY_PARAMS: tuple[Param, ...] = (
    Param("radiometry", unit="", description="normalized (unitless A_0) or radar_equation"),
    Param("target_rcs", unit="m^2", symbol="\\sigma", description="RCS of each target"),
    Param("transmit_power", unit="W", symbol="P_t", description="peak transmit power"),
    Param("system_loss", unit="dB", symbol="L_s", description="system loss"),
    Param(
        "atmospheric_attenuation",
        unit="dB/m",
        symbol="\\alpha",
        description="one-way specific attenuation of the medium",
    ),
    Param("noise_figure", unit="dB", symbol="F", description="receiver noise figure"),
    Param(
        "antenna_temperature",
        unit="K",
        symbol="T_{ant}",
        description="antenna noise temperature",
    ),
)

NOISE_PARAMS: tuple[Param, ...] = (
    Param(
        "noise", unit="", description="receiver noise distribution, or none (radar_equation only)"
    ),
    Param(
        "noise_seed",
        unit="",
        description="seed of the receiver noise; pulse n draws from (seed, n)",
    ),
)

RAW_DATA_STEPS: tuple[Step, ...] = (
    Step(
        title="Place the targets",
        text=(
            r"Each point target sits on flat ground at "
            r"$\mathbf{T}_i = (\Delta x_i,\ G + \Delta y_i,\ 0)$, offset from the scene "
            r"centre. Its closest-approach range is $R_0 = \sqrt{H^2 + y^2}$ and it crosses "
            r"zero Doppler at $\eta_{ca} = x/V_r$."
        ),
        primitives=(target_position, target_closest_range, zero_doppler_time),
    ),
    Step(
        title="Check the elevation beam",
        text=(
            r"A target must lie between the near and far edges of the footprint, the 3 dB "
            r"elevation edges $\theta_l \mp \theta_{el}/2$ (otherwise it is rejected). On a "
            r"straight track its elevation angle $\theta_{el} = \arctan(y/H) - \theta_l$ "
            r"never changes, so it keeps the fixed weight $p_{el}^2(\theta_{el})$, from 1 at "
            r"the beam centre to 0.5 at the edges."
        ),
        primitives=(beam_edge_angles, ground_range, beam_angles, sinc_beam_pattern),
    ),
    Step(
        title="Fire the pulses while the platform moves",
        text=(
            r"Pulses leave at $\eta'_n = n/\mathrm{PRF}$ with the platform at "
            r"$(V_r\eta'_n,\ 0,\ H)$, so it advances $V_r/\mathrm{PRF}$ between pulses "
            r"(0.42 m in the default scene). Only the pulses that see a target inside the "
            r"azimuth main lobe are simulated. With the Auto flight the matrix spans the union "
            r"of the targets' main lobes; a manual flight keeps only the pulses fired while the "
            r"platform is between $x_a$ and $x_b$, so a target it cuts loses part of its "
            r"synthetic aperture and its azimuth resolution coarsens."
        ),
        equation=(
            r"\eta'_{a,b} = \eta_{ca} - \frac{R_0}{V_r}"
            r"\tan\left(\theta_{r,c} \pm \theta_{s}\right)"
        ),
        primitives=(
            main_lobe_interval,
            pulse_window,
            flight_pulse_window,
            platform_position,
            sample_times,
        ),
    ),
    Step(
        title="Stop-and-go",
        text=(
            r"While one pulse travels to the target and back ($2R/c \approx 200\ \mu s$ in "
            r"the default scene) the platform is treated as frozen, then it jumps to its "
            r"position for the next pulse. In reality it moves about 5 cm per round trip; "
            r"the effect is a constant azimuth shift of about 2.5 cm (1/20 of the azimuth "
            r"resolution) and no defocus."
        ),
    ),
    Step(
        title="Range to the target at each pulse",
        text=(
            r"With $\eta = \eta' - \eta_{ca}$ the slant range follows the hyperbola "
            r"$R(\eta) = \sqrt{R_0^2 + V_r^2\eta^2}$. Its change over the illumination is "
            r"the range cell migration: the curved band in the magnitude image."
        ),
        primitives=(relative_slow_time, range_equation),
    ),
    Step(
        title="Azimuth beam weight",
        text=(
            r"As the platform passes, the angle from the beam centre "
            r"$\theta_{az} = \arctan\frac{x - V_r\eta'}{\sqrt{H^2 + y^2}} - \theta_{r,c}$ "
            r"sweeps across the beam. The two-way weight $w = p_{az}^2\,p_{el}^2$ fades the "
            r"target in and out (sinc², main lobe only)."
        ),
        primitives=(beam_angles, sinc_beam_pattern, two_way_pattern),
    ),
    Step(
        title="Delay a copy of the transmitted pulse",
        text=(
            r"The echo arrives $\tau_d = 2R(\eta)/c$ after transmission. A copy of the "
            r"chirp, $\mathrm{rect}\left(\frac{\tau - \tau_d}{T}\right)"
            r"e^{j\pi K(\tau - \tau_d)^2}$, is written into range line $n$ starting at "
            r"$\tau_d$. It is evaluated at the exact sample times, so fractional-sample "
            r"delays are exact."
        ),
        primitives=(pulse_support, chirp),
    ),
    Step(
        title="Carrier phase left by demodulation",
        text=(
            r"Removing the carrier leaves the phase $e^{-j4\pi f_0 R(\eta)/c}$, which turns "
            r"by $4\pi/\lambda$ radians per metre of range. This phase history is the "
            r"azimuth chirp (Doppler) that azimuth compression will focus; delayed copies "
            r"alone would show the migration but give no azimuth resolution."
        ),
        primitives=(point_target_echo,),
    ),
    Step(
        title="One target's echo",
        text=(
            r"Together, each target contributes the demodulated baseband echo of handout "
            r"eq. (5.41), scaled by its amplitude $A_0$:"
        ),
        equation=(
            r"s_0(\tau, \eta) = A_0\,w\,\mathrm{rect}\left(\frac{\tau - 2R(\eta)/c}{T}\right)"
            r" e^{-j4\pi f_0 R(\eta)/c}\,e^{j\pi K\left(\tau - 2R(\eta)/c\right)^{2}}"
        ),
        primitives=(point_target_echo,),
    ),
    Step(
        title="Amplitude: unitless or radar equation",
        text=(
            r"In the normalized radiometry the amplitude is the unitless $A_0$ of the target. "
            r"In the radar-equation radiometry it is $\sqrt{P_r}$ at each pulse, in "
            r"$\sqrt{\mathrm{W}}$ at the receiver input, with $G$ the antenna directivity, "
            r"$\sigma$ the RCS of the target, $L_s$ the system loss and "
            r"$L_{atm} = 10^{2\alpha R/10}$ the two-way loss of the medium. The two-way field "
            r"pattern $w$ stays outside the root."
        ),
        equation=(
            r"A(\eta) = \sqrt{\frac{P_t\,G^{2}\,\lambda^{2}\,\sigma}"
            r"{(4\pi)^{3}\,R(\eta)^{4}\,L_s\,L_{atm}(R(\eta))}}"
        ),
        primitives=(received_power, two_way_atmospheric_loss),
    ),
    Step(
        title="Assemble the raw matrix",
        text=(
            r"The echoes of all targets add up in one complex matrix: rows are pulses (slow "
            r"time $\eta'$), columns are range samples (fast time $\tau$). The range gate "
            r"runs from the earliest to the latest echo. The Raw data block builds the "
            r"whole matrix (at most $2^{24}$ samples, counted after the optional presum) and "
            r"the canvas shows it in dB, decimated by block maximum to at most 1024 pixels per "
            r"axis."
        ),
        equation=(
            r"s(\tau, \eta') = \sum_i s_{0,i}(\tau,\ \eta' - \eta_{ca,i}), \qquad "
            r"m_0 = \left\lfloor\left(\frac{2R_{min}}{c} - \frac{T}{2}\right)f_s\right\rfloor"
        ),
        primitives=(range_gate, sample_times, pulse_support),
    ),
    Step(
        title="Receiver noise (optional)",
        text=(
            r"In the radar-equation radiometry the receiver can add thermal noise to every "
            r"recorded sample. Each pulse $n$ draws $L$ white complex samples $w_n$ of unit power "
            r"(complex circular Gaussian by default) from its own generator, seeded by $(s, n)$, "
            r"so a pulse gets the same noise in any chunk, with or without presum. An ideal "
            r"receiver filter keeps $|f| \le B/2$ with $B = |K|T$, and the result is scaled to "
            r"the noise power $N = k\,T_{sys}\,B$ of the link budget, so one pulse has "
            r"$\mathrm{SNR}_{in} = P_r/N$. The filter acts on the noise only, and the noise is "
            r"added before the presum."
        ),
        equation=(
            r"s(\tau_m, \eta'_n) = \sum_i s_{0,i}(\tau_m, \eta'_n) + \sqrt{N}\,n_{B,n}[m], \qquad "
            r"n_{B,n} = \sqrt{\tfrac{L}{L_B}}\,\mathcal{F}^{-1}\{H\,\mathcal{F}\{w_n\}\}"
        ),
        primitives=(
            complex_gaussian_noise,
            ideal_receiver_filter,
            system_noise_temperature,
            thermal_noise_power,
        ),
    ),
)


PRESUM_STEP = Step(
    title="Presum (optional)",
    text=(
        r"With a presum factor $k > 1$ the pulses are low-pass filtered in slow time around "
        r"the Doppler centroid $f_{\eta_c}$ and only every $k$-th one is kept, so the matrix "
        r"has $k$ times fewer rows and its rate is $\mathrm{PRF}/k$. The filter is a "
        r"Kaiser-windowed sinc ($D = 16$, $\beta = 8$) with unit gain at $f_{\eta_c}$ and its "
        r"cut-off at $\mathrm{PRF}/(2k)$: flat over the Doppler band, it removes what would "
        r"alias. Keep $\mathrm{PRF}/k$ above the Doppler bandwidth "
        r"($\approx 0.886 \cdot 2V_r/L_a$). The pulses are simulated in chunks, so the "
        r"full-rate matrix is never stored."
    ),
    equation=(
        r"s_k(\tau, q) = \sum_{m=-Dk}^{Dk} h[m]\, s(\tau, \eta'_{kq-m}), \qquad "
        r"\eta'_{kq} = \frac{kq}{\mathrm{PRF}}"
    ),
    primitives=(doppler_centroid, presum_filter, presum_window, presum_lines),
)


@stage(
    name="raw_data_grid",
    title="Raw data grid",
    params=[
        Param("altitude", unit="m", symbol="H"),
        Param("look_angle", unit="rad", symbol="\\theta_l"),
        Param("squint", unit="rad", symbol="\\theta_{r,c}"),
        Param("velocity", unit="m/s", symbol="V_r"),
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
        Param("antenna_length", unit="m", symbol="L_a"),
        Param("antenna_height", unit="m", symbol="W_a"),
        Param("prf", unit="Hz", symbol="\\mathrm{PRF}"),
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("sampling_rate", unit="Hz", symbol="f_s"),
        Param("beam_pattern", unit="", description="sinc2 (ideal aperture) or array"),
        Param(
            "array",
            unit="",
            description="phased-array planes (azimuth, elevation) when beam_pattern is 'array'",
        ),
        Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
        Param(
            "flight_start",
            unit="m",
            symbol="x_a",
            description="platform x where recording starts (None = auto)",
        ),
        Param(
            "flight_stop",
            unit="m",
            symbol="x_b",
            description="platform x where recording stops (None = auto)",
        ),
        *RADIOMETRY_PARAMS,
    ],
    primitives=[
        wavelength,
        beamwidth,
        beam_edge_angles,
        ground_range,
        receive_window,
        samples_in_window,
        target_position,
        target_closest_range,
        zero_doppler_time,
        beam_center_crossing_time,
        beam_angles,
        sinc_beam_pattern,
        two_way_pattern,
        sinc_support_angle,
        array_beam_pattern,
        array_main_lobe,
        equivalent_length,
        main_lobe_interval,
        pulse_window,
        flight_pulse_window,
        platform_position,
        sample_times,
        relative_slow_time,
        range_equation,
        range_gate,
        aperture_directivity,
        beam_center_range,
        system_noise_temperature,
        thermal_noise_power,
        bandwidth,
        time_bandwidth_product,
        exposure_time,
        azimuth_samples,
        pulse_snr,
        image_snr,
    ],
)
def raw_data_grid(
    altitude: float,
    look_angle: float,
    squint: float,
    velocity: float,
    carrier_frequency: float,
    antenna_length: float,
    antenna_height: float,
    prf: float,
    pulse_duration: float,
    chirp_rate: float,
    sampling_rate: float,
    targets: Sequence[tuple[float, float, float]],
    beam_pattern: str = "sinc2",
    flight_start: float | None = None,
    flight_stop: float | None = None,
    array: Mapping[str, Any] | None = None,
    radiometry: str = "normalized",
    target_rcs: Sequence[float] | None = None,
    transmit_power: float = DEFAULT_TRANSMIT_POWER,
    system_loss: float = DEFAULT_SYSTEM_LOSS,
    atmospheric_attenuation: float = DEFAULT_ATMOSPHERIC_ATTENUATION,
    noise_figure: float = DEFAULT_NOISE_FIGURE,
    antenna_temperature: float = DEFAULT_ANTENNA_TEMPERATURE,
) -> dict[str, np.ndarray | str | float | int]:
    """Size the raw data of point targets and check them, without computing any sample.

    Pulses are at ``n / PRF`` (absolute slow time eta', zero at x = 0) over the union of the
    targets' azimuth main lobes, or over the pulses fired between ``flight_start`` and
    ``flight_stop``, and range samples at ``m / f_s`` from the earliest to the latest echo.
    Each target's illumination is evaluated on its own pulses only, inside the flight.

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians; positive looks forward.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.
    antenna_length : float
        Azimuth antenna length L_a in meters, > 0.
    antenna_height : float
        Elevation antenna dimension W_a in meters, > 0.
    prf : float
        Pulse repetition frequency in Hz, > 0.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Signed chirp rate K in Hz/s, nonzero.
    sampling_rate : float
        Complex range sampling rate f_s in Hz, > 0.
    targets : sequence of tuple of float
        ``(along_track_offset, cross_track_offset, amplitude)`` of each target in meters,
        meters and amplitude > 0, offsets from the scene centre ``(0, G)``. Between 1 and
        ``MAX_TARGETS`` targets.
    beam_pattern : str, default "sinc2"
        Name of the one-way beam pattern, one of ``BEAM_PATTERNS``.
    flight_start : float or None, default None
        Platform along-track position in meters where recording starts.
    flight_stop : float or None, default None
        Platform along-track position in meters where recording stops. Both None (Auto) record
        the union of the targets' main lobes.
    array : mapping, optional
        ``{"azimuth": plane, "elevation": plane}`` of the phased array, required when
        ``beam_pattern`` is ``"array"`` (each plane as in ``plane_beam``); the main lobe of its
        measured pattern sets the illuminated pulses.
    radiometry : str, default "normalized"
        One of ``RADIOMETRIES``: ``"normalized"`` (unitless amplitude A_0 per target) or
        ``"radar_equation"`` (amplitude sqrt(P_r) in sqrt(W) at the receiver input).
    target_rcs : sequence of float or None, default None
        Radar cross section sigma of each target in m^2; required (one per target, finite and
        > 0) by ``"radar_equation"``, ignored by the amplitude in ``"normalized"``.
    transmit_power : float, default DEFAULT_TRANSMIT_POWER
        Peak transmit power P_t in W, > 0.
    system_loss : float, default DEFAULT_SYSTEM_LOSS
        System loss L_s in dB, >= 0.
    atmospheric_attenuation : float, default DEFAULT_ATMOSPHERIC_ATTENUATION
        One-way specific attenuation alpha of the medium in dB/m, >= 0.
    noise_figure : float, default DEFAULT_NOISE_FIGURE
        Receiver noise figure F in dB, >= 0.
    antenna_temperature : float, default DEFAULT_ANTENNA_TEMPERATURE
        Antenna noise temperature T_ant in K, >= 0. The five radiometric arguments above are
        used by ``"radar_equation"`` only.

    Returns
    -------
    dict
        Integers ``first_pulse``, ``num_pulses``, ``first_sample``, ``num_samples``,
        ``max_samples`` (samples that fit in the receive window); ``wavelength`` (m),
        ``scene_ground_range`` (G, m), ``azimuth_beamwidth`` and ``elevation_beamwidth`` (rad);
        per-target arrays of shape (n_targets,): ``target_along_track`` (x, m),
        ``target_ground_range`` (y, m), ``target_amplitude``, ``target_closest_range`` (m),
        ``target_zero_doppler_time`` (s), ``target_beam_center_time`` (eta_c relative to zero
        Doppler, s), ``target_elevation_angle`` (rad), ``target_elevation_weight`` (p_el
        squared), ``target_elevation_pattern`` (one-way p_el), the integers
        ``target_first_pulse`` and ``target_num_pulses`` of each target's own pulse window
        (clipped to the flight), ``target_illumination_start`` and ``target_illumination_end``
        (platform x that sees the target in the azimuth main lobe, m) and
        ``target_aperture_fraction`` (lit pulses inside the flight over those of the whole main
        lobe); ``flight_start`` and ``flight_stop`` (the recorded interval, m) and
        ``auto_flight_start`` and ``auto_flight_stop`` (the union of the main lobes, m);
        ``radiometry`` (str) and ``antenna_gain`` (the directivity G in dBi, both radiometries);
        ``noise_power`` (N = k T_sys B in W in ``"radar_equation"``, NaN otherwise);
        per target ``target_rcs`` (m^2, NaN when not given) and, in ``"radar_equation"`` only
        (NaN otherwise), ``target_received_power`` (W, at the target's beam centre, with its
        elevation weight), ``target_snr_in`` (dB, one pulse before compression) and
        ``target_image_snr`` (dB, ideal, adding the range and azimuth gains).

    Raises
    ------
    ValueError
        If an argument is invalid, ``beam_pattern`` or ``radiometry`` is unknown, a
        ``"radar_equation"`` target has no valid RCS, there is no target or more
        than ``MAX_TARGETS``, a target lies outside the near/far edges of the footprint or is
        not illuminated, only one flight bound is set, the flight holds no pulse, a target has
        no lit pulse inside it, or the echoes span more range samples than the receive window
        holds.
    """
    if radiometry not in RADIOMETRIES:
        raise ValueError(f"radiometry must be one of {RADIOMETRIES}, got {radiometry!r}.")
    radar = radiometry == "radar_equation"
    lam = wavelength(carrier_frequency)
    az, el = antenna_planes(beam_pattern, lam, antenna_length, antenna_height, array)
    az_bw, el_bw, az_s = az.beamwidth, el.beamwidth, az.support
    gain = antenna_directivity(az, el)
    near_angle, far_angle = beam_edge_angles(look_angle, el_bw)
    g0 = ground_range(altitude, look_angle)
    near_ground = ground_range(altitude, near_angle)
    far_ground = ground_range(altitude, far_angle)
    max_samples = samples_in_window(receive_window(prf, pulse_duration), sampling_rate)

    if not targets:
        raise ValueError("At least one target is required.")
    if len(targets) > MAX_TARGETS:
        raise ValueError(f"At most {MAX_TARGETS} targets, got {len(targets)}.")
    if radar:
        if target_rcs is None or len(target_rcs) != len(targets):
            raise ValueError(
                "target_rcs must hold one RCS per target in the radar_equation radiometry."
            )
        for i, sigma in enumerate(target_rcs, start=1):
            if not math.isfinite(sigma) or sigma <= 0:
                raise ValueError(f"Target {i} RCS must be finite and > 0, got {sigma}.")
        # The noise band and the processing gains do not depend on the target.
        noise = thermal_noise_power(
            system_noise_temperature(antenna_temperature, noise_figure),
            bandwidth(pulse_duration, chirp_rate),
        )
        tbp = time_bandwidth_product(pulse_duration, chirp_rate)
    manual = flight_start is not None or flight_stop is not None
    if manual and (flight_start is None or flight_stop is None):
        raise ValueError("Set both flight_start and flight_stop, or neither.")
    if manual:
        f_first, f_count = flight_pulse_window(flight_start, flight_stop, velocity, prf)
        if f_count < 1:
            raise ValueError(
                f"The flight from {flight_start:.1f} m to {flight_stop:.1f} m holds no pulse."
            )

    rows = []
    for i, (dx, dy, amplitude) in enumerate(targets, start=1):
        x, y = (float(v) for v in target_position(dx, dy, g0)[:2])
        if not near_ground <= y <= far_ground:
            raise ValueError(
                f"Target {i} at ground range {y:.1f} m lies outside the footprint "
                f"[{near_ground:.1f}, {far_ground:.1f}] m."
            )
        _, theta_el = beam_angles(x, y, 0.0, velocity, altitude, look_angle, squint)
        p_el = float(evaluate_plane(el, theta_el))
        r0 = target_closest_range(altitude, y)
        eta_ca = zero_doppler_time(x, velocity)
        eta_c = beam_center_crossing_time(r0, squint, velocity)
        start, end = main_lobe_interval(eta_ca, r0, velocity, squint, az_s)
        t_first, t_count = pulse_window(start, end, prf)
        t_slow = sample_times(np.arange(t_count), t_first, prf)
        theta_az, _ = beam_angles(x, y, t_slow, velocity, altitude, look_angle, squint)
        weight = two_way_pattern(evaluate_plane(az, theta_az), p_el)
        lit = weight > 0
        if not lit.any():
            raise ValueError(f"Target {i} is not illuminated by any pulse.")
        lit_full = int(np.count_nonzero(lit))
        if manual:
            pulses = t_first + np.arange(t_count)
            lit &= (pulses >= f_first) & (pulses < f_first + f_count)
            if not lit.any():
                raise ValueError(
                    f"Target {i} is not illuminated during the flight (x from "
                    f"{flight_start / 1e3:.3f} to {flight_stop / 1e3:.3f} km)."
                )
            lo = max(t_first, f_first)
            t_count = min(t_first + t_count, f_first + f_count) - lo
            t_first = lo
        r = range_equation(r0, velocity, relative_slow_time(t_slow[lit], eta_ca))
        sigma = float("nan") if target_rcs is None or i > len(target_rcs) else target_rcs[i - 1]
        p_r = snr_in = snr_img = float("nan")
        if radar:
            r_c = beam_center_range(r0, squint)
            # The two-way elevation weight p_el^2 scales the amplitude, so the power p_el^4.
            p_r = (
                received_power(
                    transmit_power,
                    10 ** (gain / 10),
                    lam,
                    sigma,
                    r_c,
                    10 ** (system_loss / 10),
                    two_way_atmospheric_loss(atmospheric_attenuation, r_c),
                )
                * p_el**4
            )
            snr_in = pulse_snr(p_r, noise)
            t_a = exposure_time(lam, r_c, az.equivalent_length, velocity, squint)
            snr_img = image_snr(snr_in, tbp, azimuth_samples(t_a, prf))
        rows.append(
            {
                "rcs": float(sigma),
                "received_power": p_r,
                "snr_in": snr_in,
                "image_snr": snr_img,
                "along_track": x,
                "ground_range": y,
                "amplitude": float(amplitude),
                "closest_range": r0,
                "zero_doppler_time": eta_ca,
                "beam_center_time": eta_c,
                "elevation_angle": float(theta_el),
                "elevation_weight": p_el**2,
                "elevation_pattern": p_el,
                "first_pulse": t_first,
                "num_pulses": t_count,
                "illumination_start": float(platform_position(start, velocity, altitude)[0]),
                "illumination_end": float(platform_position(end, velocity, altitude)[0]),
                "aperture_fraction": int(np.count_nonzero(lit)) / lit_full,
                "min_range": float(r.min()),
                "max_range": float(r.max()),
            }
        )

    auto_start = min(row["illumination_start"] for row in rows)
    auto_stop = max(row["illumination_end"] for row in rows)
    if manual:
        first_pulse, last_pulse = f_first, f_first + f_count
    else:
        first_pulse = min(row["first_pulse"] for row in rows)
        last_pulse = max(row["first_pulse"] + row["num_pulses"] for row in rows)
    first_sample, num_samples = range_gate(
        min(row["min_range"] for row in rows),
        max(row["max_range"] for row in rows),
        pulse_duration,
        sampling_rate,
    )
    if num_samples > max_samples:
        raise ValueError(
            f"The echoes span {num_samples} range samples but the receive window holds only "
            f"{max_samples}."
        )

    grid: dict[str, np.ndarray | float | int] = {
        "first_pulse": first_pulse,
        "num_pulses": last_pulse - first_pulse,
        "first_sample": first_sample,
        "num_samples": num_samples,
        "max_samples": max_samples,
        "wavelength": lam,
        "scene_ground_range": g0,
        "azimuth_beamwidth": az_bw,
        "elevation_beamwidth": el_bw,
        "flight_start": flight_start if manual else auto_start,
        "flight_stop": flight_stop if manual else auto_stop,
        "auto_flight_start": auto_start,
        "auto_flight_stop": auto_stop,
        "radiometry": radiometry,
        "antenna_gain": gain,
        "noise_power": noise if radar else float("nan"),
    }
    for key in (
        "along_track",
        "ground_range",
        "amplitude",
        "closest_range",
        "zero_doppler_time",
        "beam_center_time",
        "elevation_angle",
        "elevation_weight",
        "elevation_pattern",
        "first_pulse",
        "num_pulses",
        "illumination_start",
        "illumination_end",
        "aperture_fraction",
        "rcs",
        "received_power",
        "snr_in",
        "image_snr",
    ):
        grid[f"target_{key}"] = np.array([row[key] for row in rows])
    return grid


@stage(
    name="raw_data",
    title="Raw data",
    params=[
        Param("altitude", unit="m", symbol="H"),
        Param("look_angle", unit="rad", symbol="\\theta_l"),
        Param("squint", unit="rad", symbol="\\theta_{r,c}"),
        Param("velocity", unit="m/s", symbol="V_r"),
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
        Param("antenna_length", unit="m", symbol="L_a"),
        Param("antenna_height", unit="m", symbol="W_a"),
        Param("prf", unit="Hz", symbol="\\mathrm{PRF}"),
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("sampling_rate", unit="Hz", symbol="f_s"),
        Param("beam_pattern", unit="", description="sinc2 (ideal aperture) or array"),
        Param(
            "array",
            unit="",
            description="phased-array planes (azimuth, elevation) when beam_pattern is 'array'",
        ),
        Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
        Param(
            "flight_start",
            unit="m",
            symbol="x_a",
            description="platform x where recording starts (None = auto)",
        ),
        Param(
            "flight_stop",
            unit="m",
            symbol="x_b",
            description="platform x where recording stops (None = auto)",
        ),
        Param("pulse_rows", unit="", description="rows (pulse indices into the grid) to compute"),
        Param(
            "sample_grid",
            unit="",
            description="(start, stride, count) of the range columns to compute",
        ),
        *RADIOMETRY_PARAMS,
        *NOISE_PARAMS,
    ],
    primitives=[
        wavelength,
        beamwidth,
        beam_edge_angles,
        ground_range,
        receive_window,
        samples_in_window,
        target_position,
        target_closest_range,
        zero_doppler_time,
        beam_center_crossing_time,
        beam_angles,
        sinc_beam_pattern,
        two_way_pattern,
        sinc_support_angle,
        array_beam_pattern,
        array_main_lobe,
        equivalent_length,
        main_lobe_interval,
        pulse_window,
        flight_pulse_window,
        platform_position,
        sample_times,
        relative_slow_time,
        range_equation,
        range_gate,
        pulse_support,
        chirp,
        point_target_echo,
        received_power,
        two_way_atmospheric_loss,
        system_noise_temperature,
        thermal_noise_power,
        bandwidth,
        complex_gaussian_noise,
        ideal_receiver_filter,
    ],
    steps=RAW_DATA_STEPS,
)
def raw_data(
    altitude: float,
    look_angle: float,
    squint: float,
    velocity: float,
    carrier_frequency: float,
    antenna_length: float,
    antenna_height: float,
    prf: float,
    pulse_duration: float,
    chirp_rate: float,
    sampling_rate: float,
    targets: Sequence[tuple[float, float, float]],
    beam_pattern: str = "sinc2",
    flight_start: float | None = None,
    flight_stop: float | None = None,
    pulse_rows: np.ndarray | Sequence[int] | None = None,
    sample_grid: tuple[int, int, int] | None = None,
    array: Mapping[str, Any] | None = None,
    radiometry: str = "normalized",
    target_rcs: Sequence[float] | None = None,
    transmit_power: float = DEFAULT_TRANSMIT_POWER,
    system_loss: float = DEFAULT_SYSTEM_LOSS,
    atmospheric_attenuation: float = DEFAULT_ATMOSPHERIC_ATTENUATION,
    noise_figure: float = DEFAULT_NOISE_FIGURE,
    antenna_temperature: float = DEFAULT_ANTENNA_TEMPERATURE,
    noise: str = "none",
    noise_seed: int = 0,
) -> dict[str, np.ndarray | str | float | int | tuple[int, int, int]]:
    """Simulate the demodulated raw data of point targets (stop-and-go, handout eq. 5.41).

    The raw data of the scene is the sum of the echoes of its targets. Only the requested
    sub-grid is computed: the given pulses (rows of the grid of ``raw_data_grid``) and the
    range columns ``start + stride * j``; by default, the whole matrix.

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians; positive looks forward.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.
    antenna_length : float
        Azimuth antenna length L_a in meters, > 0.
    antenna_height : float
        Elevation antenna dimension W_a in meters, > 0.
    prf : float
        Pulse repetition frequency in Hz, > 0.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Signed chirp rate K in Hz/s, nonzero.
    sampling_rate : float
        Complex range sampling rate f_s in Hz, > 0.
    targets : sequence of tuple of float
        ``(along_track_offset, cross_track_offset, amplitude)`` of each target in meters,
        meters and amplitude > 0, offsets from the scene centre ``(0, G)``. Between 1 and
        ``MAX_TARGETS`` targets.
    beam_pattern : str, default "sinc2"
        Name of the one-way beam pattern, one of ``BEAM_PATTERNS``.
    flight_start : float or None, default None
        Platform along-track position in meters where recording starts.
    flight_stop : float or None, default None
        Platform along-track position in meters where recording stops. Both None (Auto) record
        the union of the targets' main lobes; see :func:`raw_data_grid`.
    pulse_rows : array_like of int or None, default None
        Rows to compute, as pulse indices into the grid, in ``[0, num_pulses)``; all when None.
    sample_grid : tuple of int or None, default None
        ``(start, stride, count)`` of the range columns to compute, with ``stride >= 1``,
        ``count >= 1`` and ``0 <= start < num_samples``; every column when None.
    array : mapping, optional
        The phased array, as in :func:`raw_data_grid`.
    radiometry, target_rcs, transmit_power, system_loss, atmospheric_attenuation : optional
        The radiometry and its link-budget arguments, as in :func:`raw_data_grid`. In
        ``"radar_equation"`` each target's amplitude is sqrt(P_r) at each pulse, in sqrt(W)
        at the receiver input (the two-way beam weight stays outside the root).
    noise_figure, antenna_temperature : optional
        As in :func:`raw_data_grid` (they set the SNR of the grid and the power of the receiver
        noise).
    noise : str, default "none"
        One of ``NOISE_MODELS``; a distribution adds thermal noise of power N per sample,
        band-limited to |f| <= B/2, in ``"radar_equation"`` only.
    noise_seed : int, default 0
        In [0, MAX_NOISE_SEED]; pulse n draws from ``pulse_generator(noise_seed, n)``.

    Returns
    -------
    dict
        Every key of ``raw_data_grid`` plus ``data`` complex64 (len(pulse_rows), count), rows =
        pulses and columns = range samples; ``slow_time`` (rows,) and ``fast_time`` (count,) in
        s; ``pulse_rows`` (int array) and ``sample_grid`` ``(start, stride, count)``.

    Raises
    ------
    ValueError
        For the errors of ``raw_data_grid``, if ``pulse_rows`` or ``sample_grid`` is invalid, if
        the requested sub-grid would exceed ``MAX_RAW_SAMPLES`` samples, if ``noise`` is not one
        of ``NOISE_MODELS``, if ``noise`` is not ``"none"`` outside ``"radar_equation"`` or if
        ``noise_seed`` is outside [0, MAX_NOISE_SEED].
    """
    if noise not in NOISE_MODELS:
        raise ValueError(f"noise must be one of {NOISE_MODELS}, got {noise!r}.")
    if noise != "none" and radiometry != "radar_equation":
        raise ValueError("Receiver noise needs the radar_equation radiometry; set noise to 'none'.")
    if not 0 <= noise_seed <= MAX_NOISE_SEED:
        raise ValueError(f"noise_seed must lie in [0, {MAX_NOISE_SEED}], got {noise_seed}.")
    radiometry_fields = dict(
        radiometry=radiometry,
        target_rcs=target_rcs,
        transmit_power=transmit_power,
        system_loss=system_loss,
        atmospheric_attenuation=atmospheric_attenuation,
        noise_figure=noise_figure,
        antenna_temperature=antenna_temperature,
    )
    grid = raw_data_grid(
        altitude,
        look_angle,
        squint,
        velocity,
        carrier_frequency,
        antenna_length,
        antenna_height,
        prf,
        pulse_duration,
        chirp_rate,
        sampling_rate,
        targets,
        beam_pattern,
        flight_start=flight_start,
        flight_stop=flight_stop,
        array=array,
        **radiometry_fields,
    )
    first_pulse = int(grid["first_pulse"])
    num_pulses = int(grid["num_pulses"])
    first_sample = int(grid["first_sample"])
    num_samples = int(grid["num_samples"])

    rows = np.arange(num_pulses) if pulse_rows is None else np.asarray(pulse_rows, dtype=np.int64)
    if rows.ndim != 1 or rows.size < 1:
        raise ValueError("pulse_rows must be a non-empty 1D array.")
    if rows.min() < 0 or rows.max() >= num_pulses:
        raise ValueError(f"pulse_rows must lie in [0, {num_pulses}).")
    start, stride, count = (0, 1, num_samples) if sample_grid is None else sample_grid
    if stride < 1:
        raise ValueError(f"The sample_grid stride must be >= 1, got {stride}.")
    if count < 1:
        raise ValueError(f"The sample_grid count must be >= 1, got {count}.")
    if not 0 <= start < num_samples:
        raise ValueError(f"The sample_grid start must lie in [0, {num_samples}), got {start}.")
    if rows.size * count > MAX_RAW_SAMPLES:
        raise ValueError(
            f"The requested raw data would hold {rows.size} x {count} samples; the limit is "
            f"{MAX_RAW_SAMPLES}. Request a window or a coarser grid."
        )

    az, _ = antenna_planes(
        beam_pattern, float(grid["wavelength"]), antenna_length, antenna_height, array
    )
    slow_time = sample_times(rows, first_pulse, prf)
    data = np.zeros((rows.size, count), dtype=np.complex64)
    for i in range(len(targets)):
        lo = int(grid["target_first_pulse"][i]) - first_pulse
        hi = lo + int(grid["target_num_pulses"][i])
        idx = np.flatnonzero((rows >= lo) & (rows < hi))
        if idx.size == 0:
            continue
        x = float(grid["target_along_track"][i])
        y = float(grid["target_ground_range"][i])
        theta_az, _ = beam_angles(x, y, slow_time[idx], velocity, altitude, look_angle, squint)
        weight = two_way_pattern(
            evaluate_plane(az, theta_az), float(grid["target_elevation_pattern"][i])
        )
        keep = weight > 0
        if not keep.any():
            continue
        idx, weight = idx[keep], weight[keep]
        r = range_equation(
            float(grid["target_closest_range"][i]),
            velocity,
            relative_slow_time(slow_time[idx], float(grid["target_zero_doppler_time"][i])),
        )
        columns = pulse_support(
            r, first_sample, pulse_duration, sampling_rate, grid_start=start, grid_stride=stride
        )
        j = (columns - start) // stride
        valid = (j >= 0) & (j < count) & (columns < num_samples)
        fast = sample_times(columns, first_sample, sampling_rate)
        if radiometry == "radar_equation":
            amplitude = np.sqrt(
                received_power(
                    transmit_power,
                    10 ** (float(grid["antenna_gain"]) / 10),
                    float(grid["wavelength"]),
                    float(grid["target_rcs"][i]),
                    r,
                    10 ** (system_loss / 10),
                    two_way_atmospheric_loss(atmospheric_attenuation, r),
                )
            )
        else:
            amplitude = float(grid["target_amplitude"][i])
        echo = point_target_echo(
            fast,
            r,
            weight,
            amplitude,
            pulse_duration,
            chirp_rate,
            carrier_frequency,
        )
        out_rows = np.broadcast_to(idx[:, None], columns.shape)
        # Columns are unique within a row, so fancy-index += adds every sample once.
        data[out_rows[valid], j[valid]] += echo[valid]

    if noise != "none":
        # Thermal noise over the whole range gate of each pulse, band-limited to |f| <= B/2.
        b = bandwidth(pulse_duration, chirp_rate)
        scale = math.sqrt(
            thermal_noise_power(system_noise_temperature(antenna_temperature, noise_figure), b)
        )
        length = scipy.fft.next_fast_len(num_samples)
        columns = start + stride * np.arange(count)
        inside = columns < num_samples
        step = max(1, NOISE_CHUNK_SAMPLES // length)
        for r0 in range(0, rows.size, step):
            white = NOISE_DISTRIBUTIONS[noise](
                noise_seed, first_pulse + rows[r0 : r0 + step], length
            )
            lines = ideal_receiver_filter(white, b, sampling_rate)
            data[r0 : r0 + step, inside] += scale * lines[:, columns[inside]]

    return {
        **grid,
        "data": data,
        "slow_time": slow_time,
        "fast_time": sample_times(start + stride * np.arange(count), first_sample, sampling_rate),
        "pulse_rows": rows,
        "sample_grid": (start, stride, count),
    }


RAW_DATA_FIELDS: tuple[str, ...] = (
    "altitude",
    "look_angle",
    "squint",
    "velocity",
    "carrier_frequency",
    "antenna_length",
    "antenna_height",
    "prf",
    "pulse_duration",
    "chirp_rate",
    "sampling_rate",
    "targets",
    "beam_pattern",
    "array",
    "flight_start",
    "flight_stop",
    "radiometry",
    "target_rcs",
    "transmit_power",
    "system_loss",
    "atmospheric_attenuation",
    "noise_figure",
    "antenna_temperature",
)


def _min_presum(
    first_pulse: int, num_pulses: int, num_samples: int, sample_limit: int
) -> int | None:
    """Smallest presum factor (2..MAX_PRESUM) whose output fits ``sample_limit``, or None."""
    for factor in range(2, MAX_PRESUM + 1):
        count = presum_window(first_pulse, num_pulses, factor)[1]
        if count >= 1 and count * num_samples <= sample_limit:
            return factor
    return None


def _cap_hint(factor: int | None, verb: str, manual_flight: bool) -> str:
    """How to bring an oversized raw matrix under the cap."""
    shrink = "shorten the flight" if manual_flight else "move the targets closer together"
    if factor is None:
        return f"Lower the PRF or {shrink}."
    return f"{verb} at least {factor}, lower the PRF or {shrink}."


def raw_output_rows(
    first_pulse: int,
    num_pulses: int,
    num_samples: int,
    presum: int,
    manual_flight: bool,
    sample_limit: int = MAX_RAW_SAMPLES,
    presum_input_limit: int = MAX_PRESUM_INPUT_SAMPLES,
) -> tuple[int, int]:
    """First output pulse and number of output pulses of the Raw data block.

    Parameters
    ----------
    first_pulse, num_pulses, num_samples : int
        Full-rate grid from :func:`raw_data_grid`.
    presum : int
        Azimuth presum factor k.
    manual_flight : bool
        True when the flight is set by hand (changes the hint of the cap error).
    sample_limit : int, default MAX_RAW_SAMPLES
        Most samples the block may output.
    presum_input_limit : int, default MAX_PRESUM_INPUT_SAMPLES
        Most full-rate samples the presum may stream (k > 1).

    Returns
    -------
    tuple of int
        ``(first_pulse, num_pulses)`` for k = 1, ``presum_window(first_pulse, num_pulses, k)``
        otherwise.

    Raises
    ------
    ValueError
        A presum outside ``[1, MAX_PRESUM]``, a full-rate grid over ``presum_input_limit``
        (k > 1), a presum that leaves no pulse, or an output over ``sample_limit``.
    """
    if not 1 <= presum <= MAX_PRESUM:
        raise ValueError(f"presum must lie in [1, {MAX_PRESUM}], got {presum}.")
    if presum == 1:
        if num_pulses * num_samples > sample_limit:
            raise ValueError(
                f"The raw data would hold {num_pulses} x {num_samples} samples; the limit is "
                f"{sample_limit}. "
                + _cap_hint(
                    _min_presum(first_pulse, num_pulses, num_samples, sample_limit),
                    "Set the presum factor of the Raw data block to",
                    manual_flight,
                )
            )
        return first_pulse, num_pulses
    if num_pulses * num_samples > presum_input_limit:
        raise ValueError(
            f"The raw data would hold {num_pulses} x {num_samples} samples before presumming; "
            f"the limit is {presum_input_limit}. Lower the PRF or "
            + ("shorten the flight." if manual_flight else "move the targets closer together.")
        )
    first_out, count = presum_window(first_pulse, num_pulses, presum)
    if count < 1:
        raise ValueError(f"The presum factor {presum} leaves no pulse of the {num_pulses}.")
    if count * num_samples > sample_limit:
        raise ValueError(
            f"The presummed raw data would hold {count} x {num_samples} samples; the limit is "
            f"{sample_limit}. "
            + _cap_hint(
                _min_presum(first_pulse, num_pulses, num_samples, sample_limit),
                "Raise the presum factor to",
                manual_flight,
            )
        )
    return first_out, count


@block(
    name="raw_data",
    title="Raw data",
    category="source",
    produces=Domains("time", "time"),
    scenario=(*RAW_DATA_FIELDS, "sample_limit", "presum_input_limit", "output_rows"),
    chunk="rows",
)
@stage(
    name="raw_data_source",
    title="Raw data",
    params=[
        Param("altitude", unit="m", symbol="H"),
        Param("look_angle", unit="rad", symbol="\\theta_l"),
        Param("squint", unit="rad", symbol="\\theta_{r,c}"),
        Param("velocity", unit="m/s", symbol="V_r"),
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
        Param("antenna_length", unit="m", symbol="L_a"),
        Param("antenna_height", unit="m", symbol="W_a"),
        Param("prf", unit="Hz", symbol="\\mathrm{PRF}"),
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("sampling_rate", unit="Hz", symbol="f_s"),
        Param("beam_pattern", unit="", description="sinc2 (ideal aperture) or array"),
        Param(
            "array",
            unit="",
            description="phased-array planes (azimuth, elevation) when beam_pattern is 'array'",
        ),
        Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
        Param(
            "flight_start",
            unit="m",
            symbol="x_a",
            description="platform x where recording starts (None = auto)",
        ),
        Param(
            "flight_stop",
            unit="m",
            symbol="x_b",
            description="platform x where recording stops (None = auto)",
        ),
        Param("presum", unit="", symbol="k", description="azimuth presum factor (1 = none)"),
        *RADIOMETRY_PARAMS,
        *NOISE_PARAMS,
    ],
    primitives=[
        wavelength,
        beamwidth,
        beam_edge_angles,
        ground_range,
        receive_window,
        samples_in_window,
        target_position,
        target_closest_range,
        zero_doppler_time,
        beam_center_crossing_time,
        beam_angles,
        sinc_beam_pattern,
        two_way_pattern,
        sinc_support_angle,
        array_beam_pattern,
        array_main_lobe,
        equivalent_length,
        main_lobe_interval,
        pulse_window,
        flight_pulse_window,
        platform_position,
        sample_times,
        relative_slow_time,
        range_equation,
        range_gate,
        pulse_support,
        chirp,
        point_target_echo,
        doppler_centroid,
        presum_window,
        presum_filter,
        presum_lines,
        received_power,
        two_way_atmospheric_loss,
        system_noise_temperature,
        thermal_noise_power,
        bandwidth,
        complex_gaussian_noise,
        ideal_receiver_filter,
    ],
    steps=(*RAW_DATA_STEPS, PRESUM_STEP),
)
def raw_data_source(
    altitude: float,
    look_angle: float,
    squint: float,
    velocity: float,
    carrier_frequency: float,
    antenna_length: float,
    antenna_height: float,
    prf: float,
    pulse_duration: float,
    chirp_rate: float,
    sampling_rate: float,
    targets: Sequence[tuple[float, float, float]],
    beam_pattern: str = "sinc2",
    flight_start: float | None = None,
    flight_stop: float | None = None,
    presum: int = 1,
    sample_limit: int = MAX_RAW_SAMPLES,
    presum_input_limit: int = MAX_PRESUM_INPUT_SAMPLES,
    output_rows: tuple[int, int] | None = None,
    array: Mapping[str, Any] | None = None,
    radiometry: str = "normalized",
    target_rcs: Sequence[float] | None = None,
    transmit_power: float = DEFAULT_TRANSMIT_POWER,
    system_loss: float = DEFAULT_SYSTEM_LOSS,
    atmospheric_attenuation: float = DEFAULT_ATMOSPHERIC_ATTENUATION,
    noise_figure: float = DEFAULT_NOISE_FIGURE,
    antenna_temperature: float = DEFAULT_ANTENNA_TEMPERATURE,
    noise: str = "none",
    noise_seed: int = 0,
) -> ProcessingData:
    """Simulate the raw data of point targets (handout eq. 5.41), optionally presummed in azimuth.

    The whole matrix is the source of the processing graph. With ``presum`` k > 1 the pulses
    are simulated in chunks, low-pass filtered in slow time around the Doppler centroid and
    every k-th one is kept, so the full-rate matrix is never stored.

    Parameters
    ----------
    See :func:`raw_data` for the scene and flight arguments.
    presum : int, default 1
        Azimuth presum factor k, in ``[1, MAX_PRESUM]``; 1 keeps every pulse.
    sample_limit : int, default MAX_RAW_SAMPLES
        Most samples the block may output (the background worker passes the background cap).
    presum_input_limit : int, default MAX_PRESUM_INPUT_SAMPLES
        Most full-rate samples the presum may stream (the background worker passes its own).
    output_rows : tuple of int or None, default None
        Half-open ``[a, b)`` of the output pulses to compute (all when None), so a background
        job can build the matrix in row chunks.
    array : mapping, optional
        The phased array, as in :func:`raw_data_grid`.
    radiometry, target_rcs, transmit_power, system_loss, atmospheric_attenuation : optional
        The radiometry and its link-budget arguments, as in :func:`raw_data`.
    noise_figure, antenna_temperature : optional
        As in :func:`raw_data_grid`.
    noise, noise_seed : optional
        The receiver noise, as in :func:`raw_data`; added at full rate, before the presum.

    Returns
    -------
    ProcessingData
        Complex64 matrix, rows = pulses at rate PRF / presum and columns = range samples, both
        in the time domain. With ``output_rows`` it holds only those rows (``row_offset = a``)
        and its axes describe the whole output.

    Raises
    ------
    ValueError
        For the errors of :func:`raw_data`, a presum outside ``[1, MAX_PRESUM]``, a full-rate
        grid over ``presum_input_limit`` (when presum > 1), a presum that leaves no pulse, an
        output over ``sample_limit``, or ``output_rows`` empty or outside ``[0, count]``.
    """
    if not 1 <= presum <= MAX_PRESUM:
        raise ValueError(f"presum must lie in [1, {MAX_PRESUM}], got {presum}.")
    radiometry_fields = dict(
        radiometry=radiometry,
        target_rcs=target_rcs,
        transmit_power=transmit_power,
        system_loss=system_loss,
        atmospheric_attenuation=atmospheric_attenuation,
        noise_figure=noise_figure,
        antenna_temperature=antenna_temperature,
    )
    noise_fields = dict(noise=noise, noise_seed=noise_seed)
    grid = raw_data_grid(
        altitude,
        look_angle,
        squint,
        velocity,
        carrier_frequency,
        antenna_length,
        antenna_height,
        prf,
        pulse_duration,
        chirp_rate,
        sampling_rate,
        targets,
        beam_pattern,
        flight_start=flight_start,
        flight_stop=flight_stop,
        array=array,
        **radiometry_fields,
    )
    first_pulse, num_pulses = int(grid["first_pulse"]), int(grid["num_pulses"])
    first_sample, num_samples = int(grid["first_sample"]), int(grid["num_samples"])
    sample_axis = AxisState("time", sampling_rate, first_sample, num_samples, num_samples)
    first_out, count = raw_output_rows(
        first_pulse,
        num_pulses,
        num_samples,
        presum,
        flight_start is not None,
        sample_limit,
        presum_input_limit,
    )
    a, b = (0, count) if output_rows is None else output_rows
    if not 0 <= a < b <= count:
        raise ValueError(f"output_rows must satisfy 0 <= a < b <= {count}, got {output_rows}.")
    if presum == 1:
        data = np.zeros((b - a, num_samples), dtype=np.complex64)
        step = max(1, PRESUM_CHUNK_SAMPLES // num_samples)
        for r0 in range(a, b, step):
            rows = np.arange(r0, min(r0 + step, b))
            data[r0 - a : r0 - a + rows.size] = raw_data(
                altitude,
                look_angle,
                squint,
                velocity,
                carrier_frequency,
                antenna_length,
                antenna_height,
                prf,
                pulse_duration,
                chirp_rate,
                sampling_rate,
                targets,
                beam_pattern,
                flight_start=flight_start,
                flight_stop=flight_stop,
                pulse_rows=rows,
                array=array,
                **radiometry_fields,
                **noise_fields,
            )["data"]
        return ProcessingData(
            data=data,
            azimuth=AxisState("time", prf, first_pulse, num_pulses, num_pulses),
            range=sample_axis,
            row_offset=a,
            thermal_noise=noise != "none",
        )
    centroid = doppler_centroid(velocity, squint, wavelength(carrier_frequency))
    taps = presum_filter(presum, centroid, prf, PRESUM_HALF_LENGTH, PRESUM_KAISER_BETA)
    half = (taps.size - 1) // 2
    chunk = max(1, (PRESUM_CHUNK_SAMPLES // num_samples - taps.size) // presum + 1)
    data = np.zeros((b - a, num_samples), dtype=np.complex64)
    for q_start in range(first_out + a, first_out + b, chunk):
        q_stop = min(q_start + chunk, first_out + b)
        # Grid rows of the full-rate pulses the chunk's filters cover; rows off the grid stay zero.
        rows = np.arange(presum * q_start - half, presum * (q_stop - 1) + half + 1) - first_pulse
        inside = (rows >= 0) & (rows < num_pulses)
        lines = np.zeros((rows.size, num_samples), dtype=np.complex64)
        if inside.any():
            lines[inside] = raw_data(
                altitude,
                look_angle,
                squint,
                velocity,
                carrier_frequency,
                antenna_length,
                antenna_height,
                prf,
                pulse_duration,
                chirp_rate,
                sampling_rate,
                targets,
                beam_pattern,
                flight_start=flight_start,
                flight_stop=flight_stop,
                pulse_rows=rows[inside],
                array=array,
                **radiometry_fields,
                **noise_fields,
            )["data"]
        data[q_start - first_out - a : q_stop - first_out - a] = presum_lines(lines, taps, presum)
    return ProcessingData(
        data=data,
        azimuth=AxisState("time", prf / presum, first_out, count, count),
        range=sample_axis,
        row_offset=a,
        thermal_noise=noise != "none",
    )
