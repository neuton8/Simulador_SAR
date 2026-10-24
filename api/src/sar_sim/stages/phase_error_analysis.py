"""Phase error analysis stage: point-target quality versus quadratic phase error."""

from collections.abc import Callable
from typing import Any

import numpy as np

from sar_sim.core.registry import Param, stage
from sar_sim.primitives.processing.matched_filter import (
    pulse_compression,
    quadratic_phase_error,
    quadratic_phase_error_filter,
)
from sar_sim.primitives.quality.chip import interpolated_chip, peak_index
from sar_sim.primitives.quality.metrics import (
    impulse_response_width,
    integrated_sidelobe_ratio,
    peak_sidelobe_ratio,
    relative_irw_broadening,
)
from sar_sim.primitives.signal.spectrum import fourier_transform
from sar_sim.stages.point_target_analysis import point_target_analysis

QPE_SWEEP_MAX = 0.8 * np.pi
QPE_SWEEP_POINTS = 41


def _metric(fn: Callable[..., float], *args: Any) -> float | None:
    """Value of a quality metric, or None when it cannot be measured inside the chip."""
    try:
        return fn(*args)
    except ValueError:
        return None


@stage(
    name="phase_error_analysis",
    title="Phase error analysis",
    params=[
        *point_target_analysis.__stage__.params,  # type: ignore[attr-defined]
        Param("chirp_rate_error", unit="Hz/s", symbol="\\Delta K"),
    ],
    primitives=[
        quadratic_phase_error,
        fourier_transform,
        quadratic_phase_error_filter,
        pulse_compression,
        peak_index,
        interpolated_chip,
        impulse_response_width,
        relative_irw_broadening,
        peak_sidelobe_ratio,
        integrated_sidelobe_ratio,
    ],
)
def phase_error_analysis(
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
    chirp_rate_error: float = 0.0,
) -> dict[str, Any]:
    """Measure point-target quality under a quadratic phase error and sweep it.

    The arguments are those of ``point_target_analysis`` plus the matched-filter
    chirp-rate error. The QPE is ``pi * dK * (T / 2)^2``; the sweep runs over 41 values
    from 0 to ``max(0.8 pi, |QPE|)`` with the sign of the QPE.

    Parameters
    ----------
    pulse_duration, chirp_rate, sampling_rate, window, kaiser_beta, taylor_nbar,
    taylor_sidelobe_level, filter_design, target_delay, chip_size, upsample_factor,
    main_lobe_factor
        As in ``point_target_analysis``.
    chirp_rate_error : float, default 0.0
        Matched-filter chirp-rate error dK in Hz/s, finite.

    Returns
    -------
    dict
        ``qpe`` (rad); ``ideal_chip_time`` (s) and ``ideal_chip`` (complex) without error;
        ``chip_time`` (s) and ``chip`` (complex) with the QPE; ``irw`` (s),
        ``irw_broadening_percent``, ``pslr`` (dB) and ``islr`` (dB) with the QPE, each None
        when not measurable inside the chip; ``sweep_qpe`` (rad) and the lists
        ``sweep_irw_broadening_percent``, ``sweep_pslr``, ``sweep_islr`` (None where not
        measurable).

    Raises
    ------
    ValueError
        If any argument is invalid (see ``point_target_analysis`` and
        ``quadratic_phase_error``).
    """
    qpe = quadratic_phase_error(chirp_rate_error, pulse_duration)
    ideal = point_target_analysis(
        pulse_duration=pulse_duration,
        chirp_rate=chirp_rate,
        sampling_rate=sampling_rate,
        window=window,
        kaiser_beta=kaiser_beta,
        taylor_nbar=taylor_nbar,
        taylor_sidelobe_level=taylor_sidelobe_level,
        filter_design=filter_design,
        target_delay=target_delay,
        chip_size=chip_size,
        upsample_factor=upsample_factor,
        main_lobe_factor=main_lobe_factor,
    )
    spectrum = fourier_transform(ideal["echo"], sampling_rate)

    def measure(q: float) -> dict[str, Any]:
        filt = quadratic_phase_error_filter(
            ideal["frequency"], ideal["matched_filter"], ideal["bandwidth"], q
        )
        compressed = pulse_compression(spectrum, filt, sampling_rate)
        (n0,) = peak_index(compressed)
        chip_time, chip = interpolated_chip(
            ideal["time"], compressed, n0, chip_size, upsample_factor
        )
        irw = _metric(impulse_response_width, chip_time, chip)
        return {
            "chip_time": chip_time,
            "chip": chip,
            "irw": irw,
            "broadening": None if irw is None else relative_irw_broadening(irw, ideal["irw"]),
            "pslr": _metric(peak_sidelobe_ratio, chip),
            "islr": (
                None
                if irw is None
                else _metric(integrated_sidelobe_ratio, chip_time, chip, irw, main_lobe_factor)
            ),
        }

    point = measure(qpe)
    sweep_qpe = np.copysign(np.linspace(0.0, max(QPE_SWEEP_MAX, abs(qpe)), QPE_SWEEP_POINTS), qpe)
    sweep = [measure(float(q)) for q in sweep_qpe]
    return {
        "qpe": qpe,
        "ideal_chip_time": ideal["chip_time"],
        "ideal_chip": ideal["chip"],
        "chip_time": point["chip_time"],
        "chip": point["chip"],
        "irw": point["irw"],
        "irw_broadening_percent": point["broadening"],
        "pslr": point["pslr"],
        "islr": point["islr"],
        "sweep_qpe": sweep_qpe,
        "sweep_irw_broadening_percent": [s["broadening"] for s in sweep],
        "sweep_pslr": [s["pslr"] for s in sweep],
        "sweep_islr": [s["islr"] for s in sweep],
    }
