"""Pulse and range-sample grids of the raw data matrix."""

import math

import numpy as np

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive

_PULSE = Param("pulse_duration", unit="s", symbol="T")
_FS = Param("sampling_rate", unit="Hz", symbol="f_s")


@primitive(
    name="pulse_window",
    group="echo",
    equation=(
        r"n_0 = \lfloor \eta'_a\,\mathrm{PRF} \rfloor, \quad "
        r"N_a = \lceil \eta'_b\,\mathrm{PRF} \rceil - n_0 + 1"
    ),
    symbols={
        "n_0": "index of the first pulse",
        "N_a": "number of pulses (azimuth lines)",
        "\\eta'_a": "start of the illumination (s)",
        "\\eta'_b": "end of the illumination (s)",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
    },
    params=[
        Param("start_time", unit="s", symbol="\\eta'_a"),
        Param("end_time", unit="s", symbol="\\eta'_b"),
        Param("prf", unit="Hz", symbol="\\mathrm{PRF}"),
    ],
)
def pulse_window(start_time: float, end_time: float, prf: float) -> tuple[int, int]:
    """Pulses (at ``n / PRF``) that cover the illumination interval.

    Parameters
    ----------
    start_time : float
        Start of the interval eta'_a in seconds, finite.
    end_time : float
        End of the interval eta'_b in seconds, finite, >= ``start_time``.
    prf : float
        Pulse repetition frequency in Hz, > 0.

    Returns
    -------
    tuple of int
        ``(first_pulse, num_pulses)``: the index n_0 of the first pulse and N_a.

    Raises
    ------
    ValueError
        If a time is not finite, ``end_time < start_time`` or ``prf <= 0``.
    """
    if not math.isfinite(start_time):
        raise ValueError(f"start_time must be finite, got {start_time}.")
    if not math.isfinite(end_time):
        raise ValueError(f"end_time must be finite, got {end_time}.")
    if end_time < start_time:
        raise ValueError(f"end_time must be >= start_time, got {end_time} < {start_time}.")
    _check_positive("prf", prf)
    first = math.floor(start_time * prf)
    last = math.ceil(end_time * prf)
    return first, last - first + 1


@primitive(
    name="flight_pulse_window",
    group="echo",
    equation=(
        r"n_0 = \left\lceil \frac{x_a\,\mathrm{PRF}}{V_r} \right\rceil, \quad "
        r"N_a = \left\lfloor \frac{x_b\,\mathrm{PRF}}{V_r} \right\rfloor - n_0 + 1"
    ),
    symbols={
        "n_0": "index of the first recorded pulse",
        "N_a": "number of recorded pulses (azimuth lines)",
        "x_a": "platform along-track position where recording starts (m)",
        "x_b": "platform along-track position where recording stops (m)",
        "V_r": "platform velocity (m/s)",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
    },
    params=[
        Param("start", unit="m", symbol="x_a"),
        Param("stop", unit="m", symbol="x_b"),
        Param("velocity", unit="m/s", symbol="V_r"),
        Param("prf", unit="Hz", symbol="\\mathrm{PRF}"),
    ],
)
def flight_pulse_window(start: float, stop: float, velocity: float, prf: float) -> tuple[int, int]:
    """Pulses fired while the platform is between ``start`` and ``stop``.

    Pulses leave at ``n / PRF`` with the platform at ``x = V_r n / PRF``.

    Parameters
    ----------
    start : float
        Platform along-track position x_a in meters where recording starts, finite.
    stop : float
        Platform along-track position x_b in meters where recording stops, finite, > ``start``.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    prf : float
        Pulse repetition frequency in Hz, > 0.

    Returns
    -------
    tuple of int
        ``(first_pulse, num_pulses)``: the index n_0 of the first recorded pulse and N_a.
        ``num_pulses`` is 0 when the flight is shorter than the pulse spacing and holds no pulse.

    Raises
    ------
    ValueError
        If a position is not finite, ``stop <= start``, ``velocity <= 0`` or ``prf <= 0``.
    """
    if not math.isfinite(start):
        raise ValueError(f"start must be finite, got {start}.")
    if not math.isfinite(stop):
        raise ValueError(f"stop must be finite, got {stop}.")
    if stop <= start:
        raise ValueError(f"stop must be > start, got {stop} <= {start}.")
    _check_positive("velocity", velocity)
    _check_positive("prf", prf)
    first = math.ceil(start * prf / velocity)
    last = math.floor(stop * prf / velocity)
    return first, last - first + 1


@primitive(
    name="range_gate",
    group="echo",
    equation=(
        r"m_0 = \left\lfloor \left(\frac{2R_{min}}{c} - \frac{T}{2}\right) f_s \right\rfloor, "
        r"\quad N_r = \left\lceil \left(\frac{2R_{max}}{c} + \frac{T}{2}\right) f_s "
        r"\right\rceil - m_0 + 1"
    ),
    symbols={
        "m_0": "index of the first range sample",
        "N_r": "number of range samples",
        "R_{min}": "smallest slant range of the echoes (m)",
        "R_{max}": "largest slant range of the echoes (m)",
        "c": "speed of light (m/s)",
        "T": "pulse duration (s)",
        "f_s": "range sampling rate (Hz)",
    },
    params=[
        Param("min_range", unit="m", symbol="R_{min}"),
        Param("max_range", unit="m", symbol="R_{max}"),
        _PULSE,
        _FS,
    ],
)
def range_gate(
    min_range: float, max_range: float, pulse_duration: float, sampling_rate: float
) -> tuple[int, int]:
    """Fast-time samples (at ``m / f_s``) that hold every echo, including the pulse length.

    Parameters
    ----------
    min_range : float
        Smallest slant range R_min in meters, > 0.
    max_range : float
        Largest slant range R_max in meters, >= ``min_range``.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    sampling_rate : float
        Complex sampling rate f_s in Hz, > 0.

    Returns
    -------
    tuple of int
        ``(first_sample, num_samples)``: the index m_0 of the first sample and N_r.

    Raises
    ------
    ValueError
        If ``min_range <= 0``, ``max_range < min_range``, ``pulse_duration <= 0`` or
        ``sampling_rate <= 0``.
    """
    _check_positive("min_range", min_range)
    if max_range < min_range:
        raise ValueError(f"max_range must be >= min_range, got {max_range} < {min_range}.")
    _check_positive("pulse_duration", pulse_duration)
    _check_positive("sampling_rate", sampling_rate)
    first = math.floor((2 * min_range / SPEED_OF_LIGHT - pulse_duration / 2) * sampling_rate)
    last = math.ceil((2 * max_range / SPEED_OF_LIGHT + pulse_duration / 2) * sampling_rate)
    return first, last - first + 1


@primitive(
    name="sample_times",
    group="echo",
    equation=r"t_n = \frac{n_0 + n}{r}",
    symbols={
        "t_n": "sample time (s)",
        "n_0": "index of the first sample",
        "n": "sample index within the array",
        "r": "sample rate (Hz): PRF in slow time, f_s in fast time",
    },
    params=[
        Param("first_index", unit="", symbol="n_0"),
        Param("rate", unit="Hz", symbol="r"),
    ],
)
def sample_times(indices: np.ndarray, first_index: int, rate: float) -> np.ndarray:
    """Time of samples that start at index ``first_index`` of a grid with the given rate.

    Parameters
    ----------
    indices : array_like of int
        Position n within the array, any shape.
    first_index : int
        Absolute index n_0 of the first sample.
    rate : float
        Sample rate r in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Times in seconds, same shape as ``indices``, float64.

    Raises
    ------
    ValueError
        If ``rate <= 0``.
    """
    n = np.asarray(indices, dtype=float)
    _check_positive("rate", rate)
    return (first_index + n) / rate


@primitive(
    name="pulse_support",
    group="echo",
    equation=(
        r"m_k(\eta) = m_g + s\left(\left\lceil \frac{\lfloor (2R(\eta)/c - T/2) f_s \rfloor"
        r" - m_0 - m_g}{s} \right\rceil + k\right), \quad k = 0, \dots, "
        r"\left\lceil \frac{\lceil T f_s \rceil + 2}{s} \right\rceil - 1"
    ),
    symbols={
        "m_k": "range-gate column of the k-th output sample covering the pulse",
        "R(\\eta)": "slant range at each pulse (m)",
        "c": "speed of light (m/s)",
        "T": "pulse duration (s)",
        "f_s": "range sampling rate (Hz)",
        "m_0": "index of the first range sample of the gate",
        "m_g": "first gate column of the output grid",
        "s": "stride of the output grid (samples)",
    },
    params=[
        Param("gate_first_index", unit="", symbol="m_0"),
        _PULSE,
        _FS,
        Param("grid_start", unit="", symbol="m_g"),
        Param("grid_stride", unit="", symbol="s"),
    ],
)
def pulse_support(
    range_history: np.ndarray,
    gate_first_index: int,
    pulse_duration: float,
    sampling_rate: float,
    grid_start: int = 0,
    grid_stride: int = 1,
) -> np.ndarray:
    """Range-gate columns of an output grid that cover the delayed pulse of every range line.

    The output grid holds the gate columns ``grid_start + grid_stride * j``; with the defaults
    it is every column, so the result is the whole support of the pulse.

    Parameters
    ----------
    range_history : array_like of float
        Slant range R(eta) in meters for each pulse, shape (N,), all > 0.
    gate_first_index : int
        Absolute index m_0 of the first range sample of the gate.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    sampling_rate : float
        Complex sampling rate f_s in Hz, > 0.
    grid_start : int, default 0
        Gate column m_g of the first output sample.
    grid_stride : int, default 1
        Stride s of the output grid in samples, >= 1.

    Returns
    -------
    numpy.ndarray
        Shape ``(N, ceil((ceil(T f_s) + 2) / s))``, int64. Gate columns on the output grid, in
        steps of ``s`` within a row; may fall outside the gate or the grid (callers mask them).

    Raises
    ------
    ValueError
        If ``range_history`` is not 1D, is empty or holds a value ``<= 0``, or
        ``pulse_duration <= 0``, ``sampling_rate <= 0`` or ``grid_stride < 1``.
    """
    r = np.asarray(range_history, dtype=float)
    if r.ndim != 1:
        raise ValueError(f"range_history must be 1D, got {r.ndim}D.")
    if r.size < 1:
        raise ValueError("range_history must not be empty.")
    if np.any(r <= 0):
        raise ValueError("range_history must be > 0.")
    _check_positive("pulse_duration", pulse_duration)
    _check_positive("sampling_rate", sampling_rate)
    if grid_stride < 1:
        raise ValueError(f"grid_stride must be >= 1, got {grid_stride}.")
    first = np.floor((2 * r / SPEED_OF_LIGHT - pulse_duration / 2) * sampling_rate).astype(np.int64)
    first -= gate_first_index
    width = math.ceil((math.ceil(pulse_duration * sampling_rate) + 2) / grid_stride)
    # First grid column at or after the start of the support (ceiling division).
    j0 = -(-(first - grid_start) // grid_stride)
    return grid_start + grid_stride * (j0[:, None] + np.arange(width, dtype=np.int64)[None, :])


@primitive(
    name="sample_index",
    group="echo",
    equation=r"n = t\,r - n_0",
    symbols={
        "n": "fractional index within the array",
        "t": "time (s)",
        "r": "sample rate (Hz): PRF in slow time, f_s in fast time",
        "n_0": "index of the first sample",
    },
    params=[
        Param("first_index", unit="", symbol="n_0"),
        Param("rate", unit="Hz", symbol="r"),
    ],
)
def sample_index(time: np.ndarray | float, first_index: int, rate: float) -> np.ndarray:
    """Fractional array index of a time on a grid that starts at ``first_index``.

    Inverse of :func:`sample_times`.

    Parameters
    ----------
    time : array_like of float
        Time in seconds, finite, any shape.
    first_index : int
        Absolute index n_0 of the first sample.
    rate : float
        Sample rate r in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Fractional index, same shape as ``time``, float64.

    Raises
    ------
    ValueError
        If ``time`` is not finite or ``rate <= 0``.
    """
    t = np.asarray(time, dtype=float)
    if not np.all(np.isfinite(t)):
        raise ValueError("time must be finite.")
    _check_positive("rate", rate)
    return t * rate - first_index
