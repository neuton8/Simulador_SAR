"""The design story: the order in which a radar designer works, one chapter per decision."""

from sar_sim.model.types import Chapter

CHAPTERS: tuple[Chapter, ...] = (
    Chapter(
        "waveform",
        "Waveform",
        (
            r"Start from the range resolution: it fixes the bandwidth $B = |K|T$ "
            r"($\rho_r \approx 0.886\,c/2B$). The pulse length $T$ sets the energy per pulse, "
            r"and the sampling rate $f_s$ must exceed $B$."
        ),
        (
            "input.pulse_duration",
            "input.chirp_rate",
            "input.sampling_rate",
            "chirp",
            "bandwidth",
        ),
        ("sampling_vs_bandwidth", "tbp_posp", "centred_pulse"),
    ),
    Chapter(
        "carrier_antenna",
        "Carrier and antenna",
        (
            r"The carrier $f_0$ fixes $\lambda$. The antenna size, or the array design, sets "
            r"the beamwidth of each plane ($\theta \approx 0.886\,\lambda/D$), the two-way "
            r"pattern that weights every echo and the gain $G$."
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
        ),
        ("main_lobe_only", "same_antenna", "grating_lobes"),
    ),
    Chapter(
        "geometry",
        "Geometry and platform",
        (
            r"Altitude and look angle place the beam on the ground ($G = H\tan\theta_l$, near "
            r"and far edges); the squint tilts it forward or back; the velocity sets how fast "
            r"the platform crosses each target. Each target then has its closest range $R_0$, "
            r"its zero-Doppler time $\eta_{ca}$ and its range history $R(\eta)$."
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
        ),
        ("flat_earth", "stop_and_go", "footprint", "point_targets"),
    ),
    Chapter(
        "timing",
        "PRF and timing",
        (
            r"Choose the PRF: high enough to sample the Doppler bandwidth, low enough to leave "
            r"a receive window $1/\mathrm{PRF} - T$ for all echoes. The pulses fired while a "
            r"target is in the main lobe (or inside a manual flight) are recorded, and the "
            r"range gate runs from the earliest to the latest echo."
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
            r"only)."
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
        ),
        ("homogeneous_atmosphere", "same_antenna", "demodulation_gain"),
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
