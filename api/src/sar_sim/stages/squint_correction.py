"""Squint correction block: removes the linear range walk and the Doppler centroid."""

from dataclasses import replace

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block, row_span
from sar_sim.core.registry import Param, Step, stage
from sar_sim.primitives.echo.sampling import sample_times
from sar_sim.primitives.geometry.acquisition import (
    beam_center_crossing_time,
    closest_approach_range,
)
from sar_sim.primitives.processing.squint import (
    range_walk_correction,
    squint_corrected_azimuth_matched_filter,
    squint_corrected_closest_range,
    squint_corrected_position,
    squint_corrected_range_migration,
)
from sar_sim.primitives.processing.transforms import shifted_frequency_axis

_WALK_EQUATION = (
    r"S_w(f_\tau, \eta) = S(f_\tau, \eta)\exp\left\{-j\frac{4\pi (f_0 + f_\tau)}{c}"
    r"V_r\sin\theta_{r,c}\,(\eta - \eta_{ref})\right\}"
)


@block(
    name="squint_correction",
    title="Squint correction",
    category="azimuth",
    accepts=Domains("frequency", "time"),
    produces=Domains(None, None),
    scenario=("altitude", "look_angle", "squint", "velocity", "carrier_frequency"),
    chunk="rows",
)
@stage(
    name="squint_correction",
    title="Squint correction (range walk and Doppler centroid)",
    params=[
        Param("altitude", unit="m", symbol="H"),
        Param("look_angle", unit="rad", symbol="\\theta_l"),
        Param("squint", unit="rad", symbol="\\theta_{r,c}"),
        Param("velocity", unit="m/s", symbol="V_r"),
        Param("carrier_frequency", unit="Hz", symbol="f_0"),
    ],
    primitives=[
        closest_approach_range,
        beam_center_crossing_time,
        sample_times,
        shifted_frequency_axis,
        range_walk_correction,
        squint_corrected_closest_range,
        squint_corrected_range_migration,
        squint_corrected_azimuth_matched_filter,
        squint_corrected_position,
    ],
    steps=(
        Step(
            title="Range walk and Doppler centroid",
            text=(
                r"Seen with a squint, a target's range falls almost linearly while the beam "
                r"crosses it, $R(\eta) \approx R(\eta_c) - V_r\sin\theta_{r,c}(\eta-\eta_c)$: a "
                r"range walk of 36 m (29 range cells) over the main lobe in the default scene. "
                r"Its carrier phase carries the Doppler centroid "
                r"$f_{\eta c} = 2V_r\sin\theta_{r,c}/\lambda$. Adding "
                r"$V_r\sin\theta_{r,c}(\eta-\eta_{ref})$ to every pulse's range removes both, "
                r"and the minimum of the new range history is the target's beam-centre crossing."
            ),
            equation=(
                r"R_w(\eta) = R(\eta) + V_r\sin\theta_{r,c}(\eta - \eta_{ref}), \quad "
                r"\eta_{ref} = -\frac{R_{0c}\tan\theta_{r,c}}{V_r}"
            ),
            primitives=(closest_approach_range, beam_center_crossing_time),
        ),
        Step(
            title="Phase in range frequency",
            text=(
                r"After range compression, in range frequency and slow time, the extra range is "
                r"a linear phase (a delay), and its $f_0$ part is the Doppler shift. "
                r"$\eta_{ref}$ is the scene centre's beam-centre time, so the scene centre keeps "
                r"its range $R(\eta_c)$. In the default scene the compressed peak stays in "
                r"columns 604 to 606 instead of drifting from 601 to 612, and the Doppler band "
                r"moves from 273.6 Hz to 0 Hz."
            ),
            equation=_WALK_EQUATION,
            primitives=(sample_times, shifted_frequency_axis, range_walk_correction),
        ),
        Step(
            title="What changes downstream",
            text=(
                r"The Azimuth FFT centres its axis on 0 Hz. RCMC removes only the curvature "
                r"left, with each column's $R_0$ mapped back from its range. The Azimuth matched "
                r"filter uses the exact filter of the corrected geometry, so each target focuses "
                r"at its beam-centre crossing, inside the recorded pulses even when the squint "
                r"is wider than the beam. The image is skewed: a target at $x$ appears "
                r"$x\sin\theta_{r,c}$ farther in range. The Point-target analysis looks for it "
                r"there. At zero squint the phase is 1 and only the downstream models change: "
                r"they become the exact hyperbolic ones."
            ),
            equation=(
                r"x_w = x - R_0\tan\theta_{r,c}, \quad R_w = R_0\cos\theta_{r,c} + "
                r"\frac{R_{0c}\sin^{2}\theta_{r,c}}{\cos\theta_{r,c}} + x\sin\theta_{r,c}"
            ),
            primitives=(
                squint_corrected_closest_range,
                squint_corrected_range_migration,
                squint_corrected_azimuth_matched_filter,
                squint_corrected_position,
            ),
        ),
    ),
)
def squint_correction(
    data: ProcessingData,
    altitude: float,
    look_angle: float,
    squint: float,
    velocity: float,
    carrier_frequency: float,
) -> ProcessingData:
    """Remove the linear range walk and the Doppler centroid of range-compressed data.

    Parameters
    ----------
    data : ProcessingData
        Range-compressed matrix with a range frequency axis and an azimuth time axis.
    altitude : float
        Platform altitude H in meters, > 0.
    look_angle : float
        Look angle theta_l in radians, in (0, pi/2).
    squint : float
        Squint angle theta_{r,c} in radians.
    velocity : float
        Platform velocity V_r in m/s, > 0.
    carrier_frequency : float
        Carrier frequency f_0 in Hz, > 0.

    Returns
    -------
    ProcessingData
        Matrix with the same shape and axes as ``data``, flagged ``squint_corrected``.

    Raises
    ------
    ValueError
        If the range axis is not in the frequency domain, the azimuth axis is not in the time
        domain, the squint is already corrected upstream or the geometry is invalid.
    """
    if data.range.domain != "frequency":
        raise ValueError(
            f"squint_correction needs range frequency data, got range {data.range.domain}."
        )
    if data.azimuth.domain != "time":
        raise ValueError(
            f"squint_correction needs azimuth time data, got azimuth {data.azimuth.domain}."
        )
    if data.squint_corrected:
        raise ValueError(
            "The squint is already corrected upstream; use one Squint correction block per chain."
        )
    reference = beam_center_crossing_time(
        closest_approach_range(altitude, look_angle), squint, velocity
    )
    f_tau = shifted_frequency_axis(data.range.length, data.range.rate, data.range.center_bin)
    eta = sample_times(
        np.arange(data.azimuth.length)[row_span(data)], data.azimuth.first_index, data.azimuth.rate
    )
    corrected = range_walk_correction(
        data.data, f_tau, eta, carrier_frequency, velocity, squint, reference
    )
    return replace(data, data=corrected, squint_corrected=True)
