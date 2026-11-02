"""Raw (demodulated baseband) echo of a point target."""

import numpy as np

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive
from sar_sim.primitives.signal.chirp import chirp


@primitive(
    name="point_target_echo",
    group="echo",
    equation=(
        r"s_0(\tau, \eta) = A_0\,w\,\mathrm{rect}\left(\frac{\tau - 2R(\eta)/c}{T}\right) "
        r"\exp\left\{-j\frac{4\pi f_0 R(\eta)}{c}\right\} "
        r"\exp\left\{j\pi K\left(\tau - \frac{2R(\eta)}{c}\right)^{2}\right\}"
    ),
    symbols={
        "s_0": "demodulated baseband raw signal of the target",
        "\\tau": "fast (range) time (s)",
        "\\eta": "slow (azimuth) time (s)",
        "A_0": "target amplitude: A_0, or sqrt(P_r) at each pulse in the radar-equation radiometry",
        "w": "two-way beam weight at each pulse",
        "R(\\eta)": "slant range at each pulse (m)",
        "c": "speed of light (m/s)",
        "T": "pulse duration (s)",
        "K": "chirp rate (Hz/s)",
        "f_0": "carrier frequency (Hz)",
        "\\mathrm{rect}": "1 on [-1/2, 1/2), 0 elsewhere",
    },
    params=[
        Param("amplitude", unit="", symbol="A_0"),
        Param("pulse_duration", unit="s", symbol="T"),
        Param("chirp_rate", unit="Hz/s", symbol="K"),
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
    ],
    reference="Handout eq. (5.41), (7.1)",
)
def point_target_echo(
    fast_time: np.ndarray,
    range_history: np.ndarray,
    beam_weight: np.ndarray,
    amplitude: float | np.ndarray,
    pulse_duration: float,
    chirp_rate: float,
    carrier_frequency: float,
) -> np.ndarray:
    """Demodulated echo of one point target: delayed chirp, carrier phase and beam weight.

    Handout eq. (5.41) / (7.1). ``w`` is the azimuth weight w_a(eta - eta_c) of the handout
    times the elevation weight of the target. Each range line is the transmitted chirp delayed
    by ``2 R(eta) / c``, evaluated at the exact sample times.

    Parameters
    ----------
    fast_time : array_like of float
        Fast time tau in seconds, shape (N, M): the sample times of each range line.
    range_history : array_like of float
        Slant range R(eta) in meters, shape (N,), all > 0.
    beam_weight : array_like of float
        Two-way beam weight w, shape (N,).
    amplitude : float or array_like of float
        Target amplitude: A_0 (scalar) or one amplitude per line, shape (N,), such as
        sqrt(P_r) of the radar equation. Finite and > 0.
    pulse_duration : float
        Pulse duration T in seconds, > 0.
    chirp_rate : float
        Chirp rate K in Hz/s, nonzero.
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.

    Returns
    -------
    numpy.ndarray
        Shape (N, M), complex128.

    Raises
    ------
    ValueError
        If ``fast_time`` is not 2D, ``range_history`` or ``beam_weight`` do not have shape
        (N,), a range is ``<= 0``, ``amplitude`` is neither a scalar nor of shape (N,),
        not finite or ``<= 0``, ``pulse_duration <= 0``, ``chirp_rate == 0`` or
        ``carrier_frequency <= 0``.
    """
    fast_time = np.asarray(fast_time, dtype=float)
    range_history = np.asarray(range_history, dtype=float)
    beam_weight = np.asarray(beam_weight, dtype=float)
    if fast_time.ndim != 2:
        raise ValueError(f"fast_time must be 2D, got {fast_time.ndim}D.")
    lines = fast_time.shape[0]
    if range_history.shape != (lines,):
        raise ValueError(f"range_history must have shape ({lines},), got {range_history.shape}.")
    if beam_weight.shape != (lines,):
        raise ValueError(f"beam_weight must have shape ({lines},), got {beam_weight.shape}.")
    if np.any(range_history <= 0):
        raise ValueError("range_history must be > 0.")
    amplitude = np.asarray(amplitude, dtype=float)
    if amplitude.ndim not in (0, 1) or (amplitude.ndim == 1 and amplitude.shape != (lines,)):
        raise ValueError(
            f"amplitude must be a scalar or have shape ({lines},), got {amplitude.shape}."
        )
    if not np.all(np.isfinite(amplitude)) or np.any(amplitude <= 0):
        raise ValueError(f"amplitude must be finite and > 0, got {amplitude}.")
    _check_positive("pulse_duration", pulse_duration)
    if chirp_rate == 0:
        raise ValueError(f"chirp_rate must be nonzero, got {chirp_rate}.")
    _check_positive("carrier_frequency", carrier_frequency)
    delay = 2 * range_history / SPEED_OF_LIGHT
    phase = np.exp(-4j * np.pi * carrier_frequency * range_history / SPEED_OF_LIGHT)
    pulse = chirp(fast_time - delay[:, None], pulse_duration, chirp_rate)
    return (amplitude * beam_weight * phase)[:, None] * pulse
