"""Phased-array antenna: element positions, tapers, array factor, measured main lobe, metrics."""

import math
import warnings
from collections.abc import Sequence

import numpy as np
from scipy.optimize import brentq, minimize_scalar
from scipy.signal.windows import chebwin

from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive
from sar_sim.primitives.signal.window import evaluate_window

MAX_ARRAY_ELEMENTS = 1024
ARRAY_TAPERS: tuple[str, ...] = (
    "uniform",
    "taylor",
    "chebyshev",
    "kaiser",
    "hamming",
    "hann",
    "custom",
)
_PATTERN_CHUNK = 2**22  # complex values per temporary in array_factor

_WAVELENGTH = Param("wavelength", unit="m", symbol="\\lambda")
_SPACING = Param("spacing", unit="m", symbol="d")
_NUM_ELEMENTS = Param("num_elements", unit="", symbol="N")


def _check_num_elements(num_elements: int) -> None:
    """Raise ValueError unless ``num_elements`` is an integer in [1, MAX_ARRAY_ELEMENTS]."""
    if not isinstance(num_elements, int | np.integer):
        raise ValueError(f"num_elements must be an integer, got {num_elements!r}.")
    if not 1 <= num_elements <= MAX_ARRAY_ELEMENTS:
        raise ValueError(f"num_elements must be in [1, {MAX_ARRAY_ELEMENTS}], got {num_elements}.")


def _check_weights(weights: np.ndarray) -> None:
    """Raise ValueError unless ``weights`` are finite, >= 0 and sum to a positive value."""
    if not np.all(np.isfinite(weights)):
        raise ValueError("weights must be finite.")
    if np.any(weights < 0):
        raise ValueError("weights must be >= 0.")
    if not weights.sum() > 0:
        raise ValueError(f"weights must have a positive sum, got {weights.sum()}.")


@primitive(
    name="element_positions",
    group="echo",
    equation=r"x_m = \left(m - \frac{N-1}{2}\right) d,\quad m = 0, \dots, N-1",
    symbols={
        "x_m": "position of element m along the array, centred on the aperture (m)",
        "m": "element index",
        "N": "number of elements",
        "d": "element spacing (m)",
    },
    params=[_NUM_ELEMENTS, _SPACING],
)
def element_positions(num_elements: int, spacing: float) -> np.ndarray:
    """Positions of the elements of a uniform linear array, centred on the aperture.

    Parameters
    ----------
    num_elements : int
        Number of elements N, in [1, ``MAX_ARRAY_ELEMENTS``].
    spacing : float
        Element spacing d in meters, > 0 and finite.

    Returns
    -------
    numpy.ndarray
        Positions x_m in meters, shape (N,), float64, symmetric about 0.

    Raises
    ------
    ValueError
        If ``num_elements`` is not an integer in [1, ``MAX_ARRAY_ELEMENTS``], or
        ``spacing <= 0`` or not finite.
    """
    _check_num_elements(num_elements)
    _check_positive("spacing", spacing)
    if not math.isfinite(spacing):
        raise ValueError(f"spacing must be finite, got {spacing}.")
    return (np.arange(int(num_elements), dtype=float) - (int(num_elements) - 1) / 2) * spacing


@primitive(
    name="chebyshev_weights",
    group="echo",
    equation=(
        r"W_k = T_{N-1}\left(x_0 \cos\frac{\pi k}{N}\right),\quad "
        r"x_0 = \cosh\left(\frac{\cosh^{-1} 10^{\mathrm{SLL}/20}}{N-1}\right),\quad "
        r"a_m = \frac{\mathrm{IDFT}\{W_k\}_m}{\max_m \mathrm{IDFT}\{W_k\}_m}"
    ),
    symbols={
        "W_k": "Dolph-Chebyshev spectrum sample k",
        "T_{N-1}": "Chebyshev polynomial of the first kind and degree N-1",
        "x_0": "polynomial scale that sets the sidelobe level",
        "\\mathrm{SLL}": "sidelobe level below the peak (dB)",
        "N": "number of elements",
        "a_m": "amplitude weight of element m, maximum 1",
        "\\mathrm{IDFT}": "inverse discrete Fourier transform",
    },
    params=[_NUM_ELEMENTS, Param("sidelobe_level", unit="dB", symbol="\\mathrm{SLL}")],
)
def chebyshev_weights(num_elements: int, sidelobe_level: float) -> np.ndarray:
    """Dolph-Chebyshev amplitude weights: equal sidelobes at ``sidelobe_level`` dB.

    Parameters
    ----------
    num_elements : int
        Number of elements N, in [1, ``MAX_ARRAY_ELEMENTS``].
    sidelobe_level : float
        Sidelobe level below the peak in dB, > 0.

    Returns
    -------
    numpy.ndarray
        Weights a_m, shape (N,), float64, symmetric, maximum 1.

    Raises
    ------
    ValueError
        If ``num_elements`` is outside [1, ``MAX_ARRAY_ELEMENTS``] or ``sidelobe_level <= 0``.
    """
    _check_num_elements(num_elements)
    _check_positive("sidelobe_level", sidelobe_level)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)  # chebwin warns below 45 dB
        w = chebwin(int(num_elements), at=sidelobe_level)
    return w / w.max()


def array_weights(
    taper: str,
    num_elements: int,
    spacing: float,
    *,
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    sidelobe_level: float = 30.0,
    weights: Sequence[float] | None = None,
) -> np.ndarray:
    """Amplitude weights of one array plane by taper name; helper, not a primitive.

    The window families are evaluated at the element positions with a support equal to the
    aperture ``N d``; ``"uniform"`` is the rectangular window.

    Parameters
    ----------
    taper : str
        One of ``ARRAY_TAPERS``.
    num_elements : int
        Number of elements N, in [1, ``MAX_ARRAY_ELEMENTS``].
    spacing : float
        Element spacing d in meters, > 0.
    kaiser_beta : float, default 2.5
        Kaiser roll-off, used only for ``"kaiser"``.
    taylor_nbar : int, default 4
        Taylor nbar, used only for ``"taylor"``.
    sidelobe_level : float, default 30.0
        Sidelobe level in dB, used by ``"taylor"`` and ``"chebyshev"``.
    weights : sequence of float, optional
        The N weights, required by ``"custom"`` and rejected by every other taper.

    Returns
    -------
    numpy.ndarray
        Weights a_m, shape (N,), float64, >= 0, normalised so the maximum is 1.

    Raises
    ------
    ValueError
        If ``taper`` is unknown; ``"custom"`` has no ``weights``; ``weights`` is given with
        another taper; ``len(weights) != num_elements``; a weight is negative or not finite;
        ``max(weights) <= 0``; or the arguments of the taper are invalid.
    """
    if taper not in ARRAY_TAPERS:
        raise ValueError(f"taper must be one of {ARRAY_TAPERS}, got {taper!r}.")
    if taper == "custom" and weights is None:
        raise ValueError("The 'custom' taper needs weights.")
    if taper != "custom" and weights is not None:
        raise ValueError(f"weights are only used with the 'custom' taper, not {taper!r}.")
    if taper == "custom":
        w = np.asarray(weights, dtype=float)
        if w.shape != (num_elements,):
            raise ValueError(f"weights must hold num_elements = {num_elements} values.")
    elif taper == "chebyshev":
        w = chebyshev_weights(num_elements, sidelobe_level)
    else:
        x = element_positions(num_elements, spacing)
        w = evaluate_window(
            "rectangular" if taper == "uniform" else taper,
            x,
            num_elements * spacing,
            kaiser_beta=kaiser_beta,
            taylor_nbar=taylor_nbar,
            taylor_sidelobe_level=sidelobe_level,
        )
    _check_weights(w)
    return w / w.max()


@primitive(
    name="array_factor",
    group="echo",
    equation=(
        r"AF(u) = \frac{\sum_{m} a_m\, e^{j 2\pi x_m u/\lambda}}{\sum_m a_m},\quad u = \sin\theta"
    ),
    symbols={
        "AF": "array factor (complex, 1 at u = 0)",
        "u": "direction sine, sin(theta)",
        "\\theta": "angle from the array normal (rad)",
        "a_m": "amplitude weight of element m",
        "x_m": "position of element m (m)",
        "\\lambda": "wavelength (m)",
    },
    params=[_WAVELENGTH],
)
def array_factor(
    sine: np.ndarray | float,
    positions: np.ndarray,
    weights: np.ndarray,
    wavelength: float,
) -> np.ndarray:
    """Complex array factor of a linear array of isotropic elements.

    The sum is evaluated in chunks so the temporary matrix stays bounded.

    Parameters
    ----------
    sine : array_like of float
        Direction sine u = sin(theta), any shape.
    positions : numpy.ndarray
        Element positions x_m in meters, shape (N,).
    weights : numpy.ndarray
        Real amplitude weights a_m >= 0, shape (N,), positive sum.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    numpy.ndarray
        AF(u), same shape as ``sine``, complex128.

    Raises
    ------
    ValueError
        If ``positions`` is not 1D or is empty, ``weights`` has another shape, a weight is
        negative or not finite, ``weights.sum() <= 0`` or ``wavelength <= 0``.
    """
    u = np.asarray(sine, dtype=float)
    positions = np.asarray(positions, dtype=float)
    weights = np.asarray(weights, dtype=float)
    if positions.ndim != 1 or positions.size == 0:
        raise ValueError(f"positions must be a non-empty 1D array, got shape {positions.shape}.")
    if weights.shape != positions.shape:
        raise ValueError(
            f"weights shape {weights.shape} must match positions shape {positions.shape}."
        )
    _check_weights(weights)
    _check_positive("wavelength", wavelength)
    flat = u.reshape(-1)
    out = np.empty(flat.shape, dtype=complex)
    step = max(1, _PATTERN_CHUNK // positions.size)
    k = 2 * math.pi / wavelength
    for start in range(0, flat.size, step):
        stop = start + step
        out[start:stop] = np.exp(1j * k * np.outer(flat[start:stop], positions)) @ weights
    return (out / weights.sum()).reshape(u.shape)


@primitive(
    name="element_factor",
    group="echo",
    equation=r"EF(u) = \mathrm{sinc}\left(\frac{d\,u}{\lambda}\right)",
    symbols={
        "EF": "element factor of a uniform element of width d",
        "u": "direction sine, sin(theta)",
        "d": "element width, equal to the spacing (m)",
        "\\lambda": "wavelength (m)",
        "\\mathrm{sinc}": "sin(pi x) / (pi x)",
    },
    params=[_SPACING, _WAVELENGTH],
)
def element_factor(sine: np.ndarray | float, spacing: float, wavelength: float) -> np.ndarray:
    """Element factor of a uniform aperture of width ``spacing``.

    Parameters
    ----------
    sine : array_like of float
        Direction sine u = sin(theta), any shape.
    spacing : float
        Element width d in meters, > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    numpy.ndarray
        EF(u), same shape as ``sine``, float64, 1 at u = 0.

    Raises
    ------
    ValueError
        If ``spacing <= 0`` or ``wavelength <= 0``.
    """
    u = np.asarray(sine, dtype=float)
    _check_positive("spacing", spacing)
    _check_positive("wavelength", wavelength)
    return np.sinc(spacing * u / wavelength)


@primitive(
    name="array_pattern",
    group="echo",
    equation=r"p(\theta) = \left|AF(\sin\theta)\, EF(\sin\theta)\right|",
    symbols={
        "p": "one-way pattern amplitude, 1 at the beam centre",
        "\\theta": "angle from the array normal (rad)",
        "AF": "array factor",
        "EF": "element factor",
        "d": "element width, equal to the spacing (m)",
        "\\lambda": "wavelength (m)",
    },
    params=[_SPACING, _WAVELENGTH],
)
def array_pattern(
    angle: np.ndarray | float,
    positions: np.ndarray,
    weights: np.ndarray,
    spacing: float,
    wavelength: float,
) -> np.ndarray:
    """One-way amplitude pattern of the array, with its sidelobes.

    Parameters
    ----------
    angle : array_like of float
        Angle theta from the beam centre in radians, ``abs(angle) <= pi/2``, any shape.
    positions : numpy.ndarray
        Element positions x_m in meters, shape (N,).
    weights : numpy.ndarray
        Real amplitude weights a_m >= 0, shape (N,).
    spacing : float
        Element width d in meters, > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    numpy.ndarray
        Pattern amplitude p >= 0, same shape as ``angle``, float64, 1 at angle 0.

    Raises
    ------
    ValueError
        If any ``abs(angle)`` exceeds pi/2, or the arguments of ``array_factor`` or
        ``element_factor`` are invalid.
    """
    angle = np.asarray(angle, dtype=float)
    if np.any(np.abs(angle) > math.pi / 2 + 1e-12):
        raise ValueError("angle must satisfy abs(angle) <= pi/2.")
    u = np.sin(angle)
    ef = element_factor(u, spacing, wavelength)
    return np.abs(array_factor(u, positions, weights, wavelength) * ef)


@primitive(
    name="array_beam_pattern",
    group="echo",
    equation=(
        r"p_{ml}(\theta) = \begin{cases} p(\theta) & |\theta| < \theta_s \\ "
        r"0 & \text{otherwise} \end{cases}"
    ),
    symbols={
        "p_{ml}": "main-lobe pattern used in the echo",
        "p": "one-way array pattern",
        "\\theta": "angle from the beam centre (rad)",
        "\\theta_s": "edge of the main lobe, the first minimum (rad)",
        "d": "element width, equal to the spacing (m)",
        "\\lambda": "wavelength (m)",
    },
    params=[
        _SPACING,
        _WAVELENGTH,
        Param("support", unit="rad", symbol="\\theta_s"),
    ],
)
def array_beam_pattern(
    angle: np.ndarray | float,
    positions: np.ndarray,
    weights: np.ndarray,
    spacing: float,
    wavelength: float,
    support: float,
) -> np.ndarray:
    """Main lobe of the array pattern, zero from the support angle outwards.

    Parameters
    ----------
    angle : array_like of float
        Angle theta from the beam centre in radians, any shape.
    positions : numpy.ndarray
        Element positions x_m in meters, shape (N,).
    weights : numpy.ndarray
        Real amplitude weights a_m >= 0, shape (N,).
    spacing : float
        Element width d in meters, > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.
    support : float
        Main-lobe half width theta_s in radians, in (0, pi/2].

    Returns
    -------
    numpy.ndarray
        Pattern amplitude in [0, 1], same shape as ``angle``, float64.

    Raises
    ------
    ValueError
        If ``support`` is outside (0, pi/2] or the arguments of ``array_pattern`` are invalid.
    """
    angle = np.asarray(angle, dtype=float)
    if not 0 < support <= math.pi / 2:
        raise ValueError(f"support must be in (0, pi/2] rad, got {support}.")
    out = np.zeros(angle.shape)
    inside = np.abs(angle) < support
    out[inside] = array_pattern(angle[inside], positions, weights, spacing, wavelength)
    return out


@primitive(
    name="array_main_lobe",
    group="echo",
    equation=(
        r"p(\arcsin u_3) = \tfrac{1}{\sqrt{2}},\ \theta_{3dB} = 2\arcsin u_3;\quad "
        r"u_0 = \min\{u > 0 : p'(\arcsin u) = 0\},\ \theta_s = \arcsin u_0"
    ),
    symbols={
        "p": "one-way array pattern",
        "u_3": "direction sine of the half-power point",
        "\\theta_{3dB}": "one-way half-power beamwidth (rad)",
        "u_0": "direction sine of the first minimum",
        "\\theta_s": "angle of the first minimum, the main-lobe edge (rad)",
        "d": "element width, equal to the spacing (m)",
        "\\lambda": "wavelength (m)",
    },
    params=[_SPACING, _WAVELENGTH],
)
def array_main_lobe(
    positions: np.ndarray,
    weights: np.ndarray,
    spacing: float,
    wavelength: float,
) -> tuple[float, float]:
    """Measure the half-power beamwidth and the first minimum of the array pattern.

    The pattern is symmetric (real weights), so only u >= 0 is searched. The first local
    minimum is bracketed on a grid of 64 points per ``lambda / (N d)`` and refined with a
    bounded scalar minimisation; the half-power point is refined with ``brentq``.

    Parameters
    ----------
    positions : numpy.ndarray
        Element positions x_m in meters, shape (N,).
    weights : numpy.ndarray
        Real amplitude weights a_m >= 0, shape (N,).
    spacing : float
        Element width d in meters, > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    tuple of float
        ``(theta_3dB, theta_s)`` in radians.

    Raises
    ------
    ValueError
        If the pattern has no minimum before 90 degrees, does not fall 3 dB before its first
        minimum, or the arguments of ``array_factor`` or ``element_factor`` are invalid.
    """
    positions = np.asarray(positions, dtype=float)
    weights = np.asarray(weights, dtype=float)
    _check_positive("spacing", spacing)
    _check_positive("wavelength", wavelength)
    aperture = positions.max() - positions.min() + spacing if positions.size else spacing

    def g(u: np.ndarray) -> np.ndarray:
        angle = np.arcsin(np.clip(u, 0.0, 1.0))
        return array_pattern(angle, positions, weights, spacing, wavelength)

    half = 1 / math.sqrt(2)
    u_max = min(1.0, 4 * wavelength / aperture)
    while True:
        count = min(2**16, math.ceil(64 * u_max * aperture / wavelength)) + 1
        u = np.linspace(0.0, u_max, count)
        p = g(u)
        interior = np.flatnonzero((p[1:-1] <= p[:-2]) & (p[1:-1] <= p[2:])) + 1
        if interior.size:
            break
        if u_max >= 1:
            raise ValueError(
                "The pattern has no minimum before 90 deg, so its main lobe does not end in "
                "visible space; increase the aperture num_elements * spacing."
            )
        u_max = min(1.0, 2 * u_max)
    i = int(interior[0])
    u_0 = float(
        minimize_scalar(
            lambda v: g(np.array([v]))[0] ** 2,
            bounds=(u[i - 1], u[i + 1]),
            method="bounded",
            options={"xatol": 1e-9 * u_max},
        ).x
    )
    below = np.flatnonzero(p[: i + 1] <= half)
    if below.size == 0 or g(np.array([u_0]))[0] > half:
        raise ValueError("The pattern does not fall 3 dB below its peak before its first minimum.")
    j = int(below[0])
    u_3 = float(brentq(lambda v: g(np.array([v]))[0] - half, u[j - 1], u[j], xtol=1e-12 * u_max))
    return 2 * math.asin(u_3), math.asin(u_0)


@primitive(
    name="pattern_sidelobe_ratios",
    group="echo",
    equation=(
        r"\mathrm{PSLR} = 20\log_{10}\max_{\theta > \theta_s} p(\theta),\quad "
        r"\mathrm{ISLR} = 10\log_{10}\frac{\int_{\theta_s}^{\pi/2} p^2\,d\theta}"
        r"{\int_0^{\theta_s} p^2\,d\theta}"
    ),
    symbols={
        "\\mathrm{PSLR}": "peak sidelobe ratio (dB)",
        "\\mathrm{ISLR}": "integrated sidelobe ratio (dB)",
        "p": "one-way pattern amplitude, 1 at the beam centre",
        "\\theta": "angle from the beam centre (rad)",
        "\\theta_s": "edge of the main lobe (rad)",
    },
    params=[Param("support", unit="rad", symbol="\\theta_s")],
)
def pattern_sidelobe_ratios(
    angle: np.ndarray, pattern: np.ndarray, support: float
) -> tuple[float | None, float | None]:
    """Peak and integrated sidelobe ratios of a one-way pattern cut.

    PSLR is referenced to the peak ``pattern[0]``; ISLR is the sidelobe over the main-lobe
    energy of the amplitude squared, integrated with the trapezoid rule.

    Parameters
    ----------
    angle : numpy.ndarray
        Angles in radians, shape (M,), strictly increasing, ``angle[0] == 0`` and
        ``angle[-1] <= pi/2``.
    pattern : numpy.ndarray
        One-way amplitude on ``angle``, shape (M,), finite, >= 0, ``pattern[0] > 0``.
    support : float
        Main-lobe edge theta_s in radians, with ``angle[0] < support < angle[-1]``.

    Returns
    -------
    tuple of float or None
        ``(pslr, islr)`` in dB; each is None when there is no sidelobe energy.

    Raises
    ------
    ValueError
        If ``angle`` is not 1D, strictly increasing, starting at 0 and ending at most at
        pi/2; ``pattern`` has another shape, is not finite or negative, or ``pattern[0] <= 0``;
        or ``support`` is outside the grid.
    """
    angle = np.asarray(angle, dtype=float)
    pattern = np.asarray(pattern, dtype=float)
    if angle.ndim != 1 or angle.size < 2:
        raise ValueError(f"angle must be a 1D array of at least 2 values, got {angle.shape}.")
    if angle[0] != 0:
        raise ValueError(f"angle[0] must be 0, got {angle[0]}.")
    if np.any(np.diff(angle) <= 0):
        raise ValueError("angle must be strictly increasing.")
    if angle[-1] > math.pi / 2 + 1e-12:
        raise ValueError(f"angle[-1] must be <= pi/2, got {angle[-1]}.")
    if pattern.shape != angle.shape:
        raise ValueError(f"pattern shape {pattern.shape} must match angle shape {angle.shape}.")
    if not np.all(np.isfinite(pattern)):
        raise ValueError("pattern must be finite.")
    if np.any(pattern < 0):
        raise ValueError("pattern must be >= 0.")
    if not pattern[0] > 0:
        raise ValueError(f"pattern[0] must be > 0, got {pattern[0]}.")
    if not angle[0] < support < angle[-1]:
        raise ValueError(f"support must lie inside the angle grid, got {support}.")
    main = angle <= support
    side = ~main
    peak = float(pattern[side].max())
    pslr = 20 * math.log10(peak / pattern[0]) if peak > 0 else None
    numerator = float(np.trapezoid(pattern[side] ** 2, angle[side]))
    denominator = float(np.trapezoid(pattern[main] ** 2, angle[main]))
    islr = 10 * math.log10(numerator / denominator) if numerator > 0 else None
    return pslr, islr


@primitive(
    name="taper_efficiency",
    group="echo",
    equation=r"\eta = \frac{\left(\sum_m a_m\right)^2}{N \sum_m a_m^2}",
    symbols={
        "\\eta": "taper (illumination) efficiency, 1 for a uniform taper",
        "a_m": "amplitude weight of element m",
        "N": "number of elements",
    },
    params=[],
)
def taper_efficiency(weights: np.ndarray) -> float:
    """Illumination efficiency of an amplitude taper.

    Parameters
    ----------
    weights : numpy.ndarray
        Amplitude weights a_m >= 0, shape (N,), positive sum.

    Returns
    -------
    float
        Efficiency in (0, 1].

    Raises
    ------
    ValueError
        If ``weights`` is not 1D or is empty, a weight is negative or not finite, or the sum
        is not positive.
    """
    weights = np.asarray(weights, dtype=float)
    if weights.ndim != 1 or weights.size == 0:
        raise ValueError(f"weights must be a non-empty 1D array, got shape {weights.shape}.")
    _check_weights(weights)
    return float(weights.sum() ** 2 / (weights.size * np.sum(weights**2)))


@primitive(
    name="aperture_directivity",
    group="echo",
    equation=r"D = 10\log_{10}\frac{4\pi L W \eta_{az}\eta_{el}}{\lambda^2}",
    symbols={
        "D": "directivity (dBi)",
        "L": "aperture length (m)",
        "W": "aperture height (m)",
        "\\eta_{az}\\eta_{el}": "product of the azimuth and elevation taper efficiencies",
        "\\lambda": "wavelength (m)",
    },
    params=[
        Param("length", unit="m", symbol="L"),
        Param("height", unit="m", symbol="W"),
        _WAVELENGTH,
        Param("efficiency", unit="", symbol="\\eta_{az}\\eta_{el}"),
    ],
)
def aperture_directivity(
    length: float, height: float, wavelength: float, efficiency: float
) -> float:
    """Directivity of a rectangular aperture from its area and taper efficiency.

    Parameters
    ----------
    length : float
        Aperture length L in meters, > 0.
    height : float
        Aperture height W in meters, > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.
    efficiency : float
        Taper efficiency, in (0, 1].

    Returns
    -------
    float
        Directivity in dBi.

    Raises
    ------
    ValueError
        If ``length``, ``height`` or ``wavelength`` is not > 0, or ``efficiency`` is outside
        (0, 1].
    """
    _check_positive("length", length)
    _check_positive("height", height)
    _check_positive("wavelength", wavelength)
    if not 0 < efficiency <= 1 + 1e-12:
        raise ValueError(f"efficiency must be in (0, 1], got {efficiency}.")
    return 10 * math.log10(4 * math.pi * length * height * efficiency / wavelength**2)


@primitive(
    name="grating_lobe_angles",
    group="echo",
    equation=(
        r"\theta_k = \arcsin\frac{k\lambda}{d},\quad k = \pm 1, \pm 2, \dots,\ "
        r"\left|\frac{k\lambda}{d}\right| \le 1"
    ),
    symbols={
        "\\theta_k": "angle of grating lobe k (rad)",
        "k": "grating lobe order",
        "\\lambda": "wavelength (m)",
        "d": "element spacing (m)",
    },
    params=[_SPACING, _WAVELENGTH],
)
def grating_lobe_angles(spacing: float, wavelength: float) -> np.ndarray:
    """Angles of the grating lobes of an unsteered array in visible space.

    Parameters
    ----------
    spacing : float
        Element spacing d in meters, > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    numpy.ndarray
        Angles in radians, ascending, float64, shape (2 kmax,); empty when ``d < lambda``.

    Raises
    ------
    ValueError
        If ``spacing <= 0`` or ``wavelength <= 0``.
    """
    _check_positive("spacing", spacing)
    _check_positive("wavelength", wavelength)
    r = wavelength / spacing
    kmax = math.floor(1 / r + 1e-12)
    k = np.array([n for n in range(-kmax, kmax + 1) if n != 0], dtype=float)
    return np.arcsin(np.clip(k * r, -1.0, 1.0))
