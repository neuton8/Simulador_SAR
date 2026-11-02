"""Beam geometry: beamwidths, edge angles and the 3 dB footprint on the ground."""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import (
    _check_look_angle,
    _check_positive,
    _check_squint,
)

_ALTITUDE = Param("altitude", unit="m", symbol="H")
_LOOK = Param("look_angle", unit="rad", symbol="\\theta_l")
_SQUINT = Param("squint", unit="rad", symbol="\\theta_{r,c}")
_AZ_BEAM = Param("azimuth_beamwidth", unit="rad", symbol="\\theta_{bw}")
_EL_BEAM = Param("elevation_beamwidth", unit="rad", symbol="\\theta_{el}")


@primitive(
    name="beamwidth",
    group="geometry",
    equation=r"\theta = \frac{0.886\,\lambda}{D}",
    symbols={
        "\\theta": "half-power beamwidth (rad)",
        "\\lambda": "carrier wavelength (m)",
        "D": "antenna dimension in the beam plane (m)",
    },
    params=[
        Param("wavelength", unit="m", symbol="\\lambda"),
        Param("antenna_dimension", unit="m", symbol="D"),
    ],
    reference="Handout eq. (5.26)",
)
def beamwidth(wavelength: float, antenna_dimension: float) -> float:
    """Half-power beamwidth of a uniformly illuminated aperture (handout eq. 5.26).

    Azimuth uses the antenna length L_a (handout). The elevation beamwidth uses the antenna
    height W_a by analogy; the handout has no elevation formula.

    Parameters
    ----------
    wavelength : float
        Wavelength lambda in meters, > 0.
    antenna_dimension : float
        Antenna dimension D in meters along the beam plane, > 0.

    Returns
    -------
    float
        Beamwidth in radians.

    Raises
    ------
    ValueError
        If ``wavelength <= 0`` or ``antenna_dimension <= 0``.
    """
    _check_positive("wavelength", wavelength)
    _check_positive("antenna_dimension", antenna_dimension)
    return 0.886 * wavelength / antenna_dimension


@primitive(
    name="equivalent_length",
    group="geometry",
    equation=r"L_{eq} = \frac{0.886\,\lambda}{\theta_{3dB}}",
    symbols={
        "L_{eq}": "equivalent uniform aperture length of the measured beam (m)",
        "\\lambda": "carrier wavelength (m)",
        "\\theta_{3dB}": "one-way half-power beamwidth (rad)",
    },
    params=[
        Param("wavelength", unit="m", symbol="\\lambda"),
        Param("beamwidth", unit="rad", symbol="\\theta_{3dB}"),
    ],
)
def equivalent_length(wavelength: float, beamwidth: float) -> float:
    """Length of the uniform aperture that has the given half-power beamwidth.

    Inverse of ``beamwidth``: it maps a measured beam (a tapered or phased array) onto the
    ``L_a`` that the azimuth formulas (Doppler bandwidth, exposure time, resolution) expect.

    Parameters
    ----------
    wavelength : float
        Wavelength lambda in meters, > 0.
    beamwidth : float
        One-way half-power beamwidth theta_3dB in radians, > 0.

    Returns
    -------
    float
        Equivalent length L_eq in meters.

    Raises
    ------
    ValueError
        If ``wavelength <= 0`` or ``beamwidth <= 0``.
    """
    _check_positive("wavelength", wavelength)
    _check_positive("beamwidth", beamwidth)
    return 0.886 * wavelength / beamwidth


@primitive(
    name="beam_edge_angles",
    group="geometry",
    equation=(
        r"\theta_{near} = \theta_l - \frac{\theta_{el}}{2},\qquad "
        r"\theta_{far} = \theta_l + \frac{\theta_{el}}{2}"
    ),
    symbols={
        "\\theta_{near}": "off-nadir angle of the near beam edge (rad)",
        "\\theta_{far}": "off-nadir angle of the far beam edge (rad)",
        "\\theta_l": "look (off-nadir) angle (rad)",
        "\\theta_{el}": "elevation beamwidth (rad)",
    },
    params=[_LOOK, _EL_BEAM],
)
def beam_edge_angles(look_angle: float, elevation_beamwidth: float) -> tuple[float, float]:
    """Off-nadir angles of the near and far half-power edges of the elevation beam.

    Parameters
    ----------
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    elevation_beamwidth : float
        Elevation beamwidth theta_el in radians, > 0.

    Returns
    -------
    tuple of float
        ``(theta_near, theta_far)`` in radians.

    Raises
    ------
    ValueError
        If ``look_angle`` is outside (0, pi/2), ``elevation_beamwidth <= 0``, the beam
        includes the nadir (``theta_near <= 0``) or the far edge is above the horizon
        (``theta_far >= pi/2``).
    """
    _check_look_angle(look_angle)
    _check_positive("elevation_beamwidth", elevation_beamwidth)
    near = look_angle - elevation_beamwidth / 2
    far = look_angle + elevation_beamwidth / 2
    if near <= 0:
        raise ValueError(
            f"The beam includes the nadir: near edge angle {math.degrees(near):.2f} deg <= 0."
        )
    if far >= math.pi / 2:
        raise ValueError(
            f"The far beam edge is above the horizon: far edge angle "
            f"{math.degrees(far):.2f} deg >= 90."
        )
    return near, far


@primitive(
    name="footprint_boundary",
    group="geometry",
    equation=(
        r"\theta(\varphi) = \theta_l + \frac{\theta_{el}}{2}\sin\varphi,\quad "
        r"\theta_{sq}(\varphi) = \theta_{r,c} + \frac{\theta_{bw}}{2}\cos\varphi,\quad "
        r"x = x_{P_1} + \frac{H}{\cos\theta}\tan\theta_{sq},\quad y = H\tan\theta"
    ),
    symbols={
        "\\varphi": "parameter along the 3 dB contour (rad)",
        "\\theta": "off-nadir angle (rad)",
        "\\theta_{sq}": "squint angle (rad)",
        "\\theta_l": "look angle (rad)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\theta_{el}": "elevation beamwidth (rad)",
        "\\theta_{bw}": "azimuth beamwidth (rad)",
        "x_{P_1}": "azimuth position of the platform at the beam-centre crossing (m)",
        "H": "platform altitude (m)",
        "x, y": "ground coordinates of the contour (m)",
    },
    params=[
        _ALTITUDE,
        _LOOK,
        _SQUINT,
        _AZ_BEAM,
        _EL_BEAM,
        Param("platform_x", unit="m", symbol="x_{P_1}"),
        Param("num_points", unit="", description="points along the contour"),
    ],
)
def footprint_boundary(
    altitude: float,
    look_angle: float,
    squint: float,
    azimuth_beamwidth: float,
    elevation_beamwidth: float,
    platform_x: float,
    num_points: int = 64,
) -> tuple[np.ndarray, np.ndarray]:
    """Ground contour where the beam is 3 dB below its peak (flat Earth, rectilinear model).

    The contour is an ellipse in (elevation angle, squint angle) space, mapped to the ground
    with ``R_0(theta) = H / cos(theta)`` and ``X = R_0 tan(theta_sq)``. Point ``k = 0`` is the
    forward edge at the look angle and ``k = n/4`` the far edge at the beam-centre squint.

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians, abs(squint) < pi/2.
    azimuth_beamwidth : float
        Azimuth beamwidth theta_bw in radians, > 0.
    elevation_beamwidth : float
        Elevation beamwidth theta_el in radians, > 0.
    platform_x : float
        Azimuth position x_{P_1} of the platform at the beam-centre crossing, meters.
    num_points : int, default 64
        Number of contour points, >= 8.

    Returns
    -------
    tuple of numpy.ndarray
        ``(x, y)`` ground coordinates in meters, each shape (num_points,), float64.

    Raises
    ------
    ValueError
        If an angle or the altitude is out of range, the elevation beam includes the nadir or
        rises above the horizon, ``abs(squint) + azimuth_beamwidth/2 >= pi/2`` or
        ``num_points < 8``.
    """
    _check_positive("altitude", altitude)
    _check_squint(squint)
    _check_positive("azimuth_beamwidth", azimuth_beamwidth)
    beam_edge_angles(look_angle, elevation_beamwidth)
    if abs(squint) + azimuth_beamwidth / 2 >= math.pi / 2:
        raise ValueError(
            f"abs(squint) + azimuth_beamwidth/2 must be < pi/2 rad, got "
            f"{abs(squint) + azimuth_beamwidth / 2}."
        )
    if num_points < 8:
        raise ValueError(f"num_points must be >= 8, got {num_points}.")
    phi = 2 * np.pi * np.arange(num_points) / num_points
    theta = look_angle + elevation_beamwidth / 2 * np.sin(phi)
    theta_sq = squint + azimuth_beamwidth / 2 * np.cos(phi)
    x = platform_x + altitude / np.cos(theta) * np.tan(theta_sq)
    y = altitude * np.tan(theta)
    return x, y


@primitive(
    name="real_aperture_resolution",
    group="geometry",
    equation=r"\rho'_a = R(\eta_c)\,\theta_{bw}",
    symbols={
        "\\rho'_a": "real-aperture azimuth resolution, the azimuth footprint (m)",
        "R(\\eta_c)": "slant range at the beam-centre crossing (m)",
        "\\theta_{bw}": "azimuth beamwidth (rad)",
    },
    params=[Param("beam_center_range", unit="m", symbol="R(\\eta_c)"), _AZ_BEAM],
    reference="Handout eq. (5.46)",
)
def real_aperture_resolution(beam_center_range: float, azimuth_beamwidth: float) -> float:
    """Azimuth footprint size without synthetic-aperture processing (handout eq. 5.46).

    Parameters
    ----------
    beam_center_range : float
        Slant range R(eta_c) in meters, > 0.
    azimuth_beamwidth : float
        Azimuth beamwidth theta_bw in radians, > 0.

    Returns
    -------
    float
        Resolution in meters.

    Raises
    ------
    ValueError
        If ``beam_center_range <= 0`` or ``azimuth_beamwidth <= 0``.
    """
    _check_positive("beam_center_range", beam_center_range)
    _check_positive("azimuth_beamwidth", azimuth_beamwidth)
    return beam_center_range * azimuth_beamwidth
