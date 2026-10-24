"""1D point-target quality metrics: IRW, PSLR, ISLR."""

import numpy as np

from sar_sim.core.registry import Param, primitive


def _check_chip(axis: np.ndarray, chip: np.ndarray) -> None:
    """Raise ValueError unless ``axis`` and ``chip`` are 1D, equal-length, with >= 3 samples."""
    if axis.ndim != 1 or chip.shape != axis.shape:
        raise ValueError(
            f"axis and chip must be 1D with equal length, got {axis.shape} and {chip.shape}."
        )
    if axis.size < 3:
        raise ValueError(f"chip must have at least 3 samples, got {axis.size}.")


def _first_null(mag: np.ndarray, peak: int, direction: int) -> int:
    """Index of the first local minimum walking away from ``peak``."""
    i = peak
    while True:
        j = i + direction
        if j < 0 or j >= len(mag) or mag[j] > mag[i]:
            return i
        i = j


def _level_crossing(
    axis: np.ndarray, mag: np.ndarray, peak: int, level: float, direction: int
) -> float:
    """Linearly interpolated axis value where ``mag`` first drops to ``level``.

    Raises ValueError if no crossing lies inside the chip.
    """
    i = peak
    while True:
        j = i + direction
        if j < 0 or j >= len(mag):
            raise ValueError("-3 dB crossing not found inside the chip; increase chip_size.")
        if mag[j] <= level:
            return float(axis[i] + (level - mag[i]) * (axis[j] - axis[i]) / (mag[j] - mag[i]))
        i = j


@primitive(
    name="impulse_response_width",
    group="quality",
    equation=(
        r"\mathrm{IRW} = \tilde{t}_{+} - \tilde{t}_{-}, \quad "
        r"\left|\tilde{h}(\tilde{t}_{\pm})\right| = \frac{|h_p|}{\sqrt{2}}"
    ),
    symbols={
        "\\mathrm{IRW}": "impulse response width (axis unit)",
        "\\tilde{t}_{+}": "right -3 dB crossing",
        "\\tilde{t}_{-}": "left -3 dB crossing",
        "\\tilde{t}_{\\pm}": "-3 dB crossings",
        "\\tilde{h}": "interpolated chip",
        "|h_p|": "peak magnitude",
    },
)
def impulse_response_width(axis: np.ndarray, chip: np.ndarray) -> float:
    """Width of the main lobe measured 3 dB below the peak.

    Parameters
    ----------
    axis : array_like
        Increasing 1D chip axis.
    chip : array_like
        1D complex chip, same length as ``axis``.

    Returns
    -------
    float
        IRW in the unit of ``axis``.

    Raises
    ------
    ValueError
        If ``axis`` and ``chip`` differ in shape, are not 1D, have fewer than 3 samples, the
        peak is zero, or a -3 dB crossing lies outside the chip.
    """
    axis = np.asarray(axis, dtype=float)
    chip = np.asarray(chip)
    _check_chip(axis, chip)
    mag = np.abs(chip)
    peak = int(np.argmax(mag))
    if mag[peak] <= 0:
        raise ValueError("chip peak must be > 0.")
    level = mag[peak] / np.sqrt(2)
    return _level_crossing(axis, mag, peak, level, +1) - _level_crossing(axis, mag, peak, level, -1)


@primitive(
    name="peak_sidelobe_ratio",
    group="quality",
    equation=(
        r"\mathrm{PSLR} = 20\log_{10}\frac{\max_{m \notin \mathcal{M}} "
        r"\left|\tilde{h}[m]\right|}{|h_p|}"
    ),
    symbols={
        "\\mathrm{PSLR}": "peak sidelobe ratio (dB)",
        "\\tilde{h}": "interpolated chip",
        "m": "chip sample index",
        "\\mathcal{M}": "main-lobe region between the first nulls",
        "|h_p|": "peak magnitude",
    },
)
def peak_sidelobe_ratio(chip: np.ndarray) -> float:
    """Ratio of the highest sidelobe to the main-lobe peak, in dB.

    The main lobe spans the first local minima (nulls) on each side of the peak.

    Parameters
    ----------
    chip : array_like
        1D complex chip containing the main lobe and at least one sidelobe on each side.

    Returns
    -------
    float
        PSLR in dB (negative).

    Raises
    ------
    ValueError
        If ``chip`` is not 1D, has fewer than 3 samples, its peak is zero, or it has no
        sidelobe on one of its two sides.
    """
    chip = np.asarray(chip)
    if chip.ndim != 1 or chip.size < 3:
        raise ValueError(f"chip must be 1D with at least 3 samples, got shape {chip.shape}.")
    mag = np.abs(chip)
    peak = int(np.argmax(mag))
    if mag[peak] <= 0:
        raise ValueError("chip peak must be > 0.")
    nl = _first_null(mag, peak, -1)
    nr = _first_null(mag, peak, +1)
    if nl == 0 or nr == len(mag) - 1:
        raise ValueError("no sidelobe inside the chip; increase chip_size.")
    sidelobes = np.concatenate([mag[:nl], mag[nr + 1 :]])
    return float(20 * np.log10(sidelobes.max() / mag[peak]))


@primitive(
    name="integrated_sidelobe_ratio",
    group="quality",
    equation=(
        r"\mathrm{ISLR} = 10\log_{10}\frac{P_{total} - P_{main}}{P_{main}}, \quad "
        r"P_{main} = \sum_{|\tilde{t}_m - t_p| \le \alpha\,\mathrm{IRW}/2} "
        r"\left|\tilde{h}[m]\right|^{2}"
    ),
    symbols={
        "\\mathrm{ISLR}": "integrated sidelobe ratio (dB)",
        "P_{total}": "total power",
        "P_{main}": "main-lobe power",
        "\\tilde{t}": "chip coordinates",
        "t_p": "peak position",
        "\\alpha": "main-lobe width factor",
        "\\mathrm{IRW}": "impulse response width (axis unit)",
        "\\tilde{h}": "interpolated chip",
        "m": "chip sample index",
    },
    params=[Param("main_lobe_factor", unit="", symbol="\\alpha")],
)
def integrated_sidelobe_ratio(
    axis: np.ndarray, chip: np.ndarray, irw: float, main_lobe_factor: float = 2.8
) -> float:
    """Sidelobe power relative to main-lobe power, in dB.

    The main lobe is the interval of half-width ``main_lobe_factor * irw / 2`` around the peak.

    Parameters
    ----------
    axis : array_like
        Increasing 1D chip axis.
    chip : array_like
        1D complex chip, same length as ``axis``.
    irw : float
        Impulse response width in the unit of ``axis``, > 0.
    main_lobe_factor : float, default 2.8
        Main-lobe width as a multiple of the IRW, > 0.

    Returns
    -------
    float
        ISLR in dB.

    Raises
    ------
    ValueError
        If the inputs are inconsistent, ``irw <= 0``, ``main_lobe_factor <= 0`` or no
        power lies outside the main lobe.
    """
    axis = np.asarray(axis, dtype=float)
    chip = np.asarray(chip)
    _check_chip(axis, chip)
    if irw <= 0:
        raise ValueError(f"irw must be > 0, got {irw}.")
    if main_lobe_factor <= 0:
        raise ValueError(f"main_lobe_factor must be > 0, got {main_lobe_factor}.")
    power = np.abs(chip) ** 2
    peak_pos = axis[int(np.argmax(power))]
    main = np.abs(axis - peak_pos) <= main_lobe_factor * irw / 2
    p_main = power[main].sum()
    p_side = power.sum() - p_main
    if p_side <= 0:
        raise ValueError("no power outside the main lobe; increase chip_size.")
    return float(10 * np.log10(p_side / p_main))


@primitive(
    name="irw_broadening",
    group="quality",
    equation=r"\gamma_w = \frac{\mathrm{IRW}\,|K|\,T}{0.886}",
    symbols={
        "\\gamma_w": "window IRW broadening factor",
        "\\mathrm{IRW}": "impulse response width (s)",
        "K": "chirp rate (Hz/s)",
        "T": "pulse duration (s)",
    },
    params=[
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
    ],
)
def irw_broadening(irw: float, pulse_duration: float, chirp_rate: float) -> float:
    """IRW broadening relative to the unweighted 0.886 / B resolution.

    Parameters
    ----------
    irw : float
        Measured impulse response width in seconds, > 0.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.

    Returns
    -------
    float
        Dimensionless gamma_w (1 for a rectangular window).

    Raises
    ------
    ValueError
        If ``irw <= 0``, ``pulse_duration <= 0`` or ``chirp_rate == 0``.
    """
    if irw <= 0:
        raise ValueError(f"irw must be > 0, got {irw}.")
    if pulse_duration <= 0:
        raise ValueError(f"pulse_duration must be > 0, got {pulse_duration}.")
    if chirp_rate == 0:
        raise ValueError(f"chirp_rate must be nonzero, got {chirp_rate}.")
    return irw * abs(chirp_rate) * pulse_duration / 0.886


@primitive(
    name="relative_irw_broadening",
    group="quality",
    equation=r"\Delta_{\mathrm{IRW}} = 100\left(\frac{\mathrm{IRW}}{\mathrm{IRW}_0} - 1\right)",
    symbols={
        "\\Delta_{\\mathrm{IRW}}": "IRW broadening relative to the reference (%)",
        "\\mathrm{IRW}": "impulse response width (s)",
        "\\mathrm{IRW}_0": "reference IRW without phase error (s)",
    },
)
def relative_irw_broadening(irw: float, reference_irw: float) -> float:
    """IRW broadening in percent relative to a reference IRW.

    Parameters
    ----------
    irw : float
        Measured impulse response width in seconds, > 0.
    reference_irw : float
        Reference impulse response width in seconds, > 0.

    Returns
    -------
    float
        Broadening in percent (0 when equal to the reference).

    Raises
    ------
    ValueError
        If ``irw <= 0`` or ``reference_irw <= 0``.
    """
    if irw <= 0:
        raise ValueError(f"irw must be > 0, got {irw}.")
    if reference_irw <= 0:
        raise ValueError(f"reference_irw must be > 0, got {reference_irw}.")
    return float(100 * (irw / reference_irw - 1))


@primitive(
    name="samples_per_resolution",
    group="quality",
    equation=r"\frac{\rho}{\Delta t} = \rho\, f_s",
    symbols={
        "\\rho": "3 dB resolution (s)",
        "\\Delta t": "sampling period 1/f_s (s)",
        "f_s": "sampling rate (Hz)",
    },
    params=[Param("sampling_rate", unit="Hz", symbol="f_s")],
)
def samples_per_resolution(irw: float, sampling_rate: float) -> float:
    """Resolution expressed in samples.

    Equals about ``0.886 * gamma_w * alpha_os``.

    Parameters
    ----------
    irw : float
        Impulse response width (resolution) in seconds, > 0.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    float
        Resolution in samples.

    Raises
    ------
    ValueError
        If ``irw <= 0`` or ``sampling_rate <= 0``.
    """
    if irw <= 0:
        raise ValueError(f"irw must be > 0, got {irw}.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    return irw * sampling_rate
