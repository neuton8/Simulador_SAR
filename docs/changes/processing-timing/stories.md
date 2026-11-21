# Stories: in-app timing of processing nodes

"Fake clock" = `time.perf_counter` patched (monkeypatch on the module that calls it) with a
function that returns 0.0, 0.5, 1.0, ... on successive calls, so every timed call lasts exactly
0.5 s. "Default graph" = the default scene posted with Raw data -> Range compression -> Azimuth
FFT -> RCMC -> Azimuth IFFT (rda chain), live mode.

### S1: A live run reports the block computation time of every node
Given an empty cache and the fake clock, when the default graph is posted to `/processing/run`,
then every `done` node reports `cached = false`, `compute_seconds = 0.5` and `measured_in = "live"`.
Validation: automated `api/tests/routers/test_processing_timing.py::test_live_run_times_each_node`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 seconds | fake clock, empty cache | `compute_seconds == 0.5` on every done node | analytic (one timed call per node, 0.5 s step) | exact |
| S1.2 flags | same | `cached is False`, `measured_in == "live"` | property | exact |
| S1.3 real clock | real clock, empty cache | `compute_seconds > 0` on every done node | property | exact |
| S1.4 render excluded | fake clock; `render_node_view` patched to also call `perf_counter` once | still 0.5 on every node | property (only the block call is timed) | exact |

### S2: A repeated live run reports cached nodes with their stored time
Given S1's run, when the same request is posted again, then every node reports `cached = true`
and the `compute_seconds` of S1; the cache hit counters are unchanged from today's.
Validation: automated `api/tests/routers/test_processing_timing.py::test_repeat_run_is_cached`;
existing `tests/routers/test_processing.py::TestCache` and `test_repeat_request_recomputes_nothing` still pass.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 repeat | same request | `cached is True`, `compute_seconds == 0.5` every node | property | exact |
| S2.2 evicted parent | `MATRIX_CACHE.clear()` only, then a request that adds one new child under Azimuth IFFT | the IFFT chain is recomputed inside the child's evaluation: those nodes report `cached = false`, 0.5 s each; the new child 0.5 s (not the sum) | property (time charged per node) | exact |
| S2.3 unknown time | view cache entry present, timing entry removed | `cached is True`, `compute_seconds is None` | property | exact |

### S3: `fresh=true` recomputes every node except Raw data
Given S1's run, when the same request is posted to `/processing/run?fresh=true`, then Raw data
reports `cached = true` and every other done node `cached = false`, and the request JSON key
(`request_key`) is the same as without the flag.
Validation: automated `api/tests/routers/test_processing_timing.py::test_fresh_run`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 raw | fresh=true | raw `cached is True` | user (decision 7) | exact |
| S3.2 others | fresh=true | every other done node `cached is False`, `compute_seconds == 0.5` (fake clock) | user (decision 7) | exact |
| S3.3 key | fresh=true vs no flag | same `request_key` | property | exact |
| S3.4 next run | plain request after the fresh one | every node `cached is True` | property | exact |

### S4: The worker times each node and stores the time
Given a background job on a small graph and the fake clock in the worker module, when it runs,
then `JobOut.timings[node]` holds `compute_seconds`, `cached` and `measured_in = "job"` for every
done node, `timing.json` is stored in each node folder, and a later background `/run` reports
those nodes `cached = true` with the stored seconds.
Validation: automated `api/tests/background/test_worker.py::test_job_times_each_node` and
`api/tests/routers/test_processing_background.py::test_stored_results_carry_timing`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 seconds | fake clock around the compute only | `compute_seconds == 0.5` every computed node | analytic | exact |
| S4.2 flags | same | `cached is False`, `measured_in == "job"` | property | exact |
| S4.3 store skip | second job, same graph | `timings[node].cached is True`, seconds from `timing.json` | property | exact |
| S4.4 status map | any job | `status.nodes` stays `dict[str, str]` (existing dict-equality tests pass) | property | exact |
| S4.5 stored run | background `/run` after the job | nodes `cached is True`, `compute_seconds == 0.5`, `measured_in == "job"` | property | exact |
| S4.6 old store | node folder without `timing.json` | `cached is True`, `compute_seconds is None` | property | exact |

### S5: A fresh job deletes the stored nodes except Raw data
Given a finished job, when `POST /processing/jobs?fresh=true` starts the same graph, then the
worker deletes every stored node key of the graph except the source before running, and every
non-source node reports `cached = false`; Raw data reports `cached = true`.
Validation: automated `api/tests/background/test_worker.py::test_fresh_job_recomputes`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 raw kept | fresh job | raw `cached is True`, its folder still present | user (decision 8) | exact |
| S5.2 others | fresh job | every other node `cached is False` | user (decision 8) | exact |
| S5.3 other graphs | a stored key not in the graph | still present | property | exact |

### S6: Back-projection reports the pixels it summed
Given the default scene (one centre target, broadside) range-compressed, when Back-projection
runs with `region = targets`, `patch_size = 128`, then `pixels_summed == 16384`; with
`region = full` on the tiny scene, `pixels_summed == rows * cols`.
Validation: automated `api/tests/stages/test_backprojection.py::TestPixelsSummed` (slow) and
`api/tests/routers/test_processing_timing.py::test_backprojection_pixels_in_result` (slow).

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 one patch | one unclipped target, patch 128 | 16384 (128 columns <= one 256-column group, 128 rows = two 64-row tiles) | analytic | exact |
| S6.2 full | tiny scene, region full | `rows * cols` of the input | analytic | exact |
| S6.3 overlap | two targets whose patches overlap diagonally, union in one column group | (row span of the union) × (column span of the union), spans from `target_cell` in the test | property (one group computes its bounding rows × its columns) | exact |
| S6.4 other blocks | any non-BP node | `pixels_summed is None` | property | exact |
| S6.5 in result | live run of the Back-projection group | node result `pixels_summed == 16384` | property | exact |

### S7: Timing helpers format and add up the times (web)
Validation: automated `web/src/lib/processing/timing.test.ts`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S7.1 ms | `formatSeconds(0.34)`, `formatSeconds(0.0124)` | `"340 ms"`, `"12.4 ms"` | user (format "2.31 s") | exact |
| S7.2 s | `formatSeconds(2.314)`, `formatSeconds(59.99)` | `"2.31 s"`, `"59.99 s"` | user | exact |
| S7.3 min / h | `formatSeconds(2280)`, `formatSeconds(7560)` | `"38.0 min"`, `"2.1 h"` | analytic | exact |
| S7.4 per pixel | `formatPerPixel(3.54, 65536)` | `"54.0 µs/px"` | analytic (3.54/65536 = 54.0e-6) | exact |
| S7.5 estimate | `fullImageSeconds(3.54, 65536, 1000, 700)` | `37.8113...` (3.54 × 700000 / 65536) | analytic | 1e-9 relative |
| S7.6 branch ends | raw -> a -> b -> pta; a -> c | ends `["b", "c"]` (b's only child is a sink) | user (decision 4) | exact |
| S7.7 path total | chain a 1.0 s (cached), b 2.5 s; end b | total 3.5, cached count 1, mixed false | user (decision 4) | exact |
| S7.8 unknown time | a cached with `compute_seconds = null` | total of the known ones, `unknown = 1` | property | exact |
| S7.9 mixed | a live, b job | `mixed = true` | user (decision 9) | exact |
| S7.10 raw excluded | raw 9 s, a 1 s; end a | total 1.0 | user (decision 4) | exact |
| S7.11 pixel count | `formatPixels(65536)` | `"65,536 px"` | analytic | exact |

### S8: The times appear in the app
Given the app with RDA and Back-projection fanned out from Raw data, when the graph runs, then
each card shows "2.31 s" or "cached · 2.31 s", the Azimuth IFFT and Back-projection cards show
"total 9.84 s" (with "· includes N cached" / "· mixed live/job" when it applies), the BP card shows
`65,536 px · 54.0 µs/px · full ≈ 38.0 min`, the details panel shows "Measured in" and the BP
rows, and "Re-run without cache" turns every card except Raw data to fresh times.
Validation: manual: open Processing, add the Back-projection group next to the RDA, read the
cards and details panel, press "Re-run without cache"; switch to a background-size scene and press
it again (job starts, Raw data stays cached).
