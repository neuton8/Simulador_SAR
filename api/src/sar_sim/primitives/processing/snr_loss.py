"""SNR loss of a weighted matched filter against the ideal coherent gain."""

import math

import numpy as np

from sar_sim.core.registry import primitive


@primitive(
    name="matched_filter_snr_loss",
    group="processing",
    equation=(
        r"L = 10\log_{10}\frac{\left(\sum_{k=1}^{M} a_k w_k\right)^{2}}"
        r"{M\sum_{k=1}^{M} w_k^{2}}"
    ),
    symbols={
        "L": "SNR loss against the ideal gain M (dB)",
        "a_k": "signal envelope (1 = ideal)",
        "w_k": "window weight",
        "M": "samples in the window's support",
    },
)
def matched_filter_snr_loss(envelope: np.ndarray, weights: np.ndarray) -> float:
    """SNR gain of a weighted matched filter relative to the ideal gain M, in dB.

    Over the M samples of the window's support, a signal of envelope a_k (1 = ideal, e.g. the
    beam centre) in white noise, filtered with weights w_k, peaks at sum(a w) over a noise of
    sqrt(sum w^2); the ideal (a = w = 1) gives M. The loss is <= 0 dB when every a_k <= 1
    (Cauchy-Schwarz), and 0 dB for a rectangular window on a flat envelope.

    Parameters
    ----------
    envelope : array_like
        1D signal envelope a_k >= 0 on the support samples (range: ones; azimuth: the two-way
        azimuth pattern at each Doppler bin).
    weights : array_like
        1D window weights w_k >= 0, same shape.

    Returns
    -------
    float
        L in dB.

    Raises
    ------
    ValueError
        If the arrays are not 1D with the same shape, are empty, hold a negative or
        non-finite value, all weights are 0, or sum(a w) is 0.
    """
    a = np.asarray(envelope, dtype=float)
    w = np.asarray(weights, dtype=float)
    if a.ndim != 1 or w.shape != a.shape:
        raise ValueError(
            f"envelope and weights must be 1D with the same shape, got {a.shape} and {w.shape}."
        )
    if a.size == 0:
        raise ValueError(f"envelope and weights must hold at least one sample, got {a.size}.")
    if not (np.all(np.isfinite(a)) and np.all(np.isfinite(w))):
        raise ValueError("envelope and weights must be finite.")
    if np.any(a < 0):
        raise ValueError(f"envelope must be >= 0, got a minimum of {float(a.min())}.")
    if np.any(w < 0):
        raise ValueError(f"weights must be >= 0, got a minimum of {float(w.min())}.")
    if not np.any(w > 0):
        raise ValueError("weights must not be all zero.")
    signal = float(np.sum(a * w))
    if signal == 0:
        raise ValueError("sum(envelope * weights) must be > 0, got 0.")
    return 10 * math.log10(signal**2 / (a.size * float(np.sum(w**2))))
