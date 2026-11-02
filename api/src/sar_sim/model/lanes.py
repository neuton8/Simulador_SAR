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
INPUT_GROUPS: tuple[str, ...] = ("Signal", "Antenna", "Scene", "Link budget", "Raw data block")

BRANCHES: tuple[Branch, ...] = (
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
)

IDEAL = BranchTag("antenna", "ideal")
ARRAY = BranchTag("antenna", "array")
NORMALIZED = BranchTag("radiometry", "normalized")
RADAR = BranchTag("radiometry", "radar_equation")
NOISE_OFF = BranchTag("noise", "off")
NOISE_ON = BranchTag("noise", "on")
PRESUM_ON = BranchTag("presum", "on")
MANUAL_FLIGHT = BranchTag("flight", "manual")
