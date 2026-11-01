"""Resources of the machine running the API."""

from typing import Literal

from pydantic import BaseModel


class GpuOut(BaseModel):
    """One GPU; memory in bytes and utilization in [0, 1], None when the driver does not say."""

    name: str
    vendor: str
    kind: Literal["integrated", "discrete", "unknown"]
    pci_address: str
    memory_total: int | None
    memory_used: int | None
    utilization: float | None


class SystemOut(BaseModel):
    """RAM and GPUs of the API machine and the memory the simulator uses (bytes)."""

    hostname: str  # socket.gethostname() of the API machine
    total_ram: int
    available_ram: int
    api_rss: int | None  # the API process
    job_rss: int | None  # the background worker, while a job runs
    gpus: list[GpuOut]
