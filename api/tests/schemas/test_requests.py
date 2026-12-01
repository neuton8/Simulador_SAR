import inspect

import pytest
from pydantic import ValidationError

from bodies import nest
from routers.test_stages import AIRCRAFT, SMALL
from sar_sim.core.scenario import Chirp, Hardware
from sar_sim.schemas.antenna import AntennaDesignParams, AntennaPatternParams
from sar_sim.schemas.groups import flat_fields
from sar_sim.schemas.link_budget import LinkBudgetParams
from sar_sim.schemas.scene import SceneGeometryParams
from sar_sim.schemas.signal import PhaseErrorParams, PointTargetParams, SignalDesignParams
from sar_sim.stages.antenna_design import antenna_design
from sar_sim.stages.antenna_pattern import antenna_pattern
from sar_sim.stages.link_budget import link_budget
from sar_sim.stages.phase_error_analysis import phase_error_analysis
from sar_sim.stages.point_target_analysis import point_target_analysis
from sar_sim.stages.scene_geometry import scene_geometry
from sar_sim.stages.signal_design import signal_design

CHIRP_KEYS = ("pulse_duration", "chirp_rate", "sampling_rate")
ANTENNA = {k: AIRCRAFT[k] for k in ("carrier_frequency", "antenna_length", "antenna_height")}
PATTERN = nest({k: v for k, v in AIRCRAFT.items() if k not in CHIRP_KEYS})


@pytest.mark.parametrize(
    ("stage", "model", "body", "unused"),
    [
        (
            scene_geometry,
            SceneGeometryParams,
            nest(AIRCRAFT),
            {"trajectory"},
        ),  # R-SCN-54: router-side
        (antenna_pattern, AntennaPatternParams, PATTERN, {"prf"}),
        (antenna_design, AntennaDesignParams, nest(ANTENNA), set()),
        (link_budget, LinkBudgetParams, nest(AIRCRAFT), {"sampling_rate"}),
        (signal_design, SignalDesignParams, nest(SMALL), set()),
        (point_target_analysis, PointTargetParams, nest(SMALL), set()),
        (phase_error_analysis, PhaseErrorParams, nest(SMALL), set()),
    ],
)
def test_request_matches_stage(stage, model, body, unused):
    names = {p.name for p in stage.__stage__.params}
    flat = set(flat_fields(model.model_validate(body)))
    assert flat - names == unused
    assert names <= flat
    assert names <= set(inspect.signature(stage).parameters)


class TestSceneGeometryParams:
    def test_broadening_factor_limit(self):
        with pytest.raises(ValidationError):
            SceneGeometryParams.model_validate({**nest(AIRCRAFT), "broadening_factor": 6.0})

    def test_flat_body_rejected(self):
        with pytest.raises(ValidationError, match="platform"):
            SceneGeometryParams.model_validate(AIRCRAFT)


def test_antenna_pattern_requires_prf():
    body = nest({k: v for k, v in AIRCRAFT.items() if k not in (*CHIRP_KEYS, "prf")})
    with pytest.raises(ValidationError):
        AntennaPatternParams.model_validate(body)


def test_antenna_design_array_check():
    body = {"antenna": {**ANTENNA, "beam_pattern": "array"}}
    with pytest.raises(ValidationError, match="Set array exactly when beam_pattern is 'array'."):
        AntennaDesignParams.model_validate(body)


class TestLinkBudgetParams:
    def test_defaults(self):
        params = LinkBudgetParams.model_validate(nest(AIRCRAFT))
        assert params.hardware == Hardware()
        assert params.rcs == 1.0

    def test_rcs_must_be_positive(self):
        with pytest.raises(ValidationError):
            LinkBudgetParams.model_validate({**nest(AIRCRAFT), "rcs": 0})

    def test_sampling_rate_required(self):
        body = nest({k: v for k, v in AIRCRAFT.items() if k != "sampling_rate"})
        with pytest.raises(ValidationError):
            LinkBudgetParams.model_validate(body)


def test_pulse_samples_limit():
    body = nest({"pulse_duration": 1e-3, "chirp_rate": 1e9, "sampling_rate": 1e9})
    with pytest.raises(ValidationError, match="limit is 16384"):
        SignalDesignParams.model_validate(body)


def test_qpe_limit():
    with pytest.raises(ValidationError, match="limit is 2 pi"):
        PhaseErrorParams.model_validate(nest({**SMALL, "chirp_rate_error": 1e11}))


def test_point_target_chirp_group():
    assert isinstance(PointTargetParams.model_validate(nest(SMALL)).chirp, Chirp)
