"""LRU cache for stage results keyed by a hash of the request parameters."""

import hashlib
import os
from collections import OrderedDict
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel

from sar_sim.core.machine import compute_limits, read_machine

T = TypeVar("T")


class ParamsCache:
    """Least-recently-used cache keyed by ``sha256(stage:params_json)``."""

    def __init__(self, maxsize: int = 64) -> None:
        if maxsize < 1:
            raise ValueError(f"maxsize must be >= 1, got {maxsize}.")
        self.maxsize = maxsize
        self.hits = 0
        self.misses = 0
        self._entries: OrderedDict[str, Any] = OrderedDict()

    @staticmethod
    def key(stage: str, params: BaseModel) -> str:
        """Hash of the stage name and the canonical JSON of its parameters."""
        return hashlib.sha256(f"{stage}:{params.model_dump_json()}".encode()).hexdigest()

    def get_or_compute(self, stage: str, params: BaseModel, compute: Callable[[], T]) -> T:
        """Return the cached value for ``(stage, params)`` or compute and store it."""
        key = self.key(stage, params)
        if key in self._entries:
            self.hits += 1
            self._entries.move_to_end(key)
            return self._entries[key]
        self.misses += 1
        value = compute()
        self._entries[key] = value
        while len(self._entries) > self.maxsize:
            self._entries.popitem(last=False)
        return value

    def clear(self) -> None:
        """Drop all entries and reset the counters."""
        self._entries.clear()
        self.hits = 0
        self.misses = 0

    def __len__(self) -> int:
        return len(self._entries)


class LruCache:
    """Least-recently-used cache keyed by strings, bounded by entry count and total bytes."""

    def __init__(self, max_entries: int, max_bytes: int, sizeof: Callable[[Any], int]) -> None:
        if max_entries < 1:
            raise ValueError(f"max_entries must be >= 1, got {max_entries}.")
        if max_bytes < 1:
            raise ValueError(f"max_bytes must be >= 1, got {max_bytes}.")
        self.max_entries = max_entries
        self.max_bytes = max_bytes
        self.sizeof = sizeof
        self.hits = 0
        self.misses = 0
        self.total_bytes = 0
        self._entries: OrderedDict[str, tuple[Any, int]] = OrderedDict()

    def get(self, key: str) -> Any | None:
        """Return the value of ``key`` (refreshing its recency) or None."""
        if key in self._entries:
            self.hits += 1
            self._entries.move_to_end(key)
            return self._entries[key][0]
        self.misses += 1
        return None

    def put(self, key: str, value: Any) -> None:
        """Store ``value``; a value larger than ``max_bytes`` is not stored (and drops ``key``)."""
        if key in self._entries:
            self.total_bytes -= self._entries.pop(key)[1]
        size = self.sizeof(value)
        if size > self.max_bytes:
            return
        self._entries[key] = (value, size)
        self.total_bytes += size
        while len(self._entries) > self.max_entries or self.total_bytes > self.max_bytes:
            _, (_, old_size) = self._entries.popitem(last=False)
            self.total_bytes -= old_size

    def clear(self) -> None:
        """Drop all entries and reset the counters."""
        self._entries.clear()
        self.total_bytes = 0
        self.hits = 0
        self.misses = 0

    def __len__(self) -> int:
        return len(self._entries)


STAGE_CACHE = ParamsCache(64)
# Full processing matrices (or analysis reports) by upstream hash (RAM / 8) and their renders.
MATRIX_CACHE = LruCache(
    64,
    compute_limits(read_machine(), 0, 0, os.environ).matrix_cache_bytes,
    lambda d: d.nbytes,
)
NODE_VIEW_CACHE = LruCache(256, 2**28, lambda v: len(v.model_dump_json()))
# Block time of the live nodes (a NodeTiming by node key): a cached node reports the time of the
# run that computed it. Kept apart from the two caches above so their hit counters are unchanged.
NODE_TIMING = LruCache(4096, 2**20, lambda _t: 64)
