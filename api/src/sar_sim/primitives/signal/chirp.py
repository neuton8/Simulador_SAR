"""Linear FM (chirp) waveform."""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive


def _check_rate(chirp_rate: float) -> None:
    """Raise ValueError if ``chirp_rate`` is zero."""
    if chirp_rate == 0:
        raise ValueError(f"chirp_rate must be nonzero, got {chirp_rate}.")


@primitive(
    name="chirp",
    group="signal",
    equation=(
        r"s(t) = \mathrm{rect}\left(\frac{t - t_0}{T}\right)"
        r"\exp\left\{j\pi K (t - t_0)^{2}\right\}"
    ),
    symbols={
        "s": "complex baseband chirp",
        "t": "fast time (s)",
        "t_0": "target delay (s)",
        "T": "pulse duration (s)",
        "K": "chirp rate (Hz/s)",
        "\\mathrm{rect}": "1 on [-1/2, 1/2), 0 elsewhere",
    },
    params=[
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("delay", unit="s", symbol="t_0"),
    ],
)
def chirp(
    t: np.ndarray, pulse_duration: float, chirp_rate: float, delay: float = 0.0
) -> np.ndarray:
    """Baseband linear FM pulse with unit amplitude.

    Parameters
    ----------
    t : array_like
        Fast-time axis in seconds.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero (positive = up chirp).
    delay : float, default 0.0
        Pulse delay t_0 in seconds, finite.

    Returns
    -------
    numpy.ndarray
        Same shape as ``t``, complex128. Zero outside ``[t_0 - T/2, t_0 + T/2)``.

    Raises
    ------
    ValueError
        If ``pulse_duration <= 0``, ``chirp_rate == 0`` or ``delay`` is not finite.
    """
    t = np.asarray(t, dtype=float)
    if pulse_duration <= 0:
        raise ValueError(f"pulse_duration must be > 0, got {pulse_duration}.")
    _check_rate(chirp_rate)
    if not math.isfinite(delay):
        raise ValueError(f"delay must be finite, got {delay}.")
    tau = t - delay
    inside = (tau >= -pulse_duration / 2) & (tau < pulse_duration / 2)
    return np.where(inside, np.exp(1j * np.pi * chirp_rate * tau**2), 0.0 + 0.0j)


@primitive(
    name="chirp_phase",
    group="signal",
    equation=r"\varphi(t) = \pi K t^{2}",
    symbols={"\\varphi": "phase (rad)", "t": "fast time (s)", "K": "chirp rate (Hz/s)"},
    params=[Param("chirp_rate", unit="Hz/s", symbol="K")],
)
def chirp_phase(t: np.ndarray, chirp_rate: float) -> np.ndarray:
    """Quadratic phase of a linear FM pulse (no support mask).

    Parameters
    ----------
    t : array_like
        Fast-time axis in seconds.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.

    Returns
    -------
    numpy.ndarray
        Same shape as ``t``, float64, in radians.

    Raises
    ------
    ValueError
        If ``chirp_rate == 0``.
    """
    t = np.asarray(t, dtype=float)
    _check_rate(chirp_rate)
    return np.pi * chirp_rate * t**2


@primitive(
    name="instantaneous_frequency",
    group="signal",
    equation=r"f_i(t) = \frac{1}{2\pi}\frac{d\varphi}{dt} = K t",
    symbols={
        "f_i": "instantaneous frequency (Hz)",
        "\\varphi": "phase (rad)",
        "t": "fast time (s)",
        "K": "chirp rate (Hz/s)",
    },
    params=[Param("chirp_rate", unit="Hz/s", symbol="K")],
)
def instantaneous_frequency(t: np.ndarray, chirp_rate: float) -> np.ndarray:
    """Instantaneous frequency of a linear FM pulse.

    Parameters
    ----------
    t : array_like
        Fast-time axis in seconds.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.

    Returns
    -------
    numpy.ndarray
        Same shape as ``t``, float64, in Hz.

    Raises
    ------
    ValueError
        If ``chirp_rate == 0``.
    """
    t = np.asarray(t, dtype=float)
    _check_rate(chirp_rate)
    return chirp_rate * t
