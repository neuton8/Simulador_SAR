"""Request and response models of the signal stages."""

import math
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from sar_sim.primitives.processing.matched_filter import quadratic_phase_error

WindowName = Literal["rectangular", "kaiser", "hamming", "hann", "taylor"]
FilterDesign = Literal["replica", "analytic"]

MAX_PULSE_SAMPLES = 16384
MAX_QPE = 2 * math.pi


class SignalDesignParams(BaseModel, frozen=True):
    """Parameters of the ``signal_design`` stage (SI units)."""

    pulse_duration: float = Field(gt=0, le=1e-3, allow_inf_nan=False)
    chirp_rate: float = Field(allow_inf_nan=False)
    sampling_rate: float = Field(gt=0, le=1e10, allow_inf_nan=False)
    window: WindowName = "kaiser"
    kaiser_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    taylor_nbar: int = Field(4, ge=1, le=20)
    taylor_sidelobe_level: float = Field(30.0, gt=0, le=120, allow_inf_nan=False)

    @model_validator(mode="after")
    def _limit_pulse_samples(self) -> "SignalDesignParams":
        n = round(self.pulse_duration * self.sampling_rate)
        if n > MAX_PULSE_SAMPLES:
            raise ValueError(
                f"pulse_duration * sampling_rate gives {n} samples; "
                f"the limit is {MAX_PULSE_SAMPLES}."
            )
        return self


class PointTargetParams(SignalDesignParams):
    """Parameters of the ``point_target_analysis`` stage (SI units)."""

    filter_design: FilterDesign = "replica"
    target_delay: float = Field(0.0, allow_inf_nan=False)
    chip_size: int = Field(32, ge=8, le=128)
    upsample_factor: int = Field(16, ge=1, le=64)
    main_lobe_factor: float = Field(2.8, gt=0, le=10, allow_inf_nan=False)


class PhaseErrorParams(PointTargetParams):
    """Parameters of the ``phase_error_analysis`` stage (SI units)."""

    chirp_rate_error: float = Field(0.0, allow_inf_nan=False)

    @model_validator(mode="after")
    def _limit_qpe(self) -> "PhaseErrorParams":
        qpe = abs(quadratic_phase_error(self.chirp_rate_error, self.pulse_duration))
        if qpe > MAX_QPE:
            raise ValueError(
                f"chirp_rate_error gives |QPE| = {qpe / math.pi:.2f} pi rad; the limit is 2 pi rad."
            )
        return self


class SignalDesignOut(BaseModel):
    """Profiles of the designed chirp. Times in s, frequencies in Hz, phases in rad."""

    time: list[float]
    chirp_real: list[float]
    chirp_imag: list[float]
    phase: list[float]
    instantaneous_frequency: list[float]
    window: list[float]
    frequency: list[float]
    spectrum_magnitude: list[float]
    spectrum_phase: list[float | None]
    posp_magnitude: list[float]
    posp_phase: list[float | None]
    bandwidth: float
    time_bandwidth_product: float
    oversampling_ratio: float
    resolution_3db: float
    num_samples: int


class PointTargetOut(BaseModel):
    """Compression result and image quality parameters (SI units, dB where named)."""

    time: list[float]
    compressed_db: list[float]
    chip_time: list[float]
    chip_db: list[float]
    chip_phase: list[float]
    peak_position: float
    peak_magnitude: float
    peak_phase: float
    irw: float
    irw_samples: float
    irw_broadening: float
    pslr: float
    islr: float
    resolution_3db_rect: float
    bandwidth: float
    oversampling_ratio: float
    time_bandwidth_product: float
    main_lobe_factor: float
    fft_length: int


class PhaseErrorOut(BaseModel):
    """Point-target quality under a quadratic phase error and its sweep (SI units, dB, %)."""

    chirp_rate_error: float
    qpe: float
    ideal_chip_time: list[float]
    ideal_chip_db: list[float]
    chip_time: list[float]
    chip_db: list[float]
    irw: float | None
    irw_broadening_percent: float | None
    pslr: float | None
    islr: float | None
    sweep_qpe: list[float]
    sweep_irw_broadening_percent: list[float | None]
    sweep_pslr: list[float | None]
    sweep_islr: list[float | None]
