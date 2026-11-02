"""Flat-Earth acquisition geometry: platform, target and the range equation.

Frame (SI): x is azimuth (flight direction), y is ground range (right-looking) and z is up,
with the ground at z = 0. The platform flies along ``(V_r eta, 0, H)``.
"""

import math

import numpy as np

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive

_ALTITUDE = Param("altitude", unit="m", symbol="H")
_VELOCITY = Param("velocity", unit="m/s", symbol="V_r")
_LOOK = Param("look_angle", unit="rad", symbol="\\theta_l")
_SQUINT = Param("squint", unit="rad", symbol="\\theta_{r,c}")
_R0 = Param("closest_range", unit="m", symbol="R_0")


def _check_positive(name: str, value: float) -> None:
    """Raise ValueError unless ``value > 0``."""
    if not value > 0:
        raise ValueError(f"{name} must be > 0, got {value}.")


def _check_look_angle(look_angle: float) -> None:
    """Raise ValueError unless ``0 < look_angle < pi/2``."""
    if not 0 < look_angle < math.pi / 2:
        raise ValueError(f"look_angle must be in (0, pi/2) rad, got {look_angle}.")


def _check_squint(squint: float) -> None:
    """Raise ValueError unless ``abs(squint) < pi/2``."""
    if not abs(squint) < math.pi / 2:
        raise ValueError(f"abs(squint) must be < pi/2 rad, got {squint}.")


@primitive(
    name="wavelength",
    group="geometry",
    equation=r"\lambda = \frac{c}{f_0}",
    symbols={
        "\\lambda": "carrier wavelength (m)",
        "c": "speed of light (m/s)",
        "f_0": "carrier frequency (Hz)",
    },
    params=[Param("carrier_frequency", unit="Hz", symbol="f_0")],
)
def wavelength(carrier_frequency: float) -> float:
    """Carrier wavelength.

    Parameters
    ----------
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.

    Returns
    -------
    float
        Wavelength lambda in meters.

    Raises
    ------
    ValueError
        If ``carrier_frequency <= 0``.
    """
    _check_positive("carrier_frequency", carrier_frequency)
    return SPEED_OF_LIGHT / carrier_frequency


@primitive(
    name="platform_position",
    group="geometry",
    equation=r"\mathbf{P}(\eta) = \left(V_r\,\eta,\ 0,\ H\right)",
    symbols={
        "\\mathbf{P}": "platform position (m)",
        "\\eta": "azimuth (slow) time (s)",
        "V_r": "platform velocity (m/s)",
        "H": "platform altitude (m)",
    },
    params=[Param("slow_time", unit="s", symbol="\\eta"), _VELOCITY, _ALTITUDE],
)
def platform_position(slow_time: float, velocity: float, altitude: float) -> np.ndarray:
    """Platform position on its straight track, with the target at x = 0.

    Parameters
    ----------
    slow_time : float
        Azimuth time eta in seconds (zero at closest approach).
    velocity : float
        Platform velocity V_r in m/s, > 0.
    altitude : float
        Platform altitude H in meters, > 0.

    Returns
    -------
    numpy.ndarray
        Shape (3,), float64: ``(x, y, z)`` in meters.

    Raises
    ------
    ValueError
        If ``velocity <= 0`` or ``altitude <= 0``.
    """
    _check_positive("velocity", velocity)
    _check_positive("altitude", altitude)
    return np.array([velocity * slow_time, 0.0, altitude])


@primitive(
    name="nadir_point",
    group="geometry",
    equation=r"\mathbf{N} = \left(x_P,\ y_P,\ 0\right)",
    symbols={
        "\\mathbf{N}": "nadir point on the ground (m)",
        "x_P, y_P": "horizontal coordinates of the platform (m)",
    },
    params=[],
)
def nadir_point(platform_position: np.ndarray) -> np.ndarray:
    """Ground point directly below the platform (flat Earth).

    Parameters
    ----------
    platform_position : numpy.ndarray
        Platform position ``(x, y, z)`` in meters, shape (3,).

    Returns
    -------
    numpy.ndarray
        Shape (3,), float64: the position with z set to 0.

    Raises
    ------
    ValueError
        If ``platform_position`` does not have shape (3,).
    """
    position = np.asarray(platform_position, dtype=float)
    if position.shape != (3,):
        raise ValueError(f"platform_position must have shape (3,), got {position.shape}.")
    return np.array([position[0], position[1], 0.0])


@primitive(
    name="closest_approach_range",
    group="geometry",
    equation=r"R_0 = \frac{H}{\cos\theta_l}",
    symbols={
        "R_0": "slant range at closest approach (m)",
        "H": "platform altitude (m)",
        "\\theta_l": "look (off-nadir) angle in the zero-Doppler plane (rad)",
    },
    params=[_ALTITUDE, _LOOK],
)
def closest_approach_range(altitude: float, look_angle: float) -> float:
    """Slant range from the platform to the target at the closest approach.

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).

    Returns
    -------
    float
        R_0 in meters.

    Raises
    ------
    ValueError
        If ``altitude <= 0`` or ``look_angle`` is outside (0, pi/2).
    """
    _check_positive("altitude", altitude)
    _check_look_angle(look_angle)
    return altitude / math.cos(look_angle)


@primitive(
    name="ground_range",
    group="geometry",
    equation=r"G = H\tan\theta_l",
    symbols={
        "G": "ground range from the nadir line (m)",
        "H": "platform altitude (m)",
        "\\theta_l": "look (off-nadir) angle in the zero-Doppler plane (rad)",
    },
    params=[_ALTITUDE, _LOOK],
)
def ground_range(altitude: float, look_angle: float) -> float:
    """Ground range from the radar track to the target (flat Earth).

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).

    Returns
    -------
    float
        G in meters.

    Raises
    ------
    ValueError
        If ``altitude <= 0`` or ``look_angle`` is outside (0, pi/2).
    """
    _check_positive("altitude", altitude)
    _check_look_angle(look_angle)
    return altitude * math.tan(look_angle)


@primitive(
    name="beam_center_range",
    group="geometry",
    equation=r"R(\eta_c) = \frac{R_0}{\cos\theta_{r,c}}",
    symbols={
        "R(\\eta_c)": "slant range when the beam centre crosses the target (m)",
        "R_0": "slant range at closest approach (m)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
    },
    params=[_R0, _SQUINT],
    reference="Handout eq. (5.15)",
)
def beam_center_range(closest_range: float, squint: float) -> float:
    """Slant range at the beam-centre crossing (handout eq. 5.15).

    Parameters
    ----------
    closest_range : float
        R_0 in meters, > 0.
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.

    Returns
    -------
    float
        R(eta_c) in meters.

    Raises
    ------
    ValueError
        If ``closest_range <= 0`` or ``abs(squint) >= pi/2``.
    """
    _check_positive("closest_range", closest_range)
    _check_squint(squint)
    return closest_range / math.cos(squint)


@primitive(
    name="beam_center_crossing_time",
    group="geometry",
    equation=r"\eta_c = -\frac{R_0\tan\theta_{r,c}}{V_r}",
    symbols={
        "\\eta_c": "beam-centre crossing time, negative for forward squint (s)",
        "R_0": "slant range at closest approach (m)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "V_r": "platform velocity (m/s)",
    },
    params=[_R0, _SQUINT, _VELOCITY],
    reference="Handout eq. (5.29)",
)
def beam_center_crossing_time(closest_range: float, squint: float, velocity: float) -> float:
    """Time offset between the zero-Doppler and the beam-centre crossings (handout eq. 5.29).

    Parameters
    ----------
    closest_range : float
        R_0 in meters, > 0.
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2. Positive looks forward.
    velocity : float
        Platform velocity V_r in m/s, > 0.

    Returns
    -------
    float
        eta_c in seconds; negative when the beam looks forward.

    Raises
    ------
    ValueError
        If ``closest_range <= 0``, ``velocity <= 0`` or ``abs(squint) >= pi/2``.
    """
    _check_positive("closest_range", closest_range)
    _check_squint(squint)
    _check_positive("velocity", velocity)
    return -closest_range * math.tan(squint) / velocity


@primitive(
    name="range_equation",
    group="geometry",
    equation=r"R(\eta) = \sqrt{R_0^{2} + V_r^{2}\,\eta^{2}}",
    symbols={
        "R(\\eta)": "slant range to the target (m)",
        "R_0": "slant range at closest approach (m)",
        "V_r": "platform velocity (m/s)",
        "\\eta": "azimuth (slow) time (s)",
    },
    params=[_R0, _VELOCITY, Param("slow_time", unit="s", symbol="\\eta")],
    reference="Handout eq. (5.8)",
)
def range_equation(
    closest_range: float, velocity: float, slow_time: np.ndarray | float
) -> np.ndarray:
    """Hyperbolic range equation of the rectilinear model (handout eq. 5.8).

    Parameters
    ----------
    closest_range : float
        R_0 in meters, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    slow_time : array_like of float
        Azimuth time eta in seconds, any shape.

    Returns
    -------
    numpy.ndarray
        R(eta) in meters, same shape as ``slow_time``, float64.

    Raises
    ------
    ValueError
        If ``closest_range <= 0`` or ``velocity <= 0``.
    """
    _check_positive("closest_range", closest_range)
    _check_positive("velocity", velocity)
    eta = np.asarray(slow_time, dtype=float)
    return np.hypot(closest_range, velocity * eta)


@primitive(
    name="slant_range_of_delay",
    group="geometry",
    equation=r"R = \frac{c\,\tau}{2}",
    symbols={
        "R": "slant range (m)",
        "c": "speed of light (m/s)",
        "\\tau": "two-way delay (s)",
    },
)
def slant_range_of_delay(delay: np.ndarray | float) -> np.ndarray:
    """Slant range of a two-way echo delay.

    Parameters
    ----------
    delay : array_like of float
        Two-way delay tau in seconds, finite and > 0, any shape.

    Returns
    -------
    numpy.ndarray
        Slant range in meters, same shape as ``delay``, float64.

    Raises
    ------
    ValueError
        If ``delay`` is not finite or has a value ``<= 0``.
    """
    delay = np.asarray(delay, dtype=float)
    if not np.all(np.isfinite(delay)) or np.any(delay <= 0):
        raise ValueError("delay must be finite and > 0.")
    return SPEED_OF_LIGHT * delay / 2


@primitive(
    name="two_way_delay",
    group="geometry",
    equation=r"\tau = \frac{2R}{c}",
    symbols={
        "\\tau": "two-way delay (s)",
        "R": "slant range (m)",
        "c": "speed of light (m/s)",
    },
)
def two_way_delay(slant_range: np.ndarray | float) -> np.ndarray:
    """Two-way delay of an echo from a slant range.

    Parameters
    ----------
    slant_range : array_like of float
        Slant range R in meters, finite and > 0, any shape.

    Returns
    -------
    numpy.ndarray
        Delay in seconds, same shape as ``slant_range``, float64.

    Raises
    ------
    ValueError
        If ``slant_range`` is not finite or has a value ``<= 0``.
    """
    slant_range = np.asarray(slant_range, dtype=float)
    if not np.all(np.isfinite(slant_range)) or np.any(slant_range <= 0):
        raise ValueError("slant_range must be finite and > 0.")
    return 2 * slant_range / SPEED_OF_LIGHT
