"""System endpoint: RAM, GPUs and the simulator's memory on the machine running the API."""

import dataclasses
import socket

from fastapi import APIRouter

from sar_sim.background.manager import JOBS
from sar_sim.core.gpu import read_gpus
from sar_sim.core.machine import process_rss, read_machine
from sar_sim.schemas.system import GpuOut, SystemOut

router = APIRouter(tags=["system"])


@router.get("/system", operation_id="system_status", response_model=SystemOut)
def system_status() -> SystemOut:
    """RAM, GPUs and the simulator's memory, read now (no cache)."""
    machine = read_machine()
    pid = JOBS.worker_pid()
    return SystemOut(
        hostname=socket.gethostname(),
        total_ram=machine.total_ram,
        available_ram=machine.available_ram,
        api_rss=process_rss(),
        job_rss=process_rss(pid) if pid is not None else None,
        gpus=[GpuOut(**dataclasses.asdict(gpu)) for gpu in read_gpus()],
    )
