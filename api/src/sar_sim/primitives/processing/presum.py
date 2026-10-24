"""Azimuth presum: low-pass filter the pulses around a centre frequency and keep every k-th one."""

import math

import numpy as np
import scipy.signal

from sar_sim.core.registry import Param, primitive

_FACTOR = Param("factor", unit="", symbol="k")


@primitive(
    name="presum_window",
    group="processing",
    equation=(
        r"q_0 = \left\lceil \frac{n_0}{k} \right\rceil, \quad "
        r"N_q = \left\lfloor \frac{n_0 + N_p - 1}{k} \right\rfloor - q_0 + 1"
    ),
    symbols={
        "q_0": "first presummed pulse (absolute, at k q_0 / PRF)",
        "N_q": "presummed pulses",
        "n_0": "first full-rate pulse (absolute)",
        "N_p": "full-rate pulses",
        "k": "presum factor",
    },
    params=[_FACTOR],
)
def presum_window(first_pulse: int, num_pulses: int, factor: int) -> tuple[int, int]:
    """First pulse and number of pulses of the presummed grid.

    Presummed pulse ``q`` is full-rate pulse ``k q``; only those inside
    ``[first_pulse, first_pulse + num_pulses)`` exist, so the count may be 0.

    Parameters
    ----------
    first_pulse : int
        Absolute index n_0 of the first full-rate pulse.
    num_pulses : int
        Full-rate pulses N_p, >= 1.
    factor : int
        Presum factor k, >= 1.

    Returns
    -------
    tuple of int
        ``(q_0, N_q)``: the first presummed pulse and how many there are (>= 0).

    Raises
    ------
    ValueError
        If ``num_pulses < 1`` or ``factor < 1``.
    """
    if num_pulses < 1:
        raise ValueError(f"num_pulses must be >= 1, got {num_pulses}.")
    if factor < 1:
        raise ValueError(f"factor must be >= 1, got {factor}.")
    q0 = -((-first_pulse) // factor)
    count = (first_pulse + num_pulses - 1) // factor - q0 + 1
    return int(q0), int(max(count, 0))


@primitive(
    name="presum_filter",
    group="processing",
    equation=(
        r"h[m] = \frac{w[m]\,\mathrm{sinc}(m/k)}{\sum_{|m'| \le Dk} w[m']\,\mathrm{sinc}(m'/k)}"
        r"\,e^{j 2\pi f_c m/\mathrm{PRF}}, \quad |m| \le Dk"
    ),
    symbols={
        "h[m]": "filter tap",
        "m": "tap index (full-rate pulses)",
        "w": "Kaiser window of 2Dk + 1 taps, shape β",
        "\\mathrm{sinc}(x)": "sin(πx)/(πx)",
        "k": "presum factor",
        "D": "half length (presummed pulses)",
        "f_c": "centre frequency (Hz)",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
        "\\beta": "Kaiser shape",
    },
    params=[
        _FACTOR,
        Param("center_frequency", unit="Hz", symbol="f_c"),
        Param("prf", unit="Hz", symbol="\\mathrm{PRF}"),
        Param("half_length", unit="", symbol="D"),
        Param("kaiser_beta", unit="", symbol="\\beta"),
    ],
)
def presum_filter(
    factor: int,
    center_frequency: float,
    prf: float,
    half_length: int = 16,
    kaiser_beta: float = 8.0,
) -> np.ndarray:
    """Slow-time low-pass filter of a presum, shifted to a centre frequency.

    A Kaiser-windowed sinc with unit gain at ``center_frequency`` and its -6 dB cut-off at
    ``center_frequency +/- PRF / (2 k)``.

    Parameters
    ----------
    factor : int
        Presum factor k, >= 1.
    center_frequency : float
        Centre frequency f_c in Hz, finite (negative allowed).
    prf : float
        Pulse repetition frequency in Hz, > 0.
    half_length : int, default 16
        Half length D in presummed pulses, >= 1.
    kaiser_beta : float, default 8.0
        Kaiser shape, finite and >= 0.

    Returns
    -------
    numpy.ndarray
        Shape (2 D k + 1,), complex128; conjugate-symmetric around the middle tap.

    Raises
    ------
    ValueError
        If ``factor < 1``, ``center_frequency`` is not finite, ``prf <= 0``,
        ``half_length < 1`` or ``kaiser_beta`` is negative or not finite.
    """
    if factor < 1:
        raise ValueError(f"factor must be >= 1, got {factor}.")
    if not math.isfinite(center_frequency):
        raise ValueError(f"center_frequency must be finite, got {center_frequency}.")
    if prf <= 0:
        raise ValueError(f"prf must be > 0, got {prf}.")
    if half_length < 1:
        raise ValueError(f"half_length must be >= 1, got {half_length}.")
    if not math.isfinite(kaiser_beta) or kaiser_beta < 0:
        raise ValueError(f"kaiser_beta must be finite and >= 0, got {kaiser_beta}.")
    half = half_length * factor
    m = np.arange(-half, half + 1)
    lowpass = np.kaiser(2 * half + 1, kaiser_beta) * np.sinc(m / factor)
    lowpass /= lowpass.sum()
    return lowpass * np.exp(2j * np.pi * center_frequency * m / prf)


@primitive(
    name="presum_lines",
    group="processing",
    equation=r"y_q = \sum_{m=-H}^{H} h[m]\, x_{kq + H - m}, \quad L = 2H + 1",
    symbols={
        "y_q": "output line q",
        "x_n": "input line n (row of x)",
        "h[m]": "filter tap (taps[m + H])",
        "H": "filter half length (taps)",
        "L": "number of taps",
        "k": "presum factor",
    },
    params=[_FACTOR],
)
def presum_lines(x: np.ndarray, taps: np.ndarray, factor: int) -> np.ndarray:
    """Filter the rows of a matrix along its first axis and keep every ``factor``-th output.

    Only complete filter positions are kept ("valid"): output row ``i`` is centred on input row
    ``k i + H`` and covers rows ``k i .. k i + 2H`` of ``x``.

    Parameters
    ----------
    x : array_like
        Lines to filter, shape (R, C).
    taps : array_like
        Filter taps, shape (L,) with L odd.
    factor : int
        Presum factor k, >= 1.

    Returns
    -------
    numpy.ndarray
        Shape ((R - L) // k + 1, C), complex64.

    Raises
    ------
    ValueError
        If ``x`` is not 2D or is empty, ``taps`` is not 1D with an odd length, ``factor < 1``
        or ``x`` has fewer rows than taps.
    """
    x = np.asarray(x)
    taps = np.asarray(taps)
    if x.ndim != 2:
        raise ValueError(f"x must be 2D, got {x.ndim}D.")
    if x.size < 1:
        raise ValueError("x must not be empty.")
    if taps.ndim != 1 or taps.size % 2 == 0:
        raise ValueError(f"taps must be 1D with an odd length, got shape {taps.shape}.")
    if factor < 1:
        raise ValueError(f"factor must be >= 1, got {factor}.")
    if x.shape[0] < taps.size:
        raise ValueError(f"x needs at least {taps.size} rows, got {x.shape[0]}.")
    out = scipy.signal.oaconvolve(x, taps[:, None], mode="valid", axes=0)[::factor]
    return out.astype(np.complex64)
