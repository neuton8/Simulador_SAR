"""Parameter objects of the scenario, validated through Pydantic as the request models do."""

import dataclasses
import math

import pytest
from pydantic import TypeAdapter, ValidationError

from sar_sim.core.scenario import (
    DEFAULT_ANTENNA_TEMPERATURE,
    DEFAULT_ATMOSPHERIC_ATTENUATION,
    DEFAULT_NOISE_FIGURE,
    DEFAULT_SYSTEM_LOSS,
    DEFAULT_TRANSMIT_POWER,
    MAX_ARRAY_ELEMENTS,
    Antenna,
    ArrayPlane,
    Chirp,
    Flight,
    Hardware,
    Platform,
    PointTarget,
    Trajectory,
)

PLATFORM = {
    "altitude": 10e3,
    "look_angle": 1.230457,
    "squint": 0.01745329,
    "velocity": 250.0,
    "prf": 600.0,
}
CHIRP = {"pulse_duration": 10e-6, "chirp_rate": 10e12, "sampling_rate": 120e6}
ANTENNA = {"carrier_frequency": 9.4e9, "antenna_length": 1.0, "antenna_height": 0.24}
TAYLOR_PLANE = {"taper": "taylor", "taylor_nbar": 4, "sidelobe_level": 30.0}
TAYLOR = {
    "azimuth": {"num_elements": 64, "spacing": 1 / 64, **TAYLOR_PLANE},
    "elevation": {"num_elements": 15, "spacing": 0.016, **TAYLOR_PLANE},
}
PLANE = {"num_elements": 4, "spacing": 0.25}


def _validate(cls, data):
    return TypeAdapter(cls).validate_python(data)


class TestPlatform:
    def test_default_scene(self):
        assert _validate(Platform, PLATFORM).prf == 600.0

    @pytest.mark.parametrize(
        "change",
        [{"look_angle": math.pi / 2}, {"altitude": 0.0}, {"squint": 0.8}, {"velocity": math.inf}],
    )
    def test_rejected(self, change):
        with pytest.raises(ValidationError):
            _validate(Platform, {**PLATFORM, **change})

    def test_squint_limit_is_inclusive(self):
        assert _validate(Platform, {**PLATFORM, "squint": math.pi / 4}).squint == math.pi / 4


class TestChirp:
    def test_negative_chirp_rate(self):
        assert _validate(Chirp, {**CHIRP, "chirp_rate": -1e12}).chirp_rate == -1e12

    @pytest.mark.parametrize("change", [{"chirp_rate": math.nan}, {"pulse_duration": 2e-3}])
    def test_rejected(self, change):
        with pytest.raises(ValidationError):
            _validate(Chirp, {**CHIRP, **change})


class TestAntenna:
    def test_ideal_aperture(self):
        antenna = _validate(Antenna, ANTENNA)
        assert antenna.beam_pattern == "sinc2"
        assert antenna.array is None

    def test_array_beam_pattern_needs_an_array(self):
        with pytest.raises(
            ValidationError, match="Set array exactly when beam_pattern is 'array'."
        ):
            _validate(Antenna, {**ANTENNA, "beam_pattern": "array"})

    def test_array_needs_the_array_beam_pattern(self):
        with pytest.raises(ValidationError, match="Set array exactly"):
            _validate(Antenna, {**ANTENNA, "array": TAYLOR})

    def test_array_must_fill_the_aperture(self):
        array = {**TAYLOR, "azimuth": {**TAYLOR["azimuth"], "spacing": 0.02}}
        body = {**ANTENNA, "beam_pattern": "array", "array": array}
        with pytest.raises(
            ValidationError, match="antenna_length / azimuth must equal num_elements \\* spacing"
        ):
            _validate(Antenna, body)

    def test_taylor_array(self):
        body = {**ANTENNA, "beam_pattern": "array", "array": TAYLOR}
        antenna = _validate(Antenna, body)
        assert antenna.array.azimuth.num_elements == 64

    def test_direct_construction_checks_too(self):
        with pytest.raises(ValueError, match="Set array exactly"):
            Antenna(9.4e9, 1.0, 0.24, beam_pattern="array")


class TestArrayPlane:
    @pytest.mark.parametrize(
        "change, message",
        [
            ({"taper": "custom"}, "Set weights exactly"),
            ({"weights": [1.0, 1.0, 1.0, 1.0]}, "Set weights exactly"),
            ({"taper": "custom", "weights": [1.0, 1.0, 1.0]}, "got 3."),
            ({"taper": "custom", "weights": [0.0, 0.0, 0.0, 0.0]}, "At least one weight"),
        ],
    )
    def test_weights_checks(self, change, message):
        with pytest.raises(ValidationError, match=message):
            _validate(ArrayPlane, {**PLANE, **change})

    def test_too_many_elements(self):
        with pytest.raises(ValidationError):
            _validate(ArrayPlane, {**PLANE, "num_elements": MAX_ARRAY_ELEMENTS + 1})

    @pytest.mark.parametrize("weight", [-1.0, 1e4])
    def test_weight_bounds(self, weight):
        body = {**PLANE, "taper": "custom", "weights": [1.0, 1.0, 1.0, weight]}
        with pytest.raises(ValidationError):
            _validate(ArrayPlane, body)

    def test_custom_weights_are_a_tuple(self):
        plane = _validate(ArrayPlane, {**PLANE, "taper": "custom", "weights": [1, 2, 2, 1]})
        assert plane.weights == (1.0, 2.0, 2.0, 1.0)


class TestHardware:
    def test_defaults(self):
        hardware = Hardware()
        assert hardware.transmit_power == DEFAULT_TRANSMIT_POWER
        assert hardware.system_loss == DEFAULT_SYSTEM_LOSS
        assert hardware.atmospheric_attenuation == DEFAULT_ATMOSPHERIC_ATTENUATION
        assert hardware.noise_figure == DEFAULT_NOISE_FIGURE
        assert hardware.antenna_temperature == DEFAULT_ANTENNA_TEMPERATURE

    def test_negative_loss_is_rejected(self):
        with pytest.raises(ValidationError):
            _validate(Hardware, {"system_loss": -1})


class TestFlight:
    def test_stop_after_start(self):
        with pytest.raises(ValidationError, match="flight_stop must be > flight_start."):
            _validate(Flight, {"start": 100, "stop": 100})

    def test_valid(self):
        flight = _validate(Flight, {"start": -1000, "stop": 433})
        assert (flight.start, flight.stop) == (-1000, 433)

    def test_out_of_range(self):
        with pytest.raises(ValidationError):
            _validate(Flight, {"start": 2e6, "stop": 3e6})


class TestPointTarget:
    def test_defaults(self):
        target = _validate(PointTarget, {"along_track": 0, "cross_track": 0})
        assert target.amplitude == 1.0
        assert target.rcs == 10.0

    def test_zero_amplitude(self):
        with pytest.raises(ValidationError):
            _validate(PointTarget, {"along_track": 0, "cross_track": 0, "amplitude": 0})


class TestTrajectory:
    """R-RAW-60: a helix needs its pitch, a circle takes none."""

    def test_helical_without_pitch(self):
        with pytest.raises(ValueError):
            Trajectory(kind="helical", pitch=None)

    def test_circular_with_pitch(self):
        with pytest.raises(ValueError):
            Trajectory(kind="circular", pitch=20.0)

    def test_helical_with_pitch(self):
        trajectory = Trajectory(kind="helical", pitch=20.0)
        assert (trajectory.kind, trajectory.pitch) == ("helical", 20.0)

    def test_default_is_straight(self):
        assert Trajectory().kind == "straight"


def test_groups_are_frozen():
    platform = _validate(Platform, PLATFORM)
    with pytest.raises(dataclasses.FrozenInstanceError):
        platform.altitude = 1.0
