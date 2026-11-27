"""Expected ground-image resolution and cuts of a curved-track sub-aperture
(docs/theory/curved-trajectories.md eq. (15), (16), (22))."""

import numpy as np

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive

BLOCK_ELEMENTS = 2**22  # largest (s x N) block evaluated at once by expected_cut


@primitive(
    name="arc_ground_range_resolution",
    group="quality",
    equation=r"\rho_{gr} = \frac{c}{2B\cos\psi}",
    symbols={
        "\\rho_{gr}": "ground-range resolution (m)",
        "c": "speed of light (m/s)",
        "B": "chirp bandwidth (Hz)",
        "\\psi": "depression angle of the beam centre (rad)",
    },
    params=[
        Param("bandwidth", unit="Hz", symbol="B"),
        Param("depression", unit="rad", symbol="\\psi"),
    ],
    reference="docs/theory/curved-trajectories.md eq. (15)",
)
def arc_ground_range_resolution(bandwidth: float, depression: float) -> float:
    """Ground-range resolution of the range-compressed pulse projected on the ground (R-FOC-62).

    Parameters
    ----------
    bandwidth : float
        Chirp bandwidth B in Hz, > 0.
    depression : float
        Depression angle psi in radians, in [0, pi/2).

    Returns
    -------
    float
        c / (2 B cos psi) in meters.

    Raises
    ------
    ValueError
        If ``bandwidth <= 0`` or ``depression`` is outside [0, pi/2).
    """
    if bandwidth <= 0:
        raise ValueError(f"bandwidth must be > 0, got {bandwidth}.")
    if not 0 <= depression < np.pi / 2:
        raise ValueError(f"depression must be in [0, pi/2), got {depression}.")
    return float(SPEED_OF_LIGHT / (2 * bandwidth * np.cos(depression)))


@primitive(
    name="arc_cross_range_resolution",
    group="quality",
    equation=(
        r"\rho_{cr} = \frac{\lambda}{4\cos\psi\,\sin\!\big(\min(\Delta\varphi_s, \pi)/2\big)}"
    ),
    symbols={
        "\\rho_{cr}": "cross-range resolution (m)",
        "\\lambda": "wavelength (m)",
        "\\psi": "depression angle of the beam centre (rad)",
        "\\Delta\\varphi_s": "sub-aperture width (rad)",
    },
    params=[
        Param("wavelength", unit="m", symbol="\\lambda"),
        Param("depression", unit="rad", symbol="\\psi"),
        Param("span", unit="rad", symbol="\\Delta\\varphi_s"),
    ],
    reference="docs/theory/curved-trajectories.md eq. (16)",
)
def arc_cross_range_resolution(wavelength: float, depression: float, span: float) -> float:
    """Cross-range resolution of an arc sub-aperture, saturating at a half circle (R-FOC-62).

    Parameters
    ----------
    wavelength : float
        Wavelength lambda in meters, > 0.
    depression : float
        Depression angle psi in radians, in [0, pi/2).
    span : float
        Sub-aperture width in radians, > 0.

    Returns
    -------
    float
        lambda / (4 cos psi sin(min(span, pi) / 2)) in meters.

    Raises
    ------
    ValueError
        If ``wavelength <= 0``, ``depression`` is outside [0, pi/2) or ``span <= 0``.
    """
    if wavelength <= 0:
        raise ValueError(f"wavelength must be > 0, got {wavelength}.")
    if not 0 <= depression < np.pi / 2:
        raise ValueError(f"depression must be in [0, pi/2), got {depression}.")
    if span <= 0:
        raise ValueError(f"span must be > 0, got {span}.")
    return float(wavelength / (4 * np.cos(depression) * np.sin(min(span, np.pi) / 2)))


@primitive(
    name="expected_cut",
    group="quality",
    equation=(
        r"A_{\hat{\mathbf{d}}}(s) = \left\lvert \sum_n w_n\, "
        r"\mathrm{sinc}\!\left(\frac{2 s \cos\psi_n\,"
        r"(\hat{\mathbf{d}}\cdot\hat{\mathbf{g}}_n)B}{c}\right) "
        r"\exp\!\Big(-j\,s\,\big(k_n\,\hat{\mathbf{d}}\cdot\hat{\mathbf{g}}_n "
        r"- \bar{\mathbf{k}}\cdot\hat{\mathbf{d}}\big)\Big) \right\rvert, \quad "
        r"k_n = \frac{4\pi\cos\psi_n}{\lambda}"
    ),
    symbols={
        "A_{\\hat{\\mathbf{d}}}": "expected magnitude of the cut, normalised to its maximum (1)",
        "s": "distance from the target along the cut (m)",
        "w_n": "window weight of pulse n (1)",
        "\\psi_n": "depression angle at pulse n (rad)",
        "\\hat{\\mathbf{d}}": "direction of the cut (1)",
        "\\hat{\\mathbf{g}}_n": "horizontal direction centre to platform at pulse n (1)",
        "B": "chirp bandwidth (Hz)",
        "c": "speed of light (m/s)",
        "k_n": "ground wavenumber of pulse n (rad/m)",
        "\\bar{\\mathbf{k}}": "mean ground wavenumber (rad/m)",
        "\\lambda": "wavelength (m)",
    },
    params=[
        Param("wavelength", unit="m", symbol="\\lambda"),
        Param("bandwidth", unit="Hz", symbol="B"),
    ],
    reference="docs/theory/curved-trajectories.md eq. (22)",
)
def expected_cut(
    s: np.ndarray,
    direction: np.ndarray,
    ground_directions: np.ndarray,
    depressions: np.ndarray,
    weights: np.ndarray,
    mean_wavenumber: np.ndarray,
    wavelength: float,
    bandwidth: float,
) -> np.ndarray:
    """Expected magnitude of a ground-image cut through a point target (R-PTA-55).

    The sum over pulses is evaluated in blocks of at most ``BLOCK_ELEMENTS`` elements of
    (s x N); the sinc is ``numpy.sinc`` (sin(pi x) / (pi x)).

    Parameters
    ----------
    s : array_like
        Cut axis in meters, shape (M,), non-empty.
    direction : array_like
        Cut direction d, shape (2,), unit length.
    ground_directions : array_like
        Unit vectors g_n from the centre to the platform at each pulse, shape (N, 2).
    depressions : array_like
        Depression angle psi_n of each pulse in radians, shape (N,).
    weights : array_like
        Window weights w_n, shape (N,), non-negative.
    mean_wavenumber : array_like
        Mean ground wavenumber k in rad/m, shape (2,).
    wavelength : float
        Wavelength lambda in meters, > 0.
    bandwidth : float
        Chirp bandwidth B in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Shape (M,), float64: the magnitude of the sum divided by its maximum.

    Raises
    ------
    ValueError
        If an array has the wrong shape, ``wavelength <= 0``, ``bandwidth <= 0`` or the sum is
        zero everywhere.
    """
    s = np.asarray(s, dtype=float)
    direction = np.asarray(direction, dtype=float)
    ground_directions = np.asarray(ground_directions, dtype=float)
    depressions = np.asarray(depressions, dtype=float)
    weights = np.asarray(weights, dtype=float)
    mean_wavenumber = np.asarray(mean_wavenumber, dtype=float)
    if s.ndim != 1 or s.size == 0:
        raise ValueError(f"s must be a non-empty 1D array, got shape {s.shape}.")
    if direction.shape != (2,):
        raise ValueError(f"direction must have shape (2,), got {direction.shape}.")
    if ground_directions.ndim != 2 or ground_directions.shape[1] != 2:
        raise ValueError(
            f"ground_directions must have shape (N, 2), got {ground_directions.shape}."
        )
    n = ground_directions.shape[0]
    if depressions.shape != (n,):
        raise ValueError(f"depressions must have shape ({n},), got {depressions.shape}.")
    if weights.shape != (n,):
        raise ValueError(f"weights must have shape ({n},), got {weights.shape}.")
    if mean_wavenumber.shape != (2,):
        raise ValueError(f"mean_wavenumber must have shape (2,), got {mean_wavenumber.shape}.")
    if wavelength <= 0:
        raise ValueError(f"wavelength must be > 0, got {wavelength}.")
    if bandwidth <= 0:
        raise ValueError(f"bandwidth must be > 0, got {bandwidth}.")
    along = ground_directions @ direction  # d . g_n, (N,)
    cos_psi = np.cos(depressions)
    k_n = 4 * np.pi * cos_psi / wavelength
    stretch = 2 * cos_psi * along * bandwidth / SPEED_OF_LIGHT  # sinc argument per metre
    phase_rate = k_n * along - mean_wavenumber @ direction  # rad/m
    total = np.empty(s.size)
    rows = max(1, BLOCK_ELEMENTS // n)
    for start in range(0, s.size, rows):
        block = s[start : start + rows, None]
        terms = weights * np.sinc(block * stretch) * np.exp(-1j * block * phase_rate)
        total[start : start + rows] = np.abs(terms.sum(axis=1))
    peak = total.max()
    if peak <= 0:
        raise ValueError("expected cut is zero everywhere.")
    return total / peak
