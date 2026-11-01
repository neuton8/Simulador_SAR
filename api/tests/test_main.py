import json

from fastapi.testclient import TestClient

from sar_sim.main import app
from sar_sim.openapi_export import main


def test_cors_preflight_allows_dev_origin():
    response = TestClient(app).options(
        "/stages/signal_design",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_openapi_export_writes_paths(tmp_path):
    out = tmp_path / "openapi.json"
    main([str(out)])
    paths = json.loads(out.read_text())["paths"]
    assert {
        "/catalog",
        "/stages/signal_design",
        "/stages/point_target_analysis",
        "/stages/phase_error_analysis",
    } <= set(paths)
