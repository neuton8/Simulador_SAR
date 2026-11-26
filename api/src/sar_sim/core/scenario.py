"""Parameter objects of the scenario: frozen dataclasses whose fields carry unit, symbol and bounds.

Pydantic validates them as fields of the request models (bounds from ``Quantity``, the cross-field
checks in ``__post_init__``); ``params_of`` turns their fields into the stages' catalog Params.
SI units, angles in rad.
"""

import math
from dataclasses import dataclass, replace
from typing import Annotated, Literal

import annotated_types as at

from sar_sim.core.quantity import Option, Quantity

MAX_ARRAY_ELEMENTS = 1024  # most elements per array plane
BeamPatternName = Literal["sinc2", "array"]  # the one list; BEAM_PATTERNS derives from it
ArrayTaper = Literal[
    "uniform", "taylor", "chebyshev", "kaiser", "hamming", "hann", "custom"
]  # the one list; ARRAY_TAPERS derives from it

DEFAULT_TRANSMIT_POWER = 1000.0  # W, peak
DEFAULT_SYSTEM_LOSS = 3.0  # dB
DEFAULT_ATMOSPHERIC_ATTENUATION = 1.3e-5  # dB/m one-way (0.013 dB/km, X-band clear air)
DEFAULT_NOISE_FIGURE = 3.0  # dB
DEFAULT_ANTENNA_TEMPERATURE = 290.0  # K


@dataclass(frozen=True)
class ArrayPlane:
    """One plane of a phased array: N elements spaced d (m), weighted by a taper."""

    num_elements: Annotated[int, Quantity("", "N", ge=1, le=MAX_ARRAY_ELEMENTS)]
    spacing: Annotated[float, Quantity("m", "d", gt=0, le=100)]
    taper: Annotated[
        ArrayTaper, Option("uniform, taylor, chebyshev, kaiser, hamming, hann or custom")
    ] = "uniform"
    kaiser_beta: Annotated[float, Quantity("", r"\beta", ge=0, le=20)] = 2.5
    taylor_nbar: Annotated[int, Quantity("", r"\bar{n}", ge=1, le=20)] = 4
    sidelobe_level: Annotated[float, Quantity("dB", r"\mathrm{SLL}", gt=0, le=120)] = (
        30.0  # Taylor, Chebyshev
    )
    weights: (
        Annotated[
            tuple[Annotated[float, Quantity("", "w", ge=0, le=1e3)], ...],
            at.MaxLen(MAX_ARRAY_ELEMENTS),
        ]
        | None
    ) = None  # custom only

    def __post_init__(self) -> None:
        """Weights exactly with the custom taper, one per element, at least one > 0 (ValueError)."""
        if (self.taper == "custom") != (self.weights is not None):
            raise ValueError("Set weights exactly when taper is 'custom'.")
        if self.weights is not None:
            if len(self.weights) != self.num_elements:
                raise ValueError(
                    f"weights must hold num_elements = {self.num_elements} values, "
                    f"got {len(self.weights)}."
                )
            if max(self.weights) <= 0:
                raise ValueError("At least one weight must be > 0.")


@dataclass(frozen=True)
class ArrayAntenna:
    """Separable planar phased array: its azimuth and elevation planes."""

    azimuth: ArrayPlane
    elevation: ArrayPlane


@dataclass(frozen=True)
class Antenna:
    """Carrier and antenna: an ideal aperture L_a x W_a, or a phased array of that size."""

    carrier_frequency: Annotated[float, Quantity("Hz", "f_0", gt=0, le=1e11)]
    antenna_length: Annotated[float, Quantity("m", "L_a", gt=0, le=100)]
    antenna_height: Annotated[float, Quantity("m", "W_a", gt=0, le=100)]
    beam_pattern: Annotated[BeamPatternName, Option("sinc2 (ideal aperture) or array")] = "sinc2"
    array: Annotated[
        ArrayAntenna | None,
        Option("phased-array planes (azimuth, elevation) when beam_pattern is 'array'"),
    ] = None

    def __post_init__(self) -> None:
        """Array exactly with beam_pattern 'array'; L_a and W_a equal num_elements * spacing."""
        if (self.beam_pattern == "array") != (self.array is not None):
            raise ValueError("Set array exactly when beam_pattern is 'array'.")
        if self.array is not None:
            for name, length, plane in (
                ("antenna_length / azimuth", self.antenna_length, self.array.azimuth),
                ("antenna_height / elevation", self.antenna_height, self.array.elevation),
            ):
                size = plane.num_elements * plane.spacing
                if not math.isclose(length, size, rel_tol=1e-9):
                    raise ValueError(
                        f"{name} must equal num_elements * spacing = {size} m, got {length} m."
                    )


@dataclass(frozen=True)
class Platform:
    """Platform, pointing and pulse rate: the Scene workspace."""

    altitude: Annotated[float, Quantity("m", "H", gt=0, le=1e6)]
    look_angle: Annotated[float, Quantity("rad", r"\theta_l", gt=0, lt=math.pi / 2)]
    squint: Annotated[float, Quantity("rad", r"\theta_{r,c}", ge=-math.pi / 4, le=math.pi / 4)]
    velocity: Annotated[float, Quantity("m/s", "V_r", gt=0, le=1e4)]
    prf: Annotated[float, Quantity("Hz", r"\mathrm{PRF}", gt=0, le=1e5)]


@dataclass(frozen=True)
class Chirp:
    """The transmitted chirp and its sampling: the Signal workspace."""

    pulse_duration: Annotated[float, Quantity("s", "T", gt=0, le=1e-3)]
    chirp_rate: Annotated[float, Quantity("Hz/s", "K")]
    sampling_rate: Annotated[float, Quantity("Hz", "f_s", gt=0, le=1e10)]


@dataclass(frozen=True)
class Hardware:
    """Transmitter, receiver and propagation of the link budget (losses and noise in dB)."""

    transmit_power: Annotated[float, Quantity("W", "P_t", "peak transmit power", gt=0, le=1e7)] = (
        DEFAULT_TRANSMIT_POWER
    )
    system_loss: Annotated[float, Quantity("dB", "L_s", "system loss", ge=0, le=60)] = (
        DEFAULT_SYSTEM_LOSS
    )
    atmospheric_attenuation: Annotated[
        float,
        Quantity("dB/m", r"\alpha", "one-way specific attenuation of the medium", ge=0, le=1e-2),
    ] = DEFAULT_ATMOSPHERIC_ATTENUATION
    noise_figure: Annotated[float, Quantity("dB", "F", "receiver noise figure", ge=0, le=30)] = (
        DEFAULT_NOISE_FIGURE
    )
    antenna_temperature: Annotated[
        float, Quantity("K", "T_{ant}", "antenna noise temperature", ge=0, le=1e4)
    ] = DEFAULT_ANTENNA_TEMPERATURE


DEFAULT_HARDWARE = Hardware()  # shared default of the raw data stages (frozen)


@dataclass(frozen=True)
class Flight:
    """Platform along-track interval recorded, x_a to x_b (m); a missing flight is Auto."""

    start: Annotated[
        float,
        Quantity(
            "m",
            "x_a",
            "platform x where recording starts (None = auto)",
            ge=-1e6,
            le=1e6,
            param="flight_start",
        ),
    ]
    stop: Annotated[
        float,
        Quantity(
            "m",
            "x_b",
            "platform x where recording stops (None = auto)",
            ge=-1e6,
            le=1e6,
            param="flight_stop",
        ),
    ]

    def __post_init__(self) -> None:
        """Raise ValueError("flight_stop must be > flight_start.") when stop <= start."""
        if self.stop <= self.start:
            raise ValueError("flight_stop must be > flight_start.")


TrajectoryKind = Literal["straight", "circular", "helical"]


@dataclass(frozen=True)
class Trajectory:
    """Platform path around the scene centre (0, G); curved tracks steer the beam at the centre."""

    kind: Annotated[
        TrajectoryKind, Option("straight, circular or helical", param="trajectory_kind")
    ] = "straight"
    radius: Annotated[float, Quantity("m", "r_c", "ground radius of the track", ge=10, le=1e6)] = (
        300.0
    )
    start_angle: Annotated[
        float, Quantity("rad", r"\varphi_0", "start angle", ge=-2 * math.pi, le=2 * math.pi)
    ] = 0.0
    arc_span: Annotated[
        float, Quantity("rad", r"\Delta\varphi", "arc span", gt=0, le=20 * math.pi)
    ] = 2 * math.pi
    pitch: Annotated[
        float | None, Quantity("m", "P", "climb per turn of the helix", gt=0, le=1e4)
    ] = None

    def __post_init__(self) -> None:
        """Raise ValueError when pitch is set unless kind is helical, or missing when it is."""
        if (self.kind == "helical") != (self.pitch is not None):
            raise ValueError("Set pitch exactly with kind 'helical'.")

    def is_curved(self) -> bool:
        """True for a circular or helical track, False for the straight one."""
        return self.kind != "straight"


def straight_equivalent(platform: Platform, trajectory: Trajectory) -> Platform:
    """Platform whose straight-track blocks see a curved track (R-FOC-56).

    Zero squint and the look angle of the track's mean height ``h_mid`` over the ground radius:
    ``atan(r_c / h_mid)``, where ``h_mid`` is the altitude plus half the helix climb.
    """
    climb = (
        0.0 if trajectory.pitch is None else trajectory.pitch * trajectory.arc_span / (2 * math.pi)
    )
    h_mid = platform.altitude + climb / 2
    return replace(platform, squint=0.0, look_angle=math.atan(trajectory.radius / h_mid))


@dataclass(frozen=True)
class PointTarget:
    """A point target as offsets (m) from the scene centre (0, G), its amplitude and its RCS."""

    along_track: Annotated[float, Quantity("m", r"\Delta x", ge=-1e5, le=1e5)]
    cross_track: Annotated[float, Quantity("m", r"\Delta y", ge=-1e5, le=1e5)]
    amplitude: Annotated[float, Quantity("", "A_0", gt=0, le=1e3)] = 1.0
    rcs: Annotated[
        float, Quantity("m^2", r"\sigma", "RCS of each target", gt=0, le=1e6, param="target_rcs")
    ] = 10.0
    height: Annotated[
        float, Quantity("m", "z", "height above the ground plane", ge=-1e4, le=1e4)
    ] = 0.0
