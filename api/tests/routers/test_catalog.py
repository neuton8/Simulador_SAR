from fastapi.testclient import TestClient

from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_SQUINT_BLOCKS, RDA_TIME_BLOCKS

client = TestClient(app)


def test_catalog_contents():
    data = client.get("/catalog").json()
    assert len(data["primitives"]) == 166
    assert {s["name"] for s in data["stages"]} == {
        "signal_design",
        "point_target_analysis",
        "phase_error_analysis",
        "scene_geometry",
        "antenna_pattern",
        "antenna_design",
        "link_budget",
        "raw_data",
        "raw_data_grid",
        "raw_data_source",
        "real_data_source",
        "range_fft",
        "range_ifft",
        "azimuth_fft",
        "azimuth_ifft",
        "range_compression",
        "range_correlation",
        "squint_correction",
        "rcmc",
        "azimuth_compression",
        "azimuth_correlation",
        "backprojection",
        "point_target_analysis_2d",
    }


def test_chirp_has_equation_and_symbols():
    chirp = next(p for p in client.get("/catalog").json()["primitives"] if p["name"] == "chirp")
    assert "\\exp" in chirp["equation"]
    assert chirp["symbols"]["K"] == "chirp rate (Hz/s)"
    assert {p["name"] for p in chirp["params"]} == {"pulse_duration", "chirp_rate", "delay"}


def test_raw_data_steps():
    data = client.get("/catalog").json()
    stages = {s["name"]: s for s in data["stages"]}
    steps = stages["raw_data"]["steps"]
    assert len(steps) == 12
    assert steps[3]["title"] == "Stop-and-go"
    assert steps[8]["equation"].strip()
    assert steps[9]["title"] == "Amplitude: unitless or radar equation"
    assert steps[9]["equation"].strip()
    assert steps[11]["title"] == "Receiver noise (optional)"
    assert steps[11]["equation"].strip()
    assert set(steps[11]["primitives"]) == {
        "complex_gaussian_noise",
        "ideal_receiver_filter",
        "system_noise_temperature",
        "thermal_noise_power",
    }
    for step in steps:
        assert step["title"] and step["text"]
        assert set(step["primitives"]) <= set(stages["raw_data"]["primitives"])
    with_steps = {
        "link_budget",
        "raw_data",
        "raw_data_source",
        "range_fft",
        "range_ifft",
        "azimuth_fft",
        "azimuth_ifft",
        "squint_correction",
        "rcmc",
        "azimuth_compression",
        "range_correlation",
        "azimuth_correlation",
        "backprojection",
        "point_target_analysis_2d",
    }
    assert all(
        s["steps"] == []
        for name, s in stages.items()
        if name not in with_steps | {"range_compression"}
    )
    assert all(stages[name]["steps"] for name in with_steps | {"range_compression"})


def test_blocks():
    data = client.get("/catalog").json()
    blocks = {b["name"]: b for b in data["blocks"]}
    assert set(blocks) == {
        "raw_data",
        "real_data",
        "range_fft",
        "range_ifft",
        "azimuth_fft",
        "azimuth_ifft",
        "range_compression",
        "range_correlation",
        "squint_correction",
        "rcmc",
        "azimuth_compression",
        "azimuth_correlation",
        "backprojection",
        "point_target_analysis_2d",
    }
    assert blocks["rcmc"]["accepts"] == {"range": "time", "azimuth": "frequency"}
    assert {name for name, b in blocks.items() if b["sink"]} == {"point_target_analysis_2d"}
    rc = blocks["range_compression"]
    assert rc["category"] == "range"
    assert rc["accepts"] == {"range": "frequency", "azimuth": None}
    assert rc["produces"] == {"range": None, "azimuth": None}
    assert rc["stage"] == "range_compression"
    assert blocks["raw_data"]["accepts"] is None
    assert blocks["raw_data"]["stage"] == "raw_data_source"
    stage_names = {s["name"] for s in data["stages"]}
    assert all(b["stage"] in stage_names for b in blocks.values())


def test_pipelines():
    data = client.get("/catalog").json()
    assert [p["name"] for p in data["pipelines"]] == [
        "backprojection",
        "rda",
        "rda_squint",
        "rda_time",
    ]
    rda = data["pipelines"][1]
    assert rda["blocks"] == [
        "range_fft",
        "range_compression",
        "range_ifft",
        "azimuth_fft",
        "rcmc",
        "azimuth_compression",
        "azimuth_ifft",
    ]
    assert rda["accepts"] == rda["produces"] == {"range": "time", "azimuth": "time"}
    assert set(rda["blocks"]) <= {b["name"] for b in data["blocks"]}
    assert data["pipelines"][0]["blocks"] == ["range_correlation", "backprojection"]
    assert data["pipelines"][2]["blocks"] == list(RDA_SQUINT_BLOCKS)
    assert data["pipelines"][3]["blocks"] == list(RDA_TIME_BLOCKS)


def test_raw_data_source_steps():
    stages = {s["name"]: s for s in client.get("/catalog").json()["stages"]}
    steps = stages["raw_data_source"]["steps"]
    assert len(steps) == 13
    assert [s["title"] for s in steps[:12]] == [s["title"] for s in stages["raw_data"]["steps"]]
    assert steps[12]["title"] == "Presum (optional)"
    assert steps[12]["equation"].strip()
    assert set(steps[12]["primitives"]) <= set(stages["raw_data_source"]["primitives"])


def _primitive(name):
    return next(p for p in client.get("/catalog").json()["primitives"] if p["name"] == name)


def test_primitive_reference():
    assert _primitive("point_target_echo")["reference"] == "Handout eq. (5.41), (7.1)"
    assert _primitive("chirp")["reference"] == ""


def test_steps_have_reference():
    for stage in client.get("/catalog").json()["stages"]:
        for step in stage["steps"]:
            assert isinstance(step["reference"], str)


def test_model_in_catalog():
    model = client.get("/catalog").json()["model"]
    assert len(model["lanes"]) == 10
    assert len(model["branches"]) == 13
    assert len(model["notes"]) == 37
    assert len(model["nodes"]) == 200
    assert len(model["edges"]) == 566
    assert len(model["chapters"]) == 22
    nodes = {n["id"]: n for n in model["nodes"]}
    chirp = nodes["chirp"]
    assert chirp["kind"] == "primitive"
    assert chirp["lane"] == "signal"
    assert chirp["review"]["status"] == "ok"
    assert chirp["review"]["date"] == "2026-11-02"
    prf = nodes["input.prf"]
    assert prf["kind"] == "input"
    assert prf["param"] == "prf"
    assert prf["group"] == "Scene"
    assert prf["primitive"] is None
    amplitude = nodes["step.amplitude"]
    assert amplitude["step"] == "Amplitude: unitless or radar equation"
    assert amplitude["branch"] == {"branch": "radiometry", "option": "radar_equation"}
    assert model["unused"] == ["inverse_fourier_transform", "separable_islr_2d", "track_doppler"]
    assert model["unplaced"] == [
        "hyperbolic_azimuth_replica",
        "look_angle_from_range",
        "near_range_sample_index",
        "parabolic_azimuth_replica",
        "pulse_centre_near_range",
        "replica_correlation",
        "replica_lags",
        "squint_from_doppler_centroid",
    ]
    assert model["chapters"][0]["id"] == "waveform"
    assert model["chapters"][-1]["id"] == "point_target_analysis_2d"
    transform = nodes["fourier_transform_axis.range"]
    assert transform["primitive"] == "fourier_transform_axis"
    assert transform["stage"] == "range_fft"
    squint = next(b for b in model["branches"] if b["id"] == "squint")
    assert squint["stage"] == "squint_correction"
    assert squint["param"] == ""
    edges = {(e["source"], e["target"]): e for e in model["edges"]}
    sum_edge = edges[("step.sum_targets", "fourier_transform_axis.range")]
    assert sum_edge["branches"] == [
        {"branch": "presum", "option": "off"},
        {"branch": "noise", "option": "off"},
    ]
    assert edges[("chirp", "point_target_echo")]["branches"] == []


def test_primitive_code_and_arguments():
    chirp = _primitive("chirp")
    assert chirp["module"] == "sar_sim.primitives.signal.chirp"
    assert chirp["source"].startswith("api/src/sar_sim/primitives/signal/chirp.py:")
    arguments = {a["name"]: a for a in chirp["arguments"]}
    assert list(arguments) == ["t", "pulse_duration", "chirp_rate", "delay"]
    assert [a["kind"] for a in arguments.values()] == ["array", "float", "float", "float"]
    assert arguments["delay"]["default"] == 0.0
    assert arguments["pulse_duration"]["symbol"] == "T"
    assert arguments["pulse_duration"]["unit"] == "s"
    assert arguments["pulse_duration"]["from_scenario"] is True
    assert arguments["t"]["unit"] is None
    assert arguments["t"]["from_scenario"] is False
    received = {a["name"]: a for a in _primitive("received_power")["arguments"]}
    assert received["system_loss"]["from_scenario"] is False


def test_stage_code():
    stages = {s["name"]: s for s in client.get("/catalog").json()["stages"]}
    assert stages["raw_data"]["source"].startswith("api/src/sar_sim/stages/raw_data.py:")
    assert stages["raw_data"]["module"] == "sar_sim.stages.raw_data"
