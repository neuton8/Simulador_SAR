from sar_sim.model.graph import build_model, unplaced_primitives, unused_primitives

# Plan 4 places these and shrinks the set to empty.
NOT_YET_PLACED: frozenset[str] = frozenset(
    {
        "along_track_position",
        "azimuth_demodulation",
        "azimuth_matched_filter",
        "azimuth_matched_filtering",
        "doppler_beam_angle",
        "fourier_transform_axis",
        "frequency_center_bin",
        "integrated_sidelobe_ratio_2d",
        "interpolated_chip_2d",
        "inverse_fourier_transform_axis",
        "matched_filter_snr_loss",
        "measured_image_snr",
        "migration_samples",
        "noise_floor",
        "padded_length",
        "peak_position_2d",
        "peak_profile",
        "range_cell_migration",
        "range_matched_filtering",
        "range_walk_correction",
        "sample_index",
        "shifted_frequency_axis",
        "sinc_interpolation",
        "slant_range_of_delay",
        "squint_corrected_azimuth_matched_filter",
        "squint_corrected_closest_range",
        "squint_corrected_position",
        "squint_corrected_range_migration",
        "two_way_delay",
    }
)


def test_every_used_primitive_is_placed_or_pending():
    assert set(unplaced_primitives(build_model())) == NOT_YET_PLACED, (
        "A primitive used by a stage must be a node of the equation model: place it in "
        "api/src/sar_sim/model/nodes.py (see the primitive-function skill), and remove it "
        "from NOT_YET_PLACED once placed."
    )


def test_unused_primitives():
    assert unused_primitives() == ["inverse_fourier_transform", "separable_islr_2d"]
