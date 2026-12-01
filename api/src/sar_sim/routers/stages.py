"""Endpoints that run the signal stages."""

import dataclasses

import numpy as np
from fastapi import APIRouter

from sar_sim.background.limits import current_limits
from sar_sim.background.store import NODE_STORE
from sar_sim.core.cache import STAGE_CACHE
from sar_sim.core.machine import Limits
from sar_sim.core.scenario import straight_equivalent
from sar_sim.render.latex import link_budget_latex
from sar_sim.render.profiles import (
    magnitude_db,
    masked_unwrapped_phase,
    to_list,
    wrapped_phase,
)
from sar_sim.schemas.antenna import (
    AntennaDesignOut,
    AntennaDesignParams,
    AntennaPatternOut,
    AntennaPatternParams,
    AntennaPlaneOut,
)
from sar_sim.schemas.groups import flat_fields
from sar_sim.schemas.link_budget import LinkBudgetLatexOut, LinkBudgetOut, LinkBudgetParams
from sar_sim.schemas.raw_data import (
    RawDataGridOut,
    RawDataParams,
    scenario_groups,
    simulated_targets,
)
from sar_sim.schemas.scene import SceneGeometryOut, SceneGeometryParams, SceneTrackOut
from sar_sim.schemas.signal import (
    PhaseErrorOut,
    PhaseErrorParams,
    PointTargetOut,
    PointTargetParams,
    SignalDesignOut,
    SignalDesignParams,
)
from sar_sim.stages.antenna_design import AntennaPlane, antenna_design
from sar_sim.stages.antenna_pattern import antenna_pattern
from sar_sim.stages.link_budget import link_budget
from sar_sim.stages.phase_error_analysis import phase_error_analysis
from sar_sim.stages.point_target_analysis import point_target_analysis
from sar_sim.stages.raw_data import raw_data_grid
from sar_sim.stages.scene_geometry import scene_geometry, scene_track
from sar_sim.stages.signal_design import signal_design

router = APIRouter(prefix="/stages", tags=["stages"])


def _run_signal_design(params: SignalDesignParams) -> SignalDesignOut:
    r = signal_design(**flat_fields(params))
    spectrum = r.spectrum
    posp = r.posp_spectrum
    band = np.abs(posp) > 0
    return SignalDesignOut(
        time=to_list(r.time),
        chirp_real=to_list(r.chirp.real),
        chirp_imag=to_list(r.chirp.imag),
        phase=to_list(r.phase),
        instantaneous_frequency=to_list(r.instantaneous_frequency),
        window=to_list(r.window),
        frequency=to_list(r.frequency),
        spectrum_magnitude=to_list(np.abs(spectrum)),
        spectrum_phase=masked_unwrapped_phase(spectrum, band),
        posp_magnitude=to_list(np.abs(posp)),
        posp_phase=masked_unwrapped_phase(posp, band),
        bandwidth=r.bandwidth,
        time_bandwidth_product=r.time_bandwidth_product,
        oversampling_ratio=r.oversampling_ratio,
        resolution_3db=r.resolution_3db,
        num_samples=r.num_samples,
    )


def _run_point_target(params: PointTargetParams) -> PointTargetOut:
    r = point_target_analysis(**flat_fields(params))
    return PointTargetOut(
        time=to_list(r.time),
        compressed_db=magnitude_db(r.compressed),
        chip_time=to_list(r.chip_time),
        chip_db=magnitude_db(r.chip),
        chip_phase=wrapped_phase(r.chip),
        peak_position=r.peak_position,
        peak_magnitude=r.peak_magnitude,
        peak_phase=r.peak_phase,
        irw=r.irw,
        irw_samples=r.irw_samples,
        irw_broadening=r.irw_broadening,
        pslr=r.pslr,
        islr=r.islr,
        resolution_3db_rect=r.resolution_3db_rect,
        bandwidth=r.bandwidth,
        oversampling_ratio=r.oversampling_ratio,
        time_bandwidth_product=r.time_bandwidth_product,
        main_lobe_factor=params.main_lobe_factor,
        fft_length=r.fft_length,
    )


def _run_phase_error(params: PhaseErrorParams) -> PhaseErrorOut:
    r = phase_error_analysis(**flat_fields(params))
    return PhaseErrorOut(
        chirp_rate_error=params.chirp_rate_error,
        qpe=r.qpe,
        ideal_chip_time=to_list(r.ideal_chip_time),
        ideal_chip_db=magnitude_db(r.ideal_chip),
        chip_time=to_list(r.chip_time),
        chip_db=magnitude_db(r.chip, reference=float(np.abs(r.ideal_chip).max())),
        irw=r.irw,
        irw_broadening_percent=r.irw_broadening_percent,
        pslr=r.pslr,
        islr=r.islr,
        sweep_qpe=to_list(r.sweep_qpe),
        sweep_irw_broadening_percent=r.sweep_irw_broadening_percent,
        sweep_pslr=r.sweep_pslr,
        sweep_islr=r.sweep_islr,
    )


def _run_scene_geometry(params: SceneGeometryParams) -> SceneGeometryOut:
    trajectory = params.trajectory
    if trajectory is None:
        return SceneGeometryOut.model_validate(
            scene_geometry(**flat_fields(params, drop=("trajectory",))), from_attributes=True
        )
    base = SceneGeometryParams(
        platform=straight_equivalent(params.platform, trajectory),
        antenna=params.antenna,
        chirp=params.chirp,
        broadening_factor=params.broadening_factor,
    )
    out = SceneGeometryOut.model_validate(
        scene_geometry(**flat_fields(base, drop=("trajectory",))), from_attributes=True
    )
    t = scene_track(params.platform, params.antenna, trajectory)
    fields = dataclasses.asdict(t) | {
        "scene_centre": t.scene_centre.tolist(),
        "positions": t.positions.tolist(),
    }
    return out.model_copy(update={"track": SceneTrackOut(**fields)})


def _run_antenna_pattern(params: AntennaPatternParams) -> AntennaPatternOut:
    r = antenna_pattern(**flat_fields(params, drop=("prf",)))
    return AntennaPatternOut(
        azimuth_angles=to_list(r.azimuth_angles),
        elevation_angles=to_list(r.elevation_angles),
        ground_x=to_list(r.ground_x),
        ground_y=to_list(r.ground_y),
        pattern=np.asarray(r.pattern, dtype=float).tolist(),
        ground_pattern=np.asarray(r.ground_pattern, dtype=float).tolist(),
        azimuth_beamwidth=r.azimuth_beamwidth,
        elevation_beamwidth=r.elevation_beamwidth,
        azimuth_support=r.azimuth_support,
        elevation_support=r.elevation_support,
    )


def _plane_out(p: AntennaPlane) -> AntennaPlaneOut:
    return AntennaPlaneOut(
        length=p.length,
        equivalent_length=p.equivalent_length,
        beamwidth=p.beamwidth,
        support=p.support,
        spacing=p.spacing,
        spacing_wavelengths=p.spacing_wavelengths,
        positions=None if p.positions is None else to_list(p.positions),
        weights=None if p.weights is None else to_list(p.weights),
        taper_efficiency=p.taper_efficiency,
        grating_lobes=to_list(p.grating_lobes),
        pslr=p.pslr,
        islr=p.islr,
        angles=to_list(p.angles),
        pattern_db=magnitude_db(p.pattern, floor_db=-100.0, reference=1.0),
        main_angles=to_list(p.main_angles),
        main_pattern_db=magnitude_db(p.main_pattern, floor_db=-100.0, reference=1.0),
    )


def _run_antenna_design(params: AntennaDesignParams) -> AntennaDesignOut:
    r = antenna_design(**flat_fields(params))
    return AntennaDesignOut(
        wavelength=r.wavelength,
        directivity=r.directivity,
        azimuth=_plane_out(r.azimuth),
        elevation=_plane_out(r.elevation),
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


@router.post(
    "/antenna_design",
    operation_id="run_antenna_design",
    response_model=AntennaDesignOut,
)
def run_antenna_design(params: AntennaDesignParams) -> AntennaDesignOut:
    """Measure the antenna beam and return its cuts and metrics."""
    return STAGE_CACHE.get_or_compute("antenna_design", params, lambda: _run_antenna_design(params))


def _run_link_budget(params: LinkBudgetParams) -> LinkBudgetOut:
    fields = flat_fields(params.model_copy(update={"trajectory": None}), drop=("sampling_rate",))
    r = link_budget(**fields | {"trajectory": params.trajectory})
    latex = link_budget_latex(
        r, params.hardware.transmit_power, params.rcs, params.hardware.antenna_temperature
    )
    return LinkBudgetOut(**dataclasses.asdict(r), latex=LinkBudgetLatexOut(**latex))


@router.post("/link_budget", operation_id="run_link_budget", response_model=LinkBudgetOut)
def run_link_budget(params: LinkBudgetParams) -> LinkBudgetOut:
    """Radar equation, receiver noise and ideal SNR of a reference target at the scene centre."""
    return STAGE_CACHE.get_or_compute("link_budget", params, lambda: _run_link_budget(params))


def _run_raw_data_grid(params: RawDataParams, limits: Limits) -> RawDataGridOut:
    grid = raw_data_grid(**scenario_groups(params))
    return RawDataGridOut(
        first_pulse=grid.first_pulse,
        num_pulses=grid.num_pulses,
        first_sample=grid.first_sample,
        num_samples=grid.num_samples,
        sample_limit=limits.live_samples,
        background_limit=limits.background_samples,
        flight_start=grid.flight_start,
        flight_stop=grid.flight_stop,
        auto_flight_start=grid.auto_flight_start,
        auto_flight_stop=grid.auto_flight_stop,
        placement_radius=grid.placement_radius,
        doppler_bandwidth=grid.doppler_bandwidth,
        prf_below_doppler_bandwidth=grid.prf_below_doppler_bandwidth,
        targets=simulated_targets(grid),
    )


@router.post("/raw_data_grid", operation_id="run_raw_data_grid", response_model=RawDataGridOut)
def run_raw_data_grid(params: RawDataParams) -> RawDataGridOut:
    """Size the raw data of the scenario and each target's illumination, without any sample."""
    limits = current_limits(NODE_STORE)
    grid = STAGE_CACHE.get_or_compute(
        "raw_data_grid", params, lambda: _run_raw_data_grid(params, limits)
    )
    # The limits follow the machine, so a cached grid gets the current ones.
    return grid.model_copy(
        update={"sample_limit": limits.live_samples, "background_limit": limits.background_samples}
    )
