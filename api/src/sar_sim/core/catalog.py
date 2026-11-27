"""Import every primitive and stage module so the registry is fully populated."""

import importlib

MODULES: tuple[str, ...] = (
    "sar_sim.primitives.geometry.acquisition",
    "sar_sim.primitives.geometry.beam",
    "sar_sim.primitives.geometry.swath",
    "sar_sim.primitives.geometry.azimuth",
    "sar_sim.primitives.geometry.targets",
    "sar_sim.primitives.geometry.real_data",
    "sar_sim.primitives.geometry.trajectory",
    "sar_sim.primitives.signal.axes",
    "sar_sim.primitives.signal.parameters",
    "sar_sim.primitives.signal.chirp",
    "sar_sim.primitives.signal.window",
    "sar_sim.primitives.signal.spectrum",
    "sar_sim.primitives.echo.antenna",
    "sar_sim.primitives.echo.array",
    "sar_sim.primitives.echo.sampling",
    "sar_sim.primitives.echo.raw_data",
    "sar_sim.primitives.echo.radiometry",
    "sar_sim.primitives.processing.matched_filter",
    "sar_sim.primitives.processing.correlation",
    "sar_sim.primitives.processing.transforms",
    "sar_sim.primitives.processing.rcmc",
    "sar_sim.primitives.processing.backprojection",
    "sar_sim.primitives.processing.ground_backprojection",
    "sar_sim.primitives.processing.presum",
    "sar_sim.primitives.processing.squint",
    "sar_sim.primitives.processing.snr_loss",
    "sar_sim.primitives.quality.chip",
    "sar_sim.primitives.quality.peak",
    "sar_sim.primitives.quality.metrics",
    "sar_sim.primitives.quality.metrics_2d",
    "sar_sim.primitives.quality.ground_response",
    "sar_sim.primitives.quality.snr",
    "sar_sim.stages.signal_design",
    "sar_sim.stages.point_target_analysis",
    "sar_sim.stages.phase_error_analysis",
    "sar_sim.stages.scene_geometry",
    "sar_sim.stages.antenna_pattern",
    "sar_sim.stages.antenna_design",
    "sar_sim.stages.link_budget",
    "sar_sim.stages.raw_data",
    "sar_sim.stages.real_data",
    "sar_sim.stages.transforms",
    "sar_sim.stages.range_compression",
    "sar_sim.stages.range_correlation",
    "sar_sim.stages.squint_correction",
    "sar_sim.stages.rcmc",
    "sar_sim.stages.azimuth_compression",
    "sar_sim.stages.azimuth_correlation",
    "sar_sim.stages.backprojection",
    "sar_sim.stages.point_target_analysis_2d",
    "sar_sim.pipelines.rda",
    "sar_sim.pipelines.backprojection",
)


def load_catalog() -> None:
    """Import all primitive and stage modules."""
    for module in MODULES:
        importlib.import_module(module)
