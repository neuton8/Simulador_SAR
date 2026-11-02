"""Receiver noise: white complex distributions drawn per pulse and the ideal receiver filter.

A distribution is one primitive ``f(seed, pulses, length) -> (len(pulses), length) complex128``:
unit mean power E|w|^2 = 1, white along each line, and line i drawn from
``pulse_generator(seed, pulses[i])``. Register it in ``NOISE_DISTRIBUTIONS``, add its name to
``NoiseModel`` in ``schemas/processing.py`` and add its label to ``NOISE_LABELS`` and
``FIELDS.raw_data`` in ``web/src/lib/processing/blocks.ts``.
"""

import math
from collections.abc import Callable, Sequence

import numpy as np
import scipy.fft

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive
from sar_sim.primitives.processing.transforms import FFT_WORKERS

MAX_NOISE_SEED = 2**32 - 1


def pulse_generator(seed: int, pulse: int) -> np.random.Generator:
    """Generator of one pulse's noise, from ``(seed, pulse)``; helper, not a primitive.

    The pulse index is absolute (pulse n fires at n / PRF), so a pulse draws the same noise in
    any chunk, sub-grid or presum window. A negative index wraps modulo 2^64. The caller
    validates ``seed``.

    Parameters
    ----------
    seed : int
        Noise seed s, in [0, MAX_NOISE_SEED].
    pulse : int
        Absolute pulse index n.

    Returns
    -------
    numpy.random.Generator
        PCG64 seeded by ``SeedSequence(seed, spawn_key=(pulse % 2**64,))``.
    """
    return np.random.default_rng(np.random.SeedSequence(seed, spawn_key=(pulse % 2**64,)))


@primitive(
    name="complex_gaussian_noise",
    group="echo",
    equation=(
        r"w_n[m] = \frac{x_{n,m} + j\,y_{n,m}}{\sqrt{2}}, \qquad "
        r"x_{n,m},\ y_{n,m} \sim \mathcal{N}(0, 1)"
    ),
    symbols={
        "w_n[m]": "white complex noise of pulse n at sample m, unit mean power",
        "x_{n,m},\\ y_{n,m}": "independent standard normal draws of the generator (s, n)",
        "\\mathcal{N}(0, 1)": "standard normal distribution",
        "s": "noise seed",
        "n": "absolute pulse index",
    },
    params=[Param("seed", unit="", symbol="s", description="noise seed, 0 to 2^32 - 1")],
)
def complex_gaussian_noise(
    seed: int, pulses: np.ndarray | Sequence[int], length: int
) -> np.ndarray:
    """Circular complex white Gaussian noise of unit power, one line per pulse.

    Line i is drawn from ``pulse_generator(seed, pulses[i])``: two standard normal lines x and
    y, combined as (x + jy) / sqrt(2). So E|w|^2 = 1, E[w^2] = 0 and every sample is
    independent.

    Parameters
    ----------
    seed : int
        Noise seed s, in [0, MAX_NOISE_SEED].
    pulses : array_like of int
        Absolute pulse indices n, shape (P,), P >= 1.
    length : int
        Samples per line L, >= 1.

    Returns
    -------
    numpy.ndarray
        Shape (P, L), complex128.

    Raises
    ------
    ValueError
        If ``seed`` is outside [0, MAX_NOISE_SEED], ``pulses`` is not a non-empty 1D integer
        array or ``length`` < 1.
    """
    pulses = np.asarray(pulses)
    if not 0 <= seed <= MAX_NOISE_SEED:
        raise ValueError(f"seed must lie in [0, {MAX_NOISE_SEED}], got {seed}.")
    if pulses.ndim != 1 or pulses.size < 1:
        raise ValueError(f"pulses must be a non-empty 1D array, got shape {pulses.shape}.")
    if not np.issubdtype(pulses.dtype, np.integer):
        raise ValueError(f"pulses must hold integers, got {pulses.dtype}.")
    if length < 1:
        raise ValueError(f"length must be >= 1, got {length}.")
    out = np.empty((pulses.size, length), dtype=np.complex128)
    for i, pulse in enumerate(pulses.tolist()):
        x = pulse_generator(seed, pulse).standard_normal((2, length))
        out[i] = (x[0] + 1j * x[1]) / math.sqrt(2)
    return out


@primitive(
    name="ideal_receiver_filter",
    group="echo",
    equation=(
        r"n_B = \sqrt{\frac{L}{L_B}}\;\mathcal{F}^{-1}\left\{H[k]\,\mathcal{F}\{w\}[k]\right\}, "
        r"\qquad H[k] = \begin{cases} 1 & |f_k| \le B/2 \\ 0 & \text{otherwise} \end{cases}"
    ),
    symbols={
        "n_B": "band-limited noise, unit mean power",
        "w": "white noise along fast time, unit mean power",
        "\\mathcal{F}": "DFT of length L along fast time",
        "L": "samples per line",
        "L_B": "DFT bins kept, those with |f_k| <= B/2",
        "H[k]": "ideal receiver filter",
        "f_k": "frequency of bin k, k f_s/L wrapped to [-f_s/2, f_s/2) (Hz)",
        "B": "receiver bandwidth, the chirp bandwidth |K| T (Hz)",
    },
    params=[Param("bandwidth", unit="Hz", symbol="B")],
)
def ideal_receiver_filter(noise: np.ndarray, bandwidth: float, sampling_rate: float) -> np.ndarray:
    """Band-limit noise to |f| <= B/2 along its last axis, keeping its mean power.

    The ideal filter zeroes the DFT bins outside the band, and sqrt(L / L_B) brings a
    unit-power white input back to unit power. With f_s <= B every bin is kept and the noise
    comes back unchanged.

    Parameters
    ----------
    noise : numpy.ndarray
        Complex noise, shape (..., L), L >= 1, fast time last.
    bandwidth : float
        Receiver bandwidth B in Hz, > 0.
    sampling_rate : float
        Complex range sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``noise``, complex128.

    Raises
    ------
    ValueError
        If ``noise`` has no samples on its last axis, or ``bandwidth`` or ``sampling_rate`` is
        not > 0.
    """
    noise = np.asarray(noise, dtype=np.complex128)
    if noise.ndim < 1 or noise.shape[-1] < 1:
        raise ValueError(f"noise must have a non-empty last axis, got shape {noise.shape}.")
    _check_positive("bandwidth", bandwidth)
    _check_positive("sampling_rate", sampling_rate)
    length = noise.shape[-1]
    keep = np.abs(scipy.fft.fftfreq(length, 1 / sampling_rate)) <= bandwidth / 2
    spectrum = scipy.fft.fft(noise, axis=-1, workers=FFT_WORKERS.get())
    spectrum[..., ~keep] = 0
    return scipy.fft.ifft(spectrum, axis=-1, workers=FFT_WORKERS.get()) * math.sqrt(
        length / np.count_nonzero(keep)
    )


NOISE_DISTRIBUTIONS: dict[str, Callable[[int, np.ndarray, int], np.ndarray]] = {
    "gaussian": complex_gaussian_noise,
}
NOISE_MODELS: tuple[str, ...] = ("none", *NOISE_DISTRIBUTIONS)  # "none" = no receiver noise
