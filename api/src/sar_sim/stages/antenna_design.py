"""Antenna design stage: the measured beam of an ideal aperture or a phased array, with its cuts."""

import math
from collections.abc import Mapping
from typing import Any

import numpy as np

from sar_sim.core.registry import Param, stage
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


@stage(
    name="antenna_design",
    title="Antenna design",
    params=[
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
        Param("antenna_length", unit="m", symbol="L_a"),
        Param("antenna_height", unit="m", symbol="W_a"),
        Param("beam_pattern", unit="", description="sinc2 (ideal aperture) or array"),
        Param(
            "array",
            unit="",
            description="phased-array planes (azimuth, elevation) when beam_pattern is 'array'",
        ),
    ],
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
) -> dict[str, Any]:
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
    dict
        ``wavelength`` (m), ``directivity`` (dBi, aperture formula, information only) and the
        reports ``azimuth`` and ``elevation``. Each report holds ``length``,
        ``equivalent_length`` (m), ``beamwidth``, ``support`` (rad), ``spacing`` (m),
        ``spacing_wavelengths``, ``positions`` (m), ``weights`` (maximum 1; None for sinc2),
        ``taper_efficiency`` (1 for sinc2), ``grating_lobes`` (rad), ``pslr`` and ``islr`` (dB,
        on the full one-way pattern), ``angles`` (+/-90 deg) with ``pattern`` (amplitude) and
        ``main_angles`` (+/-3 theta_s, 401 points) with ``main_pattern``.

    Raises
    ------
    ValueError
        If an argument is invalid, ``beam_pattern`` is unknown, ``array`` does not match it or
        the pattern has no measurable main lobe.
    """
    lam = wavelength(carrier_frequency)
    az, el = antenna_planes(beam_pattern, lam, antenna_length, antenna_height, array)
    a, e = _plane_report(az), _plane_report(el)
    return {
        "wavelength": lam,
        "directivity": aperture_directivity(
            antenna_length, antenna_height, lam, a["taper_efficiency"] * e["taper_efficiency"]
        ),
        "azimuth": a,
        "elevation": e,
    }


def _plane_report(beam: PlaneBeam) -> dict[str, Any]:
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
    report: dict[str, Any] = {
        "length": beam.length,
        "equivalent_length": beam.equivalent_length,
        "beamwidth": beam.beamwidth,
        "support": beam.support,
        "spacing": None,
        "spacing_wavelengths": None,
        "positions": None,
        "weights": None,
        "taper_efficiency": 1.0,
        "grating_lobes": np.array([]),
        "pslr": pslr,
        "islr": islr,
        "angles": angles,
        "pattern": full_plane_pattern(beam, angles),
        "main_angles": main_angles,
        "main_pattern": full_plane_pattern(beam, main_angles),
    }
    if beam.pattern == "array":
        weights = np.array(beam.weights)
        report.update(
            spacing=beam.spacing,
            spacing_wavelengths=beam.spacing / beam.wavelength,
            positions=np.array(beam.positions),
            weights=weights,
            taper_efficiency=taper_efficiency(weights),
            grating_lobes=grating_lobe_angles(beam.spacing, beam.wavelength),
        )
    return report
