import pytest

from sar_sim.background.limits import current_limits
from sar_sim.background.store import NodeStore
from sar_sim.core.machine import pow2_floor


def test_environment_overrides_apply(monkeypatch):
    monkeypatch.setenv("SAR_SIM_LIVE_SAMPLES", "1000")
    assert current_limits().live_samples == 1000


def test_invalid_environment_is_an_error(monkeypatch):
    monkeypatch.setenv("SAR_SIM_JOB_THREADS", "many")
    with pytest.raises(ValueError, match="SAR_SIM_JOB_THREADS"):
        current_limits()


def test_store_budget_replaces_the_computed_store_bytes(disk_tmp, monkeypatch):
    monkeypatch.delenv("SAR_SIM_STORE_BYTES")
    monkeypatch.delenv("SAR_SIM_BACKGROUND_SAMPLES")
    limits = current_limits(NodeStore(disk_tmp, 2**30))
    assert limits.store_bytes == 2**30
    assert limits.background_samples == max(limits.live_samples, pow2_floor(2**30 // 128))


def test_environment_store_bytes_wins_over_the_store_budget(disk_tmp, monkeypatch):
    monkeypatch.setenv("SAR_SIM_STORE_BYTES", str(2**33))
    assert current_limits(NodeStore(disk_tmp, 2**30)).store_bytes == 2**33


def test_machine_derived_store_follows_the_free_disk(disk_tmp, monkeypatch):
    monkeypatch.delenv("SAR_SIM_STORE_BYTES")
    limits = current_limits(NodeStore(disk_tmp, None))
    assert limits.store_bytes > 0
