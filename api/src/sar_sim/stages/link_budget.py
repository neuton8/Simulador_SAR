"""Link budget stage: radar equation, receiver noise and the ideal SNR of a reference target."""

import math
from collections.abc import Mapping
from typing import Any

from sar_sim.core.registry import Param, Step, stage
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
from sar_sim.primitives.signal.parameters import bandwidth, time_bandwidth_product

RADIOMETRIES: tuple[str, ...] = ("normalized", "radar_equation")
DEFAULT_TRANSMIT_POWER = 1000.0  # W, peak
DEFAULT_SYSTEM_LOSS = 3.0  # dB
DEFAULT_ATMOSPHERIC_ATTENUATION = 1.3e-5  # dB/m one-way (0.013 dB/km, X-band clear air)
DEFAULT_NOISE_FIGURE = 3.0  # dB
DEFAULT_ANTENNA_TEMPERATURE = 290.0  # K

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


@stage(
    name="link_budget",
    title="Link budget",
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
        Param("rcs", unit="m^2", symbol="\\sigma", description="reference target RCS"),
        Param("beam_pattern", unit="", description="sinc2 (ideal aperture) or array"),
        Param(
            "array",
            unit="",
            description="phased-array planes (azimuth, elevation) when beam_pattern is 'array'",
        ),
    ],
    primitives=[
        wavelength,
        aperture_directivity,
        closest_approach_range,
        beam_center_range,
        two_way_atmospheric_loss,
        received_power,
        system_noise_temperature,
        bandwidth,
        thermal_noise_power,
        pulse_snr,
        time_bandwidth_product,
        exposure_time,
        azimuth_samples,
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
) -> dict[str, float | int]:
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

    Returns
    -------
    dict
        ``wavelength`` (m), ``gain`` (dBi), ``closest_range`` and ``beam_center_range`` (m),
        ``system_loss_factor`` and ``atmospheric_loss_factor`` (linear), ``received_power``
        (W), ``noise_factor`` (linear F), ``system_temperature`` (K), ``bandwidth`` (Hz),
        ``noise_power`` (W), ``snr_in`` (dB, one pulse before compression),
        ``time_bandwidth_product``, ``range_gain`` (dB), ``exposure_time`` (s),
        ``azimuth_samples`` (int), ``azimuth_gain`` (dB) and ``image_snr`` (dB, ideal).

    Raises
    ------
    ValueError
        If an argument is invalid, ``beam_pattern`` is unknown or ``array`` does not match it.
    """
    lam = wavelength(carrier_frequency)
    az, el = antenna_planes(beam_pattern, lam, antenna_length, antenna_height, array)
    gain = antenna_directivity(az, el)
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
    t_a = exposure_time(lam, rc, az.equivalent_length, velocity, squint)
    n_a = azimuth_samples(t_a, prf)
    return {
        "wavelength": lam,
        "gain": gain,
        "closest_range": r0,
        "beam_center_range": rc,
        "system_loss_factor": l_s,
        "atmospheric_loss_factor": l_atm,
        "received_power": p_r,
        "noise_factor": 10 ** (noise_figure / 10),
        "system_temperature": t_sys,
        "bandwidth": b,
        "noise_power": n,
        "snr_in": snr,
        "time_bandwidth_product": tbp,
        "range_gain": 10 * math.log10(tbp),
        "exposure_time": t_a,
        "azimuth_samples": n_a,
        "azimuth_gain": 10 * math.log10(n_a),
        "image_snr": image_snr(snr, tbp, n_a),
    }
