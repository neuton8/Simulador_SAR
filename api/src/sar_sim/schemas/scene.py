"""Request and response models of the scene geometry stage."""

from pydantic import BaseModel, Field

from sar_sim.core.scenario import Antenna, Chirp, Platform


class SceneGeometryParams(BaseModel, frozen=True):
    """Parameters of the ``scene_geometry`` stage: the groups and the broadening γ_w (SI, rad)."""

    platform: Platform
    antenna: Antenna
    chirp: Chirp
    broadening_factor: float = Field(1.0, gt=0, le=5, allow_inf_nan=False)


class SceneGeometryOut(BaseModel):
    """Geometry, swath, sampling and resolutions. Lengths in m, angles in rad, times in s."""

    wavelength: float
    azimuth_beamwidth: float
    elevation_beamwidth: float
    near_angle: float
    far_angle: float
    closest_range: float
    ground_range: float
    beam_center_range: float
    beam_center_time: float
    p1: list[float]
    p2: list[float]
    nadir_p1: list[float]
    nadir_p2: list[float]
    target: list[float]
    footprint_x: list[float]
    footprint_y: list[float]
    near_closest_range: float
    far_closest_range: float
    near_ground_range: float
    far_ground_range: float
    near_beam_center_range: float
    far_beam_center_range: float
    slant_swath: float
    ground_swath: float
    receive_window: float
    window_slant_extent: float
    echo_duration: float
    max_samples: int
    swath_samples: int
    pulses_in_flight: int
    time_resolution: float
    slant_resolution: float
    ground_resolution_near: float
    ground_resolution_center: float
    ground_resolution_far: float
    doppler_centroid: float
    doppler_bandwidth: float
    azimuth_oversampling: float
    exposure_time: float
    azimuth_fm_rate: float
    synthetic_aperture: float
    aperture_start: list[float]
    aperture_end: list[float]
    azimuth_resolution: float
    azimuth_samples: int
    real_aperture_resolution: float
