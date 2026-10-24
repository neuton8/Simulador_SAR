"""Turn 2D arrays into small grayscale PNG views (data URLs)."""

import base64
import math
import struct
import zlib

import numpy as np

MAX_IMAGE_PIXELS = 1024
DYNAMIC_RANGE_DB = 50.0


def clamp_view(
    num_rows: int, num_cols: int, view: tuple[int, int, int, int] | None
) -> tuple[int, int, int, int]:
    """Clip a sample window to an array.

    Parameters
    ----------
    num_rows, num_cols : int
        Array size, >= 1.
    view : tuple of int or None
        ``(row_start, row_count, col_start, col_count)``; None selects the whole array.

    Returns
    -------
    tuple of int
        The window clipped to the array: starts inside it, counts >= 1 that fit.
    """
    if view is None:
        return 0, num_rows, 0, num_cols
    row_start, row_count, col_start, col_count = view
    row_start = min(row_start, num_rows - 1)
    col_start = min(col_start, num_cols - 1)
    row_count = max(1, min(row_count, num_rows - row_start))
    col_count = max(1, min(col_count, num_cols - col_start))
    return row_start, row_count, col_start, col_count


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


def block_max(x: np.ndarray, row_stride: int, col_stride: int) -> np.ndarray:
    """Maximum of each ``row_stride`` x ``col_stride`` block, so decimation keeps the peaks.

    The array is padded at the edges by repeating its border samples.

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
    rows, cols = x.shape
    padded = np.pad(x, ((0, -rows % row_stride), (0, -cols % col_stride)), mode="edge")
    return padded.reshape(
        padded.shape[0] // row_stride, row_stride, padded.shape[1] // col_stride, col_stride
    ).max(axis=(1, 3))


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


def png_data_url(pixels: np.ndarray) -> str:
    """Grayscale PNG of ``pixels`` as a ``data:image/png;base64,...`` URL."""
    return "data:image/png;base64," + base64.b64encode(encode_png_gray(pixels)).decode("ascii")
