"""Endpoints that run a processing graph on the raw data of a scenario, live or in a job."""

import threading
from collections.abc import Mapping
from typing import Any

from fastapi import APIRouter, HTTPException

from sar_sim.background.limits import current_limits
from sar_sim.background.manager import JOBS, JobRunningError
from sar_sim.background.store import NODE_STORE
from sar_sim.core.blocks import WARNING_FILE, ProcessingData, get_block, track_warning
from sar_sim.core.cache import MATRIX_CACHE, NODE_TIMING, NODE_VIEW_CACHE
from sar_sim.core.graph import NodeSpec, NodeTiming, evaluate
from sar_sim.core.machine import Limits, disk_free, read_machine
from sar_sim.primitives.processing.presum import presum_window
from sar_sim.render.views import render_analysis, render_image, render_node_view
from sar_sim.schemas.processing import (
    BackprojectionNode,
    ImageOut,
    ImageRequest,
    JobOut,
    MachineOut,
    NodeResultOut,
    NodeTimingOut,
    NodeView,
    PointTargetAnalysisOut,
    ProcessingOut,
    ProcessingRequest,
    RawDataNode,
    RealDataNode,
    SourceExtent,
    StoreOut,
    graph_order,
    request_key,
    source_extent,
)
from sar_sim.schemas.raw_data import RawDataParams, scenario_groups
from sar_sim.stages.backprojection import check_ground_parameters, ground_work
from sar_sim.stages.raw_data import MAX_PRESUM_INPUT_SAMPLES, raw_output_rows

router = APIRouter(prefix="/processing", tags=["processing"])

# Matrices are large; one graph runs at a time.
_RUN_LOCK = threading.Lock()

# A ground Back-projection of more pixels times sub-aperture pulses than this is a job (R-BG-88).
GROUND_WORK_CAP = 2**27


def _curved(params: RawDataParams) -> bool:
    """True when the scenario's trajectory is circular or helical."""
    return params.trajectory is not None and params.trajectory.is_curved()


def _window(bounds: tuple[int, int] | None, size: int, axis: str) -> tuple[int, int]:
    """Half-open window clamped to ``size``, or the whole axis for None (raises ValueError)."""
    if bounds is None:
        return 0, size
    start, stop = bounds
    if start >= size:
        raise ValueError(f"The {axis} window starts at {start}, past the last sample {size - 1}.")
    return start, min(stop, size)


def _presum(request: ProcessingRequest) -> int:
    """Presum factor of the source: the Raw data node's, 1 for a real data set."""
    source = _source(request)
    return source.presum if isinstance(source, RawDataNode) else 1


def _raw_rows(extent: SourceExtent, presum: int) -> int:
    """Rows (pulses) of the source output: the presummed pulses, at least 0."""
    count = (
        presum_window(extent.first_pulse, extent.num_pulses, presum)[1]
        if presum > 1
        else extent.num_pulses
    )
    return max(count, 0)


def _raw_samples(extent: SourceExtent, presum: int) -> int:
    """Samples of the source output: the presummed pulses times the range samples."""
    return _raw_rows(extent, presum) * extent.num_samples


def _ground_nodes(request: ProcessingRequest) -> list[BackprojectionNode]:
    """The Back-projection nodes of the graph that use the ground grid."""
    return [n for n in request.nodes if isinstance(n, BackprojectionNode) and n.grid == "ground"]


def _check_ground_nodes(request: ProcessingRequest) -> None:
    """Raise ValueError (a 422) when a ground Back-projection breaks a scenario bound (R-FOC-66)."""
    for node in _ground_nodes(request):
        check_ground_parameters(
            request.scenario.platform,
            request.scenario.trajectory,
            subaperture_center=node.subaperture_center,
            subaperture_span=node.subaperture_span,
            focus_height=node.focus_height,
        )


def _background_reason(
    request: ProcessingRequest, extent: SourceExtent, limits: Limits
) -> str | None:
    """Why the graph runs as a background job: ``"samples"`` (the source output is over the
    live cap), ``"full_backprojection"`` (a Back-projection node sums the full image),
    ``"long_backprojection"`` (a ground Back-projection whose pixels times sub-aperture pulses
    exceed ``GROUND_WORK_CAP``, R-BG-88), or None."""
    presum = _presum(request)
    if _raw_samples(extent, presum) > limits.live_samples:
        return "samples"
    if any(isinstance(n, BackprojectionNode) and n.region == "full" for n in request.nodes):
        return "full_backprojection"
    ground = _ground_nodes(request)
    if ground:
        groups = scenario_groups(request.scenario)
        rows = max(_raw_rows(extent, presum), 1)
        for node in ground:
            work = ground_work(
                rows,
                groups["platform"],
                groups["antenna"],
                groups["chirp"],
                groups["targets"],
                groups["trajectory"],
                region=node.region,
                patch_size=node.patch_size,
                subaperture_center=node.subaperture_center,
                subaperture_span=node.subaperture_span,
                focus_height=node.focus_height,
                pixel_spacing=node.pixel_spacing,
            )
            if work > GROUND_WORK_CAP:
                return "long_backprojection"
    return None


def _source(request: ProcessingRequest) -> RawDataNode | RealDataNode:
    """The source node (graph_order checks there is exactly one)."""
    return next(n for n in request.nodes if isinstance(n, RawDataNode | RealDataNode))


def _live_scenario(params: RawDataParams, limits: Limits) -> dict[str, Any]:
    """Engine map of a live run: the scenario's parameter objects plus the Raw data run settings."""
    return scenario_groups(params) | {
        "sample_limit": limits.live_samples,
        "presum_input_limit": MAX_PRESUM_INPUT_SAMPLES,
        "output_rows": None,
    }


def _check_background_cap(request: ProcessingRequest, extent: SourceExtent, limits: Limits) -> None:
    """Raise ValueError when the source output is over the background cap."""
    if extent.dataset is not None:  # a stored data set has a fixed size and no presum
        if extent.num_pulses * extent.num_samples > limits.background_samples:
            raise ValueError(
                f"The data set would hold {extent.num_pulses} x {extent.num_samples} samples; "
                f"the limit is {limits.background_samples}."
            )
        return
    raw_output_rows(
        extent.first_pulse,
        extent.num_pulses,
        extent.num_samples,
        _presum(request),
        request.scenario.flight is not None,
        limits.background_samples,
        limits.presum_input_samples,
    )


def _stored_results(
    order: list[NodeSpec],
    keys: Mapping[str, str],
    extent: SourceExtent,
    request: ProcessingRequest,
    limits: Limits,
) -> dict[str, NodeResultOut]:
    """Background mode: stored nodes are done, the rest pending; over the background cap the
    source is an error and the rest blocked."""
    results: dict[str, NodeResultOut] = {}
    try:
        _check_background_cap(request, extent, limits)
    except ValueError as exc:
        for spec in order:
            if spec.input is None:
                results[spec.id] = NodeResultOut(id=spec.id, status="error", error=str(exc))
            else:
                results[spec.id] = NodeResultOut(id=spec.id, status="blocked")
        return results
    for spec in order:
        view = NODE_STORE.read_text(keys[spec.id], "view.json")
        if view is not None:
            result = NodeResultOut(
                id=spec.id, status="done", view=NodeView.model_validate_json(view)
            )
        elif (analysis := NODE_STORE.read_text(keys[spec.id], "analysis.json")) is not None:
            result = NodeResultOut(
                id=spec.id,
                status="done",
                analysis=PointTargetAnalysisOut.model_validate_json(analysis),
            )
        else:
            result = NodeResultOut(id=spec.id, status="pending")
        if result.status == "done":
            result = result.model_copy(
                update={"warning": NODE_STORE.read_text(keys[spec.id], WARNING_FILE)}
            )
            text = NODE_STORE.read_text(keys[spec.id], "timing.json")
            timing = (
                NodeTimingOut.model_validate_json(text).model_copy(update={"cached": True})
                if text
                else NodeTimingOut(cached=True)
            )
            result = result.model_copy(update={"timing": timing})
        results[spec.id] = result
    return results


@router.post("/run", operation_id="run_processing", response_model=ProcessingOut)
def run_processing(request: ProcessingRequest, fresh: bool = False) -> ProcessingOut:
    """Run the processing graph on the raw data of the scenario and render every node.

    Every done node carries its ``timing``: the wall time of its block call, measured by this
    run or stored with the cached result. ``fresh=true`` recomputes every node except the source.

    Over the live cap (``Limits.live_samples``) of Raw data samples nothing is computed: each
    node is reported ``done`` with its stored views or ``pending`` (see the background job
    endpoints).
    """
    scenario = request.scenario
    extent = source_extent(request)
    _check_ground_nodes(request)
    limits = current_limits(NODE_STORE)
    order, keys = graph_order(request)
    by_id = {n.id: n for n in order}
    raw_samples = _raw_samples(extent, _presum(request))
    reason = _background_reason(request, extent, limits)
    mode = "background" if reason else "live"

    results: dict[str, NodeResultOut] = {}
    if mode == "background":
        results = _stored_results(order, keys, extent, request, limits)
    else:
        live_scenario = _live_scenario(scenario, limits)
        timings: dict[str, NodeTiming] = {}
        with _RUN_LOCK:
            for spec in order:
                if spec.input is not None and results[spec.input].status != "done":
                    results[spec.id] = NodeResultOut(id=spec.id, status="blocked")
                    continue
                cached = (
                    None if fresh and spec.input is not None else NODE_VIEW_CACHE.get(keys[spec.id])
                )
                if cached is None:
                    try:
                        result = evaluate(
                            spec.id,
                            by_id,
                            keys,
                            live_scenario,
                            MATRIX_CACHE,
                            timings=timings,
                            fresh=fresh,
                        )
                    except ValueError as exc:
                        results[spec.id] = NodeResultOut(id=spec.id, status="error", error=str(exc))
                        continue
                    cached = (
                        render_node_view(result)
                        if isinstance(result, ProcessingData)
                        else render_analysis(result)
                    )
                    NODE_VIEW_CACHE.put(keys[spec.id], cached)
                if isinstance(cached, NodeView):
                    results[spec.id] = NodeResultOut(id=spec.id, status="done", view=cached)
                else:
                    results[spec.id] = NodeResultOut(id=spec.id, status="done", analysis=cached)
            for node_id, node in results.items():
                if node.status != "done":
                    continue
                key = keys[node_id]
                if key in timings:
                    measured = timings[key]
                    NODE_TIMING.put(key, measured)
                    timing = NodeTimingOut(
                        compute_seconds=measured.seconds,
                        cached=False,
                        measured_in="live",
                        pixels_summed=measured.pixels_summed,
                    )
                else:
                    stored = NODE_TIMING.get(key)
                    timing = NodeTimingOut(
                        compute_seconds=stored.seconds if stored else None,
                        cached=True,
                        measured_in="live" if stored else None,
                        pixels_summed=stored.pixels_summed if stored else None,
                    )
                warning = track_warning(
                    get_block(by_id[node_id].block),
                    _curved(scenario),
                    by_id[node_id].params,
                )
                results[node_id] = node.model_copy(update={"timing": timing, "warning": warning})

    return ProcessingOut(
        nodes=[results[n.id] for n in request.nodes],
        targets=extent.targets,
        num_pulses=extent.num_pulses,
        num_samples=extent.num_samples,
        first_pulse=extent.first_pulse,
        first_sample=extent.first_sample,
        prf=scenario.platform.prf,
        sampling_rate=scenario.chirp.sampling_rate,
        dataset=extent.dataset,
        noise_power=extent.noise_power,
        mode=mode,
        background_reason=reason,
        request_key=request_key(request),
        raw_samples=raw_samples,
        live_limit=limits.live_samples,
        background_limit=limits.background_samples,
    )


@router.post("/image", operation_id="node_image", response_model=ImageOut)
def node_image(request: ImageRequest) -> ImageOut:
    """PNG of one component of a window of one node, from the matrix the run cached.

    In background mode it serves the stored full-view ``phase`` or ``real`` image only.
    """
    order, keys = graph_order(request)
    by_id = {n.id: n for n in order}
    if request.node not in by_id:
        raise ValueError(f"Unknown node {request.node!r}.")
    if get_block(by_id[request.node].block).sink:
        raise ValueError(f"Node {request.node!r} is an analysis block and has no image.")
    extent = source_extent(request)
    limits = current_limits(NODE_STORE)
    if _background_reason(request, extent, limits) is not None:
        if request.rows is not None or request.cols is not None:
            raise ValueError("Zoom is not available for background results.")
        if request.component == "magnitude":
            raise ValueError("In background mode the magnitude comes with /processing/run.")
        text = NODE_STORE.read_text(keys[request.node], f"{request.component}.json")
        if text is None:
            raise ValueError(
                f"Node {request.node!r} has no stored {request.component} image; "
                "run the graph in the background first."
            )
        return ImageOut.model_validate_json(text)
    key = f"{keys[request.node]}|{request.component}|{request.rows}|{request.cols}"
    with _RUN_LOCK:
        cached = NODE_VIEW_CACHE.get(key)
        if cached is None:
            data = evaluate(
                request.node,
                by_id,
                keys,
                _live_scenario(request.scenario, limits),
                MATRIX_CACHE,
            )
            num_rows, num_cols = data.data.shape
            cached = render_image(
                data,
                request.component,
                _window(request.rows, num_rows, "row"),
                _window(request.cols, num_cols, "column"),
            )
            NODE_VIEW_CACHE.put(key, cached)
    return cached


@router.post("/jobs", operation_id="start_job", response_model=JobOut)
def start_job(request: ProcessingRequest, fresh: bool = False) -> JobOut:
    """Run the graph in a background worker, storing every node on disk.

    ``fresh=true`` makes the worker delete the graph's stored nodes except the source first.
    """
    graph_order(request)
    extent = source_extent(request)
    _check_ground_nodes(request)
    limits = current_limits(NODE_STORE)
    if _background_reason(request, extent, limits) is None:
        raise ValueError(
            f"This graph fits the live cap of {limits.live_samples} samples; it runs live."
        )
    _check_background_cap(request, extent, limits)
    try:
        return JOBS.start(request, limits, fresh)
    except JobRunningError:
        raise HTTPException(409, "A background job is already running.") from None


@router.get("/jobs/current", operation_id="current_job", response_model=JobOut)
def current_job() -> JobOut:
    """Status of the last background job (``idle`` when none started since the API did)."""
    return JOBS.current()


@router.post("/jobs/current/cancel", operation_id="cancel_job", response_model=JobOut)
def cancel_job() -> JobOut:
    """Stop the running background job; its stored nodes stay."""
    return JOBS.cancel()


def _store_out() -> StoreOut:
    return StoreOut(
        path=str(NODE_STORE.root),
        num_nodes=NODE_STORE.num_nodes(),
        total_bytes=NODE_STORE.total_bytes(),
        max_bytes=current_limits(NODE_STORE).store_bytes,
    )


@router.get("/store", operation_id="store_info", response_model=StoreOut)
def store_info() -> StoreOut:
    """Size of the on-disk store of background results."""
    return _store_out()


@router.post("/store/clear", operation_id="clear_store", response_model=StoreOut)
def clear_store() -> StoreOut:
    """Delete every stored background result (409 while a job runs)."""
    if JOBS.running():
        raise HTTPException(409, "A background job is running.")
    NODE_STORE.clear()
    return _store_out()


@router.get("/machine", operation_id="machine_info", response_model=MachineOut)
def machine_info() -> MachineOut:
    """Cores, memory and disk of the API machine and the size limits derived from them."""
    machine = read_machine()
    limits = current_limits(NODE_STORE)
    return MachineOut(
        physical_cores=machine.physical_cores,
        total_ram=machine.total_ram,
        available_ram=machine.available_ram,
        disk_free=disk_free(NODE_STORE.root),
        live_samples=limits.live_samples,
        background_samples=limits.background_samples,
        store_bytes=limits.store_bytes,
        job_threads=limits.job_threads,
        job_ram_bytes=limits.job_ram_bytes,
    )
