"""Worker process of a background job: runs a processing graph out of core, node by node."""

import errno
import json
import os
import threading
import time
from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from typing import Any

from sar_sim.background.chunks import chunk_spans, run_chunked, turned_copy
from sar_sim.background.store import NodeStore, NodeWriter
from sar_sim.core.blocks import WARNING_FILE, BlockMeta, ProcessingData, get_block, track_warning
from sar_sim.core.catalog import load_catalog
from sar_sim.core.graph import NodeSpec
from sar_sim.core.machine import Limits, disk_free
from sar_sim.render.views import render_analysis, render_image, render_node_view
from sar_sim.schemas.processing import (
    JobOut,
    NodeTimingOut,
    ProcessingRequest,
    SourceExtent,
    graph_order,
    request_key,
    source_extent,
)
from sar_sim.schemas.raw_data import scenario_groups
from sar_sim.stages.raw_data import raw_output_rows

PROGRESS_INTERVAL = 0.5  # seconds between two progress writes of the status file
DISK_MARGIN = 1.1  # free disk wanted over the bytes a node writes
_GIB = 2**30


def _write_status(path: Path, status: JobOut) -> None:
    """Replace the status file atomically, so a poll never reads half a file."""
    temp = Path(f"{path}.tmp")
    temp.write_text(status.model_dump_json())
    os.replace(temp, path)


def _started_at(path: Path, job_id: str) -> float:
    """Start time the manager wrote for this job, else now."""
    try:
        previous = JobOut.model_validate_json(path.read_text())
    except FileNotFoundError, ValueError:
        return time.time()
    if previous.id == job_id and previous.started_at is not None:
        return previous.started_at
    return time.time()


class _Reporter:
    """The job status and its file; every write takes one lock (chunk threads report progress)."""

    def __init__(self, path: Path, status: JobOut) -> None:
        self.status = status
        self._path = path
        self._lock = threading.Lock()
        self._last = 0.0

    def write(self) -> None:
        """Write the status now."""
        with self._lock:
            _write_status(self._path, self.status)
            self._last = time.monotonic()

    def progress(self, fraction: float) -> None:
        """Set the running block's fraction; written at most every ``PROGRESS_INTERVAL`` s (the
        last one, 1.0, always)."""
        with self._lock:
            self.status.progress = fraction
            now = time.monotonic()
            if fraction < 1.0 and now - self._last < PROGRESS_INTERVAL:
                return
            _write_status(self._path, self.status)
            self._last = now


def _gib(n: float) -> str:
    return f"{n / _GIB:.2f} GiB"


def _check_disk(root: Path, title: str, rows: int, cols: int, extra_bytes: int = 0) -> None:
    """Raise ValueError when the free disk cannot hold a ``rows`` x ``cols`` complex64 node
    (plus ``extra_bytes``) with ``DISK_MARGIN`` to spare."""
    needed = DISK_MARGIN * (rows * cols * 8 + extra_bytes)
    free = disk_free(root)
    if free < needed:
        raise ValueError(
            f"Not enough disk space for {title}: needs {_gib(needed)}, {_gib(free)} free."
        )


def _output_shape_estimate(
    meta: BlockMeta, params: Mapping[str, Any], rows: int, cols: int
) -> tuple[int, int]:
    """Rows and columns the block writes, estimated from its input (an FFT with zero padding
    doubles its transform axis)."""
    if params.get("zero_padding"):
        if meta.name == "range_fft":
            return rows, 2 * cols
        if meta.name == "azimuth_fft":
            return 2 * rows, cols
    return rows, cols


def _store_views(writer: NodeWriter, spec: NodeSpec, result: ProcessingData) -> None:
    """Render the views of a committed-to-be matrix (read back from its memmap) into the node."""
    rows, cols = result.data.shape
    writer.write_text("view.json", render_node_view(result).model_dump_json())
    writer.write_text(
        "phase.json", render_image(result, "phase", (0, rows), (0, cols)).model_dump_json()
    )
    if spec.block in ("raw_data", "real_data"):
        writer.write_text(
            "real.json", render_image(result, "real", (0, rows), (0, cols)).model_dump_json()
        )
    writer.write_axes(result)


def _run_node(
    spec: NodeSpec,
    meta: BlockMeta,
    key: str,
    parent_key: str | None,
    kwargs: dict[str, Any],
    extent: SourceExtent,
    store: NodeStore,
    limits: Limits,
    reporter: _Reporter,
    warning: str | None = None,
) -> NodeTimingOut:
    """Compute one node and store it (raises ValueError, MemoryError or OSError).

    A ``warning`` (see ``track_warning``) is stored beside the views as ``WARNING_FILE``.

    Returns the block time: the wall time of the block call (or of ``run_chunked``), without the
    corner turn, the views and the commit; also stored as ``timing.json`` in the node.
    """
    budget = limits.job_ram_bytes // limits.job_threads
    scratch_file: Path | None = None
    writer: NodeWriter | None = None
    try:
        if meta.chunk == "whole":  # a sink reads the parent memmap directly
            assert parent_key is not None
            start = perf_counter()
            report = meta.function(store.open_matrix(parent_key), **kwargs)
            timing = NodeTimingOut(
                compute_seconds=perf_counter() - start, cached=False, measured_in="job"
            )
            files = {
                "analysis.json": render_analysis(report).model_dump_json(),
                "timing.json": timing.model_dump_json(),
            }
            if warning:
                files[WARNING_FILE] = warning
            store.save(key, files)
            return timing
        if meta.chunk == "matrix":  # the block gets the whole parent and fills the output itself
            assert parent_key is not None
            parent = store.open_matrix(parent_key)
            rows, cols = parent.data.shape
            _check_disk(store.root, meta.title, rows, cols)
            reporter.progress(0.0)
            start = perf_counter()
            result = meta.function(parent, **kwargs, progress=reporter.progress)
            timing = NodeTimingOut(
                compute_seconds=perf_counter() - start,
                cached=False,
                measured_in="job",
                pixels_summed=result.pixels_summed,
            )
            writer = store.begin(key)
            out = writer.open_matrix(result.data.shape, False)
            out[:] = result.data
            _store_views(writer, spec, replace(result, data=out))
            writer.write_text("timing.json", timing.model_dump_json())
            if warning:
                writer.write_text(WARNING_FILE, warning)
            writer.commit()
            writer = None
            return timing
        axis = meta.chunk
        if parent_key is None:
            if extent.dataset is not None:  # a stored data set: fixed size, no presum
                count = extent.num_pulses
            else:
                _, count = raw_output_rows(
                    extent.first_pulse,
                    extent.num_pulses,
                    extent.num_samples,
                    int(spec.params["presum"]),
                    kwargs["flight"] is not None,
                    kwargs["sample_limit"],
                    kwargs["presum_input_limit"],
                )
            rows, cols = count, extent.num_samples
            _check_disk(
                store.root, meta.title, *_output_shape_estimate(meta, spec.params, rows, cols)
            )
            spans = chunk_spans(rows, cols, budget)
            source = None
        else:
            parent = store.open_matrix(parent_key)
            rows, cols = parent.data.shape
            flags = parent.data.flags
            turn = not (flags.c_contiguous if axis == "rows" else flags.f_contiguous)
            _check_disk(
                store.root,
                meta.title,
                *_output_shape_estimate(meta, spec.params, rows, cols),
                extra_bytes=rows * cols * 8 if turn else 0,
            )
            if turn:
                scratch_file = store.scratch / f"{key}.npy"
                scratch_file.parent.mkdir(parents=True, exist_ok=True)
                parent = replace(
                    parent, data=turned_copy(parent.data, scratch_file, axis == "columns")
                )
            lines, line_samples = (rows, cols) if axis == "rows" else (cols, rows)
            spans = chunk_spans(lines, line_samples, budget)
            source = parent
        reporter.progress(0.0)
        writer = store.begin(key)
        start = perf_counter()
        result = run_chunked(
            meta.function,
            kwargs,
            source,
            axis,
            spans,
            writer.open_matrix,
            limits.job_threads,
            reporter.progress,
        )
        timing = NodeTimingOut(
            compute_seconds=perf_counter() - start, cached=False, measured_in="job"
        )
        _store_views(writer, spec, result)
        writer.write_text("timing.json", timing.model_dump_json())
        if warning:
            writer.write_text(WARNING_FILE, warning)
        writer.commit()
        writer = None
        return timing
    except BaseException:
        if writer is not None:
            writer.abort()
        raise
    finally:
        if scratch_file is not None:
            scratch_file.unlink(missing_ok=True)


def run_job(
    request_json: str,
    root: str,
    status_path: str,
    job_id: str,
    limits_json: str,
    fresh: bool = False,
) -> None:
    """Run a processing graph out of core, storing every node not stored yet.

    ``limits_json`` = ``json.dumps(dataclasses.asdict(limits))`` from the manager. Per node in
    ``graph_order``: a node whose parent did not finish is ``blocked``, a stored node is
    ``done`` without running, a block that raises ``ValueError`` or ``MemoryError`` marks its
    node ``error`` and its descendants ``blocked`` (other branches continue); any other
    exception ends the job with state ``error``. A source runs ``run_chunked`` over output
    rows. A rows/columns block opens its parent with ``store.open_matrix``; if the parent's
    order differs from the block's axis it uses ``turned_copy`` into ``store.scratch`` (deleted
    when the node ends). A ``whole`` block (sink) gets the parent memmap directly; a ``matrix``
    block gets it too, is given ``progress=`` and returns a whole matrix that is written to the
    store. Before
    opening an output, ``disk_free(root) < 1.1 * rows * cols * 8`` (rows/cols estimated as the
    input's, doubled along the transform axis for FFT blocks with ``zero_padding``) fails the
    node with ``Not enough disk space for <title>: needs <x> GiB, <y> GiB free.``; an
    ``OSError`` with ``errno.ENOSPC`` fails it with ``Disk full while writing <title>.``.
    ``status.timings[node]`` is the node's block time (``NodeTimingOut``): the wall time of the
    block call or of ``run_chunked`` (corner turn, views and commit excluded), stored as
    ``timing.json`` in the node; a stored node reports ``cached=True`` with the stored seconds
    (``None`` when its folder has no ``timing.json``).
    With ``fresh``, the stored nodes of the graph except the source are deleted first.
    ``status.progress`` is the running block's fraction, written at most every 0.5 s (under a
    lock). Views are rendered from the committed memmap (``render_node_view``, ``phase``,
    ``real`` for raw_data), written before ``commit``. After each node:
    ``store.evict(keep=protected, budget=limits.store_bytes)``. The Raw data block gets
    ``sample_limit=background_samples``, ``presum_input_limit=presum_input_samples``.

    Parameters
    ----------
    request_json : str
        The ``ProcessingRequest`` as JSON.
    root : str
        Folder of the node store.
    status_path : str
        File the status is written to.
    job_id : str
        Identifier written in the status.
    limits_json : str
        The ``Limits`` of the manager as JSON (a dict of its fields).
    fresh : bool, default False
        Delete the graph's stored nodes except the source before running.
    """
    load_catalog()
    request = ProcessingRequest.model_validate_json(request_json)
    limits = Limits(**json.loads(limits_json))
    store = NodeStore(Path(root), None)
    path = Path(status_path)
    order, keys = graph_order(request)
    extent = source_extent(request)
    scenario = scenario_groups(request.scenario) | {
        "sample_limit": limits.background_samples,
        "presum_input_limit": limits.presum_input_samples,
        "output_rows": None,
    }
    protected = set(keys.values())

    reporter = _Reporter(
        path,
        JobOut(
            state="running",
            id=job_id,
            request_key=request_key(request),
            nodes={n.id: "queued" for n in order},
            started_at=_started_at(path, job_id),
        ),
    )
    status = reporter.status
    reporter.write()

    try:
        if fresh:
            for spec in order:
                if spec.input is not None:
                    store.remove(keys[spec.id])
        for spec in order:
            if spec.input is not None and status.nodes[spec.input] != "done":
                status.nodes[spec.id] = "blocked"
                reporter.write()
                continue
            if store.has(keys[spec.id]):
                text = store.read_text(keys[spec.id], "timing.json")
                status.timings[spec.id] = (
                    NodeTimingOut.model_validate_json(text).model_copy(update={"cached": True})
                    if text
                    else NodeTimingOut(cached=True)
                )
                status.nodes[spec.id] = "done"
                reporter.write()
                continue
            meta = get_block(spec.block)
            status.nodes[spec.id] = "running"
            status.current_title = meta.title
            status.progress = None
            reporter.write()
            kwargs = {n: scenario[n] for n in meta.scenario} | dict(spec.params)
            parent_key = None if spec.input is None else keys[spec.input]
            try:
                timing = _run_node(
                    spec,
                    meta,
                    keys[spec.id],
                    parent_key,
                    kwargs,
                    extent,
                    store,
                    limits,
                    reporter,
                    track_warning(meta, scenario["trajectory"] is not None, spec.params),
                )
            except (ValueError, MemoryError) as exc:
                status.nodes[spec.id] = "error"
                status.errors[spec.id] = str(exc) or type(exc).__name__
            except OSError as exc:
                if exc.errno != errno.ENOSPC:
                    raise
                status.nodes[spec.id] = "error"
                status.errors[spec.id] = f"Disk full while writing {meta.title}."
            else:
                store.evict(keep=protected, budget=limits.store_bytes)
                status.timings[spec.id] = timing
                status.nodes[spec.id] = "done"
            status.current_title = None
            status.progress = None
            reporter.write()
        status.state = "done"
    except Exception as exc:  # any failure must end the job with a status
        status.state = "error"
        status.error = f"{type(exc).__name__}: {exc}"
    status.current_title = None
    status.progress = None
    status.finished_at = time.time()
    reporter.write()
