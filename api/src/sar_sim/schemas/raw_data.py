"""Request and response models of the raw data stage."""

from pydantic import BaseModel, Field

from sar_sim.schemas.scene import AcquisitionParams, BeamPatternName


class PointTarget(BaseModel, frozen=True):
    """A point target as offsets (m) from the scene centre ``(0, G)`` and its amplitude."""

    along_track: float = Field(ge=-1e5, le=1e5, allow_inf_nan=False)
    cross_track: float = Field(ge=-1e5, le=1e5, allow_inf_nan=False)
    amplitude: float = Field(1.0, gt=0, le=1e3, allow_inf_nan=False)


class RawDataView(BaseModel, frozen=True):
    """A window of the raw matrix, in sample indices (rows = pulses, columns = range)."""

    azimuth_start: int = Field(ge=0)
    azimuth_count: int = Field(ge=1)
    range_start: int = Field(ge=0)
    range_count: int = Field(ge=1)


class RawDataParams(AcquisitionParams, frozen=True):
    """Parameters of the ``raw_data`` stage (SI units, angles in rad)."""

    beam_pattern: BeamPatternName = "sinc2"
    targets: list[PointTarget] = Field(min_length=1, max_length=16)


class RawDataRequest(RawDataParams, frozen=True):
    """Raw data parameters plus the window to render (the whole matrix when absent)."""

    view: RawDataView | None = None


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


class RawDataOut(BaseModel):
    """Grayscale PNG views (data URLs) of a window of the raw matrix, and its size."""

    num_pulses: int
    num_samples: int
    first_pulse: int
    first_sample: int
    max_samples: int
    prf: float
    sampling_rate: float
    peak_magnitude: float
    scene_ground_range: float
    view: RawDataView
    azimuth_stride: int
    range_stride: int
    image_width: int
    image_height: int
    magnitude_png: str
    phase_png: str
    real_png: str
    imag_png: str
    targets: list[RawTargetOut]
