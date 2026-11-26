"""Point targets on the ground: position, closest range and zero-Doppler time."""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive

_VELOCITY = Param("velocity", unit="m/s", symbol="V_r")


def _check_finite(name: str, value: float) -> None:
    """Raise ValueError unless ``value`` is finite."""
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}.")


@primitive(
    name="target_position",
    group="geometry",
    equation=r"\mathbf{T}_i = \left(\Delta x_i,\ G + \Delta y_i,\ z_i\right)",
    symbols={
        "\\mathbf{T}_i": "target position (m)",
        "\\Delta x_i": "along-track offset from the scene centre (m)",
        "\\Delta y_i": "ground-range offset from the scene centre (m)",
        "G": "ground range of the scene centre (m)",
        "z_i": "target height above the ground plane, 0 by default (m)",
    },
    params=[
        Param("along_track_offset", unit="m", symbol="\\Delta x_i"),
        Param("cross_track_offset", unit="m", symbol="\\Delta y_i"),
        Param("ground_range", unit="m", symbol="G"),
    ],
)
def target_position(
    along_track_offset: float,
    cross_track_offset: float,
    ground_range: float,
    height: float = 0.0,
) -> np.ndarray:
    """Position of a point target on the ground, from offsets around the scene centre.

    Parameters
    ----------
    along_track_offset : float
        Azimuth offset Delta x_i in meters, finite.
    cross_track_offset : float
        Ground-range offset Delta y_i in meters, finite.
    ground_range : float
        Ground range G of the scene centre in meters, > 0.
    height : float, default 0.0
        Height z of the target above the ground plane in meters, finite (R-TGT-01).

    Returns
    -------
    numpy.ndarray
        Shape (3,), float64: ``(x, y, z)`` in meters with z = ``height``.

    Raises
    ------
    ValueError
        If an offset or the height is not finite, ``ground_range <= 0`` or the target would lie at
        ``y <= 0``.
    """
    _check_finite("along_track_offset", along_track_offset)
    _check_finite("cross_track_offset", cross_track_offset)
    _check_finite("height", height)
    _check_positive("ground_range", ground_range)
    if ground_range + cross_track_offset <= 0:
        raise ValueError(
            f"The target ground range must be > 0, got {ground_range + cross_track_offset}."
        )
    return np.array([along_track_offset, ground_range + cross_track_offset, float(height)])


@primitive(
    name="target_closest_range",
    group="geometry",
    equation=r"R_0 = \sqrt{(H - z)^{2} + y^{2}}",
    symbols={
        "R_0": "slant range at closest approach (m)",
        "H": "platform altitude (m)",
        "y": "target ground range (m)",
        "z": "target height above the ground plane, 0 by default (m)",
    },
    params=[
        Param("altitude", unit="m", symbol="H"),
        Param("ground_range", unit="m", symbol="y"),
    ],
)
def target_closest_range(altitude: float, ground_range: float, height: float = 0.0) -> float:
    """Slant range from the track to a target at the zero-Doppler time (raw-echo.md eq. 1).

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    ground_range : float
        Target ground range y in meters, > 0.
    height : float, default 0.0
        Target height z above the ground plane in meters, finite (R-TGT-01).

    Returns
    -------
    float
        R_0 in meters.

    Raises
    ------
    ValueError
        If ``altitude <= 0``, ``ground_range <= 0`` or ``height`` is not finite.
    """
    _check_positive("altitude", altitude)
    _check_positive("ground_range", ground_range)
    _check_finite("height", height)
    return math.hypot(altitude - height, ground_range)


@primitive(
    name="zero_doppler_time",
    group="geometry",
    equation=r"\eta_{ca} = \frac{x}{V_r}",
    symbols={
        "\\eta_{ca}": "absolute zero-Doppler (closest-approach) time of the target (s)",
        "x": "target azimuth position (m)",
        "V_r": "platform velocity (m/s)",
    },
    params=[Param("along_track", unit="m", symbol="x"), _VELOCITY],
)
def zero_doppler_time(along_track: float, velocity: float) -> float:
    """Absolute time at which the platform is abeam of the target (eta' = 0 at x = 0).

    Parameters
    ----------
    along_track : float
        Target azimuth position x in meters, finite.
    velocity : float
        Platform velocity V_r in m/s, > 0.

    Returns
    -------
    float
        eta_ca in seconds.

    Raises
    ------
    ValueError
        If ``along_track`` is not finite or ``velocity <= 0``.
    """
    _check_finite("along_track", along_track)
    _check_positive("velocity", velocity)
    return along_track / velocity


@primitive(
    name="relative_slow_time",
    group="geometry",
    equation=r"\eta = \eta' - \eta_{ca}",
    symbols={
        "\\eta": "slow time relative to the target's zero Doppler (s)",
        "\\eta'": "absolute slow time (s)",
        "\\eta_{ca}": "zero-Doppler time of the target (s)",
    },
    params=[
        Param("slow_time", unit="s", symbol="\\eta'"),
        Param("zero_doppler_time", unit="s", symbol="\\eta_{ca}"),
    ],
    reference="Handout, note under eq. (7.1)",
)
def relative_slow_time(slow_time: np.ndarray | float, zero_doppler_time: float) -> np.ndarray:
    """Slow time referenced to a target's zero Doppler (handout note under eq. 7.1).

    With several targets a common absolute time eta' is needed; the range equation of a target
    uses ``eta = eta' - eta_ca``.

    Parameters
    ----------
    slow_time : array_like of float
        Absolute azimuth time eta' in seconds, any shape.
    zero_doppler_time : float
        Target zero-Doppler time eta_ca in seconds, finite.

    Returns
    -------
    numpy.ndarray
        eta in seconds, same shape as ``slow_time``, float64.

    Raises
    ------
    ValueError
        If ``zero_doppler_time`` is not finite.
    """
    eta = np.asarray(slow_time, dtype=float)
    _check_finite("zero_doppler_time", zero_doppler_time)
    return eta - zero_doppler_time


@primitive(
    name="along_track_position",
    group="geometry",
    equation=r"x = V_r\,\eta",
    symbols={
        "x": "along-track position (m)",
        "V_r": "platform velocity (m/s)",
        "\\eta": "slow time (s)",
    },
    params=[_VELOCITY],
)
def along_track_position(slow_time: np.ndarray | float, velocity: float) -> np.ndarray:
    """Along-track position of the platform (or of a zero-Doppler time) at a slow time.

    Parameters
    ----------
    slow_time : array_like of float
        Slow time eta in seconds, finite, any shape.
    velocity : float
        Platform velocity V_r in m/s, > 0.

    Returns
    -------
    numpy.ndarray
        Position in meters, same shape as ``slow_time``, float64.

    Raises
    ------
    ValueError
        If ``slow_time`` is not finite or ``velocity <= 0``.
    """
    eta = np.asarray(slow_time, dtype=float)
    if not np.all(np.isfinite(eta)):
        raise ValueError("slow_time must be finite.")
    _check_positive("velocity", velocity)
    return velocity * eta
