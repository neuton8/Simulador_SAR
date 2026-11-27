"""Ground back-projection helpers: sub-aperture mask, cut directions, ground grid and the mean
wavenumber of a sub-aperture (docs/theory/curved-trajectories.md eq. (12), (18), (21))."""

import numpy as np

from sar_sim.core.registry import Param, primitive

EDGE_TOLERANCE = 1e-9  # rad; rounding allowance on the edges of the half-open interval


@primitive(
    name="subaperture_mask",
    group="processing",
    equation=(
        r"\varphi_c - \frac{\Delta\varphi_s}{2} \le \varphi(\eta_n) "
        r"< \varphi_c + \frac{\Delta\varphi_s}{2}"
    ),
    symbols={
        "\\varphi(\\eta_n)": "track angle of pulse n (rad)",
        "\\varphi_c": "sub-aperture centre angle (rad)",
        "\\Delta\\varphi_s": "sub-aperture width (rad)",
    },
    params=[
        Param("center", unit="rad", symbol="\\varphi_c"),
        Param("span", unit="rad", symbol="\\Delta\\varphi_s"),
    ],
    reference="docs/theory/curved-trajectories.md eq. (12)",
)
def subaperture_mask(track_angle: np.ndarray, center: float, span: float) -> np.ndarray:
    """Pulses whose track angle lies in the half-open interval around the centre angle (R-FOC-59).

    Parameters
    ----------
    track_angle : array_like
        Track angle phi(eta_n) of each pulse in radians, any shape.
    center : float
        Sub-aperture centre angle phi_c in radians.
    span : float
        Sub-aperture width in radians, > 0.

    Returns
    -------
    numpy.ndarray
        Boolean array of the shape of ``track_angle``:
        ``center - span/2 <= angle < center + span/2``.

    Raises
    ------
    ValueError
        If ``span <= 0``.
    """
    track_angle = np.asarray(track_angle, dtype=float)
    if span <= 0:
        raise ValueError(f"span must be > 0, got {span}.")
    # Edges shift by EDGE_TOLERANCE so a pulse on a window edge, up to rounding, falls in the same
    # window whichever way center + span / 2 was summed; adjacent windows still tile.
    lower = center - span / 2 - EDGE_TOLERANCE
    upper = center + span / 2 - EDGE_TOLERANCE
    return (track_angle >= lower) & (track_angle < upper)


@primitive(
    name="cut_directions",
    group="processing",
    equation=(
        r"\hat{\mathbf{g}} = (\cos\varphi_c,\ \sin\varphi_c), \qquad "
        r"\hat{\mathbf{c}} = (-\sin\varphi_c,\ \cos\varphi_c)"
    ),
    symbols={
        "\\hat{\\mathbf{g}}": "ground-range cut direction (1)",
        "\\hat{\\mathbf{c}}": "cross-range cut direction (1)",
        "\\varphi_c": "sub-aperture centre angle (rad)",
    },
    params=[Param("angle", unit="rad", symbol="\\varphi_c")],
    reference="docs/theory/curved-trajectories.md eq. (18)",
)
def cut_directions(angle: float) -> tuple[np.ndarray, np.ndarray]:
    """Ground-range and cross-range unit vectors for a sub-aperture centred at ``angle`` (R-FOC-61).

    Parameters
    ----------
    angle : float
        Sub-aperture centre angle phi_c in radians, finite.

    Returns
    -------
    tuple of numpy.ndarray
        ``(g, c)``, each shape (2,), float64: g = (cos phi_c, sin phi_c) and
        c = (-sin phi_c, cos phi_c).

    Raises
    ------
    ValueError
        If ``angle`` is not finite.
    """
    if not np.isfinite(angle):
        raise ValueError(f"angle must be finite, got {angle}.")
    return np.array([np.cos(angle), np.sin(angle)]), np.array([-np.sin(angle), np.cos(angle)])


@primitive(
    name="ground_image_grid",
    group="processing",
    equation=(
        r"\mathbf{q} = \mathbf{q}_0 + \big({-u}\,\hat{\mathbf{g}} + v\,\hat{\mathbf{c}},\ 0\big)"
    ),
    symbols={
        "\\mathbf{q}": "ground pixel (m)",
        "\\mathbf{q}_0": "grid origin, the scene centre at the focus height (m)",
        "u": "coordinate along -g, the ground range axis (m)",
        "v": "coordinate along c, the cross-range axis (m)",
        "\\hat{\\mathbf{g}}": "ground-range cut direction (1)",
        "\\hat{\\mathbf{c}}": "cross-range cut direction (1)",
    },
    params=[Param("angle", unit="rad", symbol="")],
    reference="docs/theory/curved-trajectories.md eq. (18)",
)
def ground_image_grid(origin: np.ndarray, angle: float, u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Pixel positions of a ground image with columns along u and rows along v (R-FOC-61).

    Parameters
    ----------
    origin : array_like
        Grid origin q_0 = (x, y, z_f) in meters, shape (3,).
    angle : float
        Sub-aperture centre angle phi_c in radians, finite.
    u : array_like
        Column coordinates in meters, shape (Nu,), non-empty.
    v : array_like
        Row coordinates in meters, shape (Nv,), non-empty.

    Returns
    -------
    numpy.ndarray
        Shape (Nv, Nu, 3), float64: ``q[j, i] = origin + (-u[i] g + v[j] c, 0)``; the z of every
        pixel equals ``origin[2]``.

    Raises
    ------
    ValueError
        If ``origin`` is not shape (3,), ``angle`` is not finite, or ``u`` or ``v`` is not a
        non-empty 1D array.
    """
    origin = np.asarray(origin, dtype=float)
    u = np.asarray(u, dtype=float)
    v = np.asarray(v, dtype=float)
    if origin.shape != (3,):
        raise ValueError(f"origin must have shape (3,), got {origin.shape}.")
    if not np.isfinite(angle):
        raise ValueError(f"angle must be finite, got {angle}.")
    if u.ndim != 1 or u.size == 0:
        raise ValueError(f"u must be a non-empty 1D array, got shape {u.shape}.")
    if v.ndim != 1 or v.size == 0:
        raise ValueError(f"v must be a non-empty 1D array, got shape {v.shape}.")
    g, c = cut_directions(angle)
    offset = -u[None, :, None] * g + v[:, None, None] * c  # (Nv, Nu, 2)
    q = np.empty((v.size, u.size, 3))
    q[..., :2] = origin[:2] + offset
    q[..., 2] = origin[2]
    return q


@primitive(
    name="mean_wavenumber",
    group="processing",
    equation=(
        r"\bar{\mathbf{k}} = \frac{4\pi}{\lambda}\,"
        r"\frac{\sum_n w_n\,\hat{\mathbf{u}}_{n,h}}{\sum_n w_n}"
    ),
    symbols={
        "\\bar{\\mathbf{k}}": "mean ground wavenumber of the sub-aperture (rad/m)",
        "\\lambda": "wavelength (m)",
        "w_n": "window weight of pulse n (1)",
        "\\hat{\\mathbf{u}}_{n,h}": "horizontal part of the unit vector q_0 to platform (1)",
    },
    params=[Param("wavelength", unit="m", symbol="\\lambda")],
    reference="docs/theory/curved-trajectories.md eq. (21)",
)
def mean_wavenumber(
    track: np.ndarray, origin: np.ndarray, weights: np.ndarray, wavelength: float
) -> np.ndarray:
    """Weighted mean ground wavenumber of a sub-aperture (R-FOC-63).

    Parameters
    ----------
    track : array_like
        Platform positions p_n in meters, shape (N, 3), N >= 1.
    origin : array_like
        Grid origin q_0 in meters, shape (3,); no pulse is at q_0.
    weights : array_like
        Window weights w_n of the pulses, shape (N,), non-negative.
    wavelength : float
        Wavelength lambda in meters, > 0.

    Returns
    -------
    numpy.ndarray
        Shape (2,), float64, rad/m: (4 pi / lambda) sum_n w_n u_{n,h} / sum_n w_n, where u_{n,h}
        is the (x, y) part of (p_n - origin) / |p_n - origin|.

    Raises
    ------
    ValueError
        If ``track`` is not shape (N, 3), ``origin`` is not shape (3,), ``weights`` is not shape
        (N,), ``wavelength <= 0`` or ``weights.sum() <= 0``.
    """
    track = np.asarray(track, dtype=float)
    origin = np.asarray(origin, dtype=float)
    weights = np.asarray(weights, dtype=float)
    if track.ndim != 2 or track.shape[1] != 3 or track.shape[0] < 1:
        raise ValueError(f"track must have shape (N, 3) with N >= 1, got {track.shape}.")
    if origin.shape != (3,):
        raise ValueError(f"origin must have shape (3,), got {origin.shape}.")
    if weights.shape != (track.shape[0],):
        raise ValueError(f"weights must have shape ({track.shape[0]},), got {weights.shape}.")
    if wavelength <= 0:
        raise ValueError(f"wavelength must be > 0, got {wavelength}.")
    if weights.sum() <= 0:
        raise ValueError(f"weights must sum to > 0, got {weights.sum()}.")
    delta = track - origin
    unit_h = delta[:, :2] / np.linalg.norm(delta, axis=1, keepdims=True)
    mean_u = weights @ unit_h / weights.sum()
    return 4 * np.pi / wavelength * mean_u


@primitive(
    name="wavenumber_reference",
    group="processing",
    equation=(
        r"I_{ref}(\mathbf{q}) = I(\mathbf{q})\,"
        r"\exp\!\big(+j\,\bar{\mathbf{k}}\cdot(\mathbf{q} - \mathbf{q}_0)\big)"
    ),
    symbols={
        "I_{ref}": "ground image referred to the mean wavenumber",
        "I": "ground back-projection image",
        "\\mathbf{q}": "ground pixel (m)",
        "\\mathbf{q}_0": "grid origin (m)",
        "\\bar{\\mathbf{k}}": "mean ground wavenumber (rad/m)",
    },
    params=[],
    reference="docs/theory/curved-trajectories.md eq. (21)",
)
def wavenumber_reference(
    image: np.ndarray, pixels: np.ndarray, origin: np.ndarray, mean_wavenumber: np.ndarray
) -> np.ndarray:
    """Refer a ground image to its mean wavenumber: multiply by exp(+j k . (q - q0)_xy) (R-FOC-63).

    Parameters
    ----------
    image : array_like
        Complex ground image I, any shape ``S``.
    pixels : array_like
        Pixel positions q in meters, shape ``S + (3,)``.
    origin : array_like
        Grid origin q_0 in meters, shape (3,).
    mean_wavenumber : array_like
        Mean ground wavenumber k in rad/m, shape (2,).

    Returns
    -------
    numpy.ndarray
        Complex64, shape of ``image``.

    Raises
    ------
    ValueError
        If ``pixels`` is not shape ``image.shape + (3,)``, ``origin`` is not shape (3,) or
        ``mean_wavenumber`` is not shape (2,).
    """
    image = np.asarray(image)
    pixels = np.asarray(pixels, dtype=float)
    origin = np.asarray(origin, dtype=float)
    mean_wavenumber = np.asarray(mean_wavenumber, dtype=float)
    if pixels.shape != image.shape + (3,):
        raise ValueError(f"pixels must have shape {image.shape + (3,)}, got {pixels.shape}.")
    if origin.shape != (3,):
        raise ValueError(f"origin must have shape (3,), got {origin.shape}.")
    if mean_wavenumber.shape != (2,):
        raise ValueError(f"mean_wavenumber must have shape (2,), got {mean_wavenumber.shape}.")
    phase = (pixels[..., :2] - origin[:2]) @ mean_wavenumber
    return (image * np.exp(1j * phase)).astype(np.complex64)
