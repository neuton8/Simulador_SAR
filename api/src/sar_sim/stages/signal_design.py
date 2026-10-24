"""Signal design stage: chirp, window, spectrum and derived parameters."""

import numpy as np

from sar_sim.core.registry import Param, stage
from sar_sim.primitives.signal.axes import frequency_axis, time_axis
from sar_sim.primitives.signal.chirp import chirp, chirp_phase, instantaneous_frequency
from sar_sim.primitives.signal.parameters import (
    bandwidth,
    chirp_num_samples,
    oversampling_ratio,
    resolution_3db,
    time_bandwidth_product,
)
from sar_sim.primitives.signal.spectrum import fourier_transform, posp_spectrum
from sar_sim.primitives.signal.window import (
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)


@stage(
    name="signal_design",
    title="Signal design",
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
        chirp_num_samples,
        time_axis,
        frequency_axis,
        chirp,
        chirp_phase,
        instantaneous_frequency,
        rectangular_window,
        kaiser_window,
        hamming_window,
        hann_window,
        taylor_window,
        fourier_transform,
        posp_spectrum,
        bandwidth,
        time_bandwidth_product,
        oversampling_ratio,
        resolution_3db,
    ],
)
def signal_design(
    pulse_duration: float,
    chirp_rate: float,
    sampling_rate: float,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
) -> dict[str, np.ndarray | float | int]:
    """Design the transmitted chirp and report its time/frequency behavior.

    Parameters
    ----------
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Signed chirp rate K in Hz/s, nonzero.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.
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
    dict
        Arrays (length N_p, float64 unless noted): ``time`` (s), ``chirp`` (complex),
        ``phase`` (rad), ``instantaneous_frequency`` (Hz), ``window`` (on the time axis),
        ``frequency`` (Hz), ``spectrum`` (complex DFT), ``posp_spectrum`` (complex).
        Scalars: ``bandwidth`` (Hz), ``time_bandwidth_product``, ``oversampling_ratio``,
        ``num_samples`` (int) and ``resolution_3db`` (s, rectangular window, gamma_w = 1).

    Raises
    ------
    ValueError
        If any argument is invalid or ``window`` is unknown.
    """
    n = chirp_num_samples(pulse_duration, sampling_rate)
    t = time_axis(n, sampling_rate)
    f = frequency_axis(n, sampling_rate)
    s = chirp(t, pulse_duration, chirp_rate)
    return {
        "time": t,
        "chirp": s,
        "phase": chirp_phase(t, chirp_rate),
        "instantaneous_frequency": instantaneous_frequency(t, chirp_rate),
        "window": evaluate_window(
            window,
            t,
            pulse_duration,
            kaiser_beta=kaiser_beta,
            taylor_nbar=taylor_nbar,
            taylor_sidelobe_level=taylor_sidelobe_level,
        ),
        "frequency": f,
        "spectrum": fourier_transform(s, sampling_rate),
        "posp_spectrum": posp_spectrum(f, pulse_duration, chirp_rate),
        "bandwidth": bandwidth(pulse_duration, chirp_rate),
        "time_bandwidth_product": time_bandwidth_product(pulse_duration, chirp_rate),
        "oversampling_ratio": oversampling_ratio(sampling_rate, pulse_duration, chirp_rate),
        "num_samples": n,
        "resolution_3db": resolution_3db(pulse_duration, chirp_rate),
    }
