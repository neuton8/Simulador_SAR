import pytest
from pydantic import BaseModel

from bodies import nest
from routers.test_stages import AIRCRAFT, SMALL, TAYLOR
from sar_sim.core.scenario import Platform
from sar_sim.schemas.antenna import AntennaPatternParams
from sar_sim.schemas.groups import flat_fields
from sar_sim.schemas.scene import SceneGeometryParams
from sar_sim.schemas.signal import SignalDesignParams

CHIRP_KEYS = ("pulse_duration", "chirp_rate", "sampling_rate")


def _pattern_body():
    return nest({k: v for k, v in AIRCRAFT.items() if k not in CHIRP_KEYS})


def test_scene_geometry_flat():
    flat = flat_fields(SceneGeometryParams.model_validate(nest(AIRCRAFT)))
    assert flat == {
        **AIRCRAFT,
        "beam_pattern": "sinc2",
        "array": None,
        "broadening_factor": 1.0,
        "trajectory": None,  # R-API-04: the router drops it before the stage
    }


def test_array_becomes_dict():
    body = nest({**AIRCRAFT, "beam_pattern": "array", "array": TAYLOR})
    flat = flat_fields(SceneGeometryParams.model_validate(body))
    assert isinstance(flat["array"], dict)
    assert set(flat["array"]) == {"azimuth", "elevation"}
    assert flat["array"]["azimuth"]["num_elements"] == 64
    assert flat["array"]["azimuth"]["weights"] is None


def test_drop():
    params = AntennaPatternParams.model_validate(_pattern_body())
    assert "prf" in flat_fields(params)
    assert "prf" not in flat_fields(params, drop=("prf",))


def test_drop_unknown_name():
    params = AntennaPatternParams.model_validate(_pattern_body())
    with pytest.raises(ValueError, match="'bogus' is not a field of AntennaPatternParams."):
        flat_fields(params, drop=("bogus",))


def test_top_level_fields_kept():
    assert flat_fields(SignalDesignParams.model_validate(nest(SMALL)))["window"] == "kaiser"


def test_duplicate_name():
    class _Twice(BaseModel):
        platform: Platform
        prf: float

    params = _Twice(
        platform=Platform(altitude=1e4, look_angle=1.0, squint=0.0, velocity=250.0, prf=600.0),
        prf=1.0,
    )
    with pytest.raises(ValueError, match="'prf' appears twice in _Twice."):
        flat_fields(params)
