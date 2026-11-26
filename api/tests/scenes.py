"""Scenario objects of the stage tests: the airborne X-band example (handout Table 2, aircraft)."""

import math
from dataclasses import replace

from sar_sim.core.scenario import (
    Antenna,
    ArrayAntenna,
    ArrayPlane,
    Chirp,
    Platform,
    PointTarget,
    Trajectory,
)

PLATFORM = Platform(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    prf=600.0,
)
ANTENNA = Antenna(carrier_frequency=9.4e9, antenna_length=1.0, antenna_height=0.24)
CHIRP = Chirp(pulse_duration=10e-6, chirp_rate=10e12, sampling_rate=120e6)
SCENE = {
    "platform": PLATFORM,
    "antenna": ANTENNA,
    "chirp": CHIRP,
}  # spread into the raw data stages
CENTRE = (PointTarget(0.0, 0.0),)  # amplitude 1, rcs 10 m^2
UNIFORM = ArrayAntenna(ArrayPlane(64, 1 / 64), ArrayPlane(15, 0.016))
TAYLOR = ArrayAntenna(
    ArrayPlane(64, 1 / 64, "taylor", taylor_nbar=4, sidelobe_level=30.0),
    ArrayPlane(15, 0.016, "taylor", taylor_nbar=4, sidelobe_level=30.0),
)
ARRAY_ANTENNA = replace(ANTENNA, beam_pattern="array", array=TAYLOR)  # Taylor array, same size
BROADSIDE = replace(PLATFORM, squint=0.0)  # zero squint

# "Circular drone" (CD) and "helical drone" (HD) of docs/changes/curved-trajectories/plan.md: a
# 9.6 GHz drone at 200 m flying 15 m/s on a circle of radius 300 m around the scene centre (HD:
# three turns climbing 20 m per turn). Spread into RawDataParams(**CD, targets=[...]).
_DRONE = {
    "platform": Platform(altitude=200.0, look_angle=1.0, squint=0.0, velocity=15.0, prf=400.0),
    "antenna": Antenna(carrier_frequency=9.6e9, antenna_length=0.1, antenna_height=0.1),
    "chirp": Chirp(pulse_duration=2e-6, chirp_rate=50e12, sampling_rate=120e6),
}
CD = {
    **_DRONE,
    "trajectory": Trajectory(kind="circular", radius=300.0, start_angle=0.0, arc_span=2 * math.pi),
}
HD = {
    **_DRONE,
    "trajectory": Trajectory(
        kind="helical", radius=300.0, start_angle=0.0, arc_span=6 * math.pi, pitch=20.0
    ),
}
