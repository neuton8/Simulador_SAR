"""RawDataParams: the nested processing scenario and its flattening into stage keywords."""

import dataclasses

import pytest
from pydantic import ValidationError

from bodies import nest
from sar_sim.core.blocks import list_blocks
from sar_sim.core.catalog import load_catalog
from sar_sim.core.scenario import Antenna, Chirp, Flight, Hardware, Platform, PointTarget
from sar_sim.schemas.raw_data import RawDataParams, RawTargetOut, scenario_groups, simulated_targets
from sar_sim.stages.raw_data import TargetIllumination, raw_data_grid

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


def test_scenario_groups_cover_every_block():
    load_catalog()
    groups = scenario_groups(RawDataParams.model_validate(BODY))
    run_settings = {"sample_limit", "presum_input_limit", "output_rows"}
    for meta in list_blocks():
        assert set(meta.scenario) - run_settings <= set(groups), meta.name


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
    assert grid.num_pulses == 4591
    assert grid.num_samples == 1231
    assert grid.targets[0].rcs == 5.0


def test_api_target_fields_are_target_illumination_fields():
    # simulated_targets reads RawTargetOut by attribute name, so each API field must exist there
    names = {f.name for f in dataclasses.fields(TargetIllumination)}
    assert set(RawTargetOut.model_fields) <= names


def test_simulated_targets_read_the_grid():
    grid = raw_data_grid(**scenario_groups(RawDataParams.model_validate(BODY)))
    (out,) = simulated_targets(grid)
    t = grid.targets[0]
    assert out.rcs == 5.0
    assert out.cross_track == 0.0
    assert out.closest_range == t.closest_range
    assert out.aperture_fraction == 1.0
    assert out.received_power == t.received_power
    assert out.received_power is not None and out.received_power > 0


def test_simulated_targets_of_a_normalized_grid_have_no_budget():
    params = RawDataParams.model_validate({**BODY, "radiometry": "normalized"})
    (out,) = simulated_targets(raw_data_grid(**scenario_groups(params)))
    assert out.received_power is None
    assert out.snr_in is None
    assert out.image_snr is None
