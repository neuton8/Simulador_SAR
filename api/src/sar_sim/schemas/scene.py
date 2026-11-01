"""Request and response models of the scene geometry stage."""

import math
from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, model_validator

from sar_sim.primitives.echo.array import MAX_ARRAY_ELEMENTS

BeamPatternName = Literal["sinc2", "array"]
ArrayTaper = Literal["uniform", "taylor", "chebyshev", "kaiser", "hamming", "hann", "custom"]


class ArrayPlaneParams(BaseModel, frozen=True):
    """One plane of a phased array: N elements spaced d (m), weighted by a taper."""

    num_elements: int = Field(ge=1, le=MAX_ARRAY_ELEMENTS)
    spacing: float = Field(gt=0, le=100, allow_inf_nan=False)
    taper: ArrayTaper = "uniform"
    kaiser_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    taylor_nbar: int = Field(4, ge=1, le=20)
    sidelobe_level: float = Field(30.0, gt=0, le=120, allow_inf_nan=False)  # Taylor, Chebyshev, dB
    weights: list[Annotated[float, Field(ge=0, le=1e3, allow_inf_nan=False)]] | None = Field(
        None, max_length=MAX_ARRAY_ELEMENTS
    )  # custom only

    @model_validator(mode="after")
    def _check_weights(self) -> Self:
        if (self.taper == "custom") != (self.weights is not None):
            raise ValueError("Set weights exactly when taper is 'custom'.")
        if self.weights is not None:
            if len(self.weights) != self.num_elements:
                raise ValueError(
                    f"weights must hold num_elements = {self.num_elements} values, "
                    f"got {len(self.weights)}."
                )
            if max(self.weights) <= 0:
                raise ValueError("At least one weight must be > 0.")
        return self


class ArrayAntennaParams(BaseModel, frozen=True):
    """Separable planar phased array: its azimuth and elevation planes."""

    azimuth: ArrayPlaneParams
    elevation: ArrayPlaneParams


class AntennaParams(BaseModel, frozen=True):
    """Carrier and antenna (SI): an ideal aperture L_a x W_a, or a phased array of that size."""

    carrier_frequency: float = Field(gt=0, le=1e11, allow_inf_nan=False)
    antenna_length: float = Field(gt=0, le=100, allow_inf_nan=False)
    antenna_height: float = Field(gt=0, le=100, allow_inf_nan=False)
    beam_pattern: BeamPatternName = "sinc2"
    array: ArrayAntennaParams | None = None

    @model_validator(mode="after")
    def _check_array(self) -> Self:
        if (self.beam_pattern == "array") != (self.array is not None):
            raise ValueError("Set array exactly when beam_pattern is 'array'.")
        if self.array is not None:
            for name, length, plane in (
                ("antenna_length / azimuth", self.antenna_length, self.array.azimuth),
                ("antenna_height / elevation", self.antenna_height, self.array.elevation),
            ):
                size = plane.num_elements * plane.spacing
                if not math.isclose(length, size, rel_tol=1e-9):
                    raise ValueError(
                        f"{name} must equal num_elements * spacing = {size} m, got {length} m."
                    )
        return self


class PlatformAntennaParams(AntennaParams, frozen=True):
    """Platform, pointing and antenna parameters (SI units, angles in rad)."""

    altitude: float = Field(gt=0, le=1e6, allow_inf_nan=False)
    look_angle: float = Field(gt=0, lt=math.pi / 2, allow_inf_nan=False)
    squint: float = Field(ge=-math.pi / 4, le=math.pi / 4, allow_inf_nan=False)
    velocity: float = Field(gt=0, le=1e4, allow_inf_nan=False)


class AcquisitionParams(PlatformAntennaParams, frozen=True):
    """Platform, antenna, PRF and transmitted chirp."""

    prf: float = Field(gt=0, le=1e5, allow_inf_nan=False)
    pulse_duration: float = Field(gt=0, le=1e-3, allow_inf_nan=False)
    chirp_rate: float = Field(allow_inf_nan=False)
    sampling_rate: float = Field(gt=0, le=1e10, allow_inf_nan=False)


class SceneGeometryParams(AcquisitionParams, frozen=True):
    """Parameters of the ``scene_geometry`` stage (SI units, angles in rad)."""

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
