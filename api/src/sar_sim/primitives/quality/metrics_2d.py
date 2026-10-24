"""2D point-target quality metrics."""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive


@primitive(
    name="integrated_sidelobe_ratio_2d",
    group="quality",
    equation=(
        r"\mathrm{ISLR}_{2D} = 10\log_{10}\frac{P_{total} - P_{main}}{P_{main}}, \quad "
        r"\mathcal{M} = \left\{|x - x_p| \le \tfrac{\alpha\,\mathrm{IRW}_x}{2}\right\} "
        r"\times \left\{|y - y_p| \le \tfrac{\alpha\,\mathrm{IRW}_y}{2}\right\}"
    ),
    symbols={
        "\\mathrm{ISLR}_{2D}": "2D integrated sidelobe ratio (dB)",
        "P_{total}": "total power",
        "P_{main}": "main-lobe power",
        "\\mathcal{M}": "rectangular main-lobe region",
        "x": "coordinate along axis 0",
        "y": "coordinate along axis 1",
        "x_p": "peak position along axis 0",
        "y_p": "peak position along axis 1",
        "\\alpha": "main-lobe width factor",
        "\\mathrm{IRW}_x": "impulse response width along axis 0",
        "\\mathrm{IRW}_y": "impulse response width along axis 1",
    },
    params=[Param("main_lobe_factor", unit="", symbol="\\alpha")],
)
def integrated_sidelobe_ratio_2d(
    axis0: np.ndarray,
    axis1: np.ndarray,
    chip: np.ndarray,
    irw0: float,
    irw1: float,
    main_lobe_factor: float = 2.8,
) -> float:
    """2D ISLR with a rectangular main lobe around the peak.

    Parameters
    ----------
    axis0, axis1 : array_like
        Increasing 1D axes matching the dimensions of ``chip``.
    chip : array_like
        2D complex chip.
    irw0, irw1 : float
        Impulse response widths along each axis, > 0.
    main_lobe_factor : float, default 2.8
        Main-lobe width as a multiple of the IRW, > 0.

    Returns
    -------
    float
        ISLR in dB.

    Raises
    ------
    ValueError
        If shapes are inconsistent, a width or the factor is not positive, or no power
        lies outside the main lobe.
    """
    axis0 = np.asarray(axis0, dtype=float)
    axis1 = np.asarray(axis1, dtype=float)
    chip = np.asarray(chip)
    if chip.ndim != 2 or chip.shape != (len(axis0), len(axis1)):
        raise ValueError(
            f"chip shape {chip.shape} must match axes lengths ({len(axis0)}, {len(axis1)})."
        )
    if irw0 <= 0:
        raise ValueError(f"irw0 must be > 0, got {irw0}.")
    if irw1 <= 0:
        raise ValueError(f"irw1 must be > 0, got {irw1}.")
    if main_lobe_factor <= 0:
        raise ValueError(f"main_lobe_factor must be > 0, got {main_lobe_factor}.")
    power = np.abs(chip) ** 2
    i, j = np.unravel_index(np.argmax(power), power.shape)
    in0 = np.abs(axis0 - axis0[i]) <= main_lobe_factor * irw0 / 2
    in1 = np.abs(axis1 - axis1[j]) <= main_lobe_factor * irw1 / 2
    p_main = power[np.outer(in0, in1)].sum()
    p_side = power.sum() - p_main
    if p_side <= 0:
        raise ValueError("no power outside the main lobe; increase chip_size.")
    return float(10 * np.log10(p_side / p_main))


@primitive(
    name="separable_islr_2d",
    group="quality",
    equation=(
        r"\mathrm{ISLR}_{2D} = 10\log_{10}\left(I_x + I_y + I_x I_y\right), \quad "
        r"I_{x,y} = 10^{\mathrm{ISLR}_{x,y}/10}"
    ),
    symbols={
        "\\mathrm{ISLR}_{2D}": "2D integrated sidelobe ratio (dB)",
        "\\mathrm{ISLR}_{x,y}": "1D integrated sidelobe ratios (dB)",
        "I_x": "linear 1D ISLR along axis 0",
        "I_y": "linear 1D ISLR along axis 1",
    },
)
def separable_islr_2d(islr0: float, islr1: float) -> float:
    """2D ISLR of a separable impulse response from its two 1D ISLRs.

    With linear ratios ``I = P_side / P_main`` the 2D ratio is ``(1 + I_x)(1 + I_y) - 1``.
    For equal, small ratios this is about ``ISLR_x + 3 dB``.

    Parameters
    ----------
    islr0, islr1 : float
        1D ISLRs in dB, finite.

    Returns
    -------
    float
        2D ISLR in dB.

    Raises
    ------
    ValueError
        If either input is not finite.
    """
    if not math.isfinite(islr0):
        raise ValueError(f"islr0 must be finite, got {islr0}.")
    if not math.isfinite(islr1):
        raise ValueError(f"islr1 must be finite, got {islr1}.")
    ix = 10 ** (islr0 / 10)
    iy = 10 ** (islr1 / 10)
    return float(10 * np.log10(ix + iy + ix * iy))
