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
            r"Flat Earth; straight, circular or helical track. The ground is the plane $z = 0$. "
            r"On the straight track the platform flies a line at constant $H$ and $V_r$, so the "
            r"range history is the exact hyperbola $R(\eta) = \sqrt{R_0^2 + V_r^2\eta^2}$ and a "
            r"target's elevation angle never changes. On a circular or helical track the platform "
            r"circles the scene centre at the ground radius $r_c$ and the range is the distance "
            r"from the track to the target. Earth curvature is not modelled."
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
    Note(
        "window_on_reception",
        "assumption",
        "Window on reception",
        (
            r"The transmitted chirp is unweighted; the window sits only in the matched filter. It "
            r"lowers the sidelobes at the cost of a wider main lobe ($\gamma_w > 1$) and an SNR "
            r"loss. The array taper evaluates the same equations at the element positions $x_m$."
        ),
    ),
    Note(
        "main_lobe_region",
        "assumption",
        "Main-lobe region",
        (
            r"The quality metrics are measured on $M$ samples around the peak, interpolated $U$ "
            r"times by FFT zero padding. The PSLR takes the highest sample outside the first "
            r"nulls; the ISLR counts as main lobe $|t - t_p| \le \alpha\,\mathrm{IRW}/2$."
        ),
    ),
    Note(
        "quadratic_phase_error_model",
        "assumption",
        "Quadratic phase error model",
        (
            r"A chirp-rate error $\Delta K$ of the matched filter is modelled as the pure "
            r"quadratic phase $\mathrm{QPE}\,(2f/B)^2$ across the band, "
            r"$\mathrm{QPE} = \pi\Delta K (T/2)^2$, which holds under stationary phase "
            r"($\mathrm{TBP} > 100$). The sweep repeats the measurement for $|\mathrm{QPE}|$ up "
            r"to $\max(0.8\pi, |\mathrm{QPE}|)$."
        ),
    ),
    Note(
        "real_array_weights",
        "assumption",
        "Real array weights",
        (
            r"The element weights $a_m$ are real and the same array transmits and receives, so "
            r"$|AF|$ is symmetric and the beam stays centred on $(\theta_l, \theta_{r,c})$: no "
            r"electronic steering."
        ),
    ),
    Note(
        "aperture_formula",
        "assumption",
        "Aperture-formula directivity",
        (
            r"The directivity is the large-aperture formula "
            r"$D = 4\pi L W \eta_{az}\eta_{el}/\lambda^2$ with the taper efficiency "
            r"$\eta = (\sum a_m)^2/(N\sum a_m^2)$, not an integral of the pattern."
        ),
    ),
    Note(
        "handout_aperture_forms",
        "assumption",
        "Handout aperture forms",
        (
            r"The exposure time (5.38) gives $V_r T_a = R(\eta_c)\,\theta_{bw}/\cos\theta_{r,c}$ "
            r"while the synthetic aperture (5.51) is $L_s = R(\eta_c)\,\theta_{bw}$; they differ "
            r"by $1/\cos\theta_{r,c}$ when the squint is not zero. Both are implemented as "
            r"printed."
        ),
    ),
    Note(
        "ideal_image_snr",
        "assumption",
        "Ideal image SNR",
        (
            r"$\mathrm{SNR}_{img} = \mathrm{SNR}_{in} + 10\log_{10}(|K|T^2) + 10\log_{10}N_a$ "
            r"assumes rectangular windows and no beam or window loss; the 2D Point-target "
            r"analysis measures the real one."
        ),
    ),
    Note(
        "no_src",
        "assumption",
        "No secondary range compression",
        (
            r"Neither RDA applies a secondary range compression (SRC): the range-azimuth "
            r"coupling of the exact range history in the raw data is left uncorrected, so the "
            r"range focus degrades as the squint, the bandwidth or the aperture grow (Cumming & "
            r"Wong ch. 6)."
        ),
    ),
    Note(
        "parabolic_rcm",
        "assumption",
        "Parabolic range migration",
        (
            r"The RDA corrects $\Delta R(f_\eta) = \lambda^2 R_0 f_\eta^2/(8V_r^2)$, the "
            r"parabolic approximation of the hyperbolic range history (Cumming & Wong eq. "
            r"6.25). The Squinted RDA removes the exact migration left after its correction "
            r"instead."
        ),
    ),
    Note(
        "azimuth_filter_fm_rate",
        "assumption",
        "Azimuth filter from the FM rate",
        (
            r"The RDA's azimuth filter $\exp\{-j\pi f_\eta^2/K_a\}$ is the stationary-phase "
            r"spectrum of a linear azimuth chirp of rate $K_a$, fitted at $f_{\eta c}$; the rest "
            r"of the hyperbolic phase is not matched and leaves a small azimuth shift (0.13 m in "
            r"the default scene). The Squinted RDA uses the exact phase."
        ),
    ),
    Note(
        "known_doppler",
        "assumption",
        "Doppler parameters from the geometry",
        (
            r"The Doppler centroid $f_{\eta c}$ and the FM rate $K_a$ are computed from the "
            r"scenario geometry, not estimated from the data: no centroid estimation and no "
            r"autofocus, so they are exact for the simulated straight track."
        ),
    ),
    Note(
        "sinc_interpolator",
        "assumption",
        "Sinc interpolator",
        (
            r"RCMC reads each range line at $\tau + 2\Delta R/c$ with an 8-tap sinc kernel "
            r"tapered by a Kaiser window ($\beta = 2.5$) and normalised to unit gain; samples "
            r"outside the range gate count as zero. Its small loss is not in the expected SNR."
        ),
    ),
    Note(
        "processed_doppler_band",
        "assumption",
        "Processed Doppler band",
        (
            r"The azimuth window spans $f_{\eta c} \pm \Delta f_{dop}/2$, the 3 dB Doppler band, "
            r"and zeroes the rest of the PRF band, so the processed bandwidth, not the PRF, sets "
            r"the azimuth resolution."
        ),
    ),
    Note(
        "squint_corrected_geometry",
        "assumption",
        "Squint-corrected geometry",
        (
            r"After the Squint correction each range column's $R_0$ is mapped back assuming its "
            r"targets sit at the scene centre's along-track position, and a target focuses at "
            r"its beam-centre crossing $(x_w, R_w)$: the image is skewed, a target at $x$ "
            r"appearing $x\sin\theta_{r,c}$ farther in range."
        ),
    ),
    Note(
        "same_as_signal",
        "assumption",
        "Same as Signal",
        (
            r"Range matched filter follows Signal's window and matched filter, and Azimuth "
            r"matched filter, Range correlation and Azimuth correlation follow Signal's window, "
            r"while their Same as Signal switch is on; switched "
            r"off, the block uses its own choice and the model lights both options. The window "
            r"parameters ($\beta$, $\bar{n}$, SLL) are always drawn as Signal's inputs."
        ),
    ),
    Note(
        "noise_floor_estimate",
        "assumption",
        "Noise floor estimate",
        (
            r"The noise floor is $\mathrm{median}|s|^2/\ln 2$ over $\pm 64$ samples per axis "
            r"around the peak, without the 33-sample bands through every target ($|s|^2$ of "
            r"circular Gaussian noise is exponential, with median $\ln 2$ times its mean)."
        ),
    ),
    Note(
        "zero_padding",
        "assumption",
        "Zero padding",
        (
            r"The Range and Azimuth FFT blocks pad every line to $N \ge 2n$ by default, so the "
            r"matched-filter correlation does not wrap around; switched off, $N = n$ and the "
            r"circular wrap shows. The equations draw the padded case."
        ),
    ),
    Note(
        "expected_image_snr",
        "assumption",
        "Expected image SNR",
        (
            r"The 2D analysis compares the measured SNR with "
            r"$\mathrm{SNR}_{exp} = \mathrm{SNR}_{img} + L_r + L_a$, the ideal image SNR of the "
            r"link budget plus the SNR losses that the range and azimuth compression blocks "
            r"record. The app adds them; a cut aperture and the RCMC interpolation are not "
            r"included."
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
    Note(
        "peak_search",
        "constraint",
        "Peak search radius",
        (
            r"The 2D analysis looks for each target's peak within 32 samples of its expected "
            r"position on each axis, and the $M \times M$ chip around the peak must fit inside "
            r"the image; otherwise the target is reported as not analysed."
        ),
    ),
)
