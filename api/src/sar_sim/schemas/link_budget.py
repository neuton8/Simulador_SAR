"""Request and response models of the link budget stage and its hardware parameters."""

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_serializer

from sar_sim.core.scenario import Antenna, Chirp, Hardware, Platform, Trajectory

Radiometry = Literal["normalized", "radar_equation"]


class LinkBudgetParams(BaseModel, frozen=True):
    """Parameters of the ``link_budget`` stage: the groups and the reference RCS (SI, rad).

    ``hardware`` defaults to the ``DEFAULT_*`` values of ``core/scenario.py``;
    ``chirp.sampling_rate`` is not used. ``trajectory`` is the platform path: None (and the
    straight kind, mapped to None) is the straight track and is left out of the JSON, so the
    straight request keeps its cache key (R-API-29); a curved one sets the reference range and the
    pulses of the arc (R-LNK-37).
    """

    platform: Platform
    antenna: Antenna
    chirp: Chirp
    hardware: Hardware = Field(default_factory=Hardware)
    rcs: float = Field(1.0, gt=0, le=1e6, allow_inf_nan=False)  # reference target, m^2
    trajectory: Trajectory | None = None

    @field_validator("trajectory", mode="after")
    @classmethod
    def _straight_is_none(cls, value: Trajectory | None) -> Trajectory | None:
        """Map the straight kind to None, so both spellings give one request and one key."""
        return None if value is not None and not value.is_curved() else value

    @model_serializer(mode="wrap")
    def _drop_defaults(self, handler: Any) -> dict[str, Any]:
        """Leave out ``trajectory`` while None."""
        data = handler(self)
        if data.get("trajectory") is None:
            data.pop("trajectory", None)
        return data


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
