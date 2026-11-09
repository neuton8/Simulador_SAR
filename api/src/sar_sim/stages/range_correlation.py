"""Range correlation block: time-domain pulse compression of every range line."""

import math
from dataclasses import replace

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block
from sar_sim.core.registry import Param, Step, stage
from sar_sim.primitives.echo.sampling import sample_times
from sar_sim.primitives.processing.correlation import replica_correlation, replica_lags
from sar_sim.primitives.processing.snr_loss import matched_filter_snr_loss
from sar_sim.primitives.signal.chirp import chirp
from sar_sim.primitives.signal.window import (
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)


@block(
    name="range_correlation",
    title="Range correlation",
    category="range",
    accepts=Domains("time", None),
    produces=Domains(None, None),
    scenario=("pulse_duration", "chirp_rate", "sampling_rate"),
    chunk="rows",
)
@stage(
    name="range_correlation",
    title="Range correlation",
    params=[
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("sampling_rate", unit="Hz", symbol="f_s"),
        Param("window", unit="", description="rectangular, kaiser, hamming, hann or taylor"),
        Param("kaiser_beta", unit="", symbol="\\beta"),
        Param("taylor_nbar", unit="", symbol="\\bar{n}"),
        Param("taylor_sidelobe_level", unit="dB", symbol="\\mathrm{SLL}"),
    ],
    primitives=[
        replica_lags,
        sample_times,
        chirp,
        rectangular_window,
        kaiser_window,
        hamming_window,
        hann_window,
        taylor_window,
        replica_correlation,
        matched_filter_snr_loss,
    ],
    steps=(
        Step(
            title="Replica",
            text=(
                r"The replica is the transmitted chirp sampled at the lags $l/f_s$ of the pulse, "
                r"weighted by the window (Signal's by default): $M = Tf_s$ samples (1200 in the "
                r"default scene)."
            ),
            equation=(
                r"r_l = w(\tau_l)\, s(\tau_l), \quad \tau_l = \frac{l}{f_s}, \quad "
                r"-\frac{T}{2} \le \tau_l < \frac{T}{2}"
            ),
            primitives=(replica_lags, sample_times, chirp, kaiser_window),
        ),
        Step(
            title="Correlate every range line",
            text=(
                r"Every range line is correlated with the replica sample by sample, the matched "
                r"filter in the time domain. It equals Range FFT, Range matched filter and Range "
                r"IFFT with zero padding, at $NM$ products per line instead of $N\log N$; each "
                r"echo becomes a peak about $1/B$ wide at $2R(\eta)/c$."
            ),
            equation=(
                r"s_{rc}(\tau_n, \eta) = \frac{1}{f_s}\sum_{i=0}^{M-1} "
                r"s(\tau_{n+l_0+i}, \eta)\, w_i\, s^{*}(\tau_{l_0+i})"
            ),
            primitives=(replica_correlation,),
        ),
        Step(
            title="SNR loss of the window",
            text=(
                r"A window lowers the peak more than the noise, so the image SNR falls below the "
                r"ideal $BT$ gain by $L_r$ (Kaiser 2.5: $-0.36$ dB; rectangular: 0 dB). The loss "
                r"is recorded on the data for the Point-target analysis."
            ),
            equation=(
                r"L_r = 10\log_{10}\frac{\left(\sum_{k=1}^{M} w_k\right)^{2}}"
                r"{M\sum_{k=1}^{M} w_k^{2}}"
            ),
            primitives=(matched_filter_snr_loss,),
        ),
    ),
)
def range_correlation(
    data: ProcessingData,
    pulse_duration: float,
    chirp_rate: float,
    sampling_rate: float,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
) -> ProcessingData:
    """Correlate every range line with the windowed chirp replica (matched filter in time).

    Parameters
    ----------
    data : ProcessingData
        Matrix with a range time axis sampled at ``sampling_rate``.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Signed chirp rate K in Hz/s, nonzero.
    sampling_rate : float
        Complex range sampling rate f_s in Hz, > 0.
    window : str, default "kaiser"
        One of rectangular, kaiser, hamming, hann, taylor.
    kaiser_beta : float, default 2.5
        Kaiser roll-off, >= 0.
    taylor_nbar : int, default 4
        Taylor nbar, >= 1.
    taylor_sidelobe_level : float, default 30.0
        Taylor sidelobe level in dB, > 0.

    Returns
    -------
    ProcessingData
        Range-compressed matrix in time, same shape and axes as ``data``, with
        ``range_snr_loss`` increased by the window's SNR loss (dB).

    Raises
    ------
    ValueError
        If the range axis is not in the time domain, ``window`` is unknown or the sampling rate
        differs from the one of the data.
    """
    if data.range.domain != "time":
        raise ValueError(f"range_correlation needs range time data, got range {data.range.domain}.")
    if not math.isclose(data.range.rate, sampling_rate, rel_tol=1e-12):
        raise ValueError(
            f"sampling_rate {sampling_rate} differs from the data rate {data.range.rate}."
        )
    window_args = {
        "kaiser_beta": kaiser_beta,
        "taylor_nbar": taylor_nbar,
        "taylor_sidelobe_level": taylor_sidelobe_level,
    }
    lags = replica_lags(0.0, pulse_duration, sampling_rate)
    t = sample_times(lags, 0, sampling_rate)
    weights = evaluate_window(window, t, pulse_duration, **window_args)
    replica = chirp(t, pulse_duration, chirp_rate)
    out = np.empty(data.data.shape, dtype=np.complex64)
    for row in range(out.shape[0]):
        out[row] = replica_correlation(
            data.data[row], replica, weights, int(lags[0]), sampling_rate
        )
    loss = matched_filter_snr_loss(np.ones(lags.size), weights)
    return replace(data, data=out, range_snr_loss=(data.range_snr_loss or 0.0) + loss)
