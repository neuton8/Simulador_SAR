import os
import time

import pytest

from bodies import nest
from sar_sim.background.manager import RESTART_MESSAGE, JobManager, JobRunningError
from sar_sim.background.store import NodeStore
from sar_sim.core.machine import compute_limits, read_machine
from sar_sim.pipelines.rda import RDA_BLOCKS
from sar_sim.schemas.processing import JobOut, ProcessingRequest

SCENARIO = {
    "altitude": 10e3,
    "look_angle": 1.230457,  # 70.5 deg
    "squint": 0.01745329,  # 1 deg
    "velocity": 250.0,
    "carrier_frequency": 9.4e9,
    "antenna_length": 1.0,
    "antenna_height": 0.24,
    "prf": 600.0,
    "pulse_duration": 10e-6,
    "chirp_rate": 10e12,
    "sampling_rate": 120e6,
    "beam_pattern": "sinc2",
    "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
}
CHAIN = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rf", "block": "range_fft", "input": "raw"},
    {"id": "rc", "block": "range_compression", "input": "rf"},
    {"id": "ri", "block": "range_ifft", "input": "rc"},
]
RDA = [
    {"id": "raw", "block": "raw_data"},
    *[
        {"id": name, "block": name, "input": "raw" if i == 0 else RDA_BLOCKS[i - 1]}
        for i, name in enumerate(RDA_BLOCKS)
    ],
    {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_ifft"},
]
TIMEOUT = 120.0


def _request(nodes):
    return ProcessingRequest.model_validate({"scenario": nest(SCENARIO), "nodes": nodes})


def _limits():
    return compute_limits(read_machine(), 0, 0, os.environ)


@pytest.fixture
def manager(disk_tmp):
    jobs = JobManager(NodeStore(disk_tmp / "store", None))
    yield jobs
    jobs.cancel()  # never leave a worker behind


def _wait(manager):
    deadline = time.monotonic() + TIMEOUT
    while time.monotonic() < deadline:
        status = manager.current()
        if status.state != "running":
            return status
        time.sleep(0.2)
    raise AssertionError("The job did not finish in time.")


def test_fresh_manager_is_idle(manager):
    assert manager.current().state == "idle"
    assert not manager.running()


@pytest.mark.slow
def test_chain_runs_to_done(manager):
    status = manager.start(_request(CHAIN), _limits())
    assert status.state == "running"
    assert status.nodes == {"raw": "queued", "rf": "queued", "rc": "queued", "ri": "queued"}
    assert status.id is not None
    final = _wait(manager)
    assert final.state == "done"
    assert set(final.nodes.values()) == {"done"}
    assert manager.store.num_nodes() == 4
    manager._process.join(30)  # the worker may still be exiting after its last write
    assert not manager.running()


def test_second_start_while_running_is_refused(manager):
    manager.start(_request(RDA), _limits())
    with pytest.raises(JobRunningError):
        manager.start(_request(CHAIN), _limits())
    assert manager.cancel().state == "cancelled"


def test_cancel_stops_the_worker(manager):
    manager.start(_request(RDA), _limits())
    status = manager.cancel()
    assert status.state == "cancelled"
    assert status.finished_at is not None
    assert not manager.running()
    assert manager.current().state == "cancelled"


def test_cancel_without_a_job_is_idle(manager):
    assert manager.cancel().state == "idle"


def test_killed_worker_is_reported_as_an_error(manager):
    manager.start(_request(RDA), _limits())
    manager._process.kill()
    manager._process.join()
    status = manager.current()
    assert status.state == "error"
    assert "exit code -9" in status.error


@pytest.mark.slow
def test_start_removes_what_a_cancelled_job_left(manager):
    store = manager.store
    leftover = store.root / "nodes" / ".tmp-abc-1"
    leftover.mkdir(parents=True)
    (leftover / "data.npy").write_bytes(b"x")
    store.scratch.mkdir()
    (store.scratch / "turned.npy").write_bytes(b"x")
    manager.start(_request(CHAIN), _limits())
    assert not leftover.exists()
    assert not store.scratch.exists() or not (store.scratch / "turned.npy").exists()
    assert _wait(manager).state == "done"


@pytest.mark.slow
def test_a_cancelled_job_leaves_a_temporary_folder_the_next_start_removes(manager):
    manager.start(_request(RDA), _limits())
    nodes = manager.store.root / "nodes"
    deadline = time.monotonic() + TIMEOUT
    while not list(nodes.glob(".tmp-*")):
        assert time.monotonic() < deadline, "The worker never began a node."
        time.sleep(0.05)
    assert manager.cancel().state == "cancelled"
    assert list(nodes.glob(".tmp-*"))
    manager.start(_request(CHAIN), _limits())
    assert _wait(manager).state == "done"
    assert not list(nodes.glob(".tmp-*"))


def test_worker_pid_follows_the_running_job(manager):
    assert manager.worker_pid() is None
    manager.start(_request(CHAIN), _limits())
    assert isinstance(manager.worker_pid(), int)
    manager.cancel()
    assert manager.worker_pid() is None


def _leave_status(root, **fields):
    """A status file as a previous API process leaves it in ``<root>/jobs/``."""
    jobs = root / "jobs"
    jobs.mkdir(parents=True, exist_ok=True)
    status = JobOut(
        id="old",
        request_key="k",
        nodes={"raw": "done", "rf": "running"},
        current_title="Range FFT",
        progress=0.4,
        started_at=1.0,
        **fields,
    )
    (jobs / "old.json").write_text(status.model_dump_json())


def test_a_job_left_running_by_a_previous_api_is_reported_interrupted(disk_tmp):
    root = disk_tmp / "store"
    _leave_status(root, state="running")
    status = JobManager(NodeStore(root, None)).current()
    assert status.state == "error"
    assert status.error == RESTART_MESSAGE
    assert status.id == "old"
    assert status.nodes == {"raw": "done", "rf": "running"}
    assert status.current_title is None
    assert status.progress is None
    assert status.finished_at is not None
    assert JobManager(NodeStore(root, None)).current().state == "error"  # the file was rewritten


def test_a_finished_job_of_a_previous_api_is_shown_unchanged(disk_tmp):
    root = disk_tmp / "store"
    _leave_status(root, state="done", finished_at=2.0)
    status = JobManager(NodeStore(root, None)).current()
    assert status.state == "done"
    assert status.error is None
    assert status.finished_at == 2.0


def test_cancel_after_a_restart_returns_the_interrupted_job(disk_tmp):
    root = disk_tmp / "store"
    _leave_status(root, state="running")
    assert JobManager(NodeStore(root, None)).cancel().state == "error"
