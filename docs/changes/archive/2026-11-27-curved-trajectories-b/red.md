# Red record: curved-trajectories-b

## T1: Ground primitives tests and stubs (red)  2026-11-26
$ cd api && uv run pytest tests/primitives/processing/test_ground_backprojection.py tests/primitives/quality/test_ground_response.py -q
FAILED test_subaperture_mask, test_cut_directions, test_ground_image_grid, test_mean_wavenumber, test_wavenumber_reference (NotImplementedError)
FAILED test_ground_range_resolution, test_arc_cross_range_resolution, test_expected_cut_full_circle, test_expected_cut_ten_degrees (NotImplementedError)
9 failed
sha256: d8968366dacad221a5df8bd0c9f7e39f4ff7f62f2681f6fc000bce3ba0117e98  api/tests/primitives/processing/test_ground_backprojection.py
sha256: 0396caa6caf5e37f62fecae056e4e53cf58b0f7911f28afdcbf62f6b81d9ccf8  api/tests/primitives/quality/test_ground_response.py
changed: api/tests/primitives/quality/test_ground_response.py: rho_cr(2pi) 0.00938291 -> 0.00938296 m (arithmetic slip; user's ok 2026-11-26); import renamed ground_range_resolution -> arc_ground_range_resolution (registered name must equal the function name, tests/core/test_evaluate.py)
changed: api/tests/primitives/processing/test_ground_backprojection.py: S2.6 full-circle atol 1e-3 -> 1e-2 rad/m (50 266 pulses overshoot one turn by half a pulse; user's ok 2026-11-26)

## T3: Ground domain, data record and node fields: tests and types (red)  2026-11-26
$ cd api && uv run pytest tests/core/test_ground_domain.py tests/schemas/test_backprojection_compat.py tests/background/test_store.py -q
FAILED test_pta_accepts_ground, test_backprojection_produces_ground, test_graph_order_flags_block_after_ground, test_ground_backprojection_has_no_warning, test_ground_axis_out (AssertionError)
FAILED test_default_dump_unchanged, test_non_default_fields_dumped (AssertionError)
FAILED TestWriter::test_ground_grid_round_trip (AssertionError)
8 failed (test_old_axes_json_reads_null_ground_grid passes by design: back-compatibility guard)
sha256: 45bc42e8639c2a478964f2f42b1944ec19aaf0d3847775cab982ef3244a2c361  api/tests/core/test_ground_domain.py
sha256: b22be5c42e968753adf5feadbf3c93d9e8d1e4bc6dc4004cbe224b705017d0e5  api/tests/schemas/test_backprojection_compat.py
sha256: 1d417a7c1f5564b56a5f4d494a01cf39f33a7a15edd2847314327c9b6201f800  api/tests/background/test_store.py

## T5: Ground Back-projection, analysis and router tests, block flags and stubs (red)  2026-11-26
$ cd api && uv run pytest tests/stages/test_backprojection_ground.py tests/routers/test_processing_ground.py tests/core/test_ground_domain.py tests/stages/test_backprojection.py -q
FAILED test_straight_ground_matches_zero_doppler, test_full_circle_j0, test_ten_degree_subaperture, test_layover_toward_platform, test_helix_subaperture, test_straight_ignores_subaperture, test_full_region_extent, test_full_region_over_cap (NotImplementedError)
FAILED test_focus_height_near_platform_is_422, test_subaperture_validation, test_background_reasons (NotImplementedError)
FAILED test_downstream_domain_error (assert 422 == 200)
12 failed, 34 passed
sha256: 7f4c536cb600d31a003a7058ffa1f1ee4e91abfddb3a1d0a74fb0e92c13a4f74  api/tests/stages/test_backprojection_ground.py
changed: api/tests/stages/test_backprojection_ground.py: S1 analysis call uses chip_size=64 (0.125 m pixels; the 32-pixel chip cut the first range sidelobe); expected values unchanged (user's ok 2026-11-26)
sha256: a2d2804845bef7c557e1e125de0863ff1d0c4707afa899533b59c60d21345bd8  api/tests/routers/test_processing_ground.py
changed: api/tests/routers/test_processing_ground.py: S7.1 now expects 422 with the domain-mismatch text (user's ok 2026-11-26); test_downstream_domain_error passes as a regression guard

## T9: Web: regenerate the types, tests and stubs (red)  2026-11-26
$ cd web && pnpm test
FAIL axes.test.ts: axisScale ground range/azimuth (assertion), groundAxisLabel, groundHeader x2 (not implemented)
FAIL blocks.test.ts: visibleBackprojectionFields x3 (not implemented)
FAIL domains.test.ts: applyProduces produces_when, domainMismatch acceptsGround (assertion)
Tests 10 failed | 330 passed
sha256: 80638c072a77fe020b9b2b8b712045580471b3e2060be1da79d90e69ec2f6fe0  web/src/components/processing/axes.test.ts
sha256: 7bcf268a5d50b5b6fefed7b312ccab8aacddac871b08b3c9469666325e2b5a7b  web/src/lib/processing/blocks.test.ts
changed: web/src/lib/processing/blocks.test.ts: T10 updated the pre-existing case "gives back-projection its defaults" (new default params); the T9 cases (describe visibleBackprojectionFields) are unchanged
sha256: adb39161504399311200434220f00e1f3ad35fe2643314ab6bcaaf003c0ea0a8  web/src/lib/processing/domains.test.ts
