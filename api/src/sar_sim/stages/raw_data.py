"""Raw data stage: demodulated baseband echo of point targets over one flight (stop-and-go)."""

from collections.abc import Sequence

import numpy as np

from sar_sim.core.registry import Param, Step, stage
from sar_sim.primitives.echo.antenna import (
    beam_angles,
    beam_support_angle,
    evaluate_beam_pattern,
    main_lobe_interval,
    sinc_beam_pattern,
    sinc_support_angle,
    two_way_pattern,
)
from sar_sim.primitives.echo.raw_data import point_target_echo
from sar_sim.primitives.echo.sampling import pulse_support, pulse_window, range_gate, sample_times
from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    ground_range,
    range_equation,
    wavelength,
)
from sar_sim.primitives.geometry.beam import beam_edge_angles, beamwidth
from sar_sim.primitives.geometry.swath import receive_window, samples_in_window
from sar_sim.primitives.geometry.targets import (
    relative_slow_time,
    target_closest_range,
    target_position,
    zero_doppler_time,
)
from sar_sim.primitives.signal.chirp import chirp

MAX_TARGETS = 16
MAX_RAW_SAMPLES = 2**24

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
            r"azimuth main lobe are simulated."
        ),
        equation=(
            r"\eta'_{a,b} = \eta_{ca} - \frac{R_0}{V_r}"
            r"\tan\left(\theta_{r,c} \pm \theta_{s}\right)"
        ),
        primitives=(main_lobe_interval, pulse_window, sample_times),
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
        title="Assemble the raw matrix",
        text=(
            r"The echoes of all targets add up in one complex matrix: rows are pulses (slow "
            r"time $\eta'$), columns are range samples (fast time $\tau$). The range gate "
            r"runs from the earliest to the latest echo."
        ),
        equation=(
            r"s(\tau, \eta') = \sum_i s_{0,i}(\tau,\ \eta' - \eta_{ca,i}), \qquad "
            r"m_0 = \left\lfloor\left(\frac{2R_{min}}{c} - \frac{T}{2}\right)f_s\right\rfloor"
        ),
        primitives=(range_gate, sample_times),
    ),
)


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
        Param("beam_pattern", unit="", description="name of the one-way pattern"),
        Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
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
        main_lobe_interval,
        pulse_window,
        sample_times,
        relative_slow_time,
        range_equation,
        range_gate,
        pulse_support,
        chirp,
        point_target_echo,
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
) -> dict[str, np.ndarray | float | int]:
    """Simulate the demodulated raw data of point targets (stop-and-go, handout eq. 5.41).

    The raw data of the scene is the sum of the echoes of its targets. Pulses are at
    ``n / PRF`` (absolute slow time eta', zero at x = 0) and range samples at ``m / f_s``.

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

    Returns
    -------
    dict
        ``data`` complex64 (num_pulses, num_samples), rows = pulses and columns = range
        samples; ``slow_time`` (num_pulses,) and ``fast_time`` (num_samples,) in s;
        integers ``first_pulse``, ``num_pulses``, ``first_sample``, ``num_samples``,
        ``max_samples`` (samples that fit in the receive window); ``wavelength`` (m) and
        ``scene_ground_range`` (G, m); per-target arrays of shape (n_targets,):
        ``target_ground_range`` (m), ``target_closest_range`` (m), ``target_zero_doppler_time``
        (s), ``target_beam_center_time`` (eta_c relative to zero Doppler, s),
        ``target_elevation_angle`` (rad) and ``target_elevation_weight`` (p_el squared).

    Raises
    ------
    ValueError
        If an argument is invalid, ``beam_pattern`` is unknown, there is no target or more
        than ``MAX_TARGETS``, a target lies outside the near/far edges of the footprint or is
        not illuminated, the echoes span more range samples than the receive window holds, or
        the matrix would exceed ``MAX_RAW_SAMPLES`` samples.
    """
    lam = wavelength(carrier_frequency)
    az_bw = beamwidth(lam, antenna_length)
    el_bw = beamwidth(lam, antenna_height)
    az_s = beam_support_angle(beam_pattern, az_bw)
    near_angle, far_angle = beam_edge_angles(look_angle, el_bw)
    g0 = ground_range(altitude, look_angle)
    near_ground = ground_range(altitude, near_angle)
    far_ground = ground_range(altitude, far_angle)
    max_samples = samples_in_window(receive_window(prf, pulse_duration), sampling_rate)

    if not targets:
        raise ValueError("At least one target is required.")
    if len(targets) > MAX_TARGETS:
        raise ValueError(f"At most {MAX_TARGETS} targets, got {len(targets)}.")

    geometry = []
    for i, (dx, dy, amplitude) in enumerate(targets, start=1):
        x, y = target_position(dx, dy, g0)[:2]
        if not near_ground <= y <= far_ground:
            raise ValueError(
                f"Target {i} at ground range {y:.1f} m lies outside the footprint "
                f"[{near_ground:.1f}, {far_ground:.1f}] m."
            )
        _, theta_el = beam_angles(x, y, 0.0, velocity, altitude, look_angle, squint)
        elevation_weight = float(evaluate_beam_pattern(beam_pattern, theta_el, el_bw))
        r0 = target_closest_range(altitude, float(y))
        eta_ca = zero_doppler_time(float(x), velocity)
        eta_c = beam_center_crossing_time(r0, squint, velocity)
        interval = main_lobe_interval(eta_ca, r0, velocity, squint, az_s)
        geometry.append(
            (float(x), float(y), amplitude, float(theta_el), elevation_weight, r0, eta_ca, eta_c)
            + interval
        )

    first_pulse, num_pulses = pulse_window(
        min(g[8] for g in geometry), max(g[9] for g in geometry), prf
    )
    slow_time = sample_times(np.arange(num_pulses), first_pulse, prf)

    lit = []
    for i, (x, y, amplitude, _, p_el, r0, eta_ca, _, _, _) in enumerate(geometry, start=1):
        theta_az, _ = beam_angles(x, y, slow_time, velocity, altitude, look_angle, squint)
        weight = two_way_pattern(evaluate_beam_pattern(beam_pattern, theta_az, az_bw), p_el)
        rows = np.flatnonzero(weight > 0)
        if rows.size == 0:
            raise ValueError(f"Target {i} is not illuminated by any pulse.")
        r = range_equation(r0, velocity, relative_slow_time(slow_time[rows], eta_ca))
        lit.append((rows, r, weight[rows], amplitude))

    first_sample, num_samples = range_gate(
        min(float(r.min()) for _, r, _, _ in lit),
        max(float(r.max()) for _, r, _, _ in lit),
        pulse_duration,
        sampling_rate,
    )
    if num_samples > max_samples:
        raise ValueError(
            f"The echoes span {num_samples} range samples but the receive window holds only "
            f"{max_samples}."
        )
    if num_pulses * num_samples > MAX_RAW_SAMPLES:
        raise ValueError(
            f"The raw data would hold {num_pulses} x {num_samples} samples; the limit is "
            f"{MAX_RAW_SAMPLES}. Move the targets closer together."
        )

    data = np.zeros((num_pulses, num_samples), dtype=np.complex64)
    for rows, r, weight, amplitude in lit:
        columns = pulse_support(r, first_sample, pulse_duration, sampling_rate)
        fast = sample_times(columns, first_sample, sampling_rate)
        echo = point_target_echo(
            fast, r, weight, amplitude, pulse_duration, chirp_rate, carrier_frequency
        )
        valid = (columns >= 0) & (columns < num_samples)
        rows2d = np.broadcast_to(rows[:, None], columns.shape)
        # Columns are unique within a row, so fancy-index += adds every sample once.
        data[rows2d[valid], columns[valid]] += echo[valid]

    return {
        "data": data,
        "slow_time": slow_time,
        "fast_time": sample_times(np.arange(num_samples), first_sample, sampling_rate),
        "first_pulse": first_pulse,
        "num_pulses": num_pulses,
        "first_sample": first_sample,
        "num_samples": num_samples,
        "max_samples": max_samples,
        "wavelength": lam,
        "scene_ground_range": g0,
        "target_ground_range": np.array([g[1] for g in geometry]),
        "target_closest_range": np.array([g[5] for g in geometry]),
        "target_zero_doppler_time": np.array([g[6] for g in geometry]),
        "target_beam_center_time": np.array([g[7] for g in geometry]),
        "target_elevation_angle": np.array([g[3] for g in geometry]),
        "target_elevation_weight": np.array([g[4] ** 2 for g in geometry]),
    }
