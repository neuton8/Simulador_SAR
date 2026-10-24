from fastapi.testclient import TestClient

from sar_sim.main import app

client = TestClient(app)


def test_catalog_contents():
    data = client.get("/catalog").json()
    assert len(data["primitives"]) == 70
    assert {s["name"] for s in data["stages"]} == {
        "signal_design",
        "point_target_analysis",
        "phase_error_analysis",
        "scene_geometry",
    }


def test_chirp_has_equation_and_symbols():
    chirp = next(p for p in client.get("/catalog").json()["primitives"] if p["name"] == "chirp")
    assert "\\exp" in chirp["equation"]
    assert chirp["symbols"]["K"] == "chirp rate (Hz/s)"
    assert {p["name"] for p in chirp["params"]} == {"pulse_duration", "chirp_rate", "delay"}
