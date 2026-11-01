import os
import socket

from fastapi.testclient import TestClient

from sar_sim.core.gpu import Gpu
from sar_sim.main import app
from sar_sim.routers import system as system_router

client = TestClient(app)


def test_system_reports_this_machine():
    response = client.get("/system")
    assert response.status_code == 200
    data = response.json()
    assert data["hostname"] == socket.gethostname()
    assert data["total_ram"] >= data["available_ram"] > 0
    assert data["api_rss"] > 0
    assert data["job_rss"] is None
    assert isinstance(data["gpus"], list)


def test_system_lists_the_gpus(monkeypatch):
    gpu = Gpu("Test GPU", "NVIDIA", "discrete", "0000:01:00.0", 8 * 2**30, 2**30, 0.5)
    monkeypatch.setattr(system_router, "read_gpus", lambda: [gpu])
    assert client.get("/system").json()["gpus"] == [
        {
            "name": "Test GPU",
            "vendor": "NVIDIA",
            "kind": "discrete",
            "pci_address": "0000:01:00.0",
            "memory_total": 8 * 2**30,
            "memory_used": 2**30,
            "utilization": 0.5,
        }
    ]


def test_system_reports_the_worker_memory(monkeypatch):
    class Stub:
        def worker_pid(self):
            return os.getpid()

    monkeypatch.setattr(system_router, "JOBS", Stub())
    assert client.get("/system").json()["job_rss"] > 0
