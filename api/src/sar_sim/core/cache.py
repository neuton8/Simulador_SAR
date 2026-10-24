"""LRU cache for stage results keyed by a hash of the request parameters."""

import hashlib
from collections import OrderedDict
from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel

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


STAGE_CACHE = ParamsCache(64)
# Raw data matrices are up to 2**24 complex64 samples (128 MiB), so keep few.
RAW_DATA_CACHE = ParamsCache(2)
# Rendered views (four PNGs of at most 1024 x 1024 pixels).
RAW_VIEW_CACHE = ParamsCache(8)
