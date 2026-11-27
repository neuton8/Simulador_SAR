"""The design story: the order in which a radar designer works, one chapter per decision.

The hand-written chapters run from the waveform to the raw data. The processing chapters are
generated, one per block in the order of the registered pipelines, from ``BLOCK_STORIES``.
"""

from collections.abc import Sequence

from sar_sim.core.blocks import get_block, list_blocks
from sar_sim.core.pipelines import list_pipelines
from sar_sim.core.registry import get_stage
from sar_sim.model.lanes import LANES
from sar_sim.model.types import BlockStory, Chapter, Node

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
            "input.trajectory_radius",
            "input.start_angle",
            "input.arc_span",
            "input.pitch",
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
            "track_angle",
            "track_altitude",
            "helix_climb_rate",
            "platform_track",
            "range_from_track",
            "boresight",
            "depression_angle",
            "centre_range",
            "steered_beam_angles",
            "placement_radius",
            "disc_doppler_bandwidth",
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
            "arc_pulse_count",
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

# What is decided in each processing block and what to watch; the chapter's order and nodes are
# generated (see ``processing_chapters``).
BLOCK_STORIES: dict[str, BlockStory] = {
    "range_fft": BlockStory(
        (
            r"Nothing is chosen but the zero padding: every range line of the raw matrix is "
            r"padded to $N \ge 2n$ samples and moved to range frequency $f_\tau$, where range "
            r"compression is a product."
        ),
        ("zero_padding",),
    ),
    "range_compression": BlockStory(
        (
            r"Choose the window and the matched filter of the processor, by default Signal's. "
            r"Every range line is multiplied by the same filter $H(f_\tau)$, so after the Range "
            r"IFFT each echo is a peak about $1/B$ wide at $2R(\eta)/c$. The window costs an SNR "
            r"loss $L_r$."
        ),
        ("same_as_signal", "window_on_reception", "no_src"),
    ),
    "range_correlation": BlockStory(
        (
            r"Choose the window, by default Signal's. Every range line is correlated sample by "
            r"sample with the windowed chirp replica: the matched filter in the time domain, "
            r"equal to Range FFT, Range matched filter and Range IFFT with zero padding, at $NM$ "
            r"products per line instead of $N\log N$. The window costs the same SNR loss $L_r$."
        ),
        ("same_as_signal", "window_on_reception", "no_src"),
    ),
    "squint_correction": BlockStory(
        (
            r"Only in the Squinted RDA: a linear phase in range frequency removes the range walk "
            r"$V_r\sin\theta_{r,c}(\eta - \eta_{ref})$ and moves the Doppler centroid to 0 Hz. "
            r"RCMC, azimuth compression and the analysis then use the exact models of the "
            r"corrected geometry, and each target focuses at its beam-centre crossing."
        ),
        ("squint_corrected_geometry", "flat_earth"),
    ),
    "range_ifft": BlockStory(
        r"Nothing is chosen: the inverse FFT returns every line to fast time and drops the "
        r"padded tail. Each target is now a thin line that follows its range migration."
    ),
    "azimuth_fft": BlockStory(
        (
            r"Nothing is chosen but the zero padding: the azimuth axis is centred on the Doppler "
            r"centroid $f_{\eta c}$ (0 Hz after the Squint correction) so the band, sampled at "
            r"the PRF, stays in one piece, and every column moves to azimuth frequency $f_\eta$, "
            r"the range-Doppler domain."
        ),
        ("prf_vs_doppler", "known_doppler", "zero_padding"),
    ),
    "rcmc": BlockStory(
        (
            r"Choose the reference range: per range bin ($R_0 = c\tau/2$) or the scene centre "
            r"only. In the range-Doppler domain every target at one $R_0$ follows the same "
            r"migration $\Delta R(f_\eta)$; a sinc interpolator removes it, so each target's "
            r"energy returns to its range column."
        ),
        ("parabolic_rcm", "sinc_interpolator", "no_src"),
    ),
    "azimuth_compression": BlockStory(
        (
            r"Choose the azimuth window (by default Signal's) and the reference range of $K_a$. "
            r"The window spans the Doppler band $\Delta f_{dop}$ around $f_{\eta c}$ and the "
            r"matched filter $e^{-j\pi f_\eta^2/K_a}$ (the exact filter after the Squint "
            r"correction) focuses each target; the beam and the window cost an SNR loss $L_a$."
        ),
        ("processed_doppler_band", "azimuth_filter_fm_rate", "same_as_signal", "known_doppler"),
    ),
    "azimuth_ifft": BlockStory(
        r"Nothing is chosen: the inverse FFT returns every column to slow time, and each target "
        r"is a focused point at its zero-Doppler time (at its beam-centre crossing after the "
        r"Squint correction)."
    ),
    "azimuth_correlation": BlockStory(
        (
            r"Choose the window (by default Signal's), the reference range and the replica. "
            r"After RCMC and the Azimuth IFFT every range column is correlated with the azimuth "
            r"chirp of its $R_0$ over the exposure $T_a$: the parabolic replica reproduces the "
            r"Azimuth matched filter, the hyperbolic one is the exact range history and removes "
            r"its azimuth shift. Squint-corrected data are refused."
        ),
        ("azimuth_filter_fm_rate", "same_as_signal", "known_doppler"),
    ),
    "backprojection": BlockStory(
        (
            r"Choose the grid, the window (by default Signal's), the region and the patch size. "
            r"Every pixel sums the pulses of its exposure $T_a$, each read at the exact range "
            r"$R_n$ with the 8-tap Kaiser sinc and its carrier phase removed: no FFT, no RCMC "
            r"and no parabolic approximation. On the ground grid the pixels lie on the "
            r"ground-range and cross-range axes of the sub-aperture centre, the pulses are those "
            r"of the sub-aperture, and the image is referred to its mean wavenumber. Target "
            r"patches take seconds; the full image always runs as a background job. "
            r"Squint-corrected data are refused."
        ),
        ("same_as_signal", "known_doppler"),
    ),
    "point_target_analysis_2d": BlockStory(
        (
            r"Choose the chip size, the interpolation factor and the main-lobe width of the 2D "
            r"measurement. Each target is found near its expected position, moved to baseband, "
            r"interpolated and measured: IRW, PSLR and ISLR per axis, the 2D ISLR, the "
            r"geometric error and, with receiver noise, the measured image SNR against the "
            r"expected one."
        ),
        ("peak_search", "main_lobe_region", "noise_floor_estimate", "expected_image_snr"),
    ),
}


def processing_block_order() -> list[str]:
    """Return the blocks of every registered pipeline as one sequence, then the analysis blocks.

    Pipelines are merged in ``list_pipelines`` order: a block not yet in the sequence goes right
    after the block that precedes it in its pipeline. The analysis (sink) blocks follow in
    ``list_blocks`` order. Call ``load_catalog`` first.

    Returns
    -------
    list of str
        Block names, each once.
    """
    merged: list[str] = []
    for pipeline in list_pipelines():
        position = -1
        for name in pipeline.blocks:
            if name in merged:
                position = merged.index(name)
            else:
                position += 1
                merged.insert(position, name)
    merged.extend(b.name for b in list_blocks() if b.sink and b.name not in merged)
    return merged


def processing_chapters(nodes: Sequence[Node]) -> tuple[Chapter, ...]:
    """Build one chapter per processing block, in ``processing_block_order``.

    A chapter has the block's id and title, the decide text and notes of its ``BLOCK_STORIES``
    entry, and the nodes its stage owns, in lane then order: the nodes of the stage's
    primitives (for a primitive with a node per block, the node of this stage only), and the
    step and input nodes declared with this stage.

    Parameters
    ----------
    nodes : sequence of Node
        Every node of the model.

    Returns
    -------
    tuple of Chapter
        The processing chapters.

    Raises
    ------
    ValueError
        If a block has no ``BLOCK_STORIES`` entry, or an entry names a block that is in no
        pipeline and is no analysis block.
    """
    order = processing_block_order()
    stale = sorted(set(BLOCK_STORIES) - set(order))
    if stale:
        raise ValueError(f"BLOCK_STORIES names blocks in no pipeline: {stale}.")
    lane_rank = {lane.id: i for i, lane in enumerate(LANES)}
    chapters = []
    for name in order:
        story = BLOCK_STORIES.get(name)
        if story is None:
            raise ValueError(
                f"Block {name!r} has no chapter: add it to BLOCK_STORIES in "
                "api/src/sar_sim/model/chapters.py."
            )
        meta = get_block(name)
        used = set(get_stage(meta.stage).primitives)
        members = [
            n
            for n in nodes
            if (n.kind == "primitive" and n.primitive in used and n.stage in ("", meta.stage))
            or (n.kind != "primitive" and n.stage == meta.stage)
        ]
        members.sort(key=lambda n: (lane_rank[n.lane], n.order))
        chapters.append(
            Chapter(name, meta.title, story.decide, tuple(n.id for n in members), story.notes)
        )
    return tuple(chapters)
