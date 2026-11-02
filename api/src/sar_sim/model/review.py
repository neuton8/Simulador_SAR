"""Audit status of the nodes; a node without an entry is unreviewed."""

from sar_sim.model.types import Review

REVIEWS: dict[str, Review] = {
    "chirp": Review(
        "ok",
        "2026-11-02",
        (
            "Checked numerically: the instantaneous frequency matches $Kt$ within 5e-6 Hz for "
            "both signs of $K$; the DFT spectrum matches the POSP form at TBP 1000 (magnitude "
            "1.0003, phase rms 0.02 rad)."
        ),
    ),
    "bandwidth": Review(
        "ok",
        "2026-11-02",
        (
            "Checked numerically: the sampled chirp sweeps $\\pm B/2$ (-49.96 to +49.87 MHz "
            "for $B$ = 100 MHz)."
        ),
    ),
    "point_target_echo": Review(
        "ok",
        "2026-11-02",
        (
            "Checked numerically with an off-grid range: the compressed peak lands within "
            "0.37 cm of $2R/c$, its phase equals $-4\\pi f_0 R/c$, and the azimuth FM rate "
            "fitted from the phase history matches $2V_r^2/(\\lambda R_0)$ to 3e-5."
        ),
    ),
    "pulse_support": Review(
        "ok",
        "2026-11-02",
        "Checked numerically: it covers all 1200 non-zero samples of the delayed pulse, none "
        "misplaced.",
    ),
}
