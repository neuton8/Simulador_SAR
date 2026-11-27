"""Lanes, input groups and scenario branches of the equation model."""

from sar_sim.model.types import Branch, BranchOption, BranchTag, Lane

LANES: tuple[Lane, ...] = (
    Lane("inputs", "Inputs"),
    Lane("signal", "Signal"),
    Lane("antenna", "Antenna"),
    Lane("geometry", "Geometry"),
    Lane("radiometry", "Radiometry"),
    Lane("sampling", "Sampling"),
    Lane("echo", "Echo"),
    Lane("range_processing", "Range processing"),
    Lane("azimuth_processing", "Azimuth processing"),
    Lane("quality", "Quality"),
)

# Where the app sets an input parameter.
INPUT_GROUPS: tuple[str, ...] = (
    "Signal",
    "Antenna",
    "Scene",
    "Link budget",
    "Raw data block",
    "Processing blocks",
)

WINDOW_OPTIONS: tuple[BranchOption, ...] = (
    BranchOption("rectangular", "Rectangular"),
    BranchOption("kaiser", "Kaiser"),
    BranchOption("hamming", "Hamming"),
    BranchOption("hann", "Hann"),
    BranchOption("taylor", "Taylor"),
)
REFERENCE_OPTIONS: tuple[BranchOption, ...] = (
    BranchOption("per_bin", "Per range bin"),
    BranchOption("scene_centre", "Scene centre"),
)

BRANCHES: tuple[Branch, ...] = (
    Branch(
        "trajectory",
        "Trajectory",
        "raw_data_source",
        "trajectory_kind",
        (
            BranchOption("straight", "Straight"),
            BranchOption("circular", "Circular"),
            BranchOption("helical", "Helical"),
        ),
    ),
    Branch(
        "antenna",
        "Antenna model",
        "raw_data_source",
        "beam_pattern",
        (BranchOption("ideal", "Ideal aperture (sinc)"), BranchOption("array", "Phased array")),
    ),
    Branch(
        "radiometry",
        "Amplitude model",
        "raw_data_source",
        "radiometry",
        (
            BranchOption("normalized", "Normalized"),
            BranchOption("radar_equation", "Radar equation"),
        ),
    ),
    Branch(
        "noise",
        "Receiver noise",
        "raw_data_source",
        "noise",
        (BranchOption("off", "Off"), BranchOption("on", "On")),
    ),
    Branch(
        "presum",
        "Azimuth presum",
        "raw_data_source",
        "presum",
        (BranchOption("off", "k = 1"), BranchOption("on", "k > 1")),
    ),
    Branch(
        "flight",
        "Flight",
        "raw_data_source",
        "flight_start",
        (BranchOption("auto", "Auto"), BranchOption("manual", "Manual")),
    ),
    Branch("window", "Window", "point_target_analysis", "window", WINDOW_OPTIONS),
    Branch(
        "filter_design",
        "Matched filter",
        "point_target_analysis",
        "filter_design",
        (BranchOption("replica", "Replica"), BranchOption("analytic", "Analytic")),
    ),
    Branch("azimuth_window", "Azimuth window", "azimuth_compression", "window", WINDOW_OPTIONS),
    Branch(
        "squint",
        "Squint correction",
        "squint_correction",
        "",
        (BranchOption("off", "Off (RDA)"), BranchOption("on", "On (Squinted RDA)")),
    ),
    Branch("rcmc_reference", "RCMC reference range", "rcmc", "reference_range", REFERENCE_OPTIONS),
    Branch(
        "azimuth_reference",
        "Azimuth reference range",
        "azimuth_compression",
        "reference_range",
        REFERENCE_OPTIONS,
    ),
    Branch(
        "backprojection_grid",
        "Back-projection grid",
        "backprojection",
        "grid",
        (BranchOption("zero_doppler", "Zero-Doppler"), BranchOption("ground", "Ground")),
    ),
)

TRAJECTORY_HELICAL = BranchTag("trajectory", "helical")
IDEAL = BranchTag("antenna", "ideal")
ARRAY = BranchTag("antenna", "array")
NORMALIZED = BranchTag("radiometry", "normalized")
RADAR = BranchTag("radiometry", "radar_equation")
NOISE_OFF = BranchTag("noise", "off")
NOISE_ON = BranchTag("noise", "on")
PRESUM_OFF = BranchTag("presum", "off")
PRESUM_ON = BranchTag("presum", "on")
MANUAL_FLIGHT = BranchTag("flight", "manual")
RECTANGULAR_WINDOW = BranchTag("window", "rectangular")
KAISER_WINDOW = BranchTag("window", "kaiser")
HAMMING_WINDOW = BranchTag("window", "hamming")
HANN_WINDOW = BranchTag("window", "hann")
TAYLOR_WINDOW = BranchTag("window", "taylor")
REPLICA = BranchTag("filter_design", "replica")
ANALYTIC = BranchTag("filter_design", "analytic")
AZ_RECTANGULAR_WINDOW = BranchTag("azimuth_window", "rectangular")
AZ_KAISER_WINDOW = BranchTag("azimuth_window", "kaiser")
AZ_HAMMING_WINDOW = BranchTag("azimuth_window", "hamming")
AZ_HANN_WINDOW = BranchTag("azimuth_window", "hann")
AZ_TAYLOR_WINDOW = BranchTag("azimuth_window", "taylor")
SQUINT_OFF = BranchTag("squint", "off")
SQUINT_ON = BranchTag("squint", "on")
RCMC_PER_BIN = BranchTag("rcmc_reference", "per_bin")
RCMC_SCENE_CENTRE = BranchTag("rcmc_reference", "scene_centre")
AZ_PER_BIN = BranchTag("azimuth_reference", "per_bin")
AZ_SCENE_CENTRE = BranchTag("azimuth_reference", "scene_centre")
GRID_GROUND = BranchTag("backprojection_grid", "ground")
