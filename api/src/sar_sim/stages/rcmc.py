"""RCMC block: range cell migration correction in the range-Doppler domain."""

from dataclasses import replace

import numpy as np

from sar_sim.core.blocks import Domains, ProcessingData, block, col_span, row_span
from sar_sim.core.quantity import field_param
from sar_sim.core.registry import Param, Step, stage
from sar_sim.core.scenario import Antenna, Platform
from sar_sim.primitives.echo.sampling import sample_times
from sar_sim.primitives.geometry.acquisition import (
    closest_approach_range,
    slant_range_of_delay,
    wavelength,
)
from sar_sim.primitives.processing.rcmc import (
    migration_samples,
    range_cell_migration,
    sinc_interpolation,
)
from sar_sim.primitives.processing.squint import (
    squint_corrected_closest_range,
    squint_corrected_range_migration,
)
from sar_sim.primitives.processing.transforms import shifted_frequency_axis

REFERENCE_RANGES: tuple[str, ...] = ("per_bin", "scene_centre")


def _check_reference_range(reference_range: str) -> None:
    """Raise ValueError unless ``reference_range`` is one of ``REFERENCE_RANGES``."""
    if reference_range not in REFERENCE_RANGES:
        raise ValueError(
            f"reference_range must be one of {REFERENCE_RANGES}, got {reference_range!r}."
        )


def bin_closest_ranges(
    data: ProcessingData,
    reference_range: str,
    altitude: float,
    look_angle: float,
    squint: float = 0.0,
) -> np.ndarray:
    """Closest-approach range R0 (m) of every range column.

    ``"per_bin"`` gives ``c tau / 2`` of each column; ``"scene_centre"`` gives ``H / cos
    theta_l`` for every column. On squint-corrected data the per-bin range is mapped back to
    the closest-approach range of the targets the column holds, with ``squint`` (rad).

    Raises
    ------
    ValueError
        If ``reference_range`` is unknown.
    """
    _check_reference_range(reference_range)
    if reference_range == "scene_centre":
        return np.full(data.data.shape[1], closest_approach_range(altitude, look_angle))
    tau = sample_times(
        np.arange(data.range.length)[col_span(data)], data.range.first_index, data.range.rate
    )
    r = slant_range_of_delay(tau)
    if data.squint_corrected:
        return squint_corrected_closest_range(
            r, closest_approach_range(altitude, look_angle), squint
        )
    return r


@block(
    name="rcmc",
    title="RCMC",
    category="azimuth",
    accepts=Domains("time", "frequency"),
    produces=Domains(None, None),
    scenario=("platform", "antenna"),
    chunk="rows",
    straight_track=True,
)
@stage(
    name="rcmc",
    title="Range cell migration correction",
    params=[
        field_param(Platform, "altitude"),
        field_param(Platform, "look_angle"),
        field_param(Platform, "squint"),
        field_param(Platform, "velocity"),
        field_param(Antenna, "carrier_frequency"),
        Param(
            "reference_range",
            unit="",
            description="per_bin (R_0 = c tau / 2 of each column) or scene_centre",
        ),
    ],
    primitives=[
        sample_times,
        slant_range_of_delay,
        closest_approach_range,
        wavelength,
        shifted_frequency_axis,
        range_cell_migration,
        migration_samples,
        sinc_interpolation,
        squint_corrected_closest_range,
        squint_corrected_range_migration,
    ],
    steps=(
        Step(
            title="Range of each column",
            text=(
                r"In the range-Doppler domain each range column $\tau$ stands for a "
                r"closest-approach range $R_0 = c\tau/2$ (per bin), or for the scene-centre "
                r"range $H/\cos\theta_l$ in every column when the reference is the scene centre."
            ),
            equation=r"R_0 = \frac{c\,\tau}{2}",
            primitives=(sample_times, slant_range_of_delay, closest_approach_range),
        ),
        Step(
            title="Migration in the range-Doppler domain",
            text=(
                r"After the azimuth FFT every target at $R_0$ follows the same curve "
                r"$R_0 + \Delta R(f_\eta)$ whatever its azimuth position, so all targets at one "
                r"range are corrected together. The squinted band sits around $f_{\eta c}$, so "
                r"the curve is offset as well as bent: 4.6 m at $f_{\eta c}$ and 14.9 m at the "
                r"upper 3 dB edge in the default scene, against a 1.25 m range cell."
            ),
            equation=(
                r"\Delta R(f_\eta) = \frac{\lambda^{2} R_0 f_\eta^{2}}{8 V_r^{2}}, \quad "
                r"\Delta n = \frac{2\,\Delta R\,f_s}{c}"
            ),
            primitives=(
                wavelength,
                shifted_frequency_axis,
                range_cell_migration,
                migration_samples,
            ),
        ),
        Step(
            title="After the Squint correction",
            text=(
                r"On squint-corrected data the band is centred on 0 Hz and the walk is gone, so "
                r"only the curvature of the corrected geometry is removed: 0 at 0 Hz and 2.99 m "
                r"at the 3 dB band edges in the default scene. Each column's $R_0$ is mapped "
                r"back from its range, assuming targets at the scene centre's along-track "
                r"position."
            ),
            equation=(
                r"R_0 = \frac{R - R_{0c}\sin^{2}\theta_{r,c}/\cos\theta_{r,c}}{\cos\theta_{r,c}}"
                r"\quad \Delta R(f_\eta) = R_0\left[\frac{1 - \sin\theta_{r,c}\sin\theta_\eta}"
                r"{\cos\theta_\eta} - \cos\theta_{r,c}\right]"
            ),
            primitives=(squint_corrected_closest_range, squint_corrected_range_migration),
        ),
        Step(
            title="Sinc interpolation",
            text=(
                r"Each range line is resampled at $\tau + 2\Delta R/c$ with an 8-tap sinc kernel "
                r"tapered by a Kaiser window ($\beta = 2.5$) and normalised to unit gain, so the "
                r"target's energy returns to the column of its $R_0$ in every Doppler row. "
                r"Samples outside the range gate count as zero."
            ),
            equation=(
                r"s_{rcmc}(\tau_j, f_\eta) = \sum_{i} s(\tau_{n+i}, f_\eta)\, "
                r"h\!\left(j + \Delta n - n - i\right)"
            ),
            primitives=(sinc_interpolation,),
        ),
    ),
)
def rcmc(
    data: ProcessingData,
    platform: Platform,
    antenna: Antenna,
    *,
    reference_range: str = "per_bin",
) -> ProcessingData:
    """Move each target's energy back to the range column of its R0, in every Doppler row.

    Parameters
    ----------
    data : ProcessingData
        Matrix with a range time axis and an azimuth frequency axis.
    platform : Platform
        Reads the altitude H (m, > 0), the look angle theta_l (rad, in (0, pi/2)), the squint
        theta_{r,c} (rad) and the velocity V_r (m/s, > 0); the squint is used only on
        squint-corrected data.
    antenna : Antenna
        Reads the carrier f_0 (Hz, > 0).
    reference_range : str, default "per_bin"
        ``"per_bin"`` (R0 = c tau / 2 of each column) or ``"scene_centre"`` (one R0).

    Returns
    -------
    ProcessingData
        Corrected matrix, same shape and axes as ``data``.

    Raises
    ------
    ValueError
        If the range axis is not in the time domain, the azimuth axis is not in the frequency
        domain, ``reference_range`` is unknown or the geometry is invalid.
    """
    if data.range.domain != "time":
        raise ValueError(f"rcmc needs range time data, got range {data.range.domain}.")
    if data.azimuth.domain != "frequency":
        raise ValueError(f"rcmc needs azimuth frequency data, got azimuth {data.azimuth.domain}.")
    altitude, look_angle, squint, velocity = (
        platform.altitude,
        platform.look_angle,
        platform.squint,
        platform.velocity,
    )
    _check_reference_range(reference_range)
    f = shifted_frequency_axis(data.azimuth.length, data.azimuth.rate, data.azimuth.center_bin)[
        row_span(data)
    ]
    r0 = bin_closest_ranges(data, reference_range, altitude, look_angle, squint)
    lam = wavelength(antenna.carrier_frequency)
    if data.squint_corrected:
        migration = squint_corrected_range_migration(f[:, None], r0[None, :], lam, velocity, squint)
    else:
        migration = range_cell_migration(f[:, None], r0[None, :], lam, velocity)
    shift = migration_samples(migration, data.range.rate)
    return replace(data, data=sinc_interpolation(data.data, shift))
