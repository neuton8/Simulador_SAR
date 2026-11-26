"""Azimuth correlation block: time-domain azimuth compression of every range column."""

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block
from sar_sim.core.quantity import field_param
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import Antenna, Platform
from sar_sim.primitives.echo.antenna import (
    PlaneBeam,
    azimuth_beam,
    evaluate_plane,
    sinc_beam_pattern,
    two_way_pattern,
)
from sar_sim.primitives.echo.array import array_beam_pattern, array_main_lobe
from sar_sim.primitives.echo.sampling import sample_times
from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    beam_center_range,
    closest_approach_range,
    slant_range_of_delay,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import (
    azimuth_fm_rate,
    doppler_beam_angle,
    exposure_time,
)
from sar_sim.primitives.geometry.beam import equivalent_length
from sar_sim.primitives.processing.correlation import (
    AZIMUTH_REPLICAS,
    hyperbolic_azimuth_replica,
    parabolic_azimuth_replica,
    replica_correlation,
    replica_lags,
)
from sar_sim.primitives.processing.snr_loss import matched_filter_snr_loss
from sar_sim.primitives.signal.chirp import instantaneous_frequency
from sar_sim.primitives.signal.window import (
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)
from sar_sim.stages.rcmc import bin_closest_ranges


def azimuth_aperture(
    closest_range: float,
    wavelength: float,
    velocity: float,
    squint: float,
    equivalent_length: float,
    prf: float,
    window: str,
    window_args: Mapping[str, Any],
) -> tuple[float, float, np.ndarray, np.ndarray, np.ndarray]:
    """K_a, eta_c, lags, eta and window weights of the replica of one closest range.

    The lags are integer pulse offsets from the zero-Doppler time of the pixel, centred on the
    beam-centre crossing ``eta_c``; ``eta = lags / prf`` and the weights follow ``window``.
    """
    fm_rate = azimuth_fm_rate(velocity, squint, wavelength, closest_range)
    centre = beam_center_crossing_time(closest_range, squint, velocity)
    length = exposure_time(
        wavelength, beam_center_range(closest_range, squint), equivalent_length, velocity, squint
    )
    lags = replica_lags(centre, length, prf)
    eta = sample_times(lags, 0, prf)
    weights = evaluate_window(window, eta - centre, length, **window_args)
    return fm_rate, centre, lags, eta, weights


def scene_centre_azimuth_loss(
    platform: Platform,
    wavelength: float,
    azimuth: PlaneBeam,
    prf: float,
    window: str,
    window_args: Mapping[str, Any],
) -> float:
    """SNR loss L_a (dB) of the window and the beam taper at the scene-centre closest range.

    Also validates ``window`` (it evaluates the aperture once).
    """
    r_c = closest_approach_range(platform.altitude, platform.look_angle)
    fm_c, centre_c, _, eta_c, weights_c = azimuth_aperture(
        r_c,
        wavelength,
        platform.velocity,
        platform.squint,
        azimuth.equivalent_length,
        prf,
        window,
        window_args,
    )
    offset = instantaneous_frequency(eta_c - centre_c, -fm_c)
    angle = doppler_beam_angle(offset, wavelength, platform.velocity, platform.squint)
    return matched_filter_snr_loss(two_way_pattern(evaluate_plane(azimuth, angle), 1.0), weights_c)


@block(
    name="azimuth_correlation",
    title="Azimuth correlation",
    category="azimuth",
    accepts=Domains("time", "time"),
    produces=Domains(None, None),
    scenario=("platform", "antenna"),
    chunk="columns",
    straight_track=True,
)
@stage(
    name="azimuth_correlation",
    title="Azimuth correlation",
    params=[
        field_param(Platform, "altitude"),
        field_param(Platform, "look_angle"),
        field_param(Platform, "squint"),
        field_param(Platform, "velocity"),
        field_param(Antenna, "carrier_frequency"),
        field_param(Antenna, "antenna_length"),
        field_param(Antenna, "beam_pattern"),
        field_param(Antenna, "array"),
        Param("window", unit="", description="rectangular, kaiser, hamming, hann or taylor"),
        Param("kaiser_beta", unit="", symbol="\\beta"),
        Param("taylor_nbar", unit="", symbol="\\bar{n}"),
        Param("taylor_sidelobe_level", unit="dB", symbol="\\mathrm{SLL}"),
        Param("reference_range", unit="", description="per_bin or scene_centre (one K_a)"),
        Param(
            "replica",
            unit="",
            description="parabolic (as the matched filter) or hyperbolic (exact)",
        ),
    ],
    primitives=[
        wavelength,
        array_main_lobe,
        equivalent_length,
        sample_times,
        slant_range_of_delay,
        closest_approach_range,
        azimuth_fm_rate,
        beam_center_crossing_time,
        beam_center_range,
        exposure_time,
        replica_lags,
        rectangular_window,
        kaiser_window,
        hamming_window,
        hann_window,
        taylor_window,
        parabolic_azimuth_replica,
        hyperbolic_azimuth_replica,
        replica_correlation,
        instantaneous_frequency,
        doppler_beam_angle,
        sinc_beam_pattern,
        array_beam_pattern,
        two_way_pattern,
        matched_filter_snr_loss,
    ],
    steps=(
        Step(
            title="Aperture of each range bin",
            text=(
                r"Each range bin's replica spans the 3 dB exposure $T_a$ around the beam-centre "
                r"crossing $\eta_c$ (3.39 s, 2085 pulses at the scene centre). "
                r"$T_a = \Delta f_{dop}/K_a$, so the window covers the band that the Azimuth "
                r"matched filter windows. $R_0$ is taken per range bin or at the scene centre."
            ),
            equation=(
                r"\eta_c = -\frac{R_0\tan\theta_{r,c}}{V_r}, \quad "
                r"T_a = \frac{0.886\,\lambda\,R(\eta_c)}{L_a V_r\cos\theta_{r,c}} = "
                r"\frac{\Delta f_{dop}}{K_a}"
            ),
            primitives=(
                beam_center_crossing_time,
                beam_center_range,
                exposure_time,
                azimuth_fm_rate,
                replica_lags,
                sample_times,
                kaiser_window,
            ),
        ),
        Step(
            title="Azimuth replica",
            text=(
                r"Parabolic: the chirp of rate $-K_a$ that the Azimuth matched filter assumes, so "
                r"both paths focus alike (+0.13 m azimuth shift in the default scene). "
                r"Hyperbolic: the exact range history, which focuses at the zero-Doppler time "
                r"(0.00 m). The $\sqrt{K_a}$ gain keeps the gain of the frequency path."
            ),
            equation=(
                r"r(\eta) = \sqrt{K_a}\,e^{-j\pi K_a\eta^{2}} \quad\text{or}\quad "
                r"r(\eta) = \sqrt{K_a}\,e^{-j\frac{4\pi}{\lambda}"
                r"\left[\sqrt{R_0^{2}+V_r^{2}\eta^{2}}-R_0\right]}"
            ),
            primitives=(parabolic_azimuth_replica, hyperbolic_azimuth_replica),
        ),
        Step(
            title="Correlate every range column",
            text=(
                r"After RCMC and the Azimuth IFFT each target's energy sits in one range column; "
                r"correlating the column with its replica focuses it. The parabolic result equals "
                r"the Azimuth matched filter path with a peak phase $\pi/4$ higher (the frequency "
                r"filter drops the stationary-phase constant). Squint-corrected data are refused."
            ),
            equation=(
                r"s_{ac}(\tau, \eta_n) = \frac{1}{\mathrm{PRF}}\sum_{i=0}^{M-1} "
                r"s_{rcmc}(\tau, \eta_{n+l_0+i})\, w_i\, r^{*}(\eta_{l_0+i})"
            ),
            primitives=(replica_correlation,),
        ),
        Step(
            title="SNR loss of the window and the beam",
            text=(
                r"Lag $k$ sees the Doppler offset $-K_a(\eta_k - \eta_c)$ and so the beam angle "
                r"$\theta_k$; with the two-way pattern and the window the loss is that of the "
                r"Azimuth matched filter ($-1.67$ dB Kaiser 2.5, $-1.78$ dB rectangular), taken "
                r"at the scene-centre $R_0$."
            ),
            equation=(
                r"\Delta f_k = -K_a(\eta_k - \eta_c), \quad "
                r"\sin\theta_k = \sin\theta_{r,c} + \frac{\lambda\,\Delta f_k}{2V_r}, \quad "
                r"L_a = 10\log_{10}\frac{\left(\sum_k a_k w_k\right)^{2}}{M\sum_k w_k^{2}}"
            ),
            primitives=(
                instantaneous_frequency,
                doppler_beam_angle,
                sinc_beam_pattern,
                array_beam_pattern,
                two_way_pattern,
                matched_filter_snr_loss,
            ),
        ),
    ),
)
def azimuth_correlation(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    *,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
    reference_range: str = "per_bin",
    replica: str = "parabolic",
) -> ProcessingData:
    """Correlate every range column with its azimuth replica (azimuth compression in time).

    Parameters
    ----------
    data : ProcessingData
        Matrix with range and azimuth time axes (after RCMC and the Azimuth IFFT).
    platform : Platform
        Reads the altitude H (m, > 0), the look angle theta_l (rad, in (0, pi/2)), the squint
        theta_{r,c} (rad) and the velocity V_r (m/s, > 0).
    antenna : Antenna
        Reads the carrier f_0 (Hz, > 0), the length L_a (m, > 0) and the beam pattern; the
        azimuth beam's equivalent length (L_a for sinc2, ``0.886 lambda / theta_3dB`` for a
        phased array, whose azimuth plane only is used) sets the exposure time.
    window : str, default "kaiser"
        One of rectangular, kaiser, hamming, hann, taylor.
    kaiser_beta : float, default 2.5
        Kaiser roll-off, >= 0.
    taylor_nbar : int, default 4
        Taylor nbar, >= 1.
    taylor_sidelobe_level : float, default 30.0
        Taylor sidelobe level in dB, > 0.
    reference_range : str, default "per_bin"
        ``"per_bin"`` (R0 = c tau / 2 of each column) or ``"scene_centre"`` (one replica).
    replica : str, default "parabolic"
        ``"parabolic"`` (the chirp of the Azimuth matched filter) or ``"hyperbolic"`` (exact
        range history).

    Returns
    -------
    ProcessingData
        Matrix with the same shape and axes as ``data``, focused in azimuth, with
        ``azimuth_snr_loss`` increased by the window and beam-taper SNR loss (dB).

    Raises
    ------
    ValueError
        If the range or azimuth axis is not in the time domain, the data are squint-corrected,
        ``replica``, ``window`` or ``reference_range`` is unknown, the phased array is invalid or
        the geometry is invalid.
    """
    altitude, look_angle, squint, velocity = (
        platform.altitude,
        platform.look_angle,
        platform.squint,
        platform.velocity,
    )
    if data.range.domain != "time":
        raise ValueError(
            f"azimuth_correlation needs range time data, got range {data.range.domain}."
        )
    if data.azimuth.domain != "time":
        raise ValueError(
            f"azimuth_correlation needs azimuth time data, got azimuth {data.azimuth.domain}."
        )
    if data.squint_corrected:
        raise ValueError(
            "azimuth_correlation does not take squint-corrected data yet; "
            "use the Azimuth matched filter after the Squint correction."
        )
    if replica not in AZIMUTH_REPLICAS:
        raise ValueError(f"replica must be one of {AZIMUTH_REPLICAS}, got {replica!r}.")
    lam = wavelength(antenna.carrier_frequency)
    az = azimuth_beam(antenna, lam)
    prf = data.azimuth.rate
    window_args = {
        "kaiser_beta": kaiser_beta,
        "taylor_nbar": taylor_nbar,
        "taylor_sidelobe_level": taylor_sidelobe_level,
    }
    # The SNR loss is taken at the scene-centre R0; this also validates the window.
    loss = scene_centre_azimuth_loss(platform, lam, az, prf, window, window_args)
    r0 = bin_closest_ranges(data, reference_range, altitude, look_angle, squint)
    out = np.empty(data.data.shape, dtype=np.complex64)
    last_r: float | None = None
    last: tuple[np.ndarray, np.ndarray, int] | None = None
    for col, r in enumerate(r0):
        if last is None or float(r) != last_r:
            fm, _, lags, eta, w = azimuth_aperture(
                float(r), lam, velocity, squint, az.equivalent_length, prf, window, window_args
            )
            rep = (
                parabolic_azimuth_replica(eta, fm)
                if replica == "parabolic"
                else hyperbolic_azimuth_replica(eta, float(r), lam, velocity, fm)
            )
            last_r, last = float(r), (rep, w, int(lags[0]))
        out[:, col] = replica_correlation(data.data[:, col], *last, prf)
    return replace(data, data=out, azimuth_snr_loss=(data.azimuth_snr_loss or 0.0) + loss)
