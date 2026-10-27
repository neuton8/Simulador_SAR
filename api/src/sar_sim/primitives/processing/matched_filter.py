"""Matched filter design and pulse compression."""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.signal.spectrum import fourier_transform, inverse_fourier_transform

FILTER_DESIGNS: tuple[str, ...] = ("replica", "analytic")

_FS = Param("sampling_rate", unit="Hz", symbol="f_s")

ROW_BLOCK = 256  # rows of the azimuth filter computed per block, to bound memory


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


@primitive(
    name="quadratic_phase_error",
    group="processing",
    equation=r"\mathrm{QPE} = \pi\,\Delta K\left(\frac{T}{2}\right)^{2}",
    symbols={
        "\\mathrm{QPE}": "quadratic phase error at the band edge (rad)",
        "\\Delta K": "matched-filter chirp-rate error (Hz/s)",
        "T": "pulse duration (s)",
    },
    params=[
        Param("chirp_rate_error", unit="Hz/s", symbol="\\Delta K"),
        Param("pulse_duration", unit="s", symbol="T"),
    ],
)
def quadratic_phase_error(chirp_rate_error: float, pulse_duration: float) -> float:
    """Phase error at the band edge caused by a matched-filter chirp-rate error.

    A filter designed with K + dK leaves a residual quadratic phase whose value at
    |f| = B/2 is the QPE; it is signed like dK.

    Parameters
    ----------
    chirp_rate_error : float
        Chirp-rate error dK of the filter in Hz/s, finite.
    pulse_duration : float
        Pulse duration T in seconds, > 0.

    Returns
    -------
    float
        QPE in radians.

    Raises
    ------
    ValueError
        If ``chirp_rate_error`` is not finite or ``pulse_duration <= 0``.
    """
    if not math.isfinite(chirp_rate_error):
        raise ValueError(f"chirp_rate_error must be finite, got {chirp_rate_error}.")
    if pulse_duration <= 0:
        raise ValueError(f"pulse_duration must be > 0, got {pulse_duration}.")
    return math.pi * chirp_rate_error * (pulse_duration / 2) ** 2


@primitive(
    name="quadratic_phase_error_filter",
    group="processing",
    equation=r"H_e(f) = H(f)\exp\left\{-j\,\mathrm{QPE}\left(\frac{2f}{B}\right)^{2}\right\}",
    symbols={
        "H_e": "matched filter with phase error",
        "H": "matched filter",
        "f": "frequency (Hz)",
        "\\mathrm{QPE}": "quadratic phase error at the band edge (rad)",
        "B": "chirp bandwidth (Hz)",
    },
    params=[Param("qpe", unit="rad", symbol="\\mathrm{QPE}")],
)
def quadratic_phase_error_filter(
    f: np.ndarray, filter_spectrum: np.ndarray, bandwidth: float, qpe: float
) -> np.ndarray:
    """Matched filter with a pure quadratic phase error across the band.

    First-order model of a filter designed with chirp rate K + dK; the magnitude is
    unchanged.

    Parameters
    ----------
    f : array_like
        Frequency axis in Hz.
    filter_spectrum : array_like
        1D centered matched filter on ``f``, same shape as ``f``.
    bandwidth : float
        Chirp bandwidth B in Hz, > 0.
    qpe : float
        Quadratic phase error at |f| = B/2 in radians, finite.

    Returns
    -------
    numpy.ndarray
        Same shape as ``f``, complex128.

    Raises
    ------
    ValueError
        If shapes differ, inputs are not 1D or are empty, ``bandwidth <= 0`` or ``qpe``
        is not finite.
    """
    f = np.asarray(f, dtype=float)
    filter_spectrum = np.asarray(filter_spectrum)
    _check_same_shape(f=f, filter_spectrum=filter_spectrum)
    if bandwidth <= 0:
        raise ValueError(f"bandwidth must be > 0, got {bandwidth}.")
    if not math.isfinite(qpe):
        raise ValueError(f"qpe must be finite, got {qpe}.")
    return (filter_spectrum * np.exp(-1j * qpe * (2 * f / bandwidth) ** 2)).astype(complex)


@primitive(
    name="range_matched_filtering",
    group="processing",
    equation=r"S_{rc}(f_\tau, \eta) = S(f_\tau, \eta)\,H(f_\tau)",
    symbols={
        "S_{rc}": "range-compressed spectrum",
        "S": "range spectrum of the raw data",
        "H": "range matched filter",
        "f_\\tau": "range frequency (Hz)",
        "\\eta": "slow (azimuth) time (s)",
    },
)
def range_matched_filtering(spectrum: np.ndarray, matched_filter: np.ndarray) -> np.ndarray:
    """Multiply every range line of a 2D range spectrum by the same matched filter.

    Parameters
    ----------
    spectrum : array_like
        2D range spectrum, rows = azimuth lines, columns = range frequency.
    matched_filter : array_like
        1D matched filter with one value per column of ``spectrum``.

    Returns
    -------
    numpy.ndarray
        Same shape as ``spectrum``, complex64.

    Raises
    ------
    ValueError
        If ``spectrum`` is not 2D, ``matched_filter`` is not 1D, or the filter length differs
        from the number of columns.
    """
    spectrum = np.asarray(spectrum)
    matched_filter = np.asarray(matched_filter)
    if spectrum.ndim != 2:
        raise ValueError(f"spectrum must be 2D, got shape {spectrum.shape}.")
    if matched_filter.ndim != 1:
        raise ValueError(f"matched_filter must be 1D, got shape {matched_filter.shape}.")
    if matched_filter.shape[0] != spectrum.shape[1]:
        raise ValueError(
            f"matched_filter has {matched_filter.shape[0]} samples but the spectrum has "
            f"{spectrum.shape[1]} columns."
        )
    return (spectrum * matched_filter.astype(np.complex64)[None, :]).astype(
        np.complex64, copy=False
    )


@primitive(
    name="azimuth_matched_filter",
    group="processing",
    equation=(
        r"H_{az}(f_\eta, R_0) = W_a(f_\eta)\exp\left\{-j\pi\frac{f_\eta^{2}}{K_a(R_0)}\right\}"
    ),
    symbols={
        "H_{az}": "azimuth matched filter",
        "W_a": "azimuth window over the Doppler band",
        "f_\\eta": "azimuth (Doppler) frequency (Hz)",
        "K_a": "azimuth FM rate (Hz/s)",
        "R_0": "closest-approach range of the range bin (m)",
    },
)
def azimuth_matched_filter(
    doppler_frequency: np.ndarray, fm_rate: np.ndarray, window: np.ndarray
) -> np.ndarray:
    """Azimuth matched filter of every range bin: conjugate of the azimuth chirp spectrum.

    The carrier phase ``exp(-j 4 pi R(eta) / lambda)`` is an azimuth chirp of rate ``-K_a``;
    its spectrum is ``exp(+j pi f^2 / K_a)`` by stationary phase, so this filter focuses it.
    The phase is computed in float64, ``ROW_BLOCK`` rows at a time, straight into the complex64
    output.

    Parameters
    ----------
    doppler_frequency : array_like
        1D azimuth frequency axis f_eta in Hz, shape (Nf,), finite.
    fm_rate : array_like
        1D azimuth FM rate K_a of each range bin in Hz/s, shape (Nr,), finite and > 0.
    window : array_like
        1D azimuth window over the Doppler band, shape (Nf,).

    Returns
    -------
    numpy.ndarray
        Shape (Nf, Nr), complex64.

    Raises
    ------
    ValueError
        If an input has the wrong shape, ``doppler_frequency`` is not finite, or ``fm_rate`` is
        not finite and > 0.
    """
    f = np.asarray(doppler_frequency, dtype=float)
    k = np.asarray(fm_rate, dtype=float)
    w = np.asarray(window, dtype=float)
    if f.ndim != 1 or f.size == 0:
        raise ValueError(f"doppler_frequency must be a non-empty 1D array, got shape {f.shape}.")
    if not np.all(np.isfinite(f)):
        raise ValueError("doppler_frequency must be finite.")
    if k.ndim != 1 or k.size == 0:
        raise ValueError(f"fm_rate must be a non-empty 1D array, got shape {k.shape}.")
    if not np.all(np.isfinite(k)) or np.any(k <= 0):
        raise ValueError("fm_rate must be finite and > 0.")
    if w.shape != f.shape:
        raise ValueError(
            f"window must have the shape of doppler_frequency {f.shape}, got {w.shape}."
        )
    h = np.empty((f.size, k.size), dtype=np.complex64)
    for a in range(0, f.size, ROW_BLOCK):
        b = min(a + ROW_BLOCK, f.size)
        phase = -np.pi * f[a:b, None] ** 2 / k[None, :]
        h[a:b].real = w[a:b, None] * np.cos(phase)
        h[a:b].imag = w[a:b, None] * np.sin(phase)
    return h


@primitive(
    name="azimuth_matched_filtering",
    group="processing",
    equation=r"S_{ac}(\tau, f_\eta) = S(\tau, f_\eta)\,H_{az}(f_\eta, R_0(\tau))",
    symbols={
        "S_{ac}": "azimuth-compressed spectrum",
        "S": "range-Doppler data after RCMC",
        "H_{az}": "azimuth matched filter",
        "\\tau": "range time (s)",
        "f_\\eta": "azimuth (Doppler) frequency (Hz)",
        "R_0": "closest-approach range of the range bin (m)",
    },
)
def azimuth_matched_filtering(spectrum: np.ndarray, matched_filter: np.ndarray) -> np.ndarray:
    """Multiply the range-Doppler matrix (rows azimuth frequency, columns range) by its filter.

    Parameters
    ----------
    spectrum : array_like
        2D range-Doppler matrix.
    matched_filter : array_like
        Azimuth matched filter, same shape as ``spectrum``.

    Returns
    -------
    numpy.ndarray
        Same shape as ``spectrum``, complex64.

    Raises
    ------
    ValueError
        If ``spectrum`` is not 2D or ``matched_filter`` has another shape.
    """
    s = np.asarray(spectrum)
    h = np.asarray(matched_filter)
    if s.ndim != 2:
        raise ValueError(f"spectrum must be 2D, got shape {s.shape}.")
    if h.shape != s.shape:
        raise ValueError(
            f"matched_filter must have the shape of the spectrum {s.shape}, got {h.shape}."
        )
    return (s * h).astype(np.complex64, copy=False)
