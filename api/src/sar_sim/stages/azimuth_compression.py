"""Azimuth matched filter block: the azimuth matched filter applied in the range-Doppler domain."""

from dataclasses import replace

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block, row_span
from sar_sim.core.quantity import field_param
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import Antenna, Platform
from sar_sim.primitives.echo.antenna import (
    azimuth_beam,
    evaluate_plane,
    sinc_beam_pattern,
    two_way_pattern,
)
from sar_sim.primitives.echo.array import array_beam_pattern, array_main_lobe
from sar_sim.primitives.echo.sampling import sample_times
from sar_sim.primitives.geometry.acquisition import (
    closest_approach_range,
    slant_range_of_delay,
    wavelength,
)
from sar_sim.primitives.geometry.azimuth import (
    azimuth_fm_rate,
    doppler_bandwidth,
    doppler_beam_angle,
    doppler_centroid,
)
from sar_sim.primitives.geometry.beam import equivalent_length
from sar_sim.primitives.processing.matched_filter import (
    azimuth_matched_filter,
    azimuth_matched_filtering,
)
from sar_sim.primitives.processing.snr_loss import matched_filter_snr_loss
from sar_sim.primitives.processing.squint import (
    squint_corrected_azimuth_matched_filter,
    squint_corrected_closest_range,
)
from sar_sim.primitives.processing.transforms import shifted_frequency_axis
from sar_sim.primitives.signal.window import (
    evaluate_window,
    hamming_window,
    hann_window,
    kaiser_window,
    rectangular_window,
    taylor_window,
)
from sar_sim.stages.rcmc import bin_closest_ranges


@block(
    name="azimuth_compression",
    title="Azimuth matched filter",
    category="azimuth",
    accepts=Domains("time", "frequency"),
    produces=Domains(None, None),
    scenario=("platform", "antenna"),
    chunk="rows",
    straight_track=True,
)
@stage(
    name="azimuth_compression",
    title="Azimuth matched filter",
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
    ],
    primitives=[
        wavelength,
        doppler_centroid,
        doppler_bandwidth,
        array_main_lobe,
        equivalent_length,
        shifted_frequency_axis,
        rectangular_window,
        kaiser_window,
        hamming_window,
        hann_window,
        taylor_window,
        sample_times,
        slant_range_of_delay,
        closest_approach_range,
        azimuth_fm_rate,
        azimuth_matched_filter,
        azimuth_matched_filtering,
        squint_corrected_closest_range,
        squint_corrected_azimuth_matched_filter,
        doppler_beam_angle,
        sinc_beam_pattern,
        array_beam_pattern,
        two_way_pattern,
        matched_filter_snr_loss,
    ],
    steps=(
        Step(
            title="Doppler band",
            text=(
                r"The Doppler centroid $f_{\eta c}$ and the 3 dB Doppler bandwidth "
                r"$\Delta f_{dop}$ come from the geometry (273.6 Hz and 442.9 Hz in the default "
                r"scene). The azimuth window spans $f_{\eta c} \pm \Delta f_{dop}/2$ and zeroes "
                r"the rest of the PRF band, so the processed bandwidth sets the azimuth "
                r"resolution."
            ),
            equation=r"W_a(f_\eta) = w\!\left(f_\eta - f_{\eta c};\ \Delta f_{dop}\right)",
            primitives=(
                wavelength,
                doppler_centroid,
                doppler_bandwidth,
                shifted_frequency_axis,
                kaiser_window,
            ),
        ),
        Step(
            title="Azimuth FM rate per range",
            text=(
                r"A target at $R_0$ has an azimuth chirp of rate $K_a$ (130.8 Hz/s at the scene "
                r"centre). $K_a$ is taken per range bin, or at the scene centre for every bin to "
                r"show the defocus and azimuth shift of a single reference."
            ),
            equation=r"K_a(R_0) = \frac{2V_r^{2}\cos^{3}\theta_{r,c}}{\lambda R_0}",
            primitives=(
                sample_times,
                slant_range_of_delay,
                closest_approach_range,
                azimuth_fm_rate,
            ),
        ),
        Step(
            title="Matched filter",
            text=(
                r"The carrier phase $e^{-j4\pi R(\eta)/\lambda}$ is an azimuth chirp of rate "
                r"$-K_a$, whose spectrum is $e^{+j\pi f_\eta^2/K_a}$ by stationary phase. Its "
                r"conjugate focuses each target at its zero-Doppler time $\eta_{ca}$ after the "
                r"Azimuth IFFT. $K_a$ fits the curvature at $f_{\eta c}$, so the rest of the "
                r"hyperbolic phase leaves a small azimuth shift (0.13 m, about a third of the "
                r"0.42 m pulse spacing, in the default scene)."
            ),
            equation=(
                r"S_{ac}(\tau, f_\eta) = S_{rcmc}(\tau, f_\eta)\,W_a(f_\eta)\,"
                r"\exp\left\{-j\pi\frac{f_\eta^{2}}{K_a(R_0)}\right\}"
            ),
            primitives=(azimuth_matched_filter, azimuth_matched_filtering),
        ),
        Step(
            title="SNR loss of the window and the beam",
            text=(
                r"Inside the processed band the echo is weighted by the two-way azimuth pattern "
                r"$a_k = p_{az}^{2}$ (0.5 at the 3 dB edges) and the window weights it again, so "
                r"the azimuth gain falls below the ideal $N_a$ by $L_a$ ($-1.67$ dB with Kaiser "
                r"2.5 for the ideal aperture, $-1.78$ dB rectangular). The loss is recorded on "
                r"the data for the Point-target analysis."
            ),
            equation=(
                r"\sin\theta_k = \sin\theta_{r,c} + \frac{\lambda (f_k - f_{\eta c})}{2V_r}, "
                r"\quad a_k = p_{az}^{2}(\theta_k - \theta_{r,c}), \quad "
                r"L_a = 10\log_{10}\frac{\left(\sum_k a_k w_k\right)^{2}}{M\sum_k w_k^{2}}"
            ),
            primitives=(
                doppler_beam_angle,
                sinc_beam_pattern,
                array_beam_pattern,
                two_way_pattern,
                matched_filter_snr_loss,
            ),
        ),
        Step(
            title="After the Squint correction",
            text=(
                r"The window is centred on 0 Hz and the filter is the exact one of the corrected "
                r"geometry, without the linear phase that would move each target to its "
                r"zero-Doppler time. Targets therefore focus at their beam-centre crossing. With "
                r"the higher-order phase kept, the default scene gives PSLR$_a$ $-27.7$ dB "
                r"instead of $-24.9$ dB."
            ),
            equation=(
                r"H_{az}(f_\eta, R_0) = W_a(f_\eta)\exp\left\{j\frac{4\pi R_0}{\lambda}"
                r"\left[\cos\theta_\eta - \cos\theta_{r,c} + \frac{\lambda f_\eta}{2V_r}"
                r"\tan\theta_{r,c}\right]\right\}"
            ),
            primitives=(squint_corrected_closest_range, squint_corrected_azimuth_matched_filter),
        ),
    ),
)
def azimuth_compression(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    *,
    window: str = "kaiser",
    kaiser_beta: float = 2.5,
    taylor_nbar: int = 4,
    taylor_sidelobe_level: float = 30.0,
    reference_range: str = "per_bin",
) -> ProcessingData:
    """Focus every range bin in azimuth with the matched filter of its azimuth chirp.

    Parameters
    ----------
    data : ProcessingData
        Matrix with a range time axis and an azimuth frequency axis (after RCMC).
    platform : Platform
        Reads the altitude H (m, > 0), the look angle theta_l (rad, in (0, pi/2)), the squint
        theta_{r,c} (rad) and the velocity V_r (m/s, > 0).
    antenna : Antenna
        Reads the carrier f_0 (Hz, > 0), the length L_a (m, > 0) and the beam pattern; the
        azimuth beam's equivalent length (L_a for sinc2, ``0.886 lambda / theta_3dB`` for a
        phased array, whose azimuth plane only is used) sets the Doppler bandwidth.
    window : str, default "kaiser"
        One of rectangular, kaiser, hamming, hann, taylor.
    kaiser_beta : float, default 2.5
        Kaiser roll-off, >= 0.
    taylor_nbar : int, default 4
        Taylor nbar, >= 1.
    taylor_sidelobe_level : float, default 30.0
        Taylor sidelobe level in dB, > 0.
    reference_range : str, default "per_bin"
        ``"per_bin"`` (K_a at R0 = c tau / 2 of each column) or ``"scene_centre"`` (one K_a).

    Returns
    -------
    ProcessingData
        Matrix with the same shape and axes as ``data``, focused in azimuth, with
        ``azimuth_snr_loss`` increased by the window and beam-taper SNR loss (dB).

    Raises
    ------
    ValueError
        If the range axis is not in the time domain, the azimuth axis is not in the frequency
        domain, ``window`` or ``reference_range`` is unknown, the phased array is invalid or the
        geometry is invalid.
    """
    altitude, look_angle, squint, velocity = (
        platform.altitude,
        platform.look_angle,
        platform.squint,
        platform.velocity,
    )
    if data.range.domain != "time":
        raise ValueError(
            f"azimuth_compression needs range time data, got range {data.range.domain}."
        )
    if data.azimuth.domain != "frequency":
        raise ValueError(
            f"azimuth_compression needs azimuth frequency data, got azimuth {data.azimuth.domain}."
        )
    lam = wavelength(antenna.carrier_frequency)
    f_all = shifted_frequency_axis(data.azimuth.length, data.azimuth.rate, data.azimuth.center_bin)
    f = f_all[row_span(data)]
    # Squint-corrected data already have their Doppler band at 0 Hz.
    centroid = 0.0 if data.squint_corrected else doppler_centroid(velocity, squint, lam)
    az = azimuth_beam(antenna, lam)
    band = doppler_bandwidth(velocity, squint, az.equivalent_length)
    weights = evaluate_window(
        window,
        f - centroid,
        band,
        kaiser_beta=kaiser_beta,
        taylor_nbar=taylor_nbar,
        taylor_sidelobe_level=taylor_sidelobe_level,
    )
    # The SNR loss covers the whole processed band, whatever rows this chunk holds.
    offset = f_all - centroid
    inside = (offset >= -band / 2) & (offset < band / 2)
    angle = doppler_beam_angle(offset[inside], lam, velocity, squint)
    loss = matched_filter_snr_loss(
        two_way_pattern(evaluate_plane(az, angle), 1.0),
        evaluate_window(
            window,
            offset[inside],
            band,
            kaiser_beta=kaiser_beta,
            taylor_nbar=taylor_nbar,
            taylor_sidelobe_level=taylor_sidelobe_level,
        ),
    )
    r0 = bin_closest_ranges(data, reference_range, altitude, look_angle, squint)
    if data.squint_corrected:
        matched = squint_corrected_azimuth_matched_filter(f, r0, lam, velocity, squint, weights)
    else:
        fm_rate = np.array([azimuth_fm_rate(velocity, squint, lam, r) for r in r0])
        matched = azimuth_matched_filter(f, fm_rate, weights)
    return replace(
        data,
        data=azimuth_matched_filtering(data.data, matched),
        azimuth_snr_loss=(data.azimuth_snr_loss or 0.0) + loss,
    )
