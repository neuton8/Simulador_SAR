"""Antenna pattern stage: the two-way beam pattern in angle and projected on the ground."""

from collections.abc import Mapping
from typing import Any

import numpy as np

from sar_sim.core.registry import Param, stage
from sar_sim.primitives.echo.antenna import (
    antenna_planes,
    beam_angles,
    evaluate_plane,
    ground_grid,
    sinc_beam_pattern,
    sinc_support_angle,
    two_way_pattern,
)
from sar_sim.primitives.echo.array import array_beam_pattern, array_main_lobe
from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    closest_approach_range,
    platform_position,
    wavelength,
)
from sar_sim.primitives.geometry.beam import beamwidth, equivalent_length


@stage(
    name="antenna_pattern",
    title="Antenna beam pattern",
    params=[
        Param("altitude", unit="m", symbol="H"),
        Param("look_angle", unit="rad", symbol="\\theta_l"),
        Param("squint", unit="rad", symbol="\\theta_{r,c}"),
        Param("velocity", unit="m/s", symbol="V_r"),
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
        Param("antenna_length", unit="m", symbol="L_a"),
        Param("antenna_height", unit="m", symbol="W_a"),
        Param("beam_pattern", unit="", description="sinc2 (ideal aperture) or array"),
        Param(
            "array",
            unit="",
            description="phased-array planes (azimuth, elevation) when beam_pattern is 'array'",
        ),
    ],
    primitives=[
        wavelength,
        beamwidth,
        closest_approach_range,
        beam_center_crossing_time,
        platform_position,
        beam_angles,
        sinc_beam_pattern,
        two_way_pattern,
        sinc_support_angle,
        array_beam_pattern,
        array_main_lobe,
        equivalent_length,
        ground_grid,
    ],
)
def antenna_pattern(
    altitude: float,
    look_angle: float,
    squint: float,
    velocity: float,
    carrier_frequency: float,
    antenna_length: float,
    antenna_height: float,
    beam_pattern: str = "sinc2",
    num_points: int = 101,
    array: Mapping[str, Any] | None = None,
) -> dict[str, np.ndarray | float]:
    """Evaluate the two-way beam pattern versus angle and projected on the ground at P1.

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.
    antenna_length : float
        Azimuth antenna length L_a in meters, > 0.
    antenna_height : float
        Elevation antenna dimension W_a in meters, > 0.
    beam_pattern : str, default "sinc2"
        Name of the one-way pattern, one of ``BEAM_PATTERNS``.
    num_points : int, default 101
        Samples per axis of the angle and ground grids, >= 2.
    array : mapping, optional
        ``{"azimuth": plane, "elevation": plane}`` of the phased array, required when
        ``beam_pattern`` is ``"array"`` (each plane as in ``plane_beam``).

    Returns
    -------
    dict
        ``azimuth_angles`` and ``elevation_angles`` (num_points,) in rad, from -1.5 to +1.5
        times the first-null angle; ``pattern`` (num_points, num_points) two-way weight with
        rows = elevation and columns = azimuth; ``ground_x`` and ``ground_y`` (num_points,)
        in m; ``ground_pattern`` (num_points, num_points) two-way weight on the ground seen
        from P1 (the beam-centre crossing), rows = y, columns = x; scalars in rad:
        ``azimuth_beamwidth``, ``elevation_beamwidth``, ``azimuth_support``,
        ``elevation_support``.

    Raises
    ------
    ValueError
        If an argument is invalid, ``beam_pattern`` is unknown or ``array`` does not match it.
    """
    lam = wavelength(carrier_frequency)
    az, el = antenna_planes(beam_pattern, lam, antenna_length, antenna_height, array)
    az_bw, el_bw, az_s, el_s = az.beamwidth, el.beamwidth, az.support, el.support

    azimuth_angles = np.linspace(-1.5 * az_s, 1.5 * az_s, num_points)
    elevation_angles = np.linspace(-1.5 * el_s, 1.5 * el_s, num_points)
    pattern = two_way_pattern(
        evaluate_plane(az, azimuth_angles[None, :]),
        evaluate_plane(el, elevation_angles[:, None]),
    )

    r0 = closest_approach_range(altitude, look_angle)
    eta_c = beam_center_crossing_time(r0, squint, velocity)
    x_p = float(platform_position(eta_c, velocity, altitude)[0])
    ground_x, ground_y = ground_grid(altitude, look_angle, squint, x_p, az_s, el_s, num_points)
    theta_az, theta_el = beam_angles(
        ground_x[None, :], ground_y[:, None], eta_c, velocity, altitude, look_angle, squint
    )
    ground_pattern = two_way_pattern(
        evaluate_plane(az, theta_az),
        evaluate_plane(el, theta_el),
    )
    return {
        "azimuth_angles": azimuth_angles,
        "elevation_angles": elevation_angles,
        "pattern": pattern,
        "ground_x": ground_x,
        "ground_y": ground_y,
        "ground_pattern": ground_pattern,
        "azimuth_beamwidth": az_bw,
        "elevation_beamwidth": el_bw,
        "azimuth_support": az_s,
        "elevation_support": el_s,
    }
