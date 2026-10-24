import pytest
from fastapi.testclient import TestClient

from sar_sim.core.cache import STAGE_CACHE
from sar_sim.main import app

client = TestClient(app)

RADARSAT = {"pulse_duration": 42e-6, "chirp_rate": 0.41e12, "sampling_rate": 18.5e6}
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
