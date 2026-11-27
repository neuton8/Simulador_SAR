"""Time-domain back-projection: line interpolation at fractional positions and the coherent
pulse sum."""

import numpy as np

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.processing.rcmc import KERNEL_STEPS, sinc_kernel_table


@primitive(
    name="sinc_interpolate_at",
    group="processing",
    equation=(
        r"y[k,p] = \sum_{i=0}^{L-1} x[k, n+i]\, h(u_{kp} - n - i),\quad "
        r"n = \lfloor u_{kp} \rfloor - \tfrac{L}{2} + 1"
    ),
    symbols={
        "y": "interpolated sample",
        "x": "input line (0 outside)",
        "k": "row of the input",
        "p": "output position index",
        "u_{kp}": "fractional position to read (samples)",
        "n": "first tap sample",
        "L": "number of taps",
        "i": "tap index",
        "h": "interpolation kernel (unit gain Kaiser-sinc)",
        "\\beta": "Kaiser roll-off of the kernel window",
    },
    params=[
        Param("taps", unit="", symbol="L"),
        Param("beta", unit="", symbol="\\beta"),
    ],
)
def sinc_interpolate_at(
    lines: np.ndarray, positions: np.ndarray, taps: int = 8, beta: float = 2.5
) -> np.ndarray:
    """Read row ``k`` of ``lines`` at the fractional columns ``positions[k]``, Kaiser-sinc kernel.

    The fraction of a sample is rounded to 1/256 and the kernel is read from the same table,
    normalised to unit gain, as ``sinc_interpolation`` in ``rcmc.py``. Samples outside
    ``[0, N)`` count as zero.

    Parameters
    ----------
    lines : array_like
        2D complex matrix of shape ``(K, N)``; row ``k`` is one line.
    positions : array_like
        2D real matrix of shape ``(K, P)``: the fractional column positions, in samples, to read
        in each row; finite.
    taps : int, default 8
        Number of kernel taps L, even and >= 2.
    beta : float, default 2.5
        Kaiser roll-off, >= 0.

    Returns
    -------
    numpy.ndarray
        Shape ``(K, P)``, complex64.

    Raises
    ------
    ValueError
        If ``lines`` is not a non-empty 2D array, ``positions`` is not 2D with ``K`` rows or is
        not finite, ``taps`` is odd or < 2, or ``beta < 0``.
    """
    lines = np.asarray(lines)
    positions = np.asarray(positions, dtype=float)
    if lines.ndim != 2 or lines.size == 0:
        raise ValueError(f"lines must be a non-empty 2D array, got shape {lines.shape}.")
    if positions.ndim != 2 or positions.shape[0] != lines.shape[0]:
        raise ValueError(
            f"positions must be 2D with {lines.shape[0]} rows, got shape {positions.shape}."
        )
    if not np.all(np.isfinite(positions)):
        raise ValueError("positions must be finite.")
    if taps < 2 or taps % 2:
        raise ValueError(f"taps must be even and >= 2, got {taps}.")
    if beta < 0:
        raise ValueError(f"beta must be >= 0, got {beta}.")
    n = lines.shape[1]
    half = taps // 2
    table = sinc_kernel_table(taps, beta)
    padded = np.pad(lines.astype(np.complex64), ((0, 0), (taps, taps)))
    base = np.floor(positions)
    q = np.round((positions - base) * KERNEL_STEPS).astype(np.intp)
    # Clipped starts keep every tap inside the zero padding for far-away positions.
    first = np.clip(base.astype(np.intp) + (taps - half + 1), 0, n + taps)
    weights = table[q]
    acc = np.take_along_axis(padded, first, axis=1) * weights[..., 0]
    for i in range(1, taps):
        acc += np.take_along_axis(padded, first + i, axis=1) * weights[..., i]
    return acc


@primitive(
    name="backprojection_sum",
    group="processing",
    equation=(
        r"I_p = G \sum_{n} w_{np}\, g_n\!\left(\tfrac{2R_{np}}{c}\right) "
        r"e^{+j\frac{4\pi}{\lambda}R_{np}}"
    ),
    symbols={
        "I_p": "image pixel p",
        "G": "gain: √K_a / PRF (zero-Doppler grid) or 1 / PRF (ground grid)",
        "n": "pulse",
        "p": "pixel",
        "w_{np}": "window weight of pulse n at pixel p",
        "g_n": "range-compressed pulse n",
        "R_{np}": "antenna-to-pixel range (m)",
        "\\lambda": "wavelength (m)",
        "c": "speed of light (m/s)",
    },
    params=[
        Param("wavelength", unit="m", symbol="\\lambda"),
        Param("gain", unit="", symbol="G"),
    ],
    reference="Duersch & Long 2015, eq. (22)",
)
def backprojection_sum(
    samples: np.ndarray,
    ranges: np.ndarray,
    weights: np.ndarray,
    wavelength: float,
    gain: float,
) -> np.ndarray:
    """Coherent sum over the pulses (axis 0): ``gain * sum_n w_n g_n exp(+j 4 pi R_n / lambda)``.

    Parameters
    ----------
    samples : array_like
        2D complex matrix of shape ``(N, P)``: the range-compressed value g of pulse ``n`` read
        at the range of pixel ``p``.
    ranges : array_like
        2D real matrix of shape ``(N, P)``, same shape as ``samples``: antenna-to-pixel range R
        in meters; finite.
    weights : array_like
        2D real matrix of shape ``(N, P)``, same shape as ``samples``: window weight w; finite.
    wavelength : float
        Wavelength lambda in meters, finite and > 0.
    gain : float
        Gain G of the sum, finite and > 0.

    Returns
    -------
    numpy.ndarray
        Shape ``(P,)``, complex64.

    Raises
    ------
    ValueError
        If the three arrays differ in shape or are not 2D and non-empty, ``ranges`` or
        ``weights`` is not finite, or ``wavelength`` or ``gain`` is not finite and > 0.
    """
    samples = np.asarray(samples)
    ranges = np.asarray(ranges, dtype=float)
    weights = np.asarray(weights, dtype=float)
    if samples.ndim != 2 or samples.size == 0:
        raise ValueError(f"samples must be a non-empty 2D array, got shape {samples.shape}.")
    if ranges.shape != samples.shape:
        raise ValueError(
            f"ranges must have the shape of samples {samples.shape}, got {ranges.shape}."
        )
    if weights.shape != samples.shape:
        raise ValueError(
            f"weights must have the shape of samples {samples.shape}, got {weights.shape}."
        )
    if not np.all(np.isfinite(ranges)):
        raise ValueError("ranges must be finite.")
    if not np.all(np.isfinite(weights)):
        raise ValueError("weights must be finite.")
    if not np.isfinite(wavelength) or wavelength <= 0:
        raise ValueError(f"wavelength must be finite and > 0, got {wavelength}.")
    if not np.isfinite(gain) or gain <= 0:
        raise ValueError(f"gain must be finite and > 0, got {gain}.")
    phase = np.exp(1j * (4 * np.pi / wavelength) * ranges)
    total = gain * np.sum(weights * samples.astype(np.complex128) * phase, axis=0)
    return total.astype(np.complex64)
