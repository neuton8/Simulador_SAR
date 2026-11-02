"""Image SNR of a focused point target: noise floor and measured SNR."""

import math

import numpy as np

from sar_sim.core.registry import primitive


@primitive(
    name="noise_floor",
    group="quality",
    equation=r"\hat{N} = \frac{\operatorname{median}_k |s_k|^{2}}{\ln 2}",
    symbols={
        "\\hat{N}": "noise power estimate (image power unit)",
        "s_k": "image samples around the target",
        "\\ln 2": "median of a unit-mean exponential distribution",
    },
)
def noise_floor(samples: np.ndarray) -> float:
    """Mean power of complex circular Gaussian noise from the median of the sample power.

    |s|^2 of circular Gaussian noise is exponential, with median sigma^2 ln 2, so a few bright
    samples (sidelobes, other targets) barely move the estimate.

    Parameters
    ----------
    samples : array_like
        Complex image samples of any shape (flattened), at least one.

    Returns
    -------
    float
        Noise power estimate in the image's power unit.

    Raises
    ------
    ValueError
        If ``samples`` is empty or holds a non-finite value.
    """
    samples = np.asarray(samples)
    if samples.size == 0:
        raise ValueError(f"samples must hold at least one value, got {samples.size}.")
    if not np.all(np.isfinite(samples)):
        raise ValueError("samples must be finite.")
    return float(np.median(np.abs(samples) ** 2)) / math.log(2)


@primitive(
    name="measured_image_snr",
    group="quality",
    equation=r"\mathrm{SNR}_{meas} = 10\log_{10}\frac{|h_p|^{2} - \hat{N}}{\hat{N}}",
    symbols={
        "\\mathrm{SNR}_{meas}": "measured image SNR (dB)",
        "|h_p|^{2}": "peak power of the interpolated chip",
        "\\hat{N}": "noise floor around the target",
    },
)
def measured_image_snr(peak_power: float, floor_power: float) -> float:
    """Image SNR of a target from its peak power and the noise floor around it.

    The floor is subtracted because E|A + n|^2 = |A|^2 + sigma^2.

    Parameters
    ----------
    peak_power : float
        |h_p|^2, peak power of the interpolated chip, > floor_power.
    floor_power : float
        Noise floor N-hat in the same unit, finite and > 0.

    Returns
    -------
    float
        SNR in dB.

    Raises
    ------
    ValueError
        If ``floor_power`` is not finite and > 0, or ``peak_power`` is not finite and
        > ``floor_power``.
    """
    if not (math.isfinite(floor_power) and floor_power > 0):
        raise ValueError(f"floor_power must be finite and > 0, got {floor_power}.")
    if not (math.isfinite(peak_power) and peak_power > floor_power):
        raise ValueError(
            f"peak_power must be finite and > floor_power ({floor_power}), got {peak_power}."
        )
    return 10 * math.log10((peak_power - floor_power) / floor_power)
