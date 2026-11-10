"""Request and response models of the antenna pattern stage."""

from pydantic import BaseModel

from sar_sim.core.scenario import Antenna, Platform


class AntennaPatternParams(BaseModel, frozen=True):
    """Parameters of the ``antenna_pattern`` stage: platform and antenna (SI, rad); PRF unused."""

    platform: Platform
    antenna: Antenna


class AntennaDesignParams(BaseModel, frozen=True):
    """Parameters of the ``antenna_design`` stage: the antenna group (SI)."""

    antenna: Antenna


class AntennaPatternOut(BaseModel):
    """Two-way beam pattern versus angle and on the ground. Angles in rad, lengths in m."""

    azimuth_angles: list[float]
    elevation_angles: list[float]
    ground_x: list[float]
    ground_y: list[float]
    pattern: list[list[float]]
    ground_pattern: list[list[float]]
    azimuth_beamwidth: float
    elevation_beamwidth: float
    azimuth_support: float
    elevation_support: float


class AntennaPlaneOut(BaseModel):
    """One antenna plane: what the stages use, taper and cuts. Angles in rad, lengths in m."""

    length: float
    equivalent_length: float
    beamwidth: float
    support: float
    spacing: float | None  # array only
    spacing_wavelengths: float | None
    positions: list[float] | None
    weights: list[float] | None  # maximum 1
    taper_efficiency: float  # 1 for sinc2
    grating_lobes: list[float]  # rad, empty when none
    pslr: float | None  # dB, on the full one-way pattern
    islr: float | None
    angles: list[float]  # +/-90 deg
    pattern_db: list[float]  # 20 log10 p, floored at -100 dB
    main_angles: list[float]  # +/-min(3 theta_s, 90 deg), 401 points
    main_pattern_db: list[float]


class AntennaDesignOut(BaseModel):
    """Antenna design report; directivity in dBi (aperture formula, information only)."""

    wavelength: float
    directivity: float
    azimuth: AntennaPlaneOut
    elevation: AntennaPlaneOut
