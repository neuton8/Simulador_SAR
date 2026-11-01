"""Worker process of a background job: runs a processing graph and stores every node."""

import os
import time
from pathlib import Path

from sar_sim.background.store import NodeStore
from sar_sim.core.blocks import ProcessingData, get_block
from sar_sim.core.catalog import load_catalog
from sar_sim.render.views import render_analysis, render_image, render_node_view
from sar_sim.schemas.processing import JobOut, ProcessingRequest, graph_order, request_key
from sar_sim.schemas.raw_data import stage_fields
from sar_sim.stages.raw_data import BACKGROUND_SAMPLE_LIMIT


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


def run_job(request_json: str, root: str, max_bytes: int, status_path: str, job_id: str) -> None:
    """Run a processing graph, storing every node not stored yet (worker process entry point).

    Writes ``status_path`` (a ``JobOut`` JSON, replaced atomically) when each node starts and
    ends. Nodes run in ``graph_order``; a stored node is skipped; only the last computed
    matrix stays in memory (a parent not held is loaded from the store). A block that raises
    ``ValueError`` or ``MemoryError`` marks its node ``error`` and its descendants ``blocked``;
    other branches continue. Any other exception ends the job with state ``error``.
    The Raw data block gets ``sample_limit=BACKGROUND_SAMPLE_LIMIT``.

    Parameters
    ----------
    request_json : str
        The ``ProcessingRequest`` as JSON.
    root : str
        Folder of the node store.
    max_bytes : int
        Store budget; the worker evicts down to it after each save.
    status_path : str
        File the status is written to.
    job_id : str
        Identifier written in the status.
    """
    load_catalog()
    request = ProcessingRequest.model_validate_json(request_json)
    store = NodeStore(Path(root), max_bytes)
    path = Path(status_path)
    order, keys = graph_order(request)
    fields = stage_fields(request.scenario) | {"sample_limit": BACKGROUND_SAMPLE_LIMIT}
    protected = set(keys.values())

    status = JobOut(
        state="running",
        id=job_id,
        request_key=request_key(request),
        nodes={n.id: "queued" for n in order},
        started_at=_started_at(path, job_id),
    )
    _write_status(path, status)

    try:
        held_key: str | None = None
        held: ProcessingData | None = None
        for spec in order:
            if spec.input is not None and status.nodes[spec.input] != "done":
                status.nodes[spec.id] = "blocked"
                _write_status(path, status)
                continue
            if store.has(keys[spec.id]):
                status.nodes[spec.id] = "done"
                _write_status(path, status)
                continue
            meta = get_block(spec.block)
            status.nodes[spec.id] = "running"
            status.current_title = meta.title
            _write_status(path, status)
            kwargs = {n: fields[n] for n in meta.scenario} | dict(spec.params)
            try:
                if spec.input is None:
                    result = meta.function(**kwargs)
                else:
                    parent_key = keys[spec.input]
                    if held_key != parent_key or held is None:
                        held, held_key = None, None  # free the old matrix before loading
                        held = store.load_matrix(parent_key)
                        held_key = parent_key
                    result = meta.function(held, **kwargs)
            except (ValueError, MemoryError) as exc:
                status.nodes[spec.id] = "error"
                status.errors[spec.id] = str(exc) or type(exc).__name__
                status.current_title = None
                _write_status(path, status)
                continue
            if isinstance(result, ProcessingData):
                rows, cols = result.data.shape
                files = {
                    "view.json": render_node_view(result).model_dump_json(),
                    "phase.json": render_image(
                        result, "phase", (0, rows), (0, cols)
                    ).model_dump_json(),
                }
                if spec.block == "raw_data":
                    files["real.json"] = render_image(
                        result, "real", (0, rows), (0, cols)
                    ).model_dump_json()
                store.save(keys[spec.id], files, result)
                held, held_key = result, keys[spec.id]
            else:
                store.save(
                    keys[spec.id], {"analysis.json": render_analysis(result).model_dump_json()}
                )
            store.evict(keep=protected)
            status.nodes[spec.id] = "done"
            status.current_title = None
            _write_status(path, status)
        status.state = "done"
    except Exception as exc:  # any failure must end the job with a status
        status.state = "error"
        status.error = f"{type(exc).__name__}: {exc}"
    status.current_title = None
    status.finished_at = time.time()
    _write_status(path, status)
