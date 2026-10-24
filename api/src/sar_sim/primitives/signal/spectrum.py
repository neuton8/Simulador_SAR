"""Fourier transforms with continuous-FT scaling and the POSP chirp spectrum."""

import numpy as np

from sar_sim.core.registry import Param, primitive

_FS = Param("sampling_rate", unit="Hz", symbol="f_s")


def _check_1d(name: str, x: np.ndarray) -> None:
    """Raise ValueError unless ``x`` is 1D and non-empty."""
    if x.ndim != 1:
        raise ValueError(f"{name} must be 1D, got shape {x.shape}.")
    if x.size < 1:
        raise ValueError(f"{name} must not be empty.")


@primitive(
    name="fourier_transform",
    group="signal",
    equation=r"G(f_k) = \Delta t \sum_{n} g(t_n)\, e^{-j 2\pi f_k t_n}",
    symbols={
        "G": "spectrum",
        "g": "time signal",
        "f_k": "frequency bin (Hz)",
        "t_n": "sample time (s)",
        "n": "sample index",
        "\\Delta t": "sampling period 1/f_s (s)",
        "f_s": "sampling rate (Hz)",
    },
    params=[_FS],
)
def fourier_transform(x: np.ndarray, sampling_rate: float) -> np.ndarray:
    """Centered Fourier transform scaled as the continuous transform.

    The time axis is centered (zero at ``N // 2``) and the output is in fftshift order.

    Parameters
    ----------
    x : array_like
        1D time signal.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Shape of ``x``, complex128.

    Raises
    ------
    ValueError
        If ``x`` is not 1D, is empty, or ``sampling_rate <= 0``.
    """
    x = np.asarray(x)
    _check_1d("x", x)
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    return np.fft.fftshift(np.fft.fft(np.fft.ifftshift(x))) / sampling_rate


@primitive(
    name="inverse_fourier_transform",
    group="signal",
    equation=(
        r"g(t_n) = \Delta f \sum_{k} G(f_k)\, e^{j 2\pi f_k t_n}, "
        r"\quad \Delta f = \frac{f_s}{N}"
    ),
    symbols={
        "g": "time signal",
        "G": "spectrum",
        "t_n": "sample time (s)",
        "f_k": "frequency bin (Hz)",
        "k": "bin index",
        "\\Delta f": "bin spacing (Hz)",
        "f_s": "sampling rate (Hz)",
        "N": "number of samples",
    },
    params=[_FS],
)
def inverse_fourier_transform(spectrum: np.ndarray, sampling_rate: float) -> np.ndarray:
    """Inverse of :func:`fourier_transform`.

    Parameters
    ----------
    spectrum : array_like
        1D centered spectrum (fftshift order).
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Shape of ``spectrum``, complex128 centered time signal.

    Raises
    ------
    ValueError
        If ``spectrum`` is not 1D, is empty, or ``sampling_rate <= 0``.
    """
    spectrum = np.asarray(spectrum)
    _check_1d("spectrum", spectrum)
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    return sampling_rate * np.fft.fftshift(np.fft.ifft(np.fft.ifftshift(spectrum)))


@primitive(
    name="posp_spectrum",
    group="signal",
    equation=(
        r"G(f) \approx \frac{1}{\sqrt{|K|}}\,\mathrm{rect}\left(\frac{f}{|K|T}\right)"
        r"\exp\left\{-j\pi\frac{f^{2}}{K} + j\frac{\pi}{4}\operatorname{sgn}(K)\right\}"
    ),
    symbols={
        "G": "spectrum",
        "f": "frequency (Hz)",
        "K": "chirp rate (Hz/s)",
        "T": "pulse duration (s)",
        "\\mathrm{rect}": "1 on [-1/2, 1/2), 0 elsewhere",
    },
    params=[
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
    ],
)
def posp_spectrum(f: np.ndarray, pulse_duration: float, chirp_rate: float) -> np.ndarray:
    """Chirp spectrum from the principle of stationary phase (POSP).

    The constant C1 = sqrt(2 pi / |phi''|) equals 1 / sqrt(|K|) for a linear FM pulse.
    The approximation is accurate when TBP > 100.

    Parameters
    ----------
    f : array_like
        Frequency axis in Hz.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.

    Returns
    -------
    numpy.ndarray
        Same shape as ``f``, complex128. Zero outside ``[-|K|T/2, |K|T/2)``.

    Raises
    ------
    ValueError
        If ``pulse_duration <= 0`` or ``chirp_rate == 0``.
    """
    f = np.asarray(f, dtype=float)
    if pulse_duration <= 0:
        raise ValueError(f"pulse_duration must be > 0, got {pulse_duration}.")
    if chirp_rate == 0:
        raise ValueError(f"chirp_rate must be nonzero, got {chirp_rate}.")
    band = abs(chirp_rate) * pulse_duration
    inside = (f >= -band / 2) & (f < band / 2)
    value = np.exp(-1j * np.pi * f**2 / chirp_rate + 1j * np.pi / 4 * np.sign(chirp_rate))
    return np.where(inside, value / np.sqrt(abs(chirp_rate)), 0.0 + 0.0j)
