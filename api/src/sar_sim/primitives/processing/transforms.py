"""Zero-padded Fourier transforms along one axis of a 2D matrix, with a shifted frequency axis."""

import math
from contextvars import ContextVar

import numpy as np
import scipy.fft

from sar_sim.core.registry import Param, primitive

_FS = Param("sampling_rate", unit="Hz", symbol="f_s")
_CENTER_BIN = Param("center_bin", unit="", symbol="k_c")

FFT_WORKERS: ContextVar[int] = ContextVar("FFT_WORKERS", default=-1)
"""scipy.fft workers of the current thread: -1 (every core) live, 1 inside chunk threads."""


def _check_axis_args(x: np.ndarray, sampling_rate: float, axis: int) -> None:
    """Raise ValueError unless ``x`` is non-empty, ``axis`` exists and ``sampling_rate > 0``."""
    if x.ndim < 1:
        raise ValueError("The input must have at least one dimension.")
    if x.size < 1:
        raise ValueError("The input must not be empty.")
    if not -x.ndim <= axis < x.ndim:
        raise ValueError(f"axis must lie in [{-x.ndim}, {x.ndim}), got {axis}.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")


def _along(ndim: int, axis: int, s: slice) -> tuple[slice, ...]:
    """Index that applies slice ``s`` along ``axis`` and takes everything along the other axes."""
    index = [slice(None)] * ndim
    index[axis] = s
    return tuple(index)


@primitive(
    name="padded_length",
    group="processing",
    equation=r"N = \min\left\{m \ge 2n : m = 2^{a}3^{b}5^{c}7^{d}11^{e}\right\}",
    symbols={
        "N": "padded length (samples)",
        "n": "samples before padding",
        "m": "candidate length (samples)",
        "a, b, c, d, e": "non-negative integers",
    },
    params=[Param("zero_padding", unit="", description="off returns n unchanged")],
)
def padded_length(num_samples: int, zero_padding: bool) -> int:
    """Length of a zero-padded FFT: the shortest fast length of at least ``2 n``.

    Without padding the correlation of a matched filter wraps around the ends of the line.
    With ``zero_padding`` off the length is returned unchanged.

    Parameters
    ----------
    num_samples : int
        Samples before padding n, >= 1.
    zero_padding : bool
        Pad to a fast length of at least 2 n when True, keep n when False.

    Returns
    -------
    int
        The transform length N.

    Raises
    ------
    ValueError
        If ``num_samples < 1``.
    """
    if num_samples < 1:
        raise ValueError(f"num_samples must be >= 1, got {num_samples}.")
    if not zero_padding:
        return num_samples
    return int(scipy.fft.next_fast_len(2 * num_samples))


@primitive(
    name="frequency_center_bin",
    group="processing",
    equation=r"k_c = \left\lfloor \frac{f_c N}{f_s} + \frac{1}{2} \right\rfloor",
    symbols={
        "k_c": "centre bin",
        "f_c": "centre frequency (Hz)",
        "N": "number of samples",
        "f_s": "sampling rate (Hz)",
    },
    params=[
        Param("center_frequency", unit="Hz", symbol="f_c"),
        _FS,
    ],
)
def frequency_center_bin(center_frequency: float, sampling_rate: float, num_samples: int) -> int:
    """Bin of an N-point shifted frequency axis closest to a centre frequency.

    Parameters
    ----------
    center_frequency : float
        Centre frequency f_c in Hz, finite (negative allowed).
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.
    num_samples : int
        Transform length N, >= 1.

    Returns
    -------
    int
        The centre bin k_c.

    Raises
    ------
    ValueError
        If ``center_frequency`` is not finite, ``sampling_rate <= 0`` or ``num_samples < 1``.
    """
    if not math.isfinite(center_frequency):
        raise ValueError(f"center_frequency must be finite, got {center_frequency}.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    if num_samples < 1:
        raise ValueError(f"num_samples must be >= 1, got {num_samples}.")
    return math.floor(center_frequency * num_samples / sampling_rate + 0.5)


@primitive(
    name="shifted_frequency_axis",
    group="processing",
    equation=r"f_k = \left(k + k_c - \lfloor N/2 \rfloor\right)\frac{f_s}{N}",
    symbols={
        "f_k": "bin frequency (Hz)",
        "k": "bin index",
        "k_c": "centre bin",
        "N": "number of samples",
        "f_s": "sampling rate (Hz)",
    },
    params=[_FS, _CENTER_BIN],
)
def shifted_frequency_axis(num_samples: int, sampling_rate: float, center_bin: int) -> np.ndarray:
    """Frequency of each bin of a transform whose band is centred on bin ``center_bin``.

    Parameters
    ----------
    num_samples : int
        Transform length N, >= 1.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.
    center_bin : int
        Centre bin k_c; 0 gives the usual fftshift axis.

    Returns
    -------
    numpy.ndarray
        Shape (N,), float64, in Hz.

    Raises
    ------
    ValueError
        If ``num_samples < 1`` or ``sampling_rate <= 0``.
    """
    if num_samples < 1:
        raise ValueError(f"num_samples must be >= 1, got {num_samples}.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    return (np.arange(num_samples) + center_bin - num_samples // 2) * sampling_rate / num_samples


@primitive(
    name="fourier_transform_axis",
    group="processing",
    equation=(
        r"G(f_k) = \Delta t \sum_{n=0}^{N-1} g(t_n)\, e^{-j 2\pi f_k t_n}, "
        r"\quad t_n = \frac{n - \lfloor N/2 \rfloor}{f_s}"
    ),
    symbols={
        "G": "spectrum",
        "g": "signal (0 past the input samples)",
        "f_k": "bin frequency (Hz), shifted_frequency_axis",
        "t_n": "sample time (s)",
        "n": "sample index",
        "N": "transform length",
        "\\Delta t": "sampling period 1/f_s (s)",
        "f_s": "sampling rate (Hz)",
    },
    params=[_FS],
)
def fourier_transform_axis(
    x: np.ndarray, sampling_rate: float, axis: int, length: int, center_bin: int = 0
) -> np.ndarray:
    """Centered Fourier transform along one axis, zero-padded to ``length`` samples.

    The input is padded at the end, scaled like the continuous transform (as
    ``fourier_transform``) and the output band is rolled so that bin ``center_bin`` sits at
    the middle of the axis.

    Parameters
    ----------
    x : array_like
        Signal; transformed along ``axis``.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.
    axis : int
        Axis to transform.
    length : int
        Transform length N, >= the size of ``x`` along ``axis``.
    center_bin : int, default 0
        Centre bin k_c of the output band.

    Returns
    -------
    numpy.ndarray
        ``x`` with ``length`` samples along ``axis``, complex64.

    Raises
    ------
    ValueError
        If ``x`` is empty, ``axis`` is out of range, ``sampling_rate <= 0`` or ``length`` is
        smaller than the input.
    """
    x = np.asarray(x)
    _check_axis_args(x, sampling_rate, axis)
    n = x.shape[axis]
    if length < n:
        raise ValueError(f"length must be >= {n}, got {length}.")
    half = length // 2
    shape = list(x.shape)
    shape[axis] = length
    # Zero-padded input already in ifftshift order: sample m sits at index (m - N//2) mod N.
    rotated = np.zeros(shape, dtype=np.complex64)
    head = min(n, half)
    rotated[_along(x.ndim, axis, slice(length - half, length - half + head))] = x[
        _along(x.ndim, axis, slice(0, head))
    ]
    if n > half:
        rotated[_along(x.ndim, axis, slice(0, n - half))] = x[_along(x.ndim, axis, slice(half, n))]
    spectrum = scipy.fft.fft(rotated, axis=axis, workers=FFT_WORKERS.get(), overwrite_x=True)
    # fftshift and the roll by -k_c are one roll by s = (N//2 - k_c) mod N, scaled on the way.
    s = (half - center_bin) % length
    out = np.empty(shape, dtype=np.complex64)
    np.divide(
        spectrum[_along(x.ndim, axis, slice(length - s, length))],
        sampling_rate,
        out=out[_along(x.ndim, axis, slice(0, s))],
    )
    np.divide(
        spectrum[_along(x.ndim, axis, slice(0, length - s))],
        sampling_rate,
        out=out[_along(x.ndim, axis, slice(s, length))],
    )
    return out


@primitive(
    name="inverse_fourier_transform_axis",
    group="processing",
    equation=(
        r"g(t_n) = \Delta f \sum_{k=0}^{N-1} G(f_k)\, e^{j 2\pi f_k t_n}, "
        r"\quad n < n_{out}, \quad \Delta f = \frac{f_s}{N}"
    ),
    symbols={
        "g": "signal",
        "G": "spectrum",
        "f_k": "bin frequency (Hz), shifted_frequency_axis",
        "t_n": "sample time (s)",
        "n": "sample index",
        "n_{out}": "samples kept",
        "N": "transform length",
        "\\Delta f": "bin spacing (Hz)",
        "f_s": "sampling rate (Hz)",
    },
    params=[_FS],
)
def inverse_fourier_transform_axis(
    spectrum: np.ndarray, sampling_rate: float, axis: int, length: int, center_bin: int = 0
) -> np.ndarray:
    """Inverse of :func:`fourier_transform_axis`, keeping the first ``length`` samples.

    Parameters
    ----------
    spectrum : array_like
        Shifted spectrum; transformed along ``axis``.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.
    axis : int
        Axis to transform.
    length : int
        Samples to keep, in ``[1, N]`` with N the size of ``spectrum`` along ``axis``.
    center_bin : int, default 0
        Centre bin k_c used by the forward transform.

    Returns
    -------
    numpy.ndarray
        ``spectrum`` with ``length`` samples along ``axis``, complex64.

    Raises
    ------
    ValueError
        If ``spectrum`` is empty, ``axis`` is out of range, ``sampling_rate <= 0`` or
        ``length`` is not in ``[1, N]``.
    """
    spectrum = np.asarray(spectrum)
    _check_axis_args(spectrum, sampling_rate, axis)
    n = spectrum.shape[axis]
    if not 1 <= length <= n:
        raise ValueError(f"length must lie in [1, {n}], got {length}.")
    half = n // 2
    # The roll by k_c and ifftshift are one roll by s = (k_c - N//2) mod N.
    s = (center_bin - half) % n
    rotated = np.empty(spectrum.shape, dtype=np.result_type(spectrum.dtype, np.complex64))
    rotated[_along(spectrum.ndim, axis, slice(0, s))] = spectrum[
        _along(spectrum.ndim, axis, slice(n - s, n))
    ]
    rotated[_along(spectrum.ndim, axis, slice(s, n))] = spectrum[
        _along(spectrum.ndim, axis, slice(0, n - s))
    ]
    signal = scipy.fft.ifft(rotated, axis=axis, workers=FFT_WORKERS.get(), overwrite_x=True)
    # fftshift, then keep the first `length` samples: output i reads signal[(i - N//2) mod N].
    shape = list(spectrum.shape)
    shape[axis] = length
    out = np.empty(shape, dtype=np.complex64)
    head = min(length, half)
    np.multiply(
        signal[_along(spectrum.ndim, axis, slice(n - half, n - half + head))],
        sampling_rate,
        out=out[_along(spectrum.ndim, axis, slice(0, head))],
    )
    if length > half:
        np.multiply(
            signal[_along(spectrum.ndim, axis, slice(0, length - half))],
            sampling_rate,
            out=out[_along(spectrum.ndim, axis, slice(half, length))],
        )
    return out
