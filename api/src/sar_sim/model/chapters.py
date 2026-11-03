"""The design story: the order in which a radar designer works, one chapter per decision."""

from sar_sim.model.types import Chapter

CHAPTERS: tuple[Chapter, ...] = (
    Chapter(
        "waveform",
        "Waveform",
        (
            r"Start from the range resolution: it fixes the bandwidth $B = |K|T$ "
            r"($\rho_r \approx 0.886\,c/2B$). The pulse length $T$ sets the energy per pulse, "
            r"and the sampling rate $f_s$ must exceed $B$. The phase, the instantaneous "
            r"frequency and the spectrum, the DFT against its stationary-phase form, show the "
            r"chirp this gives."
        ),
        (
            "input.pulse_duration",
            "input.chirp_rate",
            "input.sampling_rate",
            "chirp",
            "bandwidth",
            "chirp_num_samples",
            "time_axis",
            "frequency_axis",
            "chirp_phase",
            "instantaneous_frequency",
            "time_bandwidth_product",
            "oversampling_ratio",
            "resolution_3db",
            "fourier_transform",
            "posp_spectrum",
        ),
        ("sampling_vs_bandwidth", "tbp_posp", "centred_pulse"),
    ),
    Chapter(
        "pulse_compression",
        "Pulse compression",
        (
            r"Choose how the echo is compressed: a smoothing window (rectangular, Kaiser, "
            r"Hamming, Hann or Taylor) and a matched filter built from the replica or "
            r"analytically. One test echo is compressed and measured on an interpolated chip: "
            r"the IRW and its broadening $\gamma_w$ against the sidelobes (PSLR, ISLR). A "
            r"stronger window lowers the sidelobes and widens the main lobe."
        ),
        (
            "input.kaiser_beta",
            "input.taylor_nbar",
            "input.taylor_sidelobe_level",
            "input.target_delay",
            "input.chip_size",
            "input.upsample_factor",
            "input.main_lobe_factor",
            "fft_length",
            "rectangular_window",
            "kaiser_window",
            "hamming_window",
            "hann_window",
            "taylor_window",
            "replica_matched_filter",
            "analytic_matched_filter",
            "pulse_compression",
            "peak_index",
            "interpolated_chip",
            "peak_magnitude",
            "peak_position",
            "peak_phase",
            "impulse_response_width",
            "irw_broadening",
            "samples_per_resolution",
            "peak_sidelobe_ratio",
            "integrated_sidelobe_ratio",
        ),
        ("window_on_reception", "main_lobe_region", "tbp_posp"),
    ),
    Chapter(
        "phase_error",
        "Phase error",
        (
            r"Decide how far the matched filter's chirp rate may be off: an error $\Delta K$ "
            r"leaves a quadratic phase error $\mathrm{QPE} = \pi\Delta K(T/2)^2$ at the band "
            r"edge, which widens the IRW and raises the sidelobes (Cumming & Wong Fig. 3.14)."
        ),
        (
            "input.chirp_rate_error",
            "quadratic_phase_error",
            "quadratic_phase_error_filter",
            "relative_irw_broadening",
        ),
        ("quadratic_phase_error_model", "tbp_posp"),
    ),
    Chapter(
        "carrier_antenna",
        "Carrier and antenna",
        (
            r"The carrier $f_0$ fixes $\lambda$. The antenna size, or the array design, sets "
            r"the beamwidth of each plane ($\theta \approx 0.886\,\lambda/D$), the two-way "
            r"pattern that weights every echo and the gain $G$."
            r" The full cuts with their sidelobes, the sidelobe ratios and any grating lobes "
            r"show the antenna this gives."
        ),
        (
            "input.carrier_frequency",
            "input.antenna_length",
            "input.antenna_height",
            "input.array",
            "wavelength",
            "beamwidth",
            "sinc_support_angle",
            "element_positions",
            "array_main_lobe",
            "equivalent_length",
            "taper_efficiency",
            "aperture_directivity",
            "sinc_beam_pattern",
            "array_beam_pattern",
            "two_way_pattern",
            "sinc_pattern",
            "chebyshev_weights",
            "array_factor",
            "element_factor",
            "array_pattern",
            "grating_lobe_angles",
            "pattern_sidelobe_ratios",
        ),
        (
            "main_lobe_only",
            "same_antenna",
            "grating_lobes",
            "real_array_weights",
            "aperture_formula",
        ),
    ),
    Chapter(
        "geometry",
        "Geometry and platform",
        (
            r"Altitude and look angle place the beam on the ground ($G = H\tan\theta_l$, near "
            r"and far edges); the squint tilts it forward or back; the velocity sets how fast "
            r"the platform crosses each target. Each target then has its closest range $R_0$, "
            r"its zero-Doppler time $\eta_{ca}$ and its range history $R(\eta)$. The scene "
            r"centre's $R_0$ and $R(\eta_c)$, the swath width and the footprint follow."
        ),
        (
            "input.altitude",
            "input.velocity",
            "input.look_angle",
            "input.squint",
            "input.targets",
            "ground_range",
            "beam_edge_angles",
            "target_position",
            "target_closest_range",
            "zero_doppler_time",
            "beam_center_crossing_time",
            "platform_position",
            "beam_angles",
            "relative_slow_time",
            "range_equation",
            "closest_approach_range",
            "beam_center_range",
            "swath_width",
            "nadir_point",
            "footprint_boundary",
            "ground_grid",
        ),
        ("flat_earth", "stop_and_go", "footprint", "point_targets"),
    ),
    Chapter(
        "resolution",
        "Resolution and synthetic aperture",
        (
            r"The resolutions follow from earlier choices: in range $\rho_r = c\rho_\tau/2$ "
            r"from the bandwidth and the window's $\gamma_w$ (on the ground "
            r"$\rho_r/\sin\theta_i$), in azimuth $\rho_a = L_a/2$ from the antenna length. A "
            r"target stays in the beam for $T_a$ along a synthetic aperture $L_s$, and its "
            r"Doppler sweeps at the rate $K_a$."
        ),
        (
            "resolution_3db",
            "slant_range_resolution",
            "ground_range_resolution",
            "azimuth_resolution",
            "real_aperture_resolution",
            "azimuth_fm_rate",
            "exposure_time",
            "synthetic_aperture_length",
            "synthetic_aperture_endpoints",
        ),
        ("handout_aperture_forms", "flat_earth"),
    ),
    Chapter(
        "timing",
        "PRF and timing",
        (
            r"Choose the PRF: above the Doppler bandwidth $\Delta f_{dop}$ "
            r"($\alpha_{os,a} > 1$), low enough to leave a receive window "
            r"$1/\mathrm{PRF} - T$ for the echo of the whole swath ($T_{echo}$, $N_{swath}$ "
            r"samples). The pulses fired while a target is in the main lobe (or inside a manual "
            r"flight) are recorded, and the range gate runs from the earliest to the latest "
            r"echo."
        ),
        (
            "input.prf",
            "input.flight_start",
            "input.flight_stop",
            "receive_window",
            "samples_in_window",
            "main_lobe_interval",
            "pulse_window",
            "flight_pulse_window",
            "sample_times",
            "range_gate",
            "pulse_support",
            "doppler_centroid",
            "doppler_bandwidth",
            "azimuth_oversampling",
            "window_slant_extent",
            "echo_duration",
            "swath_samples",
            "pulses_in_flight",
        ),
        ("prf_vs_doppler", "receive_window_fit", "pulses_in_flight"),
    ),
    Chapter(
        "link_budget",
        "Link budget",
        (
            r"Transmit power, losses and the target RCS give the received power $P_r$ at each "
            r"pulse; the noise figure and the antenna temperature give the noise power "
            r"$N = kT_{sys}B$. Their ratio is the SNR of one pulse (radar-equation radiometry "
            r"only). With the range gain $|K|T^2$ and the azimuth gain $N_a$ it gives the ideal "
            r"image SNR."
        ),
        (
            "input.transmit_power",
            "input.system_loss",
            "input.atmospheric_attenuation",
            "input.target_rcs",
            "input.noise_figure",
            "input.antenna_temperature",
            "two_way_atmospheric_loss",
            "received_power",
            "step.amplitude",
            "system_noise_temperature",
            "thermal_noise_power",
            "pulse_snr",
            "azimuth_samples",
            "image_snr",
        ),
        ("homogeneous_atmosphere", "same_antenna", "demodulation_gain", "ideal_image_snr"),
    ),
    Chapter(
        "raw_data",
        "Raw data",
        (
            r"Nothing new is chosen here: every earlier choice meets in the echo. Each target's "
            r"echo is the chirp delayed by $2R(\eta)/c$, turned by the carrier phase "
            r"$e^{-j4\pi f_0 R/c}$ and weighted by $A\,w$; the echoes add up and the receiver "
            r"noise, when on, is added."
        ),
        (
            "input.noise_seed",
            "point_target_echo",
            "step.sum_targets",
            "complex_gaussian_noise",
            "ideal_receiver_filter",
            "step.receiver_noise",
        ),
        ("point_targets", "ideal_receiver", "noise_needs_radar", "matrix_cap"),
    ),
    Chapter(
        "presum",
        "Presum",
        (
            r"Optionally choose a presum factor $k$: the pulses are low-pass filtered around "
            r"the Doppler centroid and every $k$-th one is kept, cutting the matrix size by "
            r"$k$. $\mathrm{PRF}/k$ must stay above the Doppler bandwidth."
        ),
        (
            "input.presum",
            "doppler_centroid",
            "presum_window",
            "presum_filter",
            "presum_lines",
        ),
        ("prf_vs_doppler", "matrix_cap"),
    ),
)
