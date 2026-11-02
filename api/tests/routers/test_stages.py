import pytest
from fastapi.testclient import TestClient

from sar_sim.core.cache import STAGE_CACHE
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
LAM = 299_792_458.0 / 9.4e9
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
SMALL = {"pulse_duration": 10e-6, "chirp_rate": 2e12, "sampling_rate": 24e6}


@pytest.fixture(autouse=True)
def clear_cache():
    STAGE_CACHE.clear()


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

    def test_taylor_array_widens_the_beam(self):
        ideal = client.post("/stages/scene_geometry", json=AIRCRAFT).json()
        response = client.post(
            "/stages/scene_geometry", json={**AIRCRAFT, "beam_pattern": "array", "array": TAYLOR}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["azimuth_beamwidth"] > ideal["azimuth_beamwidth"]
        assert data["azimuth_beamwidth"] == pytest.approx(0.035868, rel=1e-3)
        assert data["azimuth_resolution"] < 0.5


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


ANT = {k: AIRCRAFT[k] for k in ("carrier_frequency", "antenna_length", "antenna_height")}


class TestAntennaDesign:
    def test_sinc2(self):
        response = client.post("/stages/antenna_design", json=ANT)
        assert response.status_code == 200
        data = response.json()
        az = data["azimuth"]
        assert az["beamwidth"] == pytest.approx(0.886 * LAM, rel=1e-12)
        assert az["weights"] is None and az["spacing"] is None
        assert az["grating_lobes"] == []
        assert az["taper_efficiency"] == 1
        assert az["pslr"] == pytest.approx(-13.26, abs=0.05)
        assert len(az["angles"]) == len(az["pattern_db"])
        assert len(az["main_angles"]) == len(az["main_pattern_db"]) == 401
        assert max(az["pattern_db"]) == 0.0
        assert min(az["pattern_db"]) >= -100.0
        assert data["directivity"] > 30

    def test_taylor_array(self):
        body = {**ANT, "beam_pattern": "array", "array": TAYLOR}
        response = client.post("/stages/antenna_design", json=body)
        assert response.status_code == 200
        az = response.json()["azimuth"]
        assert len(az["weights"]) == len(az["positions"]) == 64
        assert az["beamwidth"] == pytest.approx(0.035868, rel=1e-3)
        assert az["pslr"] == pytest.approx(-30.3, abs=0.2)

    def _custom_azimuth(self, weights):
        plane = {**TAYLOR["azimuth"], "taper": "custom", "weights": weights}
        body = {**ANT, "beam_pattern": "array", "array": {**TAYLOR, "azimuth": plane}}
        return client.post("/stages/antenna_design", json=body).json()["azimuth"]

    def test_copied_weights_reproduce_the_taper(self):
        body = {**ANT, "beam_pattern": "array", "array": TAYLOR}
        taylor = client.post("/stages/antenna_design", json=body).json()["azimuth"]
        az = self._custom_azimuth([round(w, 4) for w in taylor["weights"]])  # the web Copy format
        assert az["beamwidth"] == pytest.approx(taylor["beamwidth"], rel=1e-4)
        assert az["pslr"] == pytest.approx(taylor["pslr"], abs=0.01)
        assert az["islr"] == pytest.approx(taylor["islr"], abs=0.01)
        assert az["taper_efficiency"] == pytest.approx(taylor["taper_efficiency"], abs=1e-4)

    def test_weight_scale_does_not_change_the_pattern(self):
        weights = [0.2, 0.5, 0.8, 1.0, 1.0, 0.8, 0.5, 0.2] * 8
        full = self._custom_azimuth(weights)
        half = self._custom_azimuth([w / 2 for w in weights])
        assert max(half["weights"]) == 1.0
        assert half["beamwidth"] == full["beamwidth"]
        assert half["pattern_db"] == pytest.approx(full["pattern_db"], abs=1e-9)

    @pytest.mark.parametrize(
        "body",
        [
            {**ANT, "array": TAYLOR},
            {**ANT, "beam_pattern": "array"},
            {**ANT, "antenna_length": 0.9, "beam_pattern": "array", "array": TAYLOR},
            {
                **ANT,
                "beam_pattern": "array",
                "array": {
                    **TAYLOR,
                    "azimuth": {**TAYLOR["azimuth"], "taper": "custom", "weights": [1, 1, 1]},
                },
            },
            {
                **ANT,
                "antenna_length": 1025 / 64,
                "beam_pattern": "array",
                "array": {
                    **TAYLOR,
                    "azimuth": {**TAYLOR["azimuth"], "num_elements": 1025},
                },
            },
            {
                **ANT,
                "beam_pattern": "array",
                "array": {**TAYLOR, "azimuth": {**TAYLOR["azimuth"], "taper": "rect"}},
            },
            {
                **ANT,
                "beam_pattern": "array",
                "array": {
                    **TAYLOR,
                    "azimuth": {
                        "num_elements": 64,
                        "spacing": 1 / 64,
                        "taper": "custom",
                        "weights": [0.0] * 64,
                    },
                },
            },
        ],
        ids=[
            "array_without_mode",
            "mode_without_array",
            "length_mismatch",
            "custom_wrong_length",
            "too_many_elements",
            "unknown_taper",
            "all_zero_weights",
        ],
    )
    def test_invalid_design_is_rejected(self, body):
        assert client.post("/stages/antenna_design", json=body).status_code == 422

    def test_cached(self):
        client.post("/stages/antenna_design", json=ANT)
        client.post("/stages/antenna_design", json=ANT)
        assert STAGE_CACHE.hits == 1


LINK_BUDGET = {k: v for k, v in AIRCRAFT.items() if k != "sampling_rate"}


class TestLinkBudget:
    def test_aircraft(self):
        response = client.post("/stages/link_budget", json=LINK_BUDGET)
        assert response.status_code == 200
        data = response.json()
        assert data["snr_in"] == pytest.approx(-25.33, abs=1e-2)
        assert data["image_snr"] == pytest.approx(37.75, abs=1e-2)
        assert data["azimuth_samples"] == 2033
        assert data["gain"] == pytest.approx(34.72, abs=1e-2)
        assert set(data["latex"]) == {"received_power", "noise_power", "snr_in", "image_snr"}
        assert all(data["latex"].values())

    def test_hardware_changes_the_budget(self):
        body = {**LINK_BUDGET, "transmit_power": 10000.0, "rcs": 10.0}
        data = client.post("/stages/link_budget", json=body).json()
        assert data["snr_in"] == pytest.approx(-25.33 + 20.0, abs=1e-2)

    @pytest.mark.parametrize(
        "change",
        [
            {"transmit_power": 0.0},
            {"rcs": 0.0},
            {"system_loss": -1.0},
            {"noise_figure": 31.0},
            {"atmospheric_attenuation": 1.0},
            {"rcs": 1e7},
        ],
    )
    def test_invalid_is_rejected(self, change):
        response = client.post("/stages/link_budget", json={**LINK_BUDGET, **change})
        assert response.status_code == 422

    def test_domain_error_is_422(self):
        body = {**LINK_BUDGET, "chirp_rate": 0.0}
        assert client.post("/stages/link_budget", json=body).status_code == 422

    def test_cached(self):
        client.post("/stages/link_budget", json=LINK_BUDGET)
        client.post("/stages/link_budget", json=LINK_BUDGET)
        assert STAGE_CACHE.hits == 1


RAW = {
    **AIRCRAFT,
    "beam_pattern": "sinc2",
    "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
}


class TestRawDataGrid:
    def test_radar_targets(self):
        body = {**RAW, "radiometry": "radar_equation"}
        body["targets"] = [{**RAW["targets"][0], "rcs": 10.0}]
        target = client.post("/stages/raw_data_grid", json=body).json()["targets"][0]
        assert target["rcs"] == 10.0
        assert target["snr_in"] == pytest.approx(-15.33, abs=1e-2)
        assert target["image_snr"] == pytest.approx(47.75, abs=1e-2)
        assert target["received_power"] == pytest.approx(2.3423e-14, rel=1e-3)

    def test_normalized_targets_have_no_budget(self):
        target = client.post("/stages/raw_data_grid", json=RAW).json()["targets"][0]
        assert target["rcs"] == 10.0
        assert target["snr_in"] is None
        assert target["received_power"] is None
        assert target["image_snr"] is None

    def test_auto(self):
        response = client.post("/stages/raw_data_grid", json=RAW)
        assert response.status_code == 200
        data = response.json()
        assert data["num_pulses"] == 4591
        assert data["num_samples"] == 1231
        assert data["sample_limit"] == 16777216
        assert data["auto_flight_start"] == pytest.approx(-1479.48, abs=0.5)
        assert data["targets"][0]["aperture_fraction"] == 1.0
        assert data["targets"][0]["illumination_end"] == pytest.approx(432.6, abs=0.5)

    def test_partial_flight(self):
        body = {**RAW, "flight_start": -1000.0, "flight_stop": 433.0}
        data = client.post("/stages/raw_data_grid", json=body).json()
        assert data["num_pulses"] == 3440
        assert data["flight_start"] == -1000.0
        assert data["targets"][0]["aperture_fraction"] == pytest.approx(0.7494, abs=1e-3)

    def test_flight_without_a_lit_pulse(self):
        body = {**RAW, "flight_start": 1000.0, "flight_stop": 2000.0}
        response = client.post("/stages/raw_data_grid", json=body)
        assert response.status_code == 422
        assert "not illuminated during the flight" in response.json()["detail"]

    def test_one_flight_bound(self):
        response = client.post("/stages/raw_data_grid", json={**RAW, "flight_start": 0.0})
        assert response.status_code == 422
        assert "Set both" in response.text

    def test_flight_order(self):
        body = {**RAW, "flight_start": 100.0, "flight_stop": 100.0}
        assert client.post("/stages/raw_data_grid", json=body).status_code == 422

    def test_target_outside_the_footprint(self):
        body = {**RAW, "targets": [{"along_track": 0.0, "cross_track": 7000.0, "amplitude": 1.0}]}
        assert client.post("/stages/raw_data_grid", json=body).status_code == 422
