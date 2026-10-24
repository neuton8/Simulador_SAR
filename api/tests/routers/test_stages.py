import pytest
from fastapi.testclient import TestClient

from sar_sim.core.cache import RAW_VIEW_CACHE, STAGE_CACHE
from sar_sim.main import app

client = TestClient(app)

RADARSAT = {"pulse_duration": 42e-6, "chirp_rate": 0.41e12, "sampling_rate": 18.5e6}
AIRCRAFT = {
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
}
SMALL = {"pulse_duration": 10e-6, "chirp_rate": 2e12, "sampling_rate": 24e6}


@pytest.fixture(autouse=True)
def clear_cache():
    STAGE_CACHE.clear()
    RAW_VIEW_CACHE.clear()


class TestSignalDesign:
    def test_radarsat(self):
        response = client.post("/stages/signal_design", json=RADARSAT)
        assert response.status_code == 200
        data = response.json()
        assert (
            len(data["time"]) == len(data["chirp_real"]) == len(data["spectrum_magnitude"]) == 777
        )
        assert data["num_samples"] == 777
        assert data["bandwidth"] == pytest.approx(17.22e6)
        # The first bin lies outside the POSP band.
        assert data["posp_phase"][0] is None
        assert data["posp_phase"][388] is not None


class TestPointTargetAnalysis:
    def test_kaiser_quality(self):
        response = client.post("/stages/point_target_analysis", json={**SMALL, "window": "kaiser"})
        assert response.status_code == 200
        data = response.json()
        assert data["pslr"] == pytest.approx(-20.8, abs=0.3)
        assert data["irw_broadening"] == pytest.approx(1.18, abs=0.01)
        assert max(data["compressed_db"]) == pytest.approx(0.0)
        assert len(data["compressed_db"]) == 512
        assert len(data["chip_db"]) == 512
        assert data["main_lobe_factor"] == 2.8


class TestPhaseErrorAnalysis:
    def test_operating_point(self):
        body = {**SMALL, "window": "kaiser", "chirp_rate_error": 2e10}
        response = client.post("/stages/phase_error_analysis", json=body)
        assert response.status_code == 200
        data = response.json()
        assert data["qpe"] == pytest.approx(0.5 * 3.141592653589793, rel=1e-9)
        assert len(data["sweep_qpe"]) == 41
        assert max(data["ideal_chip_db"]) == pytest.approx(0.0)
        assert max(data["chip_db"]) == pytest.approx(-0.727, abs=0.05)
        assert data["chirp_rate_error"] == 2e10
        assert data["irw_broadening_percent"] == pytest.approx(8.46, abs=0.2)

    def test_qpe_limit(self):
        body = {**SMALL, "chirp_rate_error": 1e11}
        response = client.post("/stages/phase_error_analysis", json=body)
        assert response.status_code == 422
        assert "limit is 2 pi" in str(response.json())

    def test_unmeasurable_metric_is_null(self):
        body = {
            **SMALL,
            "sampling_rate": 80e6,
            "window": "hamming",
            "chip_size": 16,
            "chirp_rate_error": 2e10,
        }
        response = client.post("/stages/phase_error_analysis", json=body)
        assert response.status_code == 200
        assert response.json()["pslr"] is None


class TestErrors:
    def test_zero_chirp_rate(self):
        response = client.post("/stages/signal_design", json={**RADARSAT, "chirp_rate": 0})
        assert response.status_code == 422
        assert "chirp_rate" in response.json()["detail"]

    def test_pulse_too_long(self):
        body = {"pulse_duration": 1e-3, "chirp_rate": 1e9, "sampling_rate": 1e9}
        response = client.post("/stages/signal_design", json=body)
        assert response.status_code == 422
        assert "limit is 16384" in str(response.json())

    def test_unknown_window(self):
        response = client.post("/stages/signal_design", json={**RADARSAT, "window": "bogus"})
        assert response.status_code == 422


class TestCache:
    def test_second_request_hits(self):
        client.post("/stages/point_target_analysis", json=SMALL)
        client.post("/stages/point_target_analysis", json=SMALL)
        assert STAGE_CACHE.hits == 1
        assert STAGE_CACHE.misses == 1


class TestSceneGeometry:
    def test_aircraft(self):
        response = client.post("/stages/scene_geometry", json=AIRCRAFT)
        assert response.status_code == 200
        data = response.json()
        assert data["closest_range"] == pytest.approx(29957.4, rel=1e-4)
        assert data["max_samples"] == pytest.approx(198800, abs=1)
        assert data["swath_samples"] == pytest.approx(9426, abs=2)
        assert data["p2"] == [0.0, 0.0, 10e3]
        assert len(data["p1"]) == len(data["target"]) == 3
        assert len(data["footprint_x"]) == len(data["footprint_y"]) == 64

    def test_pulse_fills_the_period(self):
        response = client.post("/stages/scene_geometry", json={**AIRCRAFT, "prf": 1e5})
        assert response.status_code == 422
        assert "receive window" in response.json()["detail"]

    def test_far_edge_above_horizon(self):
        response = client.post(
            "/stages/scene_geometry",
            json={**AIRCRAFT, "look_angle": 1.5359},  # 88 deg
        )
        assert response.status_code == 422
        assert "horizon" in response.json()["detail"]

    def test_look_angle_out_of_schema_range(self):
        response = client.post("/stages/scene_geometry", json={**AIRCRAFT, "look_angle": 1.6})
        assert response.status_code == 422


PATTERN = {
    k: AIRCRAFT[k]
    for k in (
        "altitude",
        "look_angle",
        "squint",
        "velocity",
        "carrier_frequency",
        "antenna_length",
        "antenna_height",
    )
}
RAW = {**AIRCRAFT, "targets": [{"along_track": 0, "cross_track": 0, "amplitude": 1}]}
PNG = "data:image/png;base64,"


class TestAntennaPattern:
    def test_aircraft(self):
        response = client.post("/stages/antenna_pattern", json=PATTERN)
        assert response.status_code == 200
        data = response.json()
        assert len(data["pattern"]) == 101
        assert len(data["pattern"][0]) == 101
        assert len(data["ground_pattern"]) == len(data["ground_pattern"][0]) == 101
        assert len(data["azimuth_angles"]) == len(data["ground_x"]) == 101
        assert data["pattern"][50][50] == 1.0
        assert data["elevation_support"] == pytest.approx(0.1328867, rel=1e-5)

    def test_unknown_pattern(self):
        response = client.post("/stages/antenna_pattern", json={**PATTERN, "beam_pattern": "rect"})
        assert response.status_code == 422


class TestRawData:
    def test_overview(self):
        response = client.post("/stages/raw_data", json=RAW)
        assert response.status_code == 200
        data = response.json()
        assert data["num_pulses"] == 4591
        assert data["num_samples"] == 1231
        assert data["azimuth_stride"] == 5
        assert data["range_stride"] == 2
        # ceil(4591 / 5) = 919 and ceil(1231 / 2) = 616
        assert data["image_height"] == 919
        assert data["image_width"] == 616
        for key in ("magnitude_png", "phase_png", "real_png", "imag_png"):
            assert data[key].startswith(PNG)
        assert data["peak_magnitude"] == pytest.approx(1.0, rel=1e-3)
        assert len(data["targets"]) == 1
        assert data["targets"][0]["elevation_weight"] == pytest.approx(1.0, abs=1e-9)

    def test_zoom_window_is_full_resolution(self):
        view = {"azimuth_start": 2200, "azimuth_count": 200, "range_start": 0, "range_count": 300}
        response = client.post("/stages/raw_data", json={**RAW, "view": view})
        assert response.status_code == 200
        data = response.json()
        assert data["azimuth_stride"] == data["range_stride"] == 1
        assert (data["image_height"], data["image_width"]) == (200, 300)
        assert data["view"] == view

    def test_same_request_hits_the_view_cache(self):
        client.post("/stages/raw_data", json=RAW)
        client.post("/stages/raw_data", json=RAW)
        assert RAW_VIEW_CACHE.hits == 1

    def test_view_is_clamped(self):
        view = {
            "azimuth_start": 4500,
            "azimuth_count": 999,
            "range_start": 1200,
            "range_count": 999,
        }
        response = client.post("/stages/raw_data", json={**RAW, "view": view})
        assert response.status_code == 200
        assert response.json()["view"] == {
            "azimuth_start": 4500,
            "azimuth_count": 91,
            "range_start": 1200,
            "range_count": 31,
        }

    def test_targets_far_apart(self):
        # 16 s apart in azimuth: more than 2**24 samples in full, but only the displayed grid is
        # computed.
        far = [{"along_track": -2000, "cross_track": 0}, {"along_track": 2000, "cross_track": 0}]
        response = client.post("/stages/raw_data", json={**RAW, "targets": far})
        assert response.status_code == 200
        data = response.json()
        assert data["num_pulses"] > 13000
        assert data["image_height"] <= 1024
        assert data["azimuth_stride"] > 1
        for key in ("magnitude_png", "phase_png", "real_png", "imag_png"):
            assert data[key].startswith(PNG)

    def test_outside_the_footprint(self):
        body = {**RAW, "targets": [{"along_track": 0, "cross_track": 7000, "amplitude": 1}]}
        response = client.post("/stages/raw_data", json=body)
        assert response.status_code == 422
        assert "outside the footprint" in response.json()["detail"]

    def test_too_many_targets(self):
        body = {**RAW, "targets": [{"along_track": 0, "cross_track": 0}] * 17}
        assert client.post("/stages/raw_data", json=body).status_code == 422

    def test_no_targets(self):
        assert client.post("/stages/raw_data", json={**RAW, "targets": []}).status_code == 422
