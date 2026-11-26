"""Raw data stage: demodulated baseband echo of point targets over one flight (stop-and-go)."""

import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import scipy.fft

from sar_sim.core.blocks import AxisState, Domains, ProcessingData, block
from sar_sim.core.quantity import field_param, params_of
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import (
    DEFAULT_HARDWARE,
    Antenna,
    Chirp,
    Flight,
    Hardware,
    Platform,
    PointTarget,
    Trajectory,
)
from sar_sim.primitives.echo.antenna import (
    PlaneBeam,
    antenna_beams,
    antenna_directivity,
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
from sar_sim.primitives.geometry.trajectory import (
    arc_pulse_count,
    boresight,
    centre_range,
    depression_angle,
    disc_doppler_bandwidth,
    helix_climb_rate,
    placement_radius,
    platform_track,
    range_from_track,
    steered_beam_angles,
    track_altitude,
    track_angle,
)
from sar_sim.primitives.processing.presum import presum_filter, presum_lines, presum_window
from sar_sim.primitives.signal.chirp import chirp
from sar_sim.primitives.signal.parameters import bandwidth, time_bandwidth_product
from sar_sim.stages.link_budget import RADIOMETRIES

MAX_TARGETS = 16
MAX_RAW_SAMPLES = 2**24
MAX_PRESUM = 16
PRESUM_HALF_LENGTH = 16  # D: half length of the presum filter in presummed pulses
PRESUM_KAISER_BETA = 8.0
PRESUM_CHUNK_SAMPLES = 2**22  # full-rate samples simulated per chunk
MAX_PRESUM_INPUT_SAMPLES = 2**27  # full-rate grid streamed through the presum
NOISE_CHUNK_SAMPLES = 2**20  # noise samples drawn and filtered at once
MIN_TARGET_CLEARANCE = 10.0  # m, least height of the platform above a target (R-RAW-61)

SCENE_PARAMS: tuple[Param, ...] = (
    *params_of(Platform, Antenna, Chirp),
    Param("targets", unit="", description="(along-track m, cross-track m, amplitude)"),
    *params_of(Flight),
    *params_of(Trajectory),
)

RADIOMETRY_PARAMS: tuple[Param, ...] = (
    Param("radiometry", unit="", description="normalized (unitless A_0) or radar_equation"),
    field_param(PointTarget, "rcs"),
    *params_of(Hardware),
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


@dataclass(frozen=True)
class TargetIllumination:
    """One target of the raw data grid: its position, geometry, illumination and link budget.

    Lengths in m, times in s, angles in rad. The link-budget fields are None in the
    ``"normalized"`` radiometry.
    """

    along_track: float  # x, the input along-track offset (m)
    cross_track: float  # input cross-track offset from the scene centre (m)
    ground_range: float  # y = G + cross_track (m)
    amplitude: float  # A_0, input
    rcs: float  # sigma (m^2), input
    closest_range: float  # R_0 (m)
    zero_doppler_time: float | None  # eta_ca (s)
    beam_center_time: float | None  # eta_c, relative to zero Doppler (s)
    elevation_angle: float  # theta_el (rad)
    elevation_weight: float  # p_el squared
    elevation_pattern: float  # one-way p_el
    first_pulse: int  # first pulse of its own window, clipped to the flight
    num_pulses: int  # pulses of its own window, clipped to the flight
    illumination_start: float | None  # platform x where it enters the azimuth main lobe (m)
    illumination_end: float | None  # platform x where it leaves the main lobe (m)
    aperture_fraction: float  # lit pulses inside the flight over lit pulses of the whole lobe
    received_power: float | None  # P_r at its beam centre (W), radar_equation only
    snr_in: float | None  # one pulse before compression (dB), radar_equation only
    image_snr: float | None  # ideal, with the range and azimuth gains (dB), radar_equation only


@dataclass(frozen=True)
class RawDataGrid:
    """Size of the raw data matrix of point targets, its flight and each target's illumination.

    Rows are pulses n (slow time n / PRF), columns range samples m (fast time m / f_s).
    Lengths in m, angles in rad.
    """

    first_pulse: int  # n of the first row
    num_pulses: int  # rows
    first_sample: int  # m of the first column
    num_samples: int  # columns
    max_samples: int  # range samples the receive window holds
    wavelength: float  # lambda (m)
    scene_ground_range: float  # G (m)
    azimuth_beamwidth: float  # one-way half-power width (rad)
    elevation_beamwidth: float  # one-way half-power width (rad)
    flight_start: float | None  # recorded platform interval (m); the auto one when no flight is set
    flight_stop: float | None
    auto_flight_start: float | None  # union of the targets' azimuth main lobes (m)
    auto_flight_stop: float | None
    radiometry: str  # one of RADIOMETRIES
    antenna_gain: float  # directivity G (dBi), both radiometries
    noise_power: float | None  # N = k T_sys B (W), radar_equation only
    targets: tuple[TargetIllumination, ...]  # in the order of the input targets
    placement_radius: float | None = None  # curved tracks only (m)
    doppler_bandwidth: float | None = None  # curved tracks only (Hz)
    prf_below_doppler_bandwidth: bool | None = None  # curved tracks only


@dataclass(frozen=True)
class RawData:
    """Sub-grid of the raw data of point targets and the grid it was cut from."""

    grid: RawDataGrid
    data: np.ndarray  # complex64 (len(pulse_rows), count): rows = pulses, columns = samples
    slow_time: np.ndarray  # (len(pulse_rows),) s
    fast_time: np.ndarray  # (count,) s
    pulse_rows: np.ndarray  # int64, pulse indices into the grid
    sample_grid: tuple[int, int, int]  # (start, stride, count) of the range columns


def _climb_rate(platform: Platform, trajectory: Trajectory) -> float:
    """Vertical speed v_z of the track: eq. (4) on a helix, 0 on a circle (R-RAW-55)."""
    if trajectory.pitch is None:
        return 0.0
    return helix_climb_rate(trajectory.pitch, platform.velocity, trajectory.radius)


def _curved_history(
    platform: Platform,
    trajectory: Trajectory,
    az: PlaneBeam,
    el: PlaneBeam,
    position: np.ndarray,
    pulses: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Range, two-way beam weight and elevation angle of a target at the given pulses.

    The platform flies the curved ``trajectory`` around the scene centre ``(0, r_c, 0)`` with
    the altitude, velocity and PRF of ``platform`` and the beam steered at the centre
    (docs/theory/curved-trajectories.md eq. (2), (6), (9); R-RAW-54, R-RAW-57, R-RAW-58).
    """
    velocity, radius = platform.velocity, trajectory.radius
    eta = sample_times(pulses, 0, platform.prf)
    track = platform_track(
        eta,
        trajectory.start_angle,
        velocity,
        radius,
        platform.altitude,
        _climb_rate(platform, trajectory),
        radius,
    )
    phi = track_angle(eta, trajectory.start_angle, velocity, radius)
    centre = np.array([0.0, radius, 0.0])
    theta_az, theta_el = steered_beam_angles(track, phi, position, centre)
    weight = two_way_pattern(evaluate_plane(az, theta_az), evaluate_plane(el, theta_el))
    return range_from_track(track, position), weight, theta_el


def _curved_grid(
    platform: Platform,
    antenna: Antenna,
    chirp: Chirp,
    targets: Sequence[PointTarget],
    trajectory: Trajectory,
    radiometry: str,
    hardware: Hardware,
) -> RawDataGrid:
    """``raw_data_grid`` on a circular or helical track (R-RAW-54 ... R-RAW-64, R-LNK-38).

    Pulses n = 0 ... N - 1 at n / PRF over the arc; the flight interval is ignored. The scene
    centre is ``(0, r_c)``; the arguments are checked by ``raw_data_grid``.
    """
    altitude, velocity, prf = platform.altitude, platform.velocity, platform.prf
    radius = trajectory.radius
    pulse_duration, chirp_rate = chirp.pulse_duration, chirp.chirp_rate
    sampling_rate = chirp.sampling_rate
    radar = radiometry == "radar_equation"
    lam = wavelength(antenna.carrier_frequency)
    az, el = antenna_beams(antenna, lam)
    gain = antenna_directivity(az, el)
    max_samples = samples_in_window(receive_window(prf, pulse_duration), sampling_rate)
    num_pulses = arc_pulse_count(trajectory.arc_span, velocity, radius, prf)
    pulses = np.arange(num_pulses)
    mid = num_pulses // 2
    min_altitude = altitude  # a helix only climbs (pitch > 0)
    # Placement disc and its Doppler band at the start altitude (eq. 8, 19, 20).
    psi = float(depression_angle(radius, altitude))
    rho = placement_radius(float(centre_range(radius, altitude)), az.beamwidth, el.beamwidth, psi)
    b_d = disc_doppler_bandwidth(velocity, radius, rho, psi, lam)
    if radar:
        noise = thermal_noise_power(
            system_noise_temperature(hardware.antenna_temperature, hardware.noise_figure),
            bandwidth(pulse_duration, chirp_rate),
        )
        tbp = time_bandwidth_product(pulse_duration, chirp_rate)

    illuminations: list[TargetIllumination] = []
    min_ranges: list[float] = []
    max_ranges: list[float] = []
    for i, target in enumerate(targets, start=1):
        distance = math.hypot(target.along_track, target.cross_track)
        if distance > rho:
            raise ValueError(
                f"Target {i} is {distance:.1f} m from the scene centre; on a curved trajectory "
                f"targets must lie within the placement radius {rho:.1f} m."
            )
        if abs(target.height) >= min_altitude - MIN_TARGET_CLEARANCE:
            raise ValueError(
                f"Target {i} at height {target.height:.1f} m must stay more than "
                f"{MIN_TARGET_CLEARANCE:.0f} m below the platform (lowest altitude "
                f"{min_altitude:.1f} m)."
            )
        position = target_position(target.along_track, target.cross_track, radius, target.height)
        r, weight, theta_el = _curved_history(platform, trajectory, az, el, position, pulses)
        if not (weight > 0).any():
            raise ValueError(f"Target {i} is not illuminated by any pulse.")
        p_el = float(evaluate_plane(el, theta_el[mid]))
        sigma = target.rcs
        p_r: float | None = None
        snr_in: float | None = None
        snr_img: float | None = None
        if radar:
            r_mid = float(r[mid])
            # The two-way weight w scales the amplitude, so the power w^2.
            p_r = float(
                received_power(
                    hardware.transmit_power,
                    10 ** (gain / 10),
                    lam,
                    sigma,
                    r_mid,
                    10 ** (hardware.system_loss / 10),
                    two_way_atmospheric_loss(hardware.atmospheric_attenuation, r_mid),
                )
                * float(weight[mid]) ** 2
            )
            snr_in = float(pulse_snr(p_r, noise))
            snr_img = float(image_snr(snr_in, tbp, num_pulses))
        min_ranges.append(float(r.min()))
        max_ranges.append(float(r.max()))
        illuminations.append(
            TargetIllumination(
                along_track=float(position[0]),
                cross_track=float(target.cross_track),
                ground_range=float(position[1]),
                amplitude=float(target.amplitude),
                rcs=float(sigma),
                closest_range=float(r.min()),
                zero_doppler_time=None,
                beam_center_time=None,
                elevation_angle=float(theta_el[mid]),
                elevation_weight=p_el**2,
                elevation_pattern=p_el,
                first_pulse=0,
                num_pulses=int(num_pulses),
                illumination_start=None,
                illumination_end=None,
                aperture_fraction=1.0,
                received_power=p_r,
                snr_in=snr_in,
                image_snr=snr_img,
            )
        )

    first_sample, num_samples = range_gate(
        min(min_ranges), max(max_ranges), pulse_duration, sampling_rate
    )
    if num_samples > max_samples:
        raise ValueError(
            f"The echoes span {num_samples} range samples but the receive window holds only "
            f"{max_samples}."
        )
    return RawDataGrid(
        first_pulse=0,
        num_pulses=int(num_pulses),
        first_sample=int(first_sample),
        num_samples=int(num_samples),
        max_samples=int(max_samples),
        wavelength=float(lam),
        scene_ground_range=float(radius),
        azimuth_beamwidth=float(az.beamwidth),
        elevation_beamwidth=float(el.beamwidth),
        flight_start=None,
        flight_stop=None,
        auto_flight_start=None,
        auto_flight_stop=None,
        radiometry=radiometry,
        antenna_gain=float(gain),
        noise_power=float(noise) if radar else None,
        targets=tuple(illuminations),
        placement_radius=float(rho),
        doppler_bandwidth=float(b_d),
        prf_below_doppler_bandwidth=bool(prf < b_d),
    )


@stage(
    name="raw_data_grid",
    title="Raw data grid",
    params=[
        *SCENE_PARAMS,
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
        arc_pulse_count,
        helix_climb_rate,
        track_angle,
        track_altitude,
        platform_track,
        range_from_track,
        boresight,
        steered_beam_angles,
        depression_angle,
        centre_range,
        placement_radius,
        disc_doppler_bandwidth,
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
    platform: Platform,
    antenna: Antenna,
    chirp: Chirp,
    targets: Sequence[PointTarget],
    *,
    flight: Flight | None = None,
    radiometry: str = "normalized",
    hardware: Hardware = DEFAULT_HARDWARE,
    trajectory: Trajectory | None = None,
) -> RawDataGrid:
    """Size the raw data of point targets and check them, without computing any sample.

    Pulses are at ``n / PRF`` (absolute slow time eta', zero at x = 0) over the union of the
    targets' azimuth main lobes, or over the pulses fired between ``flight.start`` and
    ``flight.stop``, and range samples at ``m / f_s`` from the earliest to the latest echo.
    Each target's illumination is evaluated on its own pulses only, inside the flight.

    Parameters
    ----------
    platform : Platform
        Altitude H (m, > 0), look angle theta_l (rad, (0, pi/2)), squint theta_{r,c} (rad,
        positive looks forward), velocity V_r (m/s, > 0) and PRF (Hz, > 0).
    antenna : Antenna
        Carrier f_0 (Hz), L_a and W_a (m), the beam pattern (one of ``BEAM_PATTERNS``) and, for
        ``"array"``, the phased array whose measured main lobe sets the lit pulses.
    chirp : Chirp
        Pulse duration T (s, > 0), signed chirp rate K (Hz/s, nonzero) and sampling rate f_s
        (Hz, > 0).
    targets : sequence of PointTarget
        Offsets (m) from the scene centre ``(0, G)``, amplitude A_0 > 0 and RCS sigma (m^2,
        used by ``"radar_equation"`` only, finite and > 0). Between 1 and ``MAX_TARGETS``.
    flight : Flight or None, default None
        The recorded platform interval x_a to x_b (m); None (Auto) is the union of the main
        lobes.
    radiometry : str, default "normalized"
        One of ``RADIOMETRIES``: ``"normalized"`` (unitless amplitude A_0 per target) or
        ``"radar_equation"`` (amplitude sqrt(P_r) in sqrt(W) at the receiver input).
    hardware : Hardware, default DEFAULT_HARDWARE
        Peak transmit power P_t (W), system loss L_s (dB), one-way attenuation alpha (dB/m),
        noise figure F (dB) and antenna temperature T_ant (K); used by ``"radar_equation"``
        only.
    trajectory : Trajectory or None, default None
        The platform path; None or straight is the straight track along x. On a circular or
        helical track (docs/theory/curved-trajectories.md) the pulses cover the arc from
        n = 0, the beam is steered at the scene centre ``(0, r_c)``, ``platform`` gives the
        start altitude, velocity and PRF, the flight is ignored and the flight and zero-Doppler
        fields are None.

    Returns
    -------
    RawDataGrid
        The matrix size (pulses and range samples), the flight, the beam and the link budget
        of the scene, with one ``TargetIllumination`` per target in input order; the
        link-budget fields are None in ``"normalized"``.

    Raises
    ------
    ValueError
        If an argument is invalid, ``radiometry`` is unknown, a ``"radar_equation"`` target's
        RCS is not finite and > 0, there is no target or more than ``MAX_TARGETS``, a target
        lies outside the near/far edges of the footprint or is not illuminated, the flight
        holds no pulse, a target has no lit pulse inside it, a target with a height is not
        more than 10 m below the platform, a target of a curved track lies outside the placement
        radius, or the echoes span more range samples than the receive window holds.
    """
    if radiometry not in RADIOMETRIES:
        raise ValueError(f"radiometry must be one of {RADIOMETRIES}, got {radiometry!r}.")
    altitude, look_angle = platform.altitude, platform.look_angle
    squint, velocity, prf = platform.squint, platform.velocity, platform.prf
    pulse_duration, chirp_rate = chirp.pulse_duration, chirp.chirp_rate
    sampling_rate = chirp.sampling_rate
    radar = radiometry == "radar_equation"
    lam = wavelength(antenna.carrier_frequency)
    az, el = antenna_beams(antenna, lam)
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
        for i, target in enumerate(targets, start=1):
            if not math.isfinite(target.rcs) or target.rcs <= 0:
                raise ValueError(f"Target {i} RCS must be finite and > 0, got {target.rcs}.")
    if trajectory is not None and trajectory.is_curved():
        return _curved_grid(platform, antenna, chirp, targets, trajectory, radiometry, hardware)
    if radar:
        # The noise band and the processing gains do not depend on the target.
        noise = thermal_noise_power(
            system_noise_temperature(hardware.antenna_temperature, hardware.noise_figure),
            bandwidth(pulse_duration, chirp_rate),
        )
        tbp = time_bandwidth_product(pulse_duration, chirp_rate)
    if flight is not None:
        f_first, f_count = flight_pulse_window(flight.start, flight.stop, velocity, prf)
        if f_count < 1:
            raise ValueError(
                f"The flight from {flight.start:.1f} m to {flight.stop:.1f} m holds no pulse."
            )

    illuminations: list[TargetIllumination] = []
    min_ranges: list[float] = []
    max_ranges: list[float] = []
    for i, target in enumerate(targets, start=1):
        z = target.height
        if z != 0.0 and abs(z) >= altitude - MIN_TARGET_CLEARANCE:
            raise ValueError(
                f"Target {i} at height {z:.1f} m must stay more than "
                f"{MIN_TARGET_CLEARANCE:.0f} m below the platform (altitude {altitude:.1f} m)."
            )
        x, y = (
            float(v) for v in target_position(target.along_track, target.cross_track, g0, z)[:2]
        )
        if not near_ground <= y <= far_ground:
            raise ValueError(
                f"Target {i} at ground range {y:.1f} m lies outside the footprint "
                f"[{near_ground:.1f}, {far_ground:.1f}] m."
            )
        _, theta_el = beam_angles(x, y, 0.0, velocity, altitude, look_angle, squint, z)
        p_el = float(evaluate_plane(el, theta_el))
        r0 = target_closest_range(altitude, y, z)
        eta_ca = zero_doppler_time(x, velocity)
        eta_c = beam_center_crossing_time(r0, squint, velocity)
        start, end = main_lobe_interval(eta_ca, r0, velocity, squint, az_s)
        t_first, t_count = pulse_window(start, end, prf)
        t_slow = sample_times(np.arange(t_count), t_first, prf)
        theta_az, _ = beam_angles(x, y, t_slow, velocity, altitude, look_angle, squint, z)
        weight = two_way_pattern(evaluate_plane(az, theta_az), p_el)
        lit = weight > 0
        if not lit.any():
            raise ValueError(f"Target {i} is not illuminated by any pulse.")
        lit_full = int(np.count_nonzero(lit))
        if flight is not None:
            pulses = t_first + np.arange(t_count)
            lit &= (pulses >= f_first) & (pulses < f_first + f_count)
            if not lit.any():
                raise ValueError(
                    f"Target {i} is not illuminated during the flight (x from "
                    f"{flight.start / 1e3:.3f} to {flight.stop / 1e3:.3f} km)."
                )
            lo = max(t_first, f_first)
            t_count = min(t_first + t_count, f_first + f_count) - lo
            t_first = lo
        r = range_equation(r0, velocity, relative_slow_time(t_slow[lit], eta_ca))
        sigma = target.rcs
        p_r: float | None = None
        snr_in: float | None = None
        snr_img: float | None = None
        if radar:
            r_c = beam_center_range(r0, squint)
            # The two-way elevation weight p_el^2 scales the amplitude, so the power p_el^4.
            p_r = float(
                received_power(
                    hardware.transmit_power,
                    10 ** (gain / 10),
                    lam,
                    sigma,
                    r_c,
                    10 ** (hardware.system_loss / 10),
                    two_way_atmospheric_loss(hardware.atmospheric_attenuation, r_c),
                )
                * p_el**4
            )
            snr_in = float(pulse_snr(p_r, noise))
            t_a = exposure_time(lam, r_c, az.equivalent_length, velocity, squint)
            snr_img = float(image_snr(snr_in, tbp, azimuth_samples(t_a, prf)))
        min_ranges.append(float(r.min()))
        max_ranges.append(float(r.max()))
        illuminations.append(
            TargetIllumination(
                along_track=x,
                cross_track=float(target.cross_track),
                ground_range=y,
                amplitude=float(target.amplitude),
                rcs=float(sigma),
                closest_range=float(r0),
                zero_doppler_time=float(eta_ca),
                beam_center_time=float(eta_c),
                elevation_angle=float(theta_el),
                elevation_weight=p_el**2,
                elevation_pattern=p_el,
                first_pulse=int(t_first),
                num_pulses=int(t_count),
                illumination_start=float(platform_position(start, velocity, altitude)[0]),
                illumination_end=float(platform_position(end, velocity, altitude)[0]),
                aperture_fraction=int(np.count_nonzero(lit)) / lit_full,
                received_power=p_r,
                snr_in=snr_in,
                image_snr=snr_img,
            )
        )

    auto_start = min(t.illumination_start for t in illuminations)
    auto_stop = max(t.illumination_end for t in illuminations)
    if flight is not None:
        first_pulse, last_pulse = f_first, f_first + f_count
    else:
        first_pulse = min(t.first_pulse for t in illuminations)
        last_pulse = max(t.first_pulse + t.num_pulses for t in illuminations)
    first_sample, num_samples = range_gate(
        min(min_ranges), max(max_ranges), pulse_duration, sampling_rate
    )
    if num_samples > max_samples:
        raise ValueError(
            f"The echoes span {num_samples} range samples but the receive window holds only "
            f"{max_samples}."
        )

    return RawDataGrid(
        first_pulse=int(first_pulse),
        num_pulses=int(last_pulse - first_pulse),
        first_sample=int(first_sample),
        num_samples=int(num_samples),
        max_samples=int(max_samples),
        wavelength=float(lam),
        scene_ground_range=float(g0),
        azimuth_beamwidth=float(az_bw),
        elevation_beamwidth=float(el_bw),
        flight_start=flight.start if flight is not None else auto_start,
        flight_stop=flight.stop if flight is not None else auto_stop,
        auto_flight_start=auto_start,
        auto_flight_stop=auto_stop,
        radiometry=radiometry,
        antenna_gain=float(gain),
        noise_power=float(noise) if radar else None,
        targets=tuple(illuminations),
    )


@stage(
    name="raw_data",
    title="Raw data",
    params=[
        *SCENE_PARAMS,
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
        arc_pulse_count,
        helix_climb_rate,
        track_angle,
        track_altitude,
        platform_track,
        range_from_track,
        boresight,
        steered_beam_angles,
        depression_angle,
        centre_range,
        placement_radius,
        disc_doppler_bandwidth,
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
    platform: Platform,
    antenna: Antenna,
    chirp: Chirp,
    targets: Sequence[PointTarget],
    *,
    flight: Flight | None = None,
    pulse_rows: np.ndarray | Sequence[int] | None = None,
    sample_grid: tuple[int, int, int] | None = None,
    radiometry: str = "normalized",
    hardware: Hardware = DEFAULT_HARDWARE,
    noise: str = "none",
    noise_seed: int = 0,
    trajectory: Trajectory | None = None,
) -> RawData:
    """Simulate the demodulated raw data of point targets (stop-and-go, handout eq. 5.41).

    The raw data of the scene is the sum of the echoes of its targets. Only the requested
    sub-grid is computed: the given pulses (rows of the grid of ``raw_data_grid``) and the
    range columns ``start + stride * j``; by default, the whole matrix.

    Parameters
    ----------
    platform, antenna, chirp, targets, flight
        The scene and the flight, as in :func:`raw_data_grid`.
    pulse_rows : array_like of int or None, default None
        Rows to compute, as pulse indices into the grid, in ``[0, num_pulses)``; all when None.
    sample_grid : tuple of int or None, default None
        ``(start, stride, count)`` of the range columns to compute, with ``stride >= 1``,
        ``count >= 1`` and ``0 <= start < num_samples``; every column when None.
    radiometry, hardware : optional
        The radiometry and the hardware of the link budget, as in :func:`raw_data_grid`. In
        ``"radar_equation"`` each target's amplitude is sqrt(P_r) at each pulse, in sqrt(W)
        at the receiver input (the two-way beam weight stays outside the root). The hardware
        also sets the SNR of the grid and the power of the receiver noise.
    noise : str, default "none"
        One of ``NOISE_MODELS``; a distribution adds thermal noise of power N per sample,
        band-limited to |f| <= B/2, in ``"radar_equation"`` only.
    noise_seed : int, default 0
        In [0, MAX_NOISE_SEED]; pulse n draws from ``pulse_generator(noise_seed, n)``.
    trajectory : Trajectory or None, default None
        The platform path, as in :func:`raw_data_grid`; on a curved track each pulse's range is
        the exact distance from the track and its weight the steered two-way pattern.

    Returns
    -------
    RawData
        The ``raw_data_grid`` result as ``grid``, plus ``data`` complex64 (len(pulse_rows),
        count), rows = pulses and columns = range samples; ``slow_time`` (rows,) and
        ``fast_time`` (count,) in s; ``pulse_rows`` (int array) and ``sample_grid``
        ``(start, stride, count)``.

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
    altitude, look_angle = platform.altitude, platform.look_angle
    squint, velocity, prf = platform.squint, platform.velocity, platform.prf
    pulse_duration, chirp_rate = chirp.pulse_duration, chirp.chirp_rate
    sampling_rate = chirp.sampling_rate
    grid = raw_data_grid(
        platform,
        antenna,
        chirp,
        targets,
        flight=flight,
        radiometry=radiometry,
        hardware=hardware,
        trajectory=trajectory,
    )
    curved = trajectory is not None and trajectory.is_curved()
    first_pulse = grid.first_pulse
    num_pulses = grid.num_pulses
    first_sample = grid.first_sample
    num_samples = grid.num_samples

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

    az, el = antenna_beams(antenna, grid.wavelength)
    slow_time = sample_times(rows, first_pulse, prf)
    data = np.zeros((rows.size, count), dtype=np.complex64)
    for t, target in zip(grid.targets, targets, strict=True):
        if curved:
            # The whole arc lights every target (first_pulse = 0, R-RAW-64).
            position = np.array([t.along_track, t.ground_range, target.height])
            r, weight, _ = _curved_history(
                platform, trajectory, az, el, position, first_pulse + rows
            )
            keep = weight > 0
            if not keep.any():
                continue
            idx, weight, r = np.flatnonzero(keep), weight[keep], r[keep]
        else:
            lo = t.first_pulse - first_pulse
            hi = lo + t.num_pulses
            idx = np.flatnonzero((rows >= lo) & (rows < hi))
            if idx.size == 0:
                continue
            theta_az, _ = beam_angles(
                t.along_track,
                t.ground_range,
                slow_time[idx],
                velocity,
                altitude,
                look_angle,
                squint,
                target.height,
            )
            weight = two_way_pattern(evaluate_plane(az, theta_az), t.elevation_pattern)
            keep = weight > 0
            if not keep.any():
                continue
            idx, weight = idx[keep], weight[keep]
            r = range_equation(
                t.closest_range,
                velocity,
                relative_slow_time(slow_time[idx], t.zero_doppler_time),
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
                    hardware.transmit_power,
                    10 ** (grid.antenna_gain / 10),
                    grid.wavelength,
                    t.rcs,
                    r,
                    10 ** (hardware.system_loss / 10),
                    two_way_atmospheric_loss(hardware.atmospheric_attenuation, r),
                )
            )
        else:
            amplitude = t.amplitude
        echo = point_target_echo(
            fast,
            r,
            weight,
            amplitude,
            pulse_duration,
            chirp_rate,
            antenna.carrier_frequency,
        )
        out_rows = np.broadcast_to(idx[:, None], columns.shape)
        # Columns are unique within a row, so fancy-index += adds every sample once.
        data[out_rows[valid], j[valid]] += echo[valid]

    if noise != "none":
        # Thermal noise over the whole range gate of each pulse, band-limited to |f| <= B/2.
        b = bandwidth(pulse_duration, chirp_rate)
        scale = math.sqrt(
            thermal_noise_power(
                system_noise_temperature(hardware.antenna_temperature, hardware.noise_figure), b
            )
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

    return RawData(
        grid=grid,
        data=data,
        slow_time=slow_time,
        fast_time=sample_times(start + stride * np.arange(count), first_sample, sampling_rate),
        pulse_rows=rows,
        sample_grid=(start, stride, count),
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
    scenario=(
        "platform",
        "antenna",
        "chirp",
        "hardware",
        "radiometry",
        "targets",
        "flight",
        "trajectory",
        "sample_limit",
        "presum_input_limit",
        "output_rows",
    ),
    chunk="rows",
)
@stage(
    name="raw_data_source",
    title="Raw data",
    params=[
        *SCENE_PARAMS,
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
        arc_pulse_count,
        helix_climb_rate,
        track_angle,
        track_altitude,
        platform_track,
        range_from_track,
        boresight,
        steered_beam_angles,
        depression_angle,
        centre_range,
        placement_radius,
        disc_doppler_bandwidth,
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
    platform: Platform,
    antenna: Antenna,
    chirp: Chirp,
    targets: Sequence[PointTarget],
    *,
    flight: Flight | None = None,
    presum: int = 1,
    sample_limit: int = MAX_RAW_SAMPLES,
    presum_input_limit: int = MAX_PRESUM_INPUT_SAMPLES,
    output_rows: tuple[int, int] | None = None,
    radiometry: str = "normalized",
    hardware: Hardware = DEFAULT_HARDWARE,
    noise: str = "none",
    noise_seed: int = 0,
    trajectory: Trajectory | None = None,
) -> ProcessingData:
    """Simulate the raw data of point targets (handout eq. 5.41), optionally presummed in azimuth.

    The whole matrix is the source of the processing graph. With ``presum`` k > 1 the pulses
    are simulated in chunks, low-pass filtered in slow time around the Doppler centroid and
    every k-th one is kept, so the full-rate matrix is never stored.

    Parameters
    ----------
    platform, antenna, chirp, targets, flight
        The scene and the flight, as in :func:`raw_data_grid`.
    presum : int, default 1
        Azimuth presum factor k, in ``[1, MAX_PRESUM]``; 1 keeps every pulse.
    sample_limit : int, default MAX_RAW_SAMPLES
        Most samples the block may output (the background worker passes the background cap).
    presum_input_limit : int, default MAX_PRESUM_INPUT_SAMPLES
        Most full-rate samples the presum may stream (the background worker passes its own).
    output_rows : tuple of int or None, default None
        Half-open ``[a, b)`` of the output pulses to compute (all when None), so a background
        job can build the matrix in row chunks.
    radiometry, hardware : optional
        The radiometry and the hardware of the link budget, as in :func:`raw_data_grid`.
    noise, noise_seed : optional
        The receiver noise, as in :func:`raw_data`; added at full rate, before the presum.
    trajectory : Trajectory or None, default None
        The platform path, as in :func:`raw_data_grid`. On a curved track ``platform`` is the
        straight equivalent (zero squint), so the presum is centred on 0 Hz.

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
    grid = raw_data_grid(
        platform,
        antenna,
        chirp,
        targets,
        flight=flight,
        radiometry=radiometry,
        hardware=hardware,
        trajectory=trajectory,
    )
    first_pulse, num_pulses = grid.first_pulse, grid.num_pulses
    first_sample, num_samples = grid.first_sample, grid.num_samples
    prf = platform.prf
    sample_axis = AxisState("time", chirp.sampling_rate, first_sample, num_samples, num_samples)
    first_out, count = raw_output_rows(
        first_pulse,
        num_pulses,
        num_samples,
        presum,
        flight is not None,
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
                platform,
                antenna,
                chirp,
                targets,
                flight=flight,
                pulse_rows=rows,
                radiometry=radiometry,
                hardware=hardware,
                noise=noise,
                noise_seed=noise_seed,
                trajectory=trajectory,
            ).data
        return ProcessingData(
            data=data,
            azimuth=AxisState("time", prf, first_pulse, num_pulses, num_pulses),
            range=sample_axis,
            row_offset=a,
            thermal_noise=noise != "none",
        )
    centroid = doppler_centroid(
        platform.velocity, platform.squint, wavelength(antenna.carrier_frequency)
    )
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
                platform,
                antenna,
                chirp,
                targets,
                flight=flight,
                pulse_rows=rows[inside],
                radiometry=radiometry,
                hardware=hardware,
                noise=noise,
                noise_seed=noise_seed,
                trajectory=trajectory,
            ).data
        data[q_start - first_out - a : q_stop - first_out - a] = presum_lines(lines, taps, presum)
    return ProcessingData(
        data=data,
        azimuth=AxisState("time", prf / presum, first_out, count, count),
        range=sample_axis,
        row_offset=a,
        thermal_noise=noise != "none",
    )
