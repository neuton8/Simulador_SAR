"""Time-domain pulse compression: replica lags, azimuth replicas and the replica correlation."""

import math

import numpy as np

from sar_sim.core.registry import Param, primitive

AZIMUTH_REPLICAS: tuple[str, ...] = ("parabolic", "hyperbolic")

_FS = Param("sampling_rate", unit="Hz", symbol="f_s")
_FM_RATE = Param("fm_rate", unit="Hz/s", symbol="K_a")


def _check_eta(eta: np.ndarray) -> None:
    """Raise ValueError unless ``eta`` is 1D, non-empty and finite."""
    if eta.ndim != 1:
        raise ValueError(f"eta must be 1D, got shape {eta.shape}.")
    if eta.size == 0:
        raise ValueError("eta must not be empty.")
    if not np.all(np.isfinite(eta)):
        raise ValueError("eta must be finite.")


def _check_positive_finite(name: str, value: float) -> None:
    """Raise ValueError unless ``value`` is finite and > 0."""
    if not (math.isfinite(value) and value > 0):
        raise ValueError(f"{name} must be finite and > 0, got {value}.")


@primitive(
    name="replica_lags",
    group="processing",
    equation=r"l \in \mathbb{Z}:\ -\frac{L}{2} \le \frac{l}{f_s} - t_c < \frac{L}{2}",
    symbols={
        "l": "lag of a replica sample",
        "t_c": "centre time of the replica (s): 0 in range, \\eta_c in azimuth",
        "L": "replica support (s): T in range, T_a in azimuth",
        "f_s": "sampling rate (Hz): f_s in range, PRF in azimuth",
    },
    params=[
        Param("center", unit="s", symbol="t_c"),
        Param("length", unit="s", symbol="L"),
        _FS,
    ],
)
def replica_lags(center: float, length: float, sampling_rate: float) -> np.ndarray:
    """Integer lags of the replica samples, ``-L/2 <= l/f_s - t_c < L/2``.

    The mask is the same as the one of every window and of the chirp.

    Parameters
    ----------
    center : float
        Centre time t_c of the replica in seconds, finite.
    length : float
        Replica support L in seconds, finite and > 0.
    sampling_rate : float
        Sampling rate f_s in Hz, finite and > 0.

    Returns
    -------
    numpy.ndarray
        1D int64 array of consecutive lags.

    Raises
    ------
    ValueError
        If an argument is not finite, ``length`` or ``sampling_rate`` is not > 0, or the
        support holds no sample.
    """
    if not math.isfinite(center):
        raise ValueError(f"center must be finite, got {center}.")
    _check_positive_finite("length", length)
    _check_positive_finite("sampling_rate", sampling_rate)
    low = math.floor((center - length / 2) * sampling_rate) - 1
    high = math.ceil((center + length / 2) * sampling_rate) + 1
    lags = np.arange(low, high + 1, dtype=np.int64)
    x = lags / sampling_rate - center
    lags = lags[(x >= -length / 2) & (x < length / 2)]
    if lags.size == 0:
        raise ValueError(
            f"The replica [{center - length / 2}, {center + length / 2}) s holds no sample "
            f"at {sampling_rate} Hz."
        )
    return lags


@primitive(
    name="replica_correlation",
    group="processing",
    equation=r"y_n = \frac{1}{f_s}\sum_{i=0}^{M-1} x_{n + l_0 + i}\, w_i\, r_i^{*}",
    symbols={
        "y_n": "compressed sample n",
        "x": "input line of N samples (0 outside)",
        "w_i": "window weight of replica sample i",
        "r_i": "replica sample i, at lag l_0 + i",
        "l_0": "lag of the first replica sample",
        "M": "replica length (samples)",
        "f_s": "sampling rate (Hz): f_s in range, PRF in azimuth",
    },
    params=[_FS],
)
def replica_correlation(
    signal: np.ndarray,
    replica: np.ndarray,
    window: np.ndarray,
    first_lag: int,
    sampling_rate: float,
) -> np.ndarray:
    """Direct (time-domain) correlation of a line with a windowed replica, O(N*M).

    Equals the IFFT of the spectrum times ``conj(FT{w r})`` with zero padding. The input is
    taken as 0 outside its N samples.

    Parameters
    ----------
    signal : array_like
        1D line x of N samples.
    replica : array_like
        1D replica r of M samples, at the lags ``first_lag ... first_lag + M - 1``.
    window : array_like
        1D real window w, same shape as ``replica``.
    first_lag : int
        Lag l_0 of the first replica sample.
    sampling_rate : float
        Sampling rate f_s in Hz, > 0; the output is divided by it.

    Returns
    -------
    numpy.ndarray
        Shape ``(N,)``, complex64.

    Raises
    ------
    ValueError
        If ``signal`` or ``replica`` is not 1D and non-empty, ``window`` differs in shape from
        ``replica``, ``first_lag`` is not an integer or ``sampling_rate <= 0``.
    """
    x = np.asarray(signal)
    replica = np.asarray(replica)
    window = np.asarray(window, dtype=float)
    if x.ndim != 1:
        raise ValueError(f"signal must be 1D, got shape {x.shape}.")
    if x.size == 0:
        raise ValueError("signal must not be empty.")
    if replica.ndim != 1:
        raise ValueError(f"replica must be 1D, got shape {replica.shape}.")
    if replica.size == 0:
        raise ValueError("replica must not be empty.")
    if window.shape != replica.shape:
        raise ValueError(
            f"window must have the shape of replica, got {window.shape} and {replica.shape}."
        )
    if not isinstance(first_lag, (int, np.integer)) or isinstance(first_lag, bool):
        raise ValueError(f"first_lag must be an integer, got {first_lag!r}.")
    if sampling_rate <= 0:
        raise ValueError(f"sampling_rate must be > 0, got {sampling_rate}.")
    r = window * replica
    n, m = x.size, r.size
    full = np.correlate(x, r, mode="full")  # full[k + m - 1] = sum_j x[j + k] conj(r[j])
    out = np.zeros(n, dtype=np.complex64)
    lag = int(first_lag)
    lo = max(0, -(m - 1) - lag)
    hi = min(n, n - lag)
    if lo < hi:
        out[lo:hi] = full[lo + lag + m - 1 : hi + lag + m - 1] / sampling_rate
    return out


@primitive(
    name="parabolic_azimuth_replica",
    group="processing",
    equation=r"r(\eta) = \sqrt{K_a}\,\exp\left(-j\pi K_a \eta^{2}\right)",
    symbols={
        "r": "azimuth replica (parabolic phase)",
        "\\eta": "slow time from the zero-Doppler time (s)",
        "K_a": "azimuth FM rate (Hz/s)",
    },
    params=[_FM_RATE],
)
def parabolic_azimuth_replica(eta: np.ndarray, fm_rate: float) -> np.ndarray:
    """Azimuth chirp of rate ``-K_a`` that the Azimuth matched filter assumes.

    The ``sqrt(K_a)`` gain makes ``|FT{r}| ~ W_a``, so the time path keeps the gain of the
    frequency path. The compressed peak phase is pi/4 above the Azimuth matched filter's,
    which drops the stationary-phase constant.

    Parameters
    ----------
    eta : array_like
        1D slow times from the zero-Doppler time, in seconds, finite and non-empty.
    fm_rate : float
        Azimuth FM rate K_a in Hz/s, finite and > 0.

    Returns
    -------
    numpy.ndarray
        Same shape as ``eta``, complex128.

    Raises
    ------
    ValueError
        If ``eta`` is not 1D, non-empty and finite, or ``fm_rate`` is not finite and > 0.
    """
    eta = np.asarray(eta, dtype=float)
    _check_eta(eta)
    _check_positive_finite("fm_rate", fm_rate)
    return math.sqrt(fm_rate) * np.exp(-1j * np.pi * fm_rate * eta**2)


@primitive(
    name="hyperbolic_azimuth_replica",
    group="processing",
    equation=(
        r"r(\eta) = \sqrt{K_a}\,\exp\left\{-j\frac{4\pi}{\lambda}"
        r"\left[\sqrt{R_0^{2} + V_r^{2}\eta^{2}} - R_0\right]\right\}"
    ),
    symbols={
        "r": "azimuth replica (exact range history)",
        "\\eta": "slow time from the zero-Doppler time (s)",
        "R_0": "closest-approach range (m)",
        "\\lambda": "wavelength (m)",
        "V_r": "platform velocity (m/s)",
        "K_a": "azimuth FM rate (Hz/s), gain only",
    },
    params=[
        Param("closest_range", unit="m", symbol="R_0"),
        Param("wavelength", unit="m", symbol="\\lambda"),
        Param("velocity", unit="m/s", symbol="V_r"),
        _FM_RATE,
    ],
)
def hyperbolic_azimuth_replica(
    eta: np.ndarray,
    closest_range: float,
    wavelength: float,
    velocity: float,
    fm_rate: float,
) -> np.ndarray:
    """Azimuth replica of the exact hyperbolic range history ``R(eta) - R_0``.

    The range difference is computed as ``V^2 eta^2 / (R + R_0)``, without cancellation. The
    ``sqrt(K_a)`` gain matches the parabolic replica.

    Parameters
    ----------
    eta : array_like
        1D slow times from the zero-Doppler time, in seconds, finite and non-empty.
    closest_range : float
        Closest-approach range R_0 in meters, finite and > 0.
    wavelength : float
        Wavelength lambda in meters, finite and > 0.
    velocity : float
        Platform velocity V_r in m/s, finite and > 0.
    fm_rate : float
        Azimuth FM rate K_a in Hz/s, finite and > 0 (sets the gain only).

    Returns
    -------
    numpy.ndarray
        Same shape as ``eta``, complex128.

    Raises
    ------
    ValueError
        If ``eta`` is not 1D, non-empty and finite, or a scalar is not finite and > 0.
    """
    eta = np.asarray(eta, dtype=float)
    _check_eta(eta)
    _check_positive_finite("closest_range", closest_range)
    _check_positive_finite("wavelength", wavelength)
    _check_positive_finite("velocity", velocity)
    _check_positive_finite("fm_rate", fm_rate)
    d = (velocity * eta) ** 2 / (np.sqrt(closest_range**2 + (velocity * eta) ** 2) + closest_range)
    return math.sqrt(fm_rate) * np.exp(-4j * np.pi * d / wavelength)
