"""Antenna design stage: the measured beam of an ideal aperture or a phased array, with its cuts."""

import math
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np

from sar_sim.core.quantity import params_of
from sar_sim.core.registry import stage
from sar_sim.core.scenario import Antenna
from sar_sim.primitives.echo.antenna import (
    PlaneBeam,
    antenna_planes,
    full_plane_pattern,
    sinc_pattern,
    sinc_support_angle,
)
from sar_sim.primitives.echo.array import (
    aperture_directivity,
    array_factor,
    array_main_lobe,
    array_pattern,
    chebyshev_weights,
    element_factor,
    element_positions,
    grating_lobe_angles,
    pattern_sidelobe_ratios,
    taper_efficiency,
)
from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.primitives.geometry.beam import beamwidth, equivalent_length


@dataclass(frozen=True)
class AntennaPlane:
    """Metrics and cuts of one antenna plane; the patterns are one-way amplitudes."""

    length: float  # aperture length (m)
    equivalent_length: float  # (m)
    beamwidth: float  # one-way half-power width (rad)
    support: float  # first-null angle theta_s (rad)
    spacing: float | None  # element spacing (m), array only
    spacing_wavelengths: float | None  # spacing / lambda, array only
    positions: np.ndarray | None  # element positions (m), array only
    weights: np.ndarray | None  # element weights, maximum 1, array only
    taper_efficiency: float  # 1 for sinc2
    grating_lobes: np.ndarray  # (rad), empty when none
    pslr: float | None  # on the full one-way pattern (dB), None without a sidelobe
    islr: float | None  # (dB)
    angles: np.ndarray  # +/-90 deg (rad)
    pattern: np.ndarray  # amplitude on angles
    main_angles: np.ndarray  # +/-min(3 theta_s, 90 deg), 401 points (rad)
    main_pattern: np.ndarray  # amplitude on main_angles


@dataclass(frozen=True)
class AntennaDesign:
    """The measured beam of both antenna planes and the aperture directivity."""

    wavelength: float  # lambda (m)
    directivity: float  # aperture formula, information only (dBi)
    azimuth: AntennaPlane
    elevation: AntennaPlane


@stage(
    name="antenna_design",
    title="Antenna design",
    params=params_of(Antenna),
    primitives=[
        wavelength,
        beamwidth,
        sinc_support_angle,
        sinc_pattern,
        element_positions,
        chebyshev_weights,
        array_factor,
        element_factor,
        array_pattern,
        array_main_lobe,
        equivalent_length,
        pattern_sidelobe_ratios,
        taper_efficiency,
        aperture_directivity,
        grating_lobe_angles,
    ],
)
def antenna_design(
    carrier_frequency: float,
    antenna_length: float,
    antenna_height: float,
    beam_pattern: str = "sinc2",
    array: Mapping[str, Any] | None = None,
) -> AntennaDesign:
    """Measure the antenna beam in both planes and report its cuts and metrics.

    Parameters
    ----------
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.
    antenna_length : float
        Azimuth antenna length L_a in meters, > 0.
    antenna_height : float
        Elevation antenna dimension W_a in meters, > 0.
    beam_pattern : str, default "sinc2"
        ``"sinc2"`` (ideal aperture) or ``"array"`` (phased array).
    array : mapping, optional
        ``{"azimuth": plane, "elevation": plane}`` of the phased array, required when
        ``beam_pattern`` is ``"array"`` (each plane as in ``plane_beam``).

    Returns
    -------
    AntennaDesign
        The wavelength, the aperture directivity (dBi, information only) and one
        ``AntennaPlane`` per plane with its metrics and its +/-90 deg and main-lobe cuts.

    Raises
    ------
    ValueError
        If an argument is invalid, ``beam_pattern`` is unknown, ``array`` does not match it or
        the pattern has no measurable main lobe.
    """
    lam = wavelength(carrier_frequency)
    az, el = antenna_planes(beam_pattern, lam, antenna_length, antenna_height, array)
    a, e = _plane_report(az), _plane_report(el)
    return AntennaDesign(
        wavelength=lam,
        directivity=aperture_directivity(
            antenna_length, antenna_height, lam, a.taper_efficiency * e.taper_efficiency
        ),
        azimuth=a,
        elevation=e,
    )


def _plane_report(beam: PlaneBeam) -> AntennaPlane:
    """Metrics and cuts of one plane; the pattern arrays are amplitudes (the router makes dB)."""
    display = min(8193, max(1025, 2 * math.ceil(4 * math.pi / beam.support) + 1))
    angles = np.linspace(-math.pi / 2, math.pi / 2, display)
    edge = min(3 * beam.support, math.pi / 2)
    main_angles = np.linspace(-edge, edge, 401)
    fine = np.linspace(
        0.0, math.pi / 2, min(8193, max(4097, math.ceil(16 * math.pi / beam.support) + 1))
    )
    if beam.support < fine[-1]:
        pslr, islr = pattern_sidelobe_ratios(fine, full_plane_pattern(beam, fine), beam.support)
    else:  # the first null is beyond the visible space: no sidelobe
        pslr = islr = None
    if beam.pattern == "array":
        spacing = beam.spacing
        spacing_wavelengths = beam.spacing / beam.wavelength
        positions = np.array(beam.positions)
        weights = np.array(beam.weights)
        efficiency = taper_efficiency(weights)
        grating_lobes = grating_lobe_angles(beam.spacing, beam.wavelength)
    else:
        spacing = spacing_wavelengths = positions = weights = None
        efficiency = 1.0
        grating_lobes = np.array([])
    return AntennaPlane(
        length=beam.length,
        equivalent_length=beam.equivalent_length,
        beamwidth=beam.beamwidth,
        support=beam.support,
        spacing=spacing,
        spacing_wavelengths=spacing_wavelengths,
        positions=positions,
        weights=weights,
        taper_efficiency=efficiency,
        grating_lobes=grating_lobes,
        pslr=pslr,
        islr=islr,
        angles=angles,
        pattern=full_plane_pattern(beam, angles),
        main_angles=main_angles,
        main_pattern=full_plane_pattern(beam, main_angles),
    )
