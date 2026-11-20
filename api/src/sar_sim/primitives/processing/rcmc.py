"""Range cell migration correction: migration in the range-Doppler domain and sinc interpolation."""

import numpy as np

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive
from sar_sim.primitives.signal.window import kaiser_window

KERNEL_STEPS = 256  # sub-sample positions of the interpolation kernel table
ROW_BLOCK = 128  # rows interpolated per block, to bound memory


@primitive(
    name="range_cell_migration",
    group="processing",
    equation=r"\Delta R(f_\eta) = \frac{\lambda^{2} R_0 f_\eta^{2}}{8 V_r^{2}}",
    symbols={
        "\\Delta R": "range cell migration in the range-Doppler domain (m)",
        "\\lambda": "wavelength (m)",
        "R_0": "closest-approach range (m)",
        "f_\\eta": "azimuth (Doppler) frequency (Hz)",
        "V_r": "platform velocity (m/s)",
    },
    params=[
        Param("wavelength", unit="m", symbol="\\lambda"),
        Param("velocity", unit="m/s", symbol="V_r"),
    ],
    reference="Cumming & Wong eq. (6.25)",
)
def range_cell_migration(
    doppler_frequency: np.ndarray | float,
    closest_range: np.ndarray | float,
    wavelength: float,
    velocity: float,
) -> np.ndarray:
    """Range migration of a target at R0 seen at Doppler frequency f_eta (C&W eq. 6.25).

    Parameters
    ----------
    doppler_frequency : array_like of float
        Azimuth frequency f_eta in Hz, finite; broadcasts with ``closest_range``.
    closest_range : array_like of float
        Closest-approach range R_0 in meters, finite and > 0.
    wavelength : float
        Wavelength lambda in meters, > 0.
    velocity : float
        Platform velocity V_r in m/s, > 0.

    Returns
    -------
    numpy.ndarray
        Delta R in meters, broadcast shape, float64.

    Raises
    ------
    ValueError
        If ``doppler_frequency`` is not finite, ``closest_range`` is not finite and > 0,
        ``wavelength <= 0`` or ``velocity <= 0``.
    """
    f = np.asarray(doppler_frequency, dtype=float)
    r0 = np.asarray(closest_range, dtype=float)
    if not np.all(np.isfinite(f)):
        raise ValueError("doppler_frequency must be finite.")
    if not np.all(np.isfinite(r0)) or np.any(r0 <= 0):
        raise ValueError("closest_range must be finite and > 0.")
    _check_positive("wavelength", wavelength)
    _check_positive("velocity", velocity)
    return wavelength**2 * r0 * f**2 / (8 * velocity**2)


@primitive(
    name="migration_samples",
    group="processing",
    equation=r"\Delta n = \frac{2\,\Delta R\,f_s}{c}",
    symbols={
        "\\Delta n": "migration in range samples",
        "\\Delta R": "range cell migration (m)",
        "f_s": "range sampling rate (Hz)",
        "c": "speed of light (m/s)",
    },
    params=[Param("sampling_rate", unit="Hz", symbol="f_s")],
)
def migration_samples(range_migration: np.ndarray | float, sampling_rate: float) -> np.ndarray:
    """Range migration expressed in (fractional) range samples.

    Parameters
    ----------
    range_migration : array_like of float
        Delta R in meters, finite, any shape.
    sampling_rate : float
        Complex range sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Delta n in samples, same shape as ``range_migration``, float64.

    Raises
    ------
    ValueError
        If ``range_migration`` is not finite or ``sampling_rate <= 0``.
    """
    migration = np.asarray(range_migration, dtype=float)
    if not np.all(np.isfinite(migration)):
        raise ValueError("range_migration must be finite.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    return 2 * migration * sampling_rate / SPEED_OF_LIGHT


def sinc_kernel_table(taps: int, beta: float) -> np.ndarray:
    """Kaiser-windowed sinc kernel at ``KERNEL_STEPS`` sub-sample positions, unit gain per row.

    Parameters
    ----------
    taps : int
        Kernel length L, even and >= 2 (validated by the callers).
    beta : float
        Kaiser roll-off, >= 0 (validated by the callers).

    Returns
    -------
    numpy.ndarray
        Shape ``(KERNEL_STEPS + 1, taps)``, float32; row ``q`` holds the L tap weights for a
        fraction of ``q / KERNEL_STEPS`` of a sample.
    """
    half = taps // 2
    fraction = np.arange(KERNEL_STEPS + 1) / KERNEL_STEPS
    offsets = fraction[:, None] + (half - 1) - np.arange(taps)[None, :]
    kernel = np.sinc(offsets) * kaiser_window(offsets, taps, beta)
    return (kernel / kernel.sum(axis=1, keepdims=True)).astype(np.float32)


@primitive(
    name="sinc_interpolation",
    group="processing",
    equation=(
        r"y[k, j] = \sum_{i=0}^{L-1} x[k, n + i]\, h\!\left(j + \Delta n_{kj} - n - i\right), "
        r"\quad n = \left\lfloor j + \Delta n_{kj} \right\rfloor - \tfrac{L}{2} + 1, \quad "
        r"h(u) = \frac{\mathrm{sinc}(u)\, w_K(u)}{\sum_{i} \mathrm{sinc}(u_i)\, w_K(u_i)}"
    ),
    symbols={
        "y": "interpolated row",
        "x": "input row (0 outside the array)",
        "k": "row index",
        "j": "output column",
        "\\Delta n_{kj}": "shift in samples",
        "n": "first tap sample",
        "L": "number of taps",
        "i": "tap index",
        "h": "interpolation kernel (unit gain)",
        "u": "distance to a tap (samples)",
        "u_i": "distances to the L taps",
        "\\mathrm{sinc}": "sin(pi u)/(pi u)",
        "w_K": "Kaiser window of length L",
        "\\beta": "Kaiser roll-off of w_K",
    },
    params=[
        Param("taps", unit="", symbol="L"),
        Param("beta", unit="", symbol="\\beta"),
    ],
)
def sinc_interpolation(
    x: np.ndarray, shift: np.ndarray, taps: int = 8, beta: float = 2.5
) -> np.ndarray:
    """Read every row of ``x`` at column ``j + shift[k, j]`` with a Kaiser-windowed sinc kernel.

    The fraction of a sample is rounded to 1/``KERNEL_STEPS`` and the kernel is read from a
    table normalised to unit gain. Samples outside ``[0, n)`` count as zero. Rows are processed
    in blocks of ``ROW_BLOCK`` to bound memory.

    Parameters
    ----------
    x : array_like
        2D complex matrix, interpolated along its columns.
    shift : array_like of float
        Shift in samples, same shape as ``x``, finite.
    taps : int, default 8
        Kernel length L, even and >= 2.
    beta : float, default 2.5
        Kaiser roll-off, >= 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``x``, complex64.

    Raises
    ------
    ValueError
        If ``x`` is not a non-empty 2D array, ``shift`` has another shape or is not finite,
        ``taps`` is odd or < 2, or ``beta < 0``.
    """
    x = np.asarray(x)
    shift = np.asarray(shift, dtype=float)
    if x.ndim != 2 or x.size == 0:
        raise ValueError(f"x must be a non-empty 2D array, got shape {x.shape}.")
    if shift.shape != x.shape:
        raise ValueError(f"shift must have the shape of x {x.shape}, got {shift.shape}.")
    if not np.all(np.isfinite(shift)):
        raise ValueError("shift must be finite.")
    if taps < 2 or taps % 2:
        raise ValueError(f"taps must be even and >= 2, got {taps}.")
    if beta < 0:
        raise ValueError(f"beta must be >= 0, got {beta}.")
    rows, n = x.shape
    half = taps // 2
    table = sinc_kernel_table(taps, beta)
    padded = np.pad(x.astype(np.complex64), ((0, 0), (taps, taps)))
    out = np.empty((rows, n), dtype=np.complex64)
    columns = np.arange(n)
    for start_row in range(0, rows, ROW_BLOCK):
        p = columns[None, :] + shift[start_row : start_row + ROW_BLOCK]
        base = np.floor(p)
        q = np.round((p - base) * KERNEL_STEPS).astype(np.intp)
        first = np.clip(base.astype(np.intp) + (taps - half + 1), 0, n + taps)
        weights = table[q]
        block = padded[start_row : start_row + ROW_BLOCK]
        acc = np.take_along_axis(block, first, axis=1) * weights[..., 0]
        for i in range(1, taps):
            acc += np.take_along_axis(block, first + i, axis=1) * weights[..., i]
        out[start_row : start_row + ROW_BLOCK] = acc
    return out
