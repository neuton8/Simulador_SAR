"""Scenario (raw data model) and simulated-target models of the processing graph."""

from typing import Any

from pydantic import BaseModel, Field

from sar_sim.core.scenario import Antenna, Chirp, Flight, Hardware, Platform, PointTarget
from sar_sim.schemas.link_budget import Radiometry
from sar_sim.stages.raw_data import RawDataGrid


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


# simulated_targets reads every field below by name from a TargetIllumination of the grid; a field
# added here must exist there (tests/schemas/test_raw_data.py checks it).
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
    """Keyword arguments of the raw data stages and engine map of the processing blocks.

    The scenario's parameter objects: one key per field of ``RawDataParams``; ``targets`` is a
    tuple of ``PointTarget``.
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


def simulated_targets(grid: RawDataGrid) -> list[RawTargetOut]:
    """Each target of the grid as the API reports it, read field by field by name."""
    return [RawTargetOut.model_validate(t, from_attributes=True) for t in grid.targets]
