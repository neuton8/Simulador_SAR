"""Request and response models of the link budget stage and its hardware parameters."""

from typing import Literal

from pydantic import BaseModel, Field

from sar_sim.core.scenario import Antenna, Chirp, Hardware, Platform

Radiometry = Literal["normalized", "radar_equation"]


class LinkBudgetParams(BaseModel, frozen=True):
    """Parameters of the ``link_budget`` stage: the groups and the reference RCS (SI, rad).

    ``hardware`` defaults to the ``DEFAULT_*`` values of ``core/scenario.py``;
    ``chirp.sampling_rate`` is not used.
    """

    platform: Platform
    antenna: Antenna
    chirp: Chirp
    hardware: Hardware = Field(default_factory=Hardware)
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
