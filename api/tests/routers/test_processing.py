import base64
import inspect
import math
import struct
import typing

import pytest
from fastapi.testclient import TestClient

from bodies import nest
from sar_sim.core.blocks import list_blocks
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_BLOCKS, RDA_TIME_BLOCKS
from sar_sim.primitives.echo.antenna import plane_beam
from sar_sim.schemas.processing import ProcessingNode
from sar_sim.schemas.raw_data import RawDataParams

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
TAYLOR = {
    "azimuth": {
        "num_elements": 64,
        "spacing": 1 / 64,
        "taper": "taylor",
        "taylor_nbar": 4,
        "sidelobe_level": 30.0,
    },
    "elevation": {
        "num_elements": 15,
        "spacing": 0.016,
        "taper": "taylor",
        "taylor_nbar": 4,
        "sidelobe_level": 30.0,
    },
}
RADAR = {**SCENARIO, "radiometry": "radar_equation"}
NOISY = {"id": "raw", "block": "raw_data", "noise": "gaussian", "noise_seed": 1}
LAM = 299_792_458.0 / 9.4e9
CHAIN = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rf", "block": "range_fft", "input": "raw"},
    {"id": "rc", "block": "range_compression", "input": "rf"},
    {"id": "ri", "block": "range_ifft", "input": "rc"},
]
RDA = [
    {"id": "raw", "block": "raw_data"},
    *[
        {"id": name, "block": name, "input": "raw" if i == 0 else RDA_BLOCKS[i - 1]}
        for i, name in enumerate(RDA_BLOCKS)
    ],
    {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_ifft"},
]
RDA_TIME = [
    {"id": "raw", "block": "raw_data"},
    *[
        {"id": name, "block": name, "input": "raw" if i == 0 else RDA_TIME_BLOCKS[i - 1]}
        for i, name in enumerate(RDA_TIME_BLOCKS)
    ],
    {"id": "pta", "block": "point_target_analysis_2d", "input": "azimuth_correlation"},
]
SQUINT_THEN_CORRELATION = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rf", "block": "range_fft", "input": "raw"},
    {"id": "rc", "block": "range_compression", "input": "rf"},
    {"id": "sq", "block": "squint_correction", "input": "rc"},
    {"id": "ri", "block": "range_ifft", "input": "sq"},
    {"id": "af", "block": "azimuth_fft", "input": "ri"},
    {"id": "rcmc", "block": "rcmc", "input": "af"},
    {"id": "ai", "block": "azimuth_ifft", "input": "rcmc"},
    {"id": "ac", "block": "azimuth_correlation", "input": "ai"},
]


@pytest.fixture(autouse=True)
def clear_caches():
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


def _run(nodes, scenario=SCENARIO):
    return client.post("/processing/run", json={"scenario": nest(scenario), "nodes": nodes})


def _by_id(response):
    return {n["id"]: n for n in response.json()["nodes"]}


def _image(node, nodes=CHAIN, scenario=SCENARIO, **extra):
    return client.post(
        "/processing/image",
        json={"scenario": nest(scenario), "nodes": nodes, "node": node, **extra},
    )


def _png(response):
    return base64.b64decode(response.json()["png"].split(",", 1)[1])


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

    @pytest.mark.slow
    def test_views(self):
        nodes = _by_id(_run(CHAIN))
        raw, rf, ri = nodes["raw"]["view"], nodes["rf"]["view"], nodes["ri"]["view"]
        assert (raw["num_rows"], raw["num_cols"]) == (4591, 1231)
        assert (raw["row_stride"], raw["col_stride"]) == (5, 2)
        assert (raw["image_width"], raw["image_height"]) == (616, 919)
        assert rf["num_cols"] == 2464
        assert rf["image_width"] == 822
        assert raw["magnitude_png"].startswith("data:image/png;base64,")
        assert "phase_png" not in raw
        assert 0.5 * T < ri["peak_magnitude"] <= T
        assert raw["range_axis"]["domain"] == "time"
        assert raw["range_axis"]["start"] == pytest.approx(23382 / 120e6)
        assert raw["azimuth_axis"]["step"] == pytest.approx(1 / 600.0)

    def test_radar_equation_scales_the_raw_data(self):
        # sqrt(P_r) = 1.5305e-7 sqrt(W) at the beam centre for sigma = 10 m^2 (the default)
        scenario = {**SCENARIO, "radiometry": "radar_equation"}
        response = _run([{"id": "raw", "block": "raw_data"}], scenario)
        assert response.status_code == 200
        assert _by_id(response)["raw"]["view"]["peak_magnitude"] == pytest.approx(
            1.5305e-7, rel=1e-2
        )
        assert response.json()["targets"][0]["snr_in"] == pytest.approx(-15.33, abs=1e-2)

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


@pytest.mark.slow
class TestRda:
    @pytest.fixture(scope="module")
    def nodes(self):
        MATRIX_CACHE.clear()
        NODE_VIEW_CACHE.clear()
        response = _run(RDA)
        assert response.status_code == 200
        return _by_id(response)

    def test_every_node_is_done(self, nodes):
        assert len(nodes) == 9
        assert {n["status"] for n in nodes.values()} == {"done"}

    def test_views_of_the_rda_steps(self, nodes):
        rcmc = nodes["rcmc"]["view"]
        assert rcmc["domains"] == {"range": "time", "azimuth": "frequency"}
        assert (rcmc["num_rows"], rcmc["num_cols"]) == (9216, 1231)
        image = nodes["azimuth_ifft"]["view"]
        assert image["domains"] == {"range": "time", "azimuth": "time"}
        assert (image["num_rows"], image["num_cols"]) == (4591, 1231)

    def test_analysis_node_has_no_view(self, nodes):
        pta = nodes["pta"]
        assert pta["view"] is None
        analysis = pta["analysis"]
        assert analysis["range_resolution"] == pytest.approx(1.328081, rel=1e-5)
        assert analysis["azimuth_resolution"] == 0.5
        assert analysis["dynamic_range_db"] == 40

    def test_target_quality_with_the_default_windows(self, nodes):
        analysis = nodes["pta"]["analysis"]
        t = analysis["targets"][0]
        assert t["error"] is None
        assert t["expected_range"] == pytest.approx(29957.443, abs=0.05)
        assert abs(t["azimuth_error"]) < 0.2
        assert abs(t["range_error"]) < 0.05
        assert 1.1 < t["irw_range"] / analysis["range_resolution"] < 1.25
        assert 1.2 < t["irw_azimuth"] / analysis["azimuth_resolution"] < 1.4
        assert t["pslr_range"] < -18
        assert t["pslr_azimuth"] < -20
        assert t["chip_png"].startswith("data:image/png;base64,")
        assert len(t["cut_azimuth_db"]) == len(t["cut_range_db"]) == 512
        assert t["chip_azimuth_axis"]["count"] == 512
        assert t["chip_azimuth_axis"]["step"] == pytest.approx(250 / 600 / 16)
        assert t["chip_range_axis"]["step"] == pytest.approx(299792458 / (2 * 120e6) / 16)


@pytest.mark.slow
class TestTimeDomainRda:
    @pytest.fixture(scope="module")
    def nodes(self):
        MATRIX_CACHE.clear()
        NODE_VIEW_CACHE.clear()
        response = _run(RDA_TIME)
        assert response.status_code == 200
        return _by_id(response)

    def test_every_node_is_done(self, nodes):
        assert len(nodes) == 7
        assert {n["status"] for n in nodes.values()} == {"done"}

    def test_target_quality_matches_the_frequency_path(self, nodes):
        analysis = nodes["pta"]["analysis"]
        t = analysis["targets"][0]
        assert t["error"] is None
        assert abs(t["azimuth_error"] - 0.13) < 0.05
        assert abs(t["range_error"]) < 0.05
        assert 1.1 < t["irw_range"] / analysis["range_resolution"] < 1.25
        assert 1.2 < t["irw_azimuth"] / analysis["azimuth_resolution"] < 1.4


@pytest.mark.slow
def test_azimuth_correlation_refuses_squint_corrected_data():
    response = _run(SQUINT_THEN_CORRELATION)
    assert response.status_code == 200
    last = _by_id(response)["ac"]
    assert last["status"] == "error"
    assert "squint-corrected" in last["error"]


SQUINT_THEN_BACKPROJECTION = [
    {"id": "raw", "block": "raw_data"},
    {"id": "rf", "block": "range_fft", "input": "raw"},
    {"id": "rc", "block": "range_compression", "input": "rf"},
    {"id": "sq", "block": "squint_correction", "input": "rc"},
    {"id": "ri", "block": "range_ifft", "input": "sq"},
    {"id": "bp", "block": "backprojection", "input": "ri"},
    {"id": "pta", "block": "point_target_analysis_2d", "input": "bp"},
]


def _backprojection_graph(region):
    return [
        {"id": "raw", "block": "raw_data"},
        {"id": "rcorr", "block": "range_correlation", "input": "raw"},
        {"id": "bp", "block": "backprojection", "input": "rcorr", "region": region},
    ]


@pytest.mark.slow
def test_backprojection_refuses_squint_corrected_data():
    response = _run(SQUINT_THEN_BACKPROJECTION)
    assert response.status_code == 200
    nodes = _by_id(response)
    assert nodes["bp"]["status"] == "error"
    assert "backprojection" in nodes["bp"]["error"]
    assert "squint-corrected" in nodes["bp"]["error"]
    assert nodes["pta"]["status"] == "blocked"


def test_full_backprojection_runs_in_background():
    response = _run(_backprojection_graph("full"))
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "background"
    assert body["background_reason"] == "full_backprojection"
    assert _by_id(response)["bp"]["status"] == "pending"


@pytest.mark.slow
def test_targets_backprojection_runs_live():
    response = _run(_backprojection_graph("targets"))
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "live"
    assert body["background_reason"] is None


class TestPhasedArray:
    def test_analysis_follows_the_measured_beam(self):
        scenario = {**SCENARIO, "beam_pattern": "array", "array": TAYLOR}
        nodes = [
            {"id": "raw", "block": "raw_data"},
            {"id": "pta", "block": "point_target_analysis_2d", "input": "raw"},
        ]
        response = _run(nodes, scenario)
        assert response.status_code == 200
        by_id = _by_id(response)
        assert by_id["raw"]["status"] == by_id["pta"]["status"] == "done"
        expected = plane_beam("array", LAM, 1.0, TAYLOR["azimuth"]).equivalent_length / 2
        assert by_id["pta"]["analysis"]["azimuth_resolution"] == pytest.approx(expected, rel=1e-9)

    def test_array_mode_without_the_array_is_rejected(self):
        response = _run(CHAIN, {**SCENARIO, "beam_pattern": "array"})
        assert response.status_code == 422


class TestAnalysisNode:
    GRAPH = [
        {"id": "raw", "block": "raw_data"},
        {"id": "pta", "block": "point_target_analysis_2d", "input": "raw"},
    ]

    def test_analysis_of_the_raw_matrix(self):
        nodes = _by_id(_run(self.GRAPH))
        assert nodes["raw"]["status"] == nodes["pta"]["status"] == "done"
        assert nodes["pta"]["view"] is None
        assert nodes["pta"]["analysis"]["targets"][0]["error"] is None

    def test_repeat_request_recomputes_nothing(self):
        _run(self.GRAPH)
        misses = MATRIX_CACHE.misses
        views = NODE_VIEW_CACHE.hits
        _run(self.GRAPH)
        assert MATRIX_CACHE.misses == misses
        assert NODE_VIEW_CACHE.hits == views + 2


class TestCache:
    def test_repeat_request_recomputes_nothing(self):
        _run(CHAIN)
        misses = MATRIX_CACHE.misses
        views = NODE_VIEW_CACHE.hits
        _run(CHAIN)
        assert MATRIX_CACHE.misses == misses
        assert NODE_VIEW_CACHE.hits == views + 4

    @pytest.mark.slow
    def test_late_change_recomputes_only_downstream(self):
        _run(CHAIN)
        misses = MATRIX_CACHE.misses
        changed = [dict(n) for n in CHAIN]
        changed[2]["window"] = "hamming"
        _run(changed)
        # range_compression and range_ifft; raw_data and range_fft are reused
        assert MATRIX_CACHE.misses - misses == 2

    @pytest.mark.slow
    def test_scenario_change_recomputes_everything(self):
        _run(CHAIN)
        misses = MATRIX_CACHE.misses
        _run(CHAIN, {**SCENARIO, "squint": 0.02})
        assert MATRIX_CACHE.misses - misses == 4


class TestImage:
    def test_magnitude_is_viridis_by_default(self):
        response = _image("raw")
        assert response.status_code == 200
        png = _png(response)
        assert png[25] == 2
        assert struct.unpack(">II", png[16:24]) == (616, 919)
        data = response.json()
        assert (data["row_stride"], data["col_stride"]) == (5, 2)

    def test_phase_is_gray(self):
        response = _image("raw", component="phase")
        png = _png(response)
        assert png[25] == 0
        assert struct.unpack(">II", png[16:24]) == (616, 919)
        assert response.json()["limit"] == pytest.approx(math.pi)

    def test_real_part_is_gray(self):
        response = _image("raw", component="real")
        assert _png(response)[25] == 0
        assert response.json()["limit"] > 0

    def test_window_at_full_resolution(self):
        data = _image("ri", rows=[3500, 3600], cols=[550, 650]).json()
        assert (data["row_start"], data["row_stop"]) == (3500, 3600)
        assert (data["col_start"], data["col_stop"]) == (550, 650)
        assert (data["row_stride"], data["col_stride"]) == (1, 1)
        assert data["image_width"] == data["image_height"] == 100

    def test_window_colours_use_the_peak_of_the_whole_matrix(self):
        peak = _by_id(_run(CHAIN))["ri"]["view"]["peak_magnitude"]
        data = _image("ri", rows=[3500, 3600], cols=[550, 650]).json()
        assert data["limit"] == pytest.approx(peak)

    def test_window_is_clamped(self):
        assert _image("ri", rows=[4500, 99999]).json()["row_stop"] == 4591

    def test_window_past_the_end(self):
        response = _image("ri", rows=[5000, 5100])
        assert response.status_code == 422
        assert "row window" in response.json()["detail"]

    def test_empty_or_negative_window(self):
        assert _image("ri", rows=[10, 10]).status_code == 422
        assert _image("ri", rows=[-1, 5]).status_code == 422

    def test_reuses_the_matrices_of_the_run(self):
        _run(CHAIN)
        misses = MATRIX_CACHE.misses
        assert _image("ri", component="phase").status_code == 200
        assert MATRIX_CACHE.misses == misses

    def test_repeat_request_hits_the_view_cache(self):
        first = _image("rf", component="phase").json()
        hits = NODE_VIEW_CACHE.hits
        assert _image("rf", component="phase").json() == first
        assert NODE_VIEW_CACHE.hits == hits + 1

    def test_unknown_node(self):
        response = _image("nope")
        assert response.status_code == 422
        assert "Unknown node" in response.json()["detail"]

    def test_analysis_node_has_no_image(self):
        response = _image("pta", RDA)
        assert response.status_code == 422
        assert "analysis" in response.json()["detail"]

    def test_graph_error(self):
        response = _image("rf", [*CHAIN, {"id": "raw2", "block": "raw_data"}])
        assert response.status_code == 422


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

    def test_nothing_reads_an_analysis_node(self):
        nodes = [
            CHAIN[0],
            {"id": "pta", "block": "point_target_analysis_2d", "input": "raw"},
            {"id": "rf", "block": "range_fft", "input": "pta"},
        ]
        response = _run(nodes)
        assert response.status_code == 422
        assert "has no output" in response.json()["detail"]

    def test_rcmc_needs_azimuth_frequency(self):
        nodes = [CHAIN[0], {"id": "r", "block": "rcmc", "input": "raw"}]
        response = _run(nodes)
        assert response.status_code == 422
        assert "needs azimuth frequency" in response.json()["detail"]

    def test_too_many_nodes(self):
        nodes = [CHAIN[0]] + [
            {"id": f"n{i}", "block": "range_fft", "input": "raw"} for i in range(32)
        ]
        assert _run(nodes).status_code == 422

    def test_target_outside_the_footprint(self):
        far = {**SCENARIO, "targets": [{"along_track": 0.0, "cross_track": 20000.0}]}
        assert _run(CHAIN, far).status_code == 422

    def test_too_many_targets(self):
        # R-RAW-17: more than 16 targets -> 422
        many = {**SCENARIO, "targets": [{"along_track": 0.0, "cross_track": 0.0}] * 17}
        assert _run(CHAIN, many).status_code == 422

    def test_no_targets(self):
        assert _run(CHAIN, {**SCENARIO, "targets": []}).status_code == 422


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
            parameters -= {"data", "progress"} | set(meta.scenario)
            assert fields == parameters, meta.name

    def test_groups_lead_the_block_signature(self):
        for meta in list_blocks():
            if meta.category == "source" or not meta.scenario:
                continue
            params = list(inspect.signature(meta.function).parameters.values())[1:]
            lead = [p.name for p in params if p.kind is inspect.Parameter.POSITIONAL_OR_KEYWORD]
            assert lead == list(meta.scenario), meta.name
            rest = params[len(lead) :]
            assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in rest), meta.name

    def test_manual_flight_shortens_the_raw_matrix(self):
        scenario = {**SCENARIO, "flight_start": -1000.0, "flight_stop": 433.0}
        response = _run(CHAIN, scenario)
        assert response.status_code == 200
        data = response.json()
        assert _by_id(response)["raw"]["view"]["num_rows"] == 3440
        assert data["first_pulse"] == -2400
        assert data["targets"][0]["aperture_fraction"] == pytest.approx(0.7494, abs=1e-3)

    def test_raw_data_scenario_fields(self):
        parameters = set(inspect.signature(list_blocks()[0].function).parameters)
        assert list_blocks()[0].name == "raw_data"
        run_settings = {"sample_limit", "presum_input_limit", "output_rows"}
        assert parameters == set(RawDataParams.model_fields) | run_settings | {
            "presum",
            "noise",
            "noise_seed",
        }
        assert set(list_blocks()[0].scenario) == set(RawDataParams.model_fields) | run_settings


class TestPresum:
    FAST = {**SCENARIO, "prf": 2400.0}

    @pytest.mark.slow
    def test_presummed_chain_runs(self):
        nodes = _by_id(_run([{**CHAIN[0], "presum": 4}, *CHAIN[1:]], self.FAST))
        assert all(n["status"] == "done" for n in nodes.values())
        view = nodes["raw"]["view"]
        assert (view["num_rows"], view["num_cols"]) == (4590, 1231)
        assert view["azimuth_axis"]["step"] == pytest.approx(1 / 600)
        assert view["azimuth_axis"]["start"] == pytest.approx(-3551 / 600)

    def test_over_the_live_cap_switches_to_background_mode(self):
        response = _run(CHAIN, self.FAST)
        assert response.json()["mode"] == "background"
        assert response.json()["raw_samples"] == 18358 * 1231
        assert [n["status"] for n in response.json()["nodes"]] == ["pending"] * 4

    def test_over_the_background_cap_names_the_presum(self):
        wide = {
            **self.FAST,
            "targets": [
                {"along_track": -3000.0, "cross_track": 0.0, "amplitude": 1.0},
                {"along_track": 3000.0, "cross_track": 0.0, "amplitude": 1.0},
            ],
        }
        nodes = _by_id(_run(CHAIN, wide))
        assert nodes["raw"]["status"] == "error"
        assert "presum factor of the Raw data block to at least 2" in nodes["raw"]["error"]
        assert [nodes[i]["status"] for i in ("rf", "rc", "ri")] == ["blocked"] * 3

    @pytest.mark.parametrize("presum", [0, 17])
    def test_presum_out_of_range_is_rejected(self, presum):
        assert _run([{**CHAIN[0], "presum": presum}, *CHAIN[1:]]).status_code == 422


class TestNoise:
    def test_noise_is_refused_in_normalized(self):
        response = _run([NOISY])
        assert response.status_code == 422
        assert "radar_equation" in response.text
        jobs = client.post("/processing/jobs", json={"scenario": nest(SCENARIO), "nodes": [NOISY]})
        assert jobs.status_code == 422

    def test_noise_power(self):
        # N = k T_sys B = 1.380649e-23 * 578.6261 K * 100 MHz
        clean = {"id": "raw", "block": "raw_data"}
        assert _run([clean], RADAR).json()["noise_power"] == pytest.approx(7.988795e-13, rel=1e-6)
        assert _run([clean]).json()["noise_power"] is None

    @pytest.mark.slow
    def test_noise_raises_the_raw_peak(self):
        # sqrt(N) = 8.94e-7 sqrt(W) per sample (maximum about 3.5e-6) against an echo of 1.53e-7
        clean = _by_id(_run([{"id": "raw", "block": "raw_data"}], RADAR))["raw"]["view"]
        noisy = _by_id(_run([NOISY], RADAR))["raw"]["view"]
        assert noisy["peak_magnitude"] > 4 * clean["peak_magnitude"]

    @pytest.mark.slow
    def test_seed_changes_the_realization(self):
        def peak(seed):
            response = _run([{**NOISY, "noise_seed": seed}], RADAR)
            return _by_id(response)["raw"]["view"]["peak_magnitude"]

        assert peak(1) != peak(2)
        assert peak(1) == peak(1)

    @pytest.mark.parametrize(
        "node",
        [
            {**NOISY, "noise": "uniform"},
            {**NOISY, "noise_seed": -1},
            {**NOISY, "noise_seed": 2**32},
        ],
    )
    def test_bad_noise_params(self, node):
        assert _run([node], RADAR).status_code == 422
