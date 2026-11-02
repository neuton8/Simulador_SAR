"""Request and response models of the link budget stage and its hardware parameters."""

from typing import Literal

from pydantic import BaseModel, Field

from sar_sim.schemas.scene import PlatformAntennaParams
from sar_sim.stages.link_budget import (
    DEFAULT_ANTENNA_TEMPERATURE,
    DEFAULT_ATMOSPHERIC_ATTENUATION,
    DEFAULT_NOISE_FIGURE,
    DEFAULT_SYSTEM_LOSS,
    DEFAULT_TRANSMIT_POWER,
)

Radiometry = Literal["normalized", "radar_equation"]


class HardwareParams(BaseModel, frozen=True):
    """Transmitter, receiver and propagation of the link budget (SI; losses and noise in dB)."""

    transmit_power: float = Field(DEFAULT_TRANSMIT_POWER, gt=0, le=1e7, allow_inf_nan=False)  # W
    system_loss: float = Field(DEFAULT_SYSTEM_LOSS, ge=0, le=60, allow_inf_nan=False)  # dB
    atmospheric_attenuation: float = Field(
        DEFAULT_ATMOSPHERIC_ATTENUATION, ge=0, le=1e-2, allow_inf_nan=False
    )  # one-way, dB/m
    noise_figure: float = Field(DEFAULT_NOISE_FIGURE, ge=0, le=30, allow_inf_nan=False)  # dB
    antenna_temperature: float = Field(
        DEFAULT_ANTENNA_TEMPERATURE, ge=0, le=1e4, allow_inf_nan=False
    )  # K


class LinkBudgetParams(PlatformAntennaParams, HardwareParams, frozen=True):
    """Parameters of the ``link_budget`` stage (SI units, angles in rad)."""

    prf: float = Field(gt=0, le=1e5, allow_inf_nan=False)
    pulse_duration: float = Field(gt=0, le=1e-3, allow_inf_nan=False)
    chirp_rate: float = Field(allow_inf_nan=False)
    rcs: float = Field(1.0, gt=0, le=1e6, allow_inf_nan=False)  # reference target, m^2


class LinkBudgetLatexOut(BaseModel):
    """The budget's equations with the numbers filled in (KaTeX)."""

    received_power: str
    noise_power: str
    snr_in: str
    image_snr: str


class LinkBudgetOut(BaseModel):
    """Every key of ``link_budget`` (W, K, Hz, m, s; gain in dBi, SNR and gains in dB), + latex."""

    wavelength: float
    gain: float  # dBi
    closest_range: float
    beam_center_range: float
    system_loss_factor: float  # linear L_s
    atmospheric_loss_factor: float  # linear L_atm
    received_power: float  # W
    noise_factor: float  # linear F
    system_temperature: float  # K
    bandwidth: float  # Hz
    noise_power: float  # W
    snr_in: float  # dB, one pulse before compression
    time_bandwidth_product: float
    range_gain: float  # dB
    exposure_time: float  # s
    azimuth_samples: int
    azimuth_gain: float  # dB
    image_snr: float  # dB, ideal
    latex: LinkBudgetLatexOut
