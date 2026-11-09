"""Range matched filter block: the range matched filter applied in range frequency.

C&W Fig. 6.1 calls it 'range compression'.
"""

import math
from dataclasses import replace

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block
from sar_sim.core.registry import Param, Step, stage
from sar_sim.primitives.processing.matched_filter import (
    FILTER_DESIGNS,
    analytic_matched_filter,
    range_matched_filtering,
    replica_matched_filter,
)
from sar_sim.primitives.processing.snr_loss import matched_filter_snr_loss
from sar_sim.primitives.signal.axes import frequency_axis, time_axis
from sar_sim.primitives.signal.chirp import chirp
from sar_sim.primitives.signal.parameters import bandwidth
from sar_sim.primitives.signal.window import (
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)


@block(
    name="range_compression",
    title="Range matched filter",
    category="range",
    accepts=Domains("frequency", None),
    produces=Domains(None, None),
    scenario=("pulse_duration", "chirp_rate", "sampling_rate"),
    chunk="rows",
)
@stage(
    name="range_compression",
    title="Range matched filter",
    params=[
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("sampling_rate", unit="Hz", symbol="f_s"),
        Param("window", unit="", description="rectangular, kaiser, hamming, hann or taylor"),
        Param("kaiser_beta", unit="", symbol="\\beta"),
        Param("taylor_nbar", unit="", symbol="\\bar{n}"),
        Param("taylor_sidelobe_level", unit="dB", symbol="\\mathrm{SLL}"),
        Param("filter_design", unit="", description="replica or analytic"),
    ],
    primitives=[
        time_axis,
        frequency_axis,
        chirp,
        rectangular_window,
        kaiser_window,
        hamming_window,
        hann_window,
        taylor_window,
        bandwidth,
        replica_matched_filter,
        analytic_matched_filter,
        range_matched_filtering,
        matched_filter_snr_loss,
    ],
    steps=(
        Step(
            title="Matched filter",
            text=(
                r"The filter is the conjugate spectrum of the windowed replica of the "
                r"transmitted chirp (replica), or its stationary-phase form "
                r"$W(f_\tau)\,e^{j\pi f_\tau^2/K}$ (analytic), built on the padded length $N$ "
                r"so it matches the range spectrum bin by bin."
            ),
            equation=r"H(f_\tau) = \left\{\mathcal{F}\left[w(\tau)\, s(\tau)\right]\right\}^{*}",
            primitives=(
                time_axis,
                chirp,
                kaiser_window,
                replica_matched_filter,
                analytic_matched_filter,
            ),
        ),
        Step(
            title="Filter every range line",
            text=(
                r"Every range line is multiplied by the same filter. After a Range IFFT each "
                r"echo collapses to a peak about $1/B$ wide at its delay $2R(\eta)/c$, and the "
                r"target becomes a thin line that follows the range migration."
            ),
            equation=r"S_{rc}(f_\tau, \eta) = S(f_\tau, \eta)\,H(f_\tau)",
            primitives=(range_matched_filtering,),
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
def range_compression(
    data: ProcessingData,
    pulse_duration: float,
    chirp_rate: float,
    sampling_rate: float,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
    filter_design: str = "replica",
) -> ProcessingData:
    """Multiply every range line of a range spectrum by the matched filter of the chirp.

    Parameters
    ----------
    data : ProcessingData
        Matrix with a range frequency axis sampled at ``sampling_rate``.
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
    filter_design : str, default "replica"
        ``"replica"`` or ``"analytic"``.

    Returns
    -------
    ProcessingData
        Range-compressed spectrum, same shape and axes as ``data``, with ``range_snr_loss``
        increased by the window's SNR loss (dB).

    Raises
    ------
    ValueError
        If the range axis is not in the frequency domain, ``filter_design`` or ``window`` is
        unknown, the sampling rate differs from the one of the data, or the range line is
        shorter than the pulse.
    """
    if data.range.domain != "frequency":
        raise ValueError(
            f"range_compression needs range frequency data, got range {data.range.domain}."
        )
    if filter_design not in FILTER_DESIGNS:
        raise ValueError(f"filter_design must be one of {FILTER_DESIGNS}, got {filter_design!r}.")
    if not math.isclose(data.range.rate, sampling_rate, rel_tol=1e-12):
        raise ValueError(
            f"sampling_rate {sampling_rate} differs from the data rate {data.range.rate}."
        )
    n = data.range.length
    if n < pulse_duration * sampling_rate:
        raise ValueError(
            f"The range line has {n} samples, fewer than the pulse "
            f"({pulse_duration * sampling_rate:.1f})."
        )
    window_args = {
        "kaiser_beta": kaiser_beta,
        "taylor_nbar": taylor_nbar,
        "taylor_sidelobe_level": taylor_sidelobe_level,
    }
    t = time_axis(n, sampling_rate)
    f = frequency_axis(n, sampling_rate)
    if filter_design == "replica":
        weights = evaluate_window(window, t, pulse_duration, **window_args)
        support = (t >= -pulse_duration / 2) & (t < pulse_duration / 2)
        matched = replica_matched_filter(
            chirp(t, pulse_duration, chirp_rate), weights, sampling_rate
        )
    else:
        b = bandwidth(pulse_duration, chirp_rate)
        weights = evaluate_window(window, f, b, **window_args)
        support = (f >= -b / 2) & (f < b / 2)
        matched = analytic_matched_filter(f, chirp_rate, weights)
    loss = matched_filter_snr_loss(np.ones(int(support.sum())), weights[support])
    return replace(
        data,
        data=range_matched_filtering(data.data, matched),
        range_snr_loss=(data.range_snr_loss or 0.0) + loss,
    )
