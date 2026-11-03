from fastapi.testclient import TestClient

from sar_sim.main import app

client = TestClient(app)


def _evaluate(name, arguments):
    return client.post(f"/primitives/{name}/evaluate", json={"arguments": arguments})


def test_bandwidth():
    response = _evaluate("bandwidth", {"pulse_duration": 1e-5, "chirp_rate": 1e13})
    assert response.status_code == 200
    value = response.json()["values"][0]
    assert value["kind"] == "number"
    assert abs(value["value"] - 1e8) < 1e-3
    assert value["text"] == "100000000"


def test_tuple_result():
    response = _evaluate("beam_edge_angles", {"look_angle": 0.5, "elevation_beamwidth": 0.1})
    assert response.status_code == 200
    assert len(response.json()["values"]) == 2


def test_array_result():
    response = _evaluate("time_axis", {"num_samples": 20, "sampling_rate": 1e6})
    assert response.status_code == 200
    value = response.json()["values"][0]
    assert value["kind"] == "array"
    assert value["shape"] == [20]
    assert len(value["head"]) == 5
    assert len(value["tail"]) == 5


def test_bool_argument():
    response = _evaluate("padded_length", {"num_samples": 1000, "zero_padding": True})
    assert response.status_code == 200
    assert response.json()["values"][0]["value"] == 2000.0


def test_unknown_primitive():
    assert _evaluate("nope", {}).status_code == 404


def test_array_primitive_is_422():
    response = _evaluate("chirp", {})
    assert response.status_code == 422
    assert "needs array inputs" in response.json()["detail"]


def test_int_limit_is_422():
    response = _evaluate("time_axis", {"num_samples": 2_000_000, "sampling_rate": 1e6})
    assert response.status_code == 422
    assert "limit" in response.json()["detail"]


def test_primitive_error_is_422():
    response = _evaluate("bandwidth", {"pulse_duration": -1, "chirp_rate": 1e13})
    assert response.status_code == 422
