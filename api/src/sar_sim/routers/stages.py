"""Endpoints that run the signal stages."""

import numpy as np
from fastapi import APIRouter

from sar_sim.core.cache import RAW_DATA_CACHE, RAW_VIEW_CACHE, STAGE_CACHE
from sar_sim.render.profiles import (
    magnitude_db,
    masked_unwrapped_phase,
    to_list,
    wrapped_phase,
)
from sar_sim.render.raster import (
    block_max,
    clamp_view,
    decimation_stride,
    png_data_url,
    to_gray,
)
from sar_sim.schemas.antenna import AntennaPatternOut, AntennaPatternParams
from sar_sim.schemas.raw_data import (
    RawDataOut,
    RawDataParams,
    RawDataRequest,
    RawDataView,
    RawTargetOut,
)
from sar_sim.schemas.scene import SceneGeometryOut, SceneGeometryParams
from sar_sim.schemas.signal import (
    PhaseErrorOut,
    PhaseErrorParams,
    PointTargetOut,
    PointTargetParams,
    SignalDesignOut,
    SignalDesignParams,
)
from sar_sim.stages.antenna_pattern import antenna_pattern
from sar_sim.stages.phase_error_analysis import phase_error_analysis
from sar_sim.stages.point_target_analysis import point_target_analysis
from sar_sim.stages.raw_data import raw_data
from sar_sim.stages.scene_geometry import scene_geometry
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


def _run_phase_error(params: PhaseErrorParams) -> PhaseErrorOut:
    r = phase_error_analysis(**params.model_dump())
    return PhaseErrorOut(
        chirp_rate_error=params.chirp_rate_error,
        qpe=r["qpe"],
        ideal_chip_time=to_list(r["ideal_chip_time"]),
        ideal_chip_db=magnitude_db(r["ideal_chip"]),
        chip_time=to_list(r["chip_time"]),
        chip_db=magnitude_db(r["chip"], reference=float(np.abs(r["ideal_chip"]).max())),
        irw=r["irw"],
        irw_broadening_percent=r["irw_broadening_percent"],
        pslr=r["pslr"],
        islr=r["islr"],
        sweep_qpe=to_list(r["sweep_qpe"]),
        sweep_irw_broadening_percent=r["sweep_irw_broadening_percent"],
        sweep_pslr=r["sweep_pslr"],
        sweep_islr=r["sweep_islr"],
    )


def _run_scene_geometry(params: SceneGeometryParams) -> SceneGeometryOut:
    r = scene_geometry(**params.model_dump())
    return SceneGeometryOut(
        **{k: to_list(v) if isinstance(v, np.ndarray) else v for k, v in r.items()}
    )


def _run_antenna_pattern(params: AntennaPatternParams) -> AntennaPatternOut:
    r = antenna_pattern(**params.model_dump())
    return AntennaPatternOut(
        azimuth_angles=to_list(r["azimuth_angles"]),
        elevation_angles=to_list(r["elevation_angles"]),
        ground_x=to_list(r["ground_x"]),
        ground_y=to_list(r["ground_y"]),
        pattern=np.asarray(r["pattern"], dtype=float).tolist(),
        ground_pattern=np.asarray(r["ground_pattern"], dtype=float).tolist(),
        azimuth_beamwidth=r["azimuth_beamwidth"],
        elevation_beamwidth=r["elevation_beamwidth"],
        azimuth_support=r["azimuth_support"],
        elevation_support=r["elevation_support"],
    )


def _raw_matrix(params: RawDataParams) -> dict:
    return raw_data(
        **params.model_dump(exclude={"targets"}),
        targets=[(t.along_track, t.cross_track, t.amplitude) for t in params.targets],
    )


def _run_raw_data(params: RawDataRequest) -> RawDataOut:
    base = RawDataParams(**params.model_dump(exclude={"view"}))
    r = RAW_DATA_CACHE.get_or_compute("raw_data", base, lambda: _raw_matrix(base))
    v = params.view
    rows, cols = r["data"].shape
    a0, na, c0, nc = clamp_view(
        rows,
        cols,
        None if v is None else (v.azimuth_start, v.azimuth_count, v.range_start, v.range_count),
    )
    crop = r["data"][a0 : a0 + na, c0 : c0 + nc]
    stride_a = decimation_stride(na)
    stride_r = decimation_stride(nc)
    magnitude = np.abs(crop)
    peak = float(magnitude.max())
    scale = peak if peak > 0 else 1.0
    sub = crop[::stride_a, ::stride_r]
    targets = [
        RawTargetOut(
            along_track=t.along_track,
            cross_track=t.cross_track,
            amplitude=t.amplitude,
            ground_range=float(r["target_ground_range"][i]),
            closest_range=float(r["target_closest_range"][i]),
            zero_doppler_time=float(r["target_zero_doppler_time"][i]),
            beam_center_time=float(r["target_beam_center_time"][i]),
            elevation_angle=float(r["target_elevation_angle"][i]),
            elevation_weight=float(r["target_elevation_weight"][i]),
        )
        for i, t in enumerate(params.targets)
    ]
    return RawDataOut(
        num_pulses=r["num_pulses"],
        num_samples=r["num_samples"],
        first_pulse=r["first_pulse"],
        first_sample=r["first_sample"],
        max_samples=r["max_samples"],
        prf=params.prf,
        sampling_rate=params.sampling_rate,
        peak_magnitude=peak,
        scene_ground_range=r["scene_ground_range"],
        view=RawDataView(azimuth_start=a0, azimuth_count=na, range_start=c0, range_count=nc),
        azimuth_stride=stride_a,
        range_stride=stride_r,
        image_width=sub.shape[1],
        image_height=sub.shape[0],
        magnitude_png=png_data_url(to_gray(block_max(magnitude, stride_a, stride_r), 0.0, scale)),
        phase_png=png_data_url(to_gray(np.angle(sub), -np.pi, np.pi)),
        real_png=png_data_url(to_gray(sub.real, -scale, scale)),
        imag_png=png_data_url(to_gray(sub.imag, -scale, scale)),
        targets=targets,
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


@router.post(
    "/phase_error_analysis",
    operation_id="run_phase_error_analysis",
    response_model=PhaseErrorOut,
)
def run_phase_error_analysis(params: PhaseErrorParams) -> PhaseErrorOut:
    """Measure point-target quality under a quadratic phase error and sweep it."""
    return STAGE_CACHE.get_or_compute(
        "phase_error_analysis", params, lambda: _run_phase_error(params)
    )


@router.post(
    "/scene_geometry",
    operation_id="run_scene_geometry",
    response_model=SceneGeometryOut,
)
def run_scene_geometry(params: SceneGeometryParams) -> SceneGeometryOut:
    """Compute the acquisition geometry, swath, range sampling and resolutions of the scene."""
    return STAGE_CACHE.get_or_compute("scene_geometry", params, lambda: _run_scene_geometry(params))


@router.post(
    "/antenna_pattern",
    operation_id="run_antenna_pattern",
    response_model=AntennaPatternOut,
)
def run_antenna_pattern(params: AntennaPatternParams) -> AntennaPatternOut:
    """Evaluate the two-way antenna beam pattern in angle and on the ground."""
    return STAGE_CACHE.get_or_compute(
        "antenna_pattern", params, lambda: _run_antenna_pattern(params)
    )


@router.post("/raw_data", operation_id="run_raw_data", response_model=RawDataOut)
def run_raw_data(params: RawDataRequest) -> RawDataOut:
    """Simulate the raw echo of the point targets and render a grayscale view of it."""
    return RAW_VIEW_CACHE.get_or_compute("raw_data", params, lambda: _run_raw_data(params))
