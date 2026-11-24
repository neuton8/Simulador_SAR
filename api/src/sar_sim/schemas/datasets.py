"""Response models of ``GET /datasets``: the stored real data sets and the scenario each implies."""

import math

from pydantic import BaseModel

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.scenario import Antenna, Chirp, Platform
from sar_sim.datasets.format import DatasetMeta
from sar_sim.datasets.store import DatasetEntry
from sar_sim.primitives.geometry.real_data import (
    look_angle_from_range,
    squint_from_doppler_centroid,
)
from sar_sim.stages.real_data import first_sample_index

DEFAULT_LOOK_ANGLE = math.radians(20)  # used when a data set has no altitude


class DatasetScenarioOut(BaseModel):
    """The scenario a data set implies (SI units, angles in rad): what picking it applies."""

    platform: Platform
    antenna: Antenna
    chirp: Chirp


class DatasetOut(BaseModel):
    """One file of the datasets folder: valid with its metadata, or invalid with the reason."""

    id: str
    valid: bool
    reason: str | None = None
    title: str | None = None
    sensor: str | None = None
    source: str | None = None
    license: str | None = None
    shape: tuple[int, int] | None = None
    prf: float | None = None
    sampling_rate: float | None = None
    near_range: float | None = None  # m, as stored (see near_range_ref)
    near_range_ref: str | None = None
    doppler_centroid: float | None = None  # Hz
    scenario: DatasetScenarioOut | None = None


def mid_swath_range(meta: DatasetMeta) -> float:
    """Slant range (m) of the middle column of a data set, pulse-centre convention."""
    first = first_sample_index(meta)
    return SPEED_OF_LIGHT * (first + meta.shape[1] // 2) / (2 * meta.sampling_rate)


def dataset_scenario(meta: DatasetMeta) -> DatasetScenarioOut:
    """The scenario of a data set: its acquisition values and a geometry that fits its ranges.

    The look angle puts the closest-approach range R_0 = H / cos(theta_l) at the mid-swath range.
    Without an altitude the look angle is 20 degrees and H = R_mid cos(20 degrees).

    Raises
    ------
    ValueError
        If the Doppler centroid implies a squint above 45 degrees, or the altitude is not below
        the mid-swath range.
    """
    r_mid = mid_swath_range(meta)
    if meta.altitude is None:
        look_angle = DEFAULT_LOOK_ANGLE
        altitude = r_mid * math.cos(look_angle)
    else:
        altitude = meta.altitude
        look_angle = look_angle_from_range(altitude, r_mid)
    squint = squint_from_doppler_centroid(
        meta.doppler_centroid, meta.effective_velocity, meta.wavelength
    )
    return DatasetScenarioOut(
        platform=Platform(
            altitude=altitude,
            look_angle=look_angle,
            squint=squint,
            velocity=meta.effective_velocity,
            prf=meta.prf,
        ),
        antenna=Antenna(
            carrier_frequency=SPEED_OF_LIGHT / meta.wavelength,
            antenna_length=meta.antenna_length,
            antenna_height=meta.antenna_height,
        ),
        chirp=Chirp(
            pulse_duration=meta.pulse_duration,
            chirp_rate=meta.chirp_sign * meta.chirp_bandwidth / meta.pulse_duration,
            sampling_rate=meta.sampling_rate,
        ),
    )


def dataset_out(entry: DatasetEntry) -> DatasetOut:
    """The API view of a store entry; a data set whose scenario cannot be built is invalid."""
    meta = entry.meta
    if meta is None:
        return DatasetOut(id=entry.id, valid=False, reason=entry.reason)
    try:
        scenario = dataset_scenario(meta)
    except ValueError as exc:
        return DatasetOut(id=entry.id, valid=False, reason=f"scenario: {exc}")
    return DatasetOut(
        id=entry.id,
        valid=True,
        title=meta.title,
        sensor=meta.sensor,
        source=meta.source,
        license=meta.license,
        shape=meta.shape,
        prf=meta.prf,
        sampling_rate=meta.sampling_rate,
        near_range=meta.near_range,
        near_range_ref=meta.near_range_ref,
        doppler_centroid=meta.doppler_centroid,
        scenario=scenario,
    )
