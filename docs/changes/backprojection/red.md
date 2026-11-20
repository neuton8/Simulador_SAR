## T1: Primitive tests and stubs (red)  2026-11-20
$ cd api && uv run pytest tests/primitives/processing/test_backprojection.py -q
FAILED tests/primitives/processing/test_backprojection.py::TestSincInterpolateAt::test_integer_positions_return_the_samples (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestSincInterpolateAt::test_tone_at_fractional_positions (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestSincInterpolateAt::test_outside_the_line_is_zero (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestSincInterpolateAt::test_matches_sinc_interpolation_with_a_constant_shift (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestBackprojectionSum::test_pulses_in_phase_add (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestBackprojectionSum::test_pulses_in_antiphase_cancel (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestBackprojectionSum::test_zero_weights_drop_the_pulses (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestBackprojectionSum::test_gain_scales_the_sum (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_lines_not_2d (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_lines_empty (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_positions_not_2d (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_positions_rows (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_positions_not_finite (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_taps_odd (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_taps_below_2 (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_interpolate_beta_negative (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_ranges_shape (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_weights_shape (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_samples_not_2d (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_empty (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_ranges_not_finite (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_weights_not_finite (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_wavelength_not_positive_finite[0.0] (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_wavelength_not_positive_finite[-0.03] (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_wavelength_not_positive_finite[nan] (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_wavelength_not_positive_finite[inf] (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_gain_not_positive_finite[0.0] (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_gain_not_positive_finite[-1.0] (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_gain_not_positive_finite[nan] (NotImplementedError)
FAILED tests/primitives/processing/test_backprojection.py::TestValidation::test_sum_gain_not_positive_finite[inf] (NotImplementedError)
30 failed, 2 passed in 0.38s (NotImplementedError)
sha256: 14335537ce4cda3417e00010b0ed10c9e794db6d1b0797ea474b6734af059639  api/tests/primitives/processing/test_backprojection.py

changed: api/tests/primitives/processing/test_backprojection.py: S6.2 tolerance 1e-2 -> 1.5e-2 (kernel truncation error 0.01006, user ok)
## T3: Stage, pipeline, router and worker tests (red)  2026-11-20
$ cd api && uv run pytest tests/stages/test_backprojection.py tests/pipelines/test_backprojection.py tests/routers/test_processing.py tests/background/test_worker.py -q -rfE
(TestFocus ERRORs and TestRegion/TestSquint/TestValidation/test_no_fft FAILs: NotImplementedError from the stub; router tests: assert 422 == 200; worker: ValidationError unknown tag 'backprojection'; test_catalog: list lacks 'backprojection'. TestSchemaMatchesRegistry fails are pre-existing tests, fixed by T4.)
FAILED tests/stages/test_backprojection.py::TestRegion::test_full_equals_targets_inside_each_patch
FAILED tests/stages/test_backprojection.py::TestRegion::test_targets_image_is_zero_outside_the_patches
FAILED tests/stages/test_backprojection.py::TestRegion::test_patch_size_sets_the_computed_rectangle
FAILED tests/stages/test_backprojection.py::TestRegion::test_axes_are_those_of_the_input[targets]
FAILED tests/stages/test_backprojection.py::TestRegion::test_axes_are_those_of_the_input[full]
FAILED tests/stages/test_backprojection.py::TestSquint::test_a_squinted_scene_focuses_where_the_target_is
FAILED tests/stages/test_backprojection.py::TestValidation::test_range_must_be_time
FAILED tests/stages/test_backprojection.py::TestValidation::test_azimuth_must_be_time
FAILED tests/stages/test_backprojection.py::TestValidation::test_squint_corrected_data_are_refused
FAILED tests/stages/test_backprojection.py::TestValidation::test_unknown_region
FAILED tests/stages/test_backprojection.py::TestValidation::test_patch_size_below_16
FAILED tests/stages/test_backprojection.py::TestValidation::test_odd_interpolation_taps
FAILED tests/pipelines/test_backprojection.py::test_catalog - AssertionError:...
FAILED tests/pipelines/test_backprojection.py::test_no_fft - NotImplementedError
FAILED tests/routers/test_processing.py::test_backprojection_refuses_squint_corrected_data
FAILED tests/routers/test_processing.py::test_full_backprojection_runs_in_background
FAILED tests/routers/test_processing.py::test_targets_backprojection_runs_live
FAILED tests/routers/test_processing.py::TestSchemaMatchesRegistry::test_block_names
FAILED tests/routers/test_processing.py::TestSchemaMatchesRegistry::test_fields_match_function_parameters
FAILED tests/background/test_worker.py::TestBackprojection::test_backprojection_whole_input
ERROR tests/stages/test_backprojection.py::TestFocus::test_azimuth_position_error
ERROR tests/stages/test_backprojection.py::TestFocus::test_range_position_error
ERROR tests/stages/test_backprojection.py::TestFocus::test_range_resolution
ERROR tests/stages/test_backprojection.py::TestFocus::test_range_pslr - NotIm...
ERROR tests/stages/test_backprojection.py::TestFocus::test_azimuth_resolution_matches_the_hyperbolic_correlation
ERROR tests/stages/test_backprojection.py::TestFocus::test_azimuth_pslr_matches_the_hyperbolic_correlation
ERROR tests/stages/test_backprojection.py::TestFocus::test_azimuth_snr_loss_of_the_rectangular_window
20 failed, 81 passed, 7 errors in 63.50s (0:01:03)
sha256: fde53a4bb980b47d96085ebe5612eaac6ed4f30a8638c56931af8e00b88f1090  api/tests/stages/test_backprojection.py
sha256: 03a169393c1054a9251c70e40d7a64b433f0292bb062f4a0d94e3318431bc5a1  api/tests/pipelines/test_backprojection.py
sha256: ef176d92cd60d2be7944a9363e2eb0e492e3f63979722d28ca066da32be74436  api/tests/routers/test_processing.py
sha256: 6502332c46ff25318f6b04a9eedbe7fc8c419fcdd1a141565e419d5158adec18  api/tests/background/test_worker.py

changed: api/tests/stages/test_backprojection.py: tiny scene on BROADSIDE (1 deg squint put the zero-Doppler row outside the short-aperture grid); user ok
changed: api/tests/background/test_worker.py: TINY_SCENARIO squint 0.0, same reason; user ok
changed: api/tests/pipelines/test_backprojection.py: S3.1 target cell read from the image axes (BP output azimuth axis is shifted to zero-Doppler time under squint); user ok (decision: shift output grid)
changed: api/tests/routers/test_processing.py: TestSchemaMatchesRegistry excludes the internal `progress` parameter; user ok
