"""Point-target analysis stage: range compression and image quality parameters."""

from dataclasses import dataclass

import numpy as np

from sar_sim.core.quantity import params_of
from sar_sim.core.registry import Param, stage
from sar_sim.core.scenario import Chirp
from sar_sim.primitives.processing.matched_filter import (
    FILTER_DESIGNS,
    analytic_matched_filter,
    pulse_compression,
    replica_matched_filter,
)
from sar_sim.primitives.quality.chip import interpolated_chip, peak_index
from sar_sim.primitives.quality.metrics import (
    impulse_response_width,
    integrated_sidelobe_ratio,
    irw_broadening,
    peak_sidelobe_ratio,
    samples_per_resolution,
)
from sar_sim.primitives.quality.peak import peak_magnitude, peak_phase, peak_position
from sar_sim.primitives.signal.axes import frequency_axis, time_axis
from sar_sim.primitives.signal.chirp import chirp
from sar_sim.primitives.signal.parameters import (
    bandwidth,
    chirp_num_samples,
    fft_length,
    oversampling_ratio,
    resolution_3db,
    time_bandwidth_product,
)
from sar_sim.primitives.signal.spectrum import fourier_transform
from sar_sim.primitives.signal.window import (
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)


@dataclass(frozen=True)
class PointTargetAnalysis:
    """The compressed echo of a point target, its interpolated chip and quality parameters.

    ``time`` to ``compressed`` have length N_FFT; ``chip_time`` and ``chip`` length M * U.
    """

    time: np.ndarray  # fast time (s)
    frequency: np.ndarray  # (Hz)
    echo: np.ndarray  # complex, the chirp delayed by t_0
    matched_filter: np.ndarray  # complex, frequency domain
    compressed: np.ndarray  # complex, after pulse compression
    chip_time: np.ndarray  # (s)
    chip: np.ndarray  # complex, upsampled around the peak
    peak_position: float  # (s)
    peak_magnitude: float
    peak_phase: float  # (rad)
    irw: float  # impulse response width (s)
    irw_samples: float  # IRW in samples of f_s
    irw_broadening: float  # IRW over the unweighted 0.886 / B
    pslr: float  # (dB)
    islr: float  # (dB)
    resolution_3db_rect: float  # rectangular window (s)
    bandwidth: float  # (Hz)
    oversampling_ratio: float  # f_s / B
    time_bandwidth_product: float  # |K| T^2
    fft_length: int  # N_FFT


@stage(
    name="point_target_analysis",
    title="Point-target analysis",
    params=[
        *params_of(Chirp),
        Param("window", unit="", description="rectangular, kaiser, hamming, hann or taylor"),
        Param("kaiser_beta", unit="", symbol="\\beta"),
        Param("taylor_nbar", unit="", symbol="\\bar{n}"),
        Param("taylor_sidelobe_level", unit="dB", symbol="\\mathrm{SLL}"),
        Param("filter_design", unit="", description="replica or analytic"),
        Param("target_delay", unit="s", symbol="t_0"),
        Param("chip_size", unit="samples", symbol="M"),
        Param("upsample_factor", unit="", symbol="U"),
        Param("main_lobe_factor", unit="", symbol="\\alpha"),
    ],
    primitives=[
        chirp_num_samples,
        fft_length,
        time_axis,
        frequency_axis,
        chirp,
        fourier_transform,
        rectangular_window,
        kaiser_window,
        hamming_window,
        hann_window,
        taylor_window,
        bandwidth,
        replica_matched_filter,
        analytic_matched_filter,
        pulse_compression,
        peak_index,
        interpolated_chip,
        impulse_response_width,
        samples_per_resolution,
        irw_broadening,
        peak_sidelobe_ratio,
        integrated_sidelobe_ratio,
        peak_position,
        peak_magnitude,
        peak_phase,
        resolution_3db,
        oversampling_ratio,
        time_bandwidth_product,
    ],
)
def point_target_analysis(
    pulse_duration: float,
    chirp_rate: float,
    sampling_rate: float,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
    filter_design: str = "replica",
    target_delay: float = 0.0,
    chip_size: int = 32,
    upsample_factor: int = 16,
    main_lobe_factor: float = 2.8,
) -> PointTargetAnalysis:
    """Compress the echo of a point target and measure its quality parameters.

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
    filter_design : str, default "replica"
        ``"replica"`` or ``"analytic"``.
    target_delay : float, default 0.0
        Echo delay t_0 in seconds.
    chip_size : int, default 32
        Chip length M in samples, >= 4.
    upsample_factor : int, default 16
        Chip upsampling factor U, >= 1.
    main_lobe_factor : float, default 2.8
        ISLR main-lobe width as a multiple of the IRW, > 0.

    Returns
    -------
    PointTargetAnalysis
        The echo, matched filter and compressed signal (length N_FFT), the chip (length
        M * U) and the quality parameters.

    Raises
    ------
    ValueError
        If ``filter_design`` or ``window`` is unknown, or any argument is invalid.
    """
    if filter_design not in FILTER_DESIGNS:
        raise ValueError(f"filter_design must be one of {FILTER_DESIGNS}, got {filter_design!r}.")
    window_args = {
        "kaiser_beta": kaiser_beta,
        "taylor_nbar": taylor_nbar,
        "taylor_sidelobe_level": taylor_sidelobe_level,
    }
    n_fft = fft_length(chirp_num_samples(pulse_duration, sampling_rate))
    t = time_axis(n_fft, sampling_rate)
    f = frequency_axis(n_fft, sampling_rate)
    echo = chirp(t, pulse_duration, chirp_rate, delay=target_delay)
    spectrum = fourier_transform(echo, sampling_rate)
    if filter_design == "replica":
        matched = replica_matched_filter(
            chirp(t, pulse_duration, chirp_rate),
            evaluate_window(window, t, pulse_duration, **window_args),
            sampling_rate,
        )
    else:
        matched = analytic_matched_filter(
            f,
            chirp_rate,
            evaluate_window(window, f, bandwidth(pulse_duration, chirp_rate), **window_args),
        )
    compressed = pulse_compression(spectrum, matched, sampling_rate)
    (n0,) = peak_index(compressed)
    chip_time, chip = interpolated_chip(t, compressed, n0, chip_size, upsample_factor)
    irw = impulse_response_width(chip_time, chip)
    return PointTargetAnalysis(
        time=t,
        frequency=f,
        echo=echo,
        matched_filter=matched,
        compressed=compressed,
        chip_time=chip_time,
        chip=chip,
        peak_position=peak_position(chip_time, chip),
        peak_magnitude=peak_magnitude(chip),
        peak_phase=peak_phase(chip),
        irw=irw,
        irw_samples=samples_per_resolution(irw, sampling_rate),
        irw_broadening=irw_broadening(irw, pulse_duration, chirp_rate),
        pslr=peak_sidelobe_ratio(chip),
        islr=integrated_sidelobe_ratio(chip_time, chip, irw, main_lobe_factor),
        resolution_3db_rect=resolution_3db(pulse_duration, chirp_rate),
        bandwidth=bandwidth(pulse_duration, chirp_rate),
        oversampling_ratio=oversampling_ratio(sampling_rate, pulse_duration, chirp_rate),
        time_bandwidth_product=time_bandwidth_product(pulse_duration, chirp_rate),
        fft_length=n_fft,
    )
