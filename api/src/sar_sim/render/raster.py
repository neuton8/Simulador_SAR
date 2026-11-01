"""Turn 2D arrays into small grayscale or colormapped PNG views (data URLs)."""

import base64
import math
import struct
import zlib
from typing import Literal

import numpy as np

MAX_IMAGE_PIXELS = 1024
DYNAMIC_RANGE_DB = 40.0


def decimation_stride(count: int, max_pixels: int = MAX_IMAGE_PIXELS) -> int:
    """Smallest stride that brings ``count`` samples to at most ``max_pixels``.

    Raises
    ------
    ValueError
        If ``count < 1`` or ``max_pixels < 1``.
    """
    if count < 1:
        raise ValueError(f"count must be >= 1, got {count}.")
    if max_pixels < 1:
        raise ValueError(f"max_pixels must be >= 1, got {max_pixels}.")
    return math.ceil(count / max_pixels)


def to_gray(x: np.ndarray, lo: float, hi: float) -> np.ndarray:
    """Map ``[lo, hi]`` linearly to 0..255 (values outside are clipped).

    Raises
    ------
    ValueError
        If ``hi <= lo``.
    """
    if hi <= lo:
        raise ValueError(f"hi must be > lo, got lo={lo}, hi={hi}.")
    scaled = np.clip((np.asarray(x, dtype=float) - lo) / (hi - lo), 0.0, 1.0)
    return np.round(255 * scaled).astype(np.uint8)


def _runs_max(x: np.ndarray, stride: int, axis: int) -> np.ndarray:
    """Maximum of each run of ``stride`` samples along ``axis`` of a 2D array; the last run may
    be shorter."""
    index = [slice(None), slice(None)]
    index[axis] = slice(0, None, stride)
    out = x[tuple(index)].copy()
    for offset in range(1, stride):
        index[axis] = slice(offset, None, stride)
        part = x[tuple(index)]
        index[axis] = slice(0, part.shape[axis])
        head = out[tuple(index)]
        np.maximum(head, part, out=head)
    return out


def block_max(x: np.ndarray, row_stride: int, col_stride: int) -> np.ndarray:
    """Maximum of each ``row_stride`` x ``col_stride`` block, so decimation keeps the peaks.

    The last block along each axis may be shorter, which equals padding the edges by repeating
    the border samples.

    Raises
    ------
    ValueError
        If ``x`` is not 2D or is empty, or a stride is < 1.
    """
    x = np.asarray(x)
    if x.ndim != 2 or x.size < 1:
        raise ValueError(f"x must be a non-empty 2D array, got shape {x.shape}.")
    if row_stride < 1 or col_stride < 1:
        raise ValueError(f"Strides must be >= 1, got {row_stride} and {col_stride}.")
    return _runs_max(_runs_max(x, col_stride, 1), row_stride, 0)


def _band_axis(x: np.ndarray) -> int:
    """Axis along which a 2D array is cut into bands: 1 for a Fortran-ordered array (its
    columns are contiguous), else 0 (C-ordered or in-memory)."""
    return 1 if x.flags.f_contiguous and not x.flags.c_contiguous else 0


def abs_max(
    x: np.ndarray,
    part: Literal["magnitude", "real"] = "magnitude",
    band_samples: int = 2**22,
) -> float:
    """Max of ``|x|`` (or ``|Re x|``) read band by band along the contiguous axis.

    A memmap is read once and in contiguous runs, and only a band is held in memory.

    Raises
    ------
    ValueError
        If ``x`` is not 2D or is empty, or ``band_samples < 1``.
    """
    x = np.asarray(x)
    if x.ndim != 2 or x.size < 1:
        raise ValueError(f"x must be a non-empty 2D array, got shape {x.shape}.")
    if band_samples < 1:
        raise ValueError(f"band_samples must be >= 1, got {band_samples}.")
    axis = _band_axis(x)
    step = max(1, band_samples // x.shape[1 - axis])
    peak = 0.0
    for start in range(0, x.shape[axis], step):
        band = x[start : start + step] if axis == 0 else x[:, start : start + step]
        values = band.real if part == "real" else band
        peak = max(peak, float(np.abs(values).max()))
    return peak


def block_max_bands(
    x: np.ndarray, row_stride: int, col_stride: int, band_samples: int = 2**22
) -> np.ndarray:
    """``block_max(np.abs(x), row_stride, col_stride)`` computed on bands of whole stride runs.

    Bands are rows (multiples of ``row_stride``) for a C-ordered or in-memory array, columns
    (multiples of ``col_stride``) for a Fortran-ordered one, so a memmap is read once and
    contiguously; equal to ``block_max`` on the whole array.

    Raises
    ------
    ValueError
        If ``x`` is not 2D or is empty, a stride is < 1 or ``band_samples < 1``.
    """
    x = np.asarray(x)
    if x.ndim != 2 or x.size < 1:
        raise ValueError(f"x must be a non-empty 2D array, got shape {x.shape}.")
    if row_stride < 1 or col_stride < 1:
        raise ValueError(f"Strides must be >= 1, got {row_stride} and {col_stride}.")
    if band_samples < 1:
        raise ValueError(f"band_samples must be >= 1, got {band_samples}.")
    axis = _band_axis(x)
    stride = (row_stride, col_stride)[axis]
    runs = max(1, band_samples // (x.shape[1 - axis] * stride))
    step = runs * stride
    bands = []
    for start in range(0, x.shape[axis], step):
        band = x[start : start + step] if axis == 0 else x[:, start : start + step]
        bands.append(block_max(np.abs(band), row_stride, col_stride))
    return np.concatenate(bands, axis=axis)


def db_gray(
    magnitude: np.ndarray, peak: float, dynamic_range_db: float = DYNAMIC_RANGE_DB
) -> np.ndarray:
    """Map ``20 log10(magnitude / peak)`` from ``-dynamic_range_db`` .. 0 dB to 0..255.

    A non-positive ``peak`` gives an all-black image.

    Raises
    ------
    ValueError
        If ``dynamic_range_db <= 0``.
    """
    if dynamic_range_db <= 0:
        raise ValueError(f"dynamic_range_db must be > 0, got {dynamic_range_db}.")
    magnitude = np.asarray(magnitude, dtype=float)
    if peak <= 0:
        return np.zeros(magnitude.shape, dtype=np.uint8)
    with np.errstate(divide="ignore"):
        db = 20 * np.log10(magnitude / peak)
    return to_gray(db, -dynamic_range_db, 0.0)


def apply_colormap(gray: np.ndarray, lut: np.ndarray) -> np.ndarray:
    """RGB image (H, W, 3) uint8: each 0..255 level of ``gray`` mapped through ``lut``.

    Raises
    ------
    ValueError
        Unless ``gray`` is 2D uint8 and ``lut`` is (256, 3) uint8.
    """
    gray = np.asarray(gray)
    lut = np.asarray(lut)
    if gray.ndim != 2 or gray.dtype != np.uint8:
        raise ValueError("gray must be a 2D uint8 array.")
    if lut.shape != (256, 3) or lut.dtype != np.uint8:
        raise ValueError("lut must be a (256, 3) uint8 array.")
    return lut[gray]


def _chunk(kind: bytes, payload: bytes) -> bytes:
    """One PNG chunk: length, type, payload and CRC."""
    return (
        struct.pack(">I", len(payload))
        + kind
        + payload
        + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
    )


def encode_png_gray(pixels: np.ndarray) -> bytes:
    """Encode a 2D uint8 array as an 8-bit grayscale PNG.

    Raises
    ------
    ValueError
        Unless ``pixels`` is 2D uint8 with both sides >= 1.
    """
    pixels = np.asarray(pixels)
    if pixels.ndim != 2 or pixels.dtype != np.uint8:
        raise ValueError("pixels must be a 2D uint8 array.")
    height, width = pixels.shape
    if height < 1 or width < 1:
        raise ValueError(f"pixels must not be empty, got shape {pixels.shape}.")
    rows = np.concatenate([np.zeros((height, 1), dtype=np.uint8), pixels], axis=1)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(rows.tobytes(), 6))
        + _chunk(b"IEND", b"")
    )


def encode_png_rgb(pixels: np.ndarray) -> bytes:
    """Encode an (H, W, 3) uint8 array as an 8-bit truecolour PNG (colour type 2).

    Raises
    ------
    ValueError
        Unless ``pixels`` is (H, W, 3) uint8 with H, W >= 1.
    """
    pixels = np.asarray(pixels)
    if pixels.ndim != 3 or pixels.shape[2] != 3 or pixels.dtype != np.uint8:
        raise ValueError("pixels must be an (H, W, 3) uint8 array.")
    height, width, _ = pixels.shape
    if height < 1 or width < 1:
        raise ValueError(f"pixels must not be empty, got shape {pixels.shape}.")
    rows = np.concatenate(
        [np.zeros((height, 1), dtype=np.uint8), pixels.reshape(height, 3 * width)], axis=1
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(rows.tobytes(), 6))
        + _chunk(b"IEND", b"")
    )


def png_data_url(pixels: np.ndarray) -> str:
    """PNG data URL: 2D uint8 -> grayscale, (H, W, 3) uint8 -> truecolour."""
    pixels = np.asarray(pixels)
    png = encode_png_rgb(pixels) if pixels.ndim == 3 else encode_png_gray(pixels)
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")
