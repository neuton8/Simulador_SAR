---
status: done
slug: processor-benchmark
created: 2026-11-21
lane: small
mode: classic
---

# Plan 3 of 3 (back-projection work): processor benchmark script

## Context

The professor asked to compare the FFT-based RDA with time-domain back-projection (BP, Plan 1,
4afa0cc) in running time as well as image quality. Plan 2 (bb7aa49) shows per-node block times in
the app, but there is no reproducible table across sizes on a named machine. This plan adds
`api/scripts/benchmark_processors.py`. The script times four processors: RDA, Time-domain RDA, BP
with `region = targets` and BP with `region = full`. Each is the sum of its block times (Raw data
excluded), and Raw data is timed in its own column. It does this for the default scene (Auto flight,
4591 × 1231) and for {256, 512, 1024, 2048, 4096} pulses, set by a manual flight centred on the
aperture. Every run computes in full: new caches per repeat, 3 repeats, median, no extrapolation.
It reuses Plan 2's timing points (`core/graph.py` `evaluate(timings=..., fresh=True)`,
`NodeTiming`). It writes `docs/benchmarks/processors.csv` (long format) and
`docs/benchmarks/processors.md` (host, CPU, cores, RAM, medians, BP µs/px). `--quick` runs
{256, 512} once, prints the table and writes only `tmp/benchmarks/processors-quick.csv`. The
implementer runs only `--quick`. The user runs the full benchmark (~2.5 h, measured below) overnight,
and its two output files go into this plan's commit.

## Review

### Assumptions

- A1: Measured BP cost (default scene, `region = targets`, this machine): 3.63 s for 16,384 px =
  221 µs/px, so BP full ≈ 21 min at 4591 pulses, ≈ 45 min per repeat over all sizes, ≈ 2.3 h for 3
  repeats. Tasks: none. Instead: fewer repeats for BP full (rejected by the user, decision 1).
- A2: The base scene is the handout Table 2 default, the same values as `SCENARIO` in
  `api/tests/background/test_worker.py`, with API defaults for everything else (normalized
  radiometry, no noise, default node params: Kaiser windows, BP patch 128, 8 taps), because
  `RawDataParams` has no defaults for platform, antenna, chirp and targets. Tasks: T1, T2.
  Instead: the app's radar-equation + noise scenario.
- A3: The CPU name is read from `/proc/cpuinfo` ("model name") with a `platform.processor()`
  fallback, inside the script; `core/machine.py` is not touched. Tasks: T2. Instead: a new helper
  in `core/machine.py`.
- A4: `--quick` has no default-scene row, because BP full on the default scene alone takes ~21 min.
  Tasks: T1, T2. Instead: quick includes the default row.
- A5: Within a repeat, each processor gets a new `LruCache` seeded only with that repeat's Raw data
  result, so no intermediate is shared and memory is freed between processors. Tasks: T2.
  Instead: one cache per repeat with `fresh=True` alone.
- A6: SPEC and DECISIONS get one sentence each naming the script and its output. Tasks: T3.

### Files touched

- `api/scripts/`: `benchmark_processors.py` (new). The script and its pure helpers.
- `api/tests/scripts/`: `test_benchmark_processors.py` (new). Property tests on the tiny scene.
- `docs/`: `SPEC.md`, `DECISIONS.md` (one sentence each, A6).
- `docs/benchmarks/`: `processors.csv`, `processors.md`, written by the user's full run, not by an
  agent.
- `docs/changes/processor-benchmark/`: `plan.md`, `red.md`.

### Risks

- The manual flight refits the range gate, so N_r is slightly below 1231 at the smaller sizes. Each
  row reports its actual N_a × N_r (decision 3).
- A crash late in the 2.5 h run would lose the results. Mitigation: the CSV is rewritten after every
  case, so finished cases survive.
- The test runs BP full on the tiny scene, which takes several seconds. Mitigation: one
  module-scoped run of `benchmark`, marked `@pytest.mark.slow`.
- Riskiest task: T2 (implementation), because the flight centring must give exactly N pulses and
  the processor total must exclude Raw data even if Raw data is recomputed after an eviction.

## Test cases

All cases run `benchmark(TINY, pulse_counts=(64, 128), repeats=1, include_default=True)` once
(module-scoped fixture). TINY is `DEFAULT_SCENARIO` with `antenna.antenna_length = 8.0`,
`chirp.pulse_duration = 2e-6`, `chirp.chirp_rate = 50e12` and `platform.squint = 0.0`
(575 × 242 raw grid). They check properties only, never measured values.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| C1 pulses | the samples of cases "64", "128", "default" | `num_pulses` 64 and 128; default = `raw_data_grid(**scenario_groups(RawDataParams.model_validate(TINY))).num_pulses` | user (decision 3); reference (this repo's `raw_data_grid`) for default | exact |
| C2 total | each (case, repeat, processor) | the `block == "total"` sample's seconds = sum of the other block samples' seconds; no `raw_data` block among them | user (decision 4) | rel 1e-12 |
| C3 block sets | blocks per processor (except "total") | rda = `RDA_BLOCKS`, rda_time = `RDA_TIME_BLOCKS`, bp_targets = bp_full = `("range_correlation", "backprojection")`, in that order; processor `raw_data` has the single block `raw_data`; every sample has `seconds > 0` | user (decision 4); property (recomputed) | exact |
| C4 BP pixels | the `backprojection` sample of each case | bp_full `pixels_summed == num_pulses * num_samples`; bp_targets `0 < pixels_summed <= 128**2`; every other block `pixels_summed is None` | analytic (full = every pixel; BP output shape = raw shape); property (patch bound) | exact |
| C5 median | `median([3.0, 1.0, 2.0])`, `median([4.0, 1.0, 3.0, 2.0])` | `2.0`, `2.5` | analytic | exact |
| C6 markdown | `render_markdown(samples, machine_info(), repeats=1)` | contains `socket.gethostname()` and `cpu_name()`; exactly 3 table data rows (lines starting `"| "` after the header and separator), one per case | user (decision 5) | exact |
| C7 quick | `parse_args(["--quick"])` / `parse_args([])` | quick: `pulse_counts == (256, 512)`, `repeats == 1`, `include_default is False`, `csv_path == ROOT / "tmp/benchmarks/processors-quick.csv"`, `md_path is None`; default: `(256, 512, 1024, 2048, 4096)`, `3`, `True`, `ROOT / "docs/benchmarks/processors.csv"`, `ROOT / "docs/benchmarks/processors.md"` | user (decisions 2, 5) | exact |

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 0 | Base (backprojection plan, Decision 10) | Pulses N_a + {256, 512, 1024, 2048, 4096}, default range span; RDA, Time-domain RDA, BP full, BP targets; raw data in its own column; caches cleared, 3 repeats, median; full computation, no extrapolation; CSV + `docs/benchmarks/processors.md` with host and CPU; `--quick` | user | `docs/changes/backprojection/plan.md` |
| 1 | Run budget | ~2.5 h accepted: 3 repeats of every processor and size, BP full included | user ("yes") | A1 |
| 2 | `--quick` | {256, 512}, 1 repeat, all four processors; stdout + `tmp/benchmarks/processors-quick.csv`; never writes `docs/benchmarks/` | user | |
| 3 | Pulse count | Manual flight centred on the Auto aperture; range gate refitted; actual N_a × N_r reported per row; default row = Auto flight | user | |
| 4 | What is timed | Chains Raw data → pipeline blocks with default params, no PTA; per repeat new caches, Raw data once (its own column), each processor via `evaluate(..., timings={}, fresh=True)`; processor time = sum of its blocks, Raw data excluded; CSV long format; `.md` medians + BP µs/px (BP block seconds / pixels) | user | |
| 5 | Who runs it | Implementer: tests + `--quick` only. User: the full run tonight; the CSV and `.md` join this plan's commit | user | |

## Out of scope

- Worker-path (background job) timing, because the worker uses threads and other FFT workers, and
  all four processors must be measured the same way, in process.
- Squinted RDA, Numba, GPU, because NumPy first (DECISIONS "Backend performance").
- Memory profiling, because only time was asked for.
- Plots of the results, because the `.md` table is the deliverable.

## Tolerances

| Test | rtol | atol | Reason | Derivation |
| --- | --- | --- | --- | --- |
| `test_benchmark_processors.py::test_processor_total_is_sum_of_blocks` (C2) | 1e-12 | 0 | float error | ≤ 7 terms × 2.2e-16 ≪ 1e-12 |

## Implementer

Sonnet, medium: one new script with timing logic and its test on the api side, no API contract
change.

## Conventions

- Repo root `R = /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR`.
  Read `R/AGENTS.md`. English only; NumPy docstrings; ruff line length 100.
- Backend commands run from `R/api`: `uv run ruff check`, `uv run ruff format --check`,
  `uv run lint-imports`, `uv run pytest -m "not slow"`, `uv run pytest`.
- Never run `git add`, `git commit` or `git push`; stage nothing.
- `api/scripts/` is not a package and is not on pytest's path; tests load the script by file path.

## Tasks

### T1: Write the benchmark tests and the script stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `R/api/scripts/benchmark_processors.py` (create: constants, dataclasses and stubs)
  - `R/api/tests/scripts/test_benchmark_processors.py` (create)
- **Instructions**:
  1. Create `R/api/scripts/benchmark_processors.py` with a module docstring (purpose, the run
     command `cd api && uv run python scripts/benchmark_processors.py [--quick]`, the outputs).
     Write these names exactly. Constants and dataclasses are final; every function body is
     `raise NotImplementedError`:
     ```python
     ROOT = Path(__file__).resolve().parents[2]
     PULSE_COUNTS: tuple[int, ...] = (256, 512, 1024, 2048, 4096)
     QUICK_PULSE_COUNTS: tuple[int, ...] = (256, 512)
     REPEATS = 3
     DEFAULT_SCENARIO: dict[str, Any] = {   # handout Table 2, nested RawDataParams body
         "platform": {"altitude": 10e3, "look_angle": 1.230457, "squint": 0.01745329,
                      "velocity": 250.0, "prf": 600.0},
         "antenna": {"carrier_frequency": 9.4e9, "antenna_length": 1.0, "antenna_height": 0.24,
                     "beam_pattern": "sinc2"},
         "chirp": {"pulse_duration": 10e-6, "chirp_rate": 10e12, "sampling_rate": 120e6},
         "targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0}],
     }
     PROCESSORS: dict[str, tuple[str, ...]]  # "rda": RDA_BLOCKS, "rda_time": RDA_TIME_BLOCKS,
     #   "bp_targets": BACKPROJECTION.blocks, "bp_full": BACKPROJECTION.blocks (insertion order)
     PROCESSOR_LABELS = {"raw_data": "Raw data", "rda": "RDA", "rda_time": "Time-domain RDA",
                         "bp_targets": "BP targets", "bp_full": "BP full"}

     @dataclass(frozen=True)
     class Sample:
         case: str              # "default" or the requested pulse count, e.g. "256"
         num_pulses: int        # actual N_a of the raw grid
         num_samples: int       # actual N_r of the raw grid
         repeat: int            # 0-based
         processor: str         # "raw_data" or a PROCESSORS key
         block: str             # block name, or "total" for a processor's sum
         seconds: float
         pixels_summed: int | None

     @dataclass(frozen=True)
     class Options:
         pulse_counts: tuple[int, ...]
         repeats: int
         include_default: bool
         csv_path: Path
         md_path: Path | None

     def median(values: Sequence[float]) -> float: ...
     def with_pulses(base: Mapping[str, Any], num_pulses: int) -> dict[str, Any]: ...
     def chain(processor: str) -> list[dict[str, Any]]: ...
     def run_case(case: str, body: Mapping[str, Any], repeat: int) -> list[Sample]: ...
     def benchmark(base: Mapping[str, Any], pulse_counts: Sequence[int], repeats: int, *,
                   include_default: bool = True, csv_path: Path | None = None,
                   log: Callable[[str], None] = _stderr) -> list[Sample]: ...
     def write_csv(samples: Sequence[Sample], path: Path) -> None: ...
     def cpu_name() -> str: ...
     def machine_info() -> dict[str, str]: ...
     def render_markdown(samples: Sequence[Sample], info: Mapping[str, str], repeats: int) -> str: ...
     def parse_args(argv: Sequence[str] | None = None) -> Options: ...
     def main(argv: Sequence[str] | None = None) -> int: ...
     if __name__ == "__main__":
         raise SystemExit(main())
     ```
     Import `RDA_BLOCKS`, `RDA_TIME_BLOCKS` from `sar_sim.pipelines.rda` and `BACKPROJECTION` from
     `sar_sim.pipelines.backprojection`. `_stderr(msg)` prints to `sys.stderr` and is a real
     one-liner, not a stub. Give each stub a NumPy docstring stating what T2 will implement (copy
     the behaviour lines of T2 step 1).
  2. Create `R/api/tests/scripts/test_benchmark_processors.py`:
     - Load the script: `spec = importlib.util.spec_from_file_location("benchmark_processors",
       Path(__file__).resolve().parents[2] / "scripts" / "benchmark_processors.py")`,
       `bp = importlib.util.module_from_spec(spec)`, `sys.modules["benchmark_processors"] = bp`
       (dataclasses need it), `spec.loader.exec_module(bp)`.
     - `TINY = copy.deepcopy(bp.DEFAULT_SCENARIO)` with `TINY["antenna"]["antenna_length"] = 8.0`,
       `TINY["chirp"]["pulse_duration"] = 2e-6`, `TINY["chirp"]["chirp_rate"] = 50e12`,
       `TINY["platform"]["squint"] = 0.0`.
     - Module-scoped fixture `samples` returning
       `bp.benchmark(TINY, (64, 128), 1, include_default=True, log=lambda _m: None)`.
     - One test per case C1–C7 of the plan's Test cases table (copied below), with these names:
       `test_pulse_counts` (C1), `test_processor_total_is_sum_of_blocks` (C2, `pytest.approx(...,
       rel=1e-12)`), `test_block_sets` (C3), `test_backprojection_pixels` (C4),
       `test_median` (C5), `test_markdown_has_host_cpu_and_rows` (C6),
       `test_parse_args` (C7). Mark the tests that use the `samples` fixture (C1–C4, C6)
       `@pytest.mark.slow`; C5 and C7 are not slow.
     - C1: `num_pulses` of the "64" and "128" samples are 64 and 128. The "default" samples'
       `num_pulses == raw_data_grid(**scenario_groups(RawDataParams.model_validate(TINY))).num_pulses`
       (`raw_data_grid` from `sar_sim.stages.raw_data`; `scenario_groups`, `RawDataParams` from
       `sar_sim.schemas.raw_data`).
     - C2: for each (case, repeat, processor ≠ "raw_data"), the `block == "total"` sample's seconds
       == `pytest.approx(sum of the other blocks' seconds, rel=1e-12)`; no block is "raw_data".
     - C3: the non-total blocks, in sample order, of rda == `RDA_BLOCKS`, of rda_time ==
       `RDA_TIME_BLOCKS`, of bp_targets and bp_full == `("range_correlation", "backprojection")`;
       processor "raw_data" has exactly one block, "raw_data", per case; every sample has
       `seconds > 0`.
     - C4: per case, the bp_full `backprojection` sample has `pixels_summed == num_pulses *
       num_samples`; the bp_targets one has `0 < pixels_summed <= 128**2`; every other non-total
       sample has `pixels_summed is None`.
     - C5: `bp.median([3.0, 1.0, 2.0]) == 2.0`, `bp.median([4.0, 1.0, 3.0, 2.0]) == 2.5`.
     - C6: `text = bp.render_markdown(samples, bp.machine_info(), repeats=1)`;
       `socket.gethostname() in text`, `bp.cpu_name() in text`; the table data rows (lines
       starting with `"| "`, minus the header line and the `| ---` separator) number exactly 3.
     - C7: quick: `pulse_counts == (256, 512)`, `repeats == 1`, `include_default is False`,
       `csv_path == bp.ROOT / "tmp/benchmarks/processors-quick.csv"`, `md_path is None`. Default:
       `(256, 512, 1024, 2048, 4096)`, `3`, `True`, `bp.ROOT / "docs/benchmarks/processors.csv"`,
       `bp.ROOT / "docs/benchmarks/processors.md"`.
     - Module docstring: "Properties of the processor benchmark script (plan
       docs/changes/processor-benchmark/plan.md, cases C1–C7)".
- **Acceptance criteria**:
  - [ ] All 7 tests are collected; every one fails with `NotImplementedError` (raised from a stub)
    or an assertion. No import or collection error.
  - [ ] `uv run ruff check` and `uv run ruff format --check` pass on both files.
- **Verify**: `cd R/api && uv run pytest tests/scripts/test_benchmark_processors.py -q` → `7 failed`,
  every failure a `NotImplementedError`.
- **Don't**:
  - Edit files not listed under Files.
  - Implement any stub.
  - Use a measured time or a script output as an expected value.

### T2: Implement the benchmark script (green)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `R/api/scripts/benchmark_processors.py` (modify: replace the stubs)
  - `R/api/src/sar_sim/core/graph.py`, `R/api/src/sar_sim/core/cache.py`,
    `R/api/src/sar_sim/schemas/processing.py`, `R/api/src/sar_sim/stages/raw_data.py`,
    `R/api/src/sar_sim/core/machine.py`, `R/api/src/sar_sim/primitives/echo/antenna.py` (read)
- **Instructions**:
  1. Implement, reusing the repo's functions:
     - `median`: `statistics.median(values)` as float; raise `ValueError` on empty input.
     - `with_pulses(base, n)`: deep-copy `base`. Compute the Auto grid with
       `raw_data_grid(**scenario_groups(RawDataParams.model_validate(base)))`,
       `dx = velocity / prf` (from `base["platform"]`),
       `n_c = round((grid.auto_flight_start + grid.auto_flight_stop) / 2 / dx)` and
       `n0 = n_c - n // 2`. Set `body["flight"] = {"start": (n0 - 0.5) * dx,
       "stop": (n0 + n - 0.5) * dx}`. Pulses are `ceil(x_a/dx) … floor(x_b/dx)`
       (`flight_pulse_window`), so exactly `n` pulses are recorded. Raise `ValueError` if `n < 2`.
     - `chain(processor)`: `[{"id": "raw", "block": "raw_data"}]` followed by one node per block of
       `PROCESSORS[processor]`, with `{"id": block, "block": block, "input": <previous id>}`. The
       `backprojection` node gets `"region": "targets"` for bp_targets and `"full"` for bp_full. All
       other params stay at their defaults.
     - `run_case(case, body, repeat)`:
       1. Clear `sar_sim.primitives.echo.antenna._array_main_lobe` (`.cache_clear()`) and
          `sar_sim.core.cache.STAGE_CACHE` (`.clear()`), then `gc.collect()`.
       2. `load_catalog()` (from `sar_sim.core.catalog`). For each processor, build
          `request = ProcessingRequest.model_validate({"scenario": body, "nodes": chain(p)})` and
          `order, keys = graph_order(request)` (both from `sar_sim.schemas.processing`), plus
          `by_id = {n.id: n for n in order}`. The engine map is
          `scenario_groups(request.scenario) | {"sample_limit": 2**26, "presum_input_limit":
          MAX_PRESUM_INPUT_SAMPLES, "output_rows": None}` (`MAX_PRESUM_INPUT_SAMPLES` from
          `sar_sim.stages.raw_data`).
       3. Raw data: a new `LruCache(64, max(2**30, read_machine().total_ram // 2), lambda d:
          getattr(d, "nbytes", 0))`, `timings = {}`, and
          `raw = evaluate("raw", by_id, keys, engine, cache, timings=timings)`. Add the sample
          `processor="raw_data", block="raw_data"`, with `num_pulses, num_samples =
          raw.data.shape`. Check that every processor's `keys["raw"]` equals it (assert).
       4. For each processor: a new `LruCache` (same arguments), `cache.put(keys["raw"], raw)`,
          `timings = {}`, then `evaluate(<last node id>, by_id, keys, engine, cache,
          timings=timings, fresh=True)`. Add one sample per non-raw node in order, from
          `timings[keys[node.id]]` (`seconds`, `pixels_summed`). Then add a `block="total"`
          sample whose seconds is their sum, with `pixels_summed=None`. Skip `keys["raw"]` even if
          Raw data shows up in `timings`.
     - `benchmark`: cases are `[("default", dict(base))]` when `include_default`, then
       `(str(n), with_pulses(base, n))` for each count. Loop case-outer, repeat-inner, calling
       `run_case`. Log one line per case and repeat (`"[k/K] case 256 (256 × 1225), repeat 2/3:
       raw 0.05 s, rda 1.21 s, …"`). If `csv_path` is set, call `write_csv` after every case.
       Return all samples.
     - `write_csv`: create parent dirs. Header `case,num_pulses,num_samples,repeat,processor,block,
       seconds,pixels_summed` (empty cell for None). Use `csv.writer` and seconds with `repr`
       precision.
     - `cpu_name`: the first `model name` value of `/proc/cpuinfo` (stripped). On `OSError` or if
       missing, `platform.processor()`, or `"unknown"` if that is empty.
     - `machine_info`: `{"host": socket.gethostname(), "cpu": cpu_name(),
       "cores": str(read_machine().physical_cores), "ram": f"{total_ram / 2**30:.1f} GiB",
       "python": platform.python_version(), "numpy": np.__version__,
       "date": <UTC now, "%Y-%m-%d %H:%M UTC">}`.
     - `render_markdown`: title `# Processor benchmark`, a line with host, CPU, cores, RAM, Python,
       NumPy and date, a line `Median of {repeats} repeat(s); every run computed in full (no
       extrapolation); times are block calls only (core/graph.py evaluate); processor time excludes
       Raw data.`, the command line, then one table:
       `| N_a | N_r | Raw data (s) | RDA (s) | Time-domain RDA (s) | BP targets (s) | BP targets (µs/px) | BP full (s) | BP full (µs/px) |`
       with one row per case, sorted by `num_pulses`; the default case's N_a cell reads
       `4591 (default)` (its value). Seconds are medians of the "total" samples (raw: the
       `raw_data` sample) as `f"{s:.3f}"`. µs/px is the median over repeats of the
       `backprojection` sample's `seconds / pixels_summed * 1e6`, as `f"{v:.1f}"`. End with a blank
       line, then `CSV: docs/benchmarks/processors.csv`.
     - `parse_args`: `argparse` with only `--quick`. Return `Options` exactly as case C7 states
       (paths built from `ROOT`).
     - `main`: parse the args and run `benchmark(DEFAULT_SCENARIO, opts.pulse_counts, opts.repeats,
       include_default=opts.include_default, csv_path=opts.csv_path)`. Render the markdown and
       print it to stdout. If `opts.md_path`, create its directory and write the file. Return 0.
  2. Run `cd R/api && uv run python scripts/benchmark_processors.py --quick` once. It must print
     the table with 2 rows and write `R/tmp/benchmarks/processors-quick.csv`. Report its stdout.
- **Acceptance criteria**:
  - [ ] All 7 tests of T1 pass.
  - [ ] `--quick` prints a 2-row table and writes `R/tmp/benchmarks/processors-quick.csv`;
    `R/docs/benchmarks/` is not created.
  - [ ] ruff check, ruff format --check, lint-imports pass.
- **Verify**: `cd R/api && uv run pytest tests/scripts/test_benchmark_processors.py -q` → `7 passed`;
  `uv run python scripts/benchmark_processors.py --quick` → exit 0; `test -d R/docs/benchmarks`
  → false.
- **Don't**:
  - Edit files not listed under Files (in particular no `src/sar_sim` change).
  - Edit, overwrite or regenerate `R/api/tests/scripts/test_benchmark_processors.py`, with any
    tool, Bash included. Don't loosen a tolerance.
  - Run the full benchmark (without `--quick`); the user runs it.
  - Use the worker (`run_job`) or the HTTP API.

### T3: Name the script in SPEC and DECISIONS

- **Model**: haiku
- **Agent**: principia:executor-fast
- **Depends on**: none
- **Files**:
  - `R/docs/SPEC.md` (modify)
  - `R/docs/DECISIONS.md` (modify)
- **Instructions**:
  1. In `R/docs/SPEC.md`, the "Implemented (back-projection):" bullet ends with "Plan 2 adds the
     in-app timing and Plan 3 a benchmark script (`docs/changes/backprojection/plan.md`, Decisions
     9 and 10)." Add a new bullet right after it:
     `- Implemented (benchmark): \`api/scripts/benchmark_processors.py\` times RDA, Time-domain RDA, Back-projection targets and full (block calls only, Raw data in its own column) on the default scene and on 256–4096 pulses (manual flight centred on the aperture), median of 3 repeats, every run computed in full; results in \`docs/benchmarks/processors.md\` and \`.csv\` with host and CPU; \`--quick\` runs 256 and 512 pulses once into \`tmp/benchmarks/\`.`
  2. In `R/docs/DECISIONS.md`, the "Processing algorithm" row ends with "... Re-run without
     cache)." Append inside the same cell: ` Plan 3 adds the benchmark script
     \`api/scripts/benchmark_processors.py\` (results in \`docs/benchmarks/\`).`
- **Acceptance criteria**:
  - [ ] `grep -c 'Implemented (benchmark)' R/docs/SPEC.md` → 1;
    `grep -c 'benchmark_processors.py' R/docs/DECISIONS.md` → 1.
- **Verify**: the two greps above.
- **Don't**: edit files not listed; reword existing text.

## Execution waves

| Wave | Tasks (in parallel) | Gate before the next wave |
| --- | --- | --- |
| 1 | T1, T3 | T1's red is valid (7 failed, all `NotImplementedError`), recorded in `red.md` with the test file's sha256; T3's greps match |
| 2 | T2 | 7 passed; `--quick` output reviewed |

## Final verification

- `cd R/api && uv run ruff check && uv run ruff format --check && uv run lint-imports` → clean.
- `cd R/api && uv run pytest` → all pass (the full suite, slow included).
- `cd R/api && uv run python scripts/benchmark_processors.py --quick` → 2-row table, exit 0.
- Manual checklist (shown to the user):
  - [ ] Run `cd api && uv run python scripts/benchmark_processors.py` overnight (~2.5 h). Read
    `docs/benchmarks/processors.md`: host and CPU are right, there are 6 rows (256 … 4096 and
    4591 default), and BP full is much slower than the RDA and grows with N_a.

## Closing

1. Frozen tests unchanged: `grep '^sha256: ' docs/changes/processor-benchmark/red.md | sed 's/^sha256: //' | sha256sum -c --quiet` → exit 0.
2. The final verification above passes. The user runs the full benchmark and answers ok on the
   manual line.
3. Set `status: done` in this file; post the done report and wait for the user's check (AGENTS.md,
   Git). Then post the `## Commit` block.

## Commit

```bash
git add api/scripts/benchmark_processors.py api/tests/scripts/test_benchmark_processors.py \
  docs/SPEC.md docs/DECISIONS.md docs/benchmarks/processors.csv docs/benchmarks/processors.md \
  docs/changes/processor-benchmark
git commit -F - <<'EOF'
feat(api): add a benchmark script for the processors

api/scripts/benchmark_processors.py times the RDA, the Time-domain
RDA and back-projection (target patches and full image) on the default
scene and on 256 to 4096 pulses, with raw data in its own column. It
reuses the in-app timing points (evaluate with timings and fresh),
clears the caches, takes the median of 3 repeats and computes every
run in full. Results with host and CPU are in docs/benchmarks/;
--quick runs 256 and 512 pulses once into tmp/benchmarks/.
EOF
```
