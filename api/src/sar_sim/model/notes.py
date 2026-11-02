"""Assumptions and constraints of the equation model, attached to the nodes they affect."""

from sar_sim.model.types import Note

NOTES: tuple[Note, ...] = (
    # Assumptions
    Note(
        "stop_and_go",
        "assumption",
        "Stop-and-go",
        (
            r"The platform is frozen while a pulse travels to the target and back: the whole "
            r"pulse uses $R(\eta'_n)$ at its transmit time. The motion during the round trip "
            r"($V_r \cdot 2R/c$, about 5 cm in the default scene) and the Doppler scaling inside "
            r"the pulse are neglected; the result is a constant azimuth shift of about 2.5 cm and "
            r"no defocus."
        ),
    ),
    Note(
        "centred_pulse",
        "assumption",
        "Centred pulse",
        (
            r"The pulse is centred on its delay: $\mathrm{rect}$ is 1 on $[-T/2, T/2)$, so an "
            r"echo occupies $[2R/c - T/2,\ 2R/c + T/2)$ and the compressed peak lands at $2R/c$. "
            r"The range gate and the matched filter use the same convention."
        ),
    ),
    Note(
        "flat_earth",
        "assumption",
        "Flat earth and straight track",
        (
            r"The ground is the plane $z = 0$ and the platform flies a straight line at constant "
            r"$H$ and $V_r$, so the range history is the exact hyperbola "
            r"$R(\eta) = \sqrt{R_0^2 + V_r^2\eta^2}$ and a target's elevation angle never "
            r"changes. Earth curvature is not modelled."
        ),
    ),
    Note(
        "main_lobe_only",
        "assumption",
        "Main lobe only",
        (
            r"Beam patterns are zero from the first null $\theta_s$ outwards: no echo comes "
            r"through the sidelobes, so ambiguities from sidelobe returns are not simulated."
        ),
    ),
    Note(
        "point_targets",
        "assumption",
        "Point targets",
        (
            r"Each target is one scatterer with a fixed amplitude $A_0$ or RCS $\sigma$, at most "
            r"16. No clutter, no speckle and no distributed reflectivity."
        ),
    ),
    Note(
        "demodulation_gain",
        "assumption",
        "Demodulation gain in the amplitude",
        (
            r"The factor $1/2$ of real mixing and any receiver gain are absorbed into the "
            r"amplitude. In the radar-equation radiometry $|s|^2 = P_r$ over 1 $\Omega$ at the "
            r"receiver input."
        ),
    ),
    Note(
        "homogeneous_atmosphere",
        "assumption",
        "Homogeneous atmosphere",
        (
            r"The specific attenuation $\alpha$ is constant along the whole path, so "
            r"$L_{atm} = 10^{2\alpha R/10}$. It overestimates satellite paths, most of which lie "
            r"above the atmosphere."
        ),
    ),
    Note(
        "same_antenna",
        "assumption",
        "Same antenna on transmit and receive",
        (
            r"The same antenna transmits and receives, so the radar equation has $G^2$ with "
            r"$G = D$, the aperture directivity; ohmic losses go in $L_s$."
        ),
    ),
    Note(
        "ideal_receiver",
        "assumption",
        "Ideal receiver filter on the noise",
        (
            r"The receiver filter is an ideal brick wall at $|f| \le B/2$ and acts on the noise "
            r"only; the echoes are not filtered."
        ),
    ),
    Note(
        "pulses_in_flight",
        "assumption",
        "Pulses in flight not modelled",
        (
            r"Fast time is measured from each pulse's own transmission. When "
            r"$2R/c > 1/\mathrm{PRF}$ the echo is still filed under its own pulse: eclipsing by "
            r"later transmissions and range ambiguities are not simulated. It matters for "
            r"satellite scenes."
        ),
    ),
    # Constraints
    Note(
        "sampling_vs_bandwidth",
        "constraint",
        "Sampling rate above bandwidth",
        (
            r"The complex sampling rate must exceed the chirp bandwidth, "
            r"$\alpha_{os} = f_s/B > 1$ (1.1 to 1.4 is typical); below 1 the chirp aliases. The "
            r"API accepts $f_s < B$; only the oversampling badge in the app warns."
        ),
    ),
    Note(
        "tbp_posp",
        "constraint",
        "Large time-bandwidth product",
        (
            r"Stationary-phase results (the POSP spectrum, the analytic matched filter) hold "
            r"when $\mathrm{TBP} = |K|T^2 > 100$."
        ),
    ),
    Note(
        "footprint",
        "constraint",
        "Targets inside the footprint",
        (
            r"A target must lie on the ground between the near and far 3 dB edges of the "
            r"elevation beam, $\theta_l \mp \theta_{el}/2$; otherwise it is rejected."
        ),
    ),
    Note(
        "receive_window_fit",
        "constraint",
        "Echoes fit the receive window",
        (
            r"All echoes must fit between two transmissions: "
            r"$N_r \le \lfloor (1/\mathrm{PRF} - T) f_s \rfloor$, otherwise the scenario is "
            r"rejected."
        ),
    ),
    Note(
        "prf_vs_doppler",
        "constraint",
        "PRF above the Doppler bandwidth",
        (
            r"The PRF (or $\mathrm{PRF}/k$ after a presum) must exceed the Doppler bandwidth, "
            r"about $0.886 \cdot 2V_r/L_a$; below it the azimuth spectrum aliases."
        ),
    ),
    Note(
        "grating_lobes",
        "constraint",
        "Element spacing below a wavelength",
        (
            r"Array elements spaced $d \ge \lambda$ apart produce grating lobes; keep "
            r"$d/\lambda < 1$."
        ),
    ),
    Note(
        "matrix_cap",
        "constraint",
        "Raw matrix size cap",
        (
            r"The raw matrix holds at most $2^{24}$ samples in a live run (more in the "
            r"background, set by the machine); a presum factor $k$ divides the rows by $k$."
        ),
    ),
    Note(
        "noise_needs_radar",
        "constraint",
        "Noise needs the radar equation",
        (
            r"Receiver noise is only allowed in the radar-equation radiometry, where amplitudes "
            r"are in $\sqrt{\mathrm{W}}$ and $N = kT_{sys}B$ has the same unit."
        ),
    ),
)
