"""Endpoint that runs a processing graph on the raw data of a scenario."""

import hashlib
import threading
from collections.abc import Sequence
from typing import Any

import numpy as np
from fastapi import APIRouter

from sar_sim.core.blocks import AxisState, ProcessingData, get_block
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.core.graph import NodeSpec, evaluate, node_keys, order_graph
from sar_sim.render.profiles import magnitude_db
from sar_sim.render.raster import (
    DYNAMIC_RANGE_DB,
    block_max,
    db_gray,
    decimation_stride,
    png_data_url,
    to_gray,
)
from sar_sim.schemas.catalog import DomainsOut
from sar_sim.schemas.processing import (
    AxisOut,
    ChipAxisOut,
    NodeResultOut,
    NodeView,
    PhaseOut,
    PhaseRequest,
    PointTargetAnalysisOut,
    ProcessingNode,
    ProcessingOut,
    ProcessingRequest,
    TargetQualityOut,
)
from sar_sim.schemas.raw_data import RawDataParams, RawTargetOut
from sar_sim.stages.point_target_analysis_2d import PointTargetReport
from sar_sim.stages.raw_data import raw_data_grid

router = APIRouter(prefix="/processing", tags=["processing"])

# Matrices are large; one graph runs at a time.
_RUN_LOCK = threading.Lock()

_QUALITY_FIELDS: tuple[str, ...] = (
    "index",
    "error",
    "expected_along_track",
    "expected_range",
    "peak_along_track",
    "peak_range",
    "azimuth_error",
    "range_error",
    "peak_magnitude",
    "peak_phase",
    "irw_azimuth",
    "irw_range",
    "pslr_azimuth",
    "pslr_range",
    "islr_azimuth",
    "islr_range",
    "islr_2d",
)
CUT_FLOOR_DB = -80.0


def _axis_out(a: AxisState) -> AxisOut:
    if a.domain == "time":
        return AxisOut(domain="time", start=a.first_index / a.rate, step=1 / a.rate, count=a.length)
    return AxisOut(
        domain="frequency",
        start=(a.center_bin - a.length // 2) * a.rate / a.length,
        step=a.rate / a.length,
        count=a.length,
    )


def _render(data: ProcessingData) -> NodeView:
    """dB magnitude PNG of a matrix, decimated by block maximum."""
    rows, cols = data.data.shape
    row_stride = decimation_stride(rows)
    col_stride = decimation_stride(cols)
    magnitude = np.abs(data.data)
    peak = float(magnitude.max())
    image = block_max(magnitude, row_stride, col_stride)
    return NodeView(
        domains=DomainsOut(range=data.range.domain, azimuth=data.azimuth.domain),
        num_rows=rows,
        num_cols=cols,
        azimuth_axis=_axis_out(data.azimuth),
        range_axis=_axis_out(data.range),
        row_stride=row_stride,
        col_stride=col_stride,
        image_width=image.shape[1],
        image_height=image.shape[0],
        peak_magnitude=peak,
        dynamic_range_db=DYNAMIC_RANGE_DB,
        magnitude_png=png_data_url(db_gray(image, peak)),
    )


def _render_phase(data: ProcessingData) -> str:
    """Phase PNG of a matrix (-pi to pi), subsampled with the strides of its magnitude view."""
    rows, cols = data.data.shape
    phase = np.angle(data.data[:: decimation_stride(rows), :: decimation_stride(cols)])
    return png_data_url(to_gray(phase, -np.pi, np.pi))


def _chip_axis(axis: np.ndarray) -> ChipAxisOut:
    return ChipAxisOut(start=float(axis[0]), step=float(axis[1] - axis[0]), count=len(axis))


def _render_analysis(report: PointTargetReport) -> PointTargetAnalysisOut:
    """dB PNG of each chip (0 to -50 dB from its peak), dB cuts and the metrics."""
    targets = []
    for t in report.targets:
        fields = {name: getattr(t, name) for name in _QUALITY_FIELDS}
        if t.chip is None:
            targets.append(TargetQualityOut(**fields))
            continue
        magnitude = np.abs(t.chip)
        targets.append(
            TargetQualityOut(
                **fields,
                chip_png=png_data_url(db_gray(magnitude, float(magnitude.max()))),
                chip_azimuth_axis=_chip_axis(t.chip_along_track),
                chip_range_axis=_chip_axis(t.chip_range),
                cut_azimuth_db=magnitude_db(t.cut_azimuth, floor_db=CUT_FLOOR_DB),
                cut_range_db=magnitude_db(t.cut_range, floor_db=CUT_FLOOR_DB),
            )
        )
    return PointTargetAnalysisOut(
        range_resolution=report.range_resolution,
        azimuth_resolution=report.azimuth_resolution,
        dynamic_range_db=DYNAMIC_RANGE_DB,
        targets=targets,
    )


def _fields(scenario: RawDataParams) -> dict[str, Any]:
    """Keyword arguments of the raw data stages, with targets as (x, y, amplitude) tuples."""
    targets = [(t.along_track, t.cross_track, t.amplitude) for t in scenario.targets]
    return scenario.model_dump(exclude={"targets"}) | {"targets": targets}


def _ordered(
    scenario: RawDataParams, nodes: Sequence[ProcessingNode]
) -> tuple[list[NodeSpec], dict[str, str]]:
    """Nodes in evaluation order and the hash of each node's upstream (raises ValueError)."""
    specs = [
        NodeSpec(n.id, n.block, n.input, n.model_dump(exclude={"id", "block", "input"}))
        for n in nodes
    ]
    order = order_graph(specs)
    scenario_key = hashlib.sha256(scenario.model_dump_json().encode()).hexdigest()
    return order, node_keys(order, scenario_key)


@router.post("/run", operation_id="run_processing", response_model=ProcessingOut)
def run_processing(request: ProcessingRequest) -> ProcessingOut:
    """Run the processing graph on the raw data of the scenario and render every node."""
    scenario = request.scenario
    fields = _fields(scenario)
    grid = raw_data_grid(**fields)
    order, keys = _ordered(scenario, request.nodes)
    by_id = {n.id: n for n in order}

    results: dict[str, NodeResultOut] = {}
    with _RUN_LOCK:
        for spec in order:
            if spec.input is not None and results[spec.input].status != "done":
                results[spec.id] = NodeResultOut(id=spec.id, status="blocked")
                continue
            cached = NODE_VIEW_CACHE.get(keys[spec.id])
            if cached is None:
                try:
                    result = evaluate(spec.id, by_id, keys, fields, MATRIX_CACHE)
                except ValueError as exc:
                    results[spec.id] = NodeResultOut(id=spec.id, status="error", error=str(exc))
                    continue
                cached = (
                    _render(result)
                    if isinstance(result, ProcessingData)
                    else _render_analysis(result)
                )
                NODE_VIEW_CACHE.put(keys[spec.id], cached)
            if isinstance(cached, NodeView):
                results[spec.id] = NodeResultOut(id=spec.id, status="done", view=cached)
            else:
                results[spec.id] = NodeResultOut(id=spec.id, status="done", analysis=cached)

    simulated = [
        RawTargetOut(
            along_track=t.along_track,
            cross_track=t.cross_track,
            amplitude=t.amplitude,
            ground_range=float(grid["target_ground_range"][i]),
            closest_range=float(grid["target_closest_range"][i]),
            zero_doppler_time=float(grid["target_zero_doppler_time"][i]),
            beam_center_time=float(grid["target_beam_center_time"][i]),
            elevation_angle=float(grid["target_elevation_angle"][i]),
            elevation_weight=float(grid["target_elevation_weight"][i]),
        )
        for i, t in enumerate(scenario.targets)
    ]
    return ProcessingOut(
        nodes=[results[n.id] for n in request.nodes],
        targets=simulated,
        num_pulses=int(grid["num_pulses"]),
        num_samples=int(grid["num_samples"]),
        first_pulse=int(grid["first_pulse"]),
        first_sample=int(grid["first_sample"]),
        prf=scenario.prf,
        sampling_rate=scenario.sampling_rate,
    )


@router.post("/phase", operation_id="node_phase", response_model=PhaseOut)
def node_phase(request: PhaseRequest) -> PhaseOut:
    """Phase PNG of one node, from the matrix the run cached (computed again if evicted)."""
    order, keys = _ordered(request.scenario, request.nodes)
    by_id = {n.id: n for n in order}
    if request.node not in by_id:
        raise ValueError(f"Unknown node {request.node!r}.")
    if get_block(by_id[request.node].block).sink:
        raise ValueError(f"Node {request.node!r} is an analysis block and has no phase.")
    key = f"{keys[request.node]}|phase"
    with _RUN_LOCK:
        cached = NODE_VIEW_CACHE.get(key)
        if cached is None:
            data = evaluate(request.node, by_id, keys, _fields(request.scenario), MATRIX_CACHE)
            cached = PhaseOut(phase_png=_render_phase(data))
            NODE_VIEW_CACHE.put(key, cached)
    return cached
