"""Geometry of a stored (real) raw data set: where its samples sit and how it points."""

import math

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive

_NEAR_RANGE = Param("near_range", unit="m", symbol="R_{near}")
_PULSE_DURATION = Param("pulse_duration", unit="s", symbol="T")
_SAMPLING_RATE = Param("sampling_rate", unit="Hz", symbol="f_s")
_DOPPLER_CENTROID = Param("doppler_centroid", unit="Hz", symbol="f_{\\eta_c}")
_VELOCITY = Param("velocity", unit="m/s", symbol="V_r")
_WAVELENGTH = Param("wavelength", unit="m", symbol="\\lambda")
_ALTITUDE = Param("altitude", unit="m", symbol="H")
_SLANT_RANGE = Param("slant_range", unit="m", symbol="R")


@primitive(
    name="pulse_centre_near_range",
    group="geometry",
    equation=r"R_{0,pc} = R_{near} - \frac{c\,T}{4}",
    symbols={
        "R_{0,pc}": "slant range of column 0 under the pulse-centre convention (m)",
        "R_{near}": "slant range of column 0 at the receive-window start (m)",
        "c": "speed of light (m/s)",
        "T": "pulse duration (s)",
    },
    params=[_NEAR_RANGE, _PULSE_DURATION],
)
def pulse_centre_near_range(near_range: float, pulse_duration: float) -> float:
    """Convert a window-start near range to the simulator's pulse-centre convention.

    The echo of a target at range R starts at 2R/c in a window-start reference and is centred
    on 2R/c in the simulator; the centre sits T/2 after the start, i.e. cT/4 in range.

    Parameters
    ----------
    near_range : float
        Slant range of column 0 at the receive-window start, R_near in meters, > 0.
    pulse_duration : float
        Pulse duration T in seconds, > 0.

    Returns
    -------
    float
        R_{0,pc} in meters.

    Raises
    ------
    ValueError
        If ``near_range <= 0`` or ``pulse_duration <= 0``.
    """
    _check_positive("near_range", near_range)
    _check_positive("pulse_duration", pulse_duration)
    return near_range - SPEED_OF_LIGHT * pulse_duration / 4


@primitive(
    name="near_range_sample_index",
    group="geometry",
    equation=r"m_0 = \mathrm{round}\!\left(\frac{2 R_{0,pc} f_s}{c}\right)",
    symbols={
        "m_0": "range sample index of column 0 on the absolute range-time axis",
        "R_{0,pc}": "slant range of column 0, pulse-centre convention (m)",
        "f_s": "range sampling rate (Hz)",
        "c": "speed of light (m/s)",
    },
    params=[
        Param("near_range", unit="m", symbol="R_{0,pc}"),
        _SAMPLING_RATE,
    ],
)
def near_range_sample_index(near_range: float, sampling_rate: float) -> int:
    """Absolute sample index of the first column, from its pulse-centre slant range.

    Parameters
    ----------
    near_range : float
        Slant range of column 0, R_{0,pc} in meters, > 0.
    sampling_rate : float
        Range sampling rate f_s in Hz, > 0.

    Returns
    -------
    int
        m_0, the index of column 0 counted from zero round-trip delay.

    Raises
    ------
    ValueError
        If ``near_range <= 0`` or ``sampling_rate <= 0``.
    """
    _check_positive("near_range", near_range)
    _check_positive("sampling_rate", sampling_rate)
    return int(round(2 * near_range * sampling_rate / SPEED_OF_LIGHT))


@primitive(
    name="squint_from_doppler_centroid",
    group="geometry",
    equation=r"\theta_{r,c} = \arcsin\!\left(\frac{f_{\eta_c}\,\lambda}{2 V_r}\right)",
    symbols={
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "f_{\\eta_c}": "Doppler centroid frequency (Hz)",
        "\\lambda": "carrier wavelength (m)",
        "V_r": "platform velocity (m/s)",
    },
    params=[_DOPPLER_CENTROID, _VELOCITY, _WAVELENGTH],
)
def squint_from_doppler_centroid(
    doppler_centroid: float, velocity: float, wavelength: float
) -> float:
    """Squint angle that gives a measured Doppler centroid (inverse of ``doppler_centroid``).

    Parameters
    ----------
    doppler_centroid : float
        Doppler centroid f_{eta_c} in Hz (sign = forward squint).
    velocity : float
        Platform velocity V_r in m/s, > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    float
        theta_{r,c} in radians.

    Raises
    ------
    ValueError
        If ``velocity <= 0``, ``wavelength <= 0`` or the implied squint exceeds 45 degrees.
    """
    _check_positive("velocity", velocity)
    _check_positive("wavelength", wavelength)
    ratio = doppler_centroid * wavelength / (2 * velocity)
    if abs(ratio) > math.sin(math.pi / 4):
        raise ValueError(
            f"doppler_centroid {doppler_centroid} Hz implies a squint above 45 degrees."
        )
    return math.asin(ratio)


@primitive(
    name="look_angle_from_range",
    group="geometry",
    equation=r"\theta_l = \arccos\!\left(\frac{H}{R}\right)",
    symbols={
        "\\theta_l": "look (off-nadir) angle (rad)",
        "H": "platform altitude (m)",
        "R": "slant range at closest approach (m)",
    },
    params=[_ALTITUDE, _SLANT_RANGE],
)
def look_angle_from_range(altitude: float, slant_range: float) -> float:
    """Look angle that puts the closest-approach range at ``slant_range`` (flat Earth).

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    slant_range : float
        Slant range R in meters, > altitude.

    Returns
    -------
    float
        theta_l in radians, in (0, pi/2).

    Raises
    ------
    ValueError
        Unless ``0 < altitude < slant_range``.
    """
    if not 0 < altitude < slant_range:
        raise ValueError(
            f"need 0 < altitude < slant_range, got altitude {altitude}, slant_range {slant_range}."
        )
    return math.acos(altitude / slant_range)
