"""Block computation time of every processing node, live (stories S1-S3 and S6.5 of the plan)."""

import itertools

import pytest
from fastapi.testclient import TestClient

import sar_sim.core.cache as cache_module
import sar_sim.core.graph as graph_module
import sar_sim.routers.processing as processing_module
from bodies import nest
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_BLOCKS
from sar_sim.schemas.processing import ProcessingRequest, graph_order

client = TestClient(app)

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
}  # 4591 x 1231 raw, 5 651 521 samples
RDA = [
    {"id": "raw", "block": "raw_data"},
    *[
        {"id": name, "block": name, "input": "raw" if i == 0 else RDA_BLOCKS[i - 1]}
        for i, name in enumerate(RDA_BLOCKS)
    ],
    {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_ifft"},
]
BACKPROJECTION = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rcorr", "block": "range_correlation", "input": "raw", "window": "rectangular"},
    {
        "id": "bp",
        "block": "backprojection",
        "input": "rcorr",
        "window": "rectangular",
        "region": "targets",
        "patch_size": 128,
    },
]
STEP = 0.5  # seconds between two readings of the fake clock


@pytest.fixture(autouse=True)
def clear_caches():
    """Empty every node cache (NODE_TIMING too once it exists) before and after each test."""
    caches = [MATRIX_CACHE, NODE_VIEW_CACHE]
    timing = getattr(cache_module, "NODE_TIMING", None)
    if timing is not None:
        caches.append(timing)
    for cache in caches:
        cache.clear()
    yield
    for cache in caches:
        cache.clear()


@pytest.fixture
def fake_clock(monkeypatch):
    """``perf_counter`` of the graph module reads 0.0, 0.5, 1.0, ... so a timed call lasts 0.5 s."""
    clock = itertools.count(0, STEP).__next__
    monkeypatch.setattr(graph_module, "perf_counter", lambda: float(clock()), raising=False)


def _body(nodes):
    return {"scenario": nest(SCENARIO), "nodes": nodes}


def _run(nodes, fresh=False):
    url = "/processing/run?fresh=true" if fresh else "/processing/run"
    return client.post(url, json=_body(nodes))


def _by_id(response):
    assert response.status_code == 200, response.text
    return {n["id"]: n for n in response.json()["nodes"]}


def _timing(node):
    """The ``timing`` of a done node; fails with a message when the API sent none."""
    assert node["status"] == "done", node["id"]
    assert node.get("timing") is not None, f"{node['id']} has no timing"
    return node["timing"]


@pytest.mark.slow
class TestLiveRun:
    def test_live_run_times_each_node(self, fake_clock):
        nodes = _by_id(_run(RDA))
        assert len(nodes) == len(RDA)
        for node in nodes.values():
            timing = _timing(node)
            assert timing["compute_seconds"] == 0.5, node["id"]  # S1.1
            assert timing["cached"] is False, node["id"]  # S1.2
            assert timing["measured_in"] == "live", node["id"]  # S1.2

    def test_live_run_with_the_real_clock(self):
        nodes = _by_id(_run(RDA))
        for node in nodes.values():
            seconds = _timing(node)["compute_seconds"]
            assert seconds is not None and seconds > 0, node["id"]  # S1.3

    def test_rendering_is_not_timed(self, fake_clock, monkeypatch):
        original = processing_module.render_node_view

        def render(result):
            graph_module.perf_counter()  # a reading of the fake clock inside the render
            return original(result)

        monkeypatch.setattr(processing_module, "render_node_view", render)
        nodes = _by_id(_run(RDA))
        for node in nodes.values():
            assert _timing(node)["compute_seconds"] == 0.5, node["id"]  # S1.4

    def test_repeat_run_is_cached(self, fake_clock):
        _run(RDA)
        nodes = _by_id(_run(RDA))
        for node in nodes.values():
            timing = _timing(node)
            assert timing["cached"] is True, node["id"]  # S2.1
            assert timing["compute_seconds"] == 0.5, node["id"]  # S2.1

    def test_evicted_parent_is_charged_per_node(self, fake_clock):
        chain_only = [node for node in RDA if node["id"] != "pta"]  # the child gets a new key
        _run(chain_only)
        MATRIX_CACHE.clear()
        child = {"id": "pta2", "block": "point_target_analysis_2d", "input": "azimuth_ifft"}
        nodes = _by_id(_run([*chain_only, child]))
        chain = ["raw", *RDA_BLOCKS, "pta2"]
        for name in chain:  # S2.2: each node is charged its own 0.5 s, not the sum
            timing = _timing(nodes[name])
            assert timing["cached"] is False, name
            assert timing["compute_seconds"] == 0.5, name

    def test_unknown_time_of_a_cached_node(self, fake_clock):
        _run(RDA)
        request = ProcessingRequest.model_validate(_body(RDA))
        key = graph_order(request)[1]["azimuth_ifft"]
        node_timing = getattr(cache_module, "NODE_TIMING", None)
        assert node_timing is not None, "NODE_TIMING does not exist yet"
        node_timing._entries.pop(key)
        timing = _timing(_by_id(_run(RDA))["azimuth_ifft"])
        assert timing["cached"] is True  # S2.3
        assert timing["compute_seconds"] is None  # S2.3

    def test_fresh_run(self, fake_clock):
        first = _run(RDA)
        _by_id(first)
        fresh = _run(RDA, fresh=True)
        nodes = _by_id(fresh)
        assert _timing(nodes["raw"])["cached"] is True  # S3.1
        for name, node in nodes.items():
            if name == "raw":
                continue
            timing = _timing(node)
            assert timing["cached"] is False, name  # S3.2
            assert timing["compute_seconds"] == 0.5, name  # S3.2
        assert fresh.json()["request_key"] == first.json()["request_key"]  # S3.3
        for name, node in _by_id(_run(RDA)).items():  # S3.4
            assert _timing(node)["cached"] is True, name

    def test_backprojection_pixels_in_result(self):
        nodes = _by_id(_run(BACKPROJECTION))
        assert _timing(nodes["bp"])["pixels_summed"] == 16384  # S6.5
