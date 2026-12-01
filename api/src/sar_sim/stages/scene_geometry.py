"""Scene geometry stage: platform, beam footprint, swath, sampling and resolutions."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

from sar_sim.core.quantity import params_of
from sar_sim.core.registry import Param, stage
from sar_sim.core.scenario import Antenna, Chirp, Platform, Trajectory
from sar_sim.primitives.echo.antenna import antenna_beams, antenna_planes
from sar_sim.primitives.echo.array import array_beam_pattern, array_main_lobe
from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    beam_center_range,
    closest_approach_range,
    ground_range,
    nadir_point,
    platform_position,
    range_equation,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import (
    azimuth_fm_rate,
    azimuth_oversampling,
    azimuth_resolution,
    azimuth_samples,
    doppler_bandwidth,
    doppler_centroid,
    exposure_time,
    synthetic_aperture_endpoints,
    synthetic_aperture_length,
)
from sar_sim.primitives.geometry.beam import (
    beam_edge_angles,
    beamwidth,
    equivalent_length,
    footprint_boundary,
    real_aperture_resolution,
)
from sar_sim.primitives.geometry.swath import (
    echo_duration,
    ground_range_resolution,
    pulses_in_flight,
    receive_window,
    samples_in_window,
    slant_range_resolution,
    swath_samples,
    swath_width,
    window_slant_extent,
)
from sar_sim.primitives.geometry.trajectory import (
    arc_pulse_count,
    centre_range,
    depression_angle,
    disc_doppler_bandwidth,
    helix_climb_rate,
    placement_radius,
    platform_track,
)
from sar_sim.primitives.signal.parameters import resolution_3db


@dataclass(frozen=True)
class SceneGeometry:
    """Flat-Earth acquisition geometry, swath, range sampling and resolutions of the scene.

    Positions are arrays of shape (3,) in the frame x azimuth, y ground range, z up (m).
    """

    wavelength: float  # lambda (m)
    azimuth_beamwidth: float  # (rad)
    elevation_beamwidth: float  # (rad)
    near_angle: float  # look angle of the near beam edge (rad)
    far_angle: float  # look angle of the far beam edge (rad)
    closest_range: float  # R_0 (m)
    ground_range: float  # G_0 (m)
    beam_center_range: float  # R(eta_c) (m)
    beam_center_time: float  # eta_c (s)
    p1: np.ndarray  # platform at the beam-centre crossing (m)
    p2: np.ndarray  # platform at closest approach (m)
    nadir_p1: np.ndarray  # (m)
    nadir_p2: np.ndarray  # (m)
    target: np.ndarray  # (0, G_0, 0) (m)
    footprint_x: np.ndarray  # (64,) beam footprint boundary (m)
    footprint_y: np.ndarray  # (64,) (m)
    near_closest_range: float  # (m)
    far_closest_range: float  # (m)
    near_ground_range: float  # (m)
    far_ground_range: float  # (m)
    near_beam_center_range: float  # (m)
    far_beam_center_range: float  # (m)
    slant_swath: float  # (m)
    ground_swath: float  # (m)
    receive_window: float  # (s)
    window_slant_extent: float  # (m)
    echo_duration: float  # (s)
    max_samples: int  # range samples the receive window holds
    swath_samples: int  # range samples of the echo
    pulses_in_flight: int
    time_resolution: float  # (s)
    slant_resolution: float  # (m)
    ground_resolution_near: float  # (m)
    ground_resolution_center: float  # (m)
    ground_resolution_far: float  # (m)
    doppler_centroid: float  # (Hz)
    doppler_bandwidth: float  # (Hz)
    azimuth_oversampling: float  # PRF over the Doppler bandwidth
    exposure_time: float  # T_a (s)
    azimuth_fm_rate: float  # K_a (Hz/s)
    synthetic_aperture: float  # (m)
    aperture_start: np.ndarray  # platform where the synthetic aperture starts (m)
    aperture_end: np.ndarray  # (m)
    azimuth_resolution: float  # (m)
    azimuth_samples: int  # N_a, pulses in the exposure time
    real_aperture_resolution: float  # (m)


@dataclass(frozen=True)
class SceneTrack:
    """Curved track of the scene (R-SCN-55 ... R-SCN-57). Lengths m, angles rad, times s."""

    kind: str  # "circular" | "helical"
    radius: float
    start_angle: float
    arc_span: float
    pitch: float | None
    climb_rate: float  # v_z (m/s), 0 on a circle
    scene_centre: np.ndarray  # (3,) = (0, r_c, 0)
    positions: np.ndarray  # (N, 3), 2 <= N <= 256, both ends of the arc included
    arc_duration: float  # T_arc (s)
    num_pulses: int
    mid_altitude: float  # h at the middle of the arc (m)
    centre_range: float  # R_c at the middle of the arc (m)
    depression_angle: float  # psi at the middle of the arc (rad)
    placement_radius: float  # rho_fp at the start altitude (m)
    doppler_bandwidth: float  # B_D at the start altitude (Hz)
    prf_below_doppler_bandwidth: bool


def scene_track(platform: Platform, antenna: Antenna, trajectory: Trajectory) -> SceneTrack:
    """Track record of a circular or helical trajectory.

    Equations: docs/theory/curved-trajectories.md eq. (2) to (5), (8), (19), (20).

    Parameters
    ----------
    platform : Platform
        Altitude H at the start of the arc, velocity V_r and PRF.
    antenna : Antenna
        Carrier frequency and aperture; the beamwidths follow the same beam as the raw data grid.
    trajectory : Trajectory
        A circular or helical track (radius r_c, start angle, arc span, pitch).

    Returns
    -------
    SceneTrack
        A polyline of at most 256 points (m), the arc time (s), the pulse count, the mid-arc
        altitude, centre range and depression angle, and the placement disc radius and Doppler
        bandwidth at the start altitude, as ``raw_data_grid`` computes them.

    Raises
    ------
    ValueError
        If the trajectory is not curved or a primitive rejects an argument.
    """
    if not trajectory.is_curved():
        raise ValueError("scene_track needs a circular or helical trajectory.")
    altitude, velocity, prf = platform.altitude, platform.velocity, platform.prf
    radius = trajectory.radius
    helical = trajectory.kind == "helical"
    climb = helix_climb_rate(trajectory.pitch, velocity, radius) if helical else 0.0
    arc_duration = trajectory.arc_span * radius / velocity
    num_pulses = arc_pulse_count(trajectory.arc_span, velocity, radius, prf)
    points = min(256, max(2, math.ceil(64 * trajectory.arc_span / math.pi) + 1))
    eta = np.linspace(0.0, arc_duration, points)
    positions = platform_track(
        eta, trajectory.start_angle, velocity, radius, altitude, climb, radius
    )
    mid_altitude = altitude + climb * arc_duration / 2

    lam = wavelength(antenna.carrier_frequency)
    az, el = antenna_beams(antenna, lam)
    psi_start = float(depression_angle(radius, altitude))
    rho = placement_radius(
        float(centre_range(radius, altitude)), az.beamwidth, el.beamwidth, psi_start
    )
    b_d = disc_doppler_bandwidth(velocity, radius, rho, psi_start, lam)
    return SceneTrack(
        kind=trajectory.kind,
        radius=radius,
        start_angle=trajectory.start_angle,
        arc_span=trajectory.arc_span,
        pitch=trajectory.pitch,
        climb_rate=climb,
        scene_centre=np.array([0.0, radius, 0.0]),
        positions=positions,
        arc_duration=arc_duration,
        num_pulses=num_pulses,
        mid_altitude=mid_altitude,
        centre_range=float(centre_range(radius, mid_altitude)),
        depression_angle=float(depression_angle(radius, mid_altitude)),
        placement_radius=rho,
        doppler_bandwidth=b_d,
        prf_below_doppler_bandwidth=prf < b_d,
    )


@stage(
    name="scene_geometry",
    title="Scene geometry",
    params=[
        *params_of(Platform, Antenna, Chirp),
        Param("broadening_factor", unit="", symbol="\\gamma_w"),
    ],
    primitives=[
        wavelength,
        platform_position,
        nadir_point,
        closest_approach_range,
        ground_range,
        beam_center_range,
        beam_center_crossing_time,
        range_equation,
        beamwidth,
        array_beam_pattern,
        array_main_lobe,
        equivalent_length,
        beam_edge_angles,
        footprint_boundary,
        real_aperture_resolution,
        swath_width,
        receive_window,
        window_slant_extent,
        echo_duration,
        samples_in_window,
        swath_samples,
        pulses_in_flight,
        resolution_3db,
        slant_range_resolution,
        ground_range_resolution,
        doppler_centroid,
        doppler_bandwidth,
        azimuth_oversampling,
        exposure_time,
        azimuth_fm_rate,
        synthetic_aperture_length,
        synthetic_aperture_endpoints,
        azimuth_resolution,
        azimuth_samples,
    ],
)
def scene_geometry(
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
    sampling_rate: float,
    broadening_factor: float = 1.0,
    beam_pattern: str = "sinc2",
    array: Mapping[str, Any] | None = None,
) -> SceneGeometry:
    """Compose the flat-Earth acquisition geometry of a side-looking airborne SAR.

    Frame: x azimuth, y ground range, z up, ground at z = 0, target at ``(0, G_0, 0)``.

    Parameters
    ----------
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle at the beam centre theta_{r,c} in radians; positive looks forward.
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
    sampling_rate : float
        Complex range sampling rate f_s in Hz, > 0.
    broadening_factor : float, default 1.0
        Range IRW broadening gamma_w of the compression window, > 0.
    beam_pattern : str, default "sinc2"
        ``"sinc2"`` (ideal aperture) or ``"array"`` (phased array); the beamwidths and the
        azimuth quantities follow the measured beam.
    array : mapping, optional
        ``{"azimuth": plane, "elevation": plane}`` of the phased array, required when
        ``beam_pattern`` is ``"array"`` (each plane as in ``plane_beam``).

    Returns
    -------
    SceneGeometry
        Positions (3,) and the footprint (64,) in m; angles in rad, lengths in m, times in
        s, frequencies in Hz, and the integer sample and pulse counts.

    Raises
    ------
    ValueError
        If any argument is invalid, the elevation beam includes the nadir or rises above the
        horizon, the pulse leaves no receive window, ``beam_pattern`` is unknown or ``array``
        does not match it.
    """
    lam = wavelength(carrier_frequency)
    az, el = antenna_planes(beam_pattern, lam, antenna_length, antenna_height, array)
    azimuth_bw = az.beamwidth
    elevation_bw = el.beamwidth
    near_angle, far_angle = beam_edge_angles(look_angle, elevation_bw)

    r0 = closest_approach_range(altitude, look_angle)
    g0 = ground_range(altitude, look_angle)
    r_center = beam_center_range(r0, squint)
    eta_c = beam_center_crossing_time(r0, squint, velocity)

    p1 = platform_position(eta_c, velocity, altitude)
    p2 = platform_position(0.0, velocity, altitude)
    target = np.array([0.0, g0, 0.0])
    footprint_x, footprint_y = footprint_boundary(
        altitude, look_angle, squint, azimuth_bw, elevation_bw, float(p1[0])
    )

    near_r0 = closest_approach_range(altitude, near_angle)
    far_r0 = closest_approach_range(altitude, far_angle)
    near_ground = ground_range(altitude, near_angle)
    far_ground = ground_range(altitude, far_angle)
    near_range = beam_center_range(near_r0, squint)
    far_range = beam_center_range(far_r0, squint)

    window = receive_window(prf, pulse_duration)
    echo = echo_duration(near_range, far_range, pulse_duration)

    time_resolution = resolution_3db(pulse_duration, chirp_rate, broadening_factor)
    slant_resolution = slant_range_resolution(time_resolution)

    doppler_bw = doppler_bandwidth(velocity, squint, az.equivalent_length)
    t_a = exposure_time(lam, r_center, az.equivalent_length, velocity, squint)
    aperture_start, aperture_end = synthetic_aperture_endpoints(eta_c, t_a, velocity, altitude)

    return SceneGeometry(
        wavelength=lam,
        azimuth_beamwidth=azimuth_bw,
        elevation_beamwidth=elevation_bw,
        near_angle=near_angle,
        far_angle=far_angle,
        closest_range=r0,
        ground_range=g0,
        beam_center_range=r_center,
        beam_center_time=eta_c,
        p1=p1,
        p2=p2,
        nadir_p1=nadir_point(p1),
        nadir_p2=nadir_point(p2),
        target=target,
        footprint_x=footprint_x,
        footprint_y=footprint_y,
        near_closest_range=near_r0,
        far_closest_range=far_r0,
        near_ground_range=near_ground,
        far_ground_range=far_ground,
        near_beam_center_range=near_range,
        far_beam_center_range=far_range,
        slant_swath=swath_width(near_range, far_range),
        ground_swath=swath_width(near_ground, far_ground),
        receive_window=window,
        window_slant_extent=window_slant_extent(window),
        echo_duration=echo,
        max_samples=samples_in_window(window, sampling_rate),
        swath_samples=swath_samples(echo, sampling_rate),
        pulses_in_flight=pulses_in_flight(near_range, prf),
        time_resolution=time_resolution,
        slant_resolution=slant_resolution,
        ground_resolution_near=ground_range_resolution(slant_resolution, near_angle),
        ground_resolution_center=ground_range_resolution(slant_resolution, look_angle),
        ground_resolution_far=ground_range_resolution(slant_resolution, far_angle),
        doppler_centroid=doppler_centroid(velocity, squint, lam),
        doppler_bandwidth=doppler_bw,
        azimuth_oversampling=azimuth_oversampling(prf, doppler_bw),
        exposure_time=t_a,
        azimuth_fm_rate=azimuth_fm_rate(velocity, squint, lam, r0),
        synthetic_aperture=synthetic_aperture_length(r0, azimuth_bw, squint),
        aperture_start=aperture_start,
        aperture_end=aperture_end,
        azimuth_resolution=azimuth_resolution(az.equivalent_length),
        azimuth_samples=azimuth_samples(t_a, prf),
        real_aperture_resolution=real_aperture_resolution(r_center, azimuth_bw),
    )
