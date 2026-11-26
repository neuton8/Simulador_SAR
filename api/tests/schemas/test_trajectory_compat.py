"""A straight scenario keeps its JSON dump, hence its cache key (R-API-29, R-API-05).

The literal below is the dump of the default scene taken before the trajectory and the target
height existed; the new fields are left out of the dump while they hold their defaults.
"""

import json
from dataclasses import replace

from sar_sim.core.scenario import PointTarget
from sar_sim.schemas.raw_data import RawDataParams
from scenes import ANTENNA, CENTRE, CHIRP, PLATFORM

STRAIGHT_JSON = (
    '{"platform":{"altitude":10000.0,"look_angle":1.2304571226560024,'
    '"squint":0.017453292519943295,"velocity":250.0,"prf":600.0},'
    '"antenna":{"carrier_frequency":9400000000.0,"antenna_length":1.0,"antenna_height":0.24,'
    '"beam_pattern":"sinc2","array":null},'
    '"chirp":{"pulse_duration":0.00001,"chirp_rate":10000000000000.0,'
    '"sampling_rate":120000000.0},'
    '"hardware":{"transmit_power":1000.0,"system_loss":3.0,"atmospheric_attenuation":0.000013,'
    '"noise_figure":3.0,"antenna_temperature":290.0},'
    '"radiometry":"normalized",'
    '"targets":[{"along_track":0.0,"cross_track":0.0,"amplitude":1.0,"rcs":10.0}],'
    '"flight":null}'
)


def _params(**extra) -> RawDataParams:
    scene = {"platform": PLATFORM, "antenna": ANTENNA, "chirp": CHIRP, "targets": list(CENTRE)}
    return RawDataParams(**{**scene, **extra})


def test_straight_scenario_key_unchanged():
    assert _params().model_dump_json() == STRAIGHT_JSON


def test_null_and_straight_trajectory_dump_the_same():
    assert _params(trajectory=None).model_dump_json() == STRAIGHT_JSON
    assert _params(trajectory={"kind": "straight"}).model_dump_json() == STRAIGHT_JSON


def test_zero_height_is_not_dumped():
    flat = _params(targets=[replace(CENTRE[0], height=0.0)]).model_dump_json()
    raised = _params(targets=[PointTarget(0.0, 0.0, height=5.0)]).model_dump_json()
    assert "height" not in json.loads(flat)["targets"][0]
    assert '"height":5.0' in raised


def test_curved_trajectory_is_dumped():
    dump = _params(trajectory={"kind": "circular", "radius": 300.0}).model_dump_json()
    assert "trajectory" in json.loads(dump)
