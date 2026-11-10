"""RawDataParams: the nested processing scenario and its flattening into stage keywords."""

import pytest
from pydantic import ValidationError

from bodies import nest
from sar_sim.core.blocks import list_blocks
from sar_sim.core.catalog import load_catalog
from sar_sim.core.scenario import Antenna, Chirp, Flight, Hardware, Platform, PointTarget
from sar_sim.schemas.raw_data import RawDataParams, scenario_groups, stage_fields
from sar_sim.stages.raw_data import raw_data_grid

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


def test_scenario_groups():
    params = RawDataParams.model_validate(BODY)
    groups = scenario_groups(params)
    assert list(groups) == list(RawDataParams.model_fields)
    assert isinstance(groups["platform"], Platform)
    assert isinstance(groups["antenna"], Antenna)
    assert isinstance(groups["chirp"], Chirp)
    assert groups["hardware"] == Hardware()
    assert groups["targets"] == (PointTarget(0.0, 0.0, 1.0, 5.0),)
    assert groups["flight"] is None


def test_scenario_groups_with_a_flight():
    body = {**BODY, "flight": {"start": -1000.0, "stop": 433.0}}
    assert scenario_groups(RawDataParams.model_validate(body))["flight"] == Flight(-1000.0, 433.0)


def test_stage_fields():
    params = RawDataParams.model_validate(BODY)
    fields = stage_fields(params)
    assert scenario_groups(params).items() <= fields.items()
    assert fields["altitude"] == 10e3
    assert fields["prf"] == 600.0
    assert fields["array"] is None
    for key in ("target_rcs", "flight_start", "flight_stop", "transmit_power"):
        assert key not in fields


def test_stage_fields_cover_every_block():
    load_catalog()
    fields = stage_fields(RawDataParams.model_validate(BODY))
    run_settings = {"sample_limit", "presum_input_limit", "output_rows"}
    for meta in list_blocks():
        assert set(meta.scenario) - run_settings <= set(fields), meta.name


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
    grid = raw_data_grid(**scenario_groups(RawDataParams.model_validate(BODY)))
    assert grid["num_pulses"] == 4591
    assert grid["num_samples"] == 1231
    assert grid["target_rcs"][0] == 5.0
