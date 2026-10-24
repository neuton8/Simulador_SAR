"""Scenario (raw data model) and simulated-target models of the processing graph."""

from pydantic import BaseModel, Field

from sar_sim.schemas.scene import AcquisitionParams, BeamPatternName


class PointTarget(BaseModel, frozen=True):
    """A point target as offsets (m) from the scene centre ``(0, G)`` and its amplitude."""

    along_track: float = Field(ge=-1e5, le=1e5, allow_inf_nan=False)
    cross_track: float = Field(ge=-1e5, le=1e5, allow_inf_nan=False)
    amplitude: float = Field(1.0, gt=0, le=1e3, allow_inf_nan=False)


class RawDataParams(AcquisitionParams, frozen=True):
    """Parameters of the ``raw_data`` stage (SI units, angles in rad)."""

    beam_pattern: BeamPatternName = "sinc2"
    targets: list[PointTarget] = Field(min_length=1, max_length=16)


class RawTargetOut(BaseModel):
    """A simulated target. Lengths in m, times in s, angle in rad."""

    along_track: float
    cross_track: float
    amplitude: float
    ground_range: float
    closest_range: float
    zero_doppler_time: float
    beam_center_time: float
    elevation_angle: float
    elevation_weight: float
