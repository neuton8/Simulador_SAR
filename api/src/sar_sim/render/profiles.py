"""Presentation helpers that turn arrays into small JSON-friendly profiles."""

import numpy as np


def to_list(x: np.ndarray) -> list[float]:
    """Convert an array to a list of Python floats.

    Parameters
    ----------
    x : array_like
        Real array of any shape.

    Returns
    -------
    list of float
        Flattened values.
    """
    return np.asarray(x, dtype=float).ravel().tolist()


def magnitude_db(
    x: np.ndarray, floor_db: float = -120.0, reference: float | None = None
) -> list[float]:
    """Magnitude in dB relative to ``reference`` (the peak by default), clipped at ``floor_db``.

    Parameters
    ----------
    x : array_like
        Real or complex 1D array, at least one element.
    floor_db : float, default -120.0
        Lowest value returned (also used for every sample when the reference is zero).
    reference : float or None, default None
        Magnitude that maps to 0 dB, > 0; ``max|x|`` when None.

    Returns
    -------
    list of float
        ``20 log10(|x| / reference)``, so the peak is 0 dB by default.

    Raises
    ------
    ValueError
        If ``x`` is empty or ``reference <= 0``.
    """
    mag = np.abs(np.asarray(x))
    if mag.size < 1:
        raise ValueError("x must not be empty.")
    if reference is not None and reference <= 0:
        raise ValueError(f"reference must be > 0, got {reference}.")
    ref = mag.max() if reference is None else reference
    if ref == 0:
        return [float(floor_db)] * mag.size
    with np.errstate(divide="ignore"):
        db = 20 * np.log10(mag / ref)
    return np.maximum(db, floor_db).tolist()


def masked_unwrapped_phase(x: np.ndarray, mask: np.ndarray) -> list[float | None]:
    """Unwrapped phase inside ``mask`` and None elsewhere.

    Parameters
    ----------
    x : array_like
        Complex 1D array.
    mask : array_like of bool
        Same shape as ``x``; True where the phase is meaningful.

    Returns
    -------
    list of float or None
        Radians; the unwrap runs over the masked samples only.

    Raises
    ------
    ValueError
        If ``x`` and ``mask`` differ in shape.
    """
    x = np.asarray(x)
    mask = np.asarray(mask, dtype=bool)
    if x.shape != mask.shape:
        raise ValueError(f"x and mask must share a shape, got {x.shape} and {mask.shape}.")
    out: list[float | None] = [None] * x.size
    idx = np.flatnonzero(mask)
    if idx.size:
        for i, value in zip(idx, np.unwrap(np.angle(x[idx])), strict=True):
            out[int(i)] = float(value)
    return out


def wrapped_phase(x: np.ndarray) -> list[float]:
    """Phase of a complex array wrapped to ``(-pi, pi]``.

    Parameters
    ----------
    x : array_like
        Complex array.

    Returns
    -------
    list of float
        Radians.
    """
    return np.angle(np.asarray(x)).ravel().tolist()
