"""Peak position, magnitude, phase and profiles of an interpolated chip."""

import numpy as np

from sar_sim.core.registry import primitive


@primitive(
    name="peak_position",
    group="quality",
    equation=r"t_p = \tilde{t}_{m_p}, \quad m_p = \arg\max_m \left|\tilde{h}[m]\right|",
    symbols={
        "t_p": "peak position",
        "\\tilde{t}": "chip coordinates",
        "\\tilde{h}": "interpolated chip",
        "m": "chip sample index",
        "m_p": "chip peak index",
    },
)
def peak_position(axis: np.ndarray, chip: np.ndarray) -> float:
    """Position of the chip peak, used for geometric calibration.

    Parameters
    ----------
    axis : array_like
        1D chip axis.
    chip : array_like
        1D complex chip, same length as ``axis``.

    Returns
    -------
    float
        Axis value at the largest magnitude.

    Raises
    ------
    ValueError
        If the inputs are not 1D with equal, nonzero length.
    """
    axis = np.asarray(axis, dtype=float)
    chip = np.asarray(chip)
    if axis.ndim != 1 or chip.shape != axis.shape or axis.size < 1:
        raise ValueError(
            f"axis and chip must be 1D with equal length, got {axis.shape} and {chip.shape}."
        )
    return float(axis[int(np.argmax(np.abs(chip)))])


@primitive(
    name="peak_position_2d",
    group="quality",
    equation=(
        r"(x_p, y_p) = (\tilde{x}_{i_p}, \tilde{y}_{j_p}), \quad "
        r"(i_p, j_p) = \arg\max_{i,j} \left|\tilde{h}[i, j]\right|"
    ),
    symbols={
        "x_p": "peak position along axis 0",
        "y_p": "peak position along axis 1",
        "\\tilde{x}": "chip coordinates along axis 0",
        "\\tilde{y}": "chip coordinates along axis 1",
        "\\tilde{h}": "interpolated chip",
        "i_p": "peak index along axis 0",
        "j_p": "peak index along axis 1",
    },
)
def peak_position_2d(axis0: np.ndarray, axis1: np.ndarray, chip: np.ndarray) -> tuple[float, float]:
    """Position of the 2D chip peak, used for geometric calibration.

    Parameters
    ----------
    axis0, axis1 : array_like
        1D axes matching the dimensions of ``chip``.
    chip : array_like
        2D complex chip.

    Returns
    -------
    tuple of float
        ``(x_p, y_p)`` axis values at the largest magnitude.

    Raises
    ------
    ValueError
        If ``chip`` is not 2D, is empty, or the axes do not match its shape.
    """
    axis0 = np.asarray(axis0, dtype=float)
    axis1 = np.asarray(axis1, dtype=float)
    chip = np.asarray(chip)
    if chip.ndim != 2 or chip.shape != (len(axis0), len(axis1)):
        raise ValueError(
            f"chip shape {chip.shape} must match axes lengths ({len(axis0)}, {len(axis1)})."
        )
    if chip.size < 1:
        raise ValueError("chip must not be empty.")
    i, j = np.unravel_index(np.argmax(np.abs(chip)), chip.shape)
    return float(axis0[i]), float(axis1[j])


@primitive(
    name="peak_magnitude",
    group="quality",
    equation=r"|h_p| = \max_m \left|\tilde{h}[m]\right|",
    symbols={
        "|h_p|": "peak magnitude",
        "\\tilde{h}": "interpolated chip",
        "m": "chip sample index",
    },
)
def peak_magnitude(chip: np.ndarray) -> float:
    """Peak magnitude, used for radiometric calibration.

    Parameters
    ----------
    chip : array_like
        Complex chip of any dimension, at least one element.

    Returns
    -------
    float
        Largest magnitude.

    Raises
    ------
    ValueError
        If ``chip`` is empty.
    """
    chip = np.asarray(chip)
    if chip.size < 1:
        raise ValueError("chip must not be empty.")
    return float(np.max(np.abs(chip)))


@primitive(
    name="peak_phase",
    group="quality",
    equation=r"\phi_p = \arg \tilde{h}[m_p]",
    symbols={
        "\\phi_p": "peak phase (rad)",
        "\\tilde{h}": "interpolated chip",
        "m_p": "chip peak index",
    },
)
def peak_phase(chip: np.ndarray) -> float:
    """Phase at the largest magnitude sample.

    Parameters
    ----------
    chip : array_like
        Complex chip of any dimension, at least one element.

    Returns
    -------
    float
        Phase in radians, in ``(-pi, pi]``.

    Raises
    ------
    ValueError
        If ``chip`` is empty.
    """
    chip = np.asarray(chip)
    if chip.size < 1:
        raise ValueError("chip must not be empty.")
    return float(np.angle(chip.flat[int(np.argmax(np.abs(chip)))]))


@primitive(
    name="peak_profile",
    group="quality",
    equation=r"h_0[i] = \tilde{h}[i, j_p], \quad h_1[j] = \tilde{h}[i_p, j]",
    symbols={
        "h_0": "profile through the peak along axis 0",
        "h_1": "profile through the peak along axis 1",
        "\\tilde{h}": "interpolated chip",
        "i_p": "peak index along axis 0",
        "j_p": "peak index along axis 1",
    },
)
def peak_profile(chip: np.ndarray, axis: int) -> np.ndarray:
    """1D cut of a 2D chip through its peak.

    Parameters
    ----------
    chip : array_like
        2D complex chip.
    axis : int
        0 returns the column through the peak (varies along axis 0); 1 returns the row.

    Returns
    -------
    numpy.ndarray
        1D complex profile.

    Raises
    ------
    ValueError
        If ``chip`` is not 2D or ``axis`` is not 0 or 1.
    """
    chip = np.asarray(chip)
    if chip.ndim != 2:
        raise ValueError(f"chip must be 2D, got shape {chip.shape}.")
    if axis not in (0, 1):
        raise ValueError(f"axis must be 0 or 1, got {axis}.")
    i, j = np.unravel_index(np.argmax(np.abs(chip)), chip.shape)
    return chip[:, j] if axis == 0 else chip[i, :]
