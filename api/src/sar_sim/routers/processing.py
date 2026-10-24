"""Endpoint that runs a processing graph on the raw data of a scenario."""

import hashlib
import threading

import numpy as np
from fastapi import APIRouter

from sar_sim.core.blocks import AxisState, ProcessingData
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.core.graph import NodeSpec, evaluate, node_keys, order_graph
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
    NodeResultOut,
    NodeView,
    ProcessingOut,
    ProcessingRequest,
)
from sar_sim.schemas.raw_data import RawTargetOut
from sar_sim.stages.raw_data import raw_data_grid

router = APIRouter(prefix="/processing", tags=["processing"])

# Matrices are large; one graph runs at a time.
_RUN_LOCK = threading.Lock()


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
    """dB magnitude (block-max decimation) and phase (subsampled) PNGs of a matrix."""
    rows, cols = data.data.shape
    row_stride = decimation_stride(rows)
    col_stride = decimation_stride(cols)
    magnitude = np.abs(data.data)
    peak = float(magnitude.max())
    magnitude_png = png_data_url(db_gray(block_max(magnitude, row_stride, col_stride), peak))
    phase = np.angle(data.data[::row_stride, ::col_stride])
    return NodeView(
        domains=DomainsOut(range=data.range.domain, azimuth=data.azimuth.domain),
        num_rows=rows,
        num_cols=cols,
        azimuth_axis=_axis_out(data.azimuth),
        range_axis=_axis_out(data.range),
        row_stride=row_stride,
        col_stride=col_stride,
        image_width=phase.shape[1],
        image_height=phase.shape[0],
        peak_magnitude=peak,
        dynamic_range_db=DYNAMIC_RANGE_DB,
        magnitude_png=magnitude_png,
        phase_png=png_data_url(to_gray(phase, -np.pi, np.pi)),
    )


@router.post("/run", operation_id="run_processing", response_model=ProcessingOut)
def run_processing(request: ProcessingRequest) -> ProcessingOut:
    """Run the processing graph on the raw data of the scenario and render every node."""
    scenario = request.scenario
    targets = [(t.along_track, t.cross_track, t.amplitude) for t in scenario.targets]
    fields = scenario.model_dump(exclude={"targets"}) | {"targets": targets}
    grid = raw_data_grid(**fields)
    specs = [
        NodeSpec(n.id, n.block, n.input, n.model_dump(exclude={"id", "block", "input"}))
        for n in request.nodes
    ]
    order = order_graph(specs)
    scenario_key = hashlib.sha256(scenario.model_dump_json().encode()).hexdigest()
    keys = node_keys(order, scenario_key)
    by_id = {n.id: n for n in specs}

    results: dict[str, NodeResultOut] = {}
    with _RUN_LOCK:
        for spec in order:
            if spec.input is not None and results[spec.input].status != "done":
                results[spec.id] = NodeResultOut(id=spec.id, status="blocked")
                continue
            view = NODE_VIEW_CACHE.get(keys[spec.id])
            if view is None:
                try:
                    data = evaluate(spec.id, by_id, keys, fields, MATRIX_CACHE)
                except ValueError as exc:
                    results[spec.id] = NodeResultOut(id=spec.id, status="error", error=str(exc))
                    continue
                view = _render(data)
                NODE_VIEW_CACHE.put(keys[spec.id], view)
            results[spec.id] = NodeResultOut(id=spec.id, status="done", view=view)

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
