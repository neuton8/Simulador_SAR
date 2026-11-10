"""RawDataParams: the nested processing scenario and its flattening into stage keywords."""

import pytest
from pydantic import ValidationError

from bodies import nest
from sar_sim.core.scenario import Chirp, Hardware, Platform
from sar_sim.schemas.raw_data import RawDataParams, stage_fields
from sar_sim.stages.raw_data import RAW_DATA_FIELDS, raw_data_grid

SCENARIO = {
    "altitude": 10e3,
    "look_angle": 1.230457,
    "squint": 0.01745329,
    "velocity": 250.0,
    "carrier_frequency": 9.4e9,
    "antenna_length": 1.0,
    "antenna_height": 0.24,
    "prf": 600.0,
    "pulse_duration": 10e-6,
    "chirp_rate": 10e12,
    "sampling_rate": 120e6,
    "beam_pattern": "sinc2",
    "radiometry": "radar_equation",
    "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0, "rcs": 5.0}],
}
BODY = nest(SCENARIO)


def test_groups():
    params = RawDataParams.model_validate(BODY)
    assert isinstance(params.platform, Platform)
    assert params.platform.prf == 600.0
    assert isinstance(params.chirp, Chirp)
    assert params.chirp.sampling_rate == 120e6
    assert params.hardware == Hardware()
    assert params.flight is None


def test_stage_fields():
    fields = stage_fields(RawDataParams.model_validate(BODY))
    assert set(fields) == set(RAW_DATA_FIELDS)
    assert fields["targets"] == [(0.0, 0.0, 1.0)]
    assert fields["target_rcs"] == [5.0]
    assert fields["flight_start"] is None
    assert fields["flight_stop"] is None
    assert fields["array"] is None
    assert fields["transmit_power"] == 1000.0


def test_stage_fields_with_a_flight():
    body = {**BODY, "flight": {"start": -1000.0, "stop": 433.0}}
    fields = stage_fields(RawDataParams.model_validate(body))
    assert fields["flight_start"] == -1000.0
    assert fields["flight_stop"] == 433.0


@pytest.mark.parametrize(
    "body",
    [
        {**BODY, "flight": {"start": 0.0}},
        {**BODY, "targets": BODY["targets"] * 17},
        {**BODY, "targets": []},
        SCENARIO,
    ],
    ids=["one flight bound", "17 targets", "no targets", "flat body"],
)
def test_rejected(body):
    with pytest.raises(ValidationError):
        RawDataParams.model_validate(body)


def test_grid_of_the_default_body():
    grid = raw_data_grid(**stage_fields(RawDataParams.model_validate(BODY)))
    assert grid["num_pulses"] == 4591
    assert grid["num_samples"] == 1231
