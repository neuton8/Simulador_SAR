"""Endpoints that run the signal stages."""

import numpy as np
from fastapi import APIRouter

from sar_sim.core.cache import STAGE_CACHE
from sar_sim.render.profiles import (
    magnitude_db,
    masked_unwrapped_phase,
    to_list,
    wrapped_phase,
)
from sar_sim.schemas.signal import (
    PointTargetOut,
    PointTargetParams,
    SignalDesignOut,
    SignalDesignParams,
)
from sar_sim.stages.point_target_analysis import point_target_analysis
from sar_sim.stages.signal_design import signal_design

router = APIRouter(prefix="/stages", tags=["stages"])


def _run_signal_design(params: SignalDesignParams) -> SignalDesignOut:
    r = signal_design(**params.model_dump())
    spectrum = r["spectrum"]
    posp = r["posp_spectrum"]
    band = np.abs(posp) > 0
    return SignalDesignOut(
        time=to_list(r["time"]),
        chirp_real=to_list(r["chirp"].real),
        chirp_imag=to_list(r["chirp"].imag),
        phase=to_list(r["phase"]),
        instantaneous_frequency=to_list(r["instantaneous_frequency"]),
        window=to_list(r["window"]),
        frequency=to_list(r["frequency"]),
        spectrum_magnitude=to_list(np.abs(spectrum)),
        spectrum_phase=masked_unwrapped_phase(spectrum, band),
        posp_magnitude=to_list(np.abs(posp)),
        posp_phase=masked_unwrapped_phase(posp, band),
        bandwidth=r["bandwidth"],
        time_bandwidth_product=r["time_bandwidth_product"],
        oversampling_ratio=r["oversampling_ratio"],
        resolution_3db=r["resolution_3db"],
        num_samples=r["num_samples"],
    )


def _run_point_target(params: PointTargetParams) -> PointTargetOut:
    r = point_target_analysis(**params.model_dump())
    return PointTargetOut(
        time=to_list(r["time"]),
        compressed_db=magnitude_db(r["compressed"]),
        chip_time=to_list(r["chip_time"]),
        chip_db=magnitude_db(r["chip"]),
        chip_phase=wrapped_phase(r["chip"]),
        peak_position=r["peak_position"],
        peak_magnitude=r["peak_magnitude"],
        peak_phase=r["peak_phase"],
        irw=r["irw"],
        irw_samples=r["irw_samples"],
        irw_broadening=r["irw_broadening"],
        pslr=r["pslr"],
        islr=r["islr"],
        resolution_3db_rect=r["resolution_3db_rect"],
        bandwidth=r["bandwidth"],
        oversampling_ratio=r["oversampling_ratio"],
        time_bandwidth_product=r["time_bandwidth_product"],
        main_lobe_factor=params.main_lobe_factor,
        fft_length=r["fft_length"],
    )


@router.post("/signal_design", operation_id="run_signal_design", response_model=SignalDesignOut)
def run_signal_design(params: SignalDesignParams) -> SignalDesignOut:
    """Design the chirp and return its time and frequency profiles."""
    return STAGE_CACHE.get_or_compute("signal_design", params, lambda: _run_signal_design(params))


@router.post(
    "/point_target_analysis",
    operation_id="run_point_target_analysis",
    response_model=PointTargetOut,
)
def run_point_target_analysis(params: PointTargetParams) -> PointTargetOut:
    """Compress a point-target echo and return the quality parameters."""
    return STAGE_CACHE.get_or_compute(
        "point_target_analysis", params, lambda: _run_point_target(params)
    )
