"""Resources of the machine running the API and the size limits derived from them."""

import os
import shutil
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

_GIB = 2**30
_CPU_TOPOLOGY = Path("/sys/devices/system/cpu")
ENV_PREFIX = "SAR_SIM_"


@dataclass(frozen=True)
class Machine:
    """Cores and memory of this machine (bytes)."""

    physical_cores: int
    total_ram: int
    available_ram: int


def _physical_cores() -> int:
    """Distinct core sibling lists of ``/sys``, else half the logical CPUs (at least 1)."""
    try:
        siblings = {
            path.read_text().strip()
            for path in _CPU_TOPOLOGY.glob("cpu[0-9]*/topology/core_cpus_list")
        }
    except OSError:
        siblings = set()
    siblings.discard("")
    if siblings:
        return len(siblings)
    return max(1, (os.process_cpu_count() or 1) // 2)


def _total_ram() -> int:
    """Physical memory in bytes (``sysconf``), else 8 GiB."""
    try:
        total = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except ValueError, OSError, AttributeError:
        return 8 * _GIB
    return total if total > 0 else 8 * _GIB


def _available_ram(total: int) -> int:
    """``MemAvailable`` of ``/proc/meminfo`` in bytes, else half of ``total``."""
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                return min(total, max(1, int(line.split()[1]) * 1024))
    except OSError, ValueError, IndexError:
        pass
    return max(1, total // 2)


def process_rss(pid: int | None = None) -> int | None:
    """Resident memory in bytes of a process (``VmRSS`` of ``/proc/<pid>/status``; this process
    when None), or None when it cannot be read."""
    status = Path("/proc") / ("self" if pid is None else str(pid)) / "status"
    try:
        for line in status.read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) * 1024
    except OSError, ValueError, IndexError:
        pass
    return None


def read_machine() -> Machine:
    """Read cores and memory: Linux ``/sys`` and ``/proc``, else portable fallbacks.

    Physical cores = distinct ``/sys/devices/system/cpu/cpu*/topology/core_cpus_list`` values,
    else ``max(1, (os.process_cpu_count() or 1) // 2)``. Total RAM =
    ``os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")``, else 8 GiB. Available RAM =
    ``MemAvailable`` of ``/proc/meminfo``, else half the total.
    """
    total = _total_ram()
    return Machine(_physical_cores(), total, _available_ram(total))


def disk_free(path: Path) -> int:
    """Free bytes on the file system of ``path`` (its nearest existing parent)."""
    probe = Path(path).absolute()
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    return shutil.disk_usage(probe).free


def pow2_floor(n: int) -> int:
    """Largest power of two <= n (1 when n < 2)."""
    return 1 << (n.bit_length() - 1) if n >= 2 else 1


@dataclass(frozen=True)
class Limits:
    """Size limits of live and background processing."""

    live_samples: int
    matrix_cache_bytes: int
    store_bytes: int
    background_samples: int
    presum_input_samples: int
    job_threads: int
    job_ram_bytes: int


def _override(env: Mapping[str, str], name: str) -> int | None:
    """Positive integer of ``SAR_SIM_<name>``, None when unset (ValueError when invalid)."""
    variable = ENV_PREFIX + name
    raw = env.get(variable)
    if raw is None:
        return None
    try:
        value = int(raw)
    except ValueError:
        raise ValueError(f"{variable} must be a positive integer, got {raw!r}.") from None
    if value < 1:
        raise ValueError(f"{variable} must be a positive integer, got {raw!r}.")
    return value


def _pick(env: Mapping[str, str], name: str, computed: int) -> int:
    """The override of ``SAR_SIM_<name>`` when set, else ``computed``."""
    value = _override(env, name)
    return computed if value is None else value


def compute_limits(
    machine: Machine, disk_free_bytes: int, store_used: int, env: Mapping[str, str]
) -> Limits:
    """Apply the rules of the limits table, then the ``SAR_SIM_*`` overrides in ``env``.

    Overrides apply before the dependent rules: an overridden ``store_bytes`` feeds
    ``background_samples``, which feeds ``presum_input_samples``.

    Rules: ``live_samples = pow2_floor(total_ram // (48 * 8))``, ``matrix_cache_bytes =
    total_ram // 8``, ``store_bytes = (disk_free + store_used) // 2``, ``background_samples =
    max(live_samples, pow2_floor(store_bytes // 128))``, ``presum_input_samples = 4 *
    background_samples``, ``job_threads = physical_cores`` and ``job_ram_bytes = max(2**28,
    available_ram // 4)``.

    Raises
    ------
    ValueError
        If an override is not a positive integer (the message names the variable).
    """
    live = _pick(env, "LIVE_SAMPLES", pow2_floor(machine.total_ram // (48 * 8)))
    store = _pick(env, "STORE_BYTES", max(1, (disk_free_bytes + store_used) // 2))
    background = _pick(env, "BACKGROUND_SAMPLES", max(live, pow2_floor(store // 128)))
    return Limits(
        live_samples=live,
        matrix_cache_bytes=_pick(env, "MATRIX_CACHE_BYTES", max(1, machine.total_ram // 8)),
        store_bytes=store,
        background_samples=background,
        presum_input_samples=_pick(env, "PRESUM_INPUT_SAMPLES", 4 * background),
        job_threads=_pick(env, "JOB_THREADS", max(1, machine.physical_cores)),
        job_ram_bytes=_pick(env, "JOB_RAM_BYTES", max(2**28, machine.available_ram // 4)),
    )
