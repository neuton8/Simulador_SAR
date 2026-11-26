"""Link budget stage: radar equation, receiver noise and the ideal SNR of a reference target."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from sar_sim.core.quantity import field_param, params_of
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import (
    DEFAULT_ANTENNA_TEMPERATURE,
    DEFAULT_ATMOSPHERIC_ATTENUATION,
    DEFAULT_NOISE_FIGURE,
    DEFAULT_SYSTEM_LOSS,
    DEFAULT_TRANSMIT_POWER,
    Antenna,
    Chirp,
    Hardware,
    Platform,
    Trajectory,
)
from sar_sim.primitives.echo.antenna import antenna_directivity, antenna_planes
from sar_sim.primitives.echo.array import aperture_directivity
from sar_sim.primitives.echo.radiometry import (
    image_snr,
    pulse_snr,
    received_power,
    system_noise_temperature,
    thermal_noise_power,
    two_way_atmospheric_loss,
)
from sar_sim.primitives.geometry.acquisition import (
    beam_center_range,
    closest_approach_range,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import azimuth_samples, exposure_time
from sar_sim.primitives.geometry.trajectory import arc_pulse_count, centre_range
from sar_sim.primitives.signal.parameters import bandwidth, time_bandwidth_product

TWO_PI = 2 * math.pi

RADIOMETRIES: tuple[str, ...] = ("normalized", "radar_equation")

LINK_BUDGET_STEPS: tuple[Step, ...] = (
    Step(
        title="Antenna gain",
        text=(
            r"The same antenna transmits and receives, with the gain of its aperture: "
            r"$G = D = 4\pi\,\eta_{az}\eta_{el} L_a W_a/\lambda^2$. The taper efficiency "
            r"$\eta_{az}\eta_{el}$ is 1 for the ideal aperture and lower for a tapered array."
        ),
        equation=r"G = D = \frac{4\pi\,\eta_{az}\eta_{el}\,L_a W_a}{\lambda^{2}}",
        primitives=(aperture_directivity,),
    ),
    Step(
        title="Received power",
        text=(
            r"The target is at the scene centre, at the beam-centre crossing "
            r"$R(\eta_c) = R_0/\cos\theta_{r,c}$. The power it returns falls with $R^4$ "
            r"(spreading out and back), with the system loss $L_s$ and with the two-way "
            r"loss of the medium $L_{atm} = 10^{2\alpha R/10}$, a homogeneous atmosphere of "
            r"specific attenuation $\alpha$ (dB/m, one way)."
        ),
        equation=r"P_r = \frac{P_t\,G^{2}\,\lambda^{2}\,\sigma}{(4\pi)^{3}\,R^{4}\,L_s\,L_{atm}}",
        primitives=(beam_center_range, two_way_atmospheric_loss, received_power),
    ),
    Step(
        title="Receiver noise",
        text=(
            r"The receiver adds thermal noise in the band of the chirp, $B = |K|T$. Its "
            r"system temperature is the antenna temperature plus the noise of the receiver, "
            r"$T_0(F - 1)$ with $T_0 = 290$ K and $F$ the noise figure (linear)."
        ),
        equation=r"N = k\,\left[T_{ant} + T_0(F - 1)\right]\,B",
        primitives=(system_noise_temperature, bandwidth, thermal_noise_power),
    ),
    Step(
        title="The radar equation",
        text=(
            r"One pulse of the target has the signal-to-noise ratio $P_r/N$ in the band $B$, "
            r"before any compression. Putting the two together gives the radar equation."
        ),
        equation=(
            r"\mathrm{SNR}_{in} = \frac{P_t\,G^{2}\,\lambda^{2}\,\sigma}"
            r"{(4\pi)^{3}\,R^{4}\,k\,[T_{ant} + T_0(F - 1)]\,B\,L_s\,L_{atm}}"
        ),
        primitives=(pulse_snr,),
    ),
    Step(
        title="Processing gains",
        text=(
            r"Range compression gains the time-bandwidth product $|K|T^2$ and azimuth "
            r"compression the $N_a$ pulses of the exposure time. The value is ideal: "
            r"rectangular windows, no beam or window loss."
        ),
        equation=(
            r"\mathrm{SNR}_{img} = \mathrm{SNR}_{in} + 10\log_{10}\left(|K|T^{2}\right) "
            r"+ 10\log_{10}N_a"
        ),
        primitives=(time_bandwidth_product, exposure_time, azimuth_samples, image_snr),
    ),
)


@dataclass(frozen=True)
class LinkBudget:
    """Link budget of the reference target at the scene centre, at its beam-centre crossing."""

    wavelength: float  # lambda (m)
    gain: float  # directivity G, transmit and receive (dBi)
    closest_range: float  # R_0 (m)
    beam_center_range: float  # R(eta_c) = R_0 / cos(squint) (m)
    system_loss_factor: float  # linear L_s
    atmospheric_loss_factor: float  # linear two-way L_atm
    received_power: float  # P_r (W)
    noise_factor: float  # linear F
    system_temperature: float  # T_sys (K)
    bandwidth: float  # B = |K| T (Hz)
    noise_power: float  # N = k T_sys B (W)
    snr_in: float  # one pulse before compression (dB)
    time_bandwidth_product: float  # |K| T^2
    range_gain: float  # (dB)
    exposure_time: float  # T_a (s)
    azimuth_samples: int  # N_a
    azimuth_gain: float  # (dB)
    image_snr: float  # ideal, after both compressions (dB)


@stage(
    name="link_budget",
    title="Link budget",
    params=[
        *params_of(Platform, Antenna),
        field_param(Chirp, "pulse_duration"),
        field_param(Chirp, "chirp_rate"),
        *params_of(Hardware),
        Param("rcs", unit="m^2", symbol="\\sigma", description="reference target RCS"),
        Param("trajectory", unit="", description="platform path; None is the straight track"),
    ],
    primitives=[
        wavelength,
        aperture_directivity,
        closest_approach_range,
        beam_center_range,
        centre_range,
        two_way_atmospheric_loss,
        received_power,
        system_noise_temperature,
        bandwidth,
        thermal_noise_power,
        pulse_snr,
        time_bandwidth_product,
        exposure_time,
        azimuth_samples,
        arc_pulse_count,
        image_snr,
    ],
    steps=LINK_BUDGET_STEPS,
)
def link_budget(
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
    transmit_power: float = DEFAULT_TRANSMIT_POWER,
    system_loss: float = DEFAULT_SYSTEM_LOSS,
    atmospheric_attenuation: float = DEFAULT_ATMOSPHERIC_ATTENUATION,
    noise_figure: float = DEFAULT_NOISE_FIGURE,
    antenna_temperature: float = DEFAULT_ANTENNA_TEMPERATURE,
    rcs: float = 1.0,
    beam_pattern: str = "sinc2",
    array: Mapping[str, Any] | None = None,
    trajectory: Trajectory | None = None,
) -> LinkBudget:
    """Link budget of a reference target at the scene centre, at its beam-centre crossing.

    The target sits at the closest-approach range ``R_0`` of the look angle and is seen at the
    centre of both beams, at the range ``R(eta_c) = R_0 / cos(squint)``. The gain is the
    directivity of the antenna, used on transmit and receive; the noise band is the chirp
    bandwidth ``|K| T``. The ideal image SNR adds the range gain ``|K| T^2`` and the azimuth
    gain ``N_a`` (pulses in the exposure time) to the SNR of one pulse.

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
    transmit_power : float, default DEFAULT_TRANSMIT_POWER
        Peak transmit power P_t in W, > 0.
    system_loss : float, default DEFAULT_SYSTEM_LOSS
        System loss L_s in dB, >= 0.
    atmospheric_attenuation : float, default DEFAULT_ATMOSPHERIC_ATTENUATION
        One-way specific attenuation alpha of the medium in dB/m, >= 0.
    noise_figure : float, default DEFAULT_NOISE_FIGURE
        Receiver noise figure F in dB, >= 0.
    antenna_temperature : float, default DEFAULT_ANTENNA_TEMPERATURE
        Antenna noise temperature T_ant in K, >= 0.
    rcs : float, default 1.0
        Radar cross section sigma of the reference target in m^2, > 0.
    beam_pattern : str, default "sinc2"
        Name of the one-way beam pattern, one of ``BEAM_PATTERNS``.
    array : mapping, optional
        ``{"azimuth": plane, "elevation": plane}`` of the phased array, required when
        ``beam_pattern`` is ``"array"`` (each plane as in ``plane_beam``).
    trajectory : Trajectory or None, default None
        The platform path. On a circular or helical one the beam is steered at the scene centre,
        so the reference range is the slant range ``R_c`` from the track's mean height (the
        altitude plus half the helix climb) to the centre (``closest_range`` is the same), the
        look angle and squint are not used, and ``N_a`` is the pulse count of the arc, whose
        duration is the exposure time (R-LNK-37).

    Returns
    -------
    LinkBudget
        The gain, ranges, losses, received power, noise, the SNR of one pulse and the
        ideal image SNR with its range and azimuth gains.

    Raises
    ------
    ValueError
        If an argument is invalid, ``beam_pattern`` is unknown or ``array`` does not match it.
    """
    lam = wavelength(carrier_frequency)
    az, el = antenna_planes(beam_pattern, lam, antenna_length, antenna_height, array)
    gain = antenna_directivity(az, el)
    curved = trajectory is not None and trajectory.is_curved()
    if trajectory is not None and curved:
        climb = 0.0 if trajectory.pitch is None else trajectory.pitch * trajectory.arc_span / TWO_PI
        r0 = rc = float(centre_range(trajectory.radius, altitude + climb / 2))
    else:
        r0 = closest_approach_range(altitude, look_angle)
        rc = beam_center_range(r0, squint)
    l_s = 10 ** (system_loss / 10)
    l_atm = two_way_atmospheric_loss(atmospheric_attenuation, rc)
    p_r = received_power(transmit_power, 10 ** (gain / 10), lam, rcs, rc, l_s, l_atm)
    t_sys = system_noise_temperature(antenna_temperature, noise_figure)
    b = bandwidth(pulse_duration, chirp_rate)
    n = thermal_noise_power(t_sys, b)
    snr = pulse_snr(p_r, n)
    tbp = time_bandwidth_product(pulse_duration, chirp_rate)
    if trajectory is not None and curved:
        t_a = trajectory.arc_span * trajectory.radius / velocity
        n_a = arc_pulse_count(trajectory.arc_span, velocity, trajectory.radius, prf)
    else:
        t_a = exposure_time(lam, rc, az.equivalent_length, velocity, squint)
        n_a = azimuth_samples(t_a, prf)
    return LinkBudget(
        wavelength=lam,
        gain=gain,
        closest_range=r0,
        beam_center_range=rc,
        system_loss_factor=l_s,
        atmospheric_loss_factor=l_atm,
        received_power=p_r,
        noise_factor=10 ** (noise_figure / 10),
        system_temperature=t_sys,
        bandwidth=b,
        noise_power=n,
        snr_in=snr,
        time_bandwidth_product=tbp,
        range_gain=10 * math.log10(tbp),
        exposure_time=t_a,
        azimuth_samples=n_a,
        azimuth_gain=10 * math.log10(n_a),
        image_snr=image_snr(snr, tbp, n_a),
    )
