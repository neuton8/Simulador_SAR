import inspect
import typing

import pytest
from fastapi.testclient import TestClient

from sar_sim.core.blocks import list_blocks
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.main import app
from sar_sim.schemas.processing import ProcessingNode
from sar_sim.stages.raw_data import RAW_DATA_FIELDS

client = TestClient(app)

T = 10e-6
SCENARIO = {
    "altitude": 10e3,
    "look_angle": 1.230457,  # 70.5 deg
    "squint": 0.01745329,  # 1 deg
    "velocity": 250.0,
    "carrier_frequency": 9.4e9,
    "antenna_length": 1.0,
    "antenna_height": 0.24,
    "prf": 600.0,
    "pulse_duration": T,
    "chirp_rate": 10e12,
    "sampling_rate": 120e6,
    "beam_pattern": "sinc2",
    "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
}
CHAIN = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rf", "block": "range_fft", "input": "raw"},
    {"id": "rc", "block": "range_compression", "input": "rf"},
    {"id": "ri", "block": "range_ifft", "input": "rc"},
]


@pytest.fixture(autouse=True)
def clear_caches():
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


def _run(nodes, scenario=SCENARIO):
    return client.post("/processing/run", json={"scenario": scenario, "nodes": nodes})


def _by_id(response):
    return {n["id"]: n for n in response.json()["nodes"]}


class TestChain:
    def test_every_node_is_done(self):
        response = _run(CHAIN)
        assert response.status_code == 200
        nodes = _by_id(response)
        assert [nodes[i]["status"] for i in ("raw", "rf", "rc", "ri")] == ["done"] * 4
        domains = {i: (nodes[i]["view"]["domains"]) for i in nodes}
        assert domains["raw"] == {"range": "time", "azimuth": "time"}
        assert domains["rf"] == {"range": "frequency", "azimuth": "time"}
        assert domains["rc"] == {"range": "frequency", "azimuth": "time"}
        assert domains["ri"] == {"range": "time", "azimuth": "time"}

    def test_views(self):
        nodes = _by_id(_run(CHAIN))
        raw, rf, ri = nodes["raw"]["view"], nodes["rf"]["view"], nodes["ri"]["view"]
        assert (raw["num_rows"], raw["num_cols"]) == (4591, 1231)
        assert (raw["row_stride"], raw["col_stride"]) == (5, 2)
        assert (raw["image_width"], raw["image_height"]) == (616, 919)
        assert rf["num_cols"] == 2464
        assert rf["image_width"] == 822
        assert raw["magnitude_png"].startswith("data:image/png;base64,")
        assert raw["phase_png"].startswith("data:image/png;base64,")
        assert 0.5 * T < ri["peak_magnitude"] <= T
        assert raw["range_axis"]["domain"] == "time"
        assert raw["range_axis"]["start"] == pytest.approx(23382 / 120e6)
        assert raw["azimuth_axis"]["step"] == pytest.approx(1 / 600.0)

    def test_scene_summary(self):
        data = _run(CHAIN).json()
        # 29957.443 m for exactly 70.5 deg; the rounded look angle above gives 29957.433 m
        assert data["targets"][0]["closest_range"] == pytest.approx(29957.443, abs=0.05)
        assert (data["num_pulses"], data["num_samples"]) == (4591, 1231)
        assert (data["first_pulse"], data["first_sample"]) == (-3551, 23382)

    def test_frequency_axis_of_the_azimuth_fft(self):
        nodes = [*CHAIN[:1], {"id": "af", "block": "azimuth_fft", "input": "raw"}]
        view = _by_id(_run(nodes))["af"]["view"]
        # k_c = 4203 on 9216 bins at 600 Hz: first bin (4203 - 4608) 600/9216
        assert view["azimuth_axis"]["start"] == pytest.approx(-405 * 600 / 9216)
        assert view["azimuth_axis"]["domain"] == "frequency"
        assert view["num_rows"] == 9216


class TestCache:
    def test_repeat_request_recomputes_nothing(self):
        _run(CHAIN)
        misses = MATRIX_CACHE.misses
        views = NODE_VIEW_CACHE.hits
        _run(CHAIN)
        assert MATRIX_CACHE.misses == misses
        assert NODE_VIEW_CACHE.hits == views + 4

    def test_late_change_recomputes_only_downstream(self):
        _run(CHAIN)
        misses = MATRIX_CACHE.misses
        changed = [dict(n) for n in CHAIN]
        changed[2]["window"] = "hamming"
        _run(changed)
        # range_compression and range_ifft; raw_data and range_fft are reused
        assert MATRIX_CACHE.misses - misses == 2

    def test_scenario_change_recomputes_everything(self):
        _run(CHAIN)
        misses = MATRIX_CACHE.misses
        _run(CHAIN, {**SCENARIO, "squint": 0.02})
        assert MATRIX_CACHE.misses - misses == 4


class TestFanOut:
    def test_two_branches_from_one_spectrum(self):
        nodes = [
            *CHAIN[:2],
            {"id": "kaiser", "block": "range_compression", "input": "rf"},
            {"id": "rect", "block": "range_compression", "input": "rf", "window": "rectangular"},
        ]
        by_id = _by_id(_run(nodes))
        assert by_id["kaiser"]["status"] == by_id["rect"]["status"] == "done"
        assert by_id["kaiser"]["view"]["peak_magnitude"] != by_id["rect"]["view"]["peak_magnitude"]


class TestGraphErrors:
    def test_duplicate_id(self):
        nodes = [CHAIN[0], {"id": "raw", "block": "range_fft", "input": "raw"}]
        assert _run(nodes).status_code == 422

    def test_two_sources(self):
        nodes = [CHAIN[0], {"id": "raw2", "block": "raw_data"}]
        assert "exactly one source" in _run(nodes).json()["detail"]

    def test_unknown_input(self):
        nodes = [CHAIN[0], {"id": "rf", "block": "range_fft", "input": "zz"}]
        assert "unknown node" in _run(nodes).json()["detail"]

    def test_cycle(self):
        nodes = [
            CHAIN[0],
            {"id": "a", "block": "range_fft", "input": "b"},
            {"id": "b", "block": "range_ifft", "input": "a"},
        ]
        assert "cycle" in _run(nodes).json()["detail"]

    def test_domain_mismatch_names_what_is_missing(self):
        nodes = [CHAIN[0], {"id": "rc", "block": "range_compression", "input": "raw"}]
        response = _run(nodes)
        assert response.status_code == 422
        assert "needs range frequency" in response.json()["detail"]

    def test_unknown_block_is_rejected_by_the_schema(self):
        assert _run([{"id": "x", "block": "nope"}]).status_code == 422

    def test_too_many_nodes(self):
        nodes = [CHAIN[0]] + [
            {"id": f"n{i}", "block": "range_fft", "input": "raw"} for i in range(32)
        ]
        assert _run(nodes).status_code == 422

    def test_target_outside_the_footprint(self):
        far = {**SCENARIO, "targets": [{"along_track": 0.0, "cross_track": 20000.0}]}
        assert _run(CHAIN, far).status_code == 422


class TestNodeErrors:
    def test_oversized_raw_matrix_marks_the_node_and_blocks_the_rest(self):
        wide = {
            **SCENARIO,
            "targets": [
                {"along_track": -20000.0, "cross_track": 0.0},
                {"along_track": 20000.0, "cross_track": 0.0},
            ],
        }
        nodes = _by_id(_run(CHAIN, wide))
        assert nodes["raw"]["status"] == "error"
        assert "limit" in nodes["raw"]["error"]
        assert nodes["raw"]["view"] is None
        assert [nodes[i]["status"] for i in ("rf", "rc", "ri")] == ["blocked"] * 3


class TestSchemaMatchesRegistry:
    def _models(self):
        union = typing.get_args(ProcessingNode)[0]
        return {
            typing.get_args(m.model_fields["block"].annotation)[0]: m
            for m in typing.get_args(union)
        }

    def test_block_names(self):
        assert set(self._models()) == {b.name for b in list_blocks()}

    def test_fields_match_function_parameters(self):
        models = self._models()
        for meta in list_blocks():
            fields = set(models[meta.name].model_fields) - {"id", "block", "input"}
            parameters = set(inspect.signature(meta.function).parameters)
            parameters -= {"data"} | set(meta.scenario)
            assert fields == parameters, meta.name

    def test_raw_data_scenario_fields(self):
        parameters = set(inspect.signature(list_blocks()[0].function).parameters)
        assert list_blocks()[0].name == "raw_data"
        assert parameters == set(RAW_DATA_FIELDS)
