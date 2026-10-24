from fastapi.testclient import TestClient

from sar_sim.main import app

client = TestClient(app)


def test_catalog_contents():
    data = client.get("/catalog").json()
    assert len(data["primitives"]) == 85
    assert {s["name"] for s in data["stages"]} == {
        "signal_design",
        "point_target_analysis",
        "phase_error_analysis",
        "scene_geometry",
        "antenna_pattern",
        "raw_data",
        "raw_data_grid",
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
    assert len(steps) == 10
    assert steps[3]["title"] == "Stop-and-go"
    assert steps[8]["equation"].strip()
    for step in steps:
        assert step["title"] and step["text"]
        assert set(step["primitives"]) <= set(stages["raw_data"]["primitives"])
    assert all(s["steps"] == [] for name, s in stages.items() if name != "raw_data")
