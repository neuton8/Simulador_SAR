"""Azimuth (slow-time) parameters of the rectilinear model with V_s = V_g = V_r."""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import (
    _check_positive,
    _check_squint,
    platform_position,
)

_VELOCITY = Param("velocity", unit="m/s", symbol="V_r")
_SQUINT = Param("squint", unit="rad", symbol="\\theta_{r,c}")
_WAVELENGTH = Param("wavelength", unit="m", symbol="\\lambda")
_ANTENNA = Param("antenna_length", unit="m", symbol="L_a")
_PRF = Param("prf", unit="Hz", symbol="\\mathrm{PRF}")
_EXPOSURE = Param("exposure_time", unit="s", symbol="T_a")


@primitive(
    name="doppler_centroid",
    group="geometry",
    equation=r"f_{\eta_c} = \frac{2\,V_r\sin\theta_{r,c}}{\lambda}",
    symbols={
        "f_{\\eta_c}": "Doppler centroid frequency (Hz)",
        "V_r": "platform velocity (m/s)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\lambda": "carrier wavelength (m)",
    },
    params=[_VELOCITY, _SQUINT, _WAVELENGTH],
    reference="Handout eq. (5.33)",
)
def doppler_centroid(velocity: float, squint: float, wavelength: float) -> float:
    """Doppler frequency at the beam-centre crossing (handout eq. 5.33).

    Parameters
    ----------
    velocity : float
        Platform velocity V_r in m/s, > 0.
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    float
        f_{eta_c} in Hz; positive for forward squint.

    Raises
    ------
    ValueError
        If ``velocity <= 0``, ``wavelength <= 0`` or ``abs(squint) >= pi/2``.
    """
    _check_positive("velocity", velocity)
    _check_squint(squint)
    _check_positive("wavelength", wavelength)
    return 2 * velocity * math.sin(squint) / wavelength


@primitive(
    name="doppler_bandwidth",
    group="geometry",
    equation=r"\Delta f_{dop} = \frac{0.886\cdot 2\,V_r\cos\theta_{r,c}}{L_a}",
    symbols={
        "\\Delta f_{dop}": "Doppler bandwidth of a target (Hz)",
        "V_r": "platform velocity (m/s)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "L_a": "antenna length in azimuth (m)",
    },
    params=[_VELOCITY, _SQUINT, _ANTENNA],
    reference="Handout eq. (5.37)",
)
def doppler_bandwidth(velocity: float, squint: float, antenna_length: float) -> float:
    """Doppler bandwidth swept while the target is inside the 3 dB beam (handout eq. 5.37).

    Parameters
    ----------
    velocity : float
        Platform velocity V_r in m/s, > 0 (V_s = V_r here).
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.
    antenna_length : float
        Antenna length L_a in meters, > 0.

    Returns
    -------
    float
        Delta f_dop in Hz.

    Raises
    ------
    ValueError
        If ``velocity <= 0``, ``antenna_length <= 0`` or ``abs(squint) >= pi/2``.
    """
    _check_positive("velocity", velocity)
    _check_squint(squint)
    _check_positive("antenna_length", antenna_length)
    return 0.886 * 2 * velocity * math.cos(squint) / antenna_length


@primitive(
    name="doppler_beam_angle",
    group="geometry",
    equation=(
        r"\theta = \arcsin\!\left(\sin\theta_{r,c} + \frac{\lambda\,\Delta f_\eta}{2V_r}\right)"
        r" - \theta_{r,c}"
    ),
    symbols={
        "\\theta": "azimuth angle from the beam centre (rad)",
        "\\Delta f_\\eta": "Doppler frequency minus the centroid (Hz)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\lambda": "carrier wavelength (m)",
        "V_r": "platform velocity (m/s)",
    },
    params=[_WAVELENGTH, _VELOCITY, _SQUINT],
)
def doppler_beam_angle(
    doppler_offset: np.ndarray, wavelength: float, velocity: float, squint: float
) -> np.ndarray:
    """Azimuth angle from the beam centre that a Doppler frequency comes from.

    Parameters
    ----------
    doppler_offset : array_like
        Doppler frequency minus the Doppler centroid, Delta f_eta, in Hz (on squint-corrected
        data the centroid is 0 Hz and this is the frequency itself).
    wavelength : float
        Wavelength lambda in meters, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.

    Returns
    -------
    numpy.ndarray
        Angle in radians, same shape as ``doppler_offset``, float64.

    Raises
    ------
    ValueError
        If ``wavelength`` or ``velocity`` is not > 0, ``abs(squint) >= pi/2`` or
        ``abs(sin(theta_rc) + lambda Delta f / (2 V_r)) >= 1``.
    """
    doppler_offset = np.asarray(doppler_offset, dtype=float)
    _check_positive("wavelength", wavelength)
    _check_positive("velocity", velocity)
    _check_squint(squint)
    sine = math.sin(squint) + wavelength * doppler_offset / (2 * velocity)
    if np.any(np.abs(sine) >= 1):
        raise ValueError(
            f"|sin(theta_rc) + lambda df / (2 V_r)| must be < 1, got "
            f"{float(np.max(np.abs(sine))):.6g}."
        )
    return np.arcsin(sine) - squint


@primitive(
    name="azimuth_oversampling",
    group="geometry",
    equation=r"\alpha_{os,a} = \frac{\mathrm{PRF}}{\Delta f_{dop}}",
    symbols={
        "\\alpha_{os,a}": "azimuth oversampling ratio",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
        "\\Delta f_{dop}": "Doppler bandwidth (Hz)",
    },
    params=[_PRF, Param("doppler_bandwidth", unit="Hz", symbol="\\Delta f_{dop}")],
    reference="Handout p. 109",
)
def azimuth_oversampling(prf: float, doppler_bandwidth: float) -> float:
    """Ratio between the PRF and the Doppler bandwidth (handout p.109).

    Parameters
    ----------
    prf : float
        Pulse repetition frequency in Hz, > 0.
    doppler_bandwidth : float
        Doppler bandwidth in Hz, > 0.

    Returns
    -------
    float
        alpha_{os,a}; below 1 the azimuth spectrum aliases.

    Raises
    ------
    ValueError
        If ``prf <= 0`` or ``doppler_bandwidth <= 0``.
    """
    _check_positive("prf", prf)
    _check_positive("doppler_bandwidth", doppler_bandwidth)
    return prf / doppler_bandwidth


@primitive(
    name="exposure_time",
    group="geometry",
    equation=r"T_a = \frac{0.886\,\lambda\,R(\eta_c)}{L_a\,V_r\cos\theta_{r,c}}",
    symbols={
        "T_a": "target exposure time (s)",
        "\\lambda": "carrier wavelength (m)",
        "R(\\eta_c)": "slant range at the beam-centre crossing (m)",
        "L_a": "antenna length in azimuth (m)",
        "V_r": "platform velocity (m/s)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
    },
    params=[
        _WAVELENGTH,
        Param("beam_center_range", unit="m", symbol="R(\\eta_c)"),
        _ANTENNA,
        _VELOCITY,
        _SQUINT,
    ],
    reference="Handout eq. (5.38)",
)
def exposure_time(
    wavelength: float,
    beam_center_range: float,
    antenna_length: float,
    velocity: float,
    squint: float,
) -> float:
    """Time a target stays inside the 3 dB azimuth beam (handout eq. 5.38).

    Parameters
    ----------
    wavelength : float
        Wavelength lambda in meters, > 0.
    beam_center_range : float
        Slant range R(eta_c) in meters, > 0.
    antenna_length : float
        Antenna length L_a in meters, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0 (V_g = V_r here).
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.

    Returns
    -------
    float
        T_a in seconds.

    Raises
    ------
    ValueError
        If a positive argument is not positive or ``abs(squint) >= pi/2``.
    """
    _check_positive("wavelength", wavelength)
    _check_positive("beam_center_range", beam_center_range)
    _check_positive("antenna_length", antenna_length)
    _check_positive("velocity", velocity)
    _check_squint(squint)
    return 0.886 * wavelength * beam_center_range / (antenna_length * velocity * math.cos(squint))


@primitive(
    name="azimuth_fm_rate",
    group="geometry",
    equation=r"K_a = \frac{2\,V_r^{2}\cos^{3}\theta_{r,c}}{\lambda\,R_0}",
    symbols={
        "K_a": "azimuth FM rate (Hz/s)",
        "V_r": "platform velocity (m/s)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\lambda": "carrier wavelength (m)",
        "R_0": "slant range at closest approach (m)",
    },
    params=[
        _VELOCITY,
        _SQUINT,
        _WAVELENGTH,
        Param("closest_range", unit="m", symbol="R_0"),
    ],
    reference="Handout eq. (5.39)",
)
def azimuth_fm_rate(
    velocity: float, squint: float, wavelength: float, closest_range: float
) -> float:
    """Doppler (azimuth FM) rate at the beam-centre crossing (handout eq. 5.39).

    Parameters
    ----------
    velocity : float
        Platform velocity V_r in m/s, > 0.
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.
    wavelength : float
        Wavelength lambda in meters, > 0.
    closest_range : float
        R_0 in meters, > 0.

    Returns
    -------
    float
        K_a in Hz/s (magnitude; the Doppler frequency decreases with time).

    Raises
    ------
    ValueError
        If a positive argument is not positive or ``abs(squint) >= pi/2``.
    """
    _check_positive("velocity", velocity)
    _check_squint(squint)
    _check_positive("wavelength", wavelength)
    _check_positive("closest_range", closest_range)
    return 2 * velocity**2 * math.cos(squint) ** 3 / (wavelength * closest_range)


@primitive(
    name="synthetic_aperture_length",
    group="geometry",
    equation=r"L_s = \frac{R_0\,\theta_{bw}}{\cos\theta_{r,c}}",
    symbols={
        "L_s": "synthetic aperture length (m)",
        "R_0": "slant range at closest approach (m)",
        "\\theta_{bw}": "azimuth beamwidth (rad)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
    },
    params=[
        Param("closest_range", unit="m", symbol="R_0"),
        Param("azimuth_beamwidth", unit="rad", symbol="\\theta_{bw}"),
        _SQUINT,
    ],
    reference="Handout eq. (5.51)",
)
def synthetic_aperture_length(
    closest_range: float, azimuth_beamwidth: float, squint: float
) -> float:
    """Length of the path flown while a target is in the beam (handout eq. 5.51, V_s = V_g).

    Parameters
    ----------
    closest_range : float
        R_0 in meters, > 0.
    azimuth_beamwidth : float
        Azimuth beamwidth theta_bw in radians, > 0.
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.

    Returns
    -------
    float
        L_s in meters.

    Raises
    ------
    ValueError
        If a positive argument is not positive or ``abs(squint) >= pi/2``.
    """
    _check_positive("closest_range", closest_range)
    _check_positive("azimuth_beamwidth", azimuth_beamwidth)
    _check_squint(squint)
    return closest_range * azimuth_beamwidth / math.cos(squint)


@primitive(
    name="synthetic_aperture_endpoints",
    group="geometry",
    equation=(
        r"\mathbf{P}_{start} = \mathbf{P}\!\left(\eta_c - \tfrac{T_a}{2}\right),\qquad "
        r"\mathbf{P}_{end} = \mathbf{P}\!\left(\eta_c + \tfrac{T_a}{2}\right)"
    ),
    symbols={
        "\\mathbf{P}_{start}": "platform position when the target enters the beam (m)",
        "\\mathbf{P}_{end}": "platform position when the target leaves the beam (m)",
        "\\eta_c": "beam-centre crossing time (s)",
        "T_a": "target exposure time (s)",
        "V_r": "platform velocity (m/s)",
        "H": "platform altitude (m)",
    },
    params=[
        Param("beam_center_time", unit="s", symbol="\\eta_c"),
        _EXPOSURE,
        _VELOCITY,
        Param("altitude", unit="m", symbol="H"),
    ],
)
def synthetic_aperture_endpoints(
    beam_center_time: float, exposure_time: float, velocity: float, altitude: float
) -> tuple[np.ndarray, np.ndarray]:
    """Platform positions at the start and end of the target exposure.

    Parameters
    ----------
    beam_center_time : float
        Beam-centre crossing time eta_c in seconds.
    exposure_time : float
        Exposure time T_a in seconds, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    altitude : float
        Platform altitude H in meters, > 0.

    Returns
    -------
    tuple of numpy.ndarray
        ``(start, end)``, each shape (3,) in meters.

    Raises
    ------
    ValueError
        If ``exposure_time <= 0``, ``velocity <= 0`` or ``altitude <= 0``.
    """
    _check_positive("exposure_time", exposure_time)
    start = platform_position(beam_center_time - exposure_time / 2, velocity, altitude)
    end = platform_position(beam_center_time + exposure_time / 2, velocity, altitude)
    return start, end


@primitive(
    name="azimuth_resolution",
    group="geometry",
    equation=r"\rho_a = \frac{L_a}{2}\,\gamma_{w,a}",
    symbols={
        "\\rho_a": "azimuth resolution (m)",
        "L_a": "antenna length in azimuth (m)",
        "\\gamma_{w,a}": "azimuth IRW broadening factor of the processing window",
    },
    params=[_ANTENNA, Param("broadening_factor", unit="", symbol="\\gamma_{w,a}")],
    reference="Handout eq. (5.47)",
)
def azimuth_resolution(antenna_length: float, broadening_factor: float = 1.0) -> float:
    """Processed azimuth resolution (handout eq. 5.47 with V_g = V_s).

    It does not depend on the transmitted chirp, range or wavelength.

    Parameters
    ----------
    antenna_length : float
        Antenna length L_a in meters, > 0.
    broadening_factor : float, default 1.0
        IRW broadening gamma_{w,a} of the azimuth window, > 0.

    Returns
    -------
    float
        rho_a in meters.

    Raises
    ------
    ValueError
        If ``antenna_length <= 0`` or ``broadening_factor <= 0``.
    """
    _check_positive("antenna_length", antenna_length)
    _check_positive("broadening_factor", broadening_factor)
    return antenna_length / 2 * broadening_factor


@primitive(
    name="azimuth_samples",
    group="geometry",
    equation=r"N_a = \left\lceil T_a\,\mathrm{PRF} \right\rceil",
    symbols={
        "N_a": "azimuth samples (pulses) recorded per target",
        "T_a": "target exposure time (s)",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
    },
    params=[_EXPOSURE, _PRF],
)
def azimuth_samples(exposure_time: float, prf: float) -> int:
    """Number of pulses that illuminate a target during its exposure.

    Parameters
    ----------
    exposure_time : float
        Exposure time T_a in seconds, > 0.
    prf : float
        Pulse repetition frequency in Hz, > 0.

    Returns
    -------
    int
        N_a.

    Raises
    ------
    ValueError
        If ``exposure_time <= 0`` or ``prf <= 0``.
    """
    _check_positive("exposure_time", exposure_time)
    _check_positive("prf", prf)
    return math.ceil(exposure_time * prf)
