---
status: done
slug: processing-timing
created: 2026-11-20
lane: feature
mode: classic
extras: []
---

# Plan 2 of 3 (back-projection work): in-app timing of processing nodes

## Context

The professor asked to compare the FFT-based RDA with time-domain back-projection (BP, Plan 1,
commit 4afa0cc) in image quality **and** running time. The Processing canvas shows no time today,
so the user can only compare execution time by hand. This plan times only the block computation
of every node (live: the block function call in `core/graph.py` `evaluate`; worker: `run_chunked`
or the single block call, without corner turn, views or commit). The time is saved next to the
cache (live LRU, `timing.json` in the store), so cached nodes still report the time that produced
them. Each card shows the time and the last image node of each branch shows the path total from
the block after Raw data. BP also shows pixels summed, time per pixel and estimated full-image time.
A "Re-run without cache" button recomputes every node except Raw data. Plan 3 (benchmark script,
back-projection plan Decision 10) comes after, in its own session.

## User stories

"Fake clock" = `perf_counter` patched (monkeypatch on the module that calls it: `sar_sim.core.graph`
live, `sar_sim.background.worker` in the worker) with a function that returns 0.0, 0.5, 1.0, ... on
successive calls, so every timed call lasts exactly 0.5 s. "Default graph" = the default scene posted
with Raw data -> Range compression -> Azimuth FFT -> RCMC -> Azimuth IFFT (rda chain), live mode.
A node's timing fields live in `NodeResultOut.timing` (`NodeTimingOut`): `compute_seconds`, `cached`,
`measured_in`, `pixels_summed`.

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

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 1 | What `compute_seconds` measures | Block computation only. Live: the block function call in `evaluate`, recorded per node key (a parent recomputed inside a child's evaluation is charged to the parent) | compares algorithms, not rendering; matches Plan 3 | user |
| 2 | Worker scope | Wall time of `run_chunked` (rows/columns/source) or of the single block call (`whole`, `matrix`); corner turn, `_store_views` and commit excluded | chunks run in parallel; the corner turn is storage setup | user |
| 3 | Cached nodes | `cached = true` plus the stored time of the run that produced it (live: `NODE_TIMING` LRU; worker: `timing.json`); `compute_seconds = null` when unknown; card "cached · 2.31 s" / "cached" | path totals stay meaningful after small edits | user |
| 4 | Path total | On the last image node of each branch (no children, or only sink children); sums the chain from the first block after Raw data to that node; excludes Raw data and sinks; on a collapsed group, the group's total | compares the focusing algorithms | user |
| 5 | BP pixel count | Pixels actually summed (tile/group padding included, the `total` of `backprojection`); time per pixel = seconds/pixels; full estimate = per pixel × rows × cols; with `region = full` no estimate | the time was spent on those pixels | user |
| 6 | Where BP numbers show | One card line `65,536 px · 54.0 µs/px · full ≈ 38.0 min` plus three rows in the details table | at-a-glance comparison, exact values in details | user |
| 7 | Re-run without cache (live) | `POST /processing/run?fresh=true`: every connected node except Raw data recomputes (Raw data still from cache); the request body and its keys unchanged; sent once through the hook | raw time is out of the totals | user |
| 8 | Re-run without cache (background) | `POST /processing/jobs?fresh=true`: the worker deletes the graph's stored keys except the source, then runs; the button sits in the Processing header, disabled while a run or job is running | otherwise `store.has` skips every node | user |
| 9 | Live vs job times | Card shows only the time; details row "Measured in: live / background job"; path total notes "mixed live/job" | live FFTs use all cores, jobs one per chunk thread | user |
| 10 | Timing shape | One object `NodeTimingOut {compute_seconds: float \| None, cached: bool, measured_in: "live" \| "job" \| None, pixels_summed: int \| None}` on `NodeResultOut.timing` (None for error/blocked/pending) and in `JobOut.timings: dict[str, NodeTimingOut]`; `JobOut.nodes` unchanged | the job status tests pin `nodes` by dict equality | planner (fact: tests) |
| 11 | Card height | `BLOCK_H` and `GROUP_H` 152 -> 180 (two 10 px lines under the caption) | the thumbnail is a fixed 96 px | planner |

## Out of scope

- The benchmark script, because it is Plan 3.
- CPU time, and making live and job times comparable, because they are only labelled (decision 9).
- Timing `/processing/image` renders, because only block computation counts (decision 1).
- Clearing the small `functools.lru_cache`s and the FFT plan caches on fresh runs, because they are not part of the node caches; a fresh run is slightly warm.
- Run history or charts of times, because the request is a per-run display.
- Regenerating Raw data on fresh runs, because it is outside every total (decision 7).
- Numba, because it is a later plan.

## Risks and open questions

- State of the art not surveyed (Web research unchecked): assumes a single `perf_counter` wall-clock reading per block call is a fair comparison number; Plan 3 adds repeats and medians.
- Live timings of the first run after an API start include NumPy/SciPy warm-up (FFT plans, imports); the user re-runs to compare. Not fixed here.
- `MATRIX_CACHE.put` refuses a matrix larger than its budget, so such a node recomputes inside each child evaluation; the per-key timing then records its latest compute, which is correct but means a "cached" view can sit above a recomputed matrix. Accepted.
- Existing cache-counter tests (`test_processing.py::TestCache`, `test_repeat_request_recomputes_nothing`, `test_reuses_the_matrices_of_the_run`, `test_repeat_request_hits_the_view_cache`) pin exact hit/miss counts of `MATRIX_CACHE` and `NODE_VIEW_CACHE`: `NODE_TIMING` must be a separate cache and no new `get` on the two existing caches may be added when `fresh` is false.

## Tolerances

None: every timing case uses the fake clock (exact 0.5 s steps) or exact integers; S7.5 is an exact
quotient checked at 1e-9 relative (float error of one division and one multiplication).

## Implementer

Sonnet, high: state logic across api live path, background worker and the canvas, plus OpenAPI
regeneration. Executed task by task through `principia:executor` per the orchestration rule.

## Conventions

- English only. Backend `api/` (Python 3.14, `uv`, `ruff`, `pytest`), frontend `web/` (pnpm; in
  the agent shell prepend nvm Node 24 to PATH before `pnpm`:
  `export PATH="$HOME/.nvm/versions/node/$(ls $HOME/.nvm/versions/node | grep '^v24' | tail -1)/bin:$PATH"`).
- Any pytest test taking >= 1 s (itself or through a fixture) gets `@pytest.mark.slow`.
- Imports go down the layers (`cd api && uv run lint-imports`): `core/` must not import `schemas/`,
  `routers/` or `background/`.
- New pure modules in `web/src/lib/` get a `<module>.test.ts` beside it importing `describe`, `it`,
  `expect` from `vitest`.
- Quick loop: `cd api && uv run pytest -m "not slow"`; web: `cd web && pnpm test`.
- Never run `git add`, `git commit` or `git push`; stage nothing.
- Repo root: `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR` (written `<root>` below).

## Tasks

### T1: API timing tests and interface stubs (red)

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: none
- **Files**:
  - `<root>/api/src/sar_sim/schemas/processing.py` (modify: add `NodeTimingOut`, `NodeResultOut.timing`, `JobOut.timings`)
  - `<root>/api/src/sar_sim/core/blocks.py` (modify: `ProcessingData.pixels_summed`)
  - `<root>/api/src/sar_sim/background/store.py` (modify: stub `NodeStore.remove`)
  - `<root>/api/src/sar_sim/background/worker.py` (modify: `run_job(..., fresh: bool = False)` param only)
  - `<root>/api/src/sar_sim/background/manager.py` (modify: `JobManager.start(request, limits, fresh: bool = False)` param only, passed to `run_job` as the 6th arg)
  - `<root>/api/tests/routers/test_processing_timing.py` (create)
  - `<root>/api/tests/background/test_worker.py` (modify: add tests)
  - `<root>/api/tests/routers/test_processing_background.py` (modify: add a test)
  - `<root>/api/tests/stages/test_backprojection.py` (modify: add `TestPixelsSummed`)
- **Instructions**:
  1. In `schemas/processing.py` add, above `NodeResultOut`:
     ```python
     class NodeTimingOut(BaseModel):
         """Block computation time of a node: measured now, or stored with a cached result."""

         compute_seconds: float | None = None  # wall time of the block call; None when unknown
         cached: bool = False  # True when this run did not compute the node
         measured_in: Literal["live", "job"] | None = None  # where compute_seconds was measured
         pixels_summed: int | None = None  # Back-projection only: pixels actually summed
     ```
     Add `timing: NodeTimingOut | None = None` as the last field of `NodeResultOut`, and
     `timings: dict[str, NodeTimingOut] = Field(default_factory=dict)  # node id -> timing` to
     `JobOut` after `errors`. Do not change `JobOut.nodes`.
  2. In `core/blocks.py` `ProcessingData`, add after `azimuth_snr_loss`:
     `pixels_summed: int | None = None  # Back-projection: pixels it summed (tile padding included)`.
  3. In `background/store.py` `NodeStore`, add
     `def remove(self, key: str) -> None:` with docstring "Delete node ``key``'s folder (no error when missing)." and body `raise NotImplementedError`.
  4. Add the `fresh` params (keyword with default False) to `run_job` (last positional-or-keyword
     param, documented as "Delete the graph's stored nodes except the source before running.") and to
     `JobManager.start` (pass it as the 6th element of `args`). Do not implement them.
  5. Write `tests/routers/test_processing_timing.py` with the cases of S1, S2, S3 and S6.5,
     inputs/expected values verbatim. Use the `TestClient` setup and `_by_id` helper style of
     `tests/routers/test_processing.py` (copy the minimal helpers you need; clear `MATRIX_CACHE`,
     `NODE_VIEW_CACHE` and `NODE_TIMING` from `sar_sim.core.cache` before each test — import
     `NODE_TIMING` inside the fixture with `getattr(cache_module, "NODE_TIMING", None)` and skip
     clearing when absent, so the file collects before T2). Fake clock: a fixture that
     monkeypatches `sar_sim.core.graph.perf_counter` with `raising=False` (it does not exist yet)
     to `itertools.count(0, 0.5).__next__`. S1.4: monkeypatch `sar_sim.routers.processing.render_node_view`
     with a wrapper that calls the patched clock once then the original. S2.2: after S1's run,
     `MATRIX_CACHE.clear()` and post the default graph plus one `azimuth_fft`-free child valid
     under Azimuth IFFT (use `point_target_analysis_2d` with its defaults, input the IFFT node);
     assert raw/rc/af/rcmc/ifft and the new child each 0.5 s with `cached is False`. S2.3: delete
     the IFFT node's key from `NODE_TIMING` (`NODE_TIMING._entries.pop(key)`, key from
     `sar_sim.schemas.processing.graph_order(request)[1]`). S3: `client.post("/processing/run?fresh=true", json=body)`.
     S6.5 (mark slow): graph Raw data -> `range_correlation` (rectangular) -> `backprojection`
     (`region="targets"`, `patch_size=128`), assert the BP node `timing.pixels_summed == 16384`.
     Read fields as `node["timing"]["compute_seconds"]` etc. For the "default graph", reuse the
     node chain constant and body builder `tests/routers/test_processing.py` already uses for its
     RDA-chain tests (import it or copy it); if its block list differs from the story's wording,
     the file's chain is the one to use (the stories need a source plus a chain of image nodes).
  6. In `tests/background/test_worker.py` add `test_job_times_each_node` (S4.1, S4.2, S4.4: use the
     file's `_job` helper with `monkeypatch.setattr("sar_sim.background.worker.perf_counter", ..., raising=False)`;
     read `status.timings`; assert `timing.json` exists under `store.root / "nodes" / key` for each
     done node; S4.3: run `_job` again on the same store and assert every node `cached is True` and
     seconds 0.5), and `test_fresh_job_recomputes` (S5.1-S5.3: put an unrelated folder
     `store.root / "nodes" / "unrelated"` with a file in it first; run `_job` twice, the second with
     `fresh=True` — extend `_job` with a `fresh=False` keyword passed to `run_job`).
  7. In `tests/routers/test_processing_background.py` add `test_stored_results_carry_timing` (S4.5,
     S4.6): with the file's `store` fixture, run a job through its existing helper, then post
     `/processing/run` and assert each done node `timing.cached is True`, `compute_seconds == 0.5`
     (fake clock in the worker module), `measured_in == "job"`; then delete one node's
     `timing.json` and assert that node `compute_seconds is None`, `cached is True`.
  8. In `tests/stages/test_backprojection.py` add `class TestPixelsSummed` (mark slow), using the
     fixtures the file already has: S6.1 (default scene, targets, patch 128 → 16384), S6.2 (the
     tiny scene, full → `rows * cols` of the input), S6.3 (two targets placed so their 128-patches
     overlap diagonally by about 40 cells, both in one 256-column group; expected computed in the
     test from `target_cell` as (max row + 64 − (min row − 64)) × (max col + 64 − (min col − 64))),
     S6.4 (`range_correlation` output `pixels_summed is None`).
- **Acceptance criteria**:
  - [ ] Every new test is collected; each fails with an assertion (timing is None, field missing, cached flag wrong) or `NotImplementedError` (`NodeStore.remove`), never an import, collection or TypeError.
  - [ ] Pre-existing tests in the touched test files still pass.
- **Verify**: `cd <root>/api && uv run pytest tests/routers/test_processing_timing.py tests/background/test_worker.py tests/routers/test_processing_background.py tests/stages/test_backprojection.py -q` → new tests fail as described; old ones pass.
- **Don't**:
  - Edit files not listed under Files.
  - Implement timing, fresh, `remove` or `pixels_summed` filling.
  - Obtain any expected value by running code.

### T2: Implement API timing, fresh runs and BP pixel count

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: T1
- **Files**:
  - `<root>/api/src/sar_sim/core/graph.py` (modify)
  - `<root>/api/src/sar_sim/core/cache.py` (modify: `NODE_TIMING`)
  - `<root>/api/src/sar_sim/routers/processing.py` (modify)
  - `<root>/api/src/sar_sim/background/worker.py` (modify)
  - `<root>/api/src/sar_sim/background/store.py` (modify: implement `remove`)
  - `<root>/api/src/sar_sim/stages/backprojection.py` (modify: return `pixels_summed`)
- **Instructions**:
  1. `core/graph.py`: `from time import perf_counter`. Add
     ```python
     @dataclass(frozen=True)
     class NodeTiming:
         """Wall time of one block call and, for Back-projection, the pixels it summed."""

         seconds: float
         pixels_summed: int | None = None
     ```
     Change `evaluate` to
     `evaluate(node_id, nodes, keys, scenario, cache, *, timings: dict[str, NodeTiming] | None = None, fresh: bool = False)`.
     The `cache.get` is skipped when `fresh` and `spec.input is not None` (look up `spec` first).
     Around the block call only (after `upstream = evaluate(...)` returned, which passes `timings`
     and `fresh` down): `start = perf_counter()`, call, `seconds = perf_counter() - start`; when
     `timings is not None`, `timings[keys[node_id]] = NodeTiming(seconds, getattr(result, "pixels_summed", None))`.
     Document both params in the docstring.
  2. `core/cache.py`: `NODE_TIMING = LruCache(4096, 2**20, lambda _t: 64)  # NodeTiming by node key`
     with a comment that it holds the stored block time of cached live nodes.
  3. `routers/processing.py` `run_processing(request: ProcessingRequest, fresh: bool = False)`
     (FastAPI query param; docstring: "``fresh=true`` recomputes every node except the source.").
     In the live loop: `timings: dict[str, NodeTiming] = {}`; skip `NODE_VIEW_CACHE.get` (treat as
     None) when `fresh and spec.input is not None`; call `evaluate(..., timings=timings, fresh=fresh)`.
     After the loop (still inside the lock), for every node with status `done`:
     if `keys[id] in timings` → `NODE_TIMING.put(key, timings[key])` and
     `timing = NodeTimingOut(compute_seconds=t.seconds, cached=False, measured_in="live", pixels_summed=t.pixels_summed)`;
     else `stored = NODE_TIMING.get(key)` → `NodeTimingOut(compute_seconds=stored.seconds if stored else None, cached=True, measured_in="live" if stored else None, pixels_summed=stored.pixels_summed if stored else None)`;
     set it with `results[id] = results[id].model_copy(update={"timing": timing})`.
     `_stored_results`: for a done node, read `NODE_STORE.read_text(key, "timing.json")`; when present
     `NodeTimingOut.model_validate_json(text).model_copy(update={"cached": True})`, else
     `NodeTimingOut(cached=True)`. `start_job(request, fresh: bool = False)` passes `fresh` to
     `JOBS.start(request, limits, fresh)`. `/image` is unchanged (no timings, no fresh).
  4. `background/store.py`: `remove` = `shutil.rmtree(self._nodes / key, ignore_errors=True)`.
  5. `background/worker.py`: `from time import perf_counter`; `_run_node` returns
     `NodeTimingOut` (import it from `sar_sim.schemas.processing`):
     - `whole`: time the `meta.function(...)` call; add `"timing.json"` to the `store.save` files.
     - `matrix`: time the `meta.function(parent, ...)` call; `pixels_summed = result.pixels_summed`.
     - rows/columns/source: `start` right before `run_chunked(...)` (after the corner turn and
       `store.begin`), `seconds` right after it.
     Build `timing = NodeTimingOut(compute_seconds=seconds, cached=False, measured_in="job", pixels_summed=...)`
     and `writer.write_text("timing.json", timing.model_dump_json())` before `writer.commit()`.
     In `run_job`: when `fresh`, before the loop, `store.remove(keys[spec.id])` for every spec with
     `spec.input is not None`. For a stored node (`store.has`): `text = store.read_text(key, "timing.json")`,
     `status.timings[spec.id] = NodeTimingOut.model_validate_json(text).model_copy(update={"cached": True}) if text else NodeTimingOut(cached=True)`.
     After a successful `_run_node`, `status.timings[spec.id] = <returned timing>`. Update `run_job`'s
     docstring with the timing and `fresh` behaviour.
  6. `stages/backprojection.py`: return `replace(data, ..., pixels_summed=total)` (the existing
     local `total`, the pixels of every computed tile).
- **Acceptance criteria**:
  - [ ] All T1 tests pass; the full suite passes; `lint-imports` clean.
- **Verify**: `cd <root>/api && uv run pytest && uv run lint-imports && uv run ruff check && uv run ruff format --check` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files or tests T1 wrote (`tests/routers/test_processing_timing.py`, the new tests in `test_worker.py`, `test_processing_background.py`, `test_backprojection.py`), with any tool, Bash included.
  - Add a `get` on `MATRIX_CACHE` or `NODE_VIEW_CACHE`, or change their lookup order when `fresh` is false.
  - Change `JobOut.nodes`, the request body, `request_key`, or `node_keys`.

### T3: Web timing helpers tests and stubs (red)

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: none
- **Files**:
  - `<root>/web/src/lib/processing/timing.ts` (create: stubs)
  - `<root>/web/src/lib/processing/timing.test.ts` (create)
- **Instructions**:
  1. `timing.ts` exports, each body `throw new Error("not implemented")`:
     ```ts
     /** Block timing of a node (structurally the API's NodeTimingOut). */
     export interface NodeTiming { compute_seconds?: number | null; cached?: boolean; measured_in?: "live" | "job" | null; pixels_summed?: number | null }
     /** An API node: id, block name and input (absent or null for the source). */
     export interface ApiNodeRef { id: string; block: string; input?: string | null }
     export interface PathTotal { seconds: number; cached: number; unknown: number; mixed: boolean }
     /** "340 ms" under 1 s (3 significant digits), "2.31 s" under 60 s, "38.0 min" under 1 h, else "2.1 h". */
     export function formatSeconds(seconds: number): string
     /** Time per pixel in µs, 3 significant digits: "54.0 µs/px". */
     export function formatPerPixel(seconds: number, pixels: number): string
     /** "65,536 px" (en-US grouping). */
     export function formatPixels(pixels: number): string
     /** seconds / pixels × rows × cols. */
     export function fullImageSeconds(seconds: number, pixels: number, rows: number, cols: number): number
     /** Ids, in list order, of non-source, non-sink nodes whose children are none or all sinks. */
     export function branchEnds(nodes: readonly ApiNodeRef[], isSink: (block: string) => boolean): string[]
     /** Sum over the chain from the source's child to endId (source excluded); cached = nodes with cached true; unknown = nodes without a timing or with null seconds; mixed = both "live" and "job" among measured_in. */
     export function pathTotal(nodes: readonly ApiNodeRef[], endId: string, timings: Readonly<Record<string, NodeTiming | undefined>>): PathTotal
     /** "total 9.84 s", then " · includes N cached" when cached > 0, " · mixed live/job" when mixed. */
     export function formatTotal(total: PathTotal): string
     ```
  2. `timing.test.ts`: one `it` per case of S7 (S7.1 to S7.11), inputs and expected values verbatim
     (S7.5 with `toBeCloseTo` at relative 1e-9: `expect(Math.abs(v / 37.81127929687 - 1)).toBeLessThan(1e-9)`
     where 37.81127929687 = 3.54 × 700000 / 65536 written as that expression in the test), plus
     `formatTotal({seconds: 9.84, cached: 2, unknown: 0, mixed: true})` →
     `"total 9.84 s · includes 2 cached · mixed live/job"` (from the docstring). In S7.6-S7.10 the
     node lists use `{id: "raw", block: "raw_data"}` as source and `isSink = (b) => b === "point_target_analysis_2d"`.
- **Acceptance criteria**: [ ] every test collected, each fails with "not implemented"; lint and typecheck pass.
- **Verify**: `cd <root>/web && pnpm test src/lib/processing/timing.test.ts` → all new tests fail with "not implemented"; `pnpm typecheck` → clean.
- **Don't**: edit files not listed; obtain expected values by running code.

### T4: Implement the web helpers, cards, details and Re-run button

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: T2, T3
- **Files** (under `<root>/web/src/`):
  - `lib/processing/timing.ts` (implement)
  - `lib/api/openapi.json`, `lib/api/schema.d.ts` (regenerate only)
  - `lib/api/client.ts` (`runProcessing(body, signal, fresh = false)`, `startJob(body, fresh = false)`: pass `params: { query: { fresh: true } }` only when `fresh`; export `NodeTimingOut` type alias like the others)
  - `lib/jobStore.ts` (`startBackgroundJob(request, fresh = false)`)
  - `lib/useBackgroundJob.ts` (`start: (request, fresh?: boolean) => void`, passed through)
  - `lib/useProcessingRun.ts` (fresh re-run + `nodeTiming`)
  - `lib/processing/layout.ts` (`BLOCK_H = 180`, `GROUP_H = 180`)
  - `components/processing/flow.ts`, `BlockNode.tsx`, `AlgorithmNode.tsx`, `ProcessingCanvas.tsx`, `ProcessingWorkspace.tsx`, `NodeDetails.tsx`
  - any test under `web/src` that hard-codes 152 as a node height (update to 180)
- **Instructions**:
  1. Regenerate the API types: `(cd <root>/api && uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json)` then `(cd <root>/web && pnpm gen:api)`.
  2. Implement `timing.ts` to pass T3's tests (formats: `< 1` → `${(s*1000).toPrecision(3)} ms`;
     `< 60` → `${s.toFixed(2)} s`; `< 3600` → `${(s/60).toFixed(1)} min`; else `${(s/3600).toFixed(1)} h`;
     per pixel `${(s/p*1e6).toPrecision(3)} µs/px`; pixels `${p.toLocaleString("en-US")} px`).
  3. `useProcessingRun`: add `rerunFresh: () => void` to `ProcessingRun`. Hold `const [freshToken, setFreshToken] = useState(0)` and `const usedFresh = useRef(0)`; the effect deps become `[debounced, refresh, freshToken]`; inside it `const fresh = freshToken > usedFresh.current; usedFresh.current = freshToken;` and call `runProcessing(JSON.parse(debounced), controller.signal, fresh)`. `rerunFresh = () => setFreshToken((t) => t + 1)`. Export `nodeTiming(run, id): NodeTiming | undefined` = the matching job's `timings[id]` (same `matchingJob` rule as `nodeStatus`) else `currentResult(run, id)?.timing` else `run.lastGood[id]?.timing`, `undefined` for null.
  4. `flow.ts`: `FlowState` gains `requestNodes: readonly ApiNodeRef[]`. `BlockNodeData` and `AlgorithmNodeData` gain `timing: string`, `total: string`, `bpLine: string` (empty string = hidden). In `blockData`, when status is `done`: `timing` = `cached · <formatSeconds>` / `cached` / `<formatSeconds>`; `total` = `formatTotal(pathTotal(...))` when `flowId` is in `branchEnds(requestNodes, isSink)` (timings from `nodeTiming` for every request node); `bpLine` when `instance.block === "backprojection"` and `pixels_summed` and the view exist: `${formatPixels(p)} · ${formatPerPixel(s, p)}` plus ` · full ≈ ${formatSeconds(fullImageSeconds(s, p, view.num_rows, view.num_cols))}` when `p < num_rows * num_cols`. Collapsed group (`toFlowNodes`): `timing` = sum of the inner `compute_seconds` formatted (prefixed `cached · ` when every inner node is cached; empty when none known), `total` = the last child's `total`, `bpLine` = the last child's.
  5. `BlockNode.tsx` and `AlgorithmNode.tsx` (collapsed caption area): under the caption, render `timing` and `total` joined by ` · ` on one `text-[10px] line-clamp-1 text-[var(--color-muted)]` line, and `bpLine` on a second such line, each only when non-empty; `title` attribute with the full text.
  6. `ProcessingCanvas.tsx`: new prop `requestNodes: readonly ApiNodeRef[]`, put in the `toFlowNodes` state. `ProcessingWorkspace.tsx`: pass `request.nodes`; in the header GlassPanel, next to the `state` span, a button "Re-run without cache" (same small button style as `BackgroundBar`'s buttons) that calls `background.start(request, true)` when `isBackground`, else `run.rerunFresh()`; disabled when `run.running`, `!run.out` or `background.job?.state === "running"`.
  7. `NodeDetails.tsx` key/value table: add "Compute time" (`formatSeconds(s)` plus ` (cached)` when cached; "—" when unknown), "Measured in" ("live" / "background job" / "—"), and for `backprojection` with `pixels_summed`: "Pixels summed" (`formatPixels`), "Time per pixel" (`formatPerPixel`), "Full image (estimated)" (`formatSeconds(fullImageSeconds(...))`, or "measured" when `p === rows*cols`). Timing from `nodeTiming(run, flowId)`.
- **Acceptance criteria**:
  - [ ] T3's tests pass; `pnpm lint`, `pnpm typecheck`, `pnpm test` clean; `git diff --exit-code web/src/lib/api` after a second regeneration shows no diff.
- **Verify**: `cd <root>/web && pnpm lint && pnpm typecheck && pnpm test` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate `web/src/lib/processing/timing.test.ts`.
  - Edit `openapi.json` or `schema.d.ts` by hand; put `fresh` in the request body; disable `react-hooks/exhaustive-deps`.

### T5: Docs

- **Model**: haiku · **Agent**: principia:executor-fast · **Depends on**: T2
- **Files**: `<root>/docs/SPEC.md`, `<root>/docs/DECISIONS.md`
- **Instructions**: In `docs/SPEC.md` section "## Processing canvas", after the line starting
  "- Implemented (back-projection):", add one line: "- Implemented (timing): every node result
  carries `timing` (`compute_seconds` = wall time of the block call only, live in `evaluate` or in
  the worker around `run_chunked`/the block call; `cached`; `measured_in` live/job;
  `pixels_summed` for Back-projection), stored with cached results (`NODE_TIMING` live,
  `timing.json` in the store) and in `JobOut.timings`. Cards show the time or "cached · time", the
  last image node of each branch the path total from the block after Raw data (notes for cached
  nodes and mixed live/job), Back-projection its pixels summed, time per pixel and estimated
  full-image time. \"Re-run without cache\" sends `fresh=true` to `/processing/run` or
  `/processing/jobs`: every node except Raw data recomputes." In `docs/DECISIONS.md` row
  "Processing algorithm", append " Plan 2 adds in-app timing (block time per node, path totals,
  Back-projection per-pixel estimate, Re-run without cache)."
- **Verify**: `grep -c "Implemented (timing)" <root>/docs/SPEC.md` → 1.
- **Don't**: edit other sections; reword existing lines.

## Execution waves

| Wave | Tasks (in parallel) | Gate before the next wave |
| --- | --- | --- |
| 1 | T1, T3 | both reds valid (assertion / NotImplementedError / "not implemented", no import or collection error), recorded in `docs/changes/processing-timing/red.md` with sha256 of each test file |
| 2 | T2 | full `uv run pytest`, `lint-imports`, ruff green |
| 3 | T4, T5 | web lint/typecheck/test green; OpenAPI diff clean; SPEC grep = 1 |

## Final verification

- `cd api && uv run pytest` → all pass (slow included).
- `cd api && uv run lint-imports && uv run ruff check && uv run ruff format --check` → clean.
- `cd web && pnpm lint && pnpm typecheck && pnpm test` → clean.
- Re-run the OpenAPI export and `pnpm gen:api`; `git diff --exit-code web/src/lib/api` → no diff.
- Automated stories: S1-S3, S6.5 `uv run pytest tests/routers/test_processing_timing.py`; S4, S5 `uv run pytest tests/background/test_worker.py tests/routers/test_processing_background.py`; S6 `uv run pytest tests/stages/test_backprojection.py::TestPixelsSummed`; S7 `pnpm test src/lib/processing/timing.test.ts` → pass.
- Manual checklist (shown to the user, "ok" on every line):
  - [ ] S8: Processing with RDA and Back-projection fanned out from Raw data: card times, "cached · …" after a param edit elsewhere, path totals on Azimuth IFFT and Back-projection, BP pixel line, details rows, "Re-run without cache" live (Raw data stays cached) and in background mode (job starts).

## Closing

1. Re-run every Final verification command.
2. Frozen tests unchanged: `grep '^sha256: ' docs/changes/processing-timing/red.md | sed 's/^sha256: //' | sha256sum -c --quiet` → exit 0.
3. Post the done report (AGENTS.md, Git) with the S8 checklist; wait for the user's check.
4. Set `status: done` in `docs/changes/processing-timing/plan.md`; post the commit block below.
5. Write the memory handoff for Plan 3 (benchmark) and a ready-to-paste prompt (new session per plan).

## Commit

```bash
git add api/src/sar_sim/schemas/processing.py api/src/sar_sim/core/blocks.py \
  api/src/sar_sim/core/graph.py api/src/sar_sim/core/cache.py \
  api/src/sar_sim/routers/processing.py api/src/sar_sim/background/worker.py \
  api/src/sar_sim/background/store.py api/src/sar_sim/background/manager.py \
  api/src/sar_sim/stages/backprojection.py \
  api/tests/routers/test_processing_timing.py api/tests/background/test_worker.py \
  api/tests/routers/test_processing_background.py api/tests/stages/test_backprojection.py \
  web/src/lib/processing/timing.ts web/src/lib/processing/timing.test.ts \
  web/src/lib/api/openapi.json web/src/lib/api/schema.d.ts web/src/lib/api/client.ts \
  web/src/lib/jobStore.ts web/src/lib/useBackgroundJob.ts web/src/lib/useProcessingRun.ts \
  web/src/lib/processing/layout.ts web/src/components/processing/flow.ts \
  web/src/components/processing/BlockNode.tsx web/src/components/processing/AlgorithmNode.tsx \
  web/src/components/processing/ProcessingCanvas.tsx web/src/components/processing/ProcessingWorkspace.tsx \
  web/src/components/processing/NodeDetails.tsx docs/SPEC.md docs/DECISIONS.md \
  docs/changes/processing-timing/plan.md docs/changes/processing-timing/red.md
git commit -F - <<'EOF'
feat: show the block computation time of every processing node

Every node result carries its block time (the block call only, live
or in the background worker), stored with cached results so cached
nodes keep the time that produced them. Cards show the time, the last
image node of each branch the path total from the block after Raw
data, and Back-projection its pixels summed, time per pixel and
estimated full-image time. "Re-run without cache" recomputes every
node except Raw data, live or as a job.
EOF
```
(Add any test file T4 updated for the 180 px node height to the `git add` line.)
