"""Smoothing windows on a support of given length centered at zero."""

import numpy as np
from scipy.special import i0

from sar_sim.core.registry import Param, primitive

WINDOWS: tuple[str, ...] = ("rectangular", "kaiser", "hamming", "hann", "taylor")

_RECT = "1 on [-1/2, 1/2), 0 elsewhere"


def _prepare(x: np.ndarray, length: float) -> tuple[np.ndarray, np.ndarray]:
    """Return ``x`` as float and its support mask, raising ValueError if ``length <= 0``."""
    x = np.asarray(x, dtype=float)
    if length <= 0:
        raise ValueError(f"length must be > 0, got {length}.")
    return x, (x >= -length / 2) & (x < length / 2)


@primitive(
    name="rectangular_window",
    group="signal",
    equation=r"w(x) = \mathrm{rect}\left(\frac{x}{L}\right)",
    symbols={
        "w": "window weight",
        "x": "window coordinate (s or Hz)",
        "L": "window support length (unit of x)",
        "\\mathrm{rect}": _RECT,
    },
)
def rectangular_window(x: np.ndarray, length: float) -> np.ndarray:
    """Rectangular window (no weighting).

    Parameters
    ----------
    x : array_like
        Window coordinate, in seconds or Hz.
    length : float
        Support length L in the unit of ``x``, > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, float64.

    Raises
    ------
    ValueError
        If ``length <= 0``.
    """
    x, mask = _prepare(x, length)
    return mask.astype(float)


@primitive(
    name="kaiser_window",
    group="signal",
    equation=(
        r"w(x) = \frac{I_0\left(\beta\sqrt{1 - (2x/L)^{2}}\right)}{I_0(\beta)}"
        r"\,\mathrm{rect}\left(\frac{x}{L}\right)"
    ),
    symbols={
        "w": "window weight",
        "x": "window coordinate (s or Hz)",
        "L": "window support length (unit of x)",
        "I_0": "modified Bessel function, first kind, order 0",
        "\\beta": "Kaiser roll-off",
        "\\mathrm{rect}": _RECT,
    },
    params=[Param("beta", unit="", symbol="\\beta")],
)
def kaiser_window(x: np.ndarray, length: float, beta: float) -> np.ndarray:
    """Kaiser window; ``beta = 0`` is rectangular, ``beta = 2.5`` gives PSLR of about -21 dB.

    Parameters
    ----------
    x : array_like
        Window coordinate, in seconds or Hz.
    length : float
        Support length L in the unit of ``x``, > 0.
    beta : float
        Roll-off parameter, >= 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, float64.

    Raises
    ------
    ValueError
        If ``length <= 0`` or ``beta < 0``.
    """
    x, mask = _prepare(x, length)
    if beta < 0:
        raise ValueError(f"beta must be >= 0, got {beta}.")
    u = 2 * x / length
    value = i0(beta * np.sqrt(np.clip(1 - u**2, 0.0, None))) / i0(beta)
    return np.where(mask, value, 0.0)


@primitive(
    name="hamming_window",
    group="signal",
    equation=(
        r"w(x) = \left[0.54 + 0.46\cos\left(\frac{2\pi x}{L}\right)\right]"
        r"\mathrm{rect}\left(\frac{x}{L}\right)"
    ),
    symbols={
        "w": "window weight",
        "x": "window coordinate (s or Hz)",
        "L": "window support length (unit of x)",
        "\\mathrm{rect}": _RECT,
    },
)
def hamming_window(x: np.ndarray, length: float) -> np.ndarray:
    """Hamming window.

    Parameters
    ----------
    x : array_like
        Window coordinate, in seconds or Hz.
    length : float
        Support length L in the unit of ``x``, > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, float64.

    Raises
    ------
    ValueError
        If ``length <= 0``.
    """
    x, mask = _prepare(x, length)
    return np.where(mask, 0.54 + 0.46 * np.cos(2 * np.pi * x / length), 0.0)


@primitive(
    name="hann_window",
    group="signal",
    equation=(
        r"w(x) = \left[0.5 + 0.5\cos\left(\frac{2\pi x}{L}\right)\right]"
        r"\mathrm{rect}\left(\frac{x}{L}\right)"
    ),
    symbols={
        "w": "window weight",
        "x": "window coordinate (s or Hz)",
        "L": "window support length (unit of x)",
        "\\mathrm{rect}": _RECT,
    },
)
def hann_window(x: np.ndarray, length: float) -> np.ndarray:
    """Hann window.

    Parameters
    ----------
    x : array_like
        Window coordinate, in seconds or Hz.
    length : float
        Support length L in the unit of ``x``, > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, float64.

    Raises
    ------
    ValueError
        If ``length <= 0``.
    """
    x, mask = _prepare(x, length)
    return np.where(mask, 0.5 + 0.5 * np.cos(2 * np.pi * x / length), 0.0)


@primitive(
    name="taylor_window",
    group="signal",
    equation=(
        r"\begin{aligned}"
        r"w(x) &= \frac{1 + 2\sum_{m=1}^{\bar{n}-1} F_m \cos\left(\frac{2\pi m x}{L}\right)}"
        r"{1 + 2\sum_{m=1}^{\bar{n}-1} F_m}\,\mathrm{rect}\left(\frac{x}{L}\right) \\"
        r"F_m &= \frac{(-1)^{m+1}}{2}\,\frac{\prod_{n=1}^{\bar{n}-1}\left[1 - \frac{m^{2}}"
        r"{\sigma^{2}\left(A^{2} + (n - 1/2)^{2}\right)}\right]}{\prod_{n=1,\,n \neq m}^{\bar{n}-1}"
        r"\left[1 - \frac{m^{2}}{n^{2}}\right]} \\"
        r"A &= \frac{1}{\pi}\cosh^{-1}\left(10^{\mathrm{SLL}/20}\right), \quad "
        r"\sigma^{2} = \frac{\bar{n}^{2}}{A^{2} + (\bar{n} - 1/2)^{2}}"
        r"\end{aligned}"
    ),
    symbols={
        "w": "window weight",
        "x": "window coordinate (s or Hz)",
        "L": "window support length (unit of x)",
        "\\bar{n}": "Taylor nbar",
        "\\mathrm{SLL}": "Taylor sidelobe level (dB below peak)",
        "m": "summation and product index",
        "n": "product index",
        "F_m": "Taylor coefficient",
        "A": "Taylor coefficient",
        "\\sigma": "Taylor coefficient",
        "\\mathrm{rect}": _RECT,
    },
    params=[
        Param("nbar", unit="", symbol="\\bar{n}"),
        Param("sidelobe_level", unit="dB", symbol="\\mathrm{SLL}"),
    ],
)
def taylor_window(
    x: np.ndarray, length: float, nbar: int = 4, sidelobe_level: float = 30.0
) -> np.ndarray:
    """Taylor window with near-constant sidelobes, normalised to 1 at ``x = 0``.

    Parameters
    ----------
    x : array_like
        Window coordinate, in seconds or Hz.
    length : float
        Support length L in the unit of ``x``, > 0.
    nbar : int, default 4
        Number of nearly constant sidelobes, >= 1.
    sidelobe_level : float, default 30.0
        Sidelobe level in dB below the main lobe, > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, float64.

    Raises
    ------
    ValueError
        If ``length <= 0``, ``nbar < 1`` or ``sidelobe_level <= 0``.
    """
    x, mask = _prepare(x, length)
    if nbar < 1:
        raise ValueError(f"nbar must be >= 1, got {nbar}.")
    if sidelobe_level <= 0:
        raise ValueError(f"sidelobe_level must be > 0, got {sidelobe_level}.")
    a = np.arccosh(10 ** (sidelobe_level / 20)) / np.pi
    s2 = nbar**2 / (a**2 + (nbar - 0.5) ** 2)
    ms = np.arange(1, nbar)
    coeffs = np.empty(ms.size)
    for i, m in enumerate(ms):
        num = np.prod(1 - m**2 / (s2 * (a**2 + (ms - 0.5) ** 2)))
        den = np.prod(1 - m**2 / ms[ms != m] ** 2)
        coeffs[i] = (-1) ** (m + 1) * num / (2 * den)
    cos_terms = np.cos(2 * np.pi * ms[:, None] * x[None, :] / length) if ms.size else 0.0
    shape = 1 + 2 * np.sum(coeffs[:, None] * cos_terms, axis=0) if ms.size else np.ones_like(x)
    return np.where(mask, shape / (1 + 2 * coeffs.sum()), 0.0)


def evaluate_window(
    window: str,
    x: np.ndarray,
    length: float,
    *,
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
) -> np.ndarray:
    """Evaluate a window by name; helper, not a primitive.

    Parameters
    ----------
    window : str
        One of ``WINDOWS``.
    x : array_like
        Window coordinate, in seconds or Hz.
    length : float
        Support length L in the unit of ``x``, > 0.
    kaiser_beta : float, default 2.5
        Kaiser roll-off, used only for ``"kaiser"``.
    taylor_nbar : int, default 4
        Taylor nbar, used only for ``"taylor"``.
    taylor_sidelobe_level : float, default 30.0
        Taylor sidelobe level in dB, used only for ``"taylor"``.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, float64.

    Raises
    ------
    ValueError
        If ``window`` is not in ``WINDOWS``, or the chosen window rejects its arguments.
    """
    if window == "rectangular":
        return rectangular_window(x, length)
    if window == "kaiser":
        return kaiser_window(x, length, kaiser_beta)
    if window == "hamming":
        return hamming_window(x, length)
    if window == "hann":
        return hann_window(x, length)
    if window == "taylor":
        return taylor_window(x, length, taylor_nbar, taylor_sidelobe_level)
    raise ValueError(f"window must be one of {WINDOWS}, got {window!r}.")
