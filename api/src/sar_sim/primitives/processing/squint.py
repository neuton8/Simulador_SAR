"""Squint correction: range walk and Doppler centroid removal, and the corrected geometry."""

import math

import numpy as np

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive, _check_squint

ROW_BLOCK = 256  # rows corrected per block, to bound memory

_SQUINT = Param("squint", unit="rad", symbol="\\theta_{r,c}")
_VELOCITY = Param("velocity", unit="m/s", symbol="V_r")
_WAVELENGTH = Param("wavelength", unit="m", symbol="\\lambda")
_SCENE_R0 = Param("scene_closest_range", unit="m", symbol="R_{0c}")


def _sine_instantaneous(
    doppler_frequency: np.ndarray, wavelength: float, velocity: float, squint: float
) -> np.ndarray:
    """sin(theta_eta) = sin(theta_rc) + lambda f / (2 V_r); raise ValueError unless |.| < 1."""
    sine = math.sin(squint) + wavelength * doppler_frequency / (2 * velocity)
    if np.any(np.abs(sine) >= 1):
        raise ValueError(
            "|sin(theta_rc) + lambda f_eta / (2 V_r)| must be < 1, "
            f"got {float(np.max(np.abs(sine))):.6g}."
        )
    return sine


@primitive(
    name="range_walk_correction",
    group="processing",
    equation=(
        r"S_w(f_\tau, \eta) = S(f_\tau, \eta)\exp\left\{-j\frac{4\pi (f_0 + f_\tau)}{c}"
        r"V_r\sin\theta_{r,c}\,(\eta - \eta_{ref})\right\}"
    ),
    symbols={
        "S_w": "range-compressed spectrum with the range walk and the Doppler centroid removed",
        "S": "range-compressed spectrum",
        "f_\\tau": "range frequency (Hz)",
        "\\eta": "slow (azimuth) time (s)",
        "f_0": "carrier frequency (Hz)",
        "c": "speed of light (m/s)",
        "V_r": "platform velocity (m/s)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\eta_{ref}": "reference time: the scene centre's beam-centre crossing (s)",
    },
    params=[
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
        _VELOCITY,
        _SQUINT,
        Param("reference_time", unit="s", symbol="\\eta_{ref}"),
    ],
)
def range_walk_correction(
    spectrum: np.ndarray,
    range_frequency: np.ndarray,
    slow_time: np.ndarray,
    carrier_frequency: float,
    velocity: float,
    squint: float,
    reference_time: float,
) -> np.ndarray:
    """Remove the linear range walk and the Doppler centroid of a range-compressed spectrum.

    Rows are slow time, columns are range frequency. The ``f_0`` part of the phase moves the
    Doppler centroid to 0 Hz, and the ``f_tau`` part delays each pulse by
    ``2 V_r sin(theta) (eta - eta_ref) / c``. Rows are processed in blocks of ``ROW_BLOCK``,
    with the phase in float64.

    Parameters
    ----------
    spectrum : array_like
        2D complex matrix, shape (rows, cols): slow time by range frequency.
    range_frequency : array_like of float
        Range frequency f_tau in Hz, shape (cols,), finite.
    slow_time : array_like of float
        Slow time eta in seconds, shape (rows,), finite.
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    squint : float
        Squint angle theta_rc at the beam centre in radians, ``abs(squint) < pi/2``.
    reference_time : float
        eta_ref in seconds, finite: the scene centre's beam-centre crossing.

    Returns
    -------
    numpy.ndarray
        Same shape as ``spectrum``, complex64. At squint 0 it equals the input.

    Raises
    ------
    ValueError
        If ``spectrum`` is not a non-empty 2D array, an axis has the wrong shape or is not
        finite, ``carrier_frequency`` or ``velocity`` is <= 0, ``abs(squint) >= pi/2`` or
        ``reference_time`` is not finite.
    """
    x = np.asarray(spectrum)
    f = np.asarray(range_frequency, dtype=float)
    eta = np.asarray(slow_time, dtype=float)
    if x.ndim != 2 or x.size == 0:
        raise ValueError(f"spectrum must be a non-empty 2D array, got shape {x.shape}.")
    if f.shape != (x.shape[1],):
        raise ValueError(f"range_frequency must have shape ({x.shape[1]},), got {f.shape}.")
    if eta.shape != (x.shape[0],):
        raise ValueError(f"slow_time must have shape ({x.shape[0]},), got {eta.shape}.")
    if not np.all(np.isfinite(f)):
        raise ValueError("range_frequency must be finite.")
    if not np.all(np.isfinite(eta)):
        raise ValueError("slow_time must be finite.")
    _check_positive("carrier_frequency", carrier_frequency)
    _check_positive("velocity", velocity)
    _check_squint(squint)
    if not math.isfinite(reference_time):
        raise ValueError(f"reference_time must be finite, got {reference_time}.")
    walk = 4 * np.pi * velocity * math.sin(squint) / SPEED_OF_LIGHT
    out = np.empty(x.shape, dtype=np.complex64)
    for a in range(0, x.shape[0], ROW_BLOCK):
        b = min(a + ROW_BLOCK, x.shape[0])
        phase = -walk * (carrier_frequency + f[None, :]) * (eta[a:b, None] - reference_time)
        out[a:b] = x[a:b] * np.exp(1j * phase)
    return out


@primitive(
    name="squint_corrected_closest_range",
    group="processing",
    equation=r"R_0 = \frac{R - R_{0c}\sin^{2}\theta_{r,c}/\cos\theta_{r,c}}{\cos\theta_{r,c}}",
    symbols={
        "R_0": "closest-approach range of the column's targets (m)",
        "R": "slant range of the range column (m)",
        "R_{0c}": "closest-approach range of the scene centre (m)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
    },
    params=[_SCENE_R0, _SQUINT],
)
def squint_corrected_closest_range(
    slant_range: np.ndarray | float, scene_closest_range: float, squint: float
) -> np.ndarray:
    """Closest-approach range of the targets a range column of squint-corrected data holds.

    The targets are at the scene centre's along-track position. It is the inverse of
    ``squint_corrected_position`` at x = 0.

    Parameters
    ----------
    slant_range : array_like of float
        Slant range R of the range columns in meters, finite and > 0.
    scene_closest_range : float
        Scene-centre closest-approach range R_0c in meters, > 0.
    squint : float
        Squint angle theta_rc in radians, ``abs(squint) < pi/2``.

    Returns
    -------
    numpy.ndarray
        R_0 in meters, shape of ``slant_range``, float64.

    Raises
    ------
    ValueError
        If ``slant_range`` is not finite and > 0, ``scene_closest_range <= 0`` or
        ``abs(squint) >= pi/2``.
    """
    r = np.asarray(slant_range, dtype=float)
    if not np.all(np.isfinite(r)) or np.any(r <= 0):
        raise ValueError("slant_range must be finite and > 0.")
    _check_positive("scene_closest_range", scene_closest_range)
    _check_squint(squint)
    cos = math.cos(squint)
    return (r - scene_closest_range * math.sin(squint) ** 2 / cos) / cos


@primitive(
    name="squint_corrected_position",
    group="processing",
    equation=(
        r"x_w = x - R_0\tan\theta_{r,c}, \quad "
        r"R_w = R_0\cos\theta_{r,c} + \frac{R_{0c}\sin^{2}\theta_{r,c}}{\cos\theta_{r,c}} "
        r"+ x\sin\theta_{r,c}"
    ),
    symbols={
        "x_w": "along-track position where the target focuses (m)",
        "R_w": "slant range where the target focuses (m)",
        "x": "along-track position of the target (m)",
        "R_0": "closest-approach range of the target (m)",
        "R_{0c}": "closest-approach range of the scene centre (m)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
    },
    params=[_SCENE_R0, _SQUINT],
)
def squint_corrected_position(
    along_track: float, closest_range: float, scene_closest_range: float, squint: float
) -> tuple[float, float]:
    """Where a point target focuses after the squint correction.

    It focuses at its beam-centre crossing, the minimum of
    ``R(eta) + V_r sin(theta) (eta - eta_ref)``.

    Parameters
    ----------
    along_track : float
        Target along-track position x in meters, finite.
    closest_range : float
        Target closest-approach range R_0 in meters, > 0.
    scene_closest_range : float
        Scene-centre closest-approach range R_0c in meters, > 0.
    squint : float
        Squint angle theta_rc in radians, ``abs(squint) < pi/2``.

    Returns
    -------
    tuple of float
        ``(x_w, R_w)`` in meters.

    Raises
    ------
    ValueError
        If ``along_track`` is not finite, ``closest_range <= 0``,
        ``scene_closest_range <= 0`` or ``abs(squint) >= pi/2``.
    """
    if not math.isfinite(along_track):
        raise ValueError(f"along_track must be finite, got {along_track}.")
    _check_positive("closest_range", closest_range)
    _check_positive("scene_closest_range", scene_closest_range)
    _check_squint(squint)
    sin, cos = math.sin(squint), math.cos(squint)
    x_w = along_track - closest_range * math.tan(squint)
    r_w = closest_range * cos + scene_closest_range * sin**2 / cos + along_track * sin
    return float(x_w), float(r_w)


@primitive(
    name="squint_corrected_range_migration",
    group="processing",
    equation=(
        r"\Delta R(f_\eta) = R_0\left[\frac{1 - \sin\theta_{r,c}\sin\theta_\eta}{\cos\theta_\eta}"
        r" - \cos\theta_{r,c}\right], \quad "
        r"\sin\theta_\eta = \sin\theta_{r,c} + \frac{\lambda f_\eta}{2V_r}"
    ),
    symbols={
        "\\Delta R": "range migration left after the squint correction (m)",
        "R_0": "closest-approach range (m)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\theta_\\eta": "instantaneous squint angle at the Doppler frequency (rad)",
        "f_\\eta": "azimuth (Doppler) frequency after the correction (Hz)",
        "\\lambda": "wavelength (m)",
        "V_r": "platform velocity (m/s)",
    },
    params=[_WAVELENGTH, _VELOCITY, _SQUINT],
)
def squint_corrected_range_migration(
    doppler_frequency: np.ndarray | float,
    closest_range: np.ndarray | float,
    wavelength: float,
    velocity: float,
    squint: float,
) -> np.ndarray:
    """Range migration left after the squint correction (exact), 0 at 0 Hz.

    It broadcasts like ``range_cell_migration``.

    Parameters
    ----------
    doppler_frequency : array_like of float
        Azimuth frequency f_eta in Hz, finite; broadcasts with ``closest_range``.
    closest_range : array_like of float
        Closest-approach range R_0 in meters, finite and > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    squint : float
        Squint angle theta_rc in radians, ``abs(squint) < pi/2``.

    Returns
    -------
    numpy.ndarray
        Delta R in meters, broadcast shape, float64.

    Raises
    ------
    ValueError
        If ``doppler_frequency`` is not finite, ``closest_range`` is not finite and > 0,
        ``wavelength`` or ``velocity`` is <= 0, ``abs(squint) >= pi/2`` or
        ``abs(sin(theta_rc) + lambda f_eta / (2 V_r)) >= 1``.
    """
    f = np.asarray(doppler_frequency, dtype=float)
    r0 = np.asarray(closest_range, dtype=float)
    if not np.all(np.isfinite(f)):
        raise ValueError("doppler_frequency must be finite.")
    if not np.all(np.isfinite(r0)) or np.any(r0 <= 0):
        raise ValueError("closest_range must be finite and > 0.")
    _check_positive("wavelength", wavelength)
    _check_positive("velocity", velocity)
    _check_squint(squint)
    sine = _sine_instantaneous(f, wavelength, velocity, squint)
    return r0 * ((1 - math.sin(squint) * sine) / np.sqrt(1 - sine**2) - math.cos(squint))


@primitive(
    name="squint_corrected_azimuth_matched_filter",
    group="processing",
    equation=(
        r"H_{az}(f_\eta, R_0) = W_a(f_\eta)\exp\left\{j\frac{4\pi R_0}{\lambda}"
        r"\left[\cos\theta_\eta - \cos\theta_{r,c} + \frac{\lambda f_\eta}{2V_r}"
        r"\tan\theta_{r,c}\right]\right\}"
    ),
    symbols={
        "H_{az}": "azimuth matched filter of squint-corrected data",
        "W_a": "azimuth window over the Doppler band",
        "f_\\eta": "azimuth (Doppler) frequency after the correction (Hz)",
        "R_0": "closest-approach range of the range bin (m)",
        "\\lambda": "wavelength (m)",
        "V_r": "platform velocity (m/s)",
        "\\theta_{r,c}": "squint angle at the beam centre (rad)",
        "\\theta_\\eta": "instantaneous squint (rad), sin θ_η = sin θ_rc + λ f_η / (2 V_r)",
    },
    params=[_WAVELENGTH, _VELOCITY, _SQUINT],
)
def squint_corrected_azimuth_matched_filter(
    doppler_frequency: np.ndarray,
    closest_range: np.ndarray,
    wavelength: float,
    velocity: float,
    squint: float,
    window: np.ndarray,
) -> np.ndarray:
    """Exact azimuth matched filter of squint-corrected data.

    It is the conjugate range-Doppler phase ``-4 pi R_0 cos(theta_eta) / lambda`` without its
    value and slope at 0 Hz, so each target focuses at its beam-centre crossing. The quadratic
    term is ``-pi f^2 / K_a``. The phase is computed in float64, ``ROW_BLOCK`` rows at a time,
    straight into the complex64 output.

    Parameters
    ----------
    doppler_frequency : array_like
        1D azimuth frequency axis f_eta in Hz, shape (Nf,), finite.
    closest_range : array_like
        1D closest-approach range R_0 of each range bin in meters, shape (Nr,), finite and > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    squint : float
        Squint angle theta_rc in radians, ``abs(squint) < pi/2``.
    window : array_like
        1D azimuth window over the Doppler band, shape (Nf,).

    Returns
    -------
    numpy.ndarray
        Shape (Nf, Nr), complex64.

    Raises
    ------
    ValueError
        If an input has the wrong shape, ``doppler_frequency`` is not finite,
        ``closest_range`` is not finite and > 0, ``wavelength`` or ``velocity`` is <= 0,
        ``abs(squint) >= pi/2`` or ``abs(sin(theta_rc) + lambda f_eta / (2 V_r)) >= 1``.
    """
    f = np.asarray(doppler_frequency, dtype=float)
    r0 = np.asarray(closest_range, dtype=float)
    w = np.asarray(window, dtype=float)
    if f.ndim != 1 or f.size == 0:
        raise ValueError(f"doppler_frequency must be a non-empty 1D array, got shape {f.shape}.")
    if not np.all(np.isfinite(f)):
        raise ValueError("doppler_frequency must be finite.")
    if r0.ndim != 1 or r0.size == 0:
        raise ValueError(f"closest_range must be a non-empty 1D array, got shape {r0.shape}.")
    if not np.all(np.isfinite(r0)) or np.any(r0 <= 0):
        raise ValueError("closest_range must be finite and > 0.")
    if w.shape != f.shape:
        raise ValueError(
            f"window must have the shape of doppler_frequency {f.shape}, got {w.shape}."
        )
    _check_positive("wavelength", wavelength)
    _check_positive("velocity", velocity)
    _check_squint(squint)
    sine = _sine_instantaneous(f, wavelength, velocity, squint)
    bracket = (
        np.sqrt(1 - sine**2) - math.cos(squint) + wavelength * f * math.tan(squint) / (2 * velocity)
    )
    h = np.empty((f.size, r0.size), dtype=np.complex64)
    for a in range(0, f.size, ROW_BLOCK):
        b = min(a + ROW_BLOCK, f.size)
        phase = 4 * np.pi * r0[None, :] * bracket[a:b, None] / wavelength
        h[a:b].real = w[a:b, None] * np.cos(phase)
        h[a:b].imag = w[a:b, None] * np.sin(phase)
    return h
