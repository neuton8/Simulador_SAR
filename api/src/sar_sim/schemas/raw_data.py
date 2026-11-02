"""Scenario (raw data model) and simulated-target models of the processing graph."""

import math
from collections.abc import Mapping
from typing import Any, Self

from pydantic import BaseModel, Field, model_validator

from sar_sim.schemas.link_budget import HardwareParams, Radiometry
from sar_sim.schemas.scene import AcquisitionParams


class PointTarget(BaseModel, frozen=True):
    """A point target as offsets (m) from the scene centre ``(0, G)`` and its amplitude."""

    along_track: float = Field(ge=-1e5, le=1e5, allow_inf_nan=False)
    cross_track: float = Field(ge=-1e5, le=1e5, allow_inf_nan=False)
    amplitude: float = Field(1.0, gt=0, le=1e3, allow_inf_nan=False)
    rcs: float = Field(10.0, gt=0, le=1e6, allow_inf_nan=False)  # m^2, radar_equation


class RawDataParams(AcquisitionParams, HardwareParams, frozen=True):
    """Parameters of the ``raw_data`` stage (SI units, angles in rad).

    ``flight_start``/``flight_stop``: platform along-track positions (m) between which pulses
    are recorded; both None (Auto) covers every target's main lobe. ``radiometry`` picks the
    unitless amplitude (``normalized``) or the radar equation with the hardware parameters
    (``radar_equation``).
    """

    radiometry: Radiometry = "normalized"
    targets: list[PointTarget] = Field(min_length=1, max_length=16)
    flight_start: float | None = Field(None, ge=-1e6, le=1e6, allow_inf_nan=False)
    flight_stop: float | None = Field(None, ge=-1e6, le=1e6, allow_inf_nan=False)

    @model_validator(mode="after")
    def _check_flight(self) -> Self:
        if (self.flight_start is None) != (self.flight_stop is None):
            raise ValueError("Set both flight_start and flight_stop, or neither.")
        if self.flight_start is not None and self.flight_stop <= self.flight_start:
            raise ValueError("flight_stop must be > flight_start.")
        return self


class RawTargetOut(BaseModel):
    """A simulated target. Lengths in m, times in s, angle in rad."""

    along_track: float
    cross_track: float
    amplitude: float
    rcs: float  # m^2
    ground_range: float
    closest_range: float
    zero_doppler_time: float
    beam_center_time: float
    elevation_angle: float
    elevation_weight: float
    illumination_start: float  # platform x where the target enters the azimuth main lobe
    illumination_end: float  # platform x where it leaves the main lobe
    aperture_fraction: float  # lit pulses inside the flight over lit pulses of the whole main lobe
    received_power: float | None  # W at its beam centre (radar_equation)
    snr_in: float | None  # dB, one pulse before compression
    image_snr: float | None  # dB, ideal


class RawDataGridOut(BaseModel):
    """Size of the raw data matrix, the flight and each target's illumination. Lengths in m."""

    first_pulse: int
    num_pulses: int
    first_sample: int
    num_samples: int
    sample_limit: int  # most samples the Raw data block may output live
    background_limit: int  # most samples a background job may output
    flight_start: float  # recorded interval of the platform (the auto one when no flight is set)
    flight_stop: float
    auto_flight_start: float  # union of the targets' azimuth main lobes
    auto_flight_stop: float
    targets: list[RawTargetOut]


def stage_fields(params: RawDataParams) -> dict[str, Any]:
    """Keyword arguments of the raw data stages, with targets as (x, y, amplitude) tuples."""
    targets = [(t.along_track, t.cross_track, t.amplitude) for t in params.targets]
    return params.model_dump(exclude={"targets"}) | {
        "targets": targets,
        "target_rcs": [t.rcs for t in params.targets],
    }


def _optional(value: float) -> float | None:
    """``value``, or None when it is NaN (a budget the normalized radiometry does not have)."""
    return None if math.isnan(value) else float(value)


def simulated_targets(params: RawDataParams, grid: Mapping[str, Any]) -> list[RawTargetOut]:
    """Each target of `params` with its geometry and illumination from `raw_data_grid`."""
    return [
        RawTargetOut(
            along_track=t.along_track,
            cross_track=t.cross_track,
            amplitude=t.amplitude,
            rcs=t.rcs,
            ground_range=float(grid["target_ground_range"][i]),
            closest_range=float(grid["target_closest_range"][i]),
            zero_doppler_time=float(grid["target_zero_doppler_time"][i]),
            beam_center_time=float(grid["target_beam_center_time"][i]),
            elevation_angle=float(grid["target_elevation_angle"][i]),
            elevation_weight=float(grid["target_elevation_weight"][i]),
            illumination_start=float(grid["target_illumination_start"][i]),
            illumination_end=float(grid["target_illumination_end"][i]),
            aperture_fraction=float(grid["target_aperture_fraction"][i]),
            received_power=_optional(grid["target_received_power"][i]),
            snr_in=_optional(grid["target_snr_in"][i]),
            image_snr=_optional(grid["target_image_snr"][i]),
        )
        for i, t in enumerate(params.targets)
    ]
