import os

import pytest

from sar_sim.core.machine import (
    Machine,
    compute_limits,
    disk_free,
    pow2_floor,
    process_rss,
    read_machine,
)

GIB = 2**30
THIS_PC = Machine(physical_cores=4, total_ram=7 * GIB, available_ram=3 * GIB)


def _limits(machine=THIS_PC, free=233 * GIB, used=0, env=None):
    return compute_limits(machine, free, used, env or {})


class TestPow2Floor:
    @pytest.mark.parametrize(
        ("n", "expected"),
        [(0, 1), (1, 1), (2, 2), (3, 2), (2**24, 2**24), (2**24 + 5, 2**24), (2**24 - 1, 2**23)],
    )
    def test_largest_power_of_two_not_above(self, n, expected):
        assert pow2_floor(n) == expected


class TestComputeLimits:
    def test_this_pc(self):
        limits = _limits()
        assert limits.live_samples == 2**24
        assert limits.matrix_cache_bytes == 7 * 2**27
        assert limits.store_bytes == 233 * 2**29
        assert limits.background_samples == 2**29
        assert limits.presum_input_samples == 2**31
        assert limits.job_threads == 4
        assert limits.job_ram_bytes == 3 * 2**28

    def test_big_machine_has_a_bigger_live_cap(self):
        assert _limits(Machine(16, 64 * GIB, 40 * GIB)).live_samples == 2**27

    def test_job_ram_has_a_floor(self):
        assert _limits(Machine(4, 7 * GIB, 100 * 2**20)).job_ram_bytes == 2**28

    def test_store_counts_what_it_already_holds(self):
        assert _limits(free=100 * GIB, used=40 * GIB).store_bytes == 70 * GIB

    def test_background_is_never_below_live(self):
        limits = _limits(free=1000)
        assert limits.background_samples == limits.live_samples == 2**24

    def test_store_override_feeds_the_background_cap(self):
        limits = _limits(env={"SAR_SIM_STORE_BYTES": str(2**34)})
        assert limits.store_bytes == 2**34
        assert limits.background_samples == 2**27
        assert limits.presum_input_samples == 2**29

    def test_background_override_wins_over_the_store(self):
        env = {"SAR_SIM_STORE_BYTES": str(2**34), "SAR_SIM_BACKGROUND_SAMPLES": "1000"}
        limits = _limits(env=env)
        assert limits.background_samples == 1000
        assert limits.presum_input_samples == 4000

    def test_every_override(self):
        env = {
            "SAR_SIM_LIVE_SAMPLES": "11",
            "SAR_SIM_MATRIX_CACHE_BYTES": "12",
            "SAR_SIM_STORE_BYTES": "13",
            "SAR_SIM_BACKGROUND_SAMPLES": "14",
            "SAR_SIM_PRESUM_INPUT_SAMPLES": "15",
            "SAR_SIM_JOB_THREADS": "16",
            "SAR_SIM_JOB_RAM_BYTES": "17",
        }
        limits = _limits(env=env)
        assert [
            limits.live_samples,
            limits.matrix_cache_bytes,
            limits.store_bytes,
            limits.background_samples,
            limits.presum_input_samples,
            limits.job_threads,
            limits.job_ram_bytes,
        ] == [11, 12, 13, 14, 15, 16, 17]

    @pytest.mark.parametrize("value", ["0", "-3", "abc", "1.5", ""])
    def test_invalid_override_names_the_variable(self, value):
        with pytest.raises(ValueError, match="SAR_SIM_JOB_THREADS"):
            _limits(env={"SAR_SIM_JOB_THREADS": value})


class TestReadMachine:
    def test_fields_are_positive_and_consistent(self):
        machine = read_machine()
        assert machine.physical_cores >= 1
        assert machine.total_ram >= 1
        assert machine.available_ram >= 1
        assert machine.available_ram <= machine.total_ram

    def test_disk_free_of_a_missing_path_uses_its_parent(self, tmp_path):
        assert disk_free(tmp_path / "missing" / "deeper") > 0


class TestProcessRss:
    def test_this_process_has_resident_memory(self):
        assert process_rss() > 0

    def test_another_process_by_pid(self):
        assert process_rss(os.getpid()) > 0

    def test_unreadable_process_is_none(self):
        assert process_rss(-1) is None
