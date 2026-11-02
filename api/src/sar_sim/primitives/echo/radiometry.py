"""Radiometry: the radar equation, receiver noise and the SNR of a point target."""

import math

import numpy as np

from sar_sim.core.constants import BOLTZMANN, REFERENCE_TEMPERATURE
from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive


def _check_positive_finite(name: str, value: float) -> None:
    """Raise ValueError unless ``value`` is finite and > 0."""
    _check_positive(name, value)
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}.")


def _scalar_or_array(out: np.ndarray) -> np.ndarray | float:
    """A float for a 0-d result, the array otherwise."""
    return float(out) if np.ndim(out) == 0 else out


@primitive(
    name="received_power",
    group="echo",
    equation=r"P_r = \frac{P_t\,G^{2}\,\lambda^{2}\,\sigma}{(4\pi)^{3}\,R^{4}\,L_s\,L_{atm}}",
    symbols={
        "P_r": "received power at the beam centre (W)",
        "P_t": "peak transmit power (W)",
        "G": "antenna gain, linear, the same on transmit and receive",
        "\\lambda": "wavelength (m)",
        "\\sigma": "radar cross section of the target (m^2)",
        "R": "slant range (m)",
        "L_s": "system loss, linear, >= 1",
        "L_{atm}": "two-way atmospheric loss, linear, >= 1",
    },
    params=[
        Param("transmit_power", unit="W", symbol="P_t"),
        Param("rcs", unit="m^2", symbol="\\sigma"),
        Param("system_loss", unit="", symbol="L_s"),
    ],
)
def received_power(
    transmit_power: float,
    gain: float,
    wavelength: float,
    rcs: float,
    slant_range: np.ndarray | float,
    system_loss: float,
    atmospheric_loss: np.ndarray | float,
) -> np.ndarray | float:
    """Power received from a point target at the beam centre (radar equation), in W.

    Parameters
    ----------
    transmit_power : float
        Peak transmit power P_t in W, finite and > 0.
    gain : float
        Antenna gain G (linear, not dB) used on transmit and receive, finite and > 0.
    wavelength : float
        Wavelength lambda in meters, finite and > 0.
    rcs : float
        Radar cross section sigma in m^2, finite and > 0.
    slant_range : array_like of float
        Slant range R in meters, all > 0.
    system_loss : float
        System loss L_s (linear), >= 1.
    atmospheric_loss : array_like of float
        Two-way atmospheric loss L_atm (linear), all >= 1; broadcasts with ``slant_range``.

    Returns
    -------
    float or numpy.ndarray
        P_r in W: a float for scalar inputs, an array of the broadcast shape otherwise.

    Raises
    ------
    ValueError
        If ``transmit_power``, ``gain``, ``wavelength`` or ``rcs`` is not finite and > 0, a
        range is ``<= 0``, ``system_loss < 1``, an atmospheric loss is ``< 1`` or the two
        arrays do not broadcast.
    """
    _check_positive_finite("transmit_power", transmit_power)
    _check_positive_finite("gain", gain)
    _check_positive_finite("wavelength", wavelength)
    _check_positive_finite("rcs", rcs)
    slant_range = np.asarray(slant_range, dtype=float)
    atmospheric_loss = np.asarray(atmospheric_loss, dtype=float)
    if not np.all(slant_range > 0):
        raise ValueError("slant_range must be > 0.")
    if not system_loss >= 1:
        raise ValueError(f"system_loss must be >= 1 (linear), got {system_loss}.")
    if not np.all(atmospheric_loss >= 1):
        raise ValueError("atmospheric_loss must be >= 1 (linear).")
    np.broadcast_shapes(slant_range.shape, atmospheric_loss.shape)
    out = (
        transmit_power
        * gain**2
        * wavelength**2
        * rcs
        / ((4 * math.pi) ** 3 * slant_range**4 * system_loss * atmospheric_loss)
    )
    return _scalar_or_array(out)


@primitive(
    name="two_way_atmospheric_loss",
    group="echo",
    equation=r"L_{atm} = 10^{2\alpha R/10}",
    symbols={
        "L_{atm}": "two-way atmospheric loss, linear",
        "\\alpha": "one-way specific attenuation of the medium (dB/m)",
        "R": "slant range (m)",
    },
    params=[Param("attenuation", unit="dB/m", symbol="\\alpha")],
)
def two_way_atmospheric_loss(
    attenuation: float, slant_range: np.ndarray | float
) -> np.ndarray | float:
    """Two-way loss of a homogeneous medium, linear and >= 1.

    The wave crosses the range twice, so the loss in dB is ``2 * alpha * R``.

    Parameters
    ----------
    attenuation : float
        One-way specific attenuation alpha in dB/m, finite and >= 0.
    slant_range : array_like of float
        Slant range R in meters, all > 0.

    Returns
    -------
    float or numpy.ndarray
        L_atm (linear): a float for a scalar range, an array of its shape otherwise.

    Raises
    ------
    ValueError
        If ``attenuation`` is negative or not finite, or a range is ``<= 0``.
    """
    if not math.isfinite(attenuation) or attenuation < 0:
        raise ValueError(f"attenuation must be finite and >= 0, got {attenuation}.")
    slant_range = np.asarray(slant_range, dtype=float)
    if not np.all(slant_range > 0):
        raise ValueError("slant_range must be > 0.")
    out = 10 ** (2 * attenuation * slant_range / 10)
    return _scalar_or_array(out)


@primitive(
    name="system_noise_temperature",
    group="echo",
    equation=r"T_{sys} = T_{ant} + T_0\left(10^{F/10} - 1\right)",
    symbols={
        "T_{sys}": "system noise temperature (K)",
        "T_{ant}": "antenna noise temperature (K)",
        "T_0": "reference temperature, 290 K",
        "F": "receiver noise figure (dB)",
    },
    params=[
        Param("antenna_temperature", unit="K", symbol="T_{ant}"),
        Param("noise_figure", unit="dB", symbol="F"),
    ],
)
def system_noise_temperature(antenna_temperature: float, noise_figure: float) -> float:
    """System noise temperature T_ant + T_0 (F - 1), in K.

    Parameters
    ----------
    antenna_temperature : float
        Antenna noise temperature T_ant in K, finite and >= 0.
    noise_figure : float
        Receiver noise figure F in dB, finite and >= 0.

    Returns
    -------
    float
        T_sys in K.

    Raises
    ------
    ValueError
        If ``antenna_temperature`` or ``noise_figure`` is negative or not finite.
    """
    if not math.isfinite(antenna_temperature) or antenna_temperature < 0:
        raise ValueError(f"antenna_temperature must be finite and >= 0, got {antenna_temperature}.")
    if not math.isfinite(noise_figure) or noise_figure < 0:
        raise ValueError(f"noise_figure must be finite and >= 0, got {noise_figure}.")
    return antenna_temperature + REFERENCE_TEMPERATURE * (10 ** (noise_figure / 10) - 1)


@primitive(
    name="thermal_noise_power",
    group="echo",
    equation=r"N = k\,T_{sys}\,B",
    symbols={
        "N": "thermal noise power in the receiver band (W)",
        "k": "Boltzmann constant, 1.380649e-23 J/K",
        "T_{sys}": "system noise temperature (K)",
        "B": "noise bandwidth, the chirp bandwidth (Hz)",
    },
)
def thermal_noise_power(system_temperature: float, bandwidth: float) -> float:
    """Thermal noise power k T_sys B in W.

    Parameters
    ----------
    system_temperature : float
        System noise temperature T_sys in K, > 0.
    bandwidth : float
        Noise bandwidth B in Hz, > 0.

    Returns
    -------
    float
        N in W.

    Raises
    ------
    ValueError
        If ``system_temperature`` or ``bandwidth`` is not > 0.
    """
    _check_positive("system_temperature", system_temperature)
    _check_positive("bandwidth", bandwidth)
    return BOLTZMANN * system_temperature * bandwidth


@primitive(
    name="pulse_snr",
    group="echo",
    equation=r"\mathrm{SNR}_{in} = 10\log_{10}\frac{P_r}{N}",
    symbols={
        "\\mathrm{SNR}_{in}": "SNR of one pulse in the band B, before compression (dB)",
        "P_r": "received power (W)",
        "N": "thermal noise power in the band B (W)",
    },
)
def pulse_snr(received_power: float, noise_power: float) -> float:
    """SNR of one pulse in the noise band, before compression, in dB.

    Parameters
    ----------
    received_power : float
        Received power P_r in W, > 0.
    noise_power : float
        Noise power N in W, > 0.

    Returns
    -------
    float
        SNR_in in dB.

    Raises
    ------
    ValueError
        If ``received_power`` or ``noise_power`` is not > 0.
    """
    _check_positive("received_power", received_power)
    _check_positive("noise_power", noise_power)
    return 10 * math.log10(received_power / noise_power)


@primitive(
    name="image_snr",
    group="echo",
    equation=(
        r"\mathrm{SNR}_{img} = \mathrm{SNR}_{in} + 10\log_{10}\left(|K|T^{2}\right) "
        r"+ 10\log_{10}N_a"
    ),
    symbols={
        "\\mathrm{SNR}_{img}": "ideal SNR of the focused target (dB)",
        "\\mathrm{SNR}_{in}": "SNR of one pulse before compression (dB)",
        "K": "chirp rate (Hz/s)",
        "T": "pulse duration (s)",
        "|K|T^{2}": "time-bandwidth product, the range compression gain",
        "N_a": "pulses in the exposure time, the azimuth compression gain",
    },
)
def image_snr(snr_in: float, time_bandwidth_product: float, azimuth_samples: int) -> float:
    """Ideal SNR of the focused target in dB: range gain BT times azimuth gain N_a.

    Rectangular windows and no beam loss: the best the processing can reach.

    Parameters
    ----------
    snr_in : float
        SNR of one pulse before compression in dB, finite.
    time_bandwidth_product : float
        Time-bandwidth product |K| T^2 (range compression gain), > 0.
    azimuth_samples : int
        Pulses N_a in the exposure time (azimuth compression gain), >= 1.

    Returns
    -------
    float
        SNR_img in dB.

    Raises
    ------
    ValueError
        If ``snr_in`` is not finite, ``time_bandwidth_product <= 0`` or
        ``azimuth_samples < 1``.
    """
    if not math.isfinite(snr_in):
        raise ValueError(f"snr_in must be finite, got {snr_in}.")
    _check_positive("time_bandwidth_product", time_bandwidth_product)
    if azimuth_samples < 1:
        raise ValueError(f"azimuth_samples must be >= 1, got {azimuth_samples}.")
    return snr_in + 10 * math.log10(time_bandwidth_product) + 10 * math.log10(azimuth_samples)
