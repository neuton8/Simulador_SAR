---
status: done
slug: real-raw-datasets
created: 2026-11-23
lane: feature
mode: classic
extras: []
---

# Plan: Real raw-data sets (HDF5 standard) and the ERS-1 scene in the Processing chain

## Context

The app only processes simulated point targets: the single source block `raw_data` (`api/src/sar_sim/stages/raw_data.py:945`) simulates echoes, and the router, worker and canvas assume it. The user has a real ERS-1 raw scene (`real_data_ERS1/`: two text files of 2048x2048 floats, 5-bit I/Q with DC removed, plus a Word note with PRF 1679.902 Hz, f_s 18.9624680 MHz, lambda 0.056666 m, T 37.12 us, B 15.5083 MHz, V 7120.7327 m/s, f_dc 490.51826 Hz, first-sample range 850931 m, L_a 12 m) and wants it as a real-data example, through a reproducible standard any future data set can be converted into. Approach: one HDF5 file per dataset (`/samples` complex64 + metadata attributes, format `sar-sim-raw/1`), written by one versioned converter script per source, copied into `SAR_SIM_DATASETS_DIR` on the API machine and listed by `GET /datasets`; a new source block `real_data(dataset)` beside `raw_data`, and a Source selector on the canvas's source node that applies the dataset like a preset.

## Review

### Assumptions

- A1: State of the art not surveyed (Web research unchecked): assumes HDF5 with flat root attributes is enough for later exchange with other SAR tools, without following an existing product spec (NISAR L0B, CEOS). Tasks: none.
- A2 [high]: the datasets folder defaults to `<repo>/data/datasets` (`SAR_SIM_DATASETS_DIR` overrides; compose mounts `./data/datasets:/datasets`), and `.gitignore` gains `data/` and `real_data_ERS1/`, because `tmp/` is the evictable cache and must not hold source data. Tasks: T1, T3, T6. Instead: `<repo>/datasets`.
- A3 [high]: `ProcessingOut` gains `dataset: str | None` (the dataset id, None for the simulated source) and returns `targets: []` and `noise_power: None` for a real source, instead of a second response model. Tasks: T5, T8, T9. Instead: a separate `RealProcessingOut` union.
- A4: with a real source the scenario keeps sending the current `targets` (RawDataParams requires 1..16) and the real block ignores them, so `RawDataParams` and the raw-data endpoints stay unchanged. Tasks: T4, T8.
- A5: besides PRF and f_s, altitude and look angle are also locked while a dataset is the source, because the back-projection grid shift uses `closest_approach_range(H, theta_l)`, which must stay equal to the dataset's mid-swath range. Tasks: T7, T8, T9. Instead: leave them editable.
- A6: a dataset without `altitude` gets look angle 20 deg and H = R_mid cos(20 deg) (the API's `look_angle` must be > 0, so the "theta_l = 0" fallback agreed in the interview is not possible); R_0 stays consistent either way. Tasks: T4.
- A7: `antenna_height` is an optional attribute, default 1.0 m (ERS-1 W_a = 1 m); the real block accepts any value. Tasks: T4, T6.
- A8: the real block's azimuth axis starts at pulse index 0 (`first_index = 0`); real data has no absolute along-track origin. Tasks: T4.
- A9: the web scenario storage key goes `sar-sim:scenario:v8` -> `v9` (Scenario gains `simulatedBackup`), with v8 added to the legacy keys. Tasks: T8.
- A10: one commit for the whole change (api + web), as AGENTS.md asks one commit per plan. Tasks: Commit.

### Files touched

- `api/pyproject.toml`, `api/uv.lock`: `h5py` dependency; `datasets` layer in the import-linter list.
- `api/src/sar_sim/primitives/geometry/real_data.py`: four primitives (pulse-centre near range, near-range sample index, squint from f_dc, look angle from range).
- `api/src/sar_sim/datasets/`: `__init__.py`, `format.py` (HDF5 read/write/validate), `store.py` (folder, listing, cache). (A2)
- `api/src/sar_sim/stages/real_data.py`: the `real_data` source block.
- `api/src/sar_sim/schemas/processing.py`, `api/src/sar_sim/schemas/datasets.py`: `RealDataNode`, request validation, `DatasetOut`, `ProcessingOut.dataset`. (A3)
- `api/src/sar_sim/routers/datasets.py`, `routers/processing.py`, `background/worker.py`, `main.py`: `GET /datasets`; source-independent extent in run/image/jobs and the worker.
- `api/src/sar_sim/model/chapters.py`, `docs/MODEL.md`: story of the new block.
- `api/scripts/datasets/convert_ers1_txt.py`: the ERS-1 converter.
- `api/tests/`: `primitives/geometry/test_real_data.py`, `datasets/test_format.py`, `datasets/test_store.py`, `stages/test_real_data.py`, `stages/test_real_data_ers1.py`, `routers/test_datasets.py`, `routers/test_processing_real_data.py`, `datasets/conftest.py`.
- `web/src/lib/api/openapi.json`, `web/src/lib/api/schema.d.ts`, `web/src/lib/api/client.ts`: regenerated types and aliases.
- `web/src/lib/datasets/`: `datasetScenario.ts` + test, `useDatasets.ts`.
- `web/src/lib/processing/blocks.ts`, `graph.ts`, `request.ts` (+ tests); `web/src/lib/scenario/scenarioStore.ts`. (A9)
- `web/src/components/processing/`: `NodeDetails.tsx`, `NodeViews.tsx`, `Palette.tsx`, new `DatasetPanel.tsx`; `web/src/components/params/ParameterPanel.tsx` (locks). (A5)
- `.gitignore`, `compose.yaml`, `README.md`. (A2)

### Risks

- The router and worker read `raw_data_grid(...)` in 6 places (`routers/processing.py:151,262,307`, `background/worker.py:181-196,303`); a missed one breaks background jobs for real data only. Mitigation: T5 replaces every call with one `source_extent()` helper and S2 runs BP full as a job.
- The ERS-1 slow tests need the converted file; CI never runs them. Mitigation: they skip with a clear reason, and Final verification runs them on the user's machine.
- S2.2's 0.9 correlation may not be met if RDA and BP outputs are misaligned in azimuth. Mitigation: T2 aligns rows by each output's `azimuth.first_index` before correlating; a miss is reported to the user, never loosened by an executor.
- Riskiest task: T5 router and worker, because it touches the live, image and background paths at once.

## User stories

### S1: The ERS-1 scene focuses with the plain RDA

Given the ERS-1 dataset converted into the datasets directory, when I pick Source = "ERS-1" on the Processing canvas and run the default graph (`real_data -> RDA`), then every node view (raw, range compressed, azimuth FFT, RCMC, azimuth compressed) renders and the final image shows a recognisable scene, visibly sharper than the raw view.

Validation: `uv run pytest -m slow tests/stages/test_real_data_ers1.py` (skips without the dataset) + manual: open the Processing tab, pick ERS-1, look at the final image.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 chirp sign | ERS-1 rows range-compressed with K = +B/T and K = -B/T | mean peak/mean of K>0 > that of K<0 (measured 3.55 vs 3.14) | property | strict inequality |
| S1.2 focusing | ERS-1, plain RDA | std/mean of the focused magnitude > std/mean of the raw magnitude | property | strict inequality |
| S1.3 checksum | ERS-1 `.h5` written by the converter | sha256 of the samples equals the value in the metadata and the README | property | exact |
| S1.4 Doppler centroid | dataset f_dc = 490.51826 Hz, V_r = 7120.7327 m/s, lambda = 0.056666 m | squint = asin(f_dc lambda / (2 V_r)) = 1.9518e-3 rad, and the app's f_etac from it = 490.51826 Hz | analytic | 1e-9 relative |
| S1.5 effective near range | R_near = 850931 m, T = 37.12e-6 s, reference = window start | R_near,eff = R_near - c T / 4 = 848 148.9 m (c = 299 792 458) | analytic | 1e-6 m |
| S1.6 look angle | H = 785 000 m, R_mid = R_near,eff + (N_r/2) c / (2 f_s) | theta_l = arccos(H / R_mid); closest_approach_range(H, theta_l) = R_mid | analytic | 1e-6 relative |

### S2: Back-projection focuses the real data

Given the ERS-1 dataset as the source, when I add a back-projection node with region `full` and run it as a background job, then it finishes and its image matches the RDA image of the same data.

Validation: `uv run pytest -m slow tests/stages/test_real_data_ers1.py::test_backprojection_matches_rda` (2048 pulses x 256 range columns crop) + manual: run BP full on the canvas and compare with the RDA view.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 BP focuses | ERS-1 crop, BP full | std/mean of BP magnitude > std/mean of raw magnitude | property | strict inequality |
| S2.2 BP agrees with RDA | ERS-1 crop, BP full and plain RDA | Pearson correlation of the two magnitudes (valid region) >= 0.9 | user | >= 0.9 |

### S3: A dataset round-trips through the standard format

Given a point target simulated by the `raw_data` source and written into the standard `.h5` format with matching metadata, when it is loaded back by the `real_data` source and processed, then the result equals processing the simulated source directly.

Validation: `uv run pytest tests/datasets/ tests/stages/test_real_data.py`

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 samples and axes | simulated grid written then loaded, reference = pulse centre | samples equal; range and azimuth `AxisState` (rate, first_index, num_time) equal | property | samples within float32 eps, axes exact |
| S3.2 RDA equivalence | same, through plain RDA | final image equals the RDA of the simulated source | property | max abs diff <= 1e-4 x max abs |
| S3.3 window-start reference | same echo delayed by T/2 in the file, reference = window start | the RDA peak lands in the same cell as S3.2 | property | same (row, col) |
| S3.4 BP equivalence | 256 x 256 grid, BP region full, both sources | images equal; peak at the target's expected cell | property | max abs diff <= 1e-4 x max abs; same cell |

### S4: Invalid datasets are rejected with a reason

Given files in the datasets directory, when `GET /datasets` is called, then valid datasets are listed with their metadata and invalid ones are listed as invalid with the reason; a processing request naming an invalid or unknown dataset fails with 422 and that reason.

Validation: `uv run pytest tests/datasets/test_store.py tests/routers/test_datasets.py`

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 wrong format version | `format = "sar-sim-raw/9"` | invalid, reason names the format version | property | exact match of the reason key |
| S4.2 missing field | no `prf` attribute | invalid, reason names `prf` | property | exact |
| S4.3 shape mismatch | `shape` attr differs from `/samples` | invalid, reason names the shape | property | exact |
| S4.4 checksum | samples altered after writing | invalid, reason names the sha256 | property | exact |
| S4.5 unknown id | request with `dataset = "nope"` | 422, "unknown dataset" | property | exact |

### S5: Target-only features refuse real data

Given a `real_data` source, when the graph has a point-target-analysis node or a back-projection node with region `targets`, then the API answers 422 with a reason, and the canvas palette shows PTA disabled with that reason and new BP nodes default to region `full`.

Validation: `uv run pytest tests/routers/test_processing_real_data.py` + `pnpm test` (graph rules) + manual: pick ERS-1 on the canvas, check the palette.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 PTA | real_data -> RDA -> pta | 422, "point-target analysis needs simulated targets" | property | exact |
| S5.2 BP targets | real_data -> backprojection(region=targets) | 422, reason names region targets | property | exact |
| S5.3 palette | web graph rules with a real source | PTA disabled with the reason; BP default region `full` | property | exact |

### S6: Picking a dataset fills the scenario and locks the acquisition fields

Given the Processing canvas with a simulated scenario, when I pick the ERS-1 source, then the scenario takes the dataset's values, PRF, f_s and near range are locked with a "from dataset ERS-1" badge, V_r, chirp sign, f_dc (squint), lambda and L_a stay editable, and picking Simulated again restores the previous scenario.

Validation: `pnpm test` (pure module that maps dataset metadata to a scenario and back) + manual: pick ERS-1, edit V_r by 2 % and see the defocus, switch back to Simulated.

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 mapping | ERS-1 metadata | prf 1679.902, f_s 18.962468e6, T 37.12e-6, K = +15.5083e6/37.12e-6, f_0 = c/0.056666, V 7120.7327, L_a 12, squint 1.9518e-3 rad, H 785e3 | user (data note) | 1e-9 relative |
| S6.2 locks | ERS-1 source active | prf, sampling_rate locked; velocity, chirp sign, squint, carrier, antenna length editable | user | exact |
| S6.3 restore | pick ERS-1 then Simulated | scenario equals the one before | property | deep equal |

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 1 | Success criterion | plain RDA focuses ERS-1 with all node views; user checks visually | reuses the existing chain; real-data teaching example | interview |
| 1b | Back-projection | BP region `full` runs as a background job and matches the RDA | `region="full"` already exists (`stages/backprojection.py:61`) | interview |
| 2 | On-disk format | one HDF5 file per dataset (B) | the interchange format other SAR tools expect; h5py 3.16 wheels on Python 3.14 | `decisions/01-dataset-format.md` |
| 3 | Insertion | versioned converter per source + copy into a folder on the API machine + `GET /datasets`; browser upload later | reproducibility lives in the converter; data stays where the code runs | interview |
| 4 | Parameters | dataset applies like a preset; acquisition values (PRF, f_s, near range) locked, processing values (V_r, K sign, f_dc, lambda, L_a) editable | wrong values on purpose show defocus | interview |
| 5 | Geometry | metadata `altitude` optional (ERS-1: 785 km); look angle = arccos(H/R_mid); R_near,eff = R_near - cT/4 for a window-start reference | the app's flat-Earth R_0 must equal the data's; a cT/4 offset gives ~1.4 rad azimuth phase error | interview |
| 6 | Git | no data in git; converter + tests + README with the expected sha256 | git versions code; third-party data licence unclear | interview |
| 7 | Tests | synthetic round trip in CI; validation cases; ERS-1 slow tests skipped without the file | CI runs without data | interview |
| 8 | UI scope | Source selector on the canvas source node only; other tabs stay simulated | criterion 1 lives on the canvas | interview |
| 9 | Target-only features | PTA and BP region `targets` refused (422, palette disabled); default real graph `real_data -> RDA` | no meaningless metrics or empty images | interview |
| - | Measured facts | chirp is up (K>0: peak/mean 3.55 vs 3.14); estimated f_dc 471.7 Hz vs note 490.5 Hz, no PRF ambiguity; samples 32 levels, DC removed | checked on the data | interview |

## Out of scope

- Browser upload (`POST /datasets`), because the data already lives on the API machine; it can sit on top of the same format later.
- Any data in git (raw or converted), because git versions code, not data.
- Real data in tabs other than Processing (Raw data, Link budget, Antenna, Story, Model), because the criteria live on the canvas.
- Squinted RDA and time-domain RDA as success criteria (they may run, not checked).
- Presum on real data.
- Doppler-centroid estimation from the data (the note value is used).
- Curved-Earth geometry.
- Converters for other sensors.

## Tolerances

Deterministic:

| Test | rtol | atol | Reason | Derivation |
| --- | --- | --- | --- | --- |
| `tests/primitives/geometry/test_real_data.py` (S1.4, S1.6) | 1e-9 | 0 | float error | a few float64 ops, ~1e-15 each |
| `tests/primitives/geometry/test_real_data.py::test_pulse_centre_near_range` (S1.5) | 0 | 1e-6 m | float error | 8.5e5 m x 2.2e-16 ~ 2e-10 m |
| `tests/stages/test_real_data.py` (S3.2, S3.4) | 1e-4 of max abs | 0 | float error | complex64 FFT chains, eps 6e-8 x log2(4096) x ~10 stages ~ 1e-5 |
| `web/src/lib/datasets/datasetScenario.test.ts` (S6.1) | 1e-9 | 0 | float error | unit conversions in float64 |

Monte Carlo: none.

## Conventions

- English only in code, comments, docs and UI. SI units in the API; angles in rad.
- Backend `api/` (Python, FastAPI, NumPy, `uv`, `ruff`, `pytest`); frontend `web/` (Next.js, TypeScript strict, pnpm, Vitest). In the agent shell pnpm needs nvm's Node 24 first on PATH: `export PATH="$HOME/.nvm/versions/node/$(ls $HOME/.nvm/versions/node | grep '^v24' | tail -1)/bin:$PATH"`.
- New primitives and stages follow `.claude/skills/primitive-function/SKILL.md`: validate inputs first (ValueError with a clear message), NumPy docstring, `@primitive(...)` with `equation` (LaTeX) and `symbols` legend, a mirrored pytest file.
- Import layers (`api/pyproject.toml` `[tool.importlinter]`): `openapi_export > main > routers > background > render > schemas | pipelines | model > stages > datasets > primitives > core`. The physics and `datasets` never import fastapi.
- A test taking 1 s or more gets `@pytest.mark.slow`.
- Commands: api `cd api && uv run ruff check && uv run ruff format --check && uv run lint-imports && uv run pytest -m "not slow"`; web `cd web && pnpm lint && pnpm typecheck && pnpm test`. OpenAPI types: `cd api && uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json && cd ../web && pnpm gen:api`. Model doc: `cd api && uv run python -m sar_sim.model.docs`.
- Executors never run `git add`, `git commit` or `git push`.
- Constants: `SPEED_OF_LIGHT` from `sar_sim.core.constants` (299 792 458 m/s).

### HDF5 format `sar-sim-raw/1` (shared by T1, T2, T4, T7)

File `<id>.h5`, `id` = file stem matching `^[a-z0-9][a-z0-9-]{0,63}$`.

- Dataset `/samples`: complex64, shape `(num_pulses, num_samples)` (rows = azimuth pulses, columns = range samples), chunks `(min(64, num_pulses), num_samples)`, `compression="gzip"`, `compression_opts=4`, `shuffle=True`.
- Root attributes (all required unless marked optional):

| Attribute | Type | Meaning |
| --- | --- | --- |
| `format` | str | exactly `"sar-sim-raw/1"` |
| `title`, `sensor`, `source`, `license`, `converter` | str | display and provenance (`converter` = repo path of the script) |
| `shape` | int[2] | must equal `/samples.shape` |
| `sha256` | str | hex sha256 of `np.ascontiguousarray(samples, dtype="<c8").tobytes()` |
| `prf` | float | Hz |
| `sampling_rate` | float | Hz |
| `wavelength` | float | m |
| `pulse_duration` | float | s |
| `chirp_bandwidth` | float | Hz |
| `chirp_sign` | int | +1 (up) or -1 (down) |
| `near_range` | float | m, slant range of column 0 |
| `near_range_ref` | str | `"window_start"` (echo of a target at R starts at 2R/c) or `"pulse_centre"` (centred on 2R/c, the simulator's convention) |
| `doppler_centroid` | float | Hz |
| `effective_velocity` | float | m/s |
| `antenna_length` | float | m |
| `antenna_height` | float, optional | m, default 1.0 |
| `altitude` | float, optional | m |

Validation reasons (the exact `reason` strings; `<x>` filled in): `format: expected sar-sim-raw/1, got <x>`, `missing attribute: <name>`, `shape: attribute <a> != samples <b>`, `sha256: mismatch`, `chirp_sign: must be +1 or -1`, `near_range_ref: must be window_start or pulse_centre`, `not an HDF5 file`.

## Tasks

### T1: API format, store and primitive tests with stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/pyproject.toml` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/uv.lock` (modify, by `uv add`)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/primitives/geometry/real_data.py` (create, stubs)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/datasets/__init__.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/datasets/format.py` (create, stubs)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/datasets/store.py` (create, stubs)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/primitives/geometry/test_real_data.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/datasets/__init__.py` (create, empty, only if sibling test dirs have one)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/datasets/conftest.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/datasets/test_format.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/datasets/test_store.py` (create)
- **Instructions**:
  1. `cd api && uv add "h5py>=3.16"`. In `[tool.importlinter]` layers insert `"datasets"` between `"stages"` and `"primitives"`; add `"sar_sim.datasets"` to `source_modules` of the "physics never imports the web framework" contract.
  2. Create `primitives/geometry/real_data.py` with four `@primitive` functions (same decorator, `Param` and docstring style as `primitives/geometry/azimuth.py:22-60`), bodies `raise NotImplementedError`:
     - `pulse_centre_near_range(near_range: float, pulse_duration: float) -> float`; equation `R_{0,pc} = R_{near} - \frac{c\,T}{4}`; symbols R_{0,pc} "slant range of column 0 under the pulse-centre convention (m)", R_{near} "slant range of column 0 at the receive-window start (m)", c "speed of light (m/s)", T "pulse duration (s)". Validates both > 0.
     - `near_range_sample_index(near_range: float, sampling_rate: float) -> int`; equation `m_0 = \mathrm{round}\!\left(\frac{2 R_{0,pc} f_s}{c}\right)`. Validates > 0.
     - `squint_from_doppler_centroid(doppler_centroid: float, velocity: float, wavelength: float) -> float`; equation `\theta_{r,c} = \arcsin\!\left(\frac{f_{\eta_c}\,\lambda}{2 V_r}\right)`; ValueError when `abs(f_dc*lambda/(2V)) > sin(pi/4)` (the Platform squint bound).
     - `look_angle_from_range(altitude: float, slant_range: float) -> float`; equation `\theta_l = \arccos\!\left(\frac{H}{R}\right)`; ValueError unless `0 < altitude < slant_range`.
  3. Create `datasets/format.py` (imports only numpy, h5py, stdlib, `sar_sim.core`), stubs raising `NotImplementedError`:
     ```python
     FORMAT = "sar-sim-raw/1"
     DATASET_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
     NearRangeRef = Literal["window_start", "pulse_centre"]

     @dataclass(frozen=True)
     class DatasetMeta:
         id: str; title: str; sensor: str; source: str; license: str; converter: str
         shape: tuple[int, int]; sha256: str
         prf: float; sampling_rate: float; wavelength: float; pulse_duration: float
         chirp_bandwidth: float; chirp_sign: int; near_range: float; near_range_ref: NearRangeRef
         doppler_centroid: float; effective_velocity: float; antenna_length: float
         antenna_height: float = 1.0; altitude: float | None = None

     class DatasetError(ValueError):
         """A file that is not a valid sar-sim-raw/1 dataset; str() is the reason."""

     def samples_sha256(samples: np.ndarray) -> str: ...
     def write_dataset(path: Path, samples: np.ndarray, meta: DatasetMeta) -> None:
         """Write /samples and the attributes; meta.sha256 and meta.shape are recomputed from samples."""
     def read_meta(path: Path, verify: bool = True) -> DatasetMeta:
         """Attributes of the file (raises DatasetError with the Conventions reason strings); verify=True also checks the sha256."""
     def read_samples(path: Path, rows: tuple[int, int] | None = None) -> np.ndarray:
         """complex64 rows [a, b) of /samples (all when None)."""
     ```
  4. Create `datasets/store.py`, stubs:
     ```python
     def datasets_dir() -> Path:
         """SAR_SIM_DATASETS_DIR, else <repo root>/data/datasets (four parents above this file, as background/store.py:data_dir)."""
     @dataclass(frozen=True)
     class DatasetEntry:
         id: str; path: Path; meta: DatasetMeta | None; reason: str | None  # exactly one of meta/reason set
     def list_datasets() -> list[DatasetEntry]:
         """Every *.h5 in datasets_dir(), sorted by id; invalid files carry the reason. Cached by (path, mtime_ns, size)."""
     def get_dataset(dataset_id: str) -> DatasetMeta:
         """Valid metadata of one dataset; ValueError("unknown dataset: <id>") or ValueError("invalid dataset <id>: <reason>")."""
     ```
  5. Write `tests/primitives/geometry/test_real_data.py` with these cases verbatim (docstrings cite the case IDs):
     - S1.4: `squint_from_doppler_centroid(490.51826, 7120.7327, 0.056666)` == `math.asin(490.51826*0.056666/(2*7120.7327))` (≈1.9518e-3) rtol 1e-9, and `doppler_centroid(7120.7327, <that squint>, 0.056666)` == 490.51826 rtol 1e-9 (`doppler_centroid` from `sar_sim.primitives.geometry.azimuth`).
     - S1.5: `pulse_centre_near_range(850931.0, 37.12e-6)` == `850931.0 - 299792458*37.12e-6/4` (848148.93...) atol 1e-6.
     - `near_range_sample_index(848148.93, 18.962468e6)` == `round(2*848148.93*18.962468e6/299792458)`.
     - S1.6: `m0 = near_range_sample_index(pulse_centre_near_range(850931.0, 37.12e-6), 18.962468e6)`; `r_mid = 299792458*(m0 + 1024)/(2*18.962468e6)`; `theta = look_angle_from_range(785e3, r_mid)`; `closest_approach_range(785e3, theta)` == r_mid rtol 1e-6 (`closest_approach_range` from `sar_sim.primitives.geometry.acquisition`).
     - Validation: each primitive raises ValueError on a non-positive input; `look_angle_from_range(9e5, 8e5)` raises.
  6. Write `tests/datasets/conftest.py` with a fixture `ers_like_meta()` returning a `DatasetMeta` with the ERS-1 values of the Context (id "demo", shape (8, 16), near_range_ref "window_start", altitude 785e3) and a fixture `samples()` = `(np.arange(128).reshape(8, 16) * (1 + 1j)).astype(np.complex64)`; and a fixture `datasets_root(tmp_path, monkeypatch)` setting `SAR_SIM_DATASETS_DIR` to `tmp_path` and clearing the store cache (call `store.list_datasets.cache_clear()` if it is an lru_cache, or the module's cache dict; document which in the stub).
  7. Write `tests/datasets/test_format.py`: S3.1 part one: write then `read_samples` equals the input exactly and `read_meta` equals the meta with `sha256 == samples_sha256(samples)` and `shape == (8, 16)`; `read_samples(path, (2, 5))` equals rows 2..4. S4.1-S4.4: edit attributes with `h5py.File(path, "r+")` after writing (`format = "sar-sim-raw/9"`, `del attrs["prf"]`, `attrs["shape"] = [9, 16]`, overwrite `samples[0, 0]`) and assert `DatasetError` with the reason strings of Conventions (`format: expected sar-sim-raw/1, got sar-sim-raw/9`, `missing attribute: prf`, `shape: attribute [9, 16] != samples (8, 16)` — assert with `startswith("shape:")` and `"9" in reason`, `sha256: mismatch`). A text file named `x.h5` gives `not an HDF5 file`.
  8. Write `tests/datasets/test_store.py`: with `datasets_root`, one valid `demo.h5` and one tampered `bad.h5` (sha mismatch): `list_datasets()` returns ids `["bad", "demo"]`, `bad` has `meta None` and `reason "sha256: mismatch"`, `demo` has meta and `reason None`; `get_dataset("nope")` raises ValueError `"unknown dataset: nope"`; `get_dataset("bad")` raises `"invalid dataset bad: sha256: mismatch"`; `datasets_dir()` with the env var unset ends with `data/datasets`.
- **Acceptance criteria**:
  - [ ] `uv run lint-imports` passes.
  - [ ] Every new test is collected and fails with `NotImplementedError` (no import or collection error).
- **Verify**: `cd api && uv run lint-imports && uv run pytest tests/primitives/geometry/test_real_data.py tests/datasets -q` → lint-imports OK; pytest shows only failures whose error is `NotImplementedError`, 0 errors.
- **Don't**:
  - Edit files not listed under Files.
  - Implement the stubs.
  - Run any code to obtain an expected value.

### T2: Real-data block, router and ERS-1 tests with stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/stages/real_data.py` (create, stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/schemas/processing.py` (modify: add `RealDataNode` to the node union only)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/stages/test_real_data.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/stages/test_real_data_ers1.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/routers/test_datasets.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/routers/test_processing_real_data.py` (create)
  - read: `api/src/sar_sim/stages/raw_data.py:945-1148`, `api/tests/stages/test_backprojection.py`, `api/tests/routers/test_processing.py`, `api/tests/scenes.py`, `api/tests/bodies.py`, `api/src/sar_sim/pipelines/rda.py`
- **Instructions**:
  1. Stub `stages/real_data.py`:
     ```python
     @block(name="real_data", title="Real data", category="source", produces=Domains("time", "time"),
            scenario=("platform", "chirp", "output_rows"), chunk="rows")
     @stage(name="real_data_source", title="Real data", params=[...], primitives=[pulse_centre_near_range, near_range_sample_index])
     def real_data_source(*, dataset: str, platform: Platform, chirp: Chirp, output_rows: tuple[int, int] | None = None) -> ProcessingData:
         """Samples of a stored dataset with its axes; checks that the scenario's PRF and f_s equal the dataset's."""
         raise NotImplementedError
     ```
     (copy the `@stage` usage from `raw_data.py:964`; params: `dataset`, `prf`, `sampling_rate`).
  2. In `schemas/processing.py` add `class RealDataNode(BaseModel, frozen=True): id: NodeId; block: Literal["real_data"]; input: None = None; dataset: Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")]` and add it to the `ProcessingNode` discriminated union. Nothing else.
  3. `tests/stages/test_real_data.py` (S3). Build a small scenario with one centred point target the way `tests/stages/test_backprojection.py` does (reuse its scene helper/fixture; choose `pulse_duration` and `sampling_rate` such that `T*f_s/2` is an integer, e.g. T = 2e-6 s, f_s = 50e6 Hz -> 50). Run `raw_data_source` -> `sim`. Write it with `write_dataset(tmp_path / "sim.h5", sim.data, meta)` where `meta.near_range = SPEED_OF_LIGHT * sim.range.first_index / (2 * f_s)`, `near_range_ref = "pulse_centre"`, prf/sampling_rate/wavelength/... from the scenario, `datasets_root` pointing at `tmp_path`. Load with `real_data_source(dataset="sim", platform=..., chirp=...)` -> `real`.
     - S3.1: `real.data` equals `sim.data` (atol = float32 eps x max abs); `real.range.rate`, `.first_index`, `.num_time` equal `sim.range`'s; `real.azimuth.rate == sim.azimuth.rate`, `real.azimuth.num_time == sim.azimuth.num_time`, `real.azimuth.first_index == 0`.
     - S3.2: run the plain RDA blocks (`pipelines/rda.py` order) on both, with `sim`'s azimuth `first_index` replaced by 0 (`dataclasses.replace`) so both start alike; final magnitudes: `max|a-b| <= 1e-4 * max|a|`.
     - S3.3: write `delayed = zeros_like(sim.data); delayed[:, d:] = sim.data[:, :-d]` with `d = T*f_s/2`, `near_range = SPEED_OF_LIGHT * sim.range.first_index / (2 f_s)`, `near_range_ref = "window_start"`; RDA argmax `(row, first_index + col)` equals S3.2's `(row, first_index + col)`.
     - S3.4 (`@pytest.mark.slow` if it takes >= 1 s): grid cropped to 256 x 256 around the target, `range_correlation` then `backprojection(region="full")` on both sources; `max|a-b| <= 1e-4 * max|a|`; argmax at the expected target cell (same check as the existing BP tests).
     - Mismatch: `real_data_source` with `platform.prf * 1.01` raises ValueError containing `"prf"`; with `sampling_rate * 1.01` raises containing `"sampling_rate"`.
  4. `tests/stages/test_real_data_ers1.py`, all `@pytest.mark.slow`, module-level `pytest.skip` (allow_module_level) unless `datasets_dir() / "ers1.h5"` exists. Scenario from the ERS-1 values (Context; squint = `squint_from_doppler_centroid(490.51826, 7120.7327, 0.056666)`, altitude 785e3, look angle = `look_angle_from_range(785e3, r_mid)` as in T1 step 5, K = +15.5083e6/37.12e-6).
     - S1.3: `read_meta(path).sha256 == samples_sha256(read_samples(path))`.
     - S1.1: rows 0..255 range-compressed by `range_compression` with K and with -K: mean over rows of (max |row| / mean |row|) over the valid columns `[0, 2048 - round(T f_s))` is larger for K>0.
     - S1.2: plain RDA on the whole scene; `std/mean` of the final magnitude > `std/mean` of `|raw|`.
     - S2 `test_backprojection_matches_rda`: range-compress the whole scene (`range_correlation`), crop columns 600..856 (keep `range.first_index + 600`, `col_offset` 0); (a) RDA from `azimuth_fft` onward on the crop, (b) `backprojection(region="full")` on the crop; align rows by each output's `azimuth.first_index`, take the overlap; S2.1 `std/mean(|bp|) > std/mean(|raw crop|)`; S2.2 `np.corrcoef(|bp|.ravel(), |rda|.ravel())[0, 1] >= 0.9`.
  5. `tests/routers/test_datasets.py` (S4, through the FastAPI TestClient like `tests/routers/test_processing.py`): `GET /datasets` with one valid and one tampered file returns `[{id: "bad", valid: false, reason: "sha256: mismatch", ...}, {id: "demo", valid: true, reason: null, title, sensor, shape, prf, sampling_rate, near_range, scenario: {...}}]` (field set of `DatasetOut` in T6).
  6. `tests/routers/test_processing_real_data.py` (S4.5, S5.1, S5.2): POST `/processing/run` with `{"id": "raw", "block": "real_data", "dataset": "nope"}` -> 422 whose detail contains `"unknown dataset: nope"`; with a valid `demo` dataset and a `point_target_analysis_2d` node -> 422 containing `"point-target analysis needs simulated targets"`; with `backprojection` region `targets` -> 422 containing `"region targets needs simulated targets"`; with the plain RDA graph -> 200, every node `done`, `dataset == "demo"`, `targets == []`.
- **Acceptance criteria**:
  - [ ] Every new test is collected; non-skipped ones fail with `NotImplementedError` or an assertion (404/200-vs-422 mismatch), none with an import error.
- **Verify**: `cd api && uv run pytest tests/stages/test_real_data.py tests/stages/test_real_data_ers1.py tests/routers/test_datasets.py tests/routers/test_processing_real_data.py -q` → failures/skips only, 0 errors.
- **Don't**:
  - Edit files not listed under Files.
  - Change `RawDataNode`, `RawDataParams` or any existing test.
  - Use any value produced by the code being written as an expected value.

### T3: Implement the primitives and the datasets package (green T1)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/primitives/geometry/real_data.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/datasets/format.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/datasets/store.py` (modify)
- **Instructions**:
  1. Implement the four primitives with the equations of T1 step 2 (`SPEED_OF_LIGHT` from `sar_sim.core.constants`; `near_range_sample_index` returns a Python `int`).
  2. Implement `format.py` with the HDF5 layout and the reason strings of Conventions. `write_dataset` writes to `path.with_suffix(".h5.tmp")` then `os.replace`. `read_meta` opens read-only, maps a missing optional attr to its default, returns `id = path.stem`; any `OSError` from `h5py.File` -> `DatasetError("not an HDF5 file")`.
  3. Implement `store.py`; cache `list_datasets` results in a module dict keyed by `(path, st_mtime_ns, st_size)`; expose `clear_cache()` and use it in the T1 fixture if the fixture expects it.
- **Acceptance criteria**:
  - [ ] All T1 tests pass.
- **Verify**: `cd api && uv run pytest tests/primitives/geometry/test_real_data.py tests/datasets -q && uv run ruff check && uv run ruff format --check && uv run lint-imports` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, with any tool, Bash included.
  - Loosen a tolerance.

### T4: The real_data source block, request validation and its model story

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T2, T3
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/stages/real_data.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/schemas/processing.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/schemas/datasets.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/model/chapters.py` (modify: `BLOCK_STORIES` entry)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/docs/MODEL.md` (regenerated)
  - wherever stages are imported for registration (find with `grep -rn "import sar_sim.stages.raw_data" api/src`): add `sar_sim.stages.real_data` beside it.
- **Instructions**:
  1. `real_data_source`: `meta = get_dataset(dataset)` (ValueError propagates); ValueError `f"prf {platform.prf} Hz differs from the dataset's {meta.prf} Hz"` unless `math.isclose(platform.prf, meta.prf, rel_tol=1e-9)`, same for `sampling_rate` vs `chirp.sampling_rate`. `r0 = meta.near_range if meta.near_range_ref == "pulse_centre" else pulse_centre_near_range(meta.near_range, meta.pulse_duration)`; `m0 = near_range_sample_index(r0, meta.sampling_rate)`. `a, b = output_rows or (0, num_pulses)`, validated like `raw_data.py:1083`. Return `ProcessingData(data=read_samples(path, (a, b)), azimuth=AxisState("time", meta.prf, 0, num_pulses, num_pulses), range=AxisState("time", meta.sampling_rate, m0, num_samples, num_samples), row_offset=a)`.
  2. `schemas/datasets.py`: `DatasetScenarioOut(BaseModel)` with `platform: Platform` (altitude, look_angle, squint, velocity, prf), `antenna: Antenna` (carrier_frequency = c/wavelength, antenna_length, antenna_height, beam_pattern "sinc2"), `chirp: Chirp` (pulse_duration, chirp_rate = chirp_sign * chirp_bandwidth / pulse_duration, sampling_rate); and `DatasetOut(BaseModel)`: `id, valid: bool, reason: str | None, title, sensor, source, license, shape: tuple[int, int] | None, prf, sampling_rate, near_range, near_range_ref, doppler_centroid: float | None, scenario: DatasetScenarioOut | None` (metadata fields None when invalid). `def dataset_out(entry: DatasetEntry) -> DatasetOut`: squint = `squint_from_doppler_centroid`; `m0` as in step 1; `r_mid = c * (m0 + num_samples // 2) / (2 f_s)`; with altitude: `look_angle = look_angle_from_range(altitude, r_mid)`; without: `look_angle = math.radians(20)`, `altitude = r_mid * cos(look_angle)`.
  3. `ProcessingRequest` model validator `_check_real_source` (after the existing `_check_noise`): when a node is `RealDataNode`: `get_dataset(node.dataset)` (its ValueError becomes the 422); any `point_target_analysis_2d` node -> `ValueError("point-target analysis needs simulated targets; remove it with a real data source.")`; any `BackprojectionNode` with `region == "targets"` -> `ValueError("Back-projection region targets needs simulated targets; use region full with a real data source.")`; prf/f_s mismatch as in step 1.
  4. Add a `BLOCK_STORIES["real_data"]` entry in `model/chapters.py`, modelled on the `raw_data` entry; register the block in a pipeline order if `build_model` requires it (read `model/chapters.py:435-470`). Run `uv run python -m sar_sim.model.docs`.
- **Acceptance criteria**:
  - [ ] `tests/stages/test_real_data.py` passes; `tests/routers/test_processing_real_data.py` 422 cases pass.
  - [ ] `uv run pytest tests/model` passes.
- **Verify**: `cd api && uv run pytest tests/stages/test_real_data.py tests/model -q && uv run lint-imports` → pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1 or T2, with any tool, Bash included.
  - Loosen a tolerance.
  - Touch `routers/` or `background/` (T5).

### T5: GET /datasets, source-independent router and worker, regenerated web types

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T4
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/routers/datasets.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/main.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/routers/processing.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/background/worker.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/schemas/processing.py` (modify: `ProcessingOut.dataset`, `SourceExtent` helper)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/api/openapi.json` (regenerated)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/api/schema.d.ts` (regenerated)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/api/client.ts` (modify: aliases `DatasetOut`, `DatasetScenarioOut`, `RealDataNode`)
- **Instructions**:
  1. `routers/datasets.py`: `router = APIRouter(prefix="/datasets", tags=["datasets"])`; `@router.get("", operation_id="list_datasets", response_model=list[DatasetOut])` returning `[dataset_out(e) for e in list_datasets()]`. Include it in `main.py` next to the others.
  2. In `schemas/processing.py` add `class SourceExtent(NamedTuple): first_pulse: int; num_pulses: int; first_sample: int; num_samples: int; noise_power: float | None; targets: list[RawTargetOut]; dataset: str | None` and `def source_extent(request: ProcessingRequest) -> SourceExtent`: for a `RawDataNode` source it is built from `raw_data_grid(**scenario_groups(request.scenario))` and `simulated_targets(grid)` (keep the `grid` reachable for the raw-only helpers); for a `RealDataNode` from `get_dataset` (first_pulse 0, first_sample = m0 as in T4, noise_power None, targets [], dataset id). Add `dataset: str | None = None` to `ProcessingOut`.
  3. In `routers/processing.py` replace every `raw_data_grid(...)` use (`run_processing`, `node_image`, `start_job`, `_raw_samples`, `_background_reason`, `_check_background_cap`, `_stored_results`) with `source_extent(request)`; `_source` returns `RawDataNode | RealDataNode`; presum is 1 for a real source; `_check_background_cap` skips `raw_output_rows` for a real source (the dataset size is fixed; check `num_pulses * num_samples <= limits.background_samples` instead, same error wording). Fill `ProcessingOut.dataset`.
  4. In `background/worker.py`: `run_job` uses `source_extent`; `_run_node`'s source branch (`parent_key is None`, lines ~181-196) uses `rows, cols = extent.num_pulses, extent.num_samples` for a real source (no `raw_output_rows`); `_store_views` writes `real.json` for `spec.block in ("raw_data", "real_data")`.
  5. Regenerate types (Conventions command) and add the aliases to `client.ts` like the existing ones.
- **Acceptance criteria**:
  - [ ] `tests/routers/test_datasets.py` and `tests/routers/test_processing_real_data.py` pass.
  - [ ] The whole quick suite passes (no regression on simulated runs or background jobs).
- **Verify**: `cd api && uv run pytest -m "not slow" -q && uv run lint-imports && uv run ruff check && uv run ruff format --check` → pass; `git diff --stat web/src/lib/api/` shows openapi.json, schema.d.ts, client.ts.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1 or T2, with any tool, Bash included.
  - Change the behaviour of simulated-source runs.

### T6: ERS-1 converter, git ignore, Docker mount and README

- **Model**: haiku
- **Agent**: principia:executor-fast
- **Depends on**: T3
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/scripts/datasets/convert_ers1_txt.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/.gitignore` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/compose.yaml` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/README.md` (modify)
- **Instructions**:
  1. Script, run as `cd api && uv run python scripts/datasets/convert_ers1_txt.py --real ../real_data_ERS1/raw_data_ers1_real.txt --imag ../real_data_ERS1/raw_data_ers1_imag.txt [--out <dir>]` (default `--out` = `datasets_dir()`): `np.loadtxt(..., dtype=np.float32)` both files, check each has 2048*2048 values (else exit 1 with a message), `samples = (re + 1j*im).reshape(2048, 2048).astype(np.complex64)` (row = one echo of 2048 consecutive values), `write_dataset(out / "ers1.h5", samples, DatasetMeta(id="ers1", title="ERS-1 raw scene (course data set)", sensor="ERS-1", source="ESA ERS-1 raw data distributed as a course data set (raw_data_ers1_real/imag.txt)", license="not redistributable; not part of this repository", converter="api/scripts/datasets/convert_ers1_txt.py", shape=(2048, 2048), sha256="", prf=1679.902, sampling_rate=18.9624680e6, wavelength=0.0566660, pulse_duration=37.12e-6, chirp_bandwidth=1.55083e7, chirp_sign=1, near_range=850931.0, near_range_ref="window_start", doppler_centroid=490.51826, effective_velocity=7120.7327, antenna_length=12.0, antenna_height=1.0, altitude=785e3))`, then print the path and `samples_sha256(samples)`. A module docstring states the source note's values and that the chirp sign +1 was checked on the data.
  2. `.gitignore`: add a "Real raw data (never in git)" block with `data/` and `real_data_ERS1/`.
  3. `compose.yaml`, api service: `SAR_SIM_DATASETS_DIR: /datasets` and volume `"./data/datasets:/datasets:ro"`.
  4. `README.md`: a "Real raw data" section: the `sar-sim-raw/1` HDF5 layout (the table of Conventions), how to convert ERS-1 (the command above), where the file goes (`data/datasets/`, `SAR_SIM_DATASETS_DIR`), that no data is versioned, and `Expected sha256 of ers1.h5 samples: <TO FILL>` (the orchestrator fills it after the user runs the converter).
- **Acceptance criteria**:
  - [ ] `uv run python scripts/datasets/convert_ers1_txt.py --help` exits 0.
  - [ ] `git check-ignore data/datasets/x.h5 real_data_ERS1/raw_data_ers1_real.txt` prints both paths.
- **Verify**: `cd api && uv run python scripts/datasets/convert_ers1_txt.py --help && uv run ruff check scripts && cd .. && git check-ignore data/datasets/x.h5 real_data_ERS1/raw_data_ers1_real.txt` → both paths printed.
- **Don't**:
  - Edit files not listed under Files.
  - Run the converter on the real data or commit/stage anything.

### T7: Web dataset mapping and graph-rule tests with stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T5
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/datasets/datasetScenario.ts` (create, stubs)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/datasets/datasetScenario.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/processing/graph.ts` (modify: stub exports only)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/processing/graph.test.ts` (modify: add tests)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/test/datasets.ts` (create: ERS-1 `DatasetOut` fixture)
- **Instructions**:
  1. `datasetScenario.ts` stubs (each `throw new Error("not implemented")`):
     ```ts
     export const LOCKED_FIELDS = { scene: ["prfHz", "altitudeKm", "lookAngleDeg"], signal: ["samplingRateMHz"] } as const;
     /** Scenario with the dataset's values applied; `simulatedBackup` holds the previous signal/scene/antenna. */
     export function applyDataset(scenario: Scenario, dataset: DatasetOut): Scenario;
     /** The scenario before applyDataset (from simulatedBackup), graph back to DEFAULT_GRAPH. */
     export function restoreSimulated(scenario: Scenario): Scenario;
     /** Field is locked because a dataset is the source. */
     export function isLocked(scenario: Scenario, group: "scene" | "signal", field: string): boolean;
     ```
  2. In `graph.ts` add stub exports `REAL_SOURCE_BLOCK = "real_data"`, `realDataGraph(dataset: string): ProcessingGraph`, `blockDisabledReason(graph: ProcessingGraph, block: BlockName): string | null`, `defaultParamsFor(graph: ProcessingGraph, block: BlockName)`.
  3. Fixture `web/src/test/datasets.ts`: an ERS-1 `DatasetOut` with `scenario.platform = {altitude: 785e3, look_angle: <Math.acos(785e3 / r_mid) with r_mid computed in the fixture as in the API: m0 = Math.round(2*(850931 - 299792458*37.12e-6/4)*18.962468e6/299792458); r_mid = 299792458*(m0+1024)/(2*18.962468e6)>, squint: Math.asin(490.51826*0.056666/(2*7120.7327)), velocity: 7120.7327, prf: 1679.902}`, `antenna = {carrier_frequency: 299792458/0.056666, antenna_length: 12, antenna_height: 1, beam_pattern: "sinc2"}`, `chirp = {pulse_duration: 37.12e-6, chirp_rate: 15.5083e6/37.12e-6, sampling_rate: 18.962468e6}`.
  4. Tests (S6.1-S6.3, S5.3), rtol 1e-9 via a helper `close(a, b)`:
     - S6.1: `applyDataset(defaultScenario, ers1)` -> `scene.prfHz` 1679.902, `signal.samplingRateMHz` 18.962468, `signal.pulseDurationUs` 37.12, `signal.chirpRateMHzPerUs` 15.5083/37.12, `antenna.carrierFrequencyGHz` 299792458/0.056666/1e9, `scene.velocityMps` 7120.7327, `antenna.antennaLengthM` 12, `scene.squintDeg` = rad->deg of the squint, `scene.altitudeKm` 785; and the source node is a `real_data` block with `dataset: "ers1"`.
     - S6.2: `isLocked(applied, "scene", "prfHz")`, `("signal","samplingRateMHz")`, `("scene","altitudeKm")`, `("scene","lookAngleDeg")` are true; `("scene","velocityMps")`, `("scene","squintDeg")`, `("signal","chirpRateMHzPerUs")`, `("signal","pulseDurationUs")` false; all false on `defaultScenario`.
     - S6.3: `restoreSimulated(applyDataset(s, ers1))` deep-equals `s` (with `s.graph` = `DEFAULT_GRAPH`).
     - S5.3: `blockDisabledReason(realDataGraph("ers1"), "point_target_analysis_2d")` === `"point-target analysis needs simulated targets"`; `null` for `"backprojection"` and for any block on `DEFAULT_GRAPH`; `defaultParamsFor(realDataGraph("ers1"), "backprojection").region === "full"`; on `DEFAULT_GRAPH` it equals `DEFAULT_PARAMS.backprojection`; `parseGraph(realDataGraph("ers1"))` round-trips (not `DEFAULT_GRAPH`).
- **Acceptance criteria**:
  - [ ] `pnpm typecheck` passes; the new tests fail with "not implemented".
- **Verify**: `cd web && pnpm typecheck && pnpm test -- --run src/lib/datasets src/lib/processing/graph.test.ts` → typecheck OK; only the new tests fail, with "not implemented".
- **Don't**:
  - Edit files not listed under Files.
  - Implement the stubs.

### T8: Web logic: dataset scenario, graph rules, storage key, request (green T7)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T7
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/datasets/datasetScenario.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/datasets/useDatasets.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/processing/graph.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/processing/blocks.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/processing/request.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/scenarioStore.ts` (modify)
- **Instructions**:
  1. `Scenario` gains `simulatedBackup: { signal; scene; antenna } | null` (default null); `STORAGE_KEY` -> `"sar-sim:scenario:v9"`, prepend `"sar-sim:scenario:v8"` to `LEGACY_KEYS` (a v8 scenario loads with `simulatedBackup: null`).
  2. `blocks.ts`: `SOURCE_BLOCKS: readonly BlockName[] = ["raw_data", "real_data"]`; `DEFAULT_PARAMS.real_data = { dataset: "" }`; keep `SOURCE_BLOCK` for the simulated default.
  3. `graph.ts`: `realDataGraph(dataset)` = source `{id: "raw", block "real_data", params {dataset}}` -> RDA group, no PTA; `parseGraph` accepts either source block at id `"raw"`; `blockDisabledReason` and `defaultParamsFor` per T7's tests.
  4. `datasetScenario.ts`: convert SI -> UI units with the existing `fromSI`/unit helpers of `lib/units` and `lib/scenario/*Params.ts` (the inverse of `toPlatformBody`, `toChirpBody`, `toAntennaBody`); `applyDataset` stores the backup only when `simulatedBackup` is null; `restoreSimulated` restores it, sets `graph = DEFAULT_GRAPH`, `simulatedBackup = null`.
  5. `request.ts`: the noise override applies only to `raw_data`; a `real_data` source passes `dataset` through.
  6. `useDatasets.ts`: a hook wrapping `useApiResult` (`web/src/lib/useApiResult.ts`) that GETs `/datasets` with the generated client.
- **Acceptance criteria**:
  - [ ] All T7 tests and the existing web tests pass.
- **Verify**: `cd web && pnpm lint && pnpm typecheck && pnpm test` → pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T7, with any tool, Bash included.
  - Disable `react-hooks/exhaustive-deps`.

### T9: Canvas UI: Source selector, dataset panel, locks, palette

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T8
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/DatasetPanel.tsx` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/NodeDetails.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/NodeViews.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/Palette.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/params/ParameterPanel.tsx` (modify)
- **Instructions**:
  1. Source node details (`NodeDetails.tsx`, where `raw_data` is special-cased at ~212/254/349): a "Source" `<select>` with `Simulated` and every `valid` dataset of `useDatasets()` (label `title`), invalid ones listed disabled with their `reason` as tooltip. Picking a dataset calls `applyDataset`; picking Simulated calls `restoreSimulated`. With a real source show `DatasetPanel` (sensor, source, license, shape, PRF, f_s, near range and its reference, f_dc) instead of TargetsTable and noise.
  2. `NodeViews.tsx`: treat `real_data` like `raw_data` for the real-part view.
  3. `Palette.tsx`: a block whose `blockDisabledReason(graph, block)` is non-null is disabled (not draggable) with the reason as `title`; new nodes take `defaultParamsFor(graph, block)`.
  4. `ParameterPanel.tsx`: a field for which `isLocked(scenario, group, field)` is true renders read-only with a small badge `from dataset <title>` (dark theme, existing badge/pill styles).
- **Acceptance criteria**:
  - [ ] `pnpm lint`, `pnpm typecheck`, `pnpm test` and `pnpm build` pass.
- **Verify**: `cd web && pnpm lint && pnpm typecheck && pnpm test && pnpm build` → pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit the tests of T7.
  - Show real data in tabs other than Processing.

## Execution waves

| Wave | Tasks (in parallel) | Gate before the next wave |
| --- | --- | --- |
| 1 | T1 | its red is valid (NotImplementedError only) and recorded in red.md |
| 2 | T2, T3 | T2's red valid and recorded; T3's Verify passes; T1's test hashes unchanged |
| 3 | T4, T6 | T4 and T6 Verify pass |
| 4 | T5 | full quick api suite passes; openapi regenerated |
| 5 | T7 | red valid and recorded |
| 6 | T8 | web checks pass |
| 7 | T9 | web checks + build pass |

## Final verification

- `cd api && uv run ruff check && uv run ruff format --check && uv run lint-imports && uv run pytest` → pass (ERS-1 tests skipped until the file exists).
- `cd web && pnpm lint && pnpm typecheck && pnpm test` → pass.
- The user runs the converter (T6 command); the orchestrator writes the printed sha256 into README.md, then `cd api && uv run pytest -m slow tests/stages/test_real_data_ers1.py` → S1.1-S1.3, S2 pass.
- Automated stories: S3 `uv run pytest tests/datasets tests/stages/test_real_data.py`; S4 `uv run pytest tests/datasets/test_store.py tests/routers/test_datasets.py`; S5 `uv run pytest tests/routers/test_processing_real_data.py` and `pnpm test`; S6 `pnpm test`.
- Manual checklist (the user, after `./dev.sh`):
  - [ ] S1: Processing tab, source node -> Source "ERS-1": every node view renders, the final image shows a recognisable scene, sharper than raw.
  - [ ] S2: add a Back-projection node (region full) after range correlation, run the background job: it finishes and looks like the RDA image.
  - [ ] S5: with ERS-1, PTA is greyed out in the palette with its reason.
  - [ ] S6: PRF, f_s, altitude and look angle show the "from dataset" badge and are read-only; change V_r by 2 % and see the defocus; switch back to Simulated and the previous scenario returns.

## Closing

1. Frozen tests unchanged: `grep '^sha256: ' docs/changes/real-raw-datasets/red.md | sed 's/^sha256: //' | sha256sum -c --quiet` → exit 0.
2. The manual checklist: the user answers ok on every line.
3. Set `status: done` in `docs/changes/real-raw-datasets/plan.md`.
4. Post the `## Commit` block for the user (AGENTS.md, Git); never run it.

## Implementer

Sonnet, high: a source block across api and web, with the canvas and background worker (the template's hardest row). Dispatch per `CLAUDE.md`.

## Commit

```bash
git add api/pyproject.toml api/uv.lock api/src/sar_sim/primitives/geometry/real_data.py api/src/sar_sim/datasets api/src/sar_sim/stages/real_data.py api/src/sar_sim/schemas/processing.py api/src/sar_sim/schemas/datasets.py api/src/sar_sim/routers/datasets.py api/src/sar_sim/routers/processing.py api/src/sar_sim/background/worker.py api/src/sar_sim/main.py api/src/sar_sim/model/chapters.py api/scripts/datasets/convert_ers1_txt.py api/tests/primitives/geometry/test_real_data.py api/tests/datasets api/tests/stages/test_real_data.py api/tests/stages/test_real_data_ers1.py api/tests/routers/test_datasets.py api/tests/routers/test_processing_real_data.py docs/MODEL.md web/src/lib/api/openapi.json web/src/lib/api/schema.d.ts web/src/lib/api/client.ts web/src/lib/datasets web/src/test/datasets.ts web/src/lib/processing/blocks.ts web/src/lib/processing/graph.ts web/src/lib/processing/graph.test.ts web/src/lib/processing/request.ts web/src/lib/scenario/scenarioStore.ts web/src/components/processing/DatasetPanel.tsx web/src/components/processing/NodeDetails.tsx web/src/components/processing/NodeViews.tsx web/src/components/processing/Palette.tsx web/src/components/params/ParameterPanel.tsx .gitignore compose.yaml README.md docs/changes/real-raw-datasets
git commit -F - <<'EOF'
feat: process real raw data sets, starting with an ERS-1 scene

Add the sar-sim-raw/1 standard: one HDF5 file per data set with the
complex64 samples and the radar parameters as attributes, written by a
versioned converter per source and listed by GET /datasets. A new
real_data source block feeds the stored samples to the processing
chain; picking a data set on the canvas applies its parameters like a
preset and locks the acquisition ones. The ERS-1 converter maps the
window-start near range to the simulator's pulse-centre convention.
No data is versioned.
EOF
```
