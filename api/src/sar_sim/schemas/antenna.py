"""Request and response models of the antenna pattern stage."""

from pydantic import BaseModel

from sar_sim.schemas.scene import BeamPatternName, PlatformAntennaParams


class AntennaPatternParams(PlatformAntennaParams, frozen=True):
    """Parameters of the ``antenna_pattern`` stage (SI units, angles in rad)."""

    beam_pattern: BeamPatternName = "sinc2"


class AntennaPatternOut(BaseModel):
    """Two-way beam pattern versus angle and on the ground. Angles in rad, lengths in m."""

    azimuth_angles: list[float]
    elevation_angles: list[float]
    ground_x: list[float]
    ground_y: list[float]
    pattern: list[list[float]]
    ground_pattern: list[list[float]]
    azimuth_beamwidth: float
    elevation_beamwidth: float
    azimuth_support: float
    elevation_support: float
