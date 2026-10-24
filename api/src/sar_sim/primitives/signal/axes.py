"""Centered time and frequency axes."""

import numpy as np

from sar_sim.core.registry import Param, primitive


@primitive(
    name="time_axis",
    group="signal",
    equation=r"t_n = \frac{n - \lfloor N/2 \rfloor}{f_s}",
    symbols={
        "t_n": "sample time (s)",
        "n": "sample index",
        "N": "number of samples",
        "f_s": "sampling rate (Hz)",
    },
    params=[Param("sampling_rate", unit="Hz", symbol="f_s")],
)
def time_axis(num_samples: int, sampling_rate: float) -> np.ndarray:
    """Centered time axis, zero at index ``num_samples // 2``.

    Parameters
    ----------
    num_samples : int
        Number of samples N, >= 1.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Shape ``(num_samples,)``, float64, in seconds.

    Raises
    ------
    ValueError
        If ``num_samples < 1`` or ``sampling_rate <= 0``.
    """
    if num_samples < 1:
        raise ValueError(f"num_samples must be >= 1, got {num_samples}.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    return (np.arange(num_samples) - num_samples // 2) / sampling_rate


@primitive(
    name="frequency_axis",
    group="signal",
    equation=r"f_k = \left(k - \lfloor N/2 \rfloor\right)\frac{f_s}{N}",
    symbols={
        "f_k": "frequency bin (Hz)",
        "k": "bin index",
        "N": "number of samples",
        "f_s": "sampling rate (Hz)",
    },
    params=[Param("sampling_rate", unit="Hz", symbol="f_s")],
)
def frequency_axis(num_samples: int, sampling_rate: float) -> np.ndarray:
    """Centered frequency axis (fftshift order), zero at index ``num_samples // 2``.

    Parameters
    ----------
    num_samples : int
        Number of bins N, >= 1.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Shape ``(num_samples,)``, float64, in Hz.

    Raises
    ------
    ValueError
        If ``num_samples < 1`` or ``sampling_rate <= 0``.
    """
    if num_samples < 1:
        raise ValueError(f"num_samples must be >= 1, got {num_samples}.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    return (np.arange(num_samples) - num_samples // 2) * sampling_rate / num_samples
