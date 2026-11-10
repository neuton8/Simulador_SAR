import pytest

from bodies import nest
from sar_sim.core.cache import LruCache, ParamsCache
from sar_sim.schemas.signal import SignalDesignParams


def _params(**kwargs):
    base = {"pulse_duration": 1e-5, "chirp_rate": 1e12, "sampling_rate": 1e7}
    return SignalDesignParams.model_validate(nest({**base, **kwargs}))


class TestParamsCache:
    def test_hit_on_equal_params(self):
        cache = ParamsCache(4)
        calls = []
        for _ in range(2):
            cache.get_or_compute("s", _params(), lambda: calls.append(1) or "value")
        assert len(calls) == 1
        assert (cache.hits, cache.misses) == (1, 1)

    def test_miss_on_different_params(self):
        cache = ParamsCache(4)
        cache.get_or_compute("s", _params(), lambda: 1)
        cache.get_or_compute("s", _params(kaiser_beta=3.0), lambda: 2)
        assert (cache.hits, cache.misses) == (0, 2)

    def test_stage_name_is_part_of_key(self):
        assert ParamsCache.key("a", _params()) != ParamsCache.key("b", _params())

    def test_eviction_past_maxsize(self):
        cache = ParamsCache(2)
        for beta in (1.0, 2.0, 3.0):
            cache.get_or_compute("s", _params(kaiser_beta=beta), lambda: 0)
        assert len(cache) == 2
        cache.get_or_compute("s", _params(kaiser_beta=1.0), lambda: 99)
        assert cache.misses == 4  # the oldest entry was evicted

    def test_clear(self):
        cache = ParamsCache(2)
        cache.get_or_compute("s", _params(), lambda: 1)
        cache.clear()
        assert (len(cache), cache.hits, cache.misses) == (0, 0, 0)


class TestValidation:
    def test_maxsize(self):
        with pytest.raises(ValueError, match="maxsize"):
            ParamsCache(0)


def _lru(max_entries=3, max_bytes=100):
    return LruCache(max_entries, max_bytes, len)


class TestLruCache:
    def test_miss_then_hit(self):
        cache = _lru()
        assert cache.get("a") is None
        cache.put("a", "xx")
        assert cache.get("a") == "xx"
        assert (cache.hits, cache.misses, cache.total_bytes) == (1, 1, 2)

    def test_entry_count_evicts_the_oldest(self):
        cache = _lru(max_entries=2)
        for key in "abc":
            cache.put(key, "x")
        assert len(cache) == 2
        assert cache.get("a") is None
        assert cache.get("b") == "x"

    def test_bytes_evict_until_it_fits(self):
        cache = _lru(max_bytes=10)
        cache.put("a", "x" * 4)
        cache.put("b", "x" * 4)
        cache.put("c", "x" * 4)
        assert cache.get("a") is None
        assert cache.total_bytes == 8

    def test_oversized_value_is_not_stored_and_drops_the_key(self):
        cache = _lru(max_bytes=10)
        cache.put("a", "x")
        cache.put("a", "x" * 11)
        assert len(cache) == 0
        assert cache.total_bytes == 0

    def test_get_refreshes_recency(self):
        cache = _lru(max_entries=2)
        cache.put("a", "x")
        cache.put("b", "x")
        cache.get("a")
        cache.put("c", "x")
        assert cache.get("b") is None
        assert cache.get("a") == "x"

    def test_replacing_a_key_updates_the_bytes(self):
        cache = _lru()
        cache.put("a", "xxxx")
        cache.put("a", "xx")
        assert cache.total_bytes == 2

    def test_clear(self):
        cache = _lru()
        cache.put("a", "x")
        cache.get("a")
        cache.clear()
        assert (len(cache), cache.hits, cache.misses, cache.total_bytes) == (0, 0, 0, 0)

    def test_bounds_must_be_positive(self):
        with pytest.raises(ValueError, match="max_entries"):
            LruCache(0, 10, len)
        with pytest.raises(ValueError, match="max_bytes"):
            LruCache(1, 0, len)
