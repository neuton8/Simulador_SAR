"""Range swath, receive window, range sampling and range resolution."""

import math

from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.registry import Param, primitive
from sar_sim.primitives.geometry.acquisition import _check_positive

_PULSE = Param("pulse_duration", unit="s", symbol="T")
_FS = Param("sampling_rate", unit="Hz", symbol="f_s")
_PRF = Param("prf", unit="Hz", symbol="\\mathrm{PRF}")
_NEAR = Param("near_range", unit="m", symbol="R_{near}")
_FAR = Param("far_range", unit="m", symbol="R_{far}")
_WINDOW = Param("receive_window", unit="s", symbol="T_{win}")


@primitive(
    name="swath_width",
    group="geometry",
    equation=r"W = R_{far} - R_{near}",
    symbols={
        "W": "swath width (m)",
        "R_{far}": "far edge range (m)",
        "R_{near}": "near edge range (m)",
    },
    params=[_NEAR, _FAR],
)
def swath_width(near_range: float, far_range: float) -> float:
    """Width of the illuminated swath, in whichever range the edges are given.

    Parameters
    ----------
    near_range : float
        Near edge range R_near in meters, > 0.
    far_range : float
        Far edge range R_far in meters, > near_range.

    Returns
    -------
    float
        Swath width W in meters.

    Raises
    ------
    ValueError
        If ``near_range <= 0`` or ``far_range <= near_range``.
    """
    _check_positive("near_range", near_range)
    if not far_range > near_range:
        raise ValueError(f"far_range must be > near_range ({near_range}), got {far_range}.")
    return far_range - near_range


@primitive(
    name="receive_window",
    group="geometry",
    equation=r"T_{win} = \frac{1}{\mathrm{PRF}} - T",
    symbols={
        "T_{win}": "longest receive window (s)",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
        "T": "pulse duration (s)",
    },
    params=[_PRF, _PULSE],
    reference="Handout p. 105",
)
def receive_window(prf: float, pulse_duration: float) -> float:
    """Longest echo-receive window between two transmissions (handout p.105).

    Parameters
    ----------
    prf : float
        Pulse repetition frequency in Hz, > 0.
    pulse_duration : float
        Pulse duration T in seconds, > 0.

    Returns
    -------
    float
        T_win in seconds.

    Raises
    ------
    ValueError
        If ``prf <= 0``, ``pulse_duration <= 0`` or the pulse leaves no receive window
        (``1/prf - pulse_duration <= 0``).
    """
    _check_positive("prf", prf)
    _check_positive("pulse_duration", pulse_duration)
    window = 1 / prf - pulse_duration
    if window <= 0:
        raise ValueError(
            f"The pulse leaves no receive window: 1/PRF - T = {window} s "
            f"(PRF {prf} Hz, T {pulse_duration} s)."
        )
    return window


@primitive(
    name="window_slant_extent",
    group="geometry",
    equation=r"\Delta R_{max} = \frac{c\,T_{win}}{2}",
    symbols={
        "\\Delta R_{max}": "slant-range extent that fits the receive window (m)",
        "c": "speed of light (m/s)",
        "T_{win}": "receive window (s)",
    },
    params=[_WINDOW],
    reference="Handout p. 105",
)
def window_slant_extent(receive_window: float) -> float:
    """Slant-range extent that fits in a receive window (handout p.105).

    Parameters
    ----------
    receive_window : float
        Receive window T_win in seconds, > 0.

    Returns
    -------
    float
        Slant-range extent in meters.

    Raises
    ------
    ValueError
        If ``receive_window <= 0``.
    """
    _check_positive("receive_window", receive_window)
    return SPEED_OF_LIGHT * receive_window / 2


@primitive(
    name="echo_duration",
    group="geometry",
    equation=r"T_{echo} = \frac{2\,(R_{far} - R_{near})}{c} + T",
    symbols={
        "T_{echo}": "duration of the echo of the whole swath (s)",
        "R_{far}": "far edge slant range (m)",
        "R_{near}": "near edge slant range (m)",
        "c": "speed of light (m/s)",
        "T": "pulse duration (s)",
    },
    params=[_NEAR, _FAR, _PULSE],
)
def echo_duration(near_range: float, far_range: float, pulse_duration: float) -> float:
    """Time during which echoes from the swath arrive at the receiver.

    Parameters
    ----------
    near_range : float
        Near edge slant range in meters, > 0.
    far_range : float
        Far edge slant range in meters, > near_range.
    pulse_duration : float
        Pulse duration T in seconds, > 0.

    Returns
    -------
    float
        T_echo in seconds.

    Raises
    ------
    ValueError
        If a range or the pulse duration is out of range.
    """
    width = swath_width(near_range, far_range)
    _check_positive("pulse_duration", pulse_duration)
    return 2 * width / SPEED_OF_LIGHT + pulse_duration


@primitive(
    name="samples_in_window",
    group="geometry",
    equation=r"N_{max} = \left\lfloor T_{win}\,f_s \right\rfloor",
    symbols={
        "N_{max}": "range samples the receive window can record",
        "T_{win}": "receive window (s)",
        "f_s": "complex sampling rate (Hz)",
    },
    params=[_WINDOW, _FS],
)
def samples_in_window(receive_window: float, sampling_rate: float) -> int:
    """Number of range samples that fit in the receive window.

    Parameters
    ----------
    receive_window : float
        Receive window T_win in seconds, > 0.
    sampling_rate : float
        Complex sampling rate f_s in Hz, > 0.

    Returns
    -------
    int
        N_max.

    Raises
    ------
    ValueError
        If ``receive_window <= 0`` or ``sampling_rate <= 0``.
    """
    _check_positive("receive_window", receive_window)
    _check_positive("sampling_rate", sampling_rate)
    return math.floor(receive_window * sampling_rate)


@primitive(
    name="swath_samples",
    group="geometry",
    equation=r"N_{swath} = \left\lceil T_{echo}\,f_s \right\rceil",
    symbols={
        "N_{swath}": "range samples needed to record the whole swath",
        "T_{echo}": "duration of the echo of the swath (s)",
        "f_s": "complex sampling rate (Hz)",
    },
    params=[Param("echo_duration", unit="s", symbol="T_{echo}"), _FS],
)
def swath_samples(echo_duration: float, sampling_rate: float) -> int:
    """Number of range samples needed to record the echo of the whole swath.

    Parameters
    ----------
    echo_duration : float
        Echo duration T_echo in seconds, > 0.
    sampling_rate : float
        Complex sampling rate f_s in Hz, > 0.

    Returns
    -------
    int
        N_swath.

    Raises
    ------
    ValueError
        If ``echo_duration <= 0`` or ``sampling_rate <= 0``.
    """
    _check_positive("echo_duration", echo_duration)
    _check_positive("sampling_rate", sampling_rate)
    return math.ceil(echo_duration * sampling_rate)


@primitive(
    name="pulses_in_flight",
    group="geometry",
    equation=r"n = \left\lfloor \frac{2\,R_{near}\,\mathrm{PRF}}{c} \right\rfloor",
    symbols={
        "n": "pulses transmitted before the first echo returns",
        "R_{near}": "near edge slant range (m)",
        "\\mathrm{PRF}": "pulse repetition frequency (Hz)",
        "c": "speed of light (m/s)",
    },
    params=[_NEAR, _PRF],
)
def pulses_in_flight(near_range: float, prf: float) -> int:
    """Whole pulses already transmitted when the first echo of the swath returns.

    Parameters
    ----------
    near_range : float
        Near edge slant range in meters, > 0.
    prf : float
        Pulse repetition frequency in Hz, > 0.

    Returns
    -------
    int
        n; 0 means the echo returns before the next pulse (airborne case).

    Raises
    ------
    ValueError
        If ``near_range <= 0`` or ``prf <= 0``.
    """
    _check_positive("near_range", near_range)
    _check_positive("prf", prf)
    return math.floor(2 * near_range * prf / SPEED_OF_LIGHT)


@primitive(
    name="slant_range_resolution",
    group="geometry",
    equation=r"\rho_r = \frac{c\,\rho_\tau}{2}",
    symbols={
        "\\rho_r": "slant-range resolution (m)",
        "c": "speed of light (m/s)",
        "\\rho_\\tau": "3 dB time resolution after pulse compression (s)",
    },
    params=[Param("time_resolution", unit="s", symbol="\\rho_\\tau")],
    reference="Handout eq. (5.21)",
)
def slant_range_resolution(time_resolution: float) -> float:
    """Slant-range resolution from the compressed-pulse time resolution (handout eq. 5.21).

    Parameters
    ----------
    time_resolution : float
        Time resolution rho_tau in seconds (see ``resolution_3db``), > 0.

    Returns
    -------
    float
        rho_r in meters.

    Raises
    ------
    ValueError
        If ``time_resolution <= 0``.
    """
    _check_positive("time_resolution", time_resolution)
    return SPEED_OF_LIGHT * time_resolution / 2


@primitive(
    name="ground_range_resolution",
    group="geometry",
    equation=r"\rho_g = \frac{\rho_r}{\sin\theta_i}",
    symbols={
        "\\rho_g": "ground-range resolution (m)",
        "\\rho_r": "slant-range resolution (m)",
        "\\theta_i": "incidence angle (rad)",
    },
    params=[
        Param("slant_resolution", unit="m", symbol="\\rho_r"),
        Param("incidence_angle", unit="rad", symbol="\\theta_i"),
    ],
    reference="Handout eq. (5.4)",
)
def ground_range_resolution(slant_resolution: float, incidence_angle: float) -> float:
    """Ground-range resolution cell for a given incidence angle (handout eq. 5.4).

    Parameters
    ----------
    slant_resolution : float
        Slant-range resolution rho_r in meters, > 0.
    incidence_angle : float
        Incidence angle theta_i in radians, in (0, pi/2]. On a flat Earth it equals the
        off-nadir angle.

    Returns
    -------
    float
        rho_g in meters.

    Raises
    ------
    ValueError
        If ``slant_resolution <= 0`` or ``incidence_angle`` is outside (0, pi/2].
    """
    _check_positive("slant_resolution", slant_resolution)
    if not 0 < incidence_angle <= math.pi / 2:
        raise ValueError(f"incidence_angle must be in (0, pi/2] rad, got {incidence_angle}.")
    return slant_resolution / math.sin(incidence_angle)
