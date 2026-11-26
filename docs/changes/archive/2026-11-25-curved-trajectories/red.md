# Red record: curved-trajectories

## T1: Trajectory primitives tests and stubs  2026-11-25
$ cd api && uv run pytest tests/primitives/geometry/test_trajectory.py tests/primitives/echo/test_steered_beam.py -q
12 failed with NotImplementedError (every test of test_trajectory.py, test_centre_target_on_boresight)
test_straight_beam_angles_with_height: TypeError: beam_angles() got an unexpected keyword argument 'height'
13 failed
sha256: 1da93bbb668b6bee408944fb41cc71ea716429261a650863429b3891597797fb  api/tests/primitives/geometry/test_trajectory.py
changed: api/tests/primitives/geometry/test_trajectory.py: S2.3 expected 259.99982 -> 259.9998220 m (exact value; the story rounded it) and centre Doppler atol 1e-9 -> 1e-8 Hz (float noise 2.2e-9 Hz); user ok 2026-11-25
sha256: fd696c894e92c9a8ea3dde55127c8695c6b86be339d543bf13e88e146c4bb1a5  api/tests/primitives/echo/test_steered_beam.py

## T3: Scenario, serialisation and validation tests  2026-11-25
$ cd api && uv run pytest tests/schemas/test_trajectory_compat.py tests/core/test_scenario.py -q
TestTrajectory (4): NotImplementedError
test_straight_scenario_key_unchanged, test_null_and_straight_trajectory_dump_the_same: assert dump == literal (extra "height":0.0)
test_zero_height_is_not_dumped: AssertionError 'height' in dump; test_curved_trajectory_is_dumped: assert 'trajectory' in dump
8 failed, 31 passed
sha256: f924fca562c1088240d41efa2a4e1b3ef41bcabe44d78ed30385048bf9e9d54a  api/tests/schemas/test_trajectory_compat.py
sha256: 895a16a405ba310a49443329010b76fcf5f89fbed563ce871308fcb95b6536cd  api/tests/core/test_scenario.py

## T5: Raw data, router and link-budget tests on curved tracks  2026-11-25
$ cd api && uv run pytest tests/stages/test_raw_data_curved.py tests/routers/test_processing_curved.py "tests/stages/test_raw_data.py::test_raised_target_closest_range" "tests/stages/test_link_budget.py::test_curved_reference_range_and_gain" -q
FAILED tests/stages/test_raw_data_curved.py::test_circle_pulse_count - assert...
FAILED tests/stages/test_raw_data_curved.py::test_circle_centre_target_range_is_constant
FAILED tests/stages/test_raw_data_curved.py::test_off_centre_target_range_span
FAILED tests/stages/test_raw_data_curved.py::test_helix_pulse_count - assert ...
FAILED tests/stages/test_raw_data_curved.py::test_helix_centre_range - assert...
FAILED tests/stages/test_raw_data_curved.py::test_placement_radius_and_doppler_bandwidth
FAILED tests/stages/test_raw_data_curved.py::test_prf_below_doppler_bandwidth
FAILED tests/stages/test_raw_data_curved.py::test_presum_centred_on_zero_doppler
FAILED tests/routers/test_processing_curved.py::test_target_outside_placement_disc_is_422
FAILED tests/routers/test_processing_curved.py::test_target_near_the_platform_height_is_422
FAILED tests/routers/test_processing_curved.py::test_rda_blocks_warn_on_curved_track
FAILED tests/routers/test_processing_curved.py::test_pta_on_curved_track_reports
FAILED tests/routers/test_processing_curved.py::test_straight_track_has_no_warning
FAILED tests/stages/test_raw_data.py::test_raised_target_closest_range - asse...
FAILED tests/stages/test_link_budget.py::test_curved_reference_range_and_gain
test_presum_centred_on_zero_doppler: TypeError raw_data_source() got an unexpected keyword 'trajectory'; the others: AssertionError
S4.4 test_target_beyond_the_far_edge_is_422_on_the_straight_track passes: a regression guard on today's behaviour (story S4.4)
15 failed, 1 passed
sha256: 8374ce7c7e0ef5be92c5e2b60d289c642d199e9071cfbc3605e4476b29e18816  api/tests/scenes.py
sha256: cc370d68536fb4f00c79cd43bafcf975ed62fce3a892534fbd117c95d3e6a1ec  api/tests/stages/test_raw_data_curved.py
sha256: 15ea1d8ebb611ffec905a13afda9191e6a0d8076a950f0fef378c8a24c168e5a  api/tests/routers/test_processing_curved.py
sha256: a66f9ee9a24fdf5b073ec09e0f4ab5ae0bc6f376a63f84cfbbb87aeb7ae3a8e4  api/tests/stages/test_raw_data.py
sha256: 4e3292ebfaea99405f91cd2e016a4c877c744da9995d2341e0c91ed9339b9874  api/tests/stages/test_link_budget.py
