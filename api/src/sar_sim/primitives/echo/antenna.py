"""Antenna beam pattern: angles of a ground point, one-way and two-way patterns, illumination."""

import dataclasses
import functools
import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, get_args

import numpy as np

from sar_sim.core.registry import Param, primitive
from sar_sim.core.scenario import Antenna, BeamPatternName
from sar_sim.primitives.echo.array import (
    aperture_directivity,
    array_beam_pattern,
    array_main_lobe,
    array_pattern,
    array_weights,
    element_positions,
    taper_efficiency,
)
from sar_sim.primitives.geometry.acquisition import (
    _check_look_angle,
    _check_positive,
    _check_squint,
)
from sar_sim.primitives.geometry.beam import beamwidth as sinc_beamwidth
from sar_sim.primitives.geometry.beam import equivalent_length

BEAM_PATTERNS: tuple[str, ...] = get_args(BeamPatternName)

_ALTITUDE = Param("altitude", unit="m", symbol="H")
_VELOCITY = Param("velocity", unit="m/s", symbol="V_r")
_LOOK = Param("look_angle", unit="rad", symbol="\\theta_l")
_SQUINT = Param("squint", unit="rad", symbol="\\theta_{r,c}")
_BEAMWIDTH = Param("beamwidth", unit="rad", symbol="\\theta_{bw}")


def _check_finite(name: str, value: float) -> None:
    """Raise ValueError unless ``value`` is finite."""
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite, got {value}.")


@primitive(
    name="beam_angles",
    group="echo",
    equation=(
        r"\theta_{az} = \arctan\frac{x - V_r\,\eta'}{\sqrt{(H - z)^{2} + y^{2}}} - \theta_{r,c}, "
        r"\qquad \theta_{el} = \arctan\frac{y}{H - z} - \theta_l"
    ),
    symbols={
        "\\theta_{az}": "azimuth angle of the point from the beam centre (rad)",
        "\\theta_{el}": "elevation angle of the point from the beam centre (rad)",
        "x, y": "ground coordinates of the point (m)",
        "z": "height of the point above the ground plane, 0 by default (m)",
        "\\eta'": "absolute slow time (s)",
        "V_r": "platform velocity (m/s)",
        "H": "platform altitude (m)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\theta_l": "look (off-nadir) angle (rad)",
    },
    params=[
        Param("slow_time", unit="s", symbol="\\eta'"),
        _VELOCITY,
        _ALTITUDE,
        _LOOK,
        _SQUINT,
    ],
    reference="Handout eq. (5.30), exact form",
)
def beam_angles(
    x: np.ndarray | float,
    y: np.ndarray | float,
    slow_time: np.ndarray | float,
    velocity: float,
    altitude: float,
    look_angle: float,
    squint: float,
    height: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Azimuth and elevation angles of points from the beam centre (scene-geometry.md eq. 29).

    Same angular frame as the footprint of the Scene: the platform flies along
    ``(V_r eta', 0, H)`` and the beam centre points at the look angle and squint. The handout's
    eq. (5.30), ``theta = arctan(V_r (eta - eta_c) / R_0)``, is the small-angle form of
    ``theta_az``.

    Parameters
    ----------
    x, y : array_like of float
        Ground coordinates in meters (z = 0); ``y >= 0``. Broadcast with ``slow_time``.
    slow_time : array_like of float
        Absolute azimuth time eta' in seconds.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.
    height : float, default 0.0
        Height z of the points above the ground plane in meters, < ``altitude``; the platform
        is ``H - z`` above them (R-TGT-01).

    Returns
    -------
    tuple of numpy.ndarray
        ``(theta_az, theta_el)`` in radians, float64, each of the broadcast shape.

    Raises
    ------
    ValueError
        If ``velocity <= 0``, ``altitude <= 0``, ``look_angle`` is outside (0, pi/2),
        ``abs(squint) >= pi/2``, any ``y < 0`` or ``height >= altitude``.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    eta = np.asarray(slow_time, dtype=float)
    _check_positive("velocity", velocity)
    _check_positive("altitude", altitude)
    _check_look_angle(look_angle)
    _check_squint(squint)
    if np.any(y < 0):
        raise ValueError("y must be >= 0 (ground range on the right-looking side).")
    _check_finite("height", height)
    if height >= altitude:
        raise ValueError(f"height must be < altitude {altitude}, got {height}.")
    x, y, eta = np.broadcast_arrays(x, y, eta)
    above = altitude - height
    slant = np.hypot(above, y)
    theta_az = np.arctan((x - velocity * eta) / slant) - squint
    theta_el = np.arctan(y / above) - look_angle
    return theta_az, theta_el


@primitive(
    name="sinc_beam_pattern",
    group="echo",
    equation=(
        r"p(\theta) = \begin{cases} \mathrm{sinc}\left(\frac{0.886\,\theta}{\theta_{bw}}\right) "
        r"& \left|\frac{0.886\,\theta}{\theta_{bw}}\right| < 1 \\ 0 & \text{otherwise} "
        r"\end{cases}"
    ),
    symbols={
        "p": "one-way beam pattern (amplitude)",
        "\\theta": "angle from the beam centre (rad)",
        "\\theta_{bw}": "half-power beamwidth in that plane (rad)",
        "\\mathrm{sinc}": "sin(pi u) / (pi u)",
    },
    params=[_BEAMWIDTH],
    reference="Handout eq. (5.26)",
)
def sinc_beam_pattern(angle: np.ndarray | float, beamwidth: float) -> np.ndarray:
    """One-way pattern of a uniformly illuminated aperture, main lobe only (handout eq. 5.26).

    Parameters
    ----------
    angle : array_like of float
        Angle theta from the beam centre in radians, any shape.
    beamwidth : float
        Half-power beamwidth theta_bw in radians, > 0.

    Returns
    -------
    numpy.ndarray
        Pattern amplitude in [0, 1], same shape as ``angle``, float64. Zero from the first
        null (``|theta| = theta_bw / 0.886``) outwards.

    Raises
    ------
    ValueError
        If ``beamwidth <= 0``.
    """
    angle = np.asarray(angle, dtype=float)
    _check_positive("beamwidth", beamwidth)
    u = 0.886 * angle / beamwidth
    return np.where(np.abs(u) < 1, np.sinc(u), 0.0)


@primitive(
    name="sinc_pattern",
    group="echo",
    equation=(
        r"p(\theta) = \left|\mathrm{sinc}\left(\frac{0.886\,\theta}{\theta_{bw}}\right)\right|"
    ),
    symbols={
        "p": "one-way beam pattern (amplitude), with its sidelobes",
        "\\theta": "angle from the beam centre (rad)",
        "\\theta_{bw}": "half-power beamwidth in that plane (rad)",
        "\\mathrm{sinc}": "sin(pi u) / (pi u)",
    },
    params=[_BEAMWIDTH],
)
def sinc_pattern(angle: np.ndarray | float, beamwidth: float) -> np.ndarray:
    """One-way pattern of a uniformly illuminated aperture, with its sidelobes.

    The untruncated form of ``sinc_beam_pattern``, which keeps the main lobe only.

    Parameters
    ----------
    angle : array_like of float
        Angle theta from the beam centre in radians, any shape.
    beamwidth : float
        Half-power beamwidth theta_bw in radians, > 0.

    Returns
    -------
    numpy.ndarray
        Pattern amplitude in [0, 1], same shape as ``angle``, float64.

    Raises
    ------
    ValueError
        If ``beamwidth <= 0``.
    """
    angle = np.asarray(angle, dtype=float)
    _check_positive("beamwidth", beamwidth)
    return np.abs(np.sinc(0.886 * angle / beamwidth))


@primitive(
    name="two_way_pattern",
    group="echo",
    equation=r"w(\theta_{az}, \theta_{el}) = p_{az}^{2}(\theta_{az})\,p_{el}^{2}(\theta_{el})",
    symbols={
        "w": "two-way weight on the echo amplitude",
        "p_{az}": "one-way azimuth pattern",
        "p_{el}": "one-way elevation pattern",
        "\\theta_{az}": "azimuth angle from the beam centre (rad)",
        "\\theta_{el}": "elevation angle from the beam centre (rad)",
    },
    params=[],
    reference="Handout eq. (5.27)",
)
def two_way_pattern(
    azimuth_pattern: np.ndarray | float, elevation_pattern: np.ndarray | float
) -> np.ndarray:
    """Two-way weight of a separable (rectangular) aperture (handout eq. 5.27 per plane).

    Parameters
    ----------
    azimuth_pattern : array_like of float
        One-way azimuth pattern values, >= 0.
    elevation_pattern : array_like of float
        One-way elevation pattern values, >= 0; broadcast with ``azimuth_pattern``.

    Returns
    -------
    numpy.ndarray
        ``p_az**2 * p_el**2`` of the broadcast shape, float64.

    Raises
    ------
    ValueError
        If a value is negative or not finite.
    """
    p_az = np.asarray(azimuth_pattern, dtype=float)
    p_el = np.asarray(elevation_pattern, dtype=float)
    for name, p in (("azimuth_pattern", p_az), ("elevation_pattern", p_el)):
        if not np.all(np.isfinite(p)):
            raise ValueError(f"{name} must be finite.")
        if np.any(p < 0):
            raise ValueError(f"{name} must be >= 0.")
    return p_az**2 * p_el**2


@primitive(
    name="sinc_support_angle",
    group="echo",
    equation=r"\theta_s = \frac{\theta_{bw}}{0.886}",
    symbols={
        "\\theta_s": "first-null angle of the sinc pattern (rad)",
        "\\theta_{bw}": "half-power beamwidth (rad)",
    },
    params=[_BEAMWIDTH],
)
def sinc_support_angle(beamwidth: float) -> float:
    """First null of ``sinc_beam_pattern``: the half width of the simulated main lobe.

    Parameters
    ----------
    beamwidth : float
        Half-power beamwidth theta_bw in radians, > 0.

    Returns
    -------
    float
        theta_s in radians.

    Raises
    ------
    ValueError
        If ``beamwidth <= 0``.
    """
    _check_positive("beamwidth", beamwidth)
    return beamwidth / 0.886


@primitive(
    name="main_lobe_interval",
    group="echo",
    equation=(
        r"\eta'_{a,b} = \eta_{ca} - \frac{R_0}{V_r}\tan\left(\theta_{r,c} \pm \theta_{s}\right)"
    ),
    symbols={
        "\\eta'_{a,b}": "absolute start and end of the main-lobe illumination (s)",
        "\\eta_{ca}": "zero-Doppler time of the target (s)",
        "R_0": "slant range at closest approach (m)",
        "V_r": "platform velocity (m/s)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\theta_s": "first-null angle of the azimuth pattern (rad)",
    },
    params=[
        Param("zero_doppler_time", unit="s", symbol="\\eta_{ca}"),
        Param("closest_range", unit="m", symbol="R_0"),
        _VELOCITY,
        _SQUINT,
        Param("support_angle", unit="rad", symbol="\\theta_s"),
    ],
)
def main_lobe_interval(
    zero_doppler_time: float,
    closest_range: float,
    velocity: float,
    squint: float,
    support_angle: float,
) -> tuple[float, float]:
    """Time interval during which a target is inside the azimuth main lobe.

    The target is on the beam edge when ``theta_az = +/- theta_s``; with the exact angle of
    ``beam_angles`` that happens at ``V_r (eta' - eta_ca) = -R_0 tan(theta_rc +/- theta_s)``.

    Parameters
    ----------
    zero_doppler_time : float
        Target zero-Doppler time eta_ca in seconds, finite.
    closest_range : float
        R_0 in meters, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    squint : float
        Squint angle theta_{r,c} in radians.
    support_angle : float
        First-null angle theta_s in radians, > 0.

    Returns
    -------
    tuple of float
        ``(start, end)`` in seconds, ``start < end``.

    Raises
    ------
    ValueError
        If ``zero_doppler_time`` is not finite, ``closest_range <= 0``, ``velocity <= 0``,
        ``support_angle <= 0`` or ``abs(squint) + support_angle >= pi/2``.
    """
    _check_finite("zero_doppler_time", zero_doppler_time)
    _check_positive("closest_range", closest_range)
    _check_positive("velocity", velocity)
    _check_positive("support_angle", support_angle)
    if abs(squint) + support_angle >= math.pi / 2:
        raise ValueError(
            f"abs(squint) + support_angle must be < pi/2 rad, got {abs(squint) + support_angle}."
        )
    scale = closest_range / velocity
    start = zero_doppler_time - scale * math.tan(squint + support_angle)
    end = zero_doppler_time - scale * math.tan(squint - support_angle)
    return start, end


@primitive(
    name="ground_grid",
    group="echo",
    equation=(
        r"y \in \left[H\tan\theta_-,\ H\tan\theta_+\right],\ \theta_\pm = \theta_l \pm m\,"
        r"\theta_{s,el};\quad x \in x_P + \sqrt{H^{2} + y_{max}^{2}}\left[\tan(\theta_{r,c} - "
        r"m\,\theta_{s,az}),\ \tan(\theta_{r,c} + m\,\theta_{s,az})\right]"
    ),
    symbols={
        "x, y": "ground coordinates of the grid (m)",
        "H": "platform altitude (m)",
        "\\theta_l": "look angle (rad)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\theta_{s,az}": "azimuth first-null angle (rad)",
        "\\theta_{s,el}": "elevation first-null angle (rad)",
        "m": "margin factor around the main lobe",
        "x_P": "azimuth position of the platform (m)",
    },
    params=[
        _ALTITUDE,
        _LOOK,
        _SQUINT,
        Param("platform_azimuth", unit="m", symbol="x_P"),
        Param("azimuth_support", unit="rad", symbol="\\theta_{s,az}"),
        Param("elevation_support", unit="rad", symbol="\\theta_{s,el}"),
        Param("num_points", unit="", description="points per axis"),
        Param("margin", unit="", symbol="m"),
    ],
)
def ground_grid(
    altitude: float,
    look_angle: float,
    squint: float,
    platform_azimuth: float,
    azimuth_support: float,
    elevation_support: float,
    num_points: int,
    margin: float = 1.25,
) -> tuple[np.ndarray, np.ndarray]:
    """Ground axes that cover the beam main lobe, to sample the illumination on the ground.

    The elevation angle theta_- is clipped to >= 0 and theta_+ to <= 85 degrees.

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.
    platform_azimuth : float
        Azimuth position x_P of the platform in meters, finite.
    azimuth_support : float
        Azimuth first-null angle in radians, > 0.
    elevation_support : float
        Elevation first-null angle in radians, > 0.
    num_points : int
        Samples per axis, >= 2.
    margin : float, default 1.25
        Factor applied to the first-null angles, > 0.

    Returns
    -------
    tuple of numpy.ndarray
        ``(x, y)``, each shape (num_points,), float64, increasing, in meters.

    Raises
    ------
    ValueError
        If an argument is out of range, ``num_points < 2``, ``margin <= 0`` or
        ``abs(squint) + margin * azimuth_support >= pi/2``.
    """
    _check_positive("altitude", altitude)
    _check_look_angle(look_angle)
    _check_squint(squint)
    _check_finite("platform_azimuth", platform_azimuth)
    _check_positive("azimuth_support", azimuth_support)
    _check_positive("elevation_support", elevation_support)
    if num_points < 2:
        raise ValueError(f"num_points must be >= 2, got {num_points}.")
    _check_positive("margin", margin)
    if abs(squint) + margin * azimuth_support >= math.pi / 2:
        raise ValueError(
            "abs(squint) + margin * azimuth_support must be < pi/2 rad, got "
            f"{abs(squint) + margin * azimuth_support}."
        )
    theta_low = max(look_angle - margin * elevation_support, 0.0)
    theta_high = min(look_angle + margin * elevation_support, math.radians(85.0))
    y_min = altitude * math.tan(theta_low)
    y_max = altitude * math.tan(theta_high)
    slant_max = math.hypot(altitude, y_max)
    x_min = platform_azimuth + slant_max * math.tan(squint - margin * azimuth_support)
    x_max = platform_azimuth + slant_max * math.tan(squint + margin * azimuth_support)
    return np.linspace(x_min, x_max, num_points), np.linspace(y_min, y_max, num_points)


@dataclass(frozen=True)
class PlaneBeam:
    """One plane (azimuth or elevation) of the antenna as every stage uses it; helper type."""

    pattern: str  # "sinc2" or "array"
    wavelength: float  # m
    length: float  # physical dimension L or N d (m)
    beamwidth: float  # one-way half-power width (rad)
    support: float  # edge of the simulated main lobe (rad)
    equivalent_length: float  # 0.886 lambda / beamwidth (m); equals length for sinc2
    spacing: float = 0.0  # element spacing d (m), array only
    positions: tuple[float, ...] = ()
    weights: tuple[float, ...] = ()


@functools.lru_cache(maxsize=128)
def _array_main_lobe(
    positions: tuple[float, ...], weights: tuple[float, ...], spacing: float, wavelength: float
) -> tuple[float, float]:
    """Cached ``array_main_lobe``: one measurement per design, although raw data runs per chunk."""
    return array_main_lobe(np.array(positions), np.array(weights), spacing, wavelength)


def plane_beam(
    beam_pattern: str,
    wavelength: float,
    length: float,
    plane: Mapping[str, Any] | None = None,
) -> PlaneBeam:
    """Build the beam of one antenna plane from its pattern name; helper, not a primitive.

    Parameters
    ----------
    beam_pattern : str
        One of ``BEAM_PATTERNS``.
    wavelength : float
        Wavelength lambda in meters, > 0.
    length : float
        Physical dimension of the plane in meters, > 0 (``antenna_length`` or
        ``antenna_height``); for ``"array"`` it must equal ``num_elements * spacing``.
    plane : mapping, optional
        The array plane (``num_elements``, ``spacing``, ``taper`` and the optional
        ``kaiser_beta``, ``taylor_nbar``, ``sidelobe_level``, ``weights``); required by
        ``"array"`` and rejected by ``"sinc2"``.

    Returns
    -------
    PlaneBeam
        The beamwidth, main-lobe support and equivalent length used by the stages.

    Raises
    ------
    ValueError
        If ``beam_pattern`` is unknown, ``plane`` is missing or given in the wrong mode,
        ``length`` differs from ``num_elements * spacing``, or the array is invalid.
    """
    if beam_pattern == "sinc2":
        if plane is not None:
            raise ValueError("array is only used with beam_pattern 'array'.")
        bw = sinc_beamwidth(wavelength, length)
        return PlaneBeam("sinc2", wavelength, length, bw, sinc_support_angle(bw), length)
    if beam_pattern == "array":
        if plane is None:
            raise ValueError("beam_pattern 'array' needs the array design.")
        n, d = int(plane["num_elements"]), float(plane["spacing"])
        if not math.isclose(length, n * d, rel_tol=1e-9):
            raise ValueError(
                f"The antenna dimension {length} m must equal num_elements * spacing = {n * d} m."
            )
        w = array_weights(
            plane["taper"],
            n,
            d,
            kaiser_beta=plane.get("kaiser_beta", 2.5),
            taylor_nbar=plane.get("taylor_nbar", 4),
            sidelobe_level=plane.get("sidelobe_level", 30.0),
            weights=plane.get("weights"),
        )
        x = element_positions(n, d)
        bw, support = _array_main_lobe(tuple(x), tuple(w), d, wavelength)
        return PlaneBeam(
            "array",
            wavelength,
            length,
            bw,
            support,
            equivalent_length(wavelength, bw),
            d,
            tuple(x),
            tuple(w),
        )
    raise ValueError(f"beam_pattern must be one of {BEAM_PATTERNS}, got {beam_pattern!r}.")


def antenna_planes(
    beam_pattern: str,
    wavelength: float,
    antenna_length: float,
    antenna_height: float,
    array: Mapping[str, Any] | None = None,
) -> tuple[PlaneBeam, PlaneBeam]:
    """Azimuth and elevation beams of the antenna; helper, not a primitive.

    Parameters
    ----------
    beam_pattern : str
        One of ``BEAM_PATTERNS``.
    wavelength : float
        Wavelength lambda in meters, > 0.
    antenna_length : float
        Azimuth dimension L_a in meters, > 0.
    antenna_height : float
        Elevation dimension W_a in meters, > 0.
    array : mapping, optional
        ``{"azimuth": plane, "elevation": plane}``, required when ``beam_pattern`` is
        ``"array"``.

    Returns
    -------
    tuple of PlaneBeam
        ``(azimuth, elevation)``.

    Raises
    ------
    ValueError
        As ``plane_beam``.
    """
    return (
        plane_beam(
            beam_pattern, wavelength, antenna_length, None if array is None else array["azimuth"]
        ),
        plane_beam(
            beam_pattern, wavelength, antenna_height, None if array is None else array["elevation"]
        ),
    )


def antenna_beams(antenna: Antenna, wavelength: float) -> tuple[PlaneBeam, PlaneBeam]:
    """Azimuth and elevation beams of an ``Antenna``; helper, not a primitive.

    The phased array goes to ``antenna_planes`` as the nested dict it reads.

    Parameters
    ----------
    antenna : Antenna
        Size, beam pattern and, for ``"array"``, the phased array.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    tuple of PlaneBeam
        ``(azimuth, elevation)``.

    Raises
    ------
    ValueError
        As ``plane_beam``.
    """
    array = None if antenna.array is None else dataclasses.asdict(antenna.array)
    return antenna_planes(
        antenna.beam_pattern, wavelength, antenna.antenna_length, antenna.antenna_height, array
    )


def azimuth_beam(antenna: Antenna, wavelength: float) -> PlaneBeam:
    """Azimuth beam of an ``Antenna``; helper, not a primitive.

    Same as ``antenna_beams(...)[0]`` without building the elevation plane.

    Parameters
    ----------
    antenna : Antenna
        Size, beam pattern and, for ``"array"``, the phased array.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    PlaneBeam
        The azimuth plane.

    Raises
    ------
    ValueError
        As ``plane_beam``.
    """
    plane = None if antenna.array is None else dataclasses.asdict(antenna.array.azimuth)
    return plane_beam(antenna.beam_pattern, wavelength, antenna.antenna_length, plane)


def antenna_directivity(azimuth: PlaneBeam, elevation: PlaneBeam) -> float:
    """Directivity in dBi of the antenna from its planes (aperture formula); a helper.

    The taper efficiency of an array plane is that of its weights; it is 1 for sinc2. This is
    the gain G of the radar equation (the same antenna transmits and receives).

    Parameters
    ----------
    azimuth : PlaneBeam
        The azimuth plane.
    elevation : PlaneBeam
        The elevation plane (same wavelength as ``azimuth``).

    Returns
    -------
    float
        D in dBi.

    Raises
    ------
    ValueError
        As ``aperture_directivity``.
    """
    efficiency = 1.0
    for beam in (azimuth, elevation):
        if beam.pattern == "array":
            efficiency *= taper_efficiency(np.array(beam.weights))
    return aperture_directivity(azimuth.length, elevation.length, azimuth.wavelength, efficiency)


def evaluate_plane(beam: PlaneBeam, angle: np.ndarray | float) -> np.ndarray:
    """One-way main-lobe pattern of a plane, zero from its support outwards; helper.

    Parameters
    ----------
    beam : PlaneBeam
        The plane.
    angle : array_like of float
        Angle from the beam centre in radians.

    Returns
    -------
    numpy.ndarray
        Pattern amplitude in [0, 1], same shape as ``angle``, float64.

    Raises
    ------
    ValueError
        If the beam parameters are invalid.
    """
    if beam.pattern == "sinc2":
        return sinc_beam_pattern(angle, beam.beamwidth)
    return array_beam_pattern(
        angle,
        np.array(beam.positions),
        np.array(beam.weights),
        beam.spacing,
        beam.wavelength,
        beam.support,
    )


def full_plane_pattern(beam: PlaneBeam, angle: np.ndarray | float) -> np.ndarray:
    """One-way pattern of a plane with its sidelobes, for ``abs(angle) <= pi/2``; helper.

    Parameters
    ----------
    beam : PlaneBeam
        The plane.
    angle : array_like of float
        Angle from the beam centre in radians.

    Returns
    -------
    numpy.ndarray
        Pattern amplitude >= 0, same shape as ``angle``, float64.

    Raises
    ------
    ValueError
        If an angle exceeds pi/2 in the array mode or the beam parameters are invalid.
    """
    if beam.pattern == "sinc2":
        return sinc_pattern(angle, beam.beamwidth)
    return array_pattern(
        angle, np.array(beam.positions), np.array(beam.weights), beam.spacing, beam.wavelength
    )
