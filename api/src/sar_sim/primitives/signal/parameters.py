"""Derived chirp and sampling parameters."""

import math

from sar_sim.core.registry import Param, primitive

_PULSE = Param("pulse_duration", unit="s", symbol="T")
_RATE = Param("chirp_rate", unit="Hz/s", symbol="K")
_FS = Param("sampling_rate", unit="Hz", symbol="f_s")


def _check_pulse(pulse_duration: float) -> None:
    """Raise ValueError unless ``pulse_duration > 0``."""
    if pulse_duration <= 0:
        raise ValueError(f"pulse_duration must be > 0, got {pulse_duration}.")


def _check_rate(chirp_rate: float) -> None:
    """Raise ValueError if ``chirp_rate`` is zero."""
    if chirp_rate == 0:
        raise ValueError(f"chirp_rate must be nonzero, got {chirp_rate}.")


def _check_fs(sampling_rate: float) -> None:
    """Raise ValueError unless ``sampling_rate > 0``."""
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")


@primitive(
    name="bandwidth",
    group="signal",
    equation=r"B = |K|\,T",
    symbols={"B": "bandwidth (Hz)", "K": "chirp rate (Hz/s)", "T": "pulse duration (s)"},
    params=[_PULSE, _RATE],
)
def bandwidth(pulse_duration: float, chirp_rate: float) -> float:
    """Bandwidth of a linear FM pulse.

    Parameters
    ----------
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero (sign gives up/down chirp).

    Returns
    -------
    float
        Bandwidth B in Hz.

    Raises
    ------
    ValueError
        If ``pulse_duration <= 0`` or ``chirp_rate == 0``.
    """
    _check_pulse(pulse_duration)
    _check_rate(chirp_rate)
    return abs(chirp_rate) * pulse_duration


@primitive(
    name="time_bandwidth_product",
    group="signal",
    equation=r"\mathrm{TBP} = |K|\,T^{2}",
    symbols={
        "\\mathrm{TBP}": "time-bandwidth product",
        "K": "chirp rate (Hz/s)",
        "T": "pulse duration (s)",
    },
    params=[_PULSE, _RATE],
)
def time_bandwidth_product(pulse_duration: float, chirp_rate: float) -> float:
    """Time-bandwidth product of a linear FM pulse.

    Approximately equal to the compression ratio. The principle of stationary
    phase is accurate when TBP > 100.

    Parameters
    ----------
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.

    Returns
    -------
    float
        Dimensionless TBP.

    Raises
    ------
    ValueError
        If ``pulse_duration <= 0`` or ``chirp_rate == 0``.
    """
    _check_pulse(pulse_duration)
    _check_rate(chirp_rate)
    return abs(chirp_rate) * pulse_duration**2


@primitive(
    name="oversampling_ratio",
    group="signal",
    equation=r"\alpha_{os} = \frac{f_s}{|K|\,T}",
    symbols={
        "\\alpha_{os}": "oversampling ratio",
        "f_s": "sampling rate (Hz)",
        "K": "chirp rate (Hz/s)",
        "T": "pulse duration (s)",
    },
    params=[_FS, _PULSE, _RATE],
)
def oversampling_ratio(sampling_rate: float, pulse_duration: float, chirp_rate: float) -> float:
    """Ratio of sampling rate to signal bandwidth.

    Values between 1.1 and 1.4 are typical; values below 1 alias.

    Parameters
    ----------
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.

    Returns
    -------
    float
        Dimensionless oversampling ratio.

    Raises
    ------
    ValueError
        If ``sampling_rate <= 0``, ``pulse_duration <= 0`` or ``chirp_rate == 0``.
    """
    _check_fs(sampling_rate)
    _check_pulse(pulse_duration)
    _check_rate(chirp_rate)
    return sampling_rate / (abs(chirp_rate) * pulse_duration)


@primitive(
    name="chirp_num_samples",
    group="signal",
    equation=r"N_p = \operatorname{round}(T f_s)",
    symbols={
        "N_p": "samples in the pulse",
        "T": "pulse duration (s)",
        "f_s": "sampling rate (Hz)",
    },
    params=[_PULSE, _FS],
)
def chirp_num_samples(pulse_duration: float, sampling_rate: float) -> int:
    """Number of samples spanned by the pulse.

    Parameters
    ----------
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0.

    Returns
    -------
    int
        Number of samples N_p, >= 1.

    Raises
    ------
    ValueError
        If ``pulse_duration <= 0``, ``sampling_rate <= 0`` or the pulse holds less than one sample.
    """
    _check_pulse(pulse_duration)
    _check_fs(sampling_rate)
    n = round(pulse_duration * sampling_rate)
    if n < 1:
        raise ValueError(
            "pulse_duration * sampling_rate must round to >= 1 sample, "
            f"got {pulse_duration * sampling_rate}."
        )
    return int(n)


@primitive(
    name="fft_length",
    group="signal",
    equation=r"N_{\mathrm{FFT}} = 2^{\lceil \log_2(2 N_p) \rceil}",
    symbols={"N_{\\mathrm{FFT}}": "FFT length", "N_p": "samples in the pulse"},
)
def fft_length(num_samples: int) -> int:
    """Smallest power of two that is at least twice the pulse length.

    Parameters
    ----------
    num_samples : int
        Samples in the pulse N_p, >= 1.

    Returns
    -------
    int
        FFT length, a power of two.

    Raises
    ------
    ValueError
        If ``num_samples < 1``.
    """
    if num_samples < 1:
        raise ValueError(f"num_samples must be >= 1, got {num_samples}.")
    return int(2 ** math.ceil(math.log2(2 * num_samples)))


@primitive(
    name="resolution_3db",
    group="signal",
    equation=r"\rho = \frac{0.886\,\gamma_w}{|K|\,T}",
    symbols={
        "\\rho": "3 dB resolution (s)",
        "\\gamma_w": "window IRW broadening factor",
        "K": "chirp rate (Hz/s)",
        "T": "pulse duration (s)",
    },
    params=[_PULSE, _RATE, Param("broadening_factor", unit="", symbol="\\gamma_w")],
)
def resolution_3db(
    pulse_duration: float, chirp_rate: float, broadening_factor: float = 1.0
) -> float:
    """3 dB resolution after pulse compression.

    Parameters
    ----------
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.
    broadening_factor : float, default 1.0
        IRW broadening gamma_w caused by the smoothing window, > 0.

    Returns
    -------
    float
        Resolution rho in seconds.

    Raises
    ------
    ValueError
        If ``pulse_duration <= 0``, ``chirp_rate == 0`` or ``broadening_factor <= 0``.
    """
    _check_pulse(pulse_duration)
    _check_rate(chirp_rate)
    if broadening_factor <= 0:
        raise ValueError(f"broadening_factor must be > 0, got {broadening_factor}.")
    return 0.886 * broadening_factor / (abs(chirp_rate) * pulse_duration)
