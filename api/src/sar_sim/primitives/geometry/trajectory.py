"""Circular and helical platform trajectories around the scene centre.

Frame (SI): x along the straight track, y ground range and z up. The scene centre is
``(0, G, 0)`` with ``G`` the ground range of the beam centre of the straight track; the platform
circles it at ground radius ``r_c`` (docs/theory/curved-trajectories.md).
"""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive

_REFERENCE = "docs/theory/curved-trajectories.md"
_START_ANGLE = Param("start_angle", unit="rad", symbol="\\varphi_0")
_VELOCITY = Param("velocity", unit="m/s", symbol="V_r")
_RADIUS = Param("radius", unit="m", symbol="r_c")
_ALTITUDE = Param("altitude", unit="m", symbol="H")
_CLIMB_RATE = Param("climb_rate", unit="m/s", symbol="v_z")
_PRF = Param("prf", unit="Hz", symbol="\\mathrm{PRF}")


@primitive(
    name="track_angle",
    group="geometry",
    equation=r"\varphi(\eta) = \varphi_0 + \omega\,\eta, \qquad \omega = \frac{V_r}{r_c}",
    symbols={
        "\\varphi": "track angle of the platform around the scene centre (rad)",
        "\\varphi_0": "start angle (rad)",
        "\\omega": "angular rate (rad/s)",
        "\\eta": "slow time from the first pulse (s)",
        "V_r": "horizontal platform speed (m/s)",
        "r_c": "ground radius of the track (m)",
    },
    params=[_START_ANGLE, _VELOCITY, _RADIUS],
    reference=f"{_REFERENCE} eq. (1)",
)
def track_angle(
    slow_time: np.ndarray | float, start_angle: float, velocity: float, radius: float
) -> np.ndarray:
    """Track angle of the platform around the scene centre (R-RAW-54, eq. 1).

    Parameters
    ----------
    slow_time : array_like of float
        Slow time eta from the first pulse in seconds.
    start_angle : float
        Start angle phi_0 in radians.
    velocity : float
        Horizontal platform speed V_r in m/s, > 0.
    radius : float
        Ground radius r_c of the track in meters, > 0.

    Returns
    -------
    numpy.ndarray
        Track angle phi in radians, float64, shape of ``slow_time``.

    Raises
    ------
    ValueError
        If ``velocity <= 0`` or ``radius <= 0``.
    """
    if velocity <= 0:
        raise ValueError(f"velocity must be > 0, got {velocity}")
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius}")
    omega = velocity / radius
    return start_angle + omega * np.asarray(slow_time, dtype=np.float64)


@primitive(
    name="track_altitude",
    group="geometry",
    equation=r"h(\eta) = H + v_z\,\eta",
    symbols={
        "h": "platform altitude (m)",
        "H": "start altitude (m)",
        "v_z": "vertical speed, 0 for a circle (m/s)",
        "\\eta": "slow time from the first pulse (s)",
    },
    params=[_ALTITUDE, _CLIMB_RATE],
    reference=f"{_REFERENCE} eq. (3)",
)
def track_altitude(slow_time: np.ndarray | float, altitude: float, climb_rate: float) -> np.ndarray:
    """Platform altitude along a circle (``climb_rate`` 0) or a helix (R-RAW-54, eq. 3).

    Parameters
    ----------
    slow_time : array_like of float
        Slow time eta from the first pulse in seconds.
    altitude : float
        Start altitude H in meters, > 0.
    climb_rate : float
        Vertical speed v_z in m/s; 0 for a circle.

    Returns
    -------
    numpy.ndarray
        Altitude h in meters, float64, shape of ``slow_time``.

    Raises
    ------
    ValueError
        If ``altitude <= 0``.
    """
    if altitude <= 0:
        raise ValueError(f"altitude must be > 0, got {altitude}")
    return altitude + climb_rate * np.asarray(slow_time, dtype=np.float64)


@primitive(
    name="helix_climb_rate",
    group="geometry",
    equation=r"v_z = \frac{P\,\omega}{2\pi}, \qquad \omega = \frac{V_r}{r_c}",
    symbols={
        "v_z": "vertical speed (m/s)",
        "P": "climb per turn, the pitch (m)",
        "\\omega": "angular rate (rad/s)",
        "V_r": "horizontal platform speed (m/s)",
        "r_c": "ground radius of the track (m)",
    },
    params=[Param("pitch", unit="m", symbol="P"), _VELOCITY, _RADIUS],
    reference=f"{_REFERENCE} eq. (4)",
)
def helix_climb_rate(pitch: float, velocity: float, radius: float) -> float:
    """Vertical speed of a helix from its pitch (R-RAW-55, eq. 4).

    Parameters
    ----------
    pitch : float
        Climb per turn P in meters, > 0.
    velocity : float
        Horizontal platform speed V_r in m/s, > 0.
    radius : float
        Ground radius r_c of the track in meters, > 0.

    Returns
    -------
    float
        Vertical speed v_z in m/s.

    Raises
    ------
    ValueError
        If ``pitch <= 0``, ``velocity <= 0`` or ``radius <= 0``.
    """
    if pitch <= 0:
        raise ValueError(f"pitch must be > 0, got {pitch}")
    if velocity <= 0:
        raise ValueError(f"velocity must be > 0, got {velocity}")
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius}")
    omega = velocity / radius
    return pitch * omega / (2.0 * math.pi)


@primitive(
    name="platform_track",
    group="geometry",
    equation=(
        r"\mathbf{p}(\eta) = \left(r_c\cos\varphi,\ G + r_c\sin\varphi,\ h(\eta)\right), "
        r"\qquad \varphi = \varphi_0 + \frac{V_r}{r_c}\,\eta, \quad h = H + v_z\,\eta"
    ),
    symbols={
        "\\mathbf{p}": "platform position (m)",
        "r_c": "ground radius of the track (m)",
        "G": "ground range of the scene centre (m)",
        "\\varphi": "track angle (rad)",
        "\\varphi_0": "start angle (rad)",
        "V_r": "horizontal platform speed (m/s)",
        "h": "platform altitude (m)",
        "H": "start altitude (m)",
        "v_z": "vertical speed (m/s)",
        "\\eta": "slow time from the first pulse (s)",
    },
    params=[
        _START_ANGLE,
        _VELOCITY,
        _RADIUS,
        _ALTITUDE,
        _CLIMB_RATE,
        Param("scene_ground_range", unit="m", symbol="G"),
    ],
    reference=f"{_REFERENCE} eq. (2)",
)
def platform_track(
    slow_time: np.ndarray | float,
    start_angle: float,
    velocity: float,
    radius: float,
    altitude: float,
    climb_rate: float,
    scene_ground_range: float,
) -> np.ndarray:
    """Platform positions on a circle or helix around the scene centre (R-RAW-54, eq. 2).

    Parameters
    ----------
    slow_time : array_like of float
        Slow time eta from the first pulse in seconds, shape (N,).
    start_angle : float
        Start angle phi_0 in radians.
    velocity : float
        Horizontal platform speed V_r in m/s, > 0.
    radius : float
        Ground radius r_c of the track in meters, > 0.
    altitude : float
        Start altitude H in meters, > 0.
    climb_rate : float
        Vertical speed v_z in m/s; 0 for a circle.
    scene_ground_range : float
        Ground range G of the scene centre ``(0, G)`` in meters.

    Returns
    -------
    numpy.ndarray
        Positions ``(x, y, z)`` in meters, float64, shape (N, 3).

    Raises
    ------
    ValueError
        If ``velocity <= 0``, ``radius <= 0`` or ``altitude <= 0``.
    """
    if velocity <= 0:
        raise ValueError(f"velocity must be > 0, got {velocity}")
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius}")
    if altitude <= 0:
        raise ValueError(f"altitude must be > 0, got {altitude}")
    eta = np.atleast_1d(np.asarray(slow_time, dtype=np.float64))
    phi = track_angle(eta, start_angle, velocity, radius)
    height = track_altitude(eta, altitude, climb_rate)
    return np.stack(
        [radius * np.cos(phi), scene_ground_range + radius * np.sin(phi), height], axis=-1
    )


@primitive(
    name="arc_pulse_count",
    group="geometry",
    equation=(
        r"T_{arc} = \frac{\Delta\varphi\,r_c}{V_r}, \qquad "
        r"N = \lfloor T_{arc}\,\mathrm{PRF}\rfloor + 1"
    ),
    symbols={
        "T_{arc}": "recording time of the arc (s)",
        "\\Delta\\varphi": "arc span (rad)",
        "r_c": "ground radius of the track (m)",
        "V_r": "horizontal platform speed (m/s)",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
        "N": "number of pulses (1)",
    },
    params=[Param("arc_span", unit="rad", symbol="\\Delta\\varphi"), _VELOCITY, _RADIUS, _PRF],
    reference=f"{_REFERENCE} eq. (5)",
)
def arc_pulse_count(arc_span: float, velocity: float, radius: float, prf: float) -> int:
    """Number of pulses fired over the arc (R-RAW-56, eq. 5).

    Parameters
    ----------
    arc_span : float
        Arc span Delta phi in radians, > 0.
    velocity : float
        Horizontal platform speed V_r in m/s, > 0.
    radius : float
        Ground radius r_c of the track in meters, > 0.
    prf : float
        Pulse repetition frequency in Hz, > 0.

    Returns
    -------
    int
        ``floor(T_arc PRF) + 1`` pulses at ``n / PRF``, n = 0 ... N - 1.

    Raises
    ------
    ValueError
        If ``arc_span <= 0``, ``velocity <= 0``, ``radius <= 0`` or ``prf <= 0``.
    """
    if arc_span <= 0:
        raise ValueError(f"arc_span must be > 0, got {arc_span}")
    if velocity <= 0:
        raise ValueError(f"velocity must be > 0, got {velocity}")
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius}")
    if prf <= 0:
        raise ValueError(f"prf must be > 0, got {prf}")
    omega = velocity / radius
    return math.floor(arc_span / omega * prf) + 1


@primitive(
    name="range_from_track",
    group="geometry",
    equation=r"R(\eta) = \lVert \mathbf{p}(\eta) - \mathbf{T} \rVert",
    symbols={
        "R": "range from the platform to the target (m)",
        "\\mathbf{p}": "platform position (m)",
        "\\mathbf{T}": "target position (x, y, z) (m)",
        "\\eta": "slow time (s)",
    },
    params=[],
    reference=f"{_REFERENCE} eq. (6)",
)
def range_from_track(track: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Range from each platform position to a target, stop-and-go (R-RAW-57, eq. 6).

    Parameters
    ----------
    track : numpy.ndarray
        Platform positions in meters, shape (N, 3).
    target : numpy.ndarray
        Target position ``(x, y, z)`` in meters, shape (3,).

    Returns
    -------
    numpy.ndarray
        Range R in meters, float64, shape (N,).

    Raises
    ------
    ValueError
        If ``track`` is not (N, 3) or ``target`` is not (3,).
    """
    positions = np.asarray(track, dtype=np.float64)
    point = np.asarray(target, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError(f"track must have shape (N, 3), got {positions.shape}")
    if point.shape != (3,):
        raise ValueError(f"target must have shape (3,), got {point.shape}")
    return np.linalg.norm(positions - point, axis=1)


@primitive(
    name="boresight",
    group="geometry",
    equation=(
        r"\hat{\mathbf{u}} = \frac{\mathbf{C} - \mathbf{p}}{\lVert \mathbf{C} - \mathbf{p} \rVert}"
    ),
    symbols={
        "\\hat{\\mathbf{u}}": "boresight unit vector (1)",
        "\\mathbf{C}": "scene centre (x_c, y_c, 0) (m)",
        "\\mathbf{p}": "platform position (m)",
    },
    params=[],
    reference=f"{_REFERENCE} eq. (7)",
)
def boresight(track: np.ndarray, scene_centre: np.ndarray) -> np.ndarray:
    """Unit vectors from each platform position to the scene centre (R-RAW-58, eq. 7).

    Parameters
    ----------
    track : numpy.ndarray
        Platform positions in meters, shape (N, 3).
    scene_centre : numpy.ndarray
        Scene centre ``(x_c, y_c, 0)`` in meters, shape (3,).

    Returns
    -------
    numpy.ndarray
        Boresight unit vectors, float64, shape (N, 3).

    Raises
    ------
    ValueError
        If ``track`` is not (N, 3), ``scene_centre`` is not (3,) or a platform sits on the
        centre.
    """
    positions = np.asarray(track, dtype=np.float64)
    centre = np.asarray(scene_centre, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError(f"track must have shape (N, 3), got {positions.shape}")
    if centre.shape != (3,):
        raise ValueError(f"scene_centre must have shape (3,), got {centre.shape}")
    delta = centre - positions
    norm = np.linalg.norm(delta, axis=1, keepdims=True)
    if np.any(norm == 0.0):
        raise ValueError("a platform position coincides with the scene centre")
    return delta / norm


@primitive(
    name="depression_angle",
    group="geometry",
    equation=r"\psi = \arctan\frac{h}{r_c}",
    symbols={
        "\\psi": "depression angle of the beam centre (rad)",
        "h": "platform altitude (m)",
        "r_c": "ground radius of the track (m)",
    },
    params=[Param("radius", unit="m", symbol="r_c"), Param("altitude", unit="m", symbol="h")],
    reference=f"{_REFERENCE} eq. (8)",
)
def depression_angle(
    radius: np.ndarray | float, altitude: np.ndarray | float
) -> np.ndarray | float:
    """Depression angle of the beam toward the scene centre (R-RAW-64, eq. 8).

    Parameters
    ----------
    radius : float or array_like of float
        Ground radius r_c of the track in meters, > 0.
    altitude : float or array_like of float
        Platform altitude h in meters, > 0.

    Returns
    -------
    float or numpy.ndarray
        Depression angle psi in radians, the broadcast shape of the inputs.

    Raises
    ------
    ValueError
        If ``radius <= 0`` or any ``altitude <= 0``.
    """
    radius_arr = np.asarray(radius, dtype=np.float64)
    altitude_arr = np.asarray(altitude, dtype=np.float64)
    if np.any(radius_arr <= 0):
        raise ValueError("radius must be > 0")
    if np.any(altitude_arr <= 0):
        raise ValueError("altitude must be > 0")
    result = np.arctan(altitude_arr / radius_arr)
    return float(result) if result.ndim == 0 else result


@primitive(
    name="centre_range",
    group="geometry",
    equation=r"R_c = \sqrt{r_c^{2} + h^{2}}",
    symbols={
        "R_c": "slant range to the scene centre (m)",
        "r_c": "ground radius of the track (m)",
        "h": "platform altitude (m)",
    },
    params=[Param("radius", unit="m", symbol="r_c"), Param("altitude", unit="m", symbol="h")],
    reference=f"{_REFERENCE} eq. (8)",
)
def centre_range(radius: np.ndarray | float, altitude: np.ndarray | float) -> np.ndarray | float:
    """Slant range from the platform to the scene centre (R-RAW-64, eq. 8).

    Parameters
    ----------
    radius : float or array_like of float
        Ground radius r_c of the track in meters, > 0.
    altitude : float or array_like of float
        Platform altitude h in meters, > 0.

    Returns
    -------
    float or numpy.ndarray
        Slant range R_c in meters, the broadcast shape of the inputs.

    Raises
    ------
    ValueError
        If ``radius <= 0`` or any ``altitude <= 0``.
    """
    radius_arr = np.asarray(radius, dtype=np.float64)
    altitude_arr = np.asarray(altitude, dtype=np.float64)
    if np.any(radius_arr <= 0):
        raise ValueError("radius must be > 0")
    if np.any(altitude_arr <= 0):
        raise ValueError("altitude must be > 0")
    result = np.hypot(radius_arr, altitude_arr)
    return float(result) if result.ndim == 0 else result


@primitive(
    name="steered_beam_angles",
    group="geometry",
    equation=(
        r"\hat{\mathbf{t}} = (-\sin\varphi, \cos\varphi, 0), \quad "
        r"\hat{\mathbf{e}} = \hat{\mathbf{u}} \times \hat{\mathbf{t}}, \quad "
        r"\theta_{az} = \operatorname{atan2}(\mathbf{d}\cdot\hat{\mathbf{t}}, "
        r"\mathbf{d}\cdot\hat{\mathbf{u}}), \quad "
        r"\theta_{el} = \operatorname{atan2}(\mathbf{d}\cdot\hat{\mathbf{e}}, "
        r"\mathbf{d}\cdot\hat{\mathbf{u}}), \quad \mathbf{d} = \mathbf{T} - \mathbf{p}"
    ),
    symbols={
        "\\hat{\\mathbf{u}}": "boresight unit vector (1)",
        "\\hat{\\mathbf{t}}": "horizontal along-track unit vector (1)",
        "\\hat{\\mathbf{e}}": "elevation unit vector (1)",
        "\\varphi": "track angle (rad)",
        "\\mathbf{d}": "platform-to-target vector (m)",
        "\\mathbf{T}": "target position (m)",
        "\\mathbf{p}": "platform position (m)",
        "\\theta_{az}": "azimuth beam angle of the target (rad)",
        "\\theta_{el}": "elevation beam angle of the target (rad)",
    },
    params=[],
    reference=f"{_REFERENCE} eq. (9)",
)
def steered_beam_angles(
    track: np.ndarray, track_angle: np.ndarray, target: np.ndarray, scene_centre: np.ndarray
) -> tuple[np.ndarray, np.ndarray]:
    """Beam angles of a target in the frame of the antenna steered at the centre (R-RAW-58, eq. 9).

    Parameters
    ----------
    track : numpy.ndarray
        Platform positions in meters, shape (N, 3).
    track_angle : numpy.ndarray
        Track angle phi of each position in radians, shape (N,).
    target : numpy.ndarray
        Target position ``(x, y, z)`` in meters, shape (3,).
    scene_centre : numpy.ndarray
        Scene centre ``(x_c, y_c, 0)`` in meters, shape (3,).

    Returns
    -------
    tuple of numpy.ndarray
        ``(theta_az, theta_el)`` in radians, float64, each of shape (N,).

    Raises
    ------
    ValueError
        If the shapes disagree.
    """
    positions = np.asarray(track, dtype=np.float64)
    angle = np.asarray(track_angle, dtype=np.float64)
    point = np.asarray(target, dtype=np.float64)
    centre = np.asarray(scene_centre, dtype=np.float64)
    if positions.ndim != 2 or positions.shape[1] != 3:
        raise ValueError(f"track must have shape (N, 3), got {positions.shape}")
    if angle.shape != (positions.shape[0],):
        raise ValueError(f"track_angle must have shape ({positions.shape[0]},), got {angle.shape}")
    if point.shape != (3,):
        raise ValueError(f"target must have shape (3,), got {point.shape}")
    if centre.shape != (3,):
        raise ValueError(f"scene_centre must have shape (3,), got {centre.shape}")
    u = boresight(positions, centre)
    t = np.stack([-np.sin(angle), np.cos(angle), np.zeros_like(angle)], axis=1)
    e = np.cross(u, t)
    d = point - positions
    d_u = np.sum(d * u, axis=1)
    theta_az = np.arctan2(np.sum(d * t, axis=1), d_u)
    theta_el = np.arctan2(np.sum(d * e, axis=1), d_u)
    return theta_az, theta_el


@primitive(
    name="track_doppler",
    group="geometry",
    equation=r"f_D(\eta) = -\frac{2}{\lambda}\frac{dR(\eta)}{d\eta}",
    symbols={
        "f_D": "Doppler frequency (Hz)",
        "\\lambda": "carrier wavelength (m)",
        "R": "range from the platform to the target (m)",
        "\\eta": "slow time (s)",
        "\\mathrm{PRF}": "pulse repetition frequency, the sampling rate of R in slow time (Hz)",
    },
    params=[_PRF, Param("wavelength", unit="m", symbol="\\lambda")],
    reference=f"{_REFERENCE} eq. (10)",
)
def track_doppler(range_history: np.ndarray, prf: float, wavelength: float) -> np.ndarray:
    """Doppler frequency of a target from its range history (R-RAW-57, eq. 10).

    The derivative is ``numpy.gradient(R, 1 / PRF)``.

    Parameters
    ----------
    range_history : numpy.ndarray
        Range R of each pulse in meters, shape (N,), N >= 2.
    prf : float
        Pulse repetition frequency in Hz, > 0.
    wavelength : float
        Carrier wavelength lambda in meters, > 0.

    Returns
    -------
    numpy.ndarray
        Doppler frequency f_D in Hz, float64, shape (N,).

    Raises
    ------
    ValueError
        If ``prf <= 0``, ``wavelength <= 0`` or ``range_history`` has fewer than 2 samples.
    """
    ranges = np.asarray(range_history, dtype=np.float64)
    if prf <= 0:
        raise ValueError(f"prf must be > 0, got {prf}")
    if wavelength <= 0:
        raise ValueError(f"wavelength must be > 0, got {wavelength}")
    if ranges.ndim != 1 or ranges.size < 2:
        raise ValueError("range_history must be 1-D with at least 2 samples")
    return -(2.0 / wavelength) * np.gradient(ranges, 1.0 / prf)


@primitive(
    name="placement_radius",
    group="geometry",
    equation=(
        r"\rho_{fp} = 0.9\,\min\!\left(\frac{R_c\,\theta_{3dB,az}}{2},\ "
        r"\frac{R_c\,\theta_{3dB,el}}{2\sin\psi}\right)"
    ),
    symbols={
        "\\rho_{fp}": "radius of the placement disc around the scene centre (m)",
        "R_c": "slant range to the scene centre (m)",
        "\\theta_{3dB,az}": "azimuth 3 dB beamwidth (rad)",
        "\\theta_{3dB,el}": "elevation 3 dB beamwidth (rad)",
        "\\psi": "depression angle of the beam centre (rad)",
    },
    params=[
        Param("centre_range", unit="m", symbol="R_c"),
        Param("azimuth_beamwidth", unit="rad", symbol="\\theta_{3dB,az}"),
        Param("elevation_beamwidth", unit="rad", symbol="\\theta_{3dB,el}"),
        Param("depression_angle", unit="rad", symbol="\\psi"),
    ],
    reference=f"{_REFERENCE} eq. (19)",
)
def placement_radius(
    centre_range: float,
    azimuth_beamwidth: float,
    elevation_beamwidth: float,
    depression_angle: float,
) -> float:
    """Radius of the disc around the scene centre where targets stay lit (R-RAW-59, eq. 19).

    Parameters
    ----------
    centre_range : float
        Slant range R_c to the scene centre in meters, > 0.
    azimuth_beamwidth : float
        Azimuth 3 dB beamwidth in radians, > 0.
    elevation_beamwidth : float
        Elevation 3 dB beamwidth in radians, > 0.
    depression_angle : float
        Depression angle psi in radians, in (0, pi/2].

    Returns
    -------
    float
        Placement radius rho_fp in meters, with the 0.9 margin.

    Raises
    ------
    ValueError
        If any argument is outside its range.
    """
    if centre_range <= 0:
        raise ValueError(f"centre_range must be > 0, got {centre_range}")
    if azimuth_beamwidth <= 0:
        raise ValueError(f"azimuth_beamwidth must be > 0, got {azimuth_beamwidth}")
    if elevation_beamwidth <= 0:
        raise ValueError(f"elevation_beamwidth must be > 0, got {elevation_beamwidth}")
    if not 0 < depression_angle <= math.pi / 2:
        raise ValueError(f"depression_angle must be in (0, pi/2], got {depression_angle}")
    azimuth_half_axis = centre_range * azimuth_beamwidth / 2.0
    elevation_half_axis = centre_range * elevation_beamwidth / (2.0 * math.sin(depression_angle))
    return 0.9 * min(azimuth_half_axis, elevation_half_axis)


@primitive(
    name="disc_doppler_bandwidth",
    group="geometry",
    equation=r"B_D = \frac{4\,\omega\,\rho_{fp}\cos\psi}{\lambda}, \qquad \omega = \frac{V_r}{r_c}",
    symbols={
        "B_D": "Doppler bandwidth of the placement disc (Hz)",
        "\\omega": "angular rate (rad/s)",
        "V_r": "horizontal platform speed (m/s)",
        "r_c": "ground radius of the track (m)",
        "\\rho_{fp}": "radius of the placement disc (m)",
        "\\psi": "depression angle of the beam centre (rad)",
        "\\lambda": "carrier wavelength (m)",
    },
    params=[
        _VELOCITY,
        _RADIUS,
        Param("placement_radius", unit="m", symbol="\\rho_{fp}"),
        Param("depression_angle", unit="rad", symbol="\\psi"),
        Param("wavelength", unit="m", symbol="\\lambda"),
    ],
    reference=f"{_REFERENCE} eq. (20)",
)
def disc_doppler_bandwidth(
    velocity: float,
    radius: float,
    placement_radius: float,
    depression_angle: float,
    wavelength: float,
) -> float:
    """Doppler bandwidth of the targets of the placement disc (R-RAW-62, eq. 20).

    Parameters
    ----------
    velocity : float
        Horizontal platform speed V_r in m/s, > 0.
    radius : float
        Ground radius r_c of the track in meters, > 0.
    placement_radius : float
        Radius rho_fp of the placement disc in meters, > 0.
    depression_angle : float
        Depression angle psi in radians, in (0, pi/2].
    wavelength : float
        Carrier wavelength lambda in meters, > 0.

    Returns
    -------
    float
        Doppler bandwidth B_D in Hz; the PRF must be at least this.

    Raises
    ------
    ValueError
        If any argument is outside its range.
    """
    if velocity <= 0:
        raise ValueError(f"velocity must be > 0, got {velocity}")
    if radius <= 0:
        raise ValueError(f"radius must be > 0, got {radius}")
    if placement_radius <= 0:
        raise ValueError(f"placement_radius must be > 0, got {placement_radius}")
    if not 0 < depression_angle <= math.pi / 2:
        raise ValueError(f"depression_angle must be in (0, pi/2], got {depression_angle}")
    if wavelength <= 0:
        raise ValueError(f"wavelength must be > 0, got {wavelength}")
    omega = velocity / radius
    return 4.0 * omega * placement_radius * math.cos(depression_angle) / wavelength
