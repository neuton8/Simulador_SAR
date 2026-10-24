"""Matched filter design and pulse compression."""

import numpy as np

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.signal.spectrum import fourier_transform, inverse_fourier_transform

FILTER_DESIGNS: tuple[str, ...] = ("replica", "analytic")

_FS = Param("sampling_rate", unit="Hz", symbol="f_s")


def _check_same_shape(**arrays: np.ndarray) -> None:
    """Raise ValueError unless all arrays are 1D, non-empty and share one shape."""
    for name, a in arrays.items():
        if a.ndim != 1:
            raise ValueError(f"{name} must be 1D, got shape {a.shape}.")
        if a.size < 1:
            raise ValueError(f"{name} must not be empty.")
    shapes = {name: a.shape for name, a in arrays.items()}
    if len(set(shapes.values())) != 1:
        raise ValueError(f"Arrays must share one shape, got {shapes}.")


@primitive(
    name="replica_matched_filter",
    group="processing",
    equation=r"H(f) = \left\{\mathcal{F}\left[w(t, T)\, s(t)\right]\right\}^{*}",
    symbols={
        "H": "matched filter",
        "\\mathcal{F}": "Fourier transform",
        "w": "window weight",
        "T": "pulse duration (s)",
        "t": "fast time (s)",
        "s": "chirp replica",
        "f": "frequency (Hz)",
        "f_s": "sampling rate (Hz)",
    },
    params=[_FS],
)
def replica_matched_filter(
    replica: np.ndarray, window: np.ndarray, sampling_rate: float
) -> np.ndarray:
    """Matched filter from the windowed time-domain replica (lecture Option 2).

    The replica must be centered at t = 0 so the target registers at its delay and the
    peak phase is zero.

    Parameters
    ----------
    replica : array_like
        1D complex chirp replica on a centered time axis.
    window : array_like
        1D smoothing window on the same axis, same shape as ``replica``.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``replica``, complex128 centered spectrum.

    Raises
    ------
    ValueError
        If shapes differ, inputs are not 1D or are empty, or ``sampling_rate <= 0``.
    """
    replica = np.asarray(replica)
    window = np.asarray(window)
    _check_same_shape(replica=replica, window=window)
    return np.conj(fourier_transform(window * replica, sampling_rate))


@primitive(
    name="analytic_matched_filter",
    group="processing",
    equation=r"H(f) = W(f, |K|T)\exp\left\{j\pi\frac{f^{2}}{K}\right\}",
    symbols={
        "H": "matched filter",
        "W": "frequency-domain window",
        "f": "frequency (Hz)",
        "K": "chirp rate (Hz/s)",
        "T": "pulse duration (s)",
    },
    params=[Param("chirp_rate", unit="Hz/s", symbol="K")],
)
def analytic_matched_filter(f: np.ndarray, chirp_rate: float, window: np.ndarray) -> np.ndarray:
    """Matched filter built directly in frequency (lecture Option 3).

    The pi/4 constant of the stationary-phase spectrum is not part of the filter, so the
    compressed peak phase is +pi/4 * sgn(K) and its magnitude is about B * mean(W) / sqrt(|K|).

    Parameters
    ----------
    f : array_like
        Frequency axis in Hz.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.
    window : array_like
        Frequency-domain window evaluated on ``f``, same shape as ``f``.

    Returns
    -------
    numpy.ndarray
        Same shape as ``f``, complex128.

    Raises
    ------
    ValueError
        If ``chirp_rate == 0``, shapes differ, or the inputs are not 1D or are empty.
    """
    f = np.asarray(f, dtype=float)
    window = np.asarray(window, dtype=float)
    if chirp_rate == 0:
        raise ValueError(f"chirp_rate must be nonzero, got {chirp_rate}.")
    _check_same_shape(f=f, window=window)
    return window * np.exp(1j * np.pi * f**2 / chirp_rate)


@primitive(
    name="pulse_compression",
    group="processing",
    equation=r"s_{out}(t) = \mathcal{F}^{-1}\left\{S_r(f)\,H(f)\right\}",
    symbols={
        "s_{out}": "compressed signal",
        "\\mathcal{F}": "Fourier transform",
        "S_r": "received spectrum",
        "H": "matched filter",
        "f": "frequency (Hz)",
        "t": "fast time (s)",
        "f_s": "sampling rate (Hz)",
    },
    params=[_FS],
)
def pulse_compression(
    signal_spectrum: np.ndarray, filter_spectrum: np.ndarray, sampling_rate: float
) -> np.ndarray:
    """Compress a received spectrum with a matched filter.

    Parameters
    ----------
    signal_spectrum : array_like
        1D centered spectrum of the received signal.
    filter_spectrum : array_like
        1D centered matched filter, same shape as ``signal_spectrum``.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as the inputs, complex128 compressed signal on the centered time axis.

    Raises
    ------
    ValueError
        If shapes differ, inputs are not 1D or are empty, or ``sampling_rate <= 0``.
    """
    signal_spectrum = np.asarray(signal_spectrum)
    filter_spectrum = np.asarray(filter_spectrum)
    _check_same_shape(signal_spectrum=signal_spectrum, filter_spectrum=filter_spectrum)
    return inverse_fourier_transform(signal_spectrum * filter_spectrum, sampling_rate)
