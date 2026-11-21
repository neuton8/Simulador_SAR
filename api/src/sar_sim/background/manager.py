"""The one background job: a spawned worker process and its status file."""

import dataclasses
import json
import multiprocessing
import os
import threading
import time
import uuid
from pathlib import Path

from sar_sim.background.store import NODE_STORE, NodeStore
from sar_sim.background.worker import run_job
from sar_sim.core.machine import Limits
from sar_sim.schemas.processing import JobOut, ProcessingRequest, graph_order, request_key

RESTART_MESSAGE = (
    "The API restarted while the job ran; finished blocks are kept: "
    "press Run in background to continue."
)


class JobRunningError(RuntimeError):
    """A background job is already running."""


class JobManager:
    """The one background job: a spawned worker process and its status file."""

    def __init__(self, store: NodeStore) -> None:
        self._store = store
        self._process: multiprocessing.process.BaseProcess | None = None
        self._status_path: Path | None = None
        self._lock = threading.Lock()

    @property
    def store(self) -> NodeStore:
        """The node store the worker writes to."""
        return self._store

    @property
    def _jobs_dir(self) -> Path:
        return self._store.root / "jobs"

    def running(self) -> bool:
        """True while the worker process is alive."""
        process = self._process
        return process is not None and process.is_alive()

    def worker_pid(self) -> int | None:
        """PID of the running worker, or None when no job runs."""
        process = self._process
        return process.pid if process is not None and process.is_alive() else None

    def _write(self, status: JobOut) -> None:
        assert self._status_path is not None
        temp = Path(f"{self._status_path}.tmp")
        temp.write_text(status.model_dump_json())
        os.replace(temp, self._status_path)

    def _read(self) -> JobOut:
        assert self._status_path is not None
        try:
            return JobOut.model_validate_json(self._status_path.read_text())
        except FileNotFoundError, ValueError:
            return JobOut(state="idle")

    def _adopt(self) -> bool:
        """Take over the newest status file in ``jobs/`` that a previous API process left.

        Called (under the lock) only while this process has started no job, so a status still
        ``running`` has no worker any more: it is rewritten as ``error`` with ``RESTART_MESSAGE``,
        ``current_title`` and ``progress`` None and ``finished_at`` now (nodes kept as they were).
        Not called from ``__init__``: the spawned worker must never touch the status file this way.

        Returns
        -------
        bool
            True when a status file was found (``_status_path`` is then set).
        """
        files = (
            sorted(self._jobs_dir.glob("*.json"), key=lambda p: p.stat().st_mtime)
            if self._jobs_dir.is_dir()
            else []
        )
        if not files:
            return False
        self._status_path = files[-1]
        status = self._read()
        if status.state == "running":
            status.state = "error"
            status.error = RESTART_MESSAGE
            status.current_title = None
            status.progress = None
            status.finished_at = time.time()
            self._write(status)
        return True

    def start(self, request: ProcessingRequest, limits: Limits, fresh: bool = False) -> JobOut:
        """Start a worker for ``request`` with ``limits`` (raises JobRunningError while one runs).

        Temporary folders and scratch copies a cancelled job left are deleted first. ``fresh`` is
        passed to ``run_job`` (delete the graph's stored nodes except the source first).
        """
        with self._lock:
            if self.running():
                raise JobRunningError("A background job is already running.")
            self._store.clean_temporary()
            order, _ = graph_order(request)
            job_id = uuid.uuid4().hex
            self._jobs_dir.mkdir(parents=True, exist_ok=True)
            for old in self._jobs_dir.glob("*.json"):
                old.unlink(missing_ok=True)
            self._status_path = self._jobs_dir / f"{job_id}.json"
            status = JobOut(
                state="running",
                id=job_id,
                request_key=request_key(request),
                nodes={n.id: "queued" for n in order},
                started_at=time.time(),
            )
            self._write(status)
            context = multiprocessing.get_context("spawn")
            self._process = context.Process(
                target=run_job,
                args=(
                    request.model_dump_json(),
                    str(self._store.root),
                    str(self._status_path),
                    job_id,
                    json.dumps(dataclasses.asdict(limits)),
                    fresh,
                ),
                daemon=True,
            )
            self._process.start()
            return status

    def current(self) -> JobOut:
        """The last job's status.

        ``idle`` when no job ran since the store was created; a job a previous API process left
        running is reported as interrupted.
        """
        with self._lock:
            if self._status_path is None and not self._adopt():
                return JobOut(state="idle")
            status = self._read()
            process = self._process
            if status.state == "running" and process is not None and not process.is_alive():
                # The worker ends by writing done/error; a dead process still "running" crashed.
                process.join()
                status = self._read()  # it may have finished between the two reads
                if status.state == "running":
                    status.state = "error"
                    status.error = (
                        f"The background worker stopped (exit code {process.exitcode}); "
                        "the machine may have run out of memory."
                    )
                    status.current_title = None
                    status.finished_at = time.time()
                    self._write(status)
            return status

    def cancel(self) -> JobOut:
        """Stop the running worker (state ``cancelled``); the last status when none runs."""
        with self._lock:
            process = self._process
            if process is None or not process.is_alive():
                if self._status_path is None and not self._adopt():
                    return JobOut(state="idle")
                return self._read()
            process.terminate()
            process.join(5)
            if process.is_alive():
                process.kill()
                process.join()
            status = self._read()
            status.state = "cancelled"
            status.current_title = None
            status.finished_at = time.time()
            self._write(status)
            return status


JOBS = JobManager(NODE_STORE)
