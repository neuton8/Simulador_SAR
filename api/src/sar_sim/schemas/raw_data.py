"""Scenario (raw data model) and simulated-target models of the processing graph."""

import dataclasses
import math
from collections.abc import Mapping
from typing import Any

from pydantic import BaseModel, Field

from sar_sim.core.scenario import Antenna, Chirp, Flight, Hardware, Platform, PointTarget
from sar_sim.schemas.link_budget import Radiometry


class RawDataParams(BaseModel, frozen=True):
    """Scenario of the raw data stages, grouped as the workspaces set it (SI units, angles in rad).

    ``flight`` is the platform interval recorded; None (Auto) covers every target's main lobe.
    ``radiometry`` picks the unitless amplitude (``normalized``) or the radar equation with
    ``hardware`` (``radar_equation``).
    """

    platform: Platform
    antenna: Antenna
    chirp: Chirp
    hardware: Hardware = Field(default_factory=Hardware)
    radiometry: Radiometry = "normalized"
    targets: list[PointTarget] = Field(min_length=1, max_length=16)
    flight: Flight | None = None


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


def scenario_groups(params: RawDataParams) -> dict[str, Any]:
    """Keyword arguments of the raw data stages: the scenario's parameter objects.

    One key per field of ``RawDataParams``; ``targets`` is a tuple of ``PointTarget``.
    """
    return {
        "platform": params.platform,
        "antenna": params.antenna,
        "chirp": params.chirp,
        "hardware": params.hardware,
        "radiometry": params.radiometry,
        "targets": tuple(params.targets),
        "flight": params.flight,
    }


def stage_fields(params: RawDataParams) -> dict[str, Any]:
    """Scenario of the processing engine: the parameter objects plus the flat fields.

    The Raw data block reads the objects (``scenario_groups``); the other blocks still take the
    platform, antenna and chirp fields as flat keyword arguments (``array`` as a nested dict).
    """
    return {
        **dataclasses.asdict(params.platform),
        **dataclasses.asdict(params.antenna),
        **dataclasses.asdict(params.chirp),
        **scenario_groups(params),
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
