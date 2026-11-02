"""LaTeX text for the link budget: its equations with the numbers filled in (KaTeX)."""

import math
from collections.abc import Mapping

from sar_sim.core.constants import BOLTZMANN, REFERENCE_TEMPERATURE


def latex_number(value: float, digits: int = 4) -> str:
    r"""``value`` with ``digits`` significant digits, as LaTeX.

    Fixed notation for ``1e-2 <= abs(value) < 1e4``, otherwise ``m\times10^{e}``.

    Parameters
    ----------
    value : float
        Finite number.
    digits : int, default 4
        Significant digits, >= 1.

    Returns
    -------
    str
        The number; ``"0"`` for zero.

    Raises
    ------
    ValueError
        If ``value`` is not finite or ``digits < 1``.
    """
    if not math.isfinite(value):
        raise ValueError(f"value must be finite, got {value}.")
    if digits < 1:
        raise ValueError(f"digits must be >= 1, got {digits}.")
    if value == 0:
        return "0"
    mantissa, exponent = f"{value:.{digits - 1}e}".split("e")
    e = int(exponent)
    if -2 <= e <= 3:
        return f"{value:.{max(0, digits - 1 - e)}f}"
    return rf"{mantissa}\times10^{{{e}}}"


def link_budget_latex(
    budget: Mapping[str, float],
    transmit_power: float,
    rcs: float,
    antenna_temperature: float,
) -> dict[str, str]:
    """The four equations of the budget with the numbers of ``link_budget`` substituted.

    Parameters
    ----------
    budget : mapping
        The result of the ``link_budget`` stage.
    transmit_power : float
        Peak transmit power P_t in W used for the budget.
    rcs : float
        Radar cross section sigma in m^2 used for the budget.
    antenna_temperature : float
        Antenna noise temperature T_ant in K used for the budget.

    Returns
    -------
    dict of str to str
        KaTeX for ``received_power``, ``noise_power``, ``snr_in`` and ``image_snr``.

    Raises
    ------
    KeyError
        If ``budget`` lacks a key of the ``link_budget`` result.
    """
    n = latex_number
    gain = 10 ** (budget["gain"] / 10)
    t_ref = f"{REFERENCE_TEMPERATURE:g}"
    return {
        "received_power": (
            rf"P_r = \frac{{{n(transmit_power)} \cdot ({n(gain)})^{{2}} \cdot "
            rf"({n(budget['wavelength'])})^{{2}} \cdot {n(rcs)}}}"
            rf"{{(4\pi)^{{3}} \cdot ({n(budget['beam_center_range'])})^{{4}} \cdot "
            rf"{n(budget['system_loss_factor'])} \cdot {n(budget['atmospheric_loss_factor'])}}} "
            rf"= {n(budget['received_power'])}\ \mathrm{{W}}"
        ),
        "noise_power": (
            rf"N = k\,[T_{{ant}} + T_0(F - 1)]\,B = {n(BOLTZMANN)} \cdot "
            rf"[{n(antenna_temperature)} + {t_ref} \cdot ({n(budget['noise_factor'])} - 1)] "
            rf"\cdot {n(budget['bandwidth'])} = {n(budget['noise_power'])}\ \mathrm{{W}}"
        ),
        "snr_in": (
            rf"\mathrm{{SNR}}_{{in}} = 10\log_{{10}}"
            rf"\frac{{{n(budget['received_power'])}}}{{{n(budget['noise_power'])}}} "
            rf"= {budget['snr_in']:.2f}\ \mathrm{{dB}}"
        ),
        "image_snr": (
            rf"\mathrm{{SNR}}_{{img}} = {budget['snr_in']:.2f} + "
            rf"10\log_{{10}}{n(budget['time_bandwidth_product'])} + "
            rf"10\log_{{10}}{budget['azimuth_samples']} = {budget['image_snr']:.2f}\ \mathrm{{dB}}"
        ),
    }
