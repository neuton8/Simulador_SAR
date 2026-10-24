"""Coarse peak search and FFT-interpolated chips around a point target."""

import numpy as np
from scipy.signal import resample

from sar_sim.core.registry import Param, primitive

_SIZE = Param("size", unit="samples", symbol="M")
_FACTOR = Param("factor", unit="", symbol="U")


def _check_chip_args(size: int, factor: int) -> None:
    """Raise ValueError unless ``size >= 4`` and ``factor >= 1``."""
    if size < 4:
        raise ValueError(f"size must be >= 4, got {size}.")
    if factor < 1:
        raise ValueError(f"factor must be >= 1, got {factor}.")


def _check_window(name: str, center: int, size: int, length: int) -> int:
    """Return the chip start index, raising ValueError if the chip does not fit."""
    start = center - size // 2
    if start < 0 or start + size > length:
        raise ValueError(
            f"{name}: chip of size {size} around index {center} does not fit in {length} samples."
        )
    return start


@primitive(
    name="peak_index",
    group="quality",
    equation=r"\mathbf{n}_p = \arg\max_{\mathbf{n}} \left|h[\mathbf{n}]\right|",
    symbols={
        "\\mathbf{n}_p": "coarse peak index",
        "\\mathbf{n}": "sample index",
        "h": "impulse response",
    },
)
def peak_index(x: np.ndarray) -> tuple[int, ...]:
    """Index of the largest magnitude sample.

    Parameters
    ----------
    x : array_like
        Complex or real array of any dimension, at least one element.

    Returns
    -------
    tuple of int
        One index per dimension of ``x``.

    Raises
    ------
    ValueError
        If ``x`` is empty.
    """
    x = np.asarray(x)
    if x.size < 1:
        raise ValueError("x must not be empty.")
    return tuple(int(i) for i in np.unravel_index(np.argmax(np.abs(x)), x.shape))


@primitive(
    name="interpolated_chip",
    group="quality",
    equation=(
        r"\tilde{h} = \mathcal{F}^{-1}_{UM}\left\{Z_U\left(\mathcal{F}_{M}"
        r"\{h[n_p - \lfloor M/2 \rfloor + m]\}\right)\right\}, \quad "
        r"\tilde{t}_m = t_{n_p - \lfloor M/2 \rfloor} + \frac{m\,\Delta t}{U}"
    ),
    symbols={
        "\\tilde{h}": "interpolated chip",
        "\\tilde{t}": "chip coordinates",
        "\\mathcal{F}": "Fourier transform",
        "Z_U": "zero padding of the spectral null to U·M bins",
        "h": "impulse response",
        "n_p": "coarse peak index",
        "M": "chip size (samples)",
        "U": "upsampling factor",
        "m": "chip sample index",
        "t": "fast time (s)",
        "\\Delta t": "sampling period 1/f_s (s)",
    },
    params=[_SIZE, _FACTOR],
)
def interpolated_chip(
    t: np.ndarray, x: np.ndarray, center: int, size: int = 32, factor: int = 16
) -> tuple[np.ndarray, np.ndarray]:
    """Extract a chip around ``center`` and interpolate it by FFT zero padding.

    Parameters
    ----------
    t : array_like
        Uniform 1D axis, same length as ``x``.
    x : array_like
        1D complex signal.
    center : int
        Index of the coarse peak.
    size : int, default 32
        Chip length M in samples, >= 4.
    factor : int, default 16
        Upsampling factor U, >= 1.

    Returns
    -------
    chip_axis : numpy.ndarray
        Shape ``(size * factor,)``, same unit as ``t``.
    chip : numpy.ndarray
        Shape ``(size * factor,)``, complex128.

    Raises
    ------
    ValueError
        If ``size < 4``, ``factor < 1``, ``t`` and ``x`` differ in shape or are not 1D, or the
        chip does not fit in ``x``.
    """
    t = np.asarray(t, dtype=float)
    x = np.asarray(x)
    _check_chip_args(size, factor)
    if t.shape != x.shape or x.ndim != 1:
        raise ValueError(f"t and x must be 1D with equal length, got {t.shape} and {x.shape}.")
    start = _check_window("interpolated_chip", center, size, len(x))
    step = (t[1] - t[0]) / factor
    chip_axis = t[start] + np.arange(size * factor) * step
    return chip_axis, resample(x[start : start + size], size * factor)


@primitive(
    name="interpolated_chip_2d",
    group="quality",
    equation=(
        r"\tilde{h} = \mathcal{F}^{-1}_{UM \times UM}\left\{Z_U\left(\mathcal{F}_{M \times M}"
        r"\{h[\mathbf{n}_p - \lfloor M/2 \rfloor + \mathbf{m}]\}\right)\right\}"
    ),
    symbols={
        "\\tilde{h}": "interpolated chip",
        "\\mathcal{F}": "Fourier transform",
        "Z_U": "zero padding of the spectral null to U·M bins",
        "h": "impulse response",
        "\\mathbf{n}_p": "coarse peak index",
        "\\mathbf{m}": "chip sample index",
        "M": "chip size (samples)",
        "U": "upsampling factor",
    },
    params=[_SIZE, _FACTOR],
)
def interpolated_chip_2d(
    axis0: np.ndarray,
    axis1: np.ndarray,
    image: np.ndarray,
    center: tuple[int, int],
    size: int = 32,
    factor: int = 16,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Square 2D chip around ``center`` interpolated by FFT zero padding on both axes.

    Parameters
    ----------
    axis0, axis1 : array_like
        Uniform 1D axes matching the two dimensions of ``image``.
    image : array_like
        2D complex image.
    center : tuple of int
        Indices of the coarse peak.
    size : int, default 32
        Chip side M in samples, >= 4.
    factor : int, default 16
        Upsampling factor U, >= 1.

    Returns
    -------
    chip_axis0, chip_axis1 : numpy.ndarray
        Shape ``(size * factor,)`` each.
    chip : numpy.ndarray
        Shape ``(size * factor, size * factor)``, complex128.

    Raises
    ------
    ValueError
        If ``size < 4``, ``factor < 1``, the axes do not match ``image``, or the chip does not fit.
    """
    axis0 = np.asarray(axis0, dtype=float)
    axis1 = np.asarray(axis1, dtype=float)
    image = np.asarray(image)
    _check_chip_args(size, factor)
    if image.ndim != 2 or image.shape != (len(axis0), len(axis1)):
        raise ValueError(
            f"image shape {image.shape} must match axes lengths ({len(axis0)}, {len(axis1)})."
        )
    start0 = _check_window("interpolated_chip_2d axis 0", center[0], size, image.shape[0])
    start1 = _check_window("interpolated_chip_2d axis 1", center[1], size, image.shape[1])
    block = image[start0 : start0 + size, start1 : start1 + size]
    up = resample(resample(block, size * factor, axis=0), size * factor, axis=1)
    out0 = axis0[start0] + np.arange(size * factor) * (axis0[1] - axis0[0]) / factor
    out1 = axis1[start1] + np.arange(size * factor) * (axis1[1] - axis1[0]) / factor
    return out0, out1, up


@primitive(
    name="azimuth_demodulation",
    group="quality",
    equation=r"\tilde{s}(\eta_n, \tau) = s(\eta_n, \tau)\,e^{-j2\pi f_{\eta c}\eta_n}",
    symbols={
        "\\tilde{s}": "demodulated (baseband) image rows",
        "s": "focused image",
        "\\eta_n": "slow time of row n (s)",
        "\\tau": "range time (s)",
        "f_{\\eta c}": "Doppler centroid (Hz)",
    },
    params=[Param("doppler_centroid", unit="Hz", symbol="f_{\\eta c}")],
)
def azimuth_demodulation(
    x: np.ndarray, slow_time: np.ndarray, doppler_centroid: float
) -> np.ndarray:
    """Move the azimuth band of image rows to baseband before an FFT interpolation.

    Parameters
    ----------
    x : array_like
        2D complex image, rows = azimuth.
    slow_time : array_like of float
        Slow time of each row in seconds, shape ``(rows,)``.
    doppler_centroid : float
        Doppler centroid f_{eta c} in Hz, finite.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, complex64.

    Raises
    ------
    ValueError
        If ``x`` is not 2D, ``slow_time`` does not have shape ``(rows,)`` or
        ``doppler_centroid`` is not finite.
    """
    x = np.asarray(x)
    t = np.asarray(slow_time, dtype=float)
    if x.ndim != 2:
        raise ValueError(f"x must be 2D, got shape {x.shape}.")
    if t.shape != (x.shape[0],):
        raise ValueError(f"slow_time must have shape ({x.shape[0]},), got {t.shape}.")
    if not np.isfinite(doppler_centroid):
        raise ValueError(f"doppler_centroid must be finite, got {doppler_centroid}.")
    return (x * np.exp(-2j * np.pi * doppler_centroid * t)[:, None]).astype(np.complex64)
