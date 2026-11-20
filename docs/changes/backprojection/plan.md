---
status: done
slug: backprojection
created: 2026-11-20
lane: feature
mode: classic
extras: [web-research, paper-search]
---

# Plan 1 of 3: time-domain back-projection processor

## Context

The user's professor asked for a SAR processor that focuses the data by summation/convolution
without FFTs, to compare with the FFT-based Range-Doppler Algorithm (RDA) in image quality and
running time. The simulator already has time-domain Range and Azimuth correlation (commit
3432dd0, group "Time-domain RDA"), but that group still uses the Azimuth FFT for RCMC. This plan
adds time-domain back-projection (TDBP): for each image pixel, sum the range-compressed pulses
read at the exact range 2R_n/c (8-tap Kaiser sinc, no FFT) times exp(+j4πR_n/λ). It works on
the RDA's own slow-time × fast-time grid, so the existing Point-target analysis (2D) measures
it unchanged. A `region` param computes either small patches around the targets (default; live,
seconds) or the full grid (always a background job). Plan 2 (in-app timing) and Plan 3
(benchmark script) follow in later sessions, with their decisions already settled below.

## User stories

Default scene = `api/tests/scenes.py` `SCENE` (one centre target, broadside unless stated).
"BP" = the `backprojection` block. Rectangular windows unless stated. PTA =
`point_target_analysis_2d`. "Tiny scene" = a broadside scene (`BROADSIDE`) built in the test from `tests/scenes.py`
with `dataclasses.replace` (longer antenna, shorter pulse) whose raw grid is at most 600 × 300
and whose N_a at the scene centre is at most 300; the test asserts both sizes first.

### S1: Back-projection focuses a target at its true position
Given the default scene range-compressed by Range correlation, when it goes through Back-projection
(`region = targets`) and the PTA, then the target sits at its true position and its IRW and PSLR
match theory and the exact-hyperbola Azimuth correlation.
Validation: automated `api/tests/stages/test_backprojection.py::TestFocus` (slow).

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 azimuth position error | default scene, rectangular | 0 m | analytic (exact range history = echo model) | abs <= 0.02 m |
| S1.2 range position error | same | 0 m | analytic | abs <= 0.05 m |
| S1.3 IRW_r | same | 1.328 m (rho_r = 0.886 c/(2B)) | analytic | rel 3% |
| S1.4 PSLR_r | same | -13.26 dB | analytic (sinc) | +/- 0.4 dB |
| S1.5 IRW_a | same | IRW_a of Range correlation -> Azimuth FFT -> RCMC -> Azimuth IFFT -> Azimuth correlation (`replica = hyperbolic`), same window | reference (this repo, commit 3432dd0) | rel 3% |
| S1.6 PSLR_a | same | PSLR_a of that same reference path | reference | +/- 0.5 dB |
| S1.7 azimuth_snr_loss | same | L_a of the Azimuth matched filter (-1.7766 dB rect) | reference (SPEC Image SNR) | +/- 0.01 dB |

### S2: Target patches equal the full image inside the patches
Given the tiny scene, when BP runs with `region = full` and with `region = targets`, then the two
images agree inside each patch and the targets image is zero outside the patches.
Validation: automated `api/tests/stages/test_backprojection.py::TestRegion` (slow).

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 inside patches | full vs targets | equal | property (same sum per pixel) | max abs diff <= 1e-5 x peak |
| S2.2 outside patches | targets | exactly 0 | property | exact |
| S2.3 patch extent | patch_size = 64 | rows `row-32 .. row+31`, cols `col-32 .. col+31` around the target cell (row, col) of `target_cell`, clipped to the grid | property | exact index ranges |
| S2.4 output axes | targets and full (tiny scene, broadside) | same `AxisState`s as the input (zero squint: no shift) | property | exact |

### S3: The Back-projection group uses no FFT
Given the "Back-projection" group (Range correlation -> Back-projection) on the default scene, when
the FFT functions are patched to raise (after the raw data exist), then the group still runs to a
focused image.
Validation: automated `api/tests/pipelines/test_backprojection.py::test_no_fft` (slow) and
`::test_catalog`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 no FFT call | `numpy.fft.fft/ifft/fft2/ifft2`, `scipy.fft.fft/ifft/fft2/ifft2` raise | no exception, image peak at the S1 cell | property | exact cell |
| S3.2 catalog | `GET /catalog` | pipelines `["backprojection","rda","rda_squint","rda_time"]`, `backprojection.blocks == ["range_correlation","backprojection"]` | user (decision 8) | exact |

### S4: Squinted data focus without squint correction; squint-corrected data are refused
Given a squinted scene (squint 10 deg, no Squint correction), when it goes through the group and the
PTA, then the target is at its true position; given squint-corrected input, BP ends in `error`.
Validation: automated `api/tests/stages/test_backprojection.py::TestSquint` (slow) and
`api/tests/routers/test_processing.py::test_backprojection_refuses_squint_corrected_data`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 squinted position error | squint 10 deg | 0 m azimuth, 0 m range | analytic | abs <= 0.05 m |
| S4.2 squint-corrected input | Squint correction -> BP | node `error`, message contains "backprojection" and "squint-corrected"; nodes below `blocked` | user (decision 8) | exact status |

### S5: `region = full` always runs as a background job
Given the default scene (under the live cap) with a BP node at `region = full`, when the graph is
posted to `/processing/run`, then it reports background mode (nodes `pending`), and the job's BP
output equals the in-process call, with progress rising to 1.
Validation: automated `api/tests/routers/test_processing.py::test_full_backprojection_runs_in_background`,
`::test_targets_backprojection_runs_live` and
`api/tests/background/test_worker.py::test_backprojection_whole_input` (slow).

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 mode | region = full, default scene | `mode == "background"`, `background_reason == "full_backprojection"` | user (decision 7) | exact |
| S5.2 mode | region = targets | `mode == "live"`, `background_reason is None` | user (decision 7) | exact |
| S5.3 worker output | tiny scene, full | equals `backprojection(...)` in process | property | max abs diff <= 1e-6 x peak |
| S5.4 progress | same | non-decreasing, last value 1.0 | property | exact |

### S6: `sinc_interpolate_at` reads lines at fractional positions
Validation: automated `api/tests/primitives/processing/test_backprojection.py::TestSincInterpolateAt`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 integer positions | lines = arange(32) complex, shape (1, 32); positions [[5, 10, 20]] | [[5, 10, 20]] | analytic (sinc(k) = 0 for k != 0) | 1e-6 |
| S6.2 band-limited tone | lines = exp(j 2 pi 0.2 n), n = 0..255; positions 100.25, 128.5, 150.75 | exp(j 2 pi 0.2 p) | analytic | abs err <= 1.5e-2 (8 taps, beta 2.5; kernel error 0.01006, same as RCMC) |
| S6.3 outside the line | positions -10, 300 on a 256 line | 0 | property (zero outside the gate, like `sinc_interpolation`) | exact |
| S6.4 agreement with RCMC kernel | seeded random line (rng 0, 64 samples), positions j + 0.37 for j = 8..55 | equals `sinc_interpolation(line[None], full((1,64), 0.37))[0, 8:56]` | reference (this repo) | 1e-6 |

### S7: `backprojection_sum` adds pulses coherently
Validation: automated `api/tests/primitives/processing/test_backprojection.py::TestBackprojectionSum`.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S7.1 constant lines | N = 10 pulses, samples = 1, ranges = R = 1000 m constant, weights 1, lambda = 0.03, gain 1 | 10 exp(j 4 pi R / lambda) | analytic | 1e-5 relative |
| S7.2 opposite phases | 2 pulses, samples 1, ranges R and R + lambda/4 (phase differs by pi) | 0 | analytic | abs 1e-5 |
| S7.3 window | N = 4, weights [0, 1, 1, 0] | 2 exp(j 4 pi R / lambda) | analytic | 1e-5 relative |
| S7.4 gain | S7.1 with gain 0.5 | 5 exp(j 4 pi R / lambda) | analytic | 1e-5 relative |

### S8: The group is usable in the app
Given the app on the default scene, when the user drops "Back-projection" from the palette and
fans it out from Raw data next to the RDA, then the BP node shows bright focused patches on black,
its "?" shows the equations, and its PTA reports the S1 values.
Validation: manual: open Processing, add the Back-projection group, wire it from Raw data, check
the image, the "?" equations and the PTA card; then set `region = full` and see the background bar,
job pill and progress.

## Decisions

| # | Decision | Choice | Why |
| --- | --- | --- | --- |
| 1 | What "rectangular algorithm" means | A convolution/summation processor with no FFT; the existing correlation blocks still need the Azimuth FFT for RCMC, so the gap is time-domain back-projection | professor's definition |
| 2 | Goal | Exact reference processor compared with the RDA by fan-out, in image quality **and** running time | user |
| 3 | Time comparison | Both an in-app per-node time (Plan 2) and a benchmark script (Plan 3) | user |
| 4 | Aperture | Same pulses and window as the Azimuth matched filter: exposure T_a centred on eta_c, same window with 'Same as Signal' | only the algorithm differs |
| 5 | Region | `region = targets` (default, `patch_size`² patches, default 128, around each target's expected cell) or `full` | makes BP usable; per-pixel numbers keep the comparison fair (Plan 2) |
| 6 | Interpolation | New `sinc_interpolate_at`, sharing RCMC's Kaiser-sinc kernel table (8 taps, beta 2.5); no FFT upsampling | FFT-free, same kernel as RCMC |
| 7 | Speed / jobs | NumPy only (Numba in a later plan). `region = full` always runs as a background job; the worker gives BP the whole input memmap (new chunk mode `"matrix"`), BP fills the output in azimuth tiles and reports progress | full grid ~30-60 min in NumPy |
| 8 | Group | New palette group "Back-projection" = Range correlation -> Back-projection; BP in the `azimuth` palette section; accepts any range-compressed time × time data; works on squinted data; refuses squint-corrected data | FFT-free; no new category |
| 9 | Timing display (Plan 2) | `compute_seconds` + `cached` per node (live and worker), "2.31 s" / "cached" on each card, path total from the block after Raw data, BP pixel count + time per pixel + estimated full-image time, "Re-run without cache" button | user |
| 10 | Benchmark (Plan 3) | `api/scripts/benchmark_processors.py`: pulses N_a + {256, 512, 1024, 2048, 4096}, default range span; RDA, Time-domain RDA, BP full, BP targets; raw data timed in its own column; caches cleared, 3 repeats, median; full computation, no extrapolation; CSV + `docs/benchmarks/processors.md` with host and CPU; `--quick` | user ("entire calculation") |
| 11 | Split | Three plans in sequence 1 -> 2 -> 3, one commit each, one session each | shared files; one commit per plan |
| 12 | Image gain and phase | `I = (sqrt(K_a(R0))/PRF) Σ w_n g_n(2R_n/c) e^{+j4π(R_n − R_0 cos θ)/λ}`: the √K_a/PRF gain of the Azimuth correlation; phase referenced to R_0 cos θ (amended during T4: the full carrier e^{+j4πR_n/λ} left a ~500 rad/cell range phase ramp that broke the PTA), so the peak phase is arbitrary as in the RDA | implementation finding |
| 13 | Interpolation params | Named `interpolation_taps` (8) and `interpolation_beta` (2.5), not `kaiser_beta`, which is the window's | name clash |
| 14 | Output grid under squint (decided during T4) | Output azimuth axis = input axis with first_index + round(R0_c tanθ PRF/V) (zero-Doppler grid; 0 at broadside, 1255 rows in the default scene), so squinted targets focus inside the image | user: the raw grid covers beam-centre times, so at 10° the zero-Doppler row was ~15 000 rows outside |

## Out of scope

- In-app timing, because it is Plan 2 (decision 9).
- Benchmark script, because it is Plan 3 (decision 10).
- Numba, GPU, threads in BP, because NumPy first (DECISIONS "Backend performance").
- Fast factorized back-projection, because it degrades on stripmap (Wu 2024, Xue 2025) and is not needed for a reference.
- Ground-range or arbitrary output grids, because the RDA grid keeps PTA and rendering unchanged.
- Motion errors / curved tracks, because the raw model is a straight track (DECISIONS "Motion compensation" deferred).
- FFT upsampling before interpolation, because it brings an FFT back.
- A new palette category, because BP fits the `azimuth` section.
- Placing the four time-domain correlation primitives in the Model diagram (still `NOT_YET_PLACED`), because that is the pending time-domain Plan 2.

## Risks and open questions

- PTA azimuth demodulation: the PTA multiplies by `exp(-j2π f_etac η)` before measuring. The BP image of a squinted target carries the same Doppler-centroid modulation as the RDA image (the integrated band is centred on f_etac), so the same demodulation should hold. S4.1 settles it; if it fails, the implementer stops and reports (do not change the PTA).
- Range-compressed input phase: Range correlation's peak at 2R/c keeps the carrier phase `exp(-j4πR/λ)` (replica filter, peak phase 0). If S1 shows defocus, check this sign first.
- Full-grid run time on the default scene (~30-60 min NumPy) is only estimated; no test runs full on the default scene.
- Tiny-scene construction: the implementer may need to try parameter values to meet "raw grid <= 600 × 300, N_a <= 300"; that is test setup, not a decision.

## Tolerances

| Test | rtol / atol | Reason | Derivation |
| --- | --- | --- | --- |
| S1.1-S1.2 position | 0.02 m / 0.05 m | model approximation | PTA upsampled ×16 peak; hyperbolic correlation gives 0.000 m (SPEC) |
| S1.3, S1.5 IRW | rel 3% | model approximation | beam taper + 8-tap kernel vs exact sinc |
| S1.4, S1.6 PSLR | 0.4 / 0.5 dB | model approximation | finite TBP, kernel ripple |
| S1.7 L_a | 0.01 dB | float error | same formula as the matched filter |
| S2.1 | 1e-5 × peak | float error | complex64 sums of ~300 terms |
| S5.3 | 1e-6 × peak | float error | same code path, memmap vs array |
| S6.1, S6.4, S7 | 1e-6 / 1e-5 | float error | float32 kernel table |
| S6.2 | 1.5e-2 abs | model approximation | 8-tap Kaiser sinc at 0.2 fs measures 0.01006 (same as `sinc_interpolation`), 50% margin |

## Implementer

Sonnet, high: a new block with numerics across api and web, a new worker chunk mode, routing to
background, OpenAPI regeneration.

## Conventions

- English only. Backend `api/` (Python 3.14, `uv`, `ruff`, `pytest`), frontend `web/` (pnpm; in
  the agent shell prepend nvm Node 24 to PATH before `pnpm`).
- Primitives follow `.claude/skills/primitive-function/SKILL.md`: `@primitive(name, group, equation,
  symbols, params, reference)`, validate first with `ValueError`, NumPy docstring, mirrored test
  file with one `TestX` class per function, a metadata test and a `TestValidation` class.
- Any test taking >= 1 s (itself or through a fixture) gets `@pytest.mark.slow`.
- Imports go down the layers (`uv run lint-imports`).
- Never run `git add`, `git commit` or `git push`; stage nothing.
- Quick loop: `cd api && uv run pytest -m "not slow"`.

## Tasks

### T1: Primitive tests and stubs (red)

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/primitives/processing/backprojection.py` (create: stubs)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/primitives/processing/test_backprojection.py` (create)
- **Instructions**:
  1. Create the module with module docstring "Time-domain back-projection: line interpolation at
     fractional positions and the coherent pulse sum." and two functions, decorated with
     `@primitive` (from `sar_sim.core.registry`) and bodies `raise NotImplementedError`:
     ```python
     def sinc_interpolate_at(lines: np.ndarray, positions: np.ndarray, taps: int = 8, beta: float = 2.5) -> np.ndarray:
         """Read row k of ``lines`` at the fractional column positions ``positions[k]`` (Kaiser-windowed sinc).
         lines: 2D complex (K, N); positions: 2D float (K, P), finite; returns (K, P) complex64;
         samples outside [0, N) count as zero; same kernel table as sinc_interpolation (1/256 steps, unit gain).
         Raises ValueError if lines is not non-empty 2D, positions is not 2D with K rows or not finite,
         taps odd or < 2, beta < 0."""
     def backprojection_sum(samples: np.ndarray, ranges: np.ndarray, weights: np.ndarray, wavelength: float, gain: float) -> np.ndarray:
         """Coherent sum over pulses (axis 0): gain * sum_n w_n g_n exp(+j 4 pi R_n / lambda).
         samples complex (N, P); ranges float (N, P) metres; weights real (N, P); returns (P,) complex64.
         Raises ValueError if shapes differ, arrays are not 2D non-empty, ranges or weights not finite,
         wavelength or gain not finite and > 0."""
     ```
     `sinc_interpolate_at` metadata: `equation=r"y[k,p] = \sum_{i=0}^{L-1} x[k, n+i]\, h(u_{kp} - n - i),\quad n = \lfloor u_{kp} \rfloor - \tfrac{L}{2} + 1"`,
     symbols for y, x, k, p, u_{kp} (fractional position, samples), n, L, i, h (unit-gain
     Kaiser-sinc kernel), params `Param("taps", unit="", symbol="L")`, `Param("beta", unit="", symbol="\\beta")`.
     `backprojection_sum` metadata: `equation=r"I_p = G \sum_{n} w_{np}\, g_n\!\left(\tfrac{2R_{np}}{c}\right) e^{+j\frac{4\pi}{\lambda}R_{np}}"`,
     symbols for I_p, G (gain √K_a/PRF), n, p, w_{np}, g_n (range-compressed pulse n), R_{np}
     (antenna-to-pixel range, m), λ, c; params `Param("wavelength", unit="m", symbol="\\lambda")`,
     `Param("gain", unit="", symbol="G")`; `reference="Duersch & Long 2015, eq. (22)"`.
  2. Write the tests with exactly the cases of stories S6 and S7 (inputs, expected values and
     tolerances verbatim), plus `TestValidation` (one test per ValueError listed) and a metadata
     test per function (name, group `"processing"`, equation non-empty).
- **Acceptance criteria**:
  - [ ] `uv run pytest tests/primitives/processing/test_backprojection.py` collects every test; the S6/S7 tests fail with `NotImplementedError`.
- **Verify**: `cd api && uv run pytest tests/primitives/processing/test_backprojection.py -q` → all S6/S7/validation tests fail with NotImplementedError, metadata tests pass, no collection error.
- **Don't**: edit files not listed; compute expected values by running code.

### T2: Implement the primitives

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: T1
- **Files**:
  - `.../api/src/sar_sim/primitives/processing/backprojection.py` (modify)
  - `.../api/src/sar_sim/primitives/processing/rcmc.py` (modify: extract kernel table)
  - `.../api/src/sar_sim/core/catalog.py` (modify: add `"sar_sim.primitives.processing.backprojection"` to `MODULES` next to the other processing primitive modules)
- **Instructions**:
  1. In `rcmc.py`, extract the table built inside `sinc_interpolation` (lines `fraction = ...` to
     `table = ...astype(np.float32)`) into `def sinc_kernel_table(taps: int, beta: float) -> np.ndarray`
     (shape `(KERNEL_STEPS + 1, taps)`, float32; plain helper, no `@primitive`), and use it in
     `sinc_interpolation`. Behaviour unchanged.
  2. `sinc_interpolate_at`: validate; `table = sinc_kernel_table(taps, beta)`; pad each row with
     `taps` zeros on both sides as `sinc_interpolation` does; `base = floor(positions)`,
     `q = round((positions - base) * KERNEL_STEPS)`, `first = clip(base + (taps - half + 1), 0, N + taps)`
     (same index arithmetic as `sinc_interpolation`, which reads column `j + shift`), accumulate
     `take_along_axis(padded, first + i, axis=1) * table[q][..., i]` over i. Return complex64.
  3. `backprojection_sum`: validate; `phase = np.exp(1j * (4 * np.pi / wavelength) * ranges)`; in
     float64, `(gain * np.sum(weights * samples * phase, axis=0)).astype(np.complex64)`.
- **Acceptance criteria**:
  - [ ] All T1 tests pass; `tests/primitives/processing/test_rcmc.py` still passes.
- **Verify**: `cd api && uv run pytest tests/primitives/processing -q` → all pass.
- **Don't**: edit, overwrite or regenerate `tests/primitives/processing/test_backprojection.py` with any tool; loosen a tolerance; change `sinc_interpolation`'s output.

### T3: Stage, pipeline, router and worker tests with the stage stub (red)

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: T2
- **Files**:
  - `.../api/src/sar_sim/stages/backprojection.py` (create: decorated stub)
  - `.../api/tests/stages/test_backprojection.py` (create)
  - `.../api/tests/pipelines/test_backprojection.py` (create)
  - `.../api/tests/routers/test_processing.py` (modify: add 3 tests)
  - `.../api/tests/background/test_worker.py` (modify: add 1 test)
- **Instructions**:
  1. Stub `stages/backprojection.py`, mirroring `stages/azimuth_correlation.py`'s decorators
     (`@block` over `@stage`), with:
     ```python
     @block(name="backprojection", title="Back-projection", category="azimuth",
            accepts=Domains("time", "time"), produces=Domains(None, None),
            scenario=("platform", "antenna", "targets"), chunk="matrix")
     def backprojection(data: ProcessingData, platform: Platform, antenna: Antenna,
                        targets: Sequence[PointTarget], *, window: str = "kaiser",
                        kaiser_beta: float = 2.5, taylor_nbar: int = 4,
                        taylor_sidelobe_level: float = 30.0, region: str = "targets",
                        patch_size: int = 128, interpolation_taps: int = 8,
                        interpolation_beta: float = 2.5,
                        progress: Callable[[float], None] | None = None) -> ProcessingData:
         raise NotImplementedError
     ```
     `chunk="matrix"` does not exist yet: add it now to `ChunkAxis`/`CHUNK_AXES` in
     `api/src/sar_sim/core/blocks.py` (Literal and tuple) with the docstring line "``"matrix"`` =
     the block gets the whole input matrix and returns a whole matrix (not a sink)" — list
     `core/blocks.py` under this task's files. Add `"sar_sim.stages.backprojection"` to
     `core/catalog.py` `MODULES` after `azimuth_correlation`. Add `BACKPROJECTION_REGIONS = ("targets", "full")`.
  2. `tests/stages/test_backprojection.py`: classes `TestFocus` (S1), `TestRegion` (S2), `TestSquint`
     (S4.1), `TestValidation` (time domains required; squint-corrected refused with a message
     containing "backprojection" and "squint-corrected"; unknown region; patch_size < 16;
     odd interpolation_taps), `TestBlock.test_metadata` (name, title "Back-projection", category
     "azimuth", chunk "matrix", scenario). Build the input with the existing range-correlation
     path (`range_correlation(raw, CHIRP, window="rectangular")`); S1.5/S1.6 reference: the
     hyperbolic Azimuth correlation path with the same window (see `tests/stages/test_azimuth_correlation.py`
     for its construction and its `_analysis(image)` helper). Copy every case's Input, Expected and
     Tolerance verbatim from S1, S2, S4.
  3. `tests/pipelines/test_backprojection.py`: `test_catalog` (S3.2, through the catalog list
     function used by `tests/pipelines/test_rda.py`) and `test_no_fft` (S3.1: build raw data first,
     then `monkeypatch.setattr` each of `numpy.fft.fft, ifft, fft2, ifft2` and `scipy.fft.fft, ifft,
     fft2, ifft2` to a function that raises `AssertionError("FFT called")`, then run
     `range_correlation` and `backprojection`).
  4. `tests/routers/test_processing.py`: `test_backprojection_refuses_squint_corrected_data` (S4.2,
     modelled on `test_azimuth_correlation_refuses_squint_corrected_data`),
     `test_full_backprojection_runs_in_background` (S5.1), `test_targets_backprojection_runs_live` (S5.2).
  5. `tests/background/test_worker.py`: `test_backprojection_whole_input` (S5.3, S5.4: run a job for
     the tiny scene with `region="full"` through the same helper the file uses for other jobs; read
     the stored matrix; compare with the in-process call; record progress values).
- **Acceptance criteria**:
  - [ ] Every new test is collected; each fails with `NotImplementedError` or an assertion (422, mode, catalog list), never an import or collection error.
- **Verify**: `cd api && uv run pytest tests/stages/test_backprojection.py tests/pipelines/test_backprojection.py tests/routers/test_processing.py tests/background/test_worker.py -q` → new tests fail as described; pre-existing tests in those files pass.
- **Don't**: edit files not listed (other than `core/blocks.py` and `core/catalog.py` as stated); obtain any expected value by running code.

### T4: Implement the block, the group and the background routing

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: T3
- **Files** (all under `.../api/`):
  - `src/sar_sim/stages/backprojection.py` (modify)
  - `src/sar_sim/stages/azimuth_correlation.py` (modify: rename `_aperture` -> `azimuth_aperture`, public; extract `scene_centre_azimuth_loss(...)`)
  - `src/sar_sim/stages/point_target_analysis_2d.py` (modify: rename `_cell` -> `target_cell`, public)
  - `src/sar_sim/pipelines/backprojection.py` (create) and `src/sar_sim/core/catalog.py` (add it to `MODULES`)
  - `src/sar_sim/schemas/processing.py` (modify: `BackprojectionNode`, union, `ProcessingOut.background_reason`)
  - `src/sar_sim/routers/processing.py` (modify)
  - `src/sar_sim/background/worker.py` (modify)
  - `src/sar_sim/model/chapters.py` (modify: `BLOCK_STORIES["backprojection"]`)
  - `src/sar_sim/model/nodes.py` (modify: place `sinc_interpolate_at`, `backprojection_sum`)
  - existing tests with hard-coded block/pipeline lists: `tests/core/test_blocks.py`, `tests/routers/test_catalog.py`, `tests/core/test_catalog.py`, `tests/model/test_graph.py`, `tests/pipelines/test_rda.py`
- **Instructions**:
  1. **Stage.** Validate (range and azimuth time; not `squint_corrected`, message
     "backprojection does not take squint-corrected data; connect it before the Squint
     correction."; region in `BACKPROJECTION_REGIONS`; `16 <= patch_size <= 512`; taps even >= 2;
     beta >= 0). `lam = wavelength(f0)`, `az = azimuth_beam(antenna, lam)`, `prf = data.azimuth.rate`,
     `V = platform.velocity`, `θ = platform.squint`. Pixel grid = input grid: row a at
     `η_a = sample_times(a, data.azimuth.first_index, prf)`, column j at `R0_j` from
     `bin_closest_ranges(data, "per_bin", H, θ_l, θ)`. Per column j (cache by R0 as
     azimuth_correlation does): `fm, centre, lags, eta, w = azimuth_aperture(R0_j, lam, V, θ, az.equivalent_length, prf, window, window_args)`,
     gain `sqrt(fm)/prf`. For output row a: pulse rows `n = a + lags` (lags are relative to the
     pixel's zero-Doppler time; drop rows outside `[0, rows)`), `R_nj = range_equation(R0_j, V, eta)`
     (eta = lag times, i.e. η_n − η_a), fractional column `p = sample_index(two_way_delay(R_nj), data.range.first_index, data.range.rate)`,
     `g = sinc_interpolate_at(data.data[n], p, interpolation_taps, interpolation_beta)`, then
     `backprojection_sum(g, R_nj, w, lam, gain)`. Vectorise over the columns of one row: build
     `(M, P)` arrays over the union of the columns' lags (weight 0 where a lag is outside a column's
     support). Pixels: `region="full"` → every row; `region="targets"` → for each target, `(row, col) = target_cell(...)[2:]`,
     rows `row - patch_size//2 .. row + patch_size//2 - 1` and the same for columns, clipped; the
     output is `np.zeros` elsewhere (overlapping patches computed once). Process rows in tiles of 64
     and call `progress(done_rows / total_rows)` after each tile when `progress` is given.
     `azimuth_snr_loss = (data.azimuth_snr_loss or 0) + scene_centre_azimuth_loss(...)` (the same
     4 lines azimuth_correlation uses, moved into the helper and called from both). Return
     `replace(data, data=out, azimuth_snr_loss=...)`. `@stage` params: the Platform/Antenna fields
     read, the window params, `region`, `patch_size`, `interpolation_taps`, `interpolation_beta`;
     `primitives=[...]` every primitive called; `steps` = (1) aperture of each pixel (equation of
     the azimuth_correlation aperture step), (2) range to each pulse `R_n = \sqrt{R_0^2 + V_r^2(\eta_n-\eta_a)^2}`,
     (3) read the pulse at `2R_n/c` (sinc_interpolate_at equation), (4) coherent sum (backprojection_sum
     equation), (5) region (targets patches vs full grid, text only).
  2. **Pipeline.** `pipelines/backprojection.py`: `register_pipeline(name="backprojection",
     title="Back-projection", summary="Range correlation then time-domain back-projection: no FFT,
     exact range history.", blocks=("range_correlation", "backprojection"),
     accepts=Domains("time", "time"), produces=Domains("time", "time"))`, importing the two stage modules.
  3. **Schema.** `BackprojectionNode(BaseModel, frozen=True)`: `id`, `block: Literal["backprojection"]`,
     `input: NodeId`, `window: WindowName = "kaiser"`, `kaiser_beta` / `taylor_nbar` /
     `taylor_sidelobe_level` exactly as `AzimuthCorrelationNode`, `region: Literal["targets", "full"] = "targets"`,
     `patch_size: int = Field(128, ge=16, le=512)`, `interpolation_taps: int = Field(8, ge=2, le=16, multiple_of=2)`,
     `interpolation_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)`. Add it to
     `ProcessingNode` after `AzimuthCorrelationNode`. Add `background_reason: Literal["samples",
     "full_backprojection"] | None = None` to `ProcessingOut`.
  4. **Router.** Add `_background_reason(request, grid, limits) -> str | None`: `"samples"` when
     `_raw_samples(...) > limits.live_samples`, else `"full_backprojection"` when any node is a
     `BackprojectionNode` with `region == "full"`, else None. Use it at the three places that compare
     against `live_samples` (`run_processing`, `/image`, `/jobs` start, which must now accept a graph
     with a full BP under the live cap); `mode = "background" if reason else "live"`; return the
     reason in `ProcessingOut`.
  5. **Worker.** In `_run_node`, a branch for `meta.chunk == "matrix"`: `parent = store.open_matrix(parent_key)`,
     `_check_disk` for the parent shape, `reporter.progress(0.0)`, `result = meta.function(parent, **kwargs, progress=reporter.progress)`,
     `writer = store.begin(key)`, `out = writer.open_matrix(result.data.shape, False)`, `out[:] = result.data`,
     `_store_views(writer, spec, replace(result, data=out))`, `writer.commit()`. Keep the `"whole"`
     sink branch as is. Live `evaluate` (`core/graph.py`) is unchanged (it does not pass `progress`).
  6. **Model diagram.** Place `sinc_interpolate_at` and `backprojection_sum` in `model/nodes.py`
     following the primitive-function skill (a `primitive_node` each in the processing chapter,
     `Edge`s: range-compressed data → `sinc_interpolate_at` (`s_{rc}(\tau,\eta)`), `range_equation`
     → `sinc_interpolate_at` (`R_n`), `sinc_interpolate_at` → `backprojection_sum`
     (`g_n(2R_n/c)`), `range_equation` → `backprojection_sum` (`R_n`)). `NOT_YET_PLACED` stays the
     four correlation primitives. Add `BLOCK_STORIES["backprojection"]` (text: choose the window, the
     region and the patch size; each pixel sums the pulses of its exposure read at the exact range
     with the 8-tap sinc and the carrier phase removed; no FFT; squint-corrected data refused; notes
     `("same_as_signal", "known_doppler")`). Regenerate `docs/MODEL.md`: `cd api && uv run python -m sar_sim.model.docs`.
  7. Update the hard-coded block, chunk and pipeline lists in the existing tests listed under Files
     (add `"backprojection"` / chunk `"matrix"` / pipeline `"backprojection"`).
  8. Regenerate the API types: `cd api && uv run python -m sar_sim.openapi_export` then
     `cd web && pnpm gen:api` (see README for the exact commands).
- **Acceptance criteria**:
  - [ ] All T3 tests pass; the full suite passes; `lint-imports` clean.
- **Verify**: `cd api && uv run pytest && uv run lint-imports && uv run ruff check && uv run ruff format --check` → all pass.
- **Don't**: edit, overwrite or regenerate the files T1 and T3 wrote (`tests/primitives/processing/test_backprojection.py`, `tests/stages/test_backprojection.py`, `tests/pipelines/test_backprojection.py`, and the four tests T3 added to `test_processing.py` / `test_worker.py`); loosen a tolerance; change the PTA; add a dependency; place the four `NOT_YET_PLACED` primitives.

### T5: Web: block defaults, fields and background reason

- **Model**: sonnet · **Agent**: principia:executor · **Depends on**: T4
- **Files** (under `.../web/src/`):
  - `lib/processing/blocks.ts`: `DEFAULT_PARAMS.backprojection = { window: "kaiser", kaiser_beta: 2.5, taylor_nbar: 4, taylor_sidelobe_level: 30, region: "targets", patch_size: 128, interpolation_taps: 8, interpolation_beta: 2.5 }`; `FIELDS.backprojection = [...WINDOW_FIELDS, {key:"region", label:"Region", kind:"select", options:["targets","full"], labels:{targets:"Target patches", full:"Full image (background job)"}}, {key:"patch_size", label:"Patch size (pixels)", kind:"select", options:[64,128,256], when:{key:"region", equals:"targets"}}, {key:"interpolation_taps", label:"Interpolation taps", kind:"select", options:[4,8,16]}, {key:"interpolation_beta", label:"Interpolation Kaiser β", kind:"number", range:[0,20]}]` (use whatever `when`/`labels` shape the file already supports; if `equals` is unsupported use the existing form); `SIGNAL_LINKED.backprojection = ["window","kaiser_beta","taylor_nbar","taylor_sidelobe_level"]`.
  - `lib/processing/blocks.test.ts`: a test that `newInstance("backprojection")` has those defaults and follows Signal.
  - `components/processing/NodeViews.tsx` `IMAGE_CAPTION.backprojection = "Every pixel summed over its exposure at the exact range: the focused image (no FFT)"`.
  - `components/processing/BlockParamsForm.tsx` `FOLLOW_TEXT.backprojection = "The window follows the Signal workspace."`.
  - `components/processing/BackgroundBar.tsx`: when `out.background_reason === "full_backprojection"`, show "Background mode · Back-projection on the full image always runs as a job:" instead of the live-cap sentence.
  - `test/catalog.ts`: BLOCKS fixture `backprojection: ["Back-projection", d(T, T), d(null, null)]`.
- **Acceptance criteria**: [ ] lint, typecheck and tests pass; the group appears in the palette (it comes from `GET /catalog`).
- **Verify**: `cd web && pnpm lint && pnpm typecheck && pnpm test` → all pass.
- **Don't**: edit `lib/api/openapi.json` or `schema.d.ts` by hand; add the group to `graph.ts`'s default graph.

### T6: Docs

- **Model**: haiku · **Agent**: principia:executor-fast · **Depends on**: T4
- **Files**: `.../docs/SPEC.md`, `.../docs/DECISIONS.md`
- **Instructions**: In SPEC's processing "Implemented" list add a line "Implemented (back-projection):" stating the block, group, params, region modes, background rule, the √K_a/PRF gain and full phase removal, and the measured S1 values (fill in the numbers the T4 tests measured, from the test output). In DECISIONS row "Processing algorithm" append "Back-projection added as the 'Back-projection' group (Range correlation -> Back-projection, no FFT); Plan 2 adds in-app timing, Plan 3 a benchmark." Add rows "Back-projection region" and "Back-projection interpolation" with decisions 5, 6, 7.
- **Verify**: `grep -c "Implemented (back-projection)" docs/SPEC.md` → 1.
- **Don't**: edit other sections.

## Execution waves

| Wave | Tasks | Gate |
| --- | --- | --- |
| 1 | T1 | red valid (NotImplementedError), recorded |
| 2 | T2 | T1 tests green; rcmc tests green |
| 3 | T3 | red valid (NotImplementedError / assertion, no import error), recorded |
| 4 | T4 | full `uv run pytest`, `lint-imports` green |
| 5 | T5, T6 | web checks green; SPEC grep |

## Done when

- `cd api && uv run pytest` → all pass (full suite, slow included).
- `cd api && uv run lint-imports && uv run ruff check && uv run ruff format --check` → clean.
- `cd web && pnpm lint && pnpm typecheck && pnpm test` → clean.
- `git diff --exit-code web/src/lib/api/openapi.json web/src/lib/api/schema.d.ts` after re-running the export → no diff (types regenerated and committed).
- Manual (user): S8.

## Closing

1. Re-run every Done-when command.
2. Write the plan to `docs/changes/backprojection/plan.md` (status approved → done) and delete `docs/changes/backprojection/stories.md`.
3. Post the done report and wait for the user's check (AGENTS.md, Git); then post the commit block.
4. Write the memory handoff for Plan 2 and a ready-to-paste prompt (new session per plan).

## Commit

```bash
git add api/src/sar_sim/primitives/processing/backprojection.py api/src/sar_sim/primitives/processing/rcmc.py \
  api/src/sar_sim/stages/backprojection.py api/src/sar_sim/stages/azimuth_correlation.py \
  api/src/sar_sim/stages/point_target_analysis_2d.py api/src/sar_sim/pipelines/backprojection.py \
  api/src/sar_sim/core/blocks.py api/src/sar_sim/core/catalog.py api/src/sar_sim/schemas/processing.py \
  api/src/sar_sim/routers/processing.py api/src/sar_sim/background/worker.py \
  api/src/sar_sim/model/chapters.py api/src/sar_sim/model/nodes.py docs/MODEL.md \
  api/tests/primitives/processing/test_backprojection.py api/tests/stages/test_backprojection.py \
  api/tests/pipelines/test_backprojection.py api/tests/routers/test_processing.py \
  api/tests/background/test_worker.py api/tests/core/test_blocks.py api/tests/routers/test_catalog.py \
  api/tests/core/test_catalog.py api/tests/model/test_graph.py api/tests/pipelines/test_rda.py \
  web/src/lib/api/openapi.json web/src/lib/api/schema.d.ts web/src/lib/processing/blocks.ts \
  web/src/lib/processing/blocks.test.ts web/src/components/processing/NodeViews.tsx \
  web/src/components/processing/BlockParamsForm.tsx web/src/components/processing/BackgroundBar.tsx \
  web/src/test/catalog.ts docs/SPEC.md docs/DECISIONS.md docs/changes/backprojection/plan.md
git commit -F - <<'EOF'
feat: add a time-domain back-projection processor

Add the Back-projection block and group (Range correlation ->
Back-projection): every pixel of the RDA grid sums the range-compressed
pulses of its exposure, read at the exact range with an 8-tap Kaiser
sinc and the carrier phase removed. No FFT is used, so it can be
compared with the RDA in image quality and running time.

region = targets computes patches around each target live; region =
full always runs as a background job, with the whole input matrix
handed to the block (new "matrix" chunk mode).
EOF
```
