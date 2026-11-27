import dataclasses
import inspect
import typing
from collections.abc import Callable
from typing import Any

from sar_sim.core.catalog import MODULES, load_catalog
from sar_sim.core.quantity import params_of
from sar_sim.core.registry import get_primitive, list_primitives, list_stages

EXPECTED_PRIMITIVES = {
    # signal
    "time_axis",
    "frequency_axis",
    "bandwidth",
    "time_bandwidth_product",
    "oversampling_ratio",
    "chirp_num_samples",
    "fft_length",
    "resolution_3db",
    "chirp",
    "chirp_phase",
    "instantaneous_frequency",
    "rectangular_window",
    "kaiser_window",
    "hamming_window",
    "hann_window",
    "taylor_window",
    "fourier_transform",
    "inverse_fourier_transform",
    "posp_spectrum",
    # geometry
    "wavelength",
    "platform_position",
    "nadir_point",
    "closest_approach_range",
    "ground_range",
    "beam_center_range",
    "beam_center_crossing_time",
    "range_equation",
    "beamwidth",
    "equivalent_length",
    "beam_edge_angles",
    "footprint_boundary",
    "real_aperture_resolution",
    "swath_width",
    "receive_window",
    "window_slant_extent",
    "echo_duration",
    "samples_in_window",
    "swath_samples",
    "pulses_in_flight",
    "slant_range_resolution",
    "ground_range_resolution",
    "doppler_centroid",
    "doppler_bandwidth",
    "azimuth_oversampling",
    "exposure_time",
    "azimuth_fm_rate",
    "synthetic_aperture_length",
    "synthetic_aperture_endpoints",
    "azimuth_resolution",
    "azimuth_samples",
    "target_position",
    "target_closest_range",
    "zero_doppler_time",
    "relative_slow_time",
    "slant_range_of_delay",
    "two_way_delay",
    "along_track_position",
    # echo
    "beam_angles",
    "sinc_beam_pattern",
    "two_way_pattern",
    "sinc_support_angle",
    "main_lobe_interval",
    "ground_grid",
    "pulse_window",
    "flight_pulse_window",
    "range_gate",
    "sample_times",
    "pulse_support",
    "point_target_echo",
    "received_power",
    "two_way_atmospheric_loss",
    "system_noise_temperature",
    "thermal_noise_power",
    "pulse_snr",
    "image_snr",
    "complex_gaussian_noise",
    "ideal_receiver_filter",
    "sample_index",
    "element_positions",
    "chebyshev_weights",
    "array_factor",
    "element_factor",
    "array_pattern",
    "array_beam_pattern",
    "array_main_lobe",
    "pattern_sidelobe_ratios",
    "taper_efficiency",
    "aperture_directivity",
    "grating_lobe_angles",
    "sinc_pattern",
    # processing
    "replica_matched_filter",
    "analytic_matched_filter",
    "pulse_compression",
    "range_matched_filtering",
    "quadratic_phase_error",
    "quadratic_phase_error_filter",
    "padded_length",
    "frequency_center_bin",
    "shifted_frequency_axis",
    "fourier_transform_axis",
    "inverse_fourier_transform_axis",
    "range_cell_migration",
    "migration_samples",
    "sinc_interpolation",
    "azimuth_matched_filter",
    "azimuth_matched_filtering",
    "replica_lags",
    "replica_correlation",
    "parabolic_azimuth_replica",
    "hyperbolic_azimuth_replica",
    # quality
    "peak_index",
    "azimuth_demodulation",
    "interpolated_chip",
    "interpolated_chip_2d",
    "peak_position",
    "peak_position_2d",
    "peak_magnitude",
    "peak_phase",
    "peak_profile",
    "impulse_response_width",
    "peak_sidelobe_ratio",
    "integrated_sidelobe_ratio",
    "irw_broadening",
    "relative_irw_broadening",
    "samples_per_resolution",
    "integrated_sidelobe_ratio_2d",
    "separable_islr_2d",
    "presum_window",
    "presum_filter",
    "presum_lines",
    "range_walk_correction",
    "squint_corrected_closest_range",
    "squint_corrected_position",
    "squint_corrected_range_migration",
    "squint_corrected_azimuth_matched_filter",
    "doppler_beam_angle",
    "matched_filter_snr_loss",
    "noise_floor",
    "measured_image_snr",
    "sinc_interpolate_at",
    "backprojection_sum",
    "pulse_centre_near_range",
    "near_range_sample_index",
    "squint_from_doppler_centroid",
    "look_angle_from_range",
    "track_angle",
    "track_altitude",
    "helix_climb_rate",
    "platform_track",
    "arc_pulse_count",
    "range_from_track",
    "boresight",
    "depression_angle",
    "centre_range",
    "steered_beam_angles",
    "track_doppler",
    "placement_radius",
    "disc_doppler_bandwidth",
    # ground back-projection
    "subaperture_mask",
    "cut_directions",
    "ground_image_grid",
    "mean_wavenumber",
    "wavenumber_reference",
    "arc_ground_range_resolution",
    "arc_cross_range_resolution",
    "expected_cut",
}


def test_modules_listed():
    assert len(MODULES) == 52


def test_primitive_names():
    load_catalog()
    assert {m.name for m in list_primitives()} == EXPECTED_PRIMITIVES
    assert len(EXPECTED_PRIMITIVES) == 166


def test_stage_names():
    load_catalog()
    assert {m.name for m in list_stages()} == {
        "signal_design",
        "point_target_analysis",
        "phase_error_analysis",
        "scene_geometry",
        "antenna_pattern",
        "antenna_design",
        "link_budget",
        "raw_data",
        "raw_data_grid",
        "raw_data_source",
        "real_data_source",
        "range_fft",
        "range_ifft",
        "azimuth_fft",
        "azimuth_ifft",
        "range_compression",
        "range_correlation",
        "squint_correction",
        "rcmc",
        "azimuth_compression",
        "azimuth_correlation",
        "backprojection",
        "point_target_analysis_2d",
    }


def _dataclasses_in(hint: Any) -> set[type]:
    """Parameter-object dataclasses of ``core/scenario.py`` named in an annotation."""
    found: set[type] = set()
    if dataclasses.is_dataclass(hint) and hint.__module__ == "sar_sim.core.scenario":
        found.add(hint)
    for arg in typing.get_args(hint):
        found |= _dataclasses_in(arg)
    return found


def _received_names(fn: Callable[..., Any]) -> set[str]:
    """Argument names of ``fn`` plus the Params of the parameter objects its arguments take."""
    hints = typing.get_type_hints(fn)
    hints.pop("return", None)
    names = set(inspect.signature(fn).parameters)
    for hint in hints.values():
        for cls in _dataclasses_in(hint):
            names |= {p.name for p in params_of(cls)}
    return names


def test_param_names_are_function_arguments():
    load_catalog()
    for meta in [*list_primitives(), *list_stages()]:
        received = _received_names(meta.function)
        for param in meta.params:
            assert param.name in received, f"{meta.name}: {param.name}"


def test_symbols_cover_param_symbols():
    load_catalog()
    for meta in list_primitives():
        for param in meta.params:
            if param.symbol:
                assert param.symbol in meta.symbols, f"{meta.name}: {param.symbol}"


def test_stage_primitives_resolve():
    load_catalog()
    for stage_meta in list_stages():
        for name in stage_meta.primitives:
            get_primitive(name)


CITED_PRIMITIVES = {
    "receive_window",
    "window_slant_extent",
    "slant_range_resolution",
    "ground_range_resolution",
    "beam_center_range",
    "beam_center_crossing_time",
    "range_equation",
    "relative_slow_time",
    "beamwidth",
    "real_aperture_resolution",
    "doppler_centroid",
    "doppler_bandwidth",
    "azimuth_oversampling",
    "exposure_time",
    "azimuth_fm_rate",
    "synthetic_aperture_length",
    "azimuth_resolution",
    "beam_angles",
    "sinc_beam_pattern",
    "two_way_pattern",
    "point_target_echo",
    "range_cell_migration",
    "backprojection_sum",
    "track_angle",
    "track_altitude",
    "helix_climb_rate",
    "platform_track",
    "arc_pulse_count",
    "range_from_track",
    "boresight",
    "depression_angle",
    "centre_range",
    "steered_beam_angles",
    "track_doppler",
    "placement_radius",
    "disc_doppler_bandwidth",
    "subaperture_mask",
    "cut_directions",
    "ground_image_grid",
    "mean_wavenumber",
    "wavenumber_reference",
    "arc_ground_range_resolution",
    "arc_cross_range_resolution",
    "expected_cut",
}


def test_references_cited():
    load_catalog()
    assert {m.name for m in list_primitives() if m.reference} == CITED_PRIMITIVES
    assert len(CITED_PRIMITIVES) == 44
    assert get_primitive("range_equation").reference == "Handout eq. (5.8)"
