# Specify adopt: mapping

Every sentence of the old `docs/SPEC.md` and `docs/DECISIONS.md` has a row. Rows are added area by area.

## Index (`docs/SPEC.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:1 | `# SAR Simulator: specification` | Index title (kept) |
| docs/SPEC.md:3 | Source of truth for project decisions. | Index header, reworded to the template ("What the system does now. Why: ...") |
| docs/SPEC.md:3 | Read this before adding any feature. | AGENTS.md Conventions (already in its header line) |
| docs/SPEC.md:3 | Open questions live in `DECISIONS.md`. | Index header ("Why: `docs/DECISIONS.md`") |
| docs/SPEC.md:6 | A SAR (Synthetic Aperture Radar) simulator app. | Purpose |
| docs/SPEC.md:6 | The user builds the signal, defines the imaging area, and follows the processing chain to the final image. | Purpose (reworded with the antenna and canvas) |
| docs/SPEC.md:6 | Local-only research tool for now; it may later be sent to the advisor, so keep it deployable (configurable API URL, no hardcoded paths). | Purpose (deployability); "sent to the advisor": D-entry candidate (Deployment row) |
| docs/SPEC.md:9 | Backend: Python 3.14 (`api/.python-version`), FastAPI, NumPy/SciPy. | Constraints |
| docs/SPEC.md:9 | Tooling: `uv`, `ruff`, `pytest`. | AGENTS.md Conventions (already there) |
| docs/SPEC.md:10 | Frontend: Next.js (App Router), TypeScript strict, pnpm, Tailwind. Tooling: ESLint, `tsc`, Vitest. | Constraints (Next.js, TypeScript); tooling: AGENTS.md Conventions (already there) |
| docs/SPEC.md:11 | Language: English for UI text, code, identifiers, comments and docs. | AGENTS.md C-01 (already there) |
| (new) | Glossary entries | Glossary, drawn from the old spec's terms (Atomic design, Processing canvas, Raw data, Link budget, Background processing) |
| (new) | Success criteria | Success criteria, new: proposed from the measured values in SPEC.md:220, :179, :225 and DECISIONS.md "Backend performance"; kept only with the user's yes |
| (new) | Constraints: one API process, localStorage, SI, PNG + JSON, flat Earth | Constraints, drawn from SPEC.md:37, :39-40, :44, :24, :113 (those rows also map to their area) |

## Area APP (`docs/spec/app.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:14 | Dark only, with an ambient gradient background. | R-APP-01 |
| docs/SPEC.md:15 | Glass panels (navigation, stepper, parameter panels, cards) use `GlassPanel`, which runs `@avenra/liquid-glass` on an empty background layer | R-APP-02 ("stepper": Assumption (APP)) |
| docs/SPEC.md:15 | (refraction in Chromium via `backdrop-filter: url()`; blur + saturate fallback elsewhere) | R-APP-03 |
| docs/SPEC.md:15 | The library is loaded with a dynamic import inside an effect, so SSR never touches the DOM. | R-APP-04 |
| docs/SPEC.md:16 | System strip: a thin glass strip (`SystemStrip`) fixed at the very top of every page, above the nav pill. | R-APP-22 |
| docs/SPEC.md:16 | It shows the machine running the API (`local · <hostname>` when ... else `server · <hostname>`; | R-APP-23 |
| docs/SPEC.md:16 | hovering shows the API URL), | R-APP-24 |
| docs/SPEC.md:16 | its RAM (free of total, with a usage bar) and the memory the simulator uses (the API process and, while a job runs, the background worker), | R-APP-25 |
| docs/SPEC.md:16 | and its GPUs (name, integrated or discrete, VRAM used/total and utilization when the driver reports them; | R-APP-26 |
| docs/SPEC.md:16 | an integrated GPU reads "integrated, shares system RAM"; | R-APP-27 |
| docs/SPEC.md:16 | "none visible" without one). | R-APP-28 |
| docs/SPEC.md:16 | Polled every 5 s while the tab is visible. | R-APP-29 |
| docs/SPEC.md:16 | The simulator does not use the GPU; this is information only. | Assumption (APP) |
| docs/SPEC.md:17 | Plots follow a matplotlib-like style: viridis for dB magnitude (0 to -40 dB), gray for phase and the real part, | R-APP-06; "matplotlib-like": D-entry candidate (Plot style row) |
| docs/SPEC.md:17 | a colorbar beside every raster, | R-APP-07 |
| docs/SPEC.md:17 | axes in metres in time (slant range R = c tau/2, azimuth position x = V_r eta) and MHz/Hz in frequency. | R-APP-08 |
| docs/SPEC.md:18 | Plot canvases are opaque dark surfaces, never glass, so image contrast stays accurate. | R-APP-05; reason: D-entry candidate |
| docs/SPEC.md:18 | The Scene 3D view is an opaque canvas too (three.js through `@react-three/fiber` and `@react-three/drei`); | R-APP-05; libraries: D-entry candidate (Scene 3D view row) |
| docs/SPEC.md:18 | its label chips are small dark pills. | dropped (user said yes): false today, the 3D tags are plain text with a black text-shadow |
| docs/SPEC.md:21 | The beam-pattern stage returns small JSON grids (101 x 101 linear weights); | R-ANT (area ANT) |
| docs/SPEC.md:21 | processing nodes return a viridis dB-magnitude PNG data URL, and `POST /processing/image` any component and sample window of one node | R-PRC (area PRC) |
| docs/SPEC.md:22 | 1D stages return JSON profiles: complex data is split into real/imaginary parts, magnitude in dB or phase (radians, None outside the band). | R-API (area API) |
| docs/SPEC.md:23 | Custom Canvas + D3 (axes, zoom, overlays). | R-APP-09 |
| docs/SPEC.md:24 | The API returns colormapped PNGs plus small JSON profiles (spectra, cuts), not raw arrays. | Constraints (already there) |
| docs/SPEC.md:24 | An optional binary endpoint can be added later. | D-entry candidate (not done) |
| docs/SPEC.md:47-51 | Four workspaces: Signal, Antenna, Scene, Processing (with one-line descriptions) | R-APP-10; descriptions: Glossary (Workspace) and each area's intro |
| docs/SPEC.md:53 | Workspaces form a chain: each one designs its part of the one browser scenario, | Glossary (Workspace, Scenario) |
| docs/SPEC.md:53 | and later workspaces use it read-only with a link back to edit it. | R-APP-11 |
| docs/SPEC.md:55 | A "Model" glass pill fixed top right on every page opens `/model`, | R-APP-12 |
| docs/SPEC.md:55 | an informational page outside the workspace chain (see Equation model). | R-MDL (area MDL) |
| docs/SPEC.md:80 | Every "?" opens a centered glass help window (a modal dialog) over the dimmed page; | R-APP-14 |
| docs/SPEC.md:80 | a click outside it, Escape or its close button closes it. | R-APP-15 |
| docs/SPEC.md:222 | Implemented (Save PNG): a download button on every canvas card ... and on every plot card of the details panel | R-APP-16 |
| docs/SPEC.md:222 | (the full magnitude view, the analysis chip; a collapsed group saves its last block) | R-APP-20, R-APP-21 |
| docs/SPEC.md:222 | (magnitude, phase, real part as shown, zoom included; the analysis chip and the azimuth and range cuts over their visible x range) | R-APP-17, R-APP-21 |
| docs/SPEC.md:222 | The browser redraws the plot as a light 1920 × 1200 px figure (640 × 400 at 3×: white background, ...) and downloads it as sar-sim_<block>_... .png. | R-APP-17, R-APP-18 |
| docs/SPEC.md:222 | iTXt chunks carry Title, Software, Creation Time, Description, sar-sim:figure ... and sar-sim:request ... | R-APP-19 |
| code: web/src/app/page.tsx | `/` redirects to `/signal` | R-APP-13 (code-only, kept only with the user's yes) |

## Area API (`docs/spec/api.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:22 | 1D stages return JSON profiles: complex data is split into real/imaginary parts, magnitude in dB or phase (radians, None outside the band). | R-API-08 |
| docs/SPEC.md:27 | Endpoints: `GET /catalog` (primitives with equation + symbols, stages), `POST /stages/signal_design`, `POST /stages/point_target_analysis`, | R-API-01, R-API-15 |
| docs/SPEC.md:27 | `POST /stages/phase_error_analysis` (abs(QPE) > 2π is rejected with 422), | R-API-01; 422: R-PTA (area PTA) |
| docs/SPEC.md:27 | `POST /stages/scene_geometry` (beam including the nadir or rising above the horizon, or a pulse that leaves no receive window, is rejected with 422), | R-API-01; 422: R-SCN (area SCN) |
| docs/SPEC.md:27 | `POST /stages/antenna_pattern` (two-way beam pattern versus angle and on the ground; unknown `beam_pattern` is 422), | R-API-01; rest: R-ANT (area ANT) |
| docs/SPEC.md:27 | `POST /stages/antenna_design` (`AntennaDesignOut`: per plane the beamwidth, support, L, L_eq, ...; 422 like the antenna fields), | R-API-01; rest: R-ANT (area ANT) |
| docs/SPEC.md:27 | `POST /stages/link_budget` (`LinkBudgetOut`: the budget of a reference target ...; 422 like the other stages), | R-API-01; rest: R-LNK (area LNK) |
| docs/SPEC.md:27 | `POST /stages/raw_data_grid` (the `RawDataParams` scenario sized without computing a sample: ...; a scenario error is 422). | R-API-01; rest: R-TGT, R-RAW (areas TGT, RAW) |
| docs/SPEC.md:27 | Bodies are SI; | R-API-02 |
| docs/SPEC.md:27 | a pulse longer than 16384 samples is rejected (422). | R-API-06 |
| docs/SPEC.md:27 | Domain `ValueError`s also return 422 with `{"detail": str}`. | R-API-07 |
| docs/SPEC.md:28 | `RawDataParams` (the processing scenario) is `{platform, antenna, chirp, hardware, radiometry, targets, flight}`: ... | R-API-05 |
| docs/SPEC.md:29 | The stage requests use the same groups: `scene_geometry` ..., `antenna_pattern` ... (the PRF is not used), ... `link_budget` ... (`hardware` optional; the sampling rate is not used; `rcs` 1 m^2 by default), and the Signal stages ... | R-API-03, R-API-04; "PRF not used", "sampling rate not used", `rcs` default: R-ANT, R-LNK |
| docs/SPEC.md:30 | `POST /processing/run` ... | R-PRC, R-BG (areas PRC, BG) |
| docs/SPEC.md:31 | `POST /processing/image` ... | R-PRC, R-BG (areas PRC, BG) |
| docs/SPEC.md:32 | Background jobs: `POST /processing/jobs` ... | R-BG (area BG) |
| docs/SPEC.md:32 | POST, not DELETE, because CORS allows only GET and POST. | R-API-10 (GET and POST only); reason: D-entry candidate |
| docs/SPEC.md:33 | `GET /system` (`SystemOut`) returns the hostname, total and available RAM ..., the resident memory of the API process and of the running background worker (`/proc`) and its GPUs (`GpuOut`: ...). | R-API-13 |
| docs/SPEC.md:33 | GPUs come from `/sys/class/drm` (...), the `pci.ids` database (names) and `nvidia-smi` (...). | R-API-14 |
| docs/SPEC.md:33 | Read at each call, no cache. | R-API-13 |
| docs/SPEC.md:34 | `GET /catalog` primitives also carry `module`, `source` (...) and `arguments` (name, kind ..., `from_scenario`: ...). | R-API-15, R-API-16 |
| docs/SPEC.md:34 | Stages carry `module` and `source`. | R-API-17 |
| docs/SPEC.md:34 | `POST /primitives/{name}/evaluate` (`{arguments}` by name, SI) runs a primitive whose arguments are all numbers or bools (83 of 135) and returns `values` (...). | R-API-18; "83 of 135": dropped as a count that drifts (user said yes) |
| docs/SPEC.md:34 | An array argument, a non-integer or abs(n) > 1,000,000 int, a non-finite number, or an unknown or missing argument is 422; | R-API-19 |
| docs/SPEC.md:34 | an unknown primitive is 404. | R-API-20 |
| docs/SPEC.md:35 | CORS origins come from `SAR_SIM_CORS_ORIGINS` (comma-separated, default `http://localhost:3000`); | R-API-10 |
| docs/SPEC.md:35 | the web app reads `NEXT_PUBLIC_API_URL`. | R-API-11 |
| docs/SPEC.md:36 | Run: `./dev.sh` starts both (API :8000 with reload, web :3000; `API_PORT`/`WEB_PORT` override; Ctrl+C stops both). | R-API-26 (log prefixes and "either exits" from DECISIONS.md "Dev launcher") |
| docs/SPEC.md:36 | Separately: `cd api && uv run uvicorn sar_sim.main:app --port 8000`; `cd web && pnpm dev` (Node 24 via nvm, pnpm via corepack). | README.md |
| docs/SPEC.md:37 | Docker: `docker compose up --build` builds and runs production images: `api/Dockerfile` (python:3.14-slim, uv, one uvicorn worker) and `web/Dockerfile` (node:24-slim, Next `output: "standalone"`). | R-API-27; base images: README.md |
| docs/SPEC.md:37 | Ports bind to 127.0.0.1; `API_PORT`/`WEB_PORT` override as in `./dev.sh`. | R-API-27 |
| docs/SPEC.md:37 | `NEXT_PUBLIC_API_URL` is baked into the web bundle at build time, so a new `API_PORT` needs `--build`. | R-API-28 |
| docs/SPEC.md:37 | No hot reload: develop with `./dev.sh`. See `README.md`. | README.md |
| docs/SPEC.md:38 | `uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json` then `pnpm gen:api` regenerates the frontend types. | R-API-12; commands: README.md |
| docs/SPEC.md:39 | Stateless API. The browser holds the parameter set; each call carries params. | Constraints (already there); Glossary (Scenario) |
| docs/SPEC.md:40 | The browser holds one scenario (`web/src/lib/scenario/scenarioStore.ts`: ...), persisted in `localStorage` under `sar-sim:scenario:v8` | R-API-21, updated to the code's `v9` and its `simulatedBackup` field (`web/src/lib/scenario/scenarioStore.ts:51`; the old text is stale) |
| docs/SPEC.md:40 | (bump the suffix whenever `Scenario` changes shape; | Assumption (API) |
| docs/SPEC.md:40 | `v7`, ..., and `v2`, which had no targets, are read once when `v8` is missing, and `parseScenario` migrates the v5 scene fields into `antenna`). | R-API-22 (updated to `v9`, code: `web/src/lib/scenario/scenarioStore.ts:53`); per-version contents: D-entry candidate (Scenario storage row) |
| docs/SPEC.md:40 | A scenario or saved preset without `link` loads with `radiometry: normalized` and the default hardware, | R-API-23 |
| docs/SPEC.md:40 | and a target without `rcsDbsm` gets 10 dBsm. | R-API-24 |
| docs/SPEC.md:40 | Workspaces read it with `useScenario()`; | dropped (user said yes): implementation detail, the hook name |
| docs/SPEC.md:40 | invalid or missing stored values fall back to the defaults. | R-API-25 |
| docs/SPEC.md:41 | The API caches intermediates keyed by a hash of the params. | R-API-09 |
| docs/SPEC.md:42 | Scenarios are saved/loaded as JSON files (`api/scenarios/`). | dropped (user said yes): not implemented, `api/scenarios/` does not exist; D-entry candidate (not done) |
| docs/SPEC.md:43 | Frontend API types are generated from the FastAPI OpenAPI schema (openapi-typescript), not hand-written. | R-API-12; AGENTS.md C-13 |
| docs/SPEC.md:44 | Units are SI (Hz, s, m, m/s). | R-API-02; Constraints |
| docs/SPEC.md:44 | Presets: see Presets. | R-PRE (area PRE) |
| docs/SPEC.md:77 | Each primitive declares its LaTeX equation plus a symbol legend (and param names) in metadata, next to the Python function. | AGENTS.md C-11 (already there); served: R-API-15 |
| docs/SPEC.md:78 | A stage may also declare ordered `Step`s (title, text with inline math between `$` signs, optional display equation, primitives of the stage) next to its function. | R-API-17 |
| docs/SPEC.md:78 | `/catalog` serves them in `stages[].steps` | R-API-17 |
| docs/SPEC.md:78 | and the frontend shows them in a numbered step-by-step "?" (`StepsButton`, KaTeX), so the explanation lives with the code. | R-MDL (area MDL, equation display); reason: D-entry candidate (Stage steps row) |
| docs/SPEC.md:78 | The Raw data block has one (ten steps). | R-RAW (area RAW; the count there is twelve/thirteen) |
| docs/SPEC.md:79 | The API serves a catalog of this metadata. | R-API-15 |
| docs/SPEC.md:80 | The frontend renders it with KaTeX behind a small "?" button so the user can check that the math makes sense. | R-MDL (area MDL) |
| docs/SPEC.md:80 | Code and equation cannot drift apart because they live together. | D-entry candidate (reason) |
| docs/SPEC.md:81 | Primitives and Steps may cite their source in `reference` (e.g. `Handout eq. (5.8)`), served by `/catalog`. | R-API-15 |
| docs/SPEC.md:82 | Each entry of a "?" equation window whose primitive is a node of the equation model has a "Show in model" link ... | R-MDL (area MDL) |
| code: api/src/sar_sim/routers/datasets.py:11 | `GET /datasets` | R-API-01 (code-only, kept only with the user's yes); behaviour: R-DAT |

## Sections outside the areas

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:58 | Milestone 1: Signal + Scene + raw echo generation, plus the registry, catalog and "?" equation system. ... the later steps are placeholders because the 2D processing algorithm is undecided. | D-entry candidate (history; Processing algorithm row); stale ("placeholders"): dropped (user said yes) |
| docs/SPEC.md:61 | Milestone 2: The Processing canvas, in three tasks. T1 ..., T2 ..., T3 .... T3 is implemented. | D-entry candidate (history; Processing canvas row) |
| docs/SPEC.md:64 | Point targets, ideal chirp, stop-and-go model. | Constraints (point targets); R-RAW (stop-and-go, area RAW) |
| docs/SPEC.md:64 | Architecture must allow later extension to distributed scenes and motion errors; | D-entry candidate (Fidelity beyond point targets row) |
| docs/SPEC.md:64 | receiver noise is implemented (see Raw data). | R-RAW (area RAW) |
| docs/SPEC.md:272 | `pytest` validates code behavior (tests mirror `primitives/` and `stages/`). | AGENTS.md Conventions (already there) |
| docs/SPEC.md:272 | Tests of 1 s or more, or using a fixture that is, carry the `slow` marker; `uv run pytest -m "not slow"` is the quick loop, and a plain `uv run pytest` (CI) runs them all. | AGENTS.md C-17 and Commands (already there) |
| docs/SPEC.md:273 | Vitest (`web/vitest.config.mts`, Node environment, no globals) tests the pure modules of `web/src/lib/`: each `<module>.test.ts` sits beside its module, and `web/src/test/` holds the shared fixtures (...). `pnpm test` runs them once. | AGENTS.md C-16 and Commands (already there); config details: README.md |
| docs/SPEC.md:274 | CI (`.github/workflows/ci.yml`, GitHub Actions) runs on pushes to `master` and on pull requests: the `api` job (...) and the `web` job (..., and a check that `openapi.json` and `schema.d.ts` match the API). | README.md; D-entry candidate (Repository standards row) |
| docs/SPEC.md:275 | The user validates the app visually. | AGENTS.md Conventions (already there) |
| docs/SPEC.md:276 | Use the `primitive-function` skill to write primitives and their tests; the `docstring-test-generator` agent audits docstrings and fills missing tests. | AGENTS.md C-11 and Conventions (already there) |
| docs/SPEC.md:279 | Shared agent rules live in `AGENTS.md`, which Codex and Copilot read natively and Gemini CLI reads through `.gemini/settings.json`. `CLAUDE.md` imports it and adds Claude Code notes. Project skills live in `.claude/skills/`, and `.agents/skills` links to it for Codex and Gemini CLI. | AGENTS.md header and Conventions (already there); D-entry candidate (Agent harnesses row) |
| docs/SPEC.md:280 | Planning rules (...) live in `AGENTS.md`, Planning; the plan format in `PLANNING_TEMPLATE.md`. | AGENTS.md C-02 to C-06 (already there) |
| docs/SPEC.md:281 | Git is used. The user runs every `git add`, `git commit` and `git push`; ... Use the `conventional-commits` skill. | AGENTS.md C-07 to C-10 (already there); "denied in .claude/settings.json": CLAUDE.md (already there) |
| docs/SPEC.md:283-327 | Directory tree | README.md (the tree moves to the README's project-layout section) |

## Area SIG (`docs/spec/signal.md`)

Theory: `docs/theory/chirp-compression.md` (20 equations). Pipes inside a quoted text are written `\|`.

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:99 | `## Signal workspace` | Area heading (R-SIG intro) |
| docs/SPEC.md:100 | Inputs (SI): pulse duration `T` (s), signed chirp rate `K` (Hz/s), sampling rate `f_s` (Hz), | R-SIG-02 |
| docs/SPEC.md:100 | matched-filter design (`replica` or `analytic`), | R-SIG-03 |
| docs/SPEC.md:100 | matched-filter window (rectangular, Kaiser with roll-off beta, Hamming, Hann, Taylor; | R-SIG-03, R-SIG-04, R-SIG-05 |
| docs/SPEC.md:100 | applied on reception only, see Window placement in DECISIONS.md), | R-SIG-08; "Window placement" is already a DECISIONS.md row (D-entry candidate: link only) |
| docs/SPEC.md:100 | target delay, chip size, upsampling factor and the matched-filter chirp-rate error `ΔK/K` (%). | R-SIG-03 (target delay), R-SIG-06 (chip size, upsampling factor), R-SIG-07 (`ΔK/K`) |
| docs/SPEC.md:102 | Derived values: bandwidth `B = \|K\|T`, | R-SIG-13; theory candidate: docs/theory/chirp-compression.md eq. (10) |
| docs/SPEC.md:102 | time-bandwidth product `TBP = \|K\|T^2`, | R-SIG-14; theory candidate: docs/theory/chirp-compression.md eq. (11) |
| docs/SPEC.md:102 | oversampling ratio `alpha_os = f_s/(\|K\|T)`, | R-SIG-16; theory candidate: docs/theory/chirp-compression.md eq. (12) |
| docs/SPEC.md:102 | pulse samples `N_p`, FFT length `N_FFT`, | R-SIG-18, R-SIG-19; theory candidate: docs/theory/chirp-compression.md eq. (13), (14) (formulas taken from the primitives; the old spec names the values only) |
| docs/SPEC.md:102 | rectangular 3 dB resolution `0.886/(\|K\|T)`. | R-SIG-20; theory candidate: docs/theory/chirp-compression.md eq. (15) |
| docs/SPEC.md:104 | Outputs: the `signal_design` stage (chirp, phase, instantaneous frequency, window, DFT spectrum vs principle-of-stationary-phase spectrum) | R-SIG-21, R-SIG-22, R-SIG-23, R-SIG-24, R-SIG-25, R-SIG-26, R-SIG-27; theory candidate: docs/theory/chirp-compression.md eq. (6), (7), (8), (9) (formulas taken from the primitives) |
| docs/SPEC.md:104 | and the `point_target_analysis` stage (matched filter, compressed pulse, interpolated chip, IRW, IRW broadening gamma_w, PSLR, ISLR, peak position for geometric calibration, peak magnitude for radiometric calibration, peak phase). | R-PTA-01, R-PTA-02, R-PTA-03, R-PTA-04, R-PTA-05, R-PTA-06, R-PTA-07, R-PTA-08, R-PTA-09, R-PTA-10 (area PTA); the matched filter itself: R-SIG-28, R-SIG-29, R-SIG-30, R-SIG-31 |
| docs/SPEC.md:104 | the `phase_error_analysis` stage (`QPE = πΔK(T/2)^2`, | R-PTA-14 (area PTA); theory candidate: docs/theory/chirp-compression.md eq. (19) |
| docs/SPEC.md:104 | chip with QPE versus the ideal chip, | R-PTA-16 (area PTA) |
| docs/SPEC.md:104 | IRW broadening % relative to QPE = 0, PSLR, ISLR, | R-PTA-17, R-PTA-18, R-PTA-19, R-PTA-20 (area PTA) |
| docs/SPEC.md:104 | and their sweep over `\|QPE\| ∈ [0, max(0.8π, \|QPE\|)]` in 41 points signed like the QPE; | R-PTA-21 (area PTA) |
| docs/SPEC.md:104 | Cumming & Wong Fig. 3.14). | Source of docs/theory/chirp-compression.md eq. (19) (Source line, reference [CW]) |
| docs/SPEC.md:104 | The 2D metrics are used by the Point-target analysis block of the Processing canvas. | R-PTA-23, R-PTA-24, R-PTA-25, R-PTA-26, R-PTA-27, R-PTA-28, R-PTA-29, R-PTA-30, R-PTA-31, R-PTA-32, R-PTA-33, R-PTA-34, R-PTA-35, R-PTA-36, R-PTA-37 (area PTA); the block on the canvas: R-PRC (area PRC) |
| docs/SPEC.md:106 | UI hints: the stationary-phase spectrum is accurate for TBP > 100; | R-SIG-15; Assumption (SIG) |
| docs/SPEC.md:106 | alpha_os between 1.1 and 1.4 is typical and below 1 aliases. | R-SIG-17 (the badges "tight" and "oversampled" are completed from `web/src/components/params/DerivedValues.tsx:20`) |
| docs/SPEC.md:108 | Layout: the sidebar sections are Pulse, Compression (matched filter design, matched-filter window with its Kaiser or Taylor fields, target delay), Point-target analysis and Phase error. | R-SIG-01, R-SIG-03, R-SIG-04, R-SIG-05 |
| docs/SPEC.md:108 | The plots run chirp, phase, instantaneous frequency, spectrum magnitude and spectrum phase (the transmitted pulse), | R-SIG-39 |
| docs/SPEC.md:108 | then the matched-filter window w(t) ("Applied on reception; the echo is unweighted"), the compressed pulse and the point-target chip. | R-SIG-39 |
| docs/SPEC.md:110 | Each parameter section (Pulse, Compression, Point-target analysis, Phase error) and each derived-value card has a "?" that explains what it represents and does, with its default, badge thresholds and the plot that shows its effect | R-SIG-41 (sections), R-SIG-42 (cards) |
| docs/SPEC.md:110 | (`ExplainButton`, static text in `web/src/lib/help/signalHelp.ts`). | R-SIG-43; the names `ExplainButton` and the file path: dropped (user said yes): internal component and file names with no behaviour |
| docs/SPEC.md:251 | `rect(u) = 1` for `-1/2 <= u < 1/2`, else 0. | R-SIG-34; theory candidate: docs/theory/chirp-compression.md eq. (1) |
| docs/SPEC.md:251 | Every window and the chirp use the mask `(x >= -L/2) & (x < L/2)`. | R-SIG-34 |
| docs/SPEC.md:252 | Centered axes: `t_n = (n - N//2)/f_s`, `f_k = (k - N//2) f_s/N`; | R-SIG-35, R-SIG-36; theory candidate: docs/theory/chirp-compression.md eq. (2), (3) |
| docs/SPEC.md:252 | spectra are stored in fftshift order. | R-SIG-36 |
| docs/SPEC.md:253 | Fourier transforms use continuous scaling: `G = (1/f_s) fftshift(fft(ifftshift(g)))`, and the inverse multiplies by `f_s`. | R-SIG-37, R-SIG-38; theory candidate: docs/theory/chirp-compression.md eq. (4), (5) |
| docs/SPEC.md:253 | Replica-filter compression then equals the continuous convolution (peak = T for a rectangular window). | R-SIG-32, R-SIG-33; test-case candidate: docs/theory/chirp-compression.md (peak magnitude T) |
| docs/SPEC.md:254 | `replica` matched filter: `H = conj(FT{w s})`, centered replica, | R-SIG-28; theory candidate: docs/theory/chirp-compression.md eq. (16) |
| docs/SPEC.md:254 | target registers at its delay, peak phase 0. | R-SIG-29; test-case candidate: docs/theory/chirp-compression.md (peak phase 0) |
| docs/SPEC.md:255 | `analytic` matched filter: `H = W(f, \|K\|T) exp(j pi f^2/K)`; | R-SIG-30; theory candidate: docs/theory/chirp-compression.md eq. (17) |
| docs/SPEC.md:255 | peak phase is `+pi/4 sgn(K)` because the stationary-phase constant is not in `H`. | R-SIG-31 (the reason "because ..." goes to the theory doc's In words and Edge cases); test-case candidate: docs/theory/chirp-compression.md |
| docs/SPEC.md:256 | Axis transforms: `fourier_transform_axis` pads with zeros at the end of the axis, puts `t = 0` at index `floor(N/2)` of the padded line and rolls the output by `-k_c` so bin `k_c` sits at the middle; `inverse_fourier_transform_axis` undoes the roll and keeps the first `n` samples. Frequency bin `k` is at `(k + k_c - floor(N/2)) f_s/N`. | R-FOC (area FOC) |
| (new) | Defaults of the Signal form: T = 10 µs, K = 10 MHz/µs, f_s = 120 MHz, replica, Kaiser β = 2.5, Taylor n̄ = 4 and 30 dB, delay 0 ns, chip 32, upsampling 16, α = 2.8, ΔK/K = 0.2 % | R-SIG-09 (code-only, kept only with the user's yes); code: web/src/lib/scenario/signalParams.ts:30 |
| (new) | Chip size and upsampling factor are selects: 16/32/64/128 and 8/16/32 | R-SIG-10 (code-only, kept only with the user's yes); code: web/src/lib/scenario/signalParams.ts:50 |
| (new) | Signal stage limits: β 0 to 20, n̄ 1 to 20, Taylor level (0, 120] dB, unknown window | R-SIG-11 (code-only, kept only with the user's yes); code: api/src/sar_sim/schemas/signal.py:23 |
| (new) | On a failed request the workspace keeps the last valid result with the error; "Updating…" while loading | R-SIG-12 (code-only, kept only with the user's yes); code: web/src/components/signal/SignalWorkspace.tsx:143 |
| (new) | Plots of the phase error and the "Image quality parameters" table | R-SIG-40 (code-only, kept only with the user's yes); code: web/src/components/signal/SignalWorkspace.tsx:229 |

## Area PTA (`docs/spec/point-target-analysis.md`)

Theory: `docs/theory/point-target-analysis.md` (23 equations) and `docs/theory/chirp-compression.md` eq. (19), (20). The `POST /stages/phase_error_analysis` 422 of line 27 is R-PTA-15 (its mapping row exists in mapping.md). The 1D outputs listed in line 104 are mapped in mapping-SIG.md to R-PTA-01, R-PTA-02, R-PTA-03, R-PTA-04, R-PTA-05, R-PTA-06, R-PTA-07, R-PTA-08, R-PTA-09, R-PTA-10, R-PTA-11, R-PTA-12, R-PTA-13, R-PTA-14, R-PTA-15, R-PTA-16, R-PTA-17, R-PTA-18, R-PTA-19, R-PTA-20, R-PTA-21. Pipes inside a quoted text are written `\|`.

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:27 | `POST /stages/phase_error_analysis` (abs(QPE) > 2π is rejected with 422), | R-PTA-15 (row already in mapping.md) |
| docs/SPEC.md:104 | The 2D metrics are used by the Point-target analysis block of the Processing canvas. (row also in mapping-SIG.md, where line 104 is mapped as a whole) | R-PTA-27, R-PTA-28, R-PTA-29, R-PTA-30, R-PTA-31, R-PTA-32, R-PTA-34, R-PTA-35 (the 2D results listed by the block) |
| docs/SPEC.md:209 | With receiver noise on, the analysis view notes that PSLR and ISLR include the noise floor | R-PTA-47 |
| docs/SPEC.md:209 | and adds an Image SNR card (ideal, expected, measured, measured − expected, in dB; | R-PTA-48, R-PTA-49 |
| docs/SPEC.md:209 | a gap over 3 dB is amber). | R-PTA-50 |
| docs/SPEC.md:263 | 2D point-target analysis: peak searched within +/-32 samples of `(eta_ca, 2R_0/c)`; | R-PTA-23; theory candidate: docs/theory/point-target-analysis.md eq. (15) |
| docs/SPEC.md:263 | the chip is demodulated by `exp(-j 2 pi f_etac eta)` before the FFT interpolation; | R-PTA-24, R-PTA-25; theory candidate: docs/theory/point-target-analysis.md eq. (16), (2) |
| docs/SPEC.md:263 | chip axes in metres (`x = V_r eta`, `R = c tau/2`). | R-PTA-26; theory candidate: docs/theory/point-target-analysis.md eq. (17) |
| docs/SPEC.md:264 | Phase error: `H_e = H exp{-j QPE (2f/B)^2}`, | R-PTA-16; theory candidate: docs/theory/chirp-compression.md eq. (20) |
| docs/SPEC.md:264 | a first-order model of a filter with chirp rate K+ΔK; | Assumption (PTA); also an Assumption of docs/theory/chirp-compression.md |
| docs/SPEC.md:264 | metrics not measurable inside the chip are null. | R-PTA-22, R-PTA-36 (2D: code-only, kept only with the user's yes; code: api/src/sar_sim/stages/point_target_analysis_2d.py:120 `_metric`) |
| docs/SPEC.md:265 | Point-target analysis: 32-sample chip around the coarse peak, FFT zero-padding interpolation by 16. | R-PTA-02, R-PTA-25 (defaults); theory candidate: docs/theory/point-target-analysis.md eq. (1) |
| docs/SPEC.md:265 | PSLR main lobe is bounded by the first nulls. | R-PTA-06; theory candidate: docs/theory/point-target-analysis.md eq. (12) |
| docs/SPEC.md:265 | ISLR main lobe is `\|t - t_p\| <= 2.8 IRW / 2`; | R-PTA-07; theory candidate: docs/theory/point-target-analysis.md eq. (13) |
| docs/SPEC.md:265 | the 2D main lobe is the rectangle with the same rule per axis. | R-PTA-33; theory candidate: docs/theory/point-target-analysis.md eq. (14) |
| docs/SPEC.md:266 | Image SNR (Plan B2): `ProcessingData` carries `thermal_noise` (set by Raw data when `noise` is not `none`) | R-PTA-38; "Plan B2" is history: D-entry candidate (the Link budget plans row of DECISIONS.md) |
| docs/SPEC.md:266 | and `range_snr_loss` / `azimuth_snr_loss` (dB, set or added to by the range and azimuth compression blocks, matched filter or correlation, None before them), | R-PTA-39, R-PTA-40, R-PTA-41 |
| docs/SPEC.md:266 | saved in `axes.json`; | R-PTA-42 |
| docs/SPEC.md:266 | nodes stored before B2 load with False / None. | R-PTA-43 |
| docs/SPEC.md:267 | Loss `L = 10 log10((Σ a_k w_k)²/(M Σ w_k²))` over the window's support: | R-PTA-39, R-PTA-40; theory candidate: docs/theory/point-target-analysis.md eq. (21) |
| docs/SPEC.md:267 | range `a_k = 1` (pulse samples, replica; band bins, analytic); | R-PTA-39 |
| docs/SPEC.md:267 | azimuth `a_k = p_az²(θ_k − θ_rc)`, `sin θ_k = sin θ_rc + λ(f_k − f_ηc)/(2V_r)`, over the 3 dB Doppler band of the whole axis. | R-PTA-40; theory candidate: docs/theory/point-target-analysis.md eq. (22) |
| docs/SPEC.md:267 | Kaiser 2.5: `L_r` −0.3646 dB, `L_a` −1.6663 dB (rectangular −1.7766 dB, the beam taper alone). | test-case candidate: docs/theory/point-target-analysis.md |
| docs/SPEC.md:268 | Floor `N̂ = median\|s\|²/ln 2` over ±64 samples per axis around the coarse peak, without the rows and columns within 16 samples of the peak and of every other target's expected cell; | R-PTA-44; theory candidate: docs/theory/point-target-analysis.md eq. (19) |
| docs/SPEC.md:268 | `SNR_meas = 10 log10((\|h_p\|² − N̂)/N̂)`; | R-PTA-45; theory candidate: docs/theory/point-target-analysis.md eq. (20) |
| docs/SPEC.md:268 | null without `thermal_noise`, without a sample left or when `\|h_p\|² ≤ N̂`. | R-PTA-46 |
| docs/SPEC.md:268 | A global median would read 1 to 3.5 dB low, since the gate fits the targets. | D-entry candidate (why a local box); test-case candidate: docs/theory/point-target-analysis.md (Choices 1) |
| docs/SPEC.md:269 | Seed 1: X-band ideal 47.75, expected 45.72, measured 45.82 dB; ERS 27.36 / 25.33 / 25.78 dB. | test-case candidate: docs/theory/point-target-analysis.md |
| docs/SPEC.md:269 | Every preset is within 0.6 dB except the drone (11 dB low: its −71 dB RDA skirt sits above the noise in the box). | test-case candidate: docs/theory/point-target-analysis.md |
| docs/SPEC.md:269 | Not modelled: a cut aperture, the RCMC interpolation. | Assumption (PTA) |
| (new) | The 1D stage returns 422 when the chip holds no −3 dB crossing or no sidelobe on a side (`chip_size` too small) | R-PTA-11 (code-only, kept only with the user's yes); code: api/src/sar_sim/primitives/quality/metrics.py:39 |
| (new) | Stage limits: `chip_size` 8 to 128, `upsample_factor` 1 to 64, `main_lobe_factor` (0, 10], unknown `filter_design` | R-PTA-12 (code-only, kept only with the user's yes); code: api/src/sar_sim/schemas/signal.py:43 |
| (new) | A target whose expected position is outside the image or whose chip does not fit reports an error and no metrics | R-PTA-37 (code-only, kept only with the user's yes); code: api/src/sar_sim/stages/point_target_analysis_2d.py:186 |
| (new) | The Image SNR card shows "—" where the expected SNR or the gap cannot be computed | R-PTA-51 (code-only, kept only with the user's yes); code: web/src/components/processing/ImageSnrCard.tsx:11 |

## Area ANT (`docs/spec/antenna.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:138 | Beam pattern: the antenna (`sinc2` or `array`) is chosen in the Antenna workspace, which also hosts the Beam pattern card (moved from Scene). | R-ANT-05, R-ANT-51, R-ANT-72; "moved from Scene": D-entry candidate (history, Beam pattern display row, already in DECISIONS) |
| docs/SPEC.md:138 | The card shows a rotatable surface of the two-way weight `w(theta_az, theta_el)` (dB or linear) with azimuth and elevation cuts and the -6 dB / `theta_bw/2` marks. | R-ANT-72, R-ANT-73 |
| docs/SPEC.md:138 | It comes from `antenna_pattern`, which uses the same primitives as the raw data | R-ANT-74, R-ANT-43 |
| docs/SPEC.md:138 | (the stage still returns the ground grid, which the web app no longer draws). | R-ANT-41, R-ANT-76 |
| docs/SPEC.md:139 | Angles of a ground point `(x, y)` seen from the platform at absolute slow time `eta'`, in the frame of the footprint equations: `theta_az = arctan((x - V_r eta')/sqrt(H^2 + y^2)) - theta_rc`, `theta_el = arctan(y/H) - theta_l`. | R-ANT-41, R-TGT-32; theory candidate: docs/theory/scene-geometry.md eq. (29) |
| docs/SPEC.md:139 | The handout's (5.30), `theta = arctan(V_r (eta - eta_c)/R_0)`, is the small-angle form of `theta_az`; | theory candidate: docs/theory/scene-geometry.md eq. (30) |
| docs/SPEC.md:139 | the exact form is used so the Beam pattern card and the echo agree. | theory candidate: docs/theory/scene-geometry.md (Choices); reason: D-entry candidate |
| docs/SPEC.md:140 | One-way pattern (5.26): `p(theta) = sinc(0.886 theta/theta_bw)` inside its main lobe, 0 from the first null `theta_s = theta_bw/0.886 (= lambda/D)` outwards. | R-ANT-07, R-ANT-08; theory candidate: docs/theory/antenna-pattern.md eq. (1) and eq. (2) |
| docs/SPEC.md:140 | Two-way weight (5.27 per plane): `w = p_az^2 p_el^2`, 1 at the beam centre and 0.5 at `+/- theta_bw/2` in a plane. | R-ANT-09, R-ANT-10; theory candidate: docs/theory/antenna-pattern.md eq. (3); test-case candidate: docs/theory/antenna-pattern.md |
| docs/SPEC.md:140 | The elevation pattern is by analogy with the elevation beamwidth (the handout has none). | R-ANT-08; Assumption (ANT); theory candidate: docs/theory/antenna-pattern.md (Assumptions); reason: D-entry candidate (Scene pointing and beam row, already in DECISIONS) |
| docs/SPEC.md:141 | `beam_pattern` is `sinc2 \| array` on every stage that has the antenna (`scene_geometry`, `antenna_pattern`, `antenna_design`, `raw_data*`, `azimuth_compression`, `point_target_analysis_2d`); | R-ANT-05 |
| docs/SPEC.md:141 | `array` needs the `array` design (see Antenna). | R-ANT-31 |
| docs/SPEC.md:142 | Plug-in rule: a new pattern is one `PlaneBeam` branch in `plane_beam`, `evaluate_plane` and `full_plane_pattern`, plus one `BeamPatternName` value. | D-entry candidate (design rule, already in DECISIONS Beam pattern row); function and type names: dropped (user said yes): internal names with no behaviour |
| docs/SPEC.md:143 | Defaults: `theta_s,az = 0.0318928 rad (1.827 deg)`, `theta_s,el = 0.1328867 rad (7.614 deg)`; | test-case candidate: docs/theory/antenna-pattern.md; test-case candidate: docs/theory/scene-geometry.md |
| docs/SPEC.md:143 | allowed `Delta y` from `-4534.6` to `+6345.4 m` (near/far ground range `23 704.5 / 34 584.5 m`); | test-case candidate: docs/theory/scene-geometry.md |
| docs/SPEC.md:143 | a target at `Delta y = 1000 m` has elevation weight `p_el^2 = 0.978449`. | test-case candidate: docs/theory/antenna-pattern.md; test-case candidate: docs/theory/scene-geometry.md |
| docs/SPEC.md:145 | `## Antenna (phased array)` | Area title (R-ANT, "Antenna") |
| docs/SPEC.md:146 | API only for now; the web tab is Plan 2 (pending). | dropped (user said yes): false today, the Antenna workspace (web tab) is implemented |
| docs/SPEC.md:146 | `beam_pattern: "array"` plus `array` replaces the ideal aperture `L_a x W_a` by a separable planar phased array of `N_az x N_el` elements with real weights `a_m b_n`, so `p = p_az(theta_az) p_el(theta_el)`. | R-ANT-11 |
| docs/SPEC.md:146 | Every request without `array` (`sinc2`) gives the same results as before. | R-ANT-05 (`sinc2` default); "same results as before": D-entry candidate (backward compatibility, history) |
| docs/SPEC.md:147 | Model: element positions `x_m = (m - (N-1)/2) d`, aperture `L = N d`. | R-ANT-12; theory candidate: docs/theory/antenna-pattern.md eq. (4) and eq. (5) |
| docs/SPEC.md:147 | Taper weights `a_m` (max 1): uniform, taylor (sidelobe level, nbar), chebyshev (sidelobe level), kaiser (beta), hamming, hann (the window families evaluate `evaluate_window` at `x_m` with support `L`), or custom (explicit weights >= 0). | R-ANT-13, R-ANT-15, R-ANT-16; theory candidate: docs/theory/antenna-pattern.md eq. (6) and eq. (7); `evaluate_window`: dropped (user said yes): internal function name with no behaviour |
| docs/SPEC.md:147 | `u = sin(theta)`, `AF(u) = sum a_m exp(j 2 pi x_m u/lambda) / sum a_m`, | R-ANT-17; theory candidate: docs/theory/antenna-pattern.md eq. (8) |
| docs/SPEC.md:147 | element factor of a uniform element of width `d`, `EF(u) = sinc(d u/lambda)`, | R-ANT-18; theory candidate: docs/theory/antenna-pattern.md eq. (9) |
| docs/SPEC.md:147 | one-way `p(theta) = abs(AF(sin theta) EF(sin theta))`. | R-ANT-19; theory candidate: docs/theory/antenna-pattern.md eq. (10) |
| docs/SPEC.md:147 | A uniform array equals the continuous aperture `sinc(N d sin(theta)/lambda)` exactly. | R-ANT-20 |
| docs/SPEC.md:147 | The weights are real, so `abs(AF)` is symmetric and the beam stays centred on `(theta_l, theta_rc)` (no electronic steering). | R-ANT-21; theory candidate: docs/theory/antenna-pattern.md (Assumptions) |
| docs/SPEC.md:147 | Same array on transmit and receive: `w = p^2` per plane. | R-ANT-22; theory candidate: docs/theory/antenna-pattern.md (Assumptions) |
| docs/SPEC.md:148 | Measured beam: `theta_3dB = 2 arcsin(u_3)` with `p(arcsin u_3) = 1/sqrt(2)`, | R-ANT-23; theory candidate: docs/theory/antenna-pattern.md eq. (11) |
| docs/SPEC.md:148 | and `theta_s = arcsin(u_0)` with `u_0` the first local minimum of `p` for `u > 0`. | R-ANT-24; theory candidate: docs/theory/antenna-pattern.md eq. (12) |
| docs/SPEC.md:148 | The echo keeps the main lobe only: `p(theta)` for `abs(theta) < theta_s`, else 0; | R-ANT-25; theory candidate: docs/theory/antenna-pattern.md eq. (13) |
| docs/SPEC.md:148 | the sidelobes appear only in the cuts of `antenna_design`. | R-ANT-26 |
| docs/SPEC.md:149 | Equivalent length: `L_eq = 0.886 lambda/theta_3dB` (`L_eq = L` for `sinc2`). | R-ANT-27; theory candidate: docs/theory/antenna-pattern.md eq. (14) |
| docs/SPEC.md:149 | Footprint and near/far edges, the target band, the Doppler bandwidth, `T_a`, `L_s`, `rho_a = L_eq/2`, the azimuth-compression window and the Point-target analysis `rho_a` all follow the measured `theta_3dB` (stages pass `L_eq` where they passed `antenna_length`), | R-ANT-28, R-ANT-29; azimuth-compression window: R-FOC (area FOC); Point-target analysis `rho_a`: R-PTA (area PTA); "stages pass `L_eq`": dropped (user said yes): internal wiring with no separate behaviour |
| docs/SPEC.md:149 | and the simulated main lobe ends at the measured `theta_s`. | R-ANT-25 |
| docs/SPEC.md:150 | A taper widens the beam: larger footprint, larger Doppler bandwidth and finer `rho_a = L_eq/2` (Taylor 30 dB: 0.394 m), lower azimuth oversampling. | R-ANT-28, R-ANT-29 (consequences of the measured beam); test-case candidate: docs/theory/antenna-pattern.md (0.394 m) |
| docs/SPEC.md:151 | Sanity values (default X-band, lambda = 0.0318928 m, N = 64, d = 1/64 m): uniform `theta_3dB = 0.028255 rad` (sinc2 0.028257); Taylor (nbar 4, 30 dB) `theta_3dB = 0.035868 rad` (x1.269), `theta_s = 0.048148 rad`, PSLR -30.30 dB; Chebyshev 30 dB `theta_3dB = 0.034214 rad`, PSLR -30.01 dB. | test-case candidate: docs/theory/antenna-pattern.md |
| docs/SPEC.md:152 | 422 rules: `array` exactly when `beam_pattern` is `array`; | R-ANT-31 |
| docs/SPEC.md:152 | in array mode `antenna_length`/`antenna_height` must equal `N d` of their plane (rel 1e-9); | R-ANT-32 |
| docs/SPEC.md:152 | at most 1024 elements per plane; | R-ANT-33 |
| docs/SPEC.md:152 | `weights` exactly when the taper is `custom`, `N` values >= 0 with one > 0; | R-ANT-34, R-ANT-35 |
| docs/SPEC.md:152 | a pattern with no minimum before 90 deg, or that never drops 3 dB before its first minimum, is rejected ("increase the aperture `num_elements * spacing`"). | R-ANT-36, R-ANT-37; theory candidate: docs/theory/antenna-pattern.md (Edge cases) |
| docs/SPEC.md:153 | Grating lobes (`d >= lambda`) are allowed: `antenna_design` lists their angles `arcsin(k lambda/d)`, they are not simulated. | R-ANT-38; theory candidate: docs/theory/antenna-pattern.md eq. (19) |
| docs/SPEC.md:153 | Directivity uses the aperture formula `4 pi L W eta_az eta_el/lambda^2` with the taper efficiency `eta = (sum a)^2/(N sum a^2)` (information only). | R-ANT-39; theory candidate: docs/theory/antenna-pattern.md eq. (18) and eq. (17) |
| docs/SPEC.md:154 | Web tab: see Antenna workspace below. | dropped (user said yes): cross-reference with no behaviour |
| docs/SPEC.md:156 | `## Antenna workspace` | Area title (section of R-ANT) |
| docs/SPEC.md:157 | The second workspace (Signal -> Antenna -> Scene -> Processing) owns the carrier and the antenna; Scene and Processing read them from the scenario part `antenna` (`web/src/lib/scenario/antennaParams.ts`). | R-ANT-50; order of workspaces: R-APP-10 (area APP); file path: dropped (user said yes): internal path with no behaviour |
| docs/SPEC.md:157 | Layout: a sidebar plus two plane columns, Azimuth \| Elevation; below them the directivity row with the grating-lobe warning, then the two-way 3D Beam pattern card in full width. | R-ANT-51 |
| docs/SPEC.md:158 | Sidebar (each section has a "?", static text in `web/src/lib/help/antennaHelp.ts`): | R-ANT-52; file path: dropped (user said yes): internal path with no behaviour |
| docs/SPEC.md:158 | Carrier `f_0` (GHz) with the `lambda` it gives; | R-ANT-53 |
| docs/SPEC.md:158 | Mode, two pills (Ideal aperture (sinc^2), Phased array) and, in array mode, "Match ideal aperture"; | R-ANT-54 |
| docs/SPEC.md:158 | Aperture (ideal): `L_a` (azimuth) and `W_a` (elevation) in m; | R-ANT-55 |
| docs/SPEC.md:158 | Azimuth array and Elevation array (array): elements `N` (integer, 1 to 1024), spacing `d` (mm), the line `L = N d` and `d/lambda`, and the taper (uniform, Taylor, Chebyshev, Kaiser, Hamming, Hann, Custom) with its own fields: Taylor n-bar and sidelobe level (dB), Chebyshev sidelobe level, Kaiser beta. | R-ANT-56, R-ANT-57, R-ANT-58 |
| docs/SPEC.md:158 | Custom shows no extra field: its weights are edited on the plane card. | R-ANT-58 |
| docs/SPEC.md:159 | Each mode keeps its own values. | R-ANT-59 |
| docs/SPEC.md:159 | The default array, 64 x 15.625 mm in azimuth and 15 x 16 mm in elevation, matches the default ideal aperture. | R-ANT-60 |
| docs/SPEC.md:159 | "Match ideal aperture" sets `N = round(2 L/lambda)` (1 to 1024) and `d = L/N` in both planes. | R-ANT-61; theory candidate: docs/theory/antenna-pattern.md eq. (20) |
| docs/SPEC.md:160 | Plane card (from `antenna_design`): the element weights `a_m` as bars with a hover readout, editable (see Custom weights) (array only); | R-ANT-63, R-ANT-79 |
| docs/SPEC.md:160 | the one-way cut `p(theta)` over +/-90 deg in dB (-60..0) with the -3 dB and PSL lines and the first-null `+/-theta_s` and grating-lobe marks; | R-ANT-64 |
| docs/SPEC.md:160 | a zoom of the main lobe (-40..0 dB) with `+/-theta_3dB/2` and `+/-theta_s`; | R-ANT-65 |
| docs/SPEC.md:160 | and the metrics theta_3dB, first null, null-to-null, `L`, `L_eq`, `d/lambda` with a badge (amber "grating lobes", green "< 1"; array only), PSLR, ISLR and the taper efficiency (array only), each with a "?". | R-ANT-66, R-ANT-67 |
| docs/SPEC.md:160 | In Ideal mode the cuts show the full sinc cut (-13.26 dB sidelobes) and no weights chart. | R-ANT-68; test-case candidate: docs/theory/antenna-pattern.md (-13.26 dB) |
| docs/SPEC.md:160 | Angles are in degrees. | R-ANT-69 |
| docs/SPEC.md:161 | Directivity `D` in dBi (aperture formula, information only). | R-ANT-70 |
| docs/SPEC.md:161 | When a plane has grating lobes an amber line lists their angles and says they are not simulated. | R-ANT-71 |
| docs/SPEC.md:162 | The Beam pattern card uses `antenna_pattern` with Scene's platform and pointing values; | R-ANT-74 |
| docs/SPEC.md:162 | a Scene error shows only on that card. | R-ANT-75 |
| docs/SPEC.md:162 | Scene shows the antenna read-only; | R-SCN-08 (area SCN) |
| docs/SPEC.md:162 | the Processing Raw data node reads e.g. "Phased array 64 x 15 (Taylor -30 dB, n-bar 4 / Taylor -30 dB, n-bar 4)". | R-ANT-78 |
| docs/SPEC.md:163 | Custom weights: the bars of each array plane card are an editor. | R-ANT-79 |
| docs/SPEC.md:163 | Dragging across them paints the weights (clamped to [0, 1], saved on release; | R-ANT-79 |
| docs/SPEC.md:163 | a stroke that would leave every weight at 0 is discarded with an amber note). | R-ANT-80 |
| docs/SPEC.md:163 | Mirror (on by default, per card, not saved) makes bar `N-1-m` take the value of bar `m`. | R-ANT-81 |
| docs/SPEC.md:163 | Dragging the bars of a formula taper, or picking Custom in the Taper select, starts from the shown weights of that taper (all ones when they are not loaded for this `N`) and makes the formula taper the Reset target. | R-ANT-82 |
| docs/SPEC.md:163 | "Reset to <taper>" and picking another taper in the select discard the painted weights. | R-ANT-83 |
| docs/SPEC.md:163 | Copy puts the shown weights on the clipboard as `0.1234, 0.5000, ...` (4 decimals, any taper); | R-ANT-84 |
| docs/SPEC.md:163 | without a clipboard (API host over plain http) it opens the paste box with the list filled in. | R-ANT-85 |
| docs/SPEC.md:163 | Paste... opens a box under the bars: values >= 0 separated by commas, semicolons, spaces or new lines, decimals with a point, divided by their maximum; their count sets `N` and `d` stays (so `L = N d` changes); | R-ANT-86 |
| docs/SPEC.md:163 | a negative or non-numeric value is rejected with a message. | R-ANT-87 |
| docs/SPEC.md:163 | When `N` changes, the custom weights are resampled by linear interpolation from end to end (`t = k/(N'-1)`). | R-ANT-88 |
| docs/SPEC.md:163 | "Match ideal aperture" and a paste remount the sidebar fields so they show the new `N` and `d`. | R-ANT-62; "remount": dropped (user said yes): implementation detail, the behaviour is that the fields show the new values |
| docs/SPEC.md:163 | The editor works on the live antenna, so a stroke shows at once and the cuts update 300 ms later. | R-ANT-89 |
| code: api/src/sar_sim/core/scenario.py:77 | `carrier_frequency` in (0, 1e11] Hz and `antenna_length`, `antenna_height` in (0, 100] m, else 422 | R-ANT-04 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/core/scenario.py:38 | defaults `kaiser_beta` 2.5, `taylor_nbar` 4, `sidelobe_level` 30 dB, taper `uniform` | R-ANT-14 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/antenna_pattern.py:127 | `antenna_pattern` angle axes span -1.5 to +1.5 first-null angles | R-ANT-45 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/routers/stages.py:162 | `antenna_design` cuts in dB floored at -100 dB | R-ANT-47 (code-only, kept only with the user's yes; the +/-90 deg and +/-3 theta_s cuts come from SPEC.md:27) |

## Area SCN (`docs/spec/scene.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:112 | `## Scene workspace` | Area title (R-SCN, "Scene geometry") |
| docs/SPEC.md:113 | Model: flat Earth, straight track, side-looking airborne SAR, rectilinear model with V_s = V_g = V_r (handout chapter 5). | R-SCN-01; Constraints (flat Earth); theory candidate: docs/theory/scene-geometry.md (Assumptions) |
| docs/SPEC.md:113 | The point targets are edited here (see Target placement); the scene centre `(0, G)` is the reference for their offsets. | R-TGT-01, R-TGT-05 (area TGT) |
| docs/SPEC.md:113 | The transmitted pulse is inherited read-only from Signal (T, K, f_s) with an "Edit in Signal" link and the unweighted chirp plot; | R-SCN-09 |
| docs/SPEC.md:113 | the smoothing window and matched filter apply on reception, in Processing. | R-PRC (area PRC); reason: D-entry candidate (Window placement row, already in DECISIONS) |
| docs/SPEC.md:113 | The Link budget card follows Target placement (see Link budget). | R-SCN-11; the card itself: R-LNK (area LNK) |
| docs/SPEC.md:113 | The range-resolution broadening `gamma_w` is the `irw_broadening` of Signal's point-target analysis. | R-SCN-10; theory candidate: docs/theory/scene-geometry.md eq. (18) |
| docs/SPEC.md:115 | Frame (SI): x azimuth (flight direction), y ground range (right-looking), z up, ground at z = 0. | R-SCN-02; theory candidate: docs/theory/scene-geometry.md (Assumptions) |
| docs/SPEC.md:115 | Target `T = (0, G, 0)`; P2 (closest approach, eta = 0) `= (0, 0, H)`; P1 (beam-centre crossing) `= (V_r eta_c, 0, H)`. | R-SCN-03, R-SCN-20 (P1, P2 and the target; the nadir points and the two ends of the synthetic aperture are code-only: `api/src/sar_sim/stages/scene_geometry.py` `SceneGeometry` fields, kept only with the user's yes) |
| docs/SPEC.md:115 | Squint `theta_rc > 0` looks forward, so `eta_c < 0`. | R-SCN-04 |
| docs/SPEC.md:115 | Angles are radians in the API and degrees in the UI. | R-SCN-05 |
| docs/SPEC.md:117 | Inputs: altitude `H` (km), velocity `V_r` (m/s), PRF (Hz), look angle `theta_l` (off-nadir, in the zero-Doppler plane, deg), squint `theta_rc` (deg). | R-SCN-06 |
| docs/SPEC.md:117 | The carrier `f_0` and the antenna (`L_a`, `W_a` or the phased array) come from the Antenna workspace and show in a read-only Antenna block with an "Edit in Antenna" link, | R-SCN-08; ownership of the carrier and the antenna: R-ANT-50 (area ANT) |
| docs/SPEC.md:117 | where the Antenna group used to be (mode, size, carrier and the measured `theta_3dB` of both planes). | R-SCN-08 (block content); "used to be": D-entry candidate (history, Antenna workspace row P4, already in DECISIONS) |
| docs/SPEC.md:117 | Defaults are the airborne X-band column of the handout's Table 2 with squint 1 deg: `10 km, 250 m/s, 600 Hz, 70.5 deg, 1 deg`, | R-SCN-07 |
| docs/SPEC.md:117 | with the Antenna defaults `9.4 GHz, 1 m, 0.24 m`. | R-ANT-02 (area ANT) |
| docs/SPEC.md:117 | The Signal defaults match (10 us, 10 MHz/us, 120 MHz, B = 100 MHz). | R-SIG (area SIG) |
| docs/SPEC.md:119 | Equations (handout numbers; every one is a `geometry` primitive whose LaTeX the "?" buttons show): | R-SCN-35, R-SCN-49; the group name `geometry`: dropped (user said yes): internal registry name with no behaviour |
| docs/SPEC.md:120 | `lambda = c/f_0`; | R-SCN-12, R-ANT-01; theory candidate: docs/theory/scene-geometry.md eq. (1) |
| docs/SPEC.md:120 | `theta_bw = 0.886 lambda/L_a` (5.26); | R-SCN-13, R-ANT-03; theory candidate: docs/theory/scene-geometry.md eq. (2) |
| docs/SPEC.md:120 | elevation `theta_el = 0.886 lambda/W_a` by analogy (the handout has no elevation formula); | R-SCN-13, R-ANT-03; theory candidate: docs/theory/scene-geometry.md eq. (3); "by analogy": D-entry candidate (Scene pointing and beam row, already in DECISIONS) |
| docs/SPEC.md:120 | edge angles `theta_l -/+ theta_el/2`. | R-SCN-14; theory candidate: docs/theory/scene-geometry.md eq. (4) |
| docs/SPEC.md:121 | `R_0 = H/cos theta_l`; `G = H tan theta_l`; | R-SCN-15; theory candidate: docs/theory/scene-geometry.md eq. (5) and eq. (6) |
| docs/SPEC.md:121 | `R(eta_c) = R_0/cos theta_rc` (5.15); | R-SCN-16; theory candidate: docs/theory/scene-geometry.md eq. (7) |
| docs/SPEC.md:121 | `eta_c = -R_0 tan theta_rc/V_r` (5.29); | R-SCN-16; theory candidate: docs/theory/scene-geometry.md eq. (8) |
| docs/SPEC.md:121 | `R(eta) = sqrt(R_0^2 + V_r^2 eta^2)` (5.8). | R-SCN-01; theory candidate: docs/theory/scene-geometry.md eq. (9) |
| docs/SPEC.md:122 | Footprint: `theta(phi) = theta_l + (theta_el/2) sin phi`, `theta_sq(phi) = theta_rc + (theta_bw/2) cos phi`, `x = x_P1 + H tan(theta_sq)/cos(theta)`, `y = H tan theta`. | R-SCN-17, R-SCN-18; theory candidate: docs/theory/scene-geometry.md eq. (10) |
| docs/SPEC.md:123 | Receive window `T_win = 1/PRF - T` and its slant extent `c T_win/2` (p.105); | R-SCN-21; theory candidate: docs/theory/scene-geometry.md eq. (12) and eq. (13) |
| docs/SPEC.md:123 | echo of the swath `T_echo = 2(R_far - R_near)/c + T`; | R-SCN-22; theory candidate: docs/theory/scene-geometry.md eq. (14) |
| docs/SPEC.md:123 | samples that fit `N_max = floor(T_win f_s)`; | R-SCN-22; theory candidate: docs/theory/scene-geometry.md eq. (15) |
| docs/SPEC.md:123 | samples needed `N_swath = ceil(T_echo f_s)`; | R-SCN-22; theory candidate: docs/theory/scene-geometry.md eq. (16) |
| docs/SPEC.md:123 | pulses in flight `floor(2 R_near PRF/c)`. | R-SCN-23; theory candidate: docs/theory/scene-geometry.md eq. (17) |
| docs/SPEC.md:123 | The PRF limits the swath width, not the absolute range. | R-SCN-23; also the subtitle of the Range sampling card (R-SCN-32) |
| docs/SPEC.md:124 | Range resolution `rho_r = (c/2) 0.886 gamma_w/(\|K\| T)` (5.21); | R-SCN-24; theory candidate: docs/theory/scene-geometry.md eq. (18) |
| docs/SPEC.md:124 | on the ground `rho_g = rho_r/sin theta_i` (5.4), with `theta_i = theta_l` on a flat Earth, so it differs at the near, centre and far edges. | R-SCN-24; theory candidate: docs/theory/scene-geometry.md eq. (19) |
| docs/SPEC.md:124 | Only the range resolution depends on the chirp. | R-SCN-28 |
| docs/SPEC.md:125 | Azimuth: `f_etac = 2 V_r sin theta_rc/lambda` (5.33); | R-SCN-25; theory candidate: docs/theory/scene-geometry.md eq. (20) |
| docs/SPEC.md:125 | `Delta f_dop = 0.886 * 2 V_r cos theta_rc/L_a` (5.37); | R-SCN-25; theory candidate: docs/theory/scene-geometry.md eq. (21) |
| docs/SPEC.md:125 | `alpha_os,a = PRF/Delta f_dop`; | R-SCN-25; theory candidate: docs/theory/scene-geometry.md eq. (22) |
| docs/SPEC.md:125 | `T_a = 0.886 lambda R(eta_c)/(L_a V_r cos theta_rc)` (5.38); | R-SCN-26; theory candidate: docs/theory/scene-geometry.md eq. (23) |
| docs/SPEC.md:125 | `K_a = 2 V_r^2 cos^3 theta_rc/(lambda R_0)` (5.39); | R-SCN-26; theory candidate: docs/theory/scene-geometry.md eq. (24) |
| docs/SPEC.md:125 | `L_s = R_0 theta_bw/cos theta_rc` (5.51); | R-SCN-26; theory candidate: docs/theory/scene-geometry.md eq. (25) |
| docs/SPEC.md:125 | `rho_a = (L_a/2) gamma_wa` (5.47); | R-SCN-27; theory candidate: docs/theory/scene-geometry.md eq. (26) |
| docs/SPEC.md:125 | `rho'_a = R(eta_c) theta_bw` (5.46); | R-SCN-27; theory candidate: docs/theory/scene-geometry.md eq. (27) |
| docs/SPEC.md:125 | `N_a = ceil(T_a PRF)`. | R-SCN-27; theory candidate: docs/theory/scene-geometry.md eq. (28) |
| docs/SPEC.md:125 | The azimuth resolution does not depend on the chirp. | R-SCN-28 |
| docs/SPEC.md:127 | Handout notes: Table 2 gives `T_a` in microseconds but the values (3.4 s and 0.64 s) are seconds. | D-entry candidate (handout erratum); theory candidate: docs/theory/scene-geometry.md (Assumptions) |
| docs/SPEC.md:127 | (5.38) and (5.51) differ by `1/cos theta_rc` when the squint is not zero (`V_r T_a = R(eta_c) theta_bw/cos theta_rc` versus `L_s = R(eta_c) theta_bw`); both are implemented as printed. | D-entry candidate (both implemented as printed); theory candidate: docs/theory/scene-geometry.md (Assumptions and Choices) |
| docs/SPEC.md:129 | Worked values for the defaults: `lambda = 3.18928 cm`, `R_0 = 29 957.4 m`, `G = 28 239.1 m`, `eta_c = -2.0916 s`, edges `67.127 deg` / `73.873 deg`, slant swath `10 275 m`, ground swath `10 880 m`, `T_win = 1656.7 us`, `N_max = 198 800`, `N_swath = 9 426`, `rho_r = 1.328 m`, `rho_g = 1.441 / 1.409 / 1.382 m`, `f_etac = 273.6 Hz`, `Delta f_dop = 442.9 Hz`, `alpha_os,a = 1.355`, `T_a = 3.387 s`, `K_a = 130.8 Hz/s`, `L_s = 846.6 m`, `rho_a = 0.5 m`. | test-case candidate: docs/theory/scene-geometry.md; slant and ground swath values: R-SCN-19 (theory candidate: docs/theory/scene-geometry.md eq. (11)) |
| docs/SPEC.md:131 | 3D view: schematic figure like Cumming & Wong Fig. 4.1 (sensor path, radar track, P1/P2, nadir, R, R_0, squint and look arcs, plane of zero Doppler, G, X, beam fan, footprint, near/far, swath, synthetic aperture, target). | R-SCN-38 |
| docs/SPEC.md:131 | It trades fidelity for readability: the azimuth axis is stretched (auto factor `round(ground swath / azimuth footprint)`, 1-50, with a slider, "Auto" and "True scale"), | R-SCN-40, R-SCN-41; "trades fidelity for readability": Assumption (SCN) |
| docs/SPEC.md:131 | a nonzero squint is drawn with at least 6 deg, | R-SCN-42 |
| docs/SPEC.md:131 | and points, arcs and lines are oversized. | R-SCN-43 |
| docs/SPEC.md:131 | A "Not to scale" badge shows the factor. | R-SCN-44 |
| docs/SPEC.md:131 | The scene carries only short symbol tags (P1, P2, H, R(eta_c), R_0, theta_l, G, X, Near, Far, L_s; | R-SCN-45 |
| docs/SPEC.md:131 | the squint arc, drawn without a tag, spans from a dashed zero-Doppler reference line out of P1 to R(eta_c)); | R-SCN-46 |
| docs/SPEC.md:131 | a legend beside it lists every element with its true value and "?" button (symbolic equation and symbol legend, no substituted values), including range samples (needed versus in the window, fits/exceeds) and resolutions. | R-SCN-48, R-SCN-49 |
| docs/SPEC.md:131 | Hovering a legend row or an element highlights it and dims the rest. | R-SCN-50 |
| docs/SPEC.md:131 | The tags are plain DOM elements in an overlay moved every frame from the camera projection (`ProjectedLabels`), | R-SCN-47; component name `ProjectedLabels`: dropped (user said yes): internal name with no behaviour |
| docs/SPEC.md:131 | not drei `<Html>` (one React root per label logged unmount errors in development); | D-entry candidate (3D labels row, already in DECISIONS) |
| docs/SPEC.md:131 | the beam-pattern surface labels work the same way. | R-ANT-77 (area ANT) |
| docs/SPEC.md:131 | Camera presets: 3/4 view, cross-track, footprint, fit; | R-SCN-51 |
| docs/SPEC.md:131 | the camera reframes on load and when the scene size changes more than 3x. | R-SCN-52 |
| docs/SPEC.md:131 | Cards below the figure list the range sampling, range resolution and azimuth values. | R-SCN-32, R-SCN-33, R-SCN-34 |
| docs/SPEC.md:131 | On wide screens the legend sits beside the 640 px figure and scrolls inside its height. | R-SCN-53 |
| code: api/src/sar_sim/primitives/geometry/beam.py:237 | `scene_geometry` rejects abs(squint) + azimuth beamwidth/2 >= pi/2 with 422 | R-SCN-31 (code-only, kept only with the user's yes) |
| code: web/src/components/scene/SceneDerived.tsx:38 | Azimuth card marks a Doppler centroid above PRF/2 "ambiguous (> PRF/2)" | R-SCN-36 (code-only, kept only with the user's yes) |
| code: web/src/components/params/DerivedValues.tsx:20 | Azimuth card badges the oversampling ratio aliasing / tight / typical / oversampled | R-SCN-37 (code-only, kept only with the user's yes) |

## Area TGT (`docs/spec/targets.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:133 | `## Target placement and beam pattern (Scene)` | Area title (R-TGT, "Targets and flight"); the beam pattern part: R-ANT (area ANT) |
| docs/SPEC.md:134 | Point targets are offsets `(Delta x, Delta y)` in meters from the scene centre `(0, G)` plus its strength: | R-TGT-01 |
| docs/SPEC.md:134 | an amplitude `A_0 > 0` (normalized) or an RCS `sigma` in dBsm, -40 to 60 (radar equation), as set on the Link budget card; | R-TGT-02 |
| docs/SPEC.md:134 | at most 16. | R-TGT-03 |
| docs/SPEC.md:134 | The Target placement card has a top-view map at true scale (along-track horizontal, ground range vertical with far at the top, zoom and pan) that draws the footprint's Near and Far edges as lines and shades the band between them; the scene centre G is a dashed line. | R-TGT-08, R-TGT-09 |
| docs/SPEC.md:134 | Dragging a target moves it (clamped to the band, whole meters; only the drop commits), | R-TGT-10 |
| docs/SPEC.md:134 | double-click inside the band adds one, | R-TGT-11 |
| docs/SPEC.md:134 | Delete removes the selected one, | R-TGT-12 |
| docs/SPEC.md:134 | and a numeric table below stays in sync | R-TGT-14 |
| docs/SPEC.md:134 | (typing a `Delta y` outside the band flags it in amber). | R-TGT-15 |
| docs/SPEC.md:134 | Each row shows the strength field of the current radiometry and, in radar mode, its `SNR_in` and ideal image SNR. | R-TGT-16, R-TGT-17; computation of `SNR_in` and image SNR: R-LNK (area LNK) |
| docs/SPEC.md:134 | The bounds always come from the current Scene (`near_ground_range`, `far_ground_range` of `scene_geometry`), and targets stay as offsets from G, so they follow the scene centre. | R-TGT-06, R-TGT-05 |
| docs/SPEC.md:134 | Along-track placement has no footprint bound (the beam slides with the platform); | R-TGT-06 |
| docs/SPEC.md:134 | a large `Delta x` only adds pulses, limited by 2^24 samples after the optional azimuth presum of the Raw data block. | R-RAW (area RAW); "2^24": dropped (user said yes): drifting count, the live cap is derived from the machine (R-BG-85, R-TGT-29) |
| docs/SPEC.md:134 | Targets are also drawn as dots in the 3D view. | R-SCN-39 (area SCN) |
| docs/SPEC.md:136 | Flight: the platform records between two along-track positions `[x_a, x_b]`, Auto (default, the union of the targets' main lobes) or Manual (km in the UI, `flight: {start, stop}` in m in the API, null for Auto). | R-TGT-20 (Auto or Manual, km in the UI); definition, the auto union and the API form: R-RAW (area RAW) |
| docs/SPEC.md:136 | Manual starts from the auto interval rounded outwards to whole metres. | R-TGT-21 |
| docs/SPEC.md:136 | Sky-blue Start/Stop lines mark it on the map (dashed in Auto, draggable in Manual; the drop commits whole metres). | R-TGT-22 |
| docs/SPEC.md:136 | A bar under each target shows the platform x that sees it in the azimuth main lobe, `x - R_0 tan(theta_rc +/- theta_s)`: | R-TGT-23; the formula of the illumination interval: R-RAW (area RAW), theory candidate of the RAW echo model |
| docs/SPEC.md:136 | green inside the flight, amber cut, gray outside. | R-TGT-23 |
| docs/SPEC.md:136 | Each table row shows the aperture % and warns when the target's zero-Doppler position is outside the flight. | R-TGT-18, R-TGT-19; computation of the aperture fraction: R-RAW (area RAW) |
| docs/SPEC.md:136 | The flight length and time, the matrix size against 2^24 and any error come from `POST /stages/raw_data_grid` (debounced 300 ms). | R-TGT-24, R-BG-85, R-TGT-27; "2^24": dropped (user said yes): drifting count, replaced by the machine-derived `sample_limit` (R-BG-85) |
| code: web/src/lib/scenario/targets.ts:22 | the default scenario has one target at (0, 0), A_0 = 1, 10 dBsm | R-TGT-04 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/raw_data.py:510 | `raw_data_grid` rejects a target outside the near/far ground range of the footprint with 422 | R-RAW-17 (code-only, kept only with the user's yes) |
| code: web/src/components/scene/TargetPlacementCard.tsx:192 | "Add at centre" button and the count of targets out of 16 | R-TGT-13 (code-only, kept only with the user's yes) |
| code: web/src/components/scene/TargetPlacementCard.tsx:166 | red note above the background cap: set a presum or shorten the flight | R-BG-86 (code-only, kept only with the user's yes) |

## Area LNK (`docs/spec/link-budget.md`)

Lines 27, 29 and 78 already have rows in `mapping.md`; their LNK parts are R-LNK-21 to R-LNK-23 (line 27 and 29).

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:165 | `## Link budget (radar equation)` | Section heading (area title "Link budget") |
| docs/SPEC.md:166 | The API came with Plan A1 and the web card with Plan A2; Plan B adds the thermal noise to the raw data (see Raw data, Receiver noise). | D-entry candidate (history: Plans A1, A2, B); the noise itself: R-RAW (area RAW) |
| docs/SPEC.md:166 | The Raw data model has two radiometries, selected by `radiometry`: | R-LNK-01 |
| docs/SPEC.md:167 | `normalized` (API default): every target has the unitless amplitude `A_0`. | R-LNK-01, R-LNK-02 |
| docs/SPEC.md:167 | Every earlier result is unchanged. | D-entry candidate (history: why `normalized` stays the API default) |
| docs/SPEC.md:168 | `radar_equation`: the data are in sqrt(W) at the receiver input (`|s|^2 = P_r` over 1 ohm, no receiver gain). | R-LNK-03 |
| docs/SPEC.md:168 | Each target has its radar cross section `sigma` (`rcs`, m^2, default 10, dBsm in the UI) and its amplitude at each pulse is `sqrt(P_r(R(eta)))`, with the two-way beam weight `w` outside the root: | R-LNK-04 |
| docs/SPEC.md:168 | `P_r = P_t G^2 lambda^2 sigma/((4 pi)^3 R^4 L_s L_atm)`. | theory candidate: docs/theory/link-budget.md (eq. 1) |
| docs/SPEC.md:168 | An `rcs` that is not finite and > 0 is a 422. | R-LNK-05 |
| docs/SPEC.md:169 | Gain: `G = D`, the aperture directivity of the Antenna workspace (taper efficiency included); | R-LNK-06; theory candidate: docs/theory/link-budget.md (eq. 3) |
| docs/SPEC.md:169 | the same antenna transmits and receives (`G^2`); | R-LNK-07 |
| docs/SPEC.md:169 | ohmic losses go in `L_s`. | R-LNK-08 |
| docs/SPEC.md:169 | Medium: a homogeneous atmosphere, `L_atm = 10^(2 alpha R/10)` with `alpha` the one-way specific attenuation (dB/m in the API, dB/km in the UI). | R-LNK-09; theory candidate: docs/theory/link-budget.md (eq. 2) |
| docs/SPEC.md:169 | It overestimates satellite paths; | Assumption (LNK) |
| docs/SPEC.md:169 | revisit with the satellite scene. | D-entry candidate (open follow-up) |
| docs/SPEC.md:170 | Noise: `T_sys = T_ant + T_0 (F - 1)` with `T_0 = 290 K` and `F` the linear noise figure; | R-LNK-10; theory candidate: docs/theory/link-budget.md (eq. 5) |
| docs/SPEC.md:170 | `N = k T_sys B` with `B = |K| T`, the chirp bandwidth. | R-LNK-11; theory candidate: docs/theory/link-budget.md (eq. 6) |
| docs/SPEC.md:170 | The Raw data block adds this noise to the data (see Raw data). | R-RAW-25, R-RAW-32 (area RAW) |
| docs/SPEC.md:171 | Budget: `SNR_in = 10 log10(P_r/N)` (one pulse, before compression); | R-LNK-12; theory candidate: docs/theory/link-budget.md (eq. 7) |
| docs/SPEC.md:171 | range gain `BT = |K| T^2`; | R-LNK-13; theory candidate: docs/theory/link-budget.md (eq. 8) |
| docs/SPEC.md:171 | azimuth gain `N_a = ceil(T_a PRF)` with `T_a` the exposure time; | R-LNK-14; theory candidate: docs/theory/link-budget.md (eq. 9) |
| docs/SPEC.md:171 | ideal image SNR `SNR_img = SNR_in + 10 log10 BT + 10 log10 N_a` (rectangular windows, no beam or window loss). | R-LNK-15; theory candidate: docs/theory/link-budget.md (eq. 10) |
| docs/SPEC.md:171 | Per target, `P_r` also carries the two-way elevation weight squared, so a target off the beam centre has a lower SNR. | R-LNK-16; theory candidate: docs/theory/link-budget.md (eq. 11) |
| docs/SPEC.md:171 | The Point-target analysis measures it next to an expected `SNR_exp = SNR_img + L_r + L_a` | R-LNK-17; theory candidate: docs/theory/link-budget.md (eq. 12); the measurement and its display: R-PTA (area PTA) |
| docs/SPEC.md:171 | (Plan B2, see Numerical conventions > Image SNR). | D-entry candidate (history: Plan B2); cross-reference: R-PTA (area PTA) |
| docs/SPEC.md:172 | API defaults (`Hardware`, `core/scenario.py`): `P_t` = 1 kW (peak), `L_s` = 3 dB, `alpha` = 0.013 dB/km (1.3e-5 dB/m), `F` = 3 dB, `T_ant` = 290 K; | R-LNK-18 |
| docs/SPEC.md:172 | reference `sigma` = 1 m^2 in `link_budget`, 10 m^2 per target. | R-LNK-19 |
| docs/SPEC.md:172 | Each preset carries its own values (see Presets). | R-PRE-08, R-PRE-09, R-PRE-10, R-PRE-11 (area PRE) |
| docs/SPEC.md:173 | Web card (Plan A2, Scene, after Target placement; hardware debounced 300 ms): | R-LNK-26; "Plan A2": D-entry candidate (history) |
| docs/SPEC.md:173 | an "Amplitude model" select (radar equation, the web default for new scenarios, reset and presets, or normalized, | R-LNK-27 |
| docs/SPEC.md:173 | where an amber note says the raw data uses each target's `A_0` and ignores the card, which only predicts); | R-LNK-28 |
| docs/SPEC.md:173 | the catalog equation of the step "The radar equation" in KaTeX; | R-LNK-29 |
| docs/SPEC.md:173 | a symbol table with editable fields (`P_t`, `L_s`, `alpha` in dB/km, `F`, `T_ant`, reference `sigma` in dBsm) | R-LNK-30 |
| docs/SPEC.md:173 | and inherited values with links (`G` and `lambda` from Antenna, `R` from Scene, `B` and `T` from Signal); | R-LNK-31 |
| docs/SPEC.md:173 | the results (`G`, `P_r`, `T_sys`, `N`, `SNR_in`, range gain, `N_a`, ideal image SNR); | R-LNK-32 |
| docs/SPEC.md:173 | and the four equations with the numbers filled in by the API. | R-LNK-33 |
| docs/SPEC.md:173 | The scenario stores the hardware in `link` (v8) and each target both `A_0` and `sigma`; | R-API (area API, browser scenario storage) |
| docs/SPEC.md:173 | only the field of the current radiometry is shown. | R-TGT (area TGT, target table strength field) |
| docs/SPEC.md:173 | Under the budget a muted line says whether the Raw data block adds this noise ("The Raw data block adds this noise N to every sample (seed s)." or "Receiver noise is off on the Raw data block.") with a link to Processing; | R-LNK-34 |
| docs/SPEC.md:173 | it is hidden in normalized. | R-LNK-35 |
| docs/SPEC.md:174 | Worked values (default airborne X-band, `sigma` = 1 m^2): `lambda` = 0.0318928 m, `G` = 2965.0731 (34.7204 dBi), `R_0` = 29 957.443 m, `R(eta_c)` = 29 962.006 m, `L_atm` = 1.196468 (0.7790 dB), `P_r` = 2.342298e-15 W, `T_sys` = 578.6261 K, `N` = 7.988795e-13 W, `SNR_in` = -25.3284 dB, `BT` = 1000 (30 dB), `T_a` = 3.38707 s, `N_a` = 2033 (33.0814 dB), `SNR_img` = 37.7530 dB. | test-case candidate: docs/theory/link-budget.md |
| docs/SPEC.md:174 | With `sigma` = 10 m^2: `P_r` = 2.342298e-14 W, `SNR_in` = -15.3284 dB, `SNR_img` = 47.7530 dB, and the amplitude at the beam centre is `sqrt(P_r)` = 1.5304567e-7 sqrt(W). | test-case candidate: docs/theory/link-budget.md |
| docs/SPEC.md:175 | Endpoints: `POST /stages/link_budget` returns the budget of a reference target at the scene centre (`rcs` in the body) | R-LNK-21, R-LNK-23 |
| docs/SPEC.md:175 | and the equations with the numbers filled in (`latex`: `received_power`, `noise_power`, `snr_in`, `image_snr`, | R-LNK-22 |
| docs/SPEC.md:175 | built by `render/latex.py`); | dropped (user said yes): internal module name, no behaviour of its own |
| docs/SPEC.md:175 | `POST /stages/raw_data_grid` and `/processing/run` return per target `rcs`, `received_power`, `snr_in` and `image_snr` (null in `normalized`). | R-LNK-24 |
| docs/SPEC.md:175 | `/processing/run` also returns `noise_power` (N in W, null in normalized). | R-LNK-25 |
| code: api/src/sar_sim/core/scenario.py:126 and api/src/sar_sim/schemas/link_budget.py:23 | Hardware fields and `rcs` are bounded: `P_t` in (0, 1e7] W, `L_s` in [0, 60] dB, `alpha` in [0, 0.01] dB/m, `F` in [0, 30] dB, `T_ant` in [0, 1e4] K, `rcs` in (0, 1e6] m^2 (the UI ranges match) | R-LNK-20 (code-only, kept only with the user's yes) |
| code: web/src/components/scene/LinkBudgetCard.tsx:167 | The Link budget card carries a step-by-step "?" (`StepsButton`) | R-LNK-36 (code-only, kept only with the user's yes) |

## Area RAW (`docs/spec/raw-data.md`)

Rows for lines 27 (`raw_data_grid`), 29 and 78 are in `mapping.md`; their RAW parts are R-RAW-46, R-RAW-47 and R-RAW-49. Line 78 says the Raw data block has "one (ten steps)"; the code has twelve steps for the stage `raw_data` and thirteen for the block's stage `raw_data_source`, as line 202 says. Line 136 (second half) and line 188 (flight effect on the grid) are R-RAW-12 to R-RAW-16; the map UI of line 136 is TGT.

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:184 | `## Raw data (source block)` | Section heading (area title "Raw data") |
| docs/SPEC.md:185 | The unprocessed, demodulated baseband echo `s_0(tau, eta)` of the point targets over one flight (handout (5.41)/(7.1)): | R-RAW-01; source of eq. (4): theory candidate: docs/theory/raw-echo.md |
| docs/SPEC.md:185 | rows are pulses (slow time), columns are range samples (fast time), complex64. | R-RAW-01 |
| docs/SPEC.md:185 | The Processing canvas shows it as its source node, read-only, with links back to Scene (targets) and Signal (pulse). | R-PRC (area PRC) |
| docs/SPEC.md:186 | Model: flat Earth, straight track, one squint for all targets, | R-RAW-02 |
| docs/SPEC.md:186 | stop-and-go (the platform moves between pulses but is frozen during each round trip; | R-RAW-03; Assumption (RAW) |
| docs/SPEC.md:186 | for the defaults it moves about 5 cm per round trip, a constant azimuth shift of about 2.5 cm, 1/20 of the azimuth resolution, and no defocus). | test-case candidate: docs/theory/raw-echo.md |
| docs/SPEC.md:186 | Target i has `eta_ca = Delta x/V_r` (absolute time, `eta' = 0` at `x = 0`) | R-RAW-05; theory candidate: docs/theory/raw-echo.md (eq. 2) |
| docs/SPEC.md:186 | and uses `eta = eta' - eta_ca` in `R(eta) = sqrt(R_0^2 + V_r^2 eta^2)` (handout note under 7.1), | R-RAW-06; theory candidate: docs/theory/raw-echo.md (eq. 3) |
| docs/SPEC.md:186 | with `R_0 = sqrt(H^2 + y^2)`. | R-RAW-04; theory candidate: docs/theory/raw-echo.md (eq. 1) |
| docs/SPEC.md:187 | Each range line is the transmitted chirp delayed by `2R/c` (evaluated at the exact sample times, so fractional delays are exact), | R-RAW-07; theory candidate: docs/theory/raw-echo.md (eq. 4) |
| docs/SPEC.md:187 | times the carrier phase `exp(-j 4 pi f_0 R/c)`, the amplitude `A_0` (normalized) or `sqrt(P_r)` at each pulse (radar equation, see Link budget) and the two-way weight `w`; | R-RAW-07; amplitude: R-LNK-02, R-LNK-04 (area LNK) |
| docs/SPEC.md:187 | the scene is the sum over targets. | R-RAW-08 |
| docs/SPEC.md:187 | The carrier phase is what creates the azimuth chirp that azimuth compression will focus. | theory candidate: docs/theory/raw-echo.md (In words of eq. 4) |
| docs/SPEC.md:188 | Grids: pulses at `n/PRF` from `floor(eta'_a PRF)` to `ceil(eta'_b PRF)`, | R-RAW-10; theory candidate: docs/theory/raw-echo.md (eq. 6) |
| docs/SPEC.md:188 | where `[eta'_a, eta'_b]` is the union of the targets' azimuth main-lobe intervals `eta_ca - (R_0/V_r) tan(theta_rc +/- theta_s,az)`; | R-RAW-09, R-RAW-10; theory candidate: docs/theory/raw-echo.md (eq. 5) |
| docs/SPEC.md:188 | range samples at `m/f_s` from the earliest echo start to the latest echo end (the gate fits the targets) (Auto flight). | R-RAW-11; theory candidate: docs/theory/raw-echo.md (eq. 8) |
| docs/SPEC.md:188 | A manual flight `[x_a, x_b]` records the pulses `n = ceil(x_a PRF/V_r)` to `floor(x_b PRF/V_r)` (`flight_pulse_window`); | R-RAW-12; theory candidate: docs/theory/raw-echo.md (eq. 7); primitive name dropped: internal |
| docs/SPEC.md:188 | each target is simulated on the pulses of its main lobe inside it, so a cut target keeps only part of its synthetic aperture | R-RAW-13 |
| docs/SPEC.md:188 | (`aperture_fraction` = its lit pulses inside the flight over those of its whole main lobe), | R-RAW-14; theory candidate: docs/theory/raw-echo.md (eq. 9) |
| docs/SPEC.md:188 | and the range gate fits the recorded echoes. | R-RAW-15 |
| docs/SPEC.md:188 | A target whose zero-Doppler position is outside the flight focuses outside the image. | R-RAW-16 |
| docs/SPEC.md:189 | Worked values (defaults, one target at the scene centre, `A_0 = 1`): `R_0 = 29 957.443 m`, `eta_c = -2.09164 s`, interval `(-5.917937, 1.730405) s`, first pulse `-3551`, `4591` pulses, first sample `23 382`, `1231` samples, beam-centre row `2296`. | test-case candidate: docs/theory/raw-echo.md |
| docs/SPEC.md:189 | Manual flights on the same scene: -1000..433 m gives 3440 pulses from -2400, gate 1215, aperture 74.9 %, IRW_a 0.648 m unchanged (the cut lies outside the 3 dB Doppler band); -523..433 m gives 2295 pulses, aperture 50.0 %, IRW_a 1.154 m, PSLR_a -13.7 dB and half the peak. | test-case candidate: docs/theory/raw-echo.md |
| docs/SPEC.md:190 | Limits: a target outside the footprint near/far ground range, a target no pulse illuminates, a gate wider than the receive window (`N_max`) or more than 16 targets is rejected with 422, | R-RAW-17 |
| docs/SPEC.md:190 | and so are a flight without `start` or `stop`, `flight_stop <= flight_start`, a flight with no pulse, or a target with no lit pulse inside the flight; | R-RAW-18 |
| docs/SPEC.md:190 | over the cap with a manual flight the hint says to shorten the flight. | R-RAW-21 |
| docs/SPEC.md:190 | The live cap (`2^24` samples = 128 MiB complex64 on a 7 GiB machine) and the background cap (`2^29` samples there) follow the machine (see Background processing) | R-BG (area BG: cap values and derivation) |
| docs/SPEC.md:190 | and apply to the matrix the Raw data block outputs, after the optional presum; | R-RAW-19 |
| docs/SPEC.md:190 | with presum the full-rate grid it streams may hold up to `2^27` samples live and 4 times the background cap in a job. | R-RAW-23; values: R-BG (area BG) |
| docs/SPEC.md:190 | Over the cap, the error names the smallest presum factor that fits. | R-RAW-20 |
| docs/SPEC.md:191 | Receiver noise (Plan B): the Raw data block's `noise` (`none`, the API default, or `gaussian`; the web default is `gaussian` with `noise_seed` 1) adds thermal noise in the radar-equation radiometry only. | R-RAW-25, R-RAW-26; "Plan B": D-entry candidate (history) |
| docs/SPEC.md:191 | A request with noise in `normalized` is a 422 (`ProcessingRequest` validator). | R-RAW-27 |
| docs/SPEC.md:192 | Each pulse n draws L = `next_fast_len(N_r)` white complex samples of unit power from `pulse_generator(seed, n)` (`SeedSequence(seed, spawn_key=(n mod 2^64,))`), | R-RAW-29; theory candidate: docs/theory/raw-echo.md (eq. 10); generator and `SeedSequence` names dropped: internal |
| docs/SPEC.md:192 | with `noise_seed` in [0, 2^32 - 1]. | R-RAW-28 |
| docs/SPEC.md:193 | `ideal_receiver_filter` keeps abs(f) <= B/2 (B = abs(K) T) and rescales by sqrt(L/L_B); | R-RAW-31; theory candidate: docs/theory/raw-echo.md (eq. 11); primitive name dropped: internal |
| docs/SPEC.md:193 | the result is truncated to the gate and scaled by sqrt(N), N = k T_sys B. | R-RAW-32; theory candidate: docs/theory/raw-echo.md (eq. 12) |
| docs/SPEC.md:193 | So every sample has power N, and one pulse has SNR_in = P_r/N. | R-RAW-32 |
| docs/SPEC.md:194 | The filter acts on the noise only (the echo is unchanged). | R-RAW-33 |
| docs/SPEC.md:194 | The noise is added at full rate before the presum, so a presum k leaves N Sum abs(h)^2 (0.4845 N for k = 2 at the defaults) and the image SNR is unchanged. | R-RAW-34; theory candidate: docs/theory/azimuth-presum.md (eq. 5); value: test-case candidate: docs/theory/azimuth-presum.md |
| docs/SPEC.md:195 | A pulse gets the same noise in live runs, background chunks, sub-grids and presum windows. | R-RAW-30 |
| docs/SPEC.md:196 | Distributions are a registry (`NOISE_DISTRIBUTIONS` in `primitives/echo/noise.py`); a new one is one primitive `f(seed, pulses, length)`. | dropped (user said yes): internal extension recipe, already in the module docstring of `primitives/echo/noise.py` |
| docs/SPEC.md:197 | Worked values (defaults, sigma = 10 m^2): N = 7.988795e-13 W (-121.0 dBW), noise std 8.94e-7 sqrt(W) against the echo's 1.53e-7 at the beam centre (SNR_in -15.33 dB). | test-case candidate: docs/theory/raw-echo.md |
| docs/SPEC.md:198 | With noise, the focused ERS target moves about 0.3 m (3 % of its IRW), and PSLR and ISLR include the noise floor (ERS ISLR_2D about +1 dB). | test-case candidate: docs/theory/raw-echo.md; the note in the analysis view: R-PTA (area PTA) |
| docs/SPEC.md:199 | The output is flagged `thermal_noise` for the Image SNR of the Point-target analysis. | R-RAW-35 |
| docs/SPEC.md:200 | Web: a "Receiver noise" select (Complex Gaussian (thermal) / Off), | R-RAW-36 |
| docs/SPEC.md:200 | a seed field with "New realization" (a random seed), | R-RAW-37 |
| docs/SPEC.md:200 | disabled under an amber note in normalized (the request then sends `none`). | R-RAW-38 |
| docs/SPEC.md:200 | Stored scenarios and presets without the fields get the default. | R-RAW-39 |
| docs/SPEC.md:201 | Azimuth presum: the Raw data block's `presum` param `k` (1 to 16, default 1, never chosen automatically) | R-RAW-40 |
| docs/SPEC.md:201 | simulates the pulses in chunks of about `2^22` samples, | R-RAW-41 |
| docs/SPEC.md:201 | low-pass filters them in slow time around `f_etac` (Kaiser-windowed sinc, `2Dk + 1` taps, `D = 16`, `beta = 8`, unit gain at `f_etac`, cut-off `PRF/(2k)`) | R-RAW-42; theory candidate: docs/theory/azimuth-presum.md (eq. 1) |
| docs/SPEC.md:201 | and keeps the pulses `kq` (`q` from `ceil(n_0/k)`). | R-RAW-44; theory candidate: docs/theory/azimuth-presum.md (eq. 2) |
| docs/SPEC.md:201 | The output rate is `PRF/k` | R-RAW-45; theory candidate: docs/theory/azimuth-presum.md (eq. 4) |
| docs/SPEC.md:201 | and the full-rate matrix is never stored. | R-RAW-41 |
| docs/SPEC.md:201 | Pass band within 1e-4 of 1 up to 0.8 PRF/(2k) from `f_etac`, -6 dB at the edge, below -80 dB from 1.3 PRF/(2k). | R-RAW-43; test-case candidate: docs/theory/azimuth-presum.md |
| docs/SPEC.md:201 | PRF/k must stay above the Doppler bandwidth (about 0.886 `2V_r/L_a`, 443 Hz here). | Assumption (RAW); theory candidate: docs/theory/azimuth-presum.md (eq. 6); value: test-case candidate: docs/theory/azimuth-presum.md |
| docs/SPEC.md:201 | Worked values: one centre target at PRF 2400 Hz (18 358 x 1231 samples, over the cap) presums with `k = 4` to 4590 x 1231 (first pulse -3551) and focuses like the PRF 600 Hz scene (IRW_a 0.648 m, PSLR_a -24.9 dB). | test-case candidate: docs/theory/azimuth-presum.md |
| docs/SPEC.md:201 | Three targets 1 km apart at PRF 2400 Hz (37 558 x 1231) presum in about 20 s, and the RDA finishes in about 30 s in total (peak 1.5 GiB). | test-case candidate: docs/theory/azimuth-presum.md (the matrix size); the times and the peak memory: dropped (user said yes): drifting machine-dependent measurements |
| docs/SPEC.md:202 | Rendering: `raw_data_grid` sizes the matrix and runs the checks without computing a sample; | R-RAW-46 |
| docs/SPEC.md:202 | `raw_data` evaluates any sub-grid of pulses and range columns (`start + stride j`), the whole matrix by default, which is what the Raw data block uses. | R-RAW-48 |
| docs/SPEC.md:202 | The canvas renders it like every node (dB magnitude, phase and real part, with drag-to-zoom). | R-PRC (area PRC) |
| docs/SPEC.md:202 | In radar mode the node's details also list each target's `sigma` (dBsm), `P_r`, `SNR_in` and image SNR (`A_0` in normalized). | R-RAW-50 |
| docs/SPEC.md:202 | The Raw data block has twelve steps in its "?" (the tenth, after "One target's echo", is the amplitude: unitless or radar equation; the twelfth is the receiver noise) and thirteen with the presum. | R-RAW-49 |
| docs/SPEC.md:202 | The details also show a Receiver noise line (distribution, N, seed). | R-RAW-51 |
| docs/SPEC.md:202 | The Raw data node's details list each target's ground range, `R_0`, `eta_ca`, `eta_c` and elevation weight, main-lobe interval (platform x) and aperture fraction. | R-RAW-52 |
| code: api/src/sar_sim/stages/raw_data.py:865 | The over-cap hint of an Auto flight says to move the targets closer together | R-RAW-22 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/raw_data.py:931 | A presum factor that leaves no pulse of the grid is rejected ("The presum factor k leaves no pulse of the N.") | R-RAW-24 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/NodeDetails.tsx:291 | The node's details list the raw grid `Na x Nr`, the PRF, the PRF after the presum, the sampling rate, the number of targets and the beam pattern | R-RAW-53 (code-only, kept only with the user's yes) |

## Area PRE (`docs/spec/presets.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:177 | `## Presets` | Section heading (area title "Presets") |
| docs/SPEC.md:178 | Whole-scenario presets: Signal, Antenna, Scene, targets, flight, link budget and the processing graph. | R-PRE-01 |
| docs/SPEC.md:178 | A "Presets" button in the nav pill opens a glass dialog (`GlassDialog`, shared with the "?" windows) with three sections: save the current configuration, built-in, saved. | R-PRE-02 |
| docs/SPEC.md:179 | Built-in (ten, in `web/src/lib/scenario/presets.ts`, pinned by `api/tests/routers/test_presets.py`): | R-PRE-03; file names and the pinning test: AGENTS.md Conventions (code layout; the pins survive as test-case candidates below) |
| docs/SPEC.md:179 | airborne X-band (handout Table 2, the defaults); | R-PRE-03 |
| docs/SPEC.md:179 | X-band phased array, Taylor -30 dB in both planes (64 x 15 elements, PRF raised to 750 Hz | R-PRE-03, R-PRE-04 |
| docs/SPEC.md:179 | to keep the azimuth oversampling at about 1.33; | D-entry candidate (reason for the 750 Hz PRF); value: test-case candidate: docs/theory/link-budget.md |
| docs/SPEC.md:179 | focuses with IRW_a 0.512 m and PSLR_a -22.3 dB); | test-case candidate: docs/theory/link-budget.md (focusing pin of the preset; the focusing area FOC may also cite it) |
| docs/SPEC.md:179 | C-band airborne squint 0 deg (Table 5); squint 22.8 deg (Table 5); squint 3.5 deg and 21.9 deg (Table 6); | R-PRE-03 |
| docs/SPEC.md:179 | drone with a wide beam (L_a = 0.1 m, PRF 500 Hz, three targets, | R-PRE-03, R-PRE-05 |
| docs/SPEC.md:179 | migration of about 58 range cells); | test-case candidate: docs/theory/link-budget.md (drone preset pin) |
| docs/SPEC.md:179 | ERS-1/2; RADARSAT-1 (Cumming & Wong data set); | R-PRE-03 |
| docs/SPEC.md:179 | UAVSAR (about 60 s and 2 GiB per run). | R-PRE-03; "about 60 s and 2 GiB per run": dropped (user said yes): drifting machine-dependent measurement |
| docs/SPEC.md:179 | Squinted ones carry the Squinted RDA group. | R-PRE-06 (the code also gives it to the drone preset; the old text said only "squinted ones") |
| docs/SPEC.md:179 | `test_focuses_with_noise` checks that each preset (UAVSAR excluded) still focuses with receiver noise, seed 1: the noise moves each peak by less than 0.1 IRW from the noise-free run. | R-PRE-07 (test name dropped: internal) |
| docs/SPEC.md:180 | Link budget of the built-ins (radar equation): the generic defaults, | R-PRE-08 |
| docs/SPEC.md:180 | except ERS-1/2 (`P_t` 4.8 kW, `alpha` 6e-5 dB/km), | R-PRE-09 |
| docs/SPEC.md:180 | RADARSAT-1 (5 kW, 5e-5 dB/km) | R-PRE-10 |
| docs/SPEC.md:180 | and UAVSAR (3.1 kW, `F` 2.25 dB, 0.006 dB/km). | R-PRE-11 |
| docs/SPEC.md:180 | `F`, `L_s` and `T_ant` of ERS and RADARSAT-1 are not published. | Assumption (PRE) |
| docs/SPEC.md:180 | The satellites use an effective `alpha` with `2 alpha R` of about 0.1 dB, the clear-air C-band slant loss | Assumption (PRE) |
| docs/SPEC.md:180 | (the homogeneous 0.013 dB/km would give 22 dB). | D-entry candidate (reason for the effective alpha); value: test-case candidate: docs/theory/link-budget.md |
| docs/SPEC.md:180 | `test_presets.py` pins each preset's ideal image SNR for a 10 m^2 target (ERS 27.36 dB, RADARSAT-1 29.69 dB, default X-band 47.75 dB). | test-case candidate: docs/theory/link-budget.md (the test pins all ten presets; the old text names three) |
| docs/SPEC.md:181 | Saved presets: name trimmed to 1-60 characters, not a built-in name (case-insensitive), | R-PRE-12 |
| docs/SPEC.md:181 | at most 50; | R-PRE-13 |
| docs/SPEC.md:181 | saving an existing name replaces it in place ("Replace"). | R-PRE-14 |
| docs/SPEC.md:181 | Stored in `localStorage` under `sar-sim:presets:v1`. | R-PRE-15 |
| docs/SPEC.md:181 | "Export saved" downloads `sar-sim-presets.json` (`{format: "sar-sim-presets", version: 1, presets}`); | R-PRE-16 |
| docs/SPEC.md:181 | "Import..." merges a file (or a bare array): the same name replaces, new names are appended, | R-PRE-17 |
| docs/SPEC.md:181 | a built-in name gets " (imported)", | R-PRE-18 |
| docs/SPEC.md:181 | invalid items and those past 50 are skipped. | R-PRE-19 |
| docs/SPEC.md:182 | Loading asks for confirmation, | R-PRE-21 |
| docs/SPEC.md:182 | then `setScenario` replaces the whole scenario | R-PRE-22 (function name dropped: internal) |
| docs/SPEC.md:182 | and bumps a revision counter (`useScenarioRevision`) that the workspaces add to their form keys so the forms remount with the new values. | R-PRE-22 (counter and hook names dropped: internal; the remount is the behaviour) |
| code: web/src/components/presets/PresetsMenu.tsx:55 | A saved preset has a Delete button with a confirmation "Delete the preset ..." | R-PRE-20 (code-only, kept only with the user's yes) |

## Area PRC (`docs/spec/processing-canvas.md`)

Rows for lines 30, 31, 66-74, 204-212, 217 and 221 of the old spec. Lines 213-216, 218-220 and 256-262 are in `mapping-FOC.md`. Line 222 (Save PNG) is mapped to APP and skipped here.

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:30 | `POST /processing/run` takes `{scenario, nodes}` (the raw data model and a graph; node kinds are a discriminated union on `block`) | R-PRC-60 |
| docs/SPEC.md:30 | and returns one result per node (`done` with its views, `error` with a message when the block raised, `blocked` when a parent failed) | R-PRC-61 |
| docs/SPEC.md:30 | plus the raw data grid and the simulated targets. | R-PRC-62; the content of the targets: R-TGT (area TGT) |
| docs/SPEC.md:30 | A scenario error (a target outside the footprint near/far edges, a target no pulse illuminates, echoes wider than the receive window, no target or more than 16, an unknown `beam_pattern`) | R-PRC-63; the list of scenario errors: R-RAW, R-TGT, R-SCN (areas RAW, TGT, SCN) |
| docs/SPEC.md:30 | or a graph error (cycle, unknown input, two sources, wrong domain, more than 32 nodes) is rejected with 422. | R-PRC-04 (the code also rejects an empty graph, a repeated id, an unknown block, no source, a source with an input and a node without an input) |
| docs/SPEC.md:30 | An analysis block (a sink) returns `analysis` (per target: chip PNG, dB cuts, IRW/PSLR/ISLR, position error) instead of `view`; | R-PRC-64; the content of `analysis`: R-PTA (area PTA) |
| docs/SPEC.md:30 | a node that reads it is rejected with 422. | R-PRC-05 |
| docs/SPEC.md:30 | `GET /catalog` also lists the `blocks` with the domains they accept and produce (sink blocks are marked with `sink`) | R-PRC-65 |
| docs/SPEC.md:30 | and the `pipelines` (blocks in order, accepted and produced domains). | R-PRC-66 |
| docs/SPEC.md:30 | It also returns `mode` (`live`, or `background` when the Raw data output, after presum, has more than `live_limit` samples, the machine-derived live cap, 2^24 here), `request_key` (sha256 of the request; a job with the same key ran this graph), `raw_samples`, `live_limit` and `background_limit` (machine-derived too, 2^29 here). | R-BG (area BG); "2^24" and "2^29 here": dropped (user said yes): machine-derived values that drift |
| docs/SPEC.md:30 | In background mode nothing is computed: each node is `done` with its stored view or analysis, or `pending`; over `background_limit` the source node is `error` (the cap message) and the rest `blocked`. | R-BG (area BG) |
| docs/SPEC.md:30 | `POST /stages/raw_data_grid` also returns `background_limit`. | R-BG (area BG) |
| docs/SPEC.md:31 | `POST /processing/image` takes `{scenario, nodes, node, component, rows, cols}`: | R-PRC-67 |
| docs/SPEC.md:31 | `component` is `magnitude` (default, viridis, dB relative to the peak of the whole matrix so a zoomed window keeps the colours of the full view), `phase` (gray, -pi to pi) or `real` (gray, symmetric about zero); | R-PRC-68; "so a zoomed window keeps the colours of the full view": D-entry candidate (reason) |
| docs/SPEC.md:31 | `rows` and `cols` are optional half-open `[start, stop)` sample windows (the whole axis when omitted), clamped to the matrix and decimated to at most 1024 pixels per axis (block maximum for magnitude, subsampling otherwise). | R-PRC-69 |
| docs/SPEC.md:31 | It returns `{png, row_start, row_stop, col_start, col_stop, row_stride, col_stride, image_width, image_height, limit}`. | R-PRC-70 |
| docs/SPEC.md:31 | It uses the matrix the run cached, or computes it again if it was evicted, and caches the PNG in the view cache. | R-PRC-71 |
| docs/SPEC.md:31 | An unknown node, an analysis node, a window with `start >= stop` or `start < 0`, a window starting past the last sample or a graph error is rejected with 422. | R-PRC-72 |
| docs/SPEC.md:31 | In background mode it serves the stored full-view `phase` or `real` image; a window (zoom), `magnitude` (it comes with `/processing/run`) or an image that was not stored is 422. | R-BG (area BG) |
| docs/SPEC.md:66 | `## Atomic design (backend)` | Glossary (Primitive, Stage, Block, Pipeline); AGENTS.md Conventions (already there) |
| docs/SPEC.md:67 | Three tiers (primitive groups: `signal \| geometry \| echo \| processing \| quality`): | AGENTS.md Conventions (atomic design tiers, already there); the group names are code layout (the catalog serves `group` per primitive; R-API-15 does not list it) |
| docs/SPEC.md:68 | Primitives: one pure function, one equation (e.g. `chirp`, `fft`, `matched_filter`, `phase_ramp`). | Glossary (Primitive) |
| docs/SPEC.md:68 | Each is individually unit-tested. | AGENTS.md Conventions (pytest validates backend behaviour, already there) |
| docs/SPEC.md:69 | Stages: declarative compositions of primitives (e.g. `range_compression`). | Glossary (Stage) |
| docs/SPEC.md:70 | Pipelines: ordered stages; a pipeline is an "algorithm". | Glossary (Pipeline, Group) |
| docs/SPEC.md:71 | Blocks: stages registered with `@block` (`core/blocks.py`) that take and return processing data, a complex64 matrix (rows azimuth, columns range) plus the sampling of its axes (`AxisState`). | Glossary (Block, Processing data); R-PRC-07; `@block`, `core/blocks.py`, `AxisState`: dropped (user said yes): internal names, no behaviour |
| docs/SPEC.md:71 | Each block declares, per axis, the domain (time or frequency) it accepts and produces; | R-PRC-09 |
| docs/SPEC.md:71 | categories are source, transform, range, azimuth and analysis. | R-PRC-08 |
| docs/SPEC.md:71 | Analysis blocks are sinks: they return a report, not processing data, and nothing reads them. | R-PRC-11; Glossary (Sink) |
| docs/SPEC.md:71 | Pipelines are registered linear chains of blocks (`core/pipelines.py`, defined in `pipelines/`), checked for domains at registration; | R-PRC-15; paths: dropped (user said yes): code layout |
| docs/SPEC.md:71 | the browser expands a group into its blocks. | R-PRC-06 |
| docs/SPEC.md:71 | A group is a pipeline of blocks. | Glossary (Group); R-PRC-14 |
| docs/SPEC.md:72 | Parameter objects: the scenario's groups are frozen dataclasses in `core/scenario.py` (`Platform`, `Antenna` with `ArrayAntenna`/`ArrayPlane`, `Chirp`, `Hardware`, `Flight`, `PointTarget`). | R-API-03 (area API) for the groups; class and module names: dropped (user said yes): internal names |
| docs/SPEC.md:72 | Each field carries its unit, symbol, description and bounds (`Quantity`, or `Option` for non-numeric fields, `core/quantity.py`). | R-API-03 (area API) for the validation by bounds; `Quantity`, `Option`: dropped (user said yes): internal names |
| docs/SPEC.md:72 | Pydantic validates them inside the request models (bounds from the metadata, cross-field checks in `__post_init__`), and `params_of` turns them into the stages' catalog Params (today's names; `param=` where the field name differs). | R-API-03 (area API); `params_of`, `param=`, `__post_init__`: dropped (user said yes): internal function names |
| docs/SPEC.md:72 | Every request uses them. | R-API-03 (area API) |
| docs/SPEC.md:72 | The raw data stages and the processing blocks take the objects: the engine passes each block the groups its `scenario` names, from `scenario_groups()` (`schemas/raw_data.py`), plus the run settings. | dropped (user said yes): internal wiring between the engine and the blocks (function and module names), no user-visible behaviour |
| docs/SPEC.md:72 | The other stages take flat keyword arguments through `flat_fields()` (`schemas/groups.py`). | dropped (user said yes): internal function name, no behaviour |
| docs/SPEC.md:74 | The stepper UI is generated from the selected pipeline and can drill from a stage down into its primitives. | dropped (user said yes): false, no stepper UI exists in the code (the Processing canvas replaced it; the steps of a stage come behind its "?" button: R-API-17, area API) |
| docs/SPEC.md:74 | Equation control is the point of the atomicity: every function's math and output must be inspectable. | Purpose (index); Success criteria (index, every primitive shows its equation) |
| docs/SPEC.md:204 | `## Processing canvas` | R-PRC (area title) |
| docs/SPEC.md:205 | Design (grilling session, see DECISIONS.md): the Processing workspace is a block-diagram canvas that replaces the stepper. | R-PRC-01; "grilling session, see DECISIONS.md" and "replaces the stepper": D-entry candidate (history) |
| docs/SPEC.md:206 | Topology: a DAG with fan-out only. | R-PRC-02 |
| docs/SPEC.md:206 | Raw data is the one source; every other block has exactly one data input; | R-PRC-02 |
| docs/SPEC.md:206 | no cycles; | R-PRC-02, R-PRC-04 |
| docs/SPEC.md:206 | at most 32 nodes. | R-PRC-03, R-PRC-04 |
| docs/SPEC.md:207 | Blocks are stages. | Glossary (Block) |
| docs/SPEC.md:207 | Range and azimuth FFT/IFFT are blocks, so intermediates such as the range-Doppler image are visible. | R-PRC-10; the reason "so ... visible": D-entry candidate |
| docs/SPEC.md:207 | A wire joining incompatible domains is refused with a hint (and rejected by the API). | R-PRC-12, R-PRC-13, R-PRC-04 |
| docs/SPEC.md:208 | Groups: a complete algorithm (RDA first: range FFT, range compression, range IFFT, azimuth FFT, RCMC, azimuth compression, azimuth IFFT; sinc RCMC, no SRC) is a collapsible group node defined by a backend pipeline. | R-PRC-14; the RDA chain and "sinc RCMC, no SRC": R-FOC-03 (area FOC); "RDA first": dropped (user said yes): history, other algorithms are now in the palette |
| docs/SPEC.md:208 | Expanding it shows its blocks inline in a frame. | R-PRC-16 |
| docs/SPEC.md:209 | Display: viridis dB magnitude (0 to -40 dB from the node's peak, block-maximum decimation to at most 1024 pixels per axis) for every node, | R-PRC-23; the colormap and range are also R-APP-06 (area APP) |
| docs/SPEC.md:209 | plus phase (gray) | R-PRC-24 |
| docs/SPEC.md:209 | and, for Raw data, the real part (gray), | R-PRC-25 (the code shows it for both source nodes, Raw data and Real data: written as "a source node") |
| docs/SPEC.md:209 | each with a colorbar, | R-APP-07 (area APP) |
| docs/SPEC.md:209 | a per-block caption | R-PRC-26 |
| docs/SPEC.md:209 | and axes in metres or MHz/Hz. | R-APP-08 (area APP) |
| docs/SPEC.md:209 | Dragging a rectangle on any plot of the node shown in the details panel re-renders that window from `POST /processing/image` at full resolution (up to 1024 samples per axis); | R-PRC-28 |
| docs/SPEC.md:209 | Reset zoom returns to the full view. | R-PRC-29 |
| docs/SPEC.md:209 | Phase and real part are fetched only for that node, after the run ends. | R-PRC-30 |
| docs/SPEC.md:209 | A Point-target analysis sink block gives the final result: chips, cuts, IRW/PSLR/ISLR against rho_r and rho_a. | R-PTA (area PTA); sink: R-PRC-11 |
| docs/SPEC.md:209 | With receiver noise on, the analysis view notes that PSLR and ISLR include the noise floor and adds an Image SNR card (ideal, expected, measured, measured − expected, in dB; a gap over 3 dB is amber). | R-PTA (area PTA) |
| docs/SPEC.md:210 | Parameters are per block, with 'Same as Signal' for window, beta and filter design. | R-PRC-46, R-PRC-47, R-PRC-48 |
| docs/SPEC.md:210 | The graph reruns 300 ms after any change. | R-PRC-51 |
| docs/SPEC.md:211 | Server: full matrices in an LRU keyed by the hash of the node's upstream | R-PRC-55, R-PRC-57 |
| docs/SPEC.md:211 | (1 GiB); | dropped (user said yes): false today, the matrix cache is bounded by one eighth of the machine's RAM (`matrix_cache_bytes` in `core/machine.py`, overridable by `MATRIX_CACHE_BYTES`), a machine limit that belongs to BG |
| docs/SPEC.md:211 | views cached; | R-PRC-56 |
| docs/SPEC.md:211 | one graph at a time. | R-PRC-58; Constraints (already there) |
| docs/SPEC.md:212 | Persistence: the graph is part of the scenario (`v4`), | R-PRC-79; "`v4`": dropped (user said yes): stale, the storage key is `sar-sim:scenario:v9` in the code and its version belongs to R-API-21 |
| docs/SPEC.md:212 | default Raw data -> RDA -> Point-target analysis. | R-PRC-80 |
| docs/SPEC.md:217 | Implemented (timing): every node result carries `timing` (`compute_seconds` = wall time of the block call only, | R-PRC-73; "Implemented (timing)": dropped (user said yes): history label |
| docs/SPEC.md:217 | live in `evaluate` or in the worker around `run_chunked`/the block call; | R-PRC-73 (live); the worker: R-BG (area BG); `evaluate`, `run_chunked`: dropped (user said yes): internal names |
| docs/SPEC.md:217 | `cached`; `measured_in` live/job; `pixels_summed` for Back-projection), | R-PRC-73 |
| docs/SPEC.md:217 | stored with cached results (`NODE_TIMING` live, `timing.json` in the store) and in `JobOut.timings`. | R-PRC-74 (live); `timing.json` and `JobOut.timings`: R-BG (area BG); `NODE_TIMING`: dropped (user said yes): internal name |
| docs/SPEC.md:217 | Cards show the time or "cached · time", | R-PRC-75 |
| docs/SPEC.md:217 | the last image node of each branch the path total from the block after Raw data (notes for cached nodes and mixed live/job), | R-PRC-77 |
| docs/SPEC.md:217 | Back-projection its pixels summed, time per pixel and estimated full-image time. | R-PRC-78 |
| docs/SPEC.md:217 | "Re-run without cache" sends `fresh=true` to `/processing/run` or `/processing/jobs`: every node except Raw data recomputes. | R-PRC-54, R-PRC-59; `/processing/jobs`: R-BG (area BG) |
| docs/SPEC.md:221 | Implemented (T3): `@xyflow/react` 12.12.0 (pinned). | dropped (user said yes): library version, kept in `web/package.json`; "Implemented (T3)": history label |
| docs/SPEC.md:221 | The graph in the scenario is the single source of truth; React Flow nodes and edges are derived from it, with only node sizes, drag positions and the selected wire kept beside it, | R-PRC-79; the derivation of React Flow nodes: dropped (user said yes): internal design |
| docs/SPEC.md:221 | and positions written back at drag end. | R-PRC-82 |
| docs/SPEC.md:221 | A floating glass palette lists the blocks by category and the catalog pipelines; | R-PRC-31, R-PRC-14 |
| docs/SPEC.md:221 | entries are dragged onto the canvas and wired by hand. | R-PRC-32 |
| docs/SPEC.md:221 | Each card has a grab strip along each side (16 px wide, full height, centred on the edge, with a 14 px round port at mid-height; a sky band on hover): | R-PRC-34 |
| docs/SPEC.md:221 | pressing anywhere on the right strip starts a wire out, and on the left strip a wire back to the block that should feed it; | R-PRC-35, R-PRC-36 |
| docs/SPEC.md:221 | inner blocks of an expanded group show muted 6 px dots. | R-PRC-37 |
| docs/SPEC.md:221 | While a wire is dragged the whole card is its drop zone (as an input, or as an output when the wire starts at an input port); cards that accept it get a sky ring and the others fade. | R-PRC-38 |
| docs/SPEC.md:221 | Clicking a wire selects it (sky, drawn above the cards) with a grab dot at each end: | R-PRC-40 |
| docs/SPEC.md:221 | dragging a dot onto another card moves that end, | R-PRC-41 |
| docs/SPEC.md:221 | dropping it off every card removes the wire, | R-PRC-42 |
| docs/SPEC.md:221 | and a card that refuses it keeps the wire and shows the hint. | R-PRC-43 |
| docs/SPEC.md:221 | While a job runs the ports dim and wires cannot be drawn or moved. | R-BG (area BG) |
| docs/SPEC.md:221 | A new wire into a node replaces its input; | R-PRC-39 |
| docs/SPEC.md:221 | a refused wire (wrong domain, loop, into Raw data, out of a sink) is never created and a hint shows the API's reason plus a fix, for example 'range_compression needs range frequency, got range time. Add a Range FFT before it.'. | R-PRC-12, R-PRC-13; the example is reworded with the block title "Range matched filter" (the code builds the hint from the title, not the id; the id example is stale) |
| docs/SPEC.md:221 | Delete or Backspace removes the selected block or wire (not Raw data); | R-PRC-44 |
| docs/SPEC.md:221 | at most 32 blocks, a group counting each of its blocks. | R-PRC-03, R-PRC-33 |
| docs/SPEC.md:221 | Only the part connected to Raw data is sent. | R-PRC-06 |
| docs/SPEC.md:221 | A group expands inline (nodes to its right shift by the extra width); | R-PRC-16 |
| docs/SPEC.md:221 | its inner blocks show thumbnails and open their views and params when clicked, | R-PRC-17, R-PRC-18 |
| docs/SPEC.md:221 | which marks the group custom ('Restore defaults' undoes it); | R-PRC-19, R-PRC-20 |
| docs/SPEC.md:221 | 'Ungroup' turns it into ordinary wired blocks; | R-PRC-21 |
| docs/SPEC.md:221 | inner blocks cannot be wired out. | R-PRC-22 |
| docs/SPEC.md:221 | Range matched filter and Azimuth matched filter (and the two correlation blocks, for the window only) have one 'Same as Signal' switch each, on by default (window, beta, Taylor; plus filter design for range); | R-PRC-47, R-PRC-48 (the code also gives Back-projection the same switch: R-FOC-45 and line 215) |
| docs/SPEC.md:221 | turning it off copies Signal's values. | R-PRC-49 |
| docs/SPEC.md:221 | The graph reruns 300 ms after any change with one request in flight, keeping the last good image of every node. | R-PRC-51, R-PRC-52, R-PRC-53 |
| docs/SPEC.md:221 | The graph lives only in `localStorage` (`v4`); | R-PRC-79; "`v4`": dropped (user said yes): stale key, see line 212 |
| docs/SPEC.md:221 | scenario files are not implemented yet. | dropped (user said yes): stale as a statement of the graph's storage, the whole scenario with its graph is exported and imported as preset files (`web/src/components/presets/PresetsMenu.tsx`; area PRE) |
| code: web/src/components/processing/flow.ts:viewCaption | A node card shows the matrix size and the domain of each axis in its caption (`rows×cols · rg t\|f · az t\|f`), a status dot and a thumbnail | R-PRC-27 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/Palette.tsx:136 | "Reset to default" in the palette asks to confirm, then replaces the graph with the default one | R-PRC-45 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/processing.py:86 | Window parameters of a block are bounded (Kaiser beta 0 to 20, Taylor n-bar 1 to 20, Taylor sidelobe level above 0 up to 120 dB, window name one of five) and rejected with 422 outside | R-PRC-50 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/flow.ts:groupTiming | A collapsed group card shows the sum of the block times of its blocks | R-PRC-76 (code-only, kept only with the user's yes) |
| code: web/src/lib/processing/graph.ts:parseGraph | A stored graph that is inconsistent (bad ids, two sources, a loop, a sink read, more than 32 blocks) loads as the default graph | R-PRC-81 (code-only, kept only with the user's yes) |

## Area FOC (`docs/spec/focusing.md`)

Rows for lines 213-216, 218-220 and 256-262 of the old spec. Theory docs written for this area: `rda.md`, `squint-correction.md`, `time-domain-compression.md`, `backprojection.md` (in `proposal/docs/theory/`). Lines 30, 31, 66-74, 204-212, 217 and 221 are in `mapping-PRC.md`.

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:213 | Implemented (squint correction): the `squint_correction` block (range frequency, slow time) | R-FOC-19; "Implemented (squint correction)": dropped (user said yes): history label |
| docs/SPEC.md:213 | multiplies the range-compressed spectrum by `exp{-j 4 pi (f_0 + f_tau) V_r sin(theta_rc) (eta - eta_ref)/c}`, | R-FOC-20; theory: docs/theory/squint-correction.md eq. (1) |
| docs/SPEC.md:213 | `eta_ref = -R_0c tan(theta_rc)/V_r`. | R-FOC-20; theory: docs/theory/squint-correction.md eq. (2) |
| docs/SPEC.md:213 | It removes the linear range walk and moves the Doppler centroid to 0 Hz; the data are flagged `squint_corrected`. | R-FOC-21 |
| docs/SPEC.md:213 | Azimuth FFT then centres on 0 Hz, | R-FOC-10 |
| docs/SPEC.md:213 | RCMC uses the exact residual migration, | R-FOC-15 |
| docs/SPEC.md:213 | azimuth compression the exact filter of the corrected geometry, | R-FOC-18 |
| docs/SPEC.md:213 | and each target focuses at its beam-centre crossing `(x_w, R_w) = (x - R_0 tan(theta_rc), R_0 cos(theta_rc) + R_0c sin^2(theta_rc)/cos(theta_rc) + x sin(theta_rc))` (the image is skewed by `x sin(theta_rc)`). | R-FOC-23; theory: docs/theory/squint-correction.md eq. (3) |
| docs/SPEC.md:213 | The `rda_squint` pipeline ("Squinted RDA") inserts the block after range compression. | R-FOC-24 |
| docs/SPEC.md:213 | Measured: default 1 deg gives IRW 1.563/0.646 m, PSLR -20.90/-27.66 dB, errors below 0.02 m (plain RDA: PSLR_a -24.9 dB, +0.13 m); | test-case candidate: docs/theory/squint-correction.md |
| docs/SPEC.md:213 | default 3 deg and Table 6 3.5 deg, which the plain RDA places outside the image, now focus (PSLR_a -27.67 / -28.33 dB); | test-case candidate: docs/theory/squint-correction.md |
| docs/SPEC.md:213 | RADARSAT-1 (-1.584 deg) gives IRW 5.197/9.70 m, PSLR_a -28.29 dB. | test-case candidate: docs/theory/squint-correction.md |
| docs/SPEC.md:214 | Implemented (time-domain compression): `range_correlation` (range time, any azimuth domain; rows) | R-FOC-26; "Implemented (time-domain compression)": dropped (user said yes): history label |
| docs/SPEC.md:214 | and `azimuth_correlation` (range and azimuth time, after RCMC and the Azimuth IFFT; columns) | R-FOC-30 |
| docs/SPEC.md:214 | compress by direct correlation with a replica instead of FFT, filter product and IFFT, | R-FOC-27, R-FOC-31; theory: docs/theory/time-domain-compression.md eq. (1) |
| docs/SPEC.md:214 | so the frequency path stays the Range FFT, Range matched filter, Range IFFT chain and the two are compared by fan-out on the canvas. | R-FOC-01, R-FOC-03 (the chain); fan-out: R-PRC-02 (area PRC); "so ... compared": D-entry candidate (reason) |
| docs/SPEC.md:214 | The `rda_time` pipeline ("Time-domain RDA") is `range_correlation`, `azimuth_fft`, `rcmc`, `azimuth_ifft`, `azimuth_correlation`; | R-FOC-37 |
| docs/SPEC.md:214 | it is in the palette only, the default graph is unchanged. | R-FOC-50 |
| docs/SPEC.md:214 | Both blocks take the window params with one 'Same as Signal' switch each, on by default (no filter design in time: the replica is the filter); | R-PRC-47, R-PRC-48 (area PRC); "no filter design in time: the replica is the filter": R-PRC-48 (the switch carries no filter design for the correlation blocks) |
| docs/SPEC.md:214 | Azimuth correlation also takes `reference_range` (per_bin \| scene_centre) | R-FOC-35 |
| docs/SPEC.md:214 | and `replica` (parabolic, the default, reproduces the Azimuth matched filter; hyperbolic, the exact range history). | R-FOC-33, R-FOC-34 |
| docs/SPEC.md:214 | Both record L_r / L_a. | R-PTA (area PTA) |
| docs/SPEC.md:214 | Azimuth correlation refuses squint-corrected data for now: the node ends in `error` with the message and the nodes below it are `blocked`. | R-FOC-36; "for now": dropped (user said yes): history wording |
| docs/SPEC.md:214 | The block titles of the frequency path are now "Range matched filter" and "Azimuth matched filter" (ids `range_compression` and `azimuth_compression` unchanged). | R-FOC-02; "are now": dropped (user said yes): history wording |
| docs/SPEC.md:214 | Measured on the default scene: Range correlation equals Range FFT, Range matched filter and Range IFFT within 2e-7 of the peak (rectangular and Kaiser); | test-case candidate: docs/theory/time-domain-compression.md |
| docs/SPEC.md:214 | the parabolic Azimuth correlation matches the Azimuth matched filter path (chip max difference 9.3e-4 of the peak, peak magnitude ratio 1.0001, peak phase +pi/4) with the same 0.130 m PTA azimuth error; | test-case candidate: docs/theory/time-domain-compression.md |
| docs/SPEC.md:214 | the hyperbolic one has a 0.000 m azimuth error and a peak 8.5% (rectangular) / 6.6% (Kaiser) higher; | test-case candidate: docs/theory/time-domain-compression.md |
| docs/SPEC.md:214 | L_a is -1.7776 dB (rectangular) and -1.6671 dB (Kaiser 2.5) in time against -1.7766 / -1.6663 dB in frequency; | test-case candidate: docs/theory/time-domain-compression.md |
| docs/SPEC.md:214 | about 1.6 s for range correlation (M = 1200 lags) and 4 s for azimuth correlation (M = 2085 lags) on the full 4591 x 1231 matrix. | the lag counts and the matrix size: test-case candidate: docs/theory/time-domain-compression.md; the times "1.6 s" and "4 s": dropped (user said yes): measured run times that drift (see `docs/benchmarks/processors.md`) |
| docs/SPEC.md:215 | Implemented (back-projection): the `backprojection` block ("Back-projection", azimuth section) | R-FOC-38; "Implemented (back-projection)": dropped (user said yes): history label |
| docs/SPEC.md:215 | and the `backprojection` group ("Back-projection" = `range_correlation`, `backprojection`; palette only, no FFT anywhere). | R-FOC-48, R-FOC-50 |
| docs/SPEC.md:215 | It takes range-compressed time × time data and, for each pixel (η_a, R_0 = cτ/2), sums the pulses of the same exposure T_a around η_c and the same window as the Azimuth matched filter ('Same as Signal' switch), | R-FOC-38, R-FOC-39; theory: docs/theory/backprojection.md eq. (3); 'Same as Signal': R-PRC-47 (area PRC) |
| docs/SPEC.md:215 | each read at the exact range R_n = sqrt(R_0² + V_r²(η_n − η_a)²) | R-FOC-40; theory: docs/theory/backprojection.md eq. (1) |
| docs/SPEC.md:215 | with an 8-tap Kaiser sinc (`sinc_interpolate_at`, the RCMC kernel table) | R-FOC-41; theory: docs/theory/backprojection.md eq. (2); `sinc_interpolate_at`: dropped (user said yes): internal function name |
| docs/SPEC.md:215 | and multiplied by exp(+j4π(R_n − R_0 cos θ_rc)/λ), with gain √K_a/PRF (`backprojection_sum`). | R-FOC-39; theory: docs/theory/backprojection.md eq. (3); `backprojection_sum`: dropped (user said yes): internal function name |
| docs/SPEC.md:215 | The phase is referenced to R_0 cos θ_rc so the image has no range phase ramp (its peak phase is arbitrary, as in the RDA). | R-FOC-42 (the peak phase being arbitrary: In words of docs/theory/backprojection.md eq. (3)) |
| docs/SPEC.md:215 | The image is on the zero-Doppler grid: its azimuth axis starts round(R_0c tan θ_rc PRF/V_r) rows after the input's (1255 rows in the default scene, 0 at broadside), | R-FOC-43; theory: docs/theory/backprojection.md eq. (4); "1255 rows in the default scene, 0 at broadside": test-case candidate: docs/theory/backprojection.md |
| docs/SPEC.md:215 | so squinted targets focus inside it without squint correction; squint-corrected data are refused. | R-FOC-43, R-FOC-44 |
| docs/SPEC.md:215 | Params: window, `region` (`targets`, the default: `patch_size` × `patch_size` patches, 128 by default, around each target's expected cell, zeros elsewhere; `full`: every pixel), `interpolation_taps` (8), `interpolation_beta` (2.5). | R-FOC-45, R-FOC-46, R-FOC-47 |
| docs/SPEC.md:215 | A graph with a `full` Back-projection always runs as a background job (`background_reason = "full_backprojection"`); the worker hands the block the whole input matrix (chunk mode `matrix`) and the block reports progress per 64-row tile. | R-BG (area BG) |
| docs/SPEC.md:215 | Measured on the default scene (rectangular windows, `region = targets`, 3.5–3.9 s): azimuth error 0.000 m, range error 0.021 m, IRW_r 1.330 m, PSLR_r −13.29 dB, IRW_a 0.551 m, PSLR_a −17.80 dB (hyperbolic Azimuth correlation path: 0.551 m, −17.78 dB), L_a −1.7776 dB; | test-case candidate: docs/theory/backprojection.md; "3.5–3.9 s": dropped (user said yes): measured run time that drifts |
| docs/SPEC.md:215 | at 10° squint without squint correction: azimuth error 0.000 m, range error 0.021 m, IRW_a 0.576 m. | test-case candidate: docs/theory/backprojection.md |
| docs/SPEC.md:215 | Plan 2 adds the in-app timing and Plan 3 a benchmark script (`docs/changes/backprojection/plan.md`, Decisions 9 and 10). | D-entry candidate (history of plans); the timing and the script: R-PRC-73 to R-PRC-78 (area PRC), R-FOC-51 |
| docs/SPEC.md:216 | Implemented (benchmark): `api/scripts/benchmark_processors.py` times RDA, Time-domain RDA, Back-projection targets and full (block calls only, Raw data in its own column) | R-FOC-51; "Implemented (benchmark)": dropped (user said yes): history label |
| docs/SPEC.md:216 | on the default scene and on 256–4096 pulses (manual flight centred on the aperture), | R-FOC-52 |
| docs/SPEC.md:216 | median of 3 repeats, every run computed in full; | R-FOC-53 |
| docs/SPEC.md:216 | results in `docs/benchmarks/processors.md` and `.csv` with host and CPU; | R-FOC-54 |
| docs/SPEC.md:216 | `--quick` runs 256 and 512 pulses once into `tmp/benchmarks/`. | R-FOC-55 |
| docs/SPEC.md:218 | Motion compensation is deferred; | Assumption (FOC) |
| docs/SPEC.md:218 | the tilt of the raw data is nominal range cell migration, corrected by RCMC. | Assumption (FOC); R-FOC-11 |
| docs/SPEC.md:219 | Implemented (T1): `range_fft`, `range_ifft`, `azimuth_fft`, `azimuth_ifft`, `range_compression` and the `raw_data` source. | R-FOC-01; the `raw_data` source: R-RAW (area RAW); "Implemented (T1)": dropped (user said yes): history label |
| docs/SPEC.md:219 | Range FFT length 2464 and azimuth FFT length 9216 for the default scene; | R-FOC-05; test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:219 | the azimuth FFT is centred on `k_c = 4203` (`f_etac = 273.61 Hz`, Doppler axis from -26.4 Hz to 573.6 Hz); | R-FOC-09; test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:219 | the beam-centre row 2296 compresses at range column 604 (604.20 expected), with peak 0.955 T (rectangular window) or 0.711 T (Kaiser 2.5). | test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | Implemented (T2): `rcmc`, `azimuth_compression`, `point_target_analysis_2d` and the `rda` pipeline. | R-FOC-01, R-FOC-03; `point_target_analysis_2d`: R-PTA (area PTA); "Implemented (T2)": dropped (user said yes): history label |
| docs/SPEC.md:220 | In the default scene the range-Doppler migration is 4.56 m at `f_etac` and 14.94 m at the upper 3 dB Doppler edge (range cell 1.249 m); | test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | over the 3 dB band the range peak spans columns 601 to 613 before RCMC and sits in column 601 (600.55 expected) after it. | test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | The focused centre target peaks at row 3551, column 601. | test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | Rectangular windows: IRW_r 1.330 m (rho_r 1.328 m), IRW_a 0.552 m (rho_a 0.5 m, widened by the two-way antenna taper), PSLR -13.24 / -16.2 dB, ISLR -10.57 / -15.3 dB; | test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | Kaiser 2.5 in both axes (block defaults): IRW_r 1.562 m, IRW_a 0.648 m, PSLR -20.9 / -24.9 dB. | test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | Position error +0.13 m in azimuth (the parabolic filter fits K_a at `f_etac`) and +0.02 m in range. | test-case candidate: docs/theory/rda.md; "the parabolic filter fits K_a at f_etac": Assumptions of docs/theory/rda.md |
| docs/SPEC.md:220 | Without RCMC the peak drops 3.8 times and IRW_r grows to 2.24 m; | test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | with the scene-centre reference a target 1000 m farther in ground range defocuses (peak / 6) and shifts about 10 m in azimuth. | R-FOC-14, R-FOC-17 (the `scene_centre` reference); test-case candidate: docs/theory/rda.md |
| docs/SPEC.md:220 | A full RDA run of the default scene takes about 7 s in process (10.3 s before the performance pass); | dropped (user said yes): measured run time and performance-pass history, drift (see `docs/benchmarks/processors.md`) |
| docs/SPEC.md:220 | downstream edits reuse cached matrices. | R-PRC-57 (area PRC) |
| docs/SPEC.md:256 | Axis transforms: `fourier_transform_axis` pads with zeros at the end of the axis, puts `t = 0` at index `floor(N/2)` of the padded line and rolls the output by `-k_c` so bin `k_c` sits at the middle; | R-FOC-06; theory: docs/theory/rda.md eq. (2) |
| docs/SPEC.md:256 | `inverse_fourier_transform_axis` undoes the roll and keeps the first `n` samples. | R-FOC-07; theory: docs/theory/rda.md eq. (3) |
| docs/SPEC.md:256 | Frequency bin `k` is at `(k + k_c - floor(N/2)) f_s/N`. | R-FOC-08; theory: docs/theory/rda.md eq. (5) |
| docs/SPEC.md:257 | RCMC: `Delta R = lambda^2 R_0 f_eta^2/(8 V_r^2)` (C&W 6.25) on the absolute Doppler axis, | R-FOC-11; theory: docs/theory/rda.md eq. (6) |
| docs/SPEC.md:257 | shift `2 Delta R f_s/c` samples, | R-FOC-12; theory: docs/theory/rda.md eq. (7) |
| docs/SPEC.md:257 | 8-tap sinc kernel tapered by a Kaiser window (beta = 2.5), normalised to unit gain and tabulated every 1/256 sample; samples outside the gate are zero. | R-FOC-13; theory: docs/theory/rda.md eq. (8) |
| docs/SPEC.md:258 | Squint correction: `S_w = S exp{-j 4 pi (f_0 + f_tau) V_r sin(theta_rc) (eta - eta_ref)/c}`; | R-FOC-20; theory: docs/theory/squint-correction.md eq. (1) |
| docs/SPEC.md:258 | residual migration `Delta R = R_0 [(1 - sin(theta_rc) sin(theta_eta))/cos(theta_eta) - cos(theta_rc)]`, `sin(theta_eta) = sin(theta_rc) + lambda f/(2 V_r)`; | R-FOC-15; theory: docs/theory/squint-correction.md eq. (4), eq. (5) |
| docs/SPEC.md:258 | filter `W_a exp{j (4 pi R_0/lambda)[cos(theta_eta) - cos(theta_rc) + (lambda f/(2 V_r)) tan(theta_rc)]}`; | R-FOC-18; theory: docs/theory/squint-correction.md eq. (6) |
| docs/SPEC.md:258 | column range `R_0 = (R - R_0c sin^2(theta_rc)/cos(theta_rc))/cos(theta_rc)`. | R-FOC-22; theory: docs/theory/squint-correction.md eq. (7) |
| docs/SPEC.md:259 | Azimuth matched filter: `H = W_a(f_eta) exp(-j pi f_eta^2/K_a(R_0))`, | R-FOC-16; theory: docs/theory/rda.md eq. (9) |
| docs/SPEC.md:259 | K_a of (5.39) per range bin (or at the scene centre), | R-FOC-17; K_a itself: R-SCN-26 (area SCN) |
| docs/SPEC.md:259 | window over `f_etac +/- Delta f_dop/2`. | R-FOC-16 |
| docs/SPEC.md:260 | `replica_correlation`: `y_n = (1/f_s) sum_i x_{n+l_0+i} w_i conj(r_i)` (x = 0 outside the line), | R-FOC-27, R-FOC-31; theory: docs/theory/time-domain-compression.md eq. (1) |
| docs/SPEC.md:260 | computed directly (`np.correlate`, O(N M)); | dropped (user said yes): implementation detail (function name); the cost $N M$ is in the In words of docs/theory/time-domain-compression.md eq. (1) |
| docs/SPEC.md:260 | with the default zero padding (N >= 2n) it equals the IFFT of the spectrum times `conj(FT{w r})`, whose `1/f_s` scaling the range path has too. | R-FOC-29; theory: docs/theory/time-domain-compression.md eq. (2); "N >= 2n": R-FOC-05 |
| docs/SPEC.md:260 | Replica lags satisfy `-L/2 <= l/f_s - t_c < L/2` (the mask of the windows and the chirp). | R-FOC-28; theory: docs/theory/time-domain-compression.md eq. (3) |
| docs/SPEC.md:261 | Azimuth replicas: both span `[eta_c - T_a/2, eta_c + T_a/2)` at the PRF, with `eta_c = -R_0 tan(theta_rc)/V_r` and `T_a` of (5.38) (`T_a = Delta f_dop/K_a`), | R-FOC-32; theory: docs/theory/time-domain-compression.md eq. (4); `T_a` itself: R-SCN-26 (area SCN) |
| docs/SPEC.md:261 | and have gain `sqrt(K_a)` so that `|FT{r}| ~ W_a` and the time path keeps the gain of the frequency path. | R-FOC-33, R-FOC-34 (the gain is in docs/theory/time-domain-compression.md eq. (5) and eq. (6)); "so that ...": reason, in the In words |
| docs/SPEC.md:261 | Parabolic: `exp(-j pi K_a eta^2)`; its compressed peak phase is +pi/4 above the Azimuth matched filter's (the frequency filter drops the stationary-phase constant) and the azimuth error is 0.13 m on both paths. | R-FOC-33; theory: docs/theory/time-domain-compression.md eq. (5); +pi/4 and 0.13 m: test-case candidate: docs/theory/time-domain-compression.md |
| docs/SPEC.md:261 | Hyperbolic: `exp{-j 4 pi [R(eta) - R_0]/lambda}`, evaluated as `V^2 eta^2/(R + R_0)` without cancellation; azimuth error 0.00 m. | R-FOC-34; theory: docs/theory/time-domain-compression.md eq. (6); 0.00 m: test-case candidate: docs/theory/time-domain-compression.md |
| docs/SPEC.md:262 | L_a in time: computed once at the scene-centre `R_0` with the Doppler offsets `Delta f_k = -K_a(eta_k - eta_c)`, the same formula as the Azimuth matched filter: | R-PTA (area PTA): the SNR loss L_a |
| docs/SPEC.md:262 | -1.7776 dB rectangular, -1.6671 dB Kaiser 2.5. | test-case candidate: docs/theory/time-domain-compression.md (also R-PTA, area PTA) |
| code: api/src/sar_sim/stages/transforms.py | Range FFT accepts range time and produces range frequency, Range IFFT the reverse, Azimuth FFT accepts azimuth time and produces azimuth frequency, Azimuth IFFT the reverse, each leaving the other axis unchanged | R-FOC-04 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/squint_correction.py | A second Squint correction in a chain ends in `error` ("The squint is already corrected upstream; use one Squint correction block per chain.") | R-FOC-25 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/processing.py:151 | Back-projection `patch_size` 16 to 512, `interpolation_taps` even 2 to 16, `interpolation_beta` 0 to 20, rejected with 422 outside | R-FOC-49 (code-only, kept only with the user's yes) |

## Area BG (`docs/spec/background.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:30 | It also returns `mode` (`live`, or `background` when the Raw data output, after presum, has more than `live_limit` samples, the machine-derived live cap, 2^24 here), | R-BG-02; "2^24 here": dropped (user said yes): machine-specific example value |
| docs/SPEC.md:30 | `request_key` (sha256 of the request; a job with the same key ran this graph), | R-BG-03, R-BG-04 |
| docs/SPEC.md:30 | `raw_samples`, `live_limit` and `background_limit` (machine-derived too, 2^29 here). | R-BG-03; "2^29 here": dropped (user said yes): machine-specific example value |
| docs/SPEC.md:30 | In background mode nothing is computed: each node is `done` with its stored view or analysis, or `pending`; | R-BG-05 |
| docs/SPEC.md:30 | over `background_limit` the source node is `error` (the cap message) and the rest `blocked`. | R-BG-06 |
| docs/SPEC.md:30 | `POST /stages/raw_data_grid` also returns `background_limit`. | R-BG-07 |
| code: api/src/sar_sim/routers/processing.py:73 | `background_reason`: a Back-projection node with region `full` always runs as a job (`full_backprojection`), else `samples` over the live cap | R-BG-08 (code-only, kept only with the user's yes) |
| docs/SPEC.md:31 | In background mode it serves the stored full-view `phase` or `real` image; | R-BG-09 |
| docs/SPEC.md:31 | a window (zoom), `magnitude` (it comes with `/processing/run`) or an image that was not stored is 422. | R-BG-10 |
| docs/SPEC.md:32 | Background jobs: `POST /processing/jobs` takes a `ProcessingRequest` and starts a worker process that runs the graph block by block and stores every node on disk | R-BG-11 |
| docs/SPEC.md:32 | (422 for a graph that fits the live cap or is over the background cap, 409 while a job runs); | R-BG-12, R-BG-13 |
| docs/SPEC.md:32 | `GET /processing/jobs/current` returns the job state (`idle`, `running`, `done`, `error`, `cancelled`), per-node status, errors, the block running now and its `progress` (fraction of its chunks done); | R-BG-16 |
| docs/SPEC.md:32 | `POST /processing/jobs/current/cancel` terminates the worker; | R-BG-17 |
| docs/SPEC.md:32 | `GET /processing/store` returns the folder, node count, bytes and budget; | R-BG-22 |
| docs/SPEC.md:32 | `GET /processing/machine` returns the cores, memory and free disk of the API machine and the limits derived from them; | R-BG-25 |
| docs/SPEC.md:32 | `POST /processing/store/clear` deletes every stored node (409 while a job runs). | R-BG-23, R-BG-24 |
| docs/SPEC.md:32 | POST, not DELETE, because CORS allows only GET and POST. | R-API-10 (area API: GET and POST only); reason: D-entry candidate |
| docs/SPEC.md:32 | See Background processing. | dropped (user said yes): cross-reference to this area |
| docs/SPEC.md:224 | `## Background processing` | Area title (R-BG) |
| docs/SPEC.md:225 | Design (grilling 2026-10-31 for T1, 2026-11-01 for T2; see DECISIONS.md). | D-entry candidate (history, dates) |
| docs/SPEC.md:225 | A graph whose Raw data output (after presum) has more than the live cap of samples no longer runs live: | R-BG-02, R-BG-05 |
| docs/SPEC.md:225 | the Processing canvas offers "Run in background", | R-BG-71 |
| docs/SPEC.md:225 | a worker process runs the graph block by block out of core (chunks read from and written to `.npy` memmaps, up to the background cap), | R-BG-11, R-BG-12, R-BG-32 |
| docs/SPEC.md:225 | saves every node's matrix and static views, and the canvas shows them as static rasters (no zoom). | R-BG-46, R-BG-49, R-BG-71 |
| docs/SPEC.md:225 | At or under the live cap nothing changes (live, RAM, drag-to-zoom). | R-BG-01 |
| docs/SPEC.md:225 | Presum stays a suggestion, not a requirement. | Assumption (BG) |
| docs/SPEC.md:226 | `POST /processing/run` keeps its contract and adds `mode`. | R-BG-02 |
| docs/SPEC.md:226 | Live: unchanged. | R-BG-01 |
| docs/SPEC.md:226 | Background: it computes nothing; each node is `done` with its stored view or analysis, or `pending`; | R-BG-05 |
| docs/SPEC.md:226 | over the background cap the source node is `error` and the rest `blocked`. | R-BG-06 |
| docs/SPEC.md:227 | `POST /processing/jobs` starts the worker, `GET /processing/jobs/current` polls it, `POST /processing/jobs/current/cancel` stops it, `GET /processing/store` and `POST /processing/store/clear` manage the folder, `GET /processing/machine` reports the machine and its limits. | R-BG-11, R-BG-16, R-BG-17, R-BG-22, R-BG-23, R-BG-25 |
| docs/SPEC.md:227 | One job at a time, in a spawned process (`multiprocessing` `spawn`); | R-BG-14 |
| docs/SPEC.md:227 | a second start is 409; | R-BG-13 |
| docs/SPEC.md:227 | cancel terminates the process, and the next start deletes the `nodes/.tmp-*` folders and `scratch/` it left. | R-BG-17, R-BG-18 |
| docs/SPEC.md:227 | An API restart (`uvicorn --reload`, Ctrl+C on `dev.sh`, a container restart) kills a running job: | R-BG-19 (the cause; the three examples are not requirements) |
| docs/SPEC.md:227 | the next `GET /processing/jobs/current` or cancel reports the status file left `running` in `jobs/` as `error` with `RESTART_MESSAGE` ("The API restarted while the job ran; finished blocks are kept: press Run in background to continue."). | R-BG-19 |
| docs/SPEC.md:227 | Closing the browser does not stop a job; the worker belongs to the API. | R-BG-20 |
| docs/SPEC.md:228 | Chunks (T2): `ProcessingData` has `row_offset` and `col_offset`, the position of a chunk in the whole matrix; its axes always describe the whole matrix, and `row_span` / `col_span` give the rows and columns it holds. | R-BG-26; "(T2)": dropped (user said yes): plan label, history |
| docs/SPEC.md:228 | Each `@block` declares `chunk`: `rows` (each output row depends only on the same input row: Raw data, Range FFT/IFFT, Range matched filter, Range correlation, Squint correction, RCMC, Azimuth matched filter), | R-BG-27 (Real data added from the code: api/src/sar_sim/stages/real_data.py:47) |
| docs/SPEC.md:228 | `columns` (the same for columns: Azimuth FFT/IFFT, Azimuth correlation) | R-BG-28 |
| docs/SPEC.md:228 | or `whole` (needs the whole input, read from a memmap: Point-target analysis). | R-BG-29 |
| code: api/src/sar_sim/stages/backprojection.py:216 | `chunk="matrix"` (Back-projection: whole parent from a memmap, fills its output itself, reports progress) | R-BG-30 (code-only, kept only with the user's yes) |
| docs/SPEC.md:228 | The per-row and per-column values of a block (the Doppler axis of RCMC and azimuth compression, the slow time of Squint correction, the range of RCMC columns) are taken at the chunk's place. | R-BG-31 |
| docs/SPEC.md:228 | The worker slices the input from disk, calls the same block function as live mode and writes the output slice; | R-BG-32 |
| docs/SPEC.md:228 | chunks hold at most `job_ram_bytes / job_threads` (`CHUNK_OVERHEAD` = 12 copies of the input chunk). | R-BG-33 |
| docs/SPEC.md:228 | Raw data is a source: it computes `output_rows = [a, b)` of its output. | R-BG-34 |
| docs/SPEC.md:229 | Corner turn: a node is stored in the order its block writes (row blocks C order, column blocks Fortran order). | R-BG-35 |
| docs/SPEC.md:229 | When a consumer needs the other order, the worker writes a turned copy tile by tile (2048 x 2048) into `<root>/scratch/` and deletes it when the consumer ends. | R-BG-36 |
| docs/SPEC.md:230 | Threads: the chunks of a block after the first run in a thread pool of `job_threads` (physical cores); | R-BG-37 |
| docs/SPEC.md:230 | each chunk sets `FFT_WORKERS` to 1 (live mode keeps -1, every core). | R-BG-38 |
| docs/SPEC.md:230 | Measured RCMC 0.79 s to 0.47 s with 4 threads (8 threads slower); element-wise multiplies do not gain and FFTs already use every core. | D-entry candidate (measured performance, reason for the thread count) |
| docs/SPEC.md:230 | Numba kernels for RCMC and the raw echo stay a later plan. | D-entry candidate (not done) |
| docs/SPEC.md:231 | Worker: it evaluates nodes in graph order and skips stored ones. | R-BG-39 |
| docs/SPEC.md:231 | A block that raises `ValueError` or `MemoryError` marks its node `error` and its descendants `blocked`; other branches continue. | R-BG-40 |
| docs/SPEC.md:231 | Before writing a node it checks the free disk (`Not enough disk space for <title>: needs x GiB, y GiB free.`); | R-BG-41 |
| docs/SPEC.md:231 | an `ENOSPC` while writing fails the node (`Disk full while writing <title>.`). | R-BG-42 |
| docs/SPEC.md:231 | Views are rendered from the committed memmap band by band and stored before the node is committed, | R-BG-43 |
| docs/SPEC.md:231 | then the store evicts down to the budget (never this job's keys). | R-BG-44 |
| docs/SPEC.md:231 | `status.progress` is the running block's fraction of chunks, written at most every 0.5 s. | R-BG-45, R-BG-16 |
| docs/SPEC.md:231 | A worker that dies without a status is reported as an `error` job (exit code, probably out of memory). | R-BG-21 |
| docs/SPEC.md:232 | Views: when each block ends, the job renders the magnitude PNG (as live), the phase and, for Raw data, the real part, at most 1024 px per axis. | R-BG-46 (the source block, Raw data or Real data: api/src/sar_sim/background/worker.py:117) |
| docs/SPEC.md:232 | `POST /processing/image` serves the stored phase and real images. | R-BG-09 |
| docs/SPEC.md:233 | Store: `SAR_SIM_DATA_DIR`, default `<repo>/tmp/data` | R-BG-47 |
| docs/SPEC.md:233 | (NVMe, gitignored; not `/tmp`, which is tmpfs = RAM on the development machine); | D-entry candidate (reason for the default folder) |
| docs/SPEC.md:233 | Docker bind-mounts `./tmp/data` at `/data`. | R-BG-48 |
| docs/SPEC.md:233 | Layout `<root>/nodes/<upstream hash>/` with `data.npy` (complex64, C or Fortran order) and `axes.json` for a matrix, plus `view.json`, `phase.json`, `real.json` (Raw data only) or, for a sink, `analysis.json`; | R-BG-49, R-BG-50 |
| docs/SPEC.md:233 | `<root>/jobs/<id>.json` holds the job status and `<root>/scratch/` the corner-turn copies of a running job. | R-BG-51 |
| docs/SPEC.md:233 | A node folder appears atomically (written under `.tmp-<key>-<pid>`, then renamed). | R-BG-52 |
| docs/SPEC.md:233 | Every node survives API restarts, with least-recently-used eviction (reading a node refreshes it); | R-BG-53, R-BG-54 |
| docs/SPEC.md:233 | "Clear stored data" empties the store. | R-BG-55 |
| docs/SPEC.md:234 | Limits follow the machine; every one has a `SAR_SIM_*` override (a positive integer, else `ValueError` naming the variable) | R-BG-56 to R-BG-62 (overrides), R-BG-63 |
| docs/SPEC.md:234 | and the tests fix them all through the environment (`api/tests/conftest.py`): | dropped (user said yes): test-fixture detail, no product behaviour |
| docs/SPEC.md:236 | Table header: Limit / Rule / Override / This machine (4 cores, 7 GiB) | R-BG-56 to R-BG-62 (columns Limit, Rule, Override); "This machine" column: dropped (user said yes): machine-specific example values (2^24, 896 MiB, about 117 GiB, 2^29, 2^31, 4, about 0.65 GiB) |
| docs/SPEC.md:238 | `live_samples` = `pow2_floor(total_ram // (48 * 8))`, override `SAR_SIM_LIVE_SAMPLES` | R-BG-56 |
| docs/SPEC.md:239 | `matrix_cache_bytes` = `total_ram // 8`, override `SAR_SIM_MATRIX_CACHE_BYTES` | R-BG-57 |
| docs/SPEC.md:240 | `store_bytes` = `(disk_free(root) + store_used) // 2`, override `SAR_SIM_STORE_BYTES` | R-BG-58 |
| docs/SPEC.md:241 | `background_samples` = `max(live_samples, pow2_floor(store_bytes // 128))`, override `SAR_SIM_BACKGROUND_SAMPLES` | R-BG-59 |
| docs/SPEC.md:242 | `presum_input_samples` = `4 * background_samples`, override `SAR_SIM_PRESUM_INPUT_SAMPLES` | R-BG-60 |
| docs/SPEC.md:243 | `job_threads` = `physical_cores`, override `SAR_SIM_JOB_THREADS` | R-BG-61 |
| docs/SPEC.md:244 | `job_ram_bytes` = `max(2**28, available_ram // 4)`, override `SAR_SIM_JOB_RAM_BYTES` | R-BG-62 |
| docs/SPEC.md:246 | `pow2_floor(n)` is the largest power of two at most `n`. | R-BG-56, R-BG-59 (spelled out in the rules) |
| docs/SPEC.md:246 | The store budget is recomputed when a job starts and for `GET /processing/store`. | R-BG-64 |
| docs/SPEC.md:246 | Live presum streaming keeps the constant `MAX_PRESUM_INPUT_SAMPLES` (2^27) and `raw_data`'s sub-grid cap keeps `MAX_RAW_SAMPLES` (2^24). | R-BG-65 |
| docs/SPEC.md:246 | In Docker, RAM and cores are the host's (cgroup limits are not read): | R-BG-66 |
| docs/SPEC.md:246 | set the overrides in `compose.yaml` to limit a container. | README.md (already: "to restrict a container, set `SAR_SIM_*` under `api.environment`") |
| docs/SPEC.md:246 | The code is `core/machine.py` (`read_machine`, `compute_limits`) and `background/limits.py` (`current_limits`). | dropped (user said yes): code layout, no behaviour |
| docs/SPEC.md:247 | Edits: nothing runs automatically. | R-BG-67 |
| docs/SPEC.md:247 | While a job runs the scenario is locked (see Frontend); | R-BG-77 |
| docs/SPEC.md:247 | after it ends, an edited node and its descendants show as "Not run" and the next run reuses every stored node whose upstream hash is unchanged. | R-BG-68 |
| docs/SPEC.md:247 | Reopening a heavy graph shows what is stored without running anything, | R-BG-69 |
| docs/SPEC.md:247 | and a page reload re-attaches to the running job. | R-BG-70 |
| docs/SPEC.md:248 | Frontend: a bar under the Processing header ("Run in background", "Block 3/9: Range IFFT 42 % · 1:05", "Cancel", stored size, "Clear stored data"), | R-BG-72 |
| docs/SPEC.md:248 | a muted line with the machine ("4 cores · 7.0 GiB RAM · store 117 GiB · live ≤ 2^24 · background ≤ 2^29 · 4 threads") | R-BG-73; the example values: dropped (user said yes): machine-specific |
| docs/SPEC.md:248 | and node status dots (queued, running, done, error, blocked, not run); nodes appear as they finish. | R-BG-74 |
| docs/SPEC.md:248 | The job is polled app-wide by `jobStore` (1 s while it runs, 5 s otherwise, paused while the tab is hidden and fetched again on return; a failed poll keeps the last state), | R-BG-75 (the store's name: dropped (user said yes): internal name) |
| docs/SPEC.md:248 | so a job started in another tab or before a reload locks this tab too. | R-BG-76 |
| docs/SPEC.md:248 | While a job runs every scenario edit is locked: Signal, Antenna and Scene fields, target and flight editing on the map, the link budget, adding, deleting and wiring blocks, block params, Ungroup, Restore defaults, Reset to default and loading a preset (`useScenarioLocked()` disables the controls; | R-BG-77; `useScenarioLocked()`: dropped (user said yes): internal hook name |
| docs/SPEC.md:248 | switching tabs, selecting blocks, viewing results, zoom and pan, the "?" help, saving, deleting, exporting and importing presets, moving blocks, expanding groups and Cancel stay allowed). | R-BG-78 |
| docs/SPEC.md:248 | `scenarioStore.commit()` and `setScenario()` also drop any write that changes `toProcessingRequest`, so layout-only edits pass. | R-BG-79 (function names: dropped (user said yes): internal names) |
| docs/SPEC.md:248 | A glass pill fixed at the bottom centre of every page shows the running job (progress bar, "Block 3/9: Range IFFT 42 % · 1:05", Open Processing, Cancel with a confirmation) | R-BG-81, R-BG-82 |
| docs/SPEC.md:248 | and, after it ends, its outcome (done, error, cancelled or interrupted) until the user presses the dismiss button; | R-BG-83; "interrupted" = the API-restart error: Assumption (BG) |
| docs/SPEC.md:248 | the dismissed job id is kept in `localStorage` (`sar-sim:dismissed-job`). | R-BG-84 |
| docs/SPEC.md:248 | Live runs (under the live cap) never lock. | R-BG-80 |
| docs/SPEC.md:248 | Scene shows an amber note on Target placement between the live and background caps (runs in the background with static views) | R-BG-85 |
| docs/SPEC.md:248 | and a rose one over the background cap (set a presum or shorten the flight); | R-BG-86 |
| docs/SPEC.md:248 | the caps come from the API. | R-BG-87 |
| code: web/src/components/processing/ProcessingWorkspace.tsx:91 | "Re-run without cache" in background mode starts a job with `fresh=true` (API: `POST /processing/jobs?fresh=true`, api/src/sar_sim/routers/processing.py:314) | R-BG-15 (code-only, kept only with the user's yes) |

## Area MDL (`docs/spec/model.md`)

| Source file:line | Text | Destination |
| --- | --- | --- |
| docs/SPEC.md:55 | an informational page outside the workspace chain (see Equation model). | R-MDL-49 |
| docs/SPEC.md:78 | and the frontend shows them in a numbered step-by-step "?" (`StepsButton`, KaTeX), so the explanation lives with the code. | R-MDL-46; reason ("so the explanation lives with the code"): D-entry candidate (Stage steps row) |
| docs/SPEC.md:80 | The frontend renders it with KaTeX behind a small "?" button so the user can check that the math makes sense. | R-MDL-47 |
| docs/SPEC.md:82 | Each entry of a "?" equation window whose primitive is a node of the equation model has a "Show in model" link to `/model?mode=explore&node=<id>`. | R-MDL-48 (the link now also carries `chapter=<first chapter>`: web/src/components/equation/EquationButton.tsx:44) |
| docs/SPEC.md:84 | `## Equation model` | Area title (R-MDL) |
| docs/SPEC.md:85 | Purpose: audit every equation the simulator uses end to end, drawn as one connected block diagram that also tells the design story of a real radar (what a developer decides first, which equations that uses, what to watch out for). | R-MDL-01 |
| docs/SPEC.md:85 | Equations only: no live values, no generated data. | R-MDL-02 |
| docs/SPEC.md:86 | Decisions: location is the app and a docs page, both from one backend declaration served by `/catalog` (`model`); | R-MDL-03; "Decisions:" framing: D-entry candidate |
| docs/SPEC.md:86 | the docs page is generated and a test fails when it is stale. | R-MDL-04, R-MDL-05 |
| docs/SPEC.md:86 | Scope is every primitive used by a stage (133); | R-MDL-06; "(133)": dropped (user said yes): drifting count |
| docs/SPEC.md:86 | the 2 unused ones (`inverse_fourier_transform`, `separable_islr_2d`) are listed in a "Not used by any stage" docs section. | R-MDL-07 |
| docs/SPEC.md:86 | Shape: one graph, one node per equation, each primitive once, in lanes left to right (Inputs, Signal, Antenna, Geometry, Radiometry, Sampling, Echo, Range processing, Azimuth processing, Quality). | R-MDL-08 |
| docs/SPEC.md:86 | In Explore, layout is declared as lane plus order; | R-MDL-10 |
| docs/SPEC.md:86 | Story shows each chapter as a notebook of cells (see App). | R-MDL-59 |
| docs/SPEC.md:86 | The FFT and IFFT are the exception: `fourier_transform_axis` and `inverse_fourier_transform_axis` have one node per block (Range FFT, Azimuth FFT, Range IFFT, Azimuth IFFT), each naming the block stage it serves, | R-MDL-09 |
| docs/SPEC.md:86 | because the data path passes through each of them twice. | D-entry candidate (reason) |
| docs/SPEC.md:87 | Nodes: inputs (the parameters set in the Signal, Antenna, Scene, Link budget and Raw data block cards, and the Point-target analysis block's own chip size, interpolation factor and main-lobe factor, group Processing blocks), primitives and stage Steps that carry an equation. | R-MDL-11, R-MDL-12 |
| docs/SPEC.md:87 | The graph never holds a free-standing equation; Stop-and-go has no equation, so it is a note. | R-MDL-13 |
| docs/SPEC.md:87 | Node text is a declared one-sentence role plus the primitive's docstring summary. | R-MDL-14 |
| docs/SPEC.md:87 | Two stage steps are nodes because no primitive holds their equation: Doppler band (the azimuth window $W_a$) and Geometric error. | R-MDL-15; "Two" is stale (five step nodes today: Echo amplitude, Sum over targets, Add receiver noise, Doppler band, Geometric error: api/src/sar_sim/model/nodes.py), so the count is dropped (user said yes): false today |
| docs/SPEC.md:88 | Edges: an edge means the target's equation uses the quantity the source produces; `quantity` is that quantity's LaTeX symbol. | R-MDL-16 |
| docs/SPEC.md:89 | Branches: every scenario option is in the graph (antenna model, amplitude model, receiver noise, presum, flight, window, matched filter, azimuth window, squint correction, RCMC and azimuth reference range); | R-MDL-17 |
| docs/SPEC.md:89 | the app lights the active options and the docs page labels them. | R-MDL-18 |
| docs/SPEC.md:89 | A branch tags the nodes that exist for one option only; when a node serves several choices (the window equations feed the matched filter, the azimuth window and the array taper), it tags the edges instead. | R-MDL-19 |
| docs/SPEC.md:89 | An edge may carry several tags and is active only when all are (Sum over targets -> Range FFT needs presum off and noise off). | R-MDL-20 |
| docs/SPEC.md:89 | Window and Matched filter light Signal's choice plus the choice of every Range matched filter block (its own while 'Same as Signal' is off), so two options can be lit. | R-MDL-21 |
| docs/SPEC.md:89 | Squint correction is a block switch (a branch with an empty param): On when the processing graph holds a Squint correction block. | R-MDL-22 (the "empty param" is the declaration form: dropped (user said yes): internal detail) |
| docs/SPEC.md:89 | Blocks count anywhere in the graph, inside groups too; | R-MDL-22 |
| docs/SPEC.md:89 | a branch whose block is absent lights every option. | R-MDL-23 |
| docs/SPEC.md:89 | Zero padding is a note, not a branch. | R-MDL-24 |
| docs/SPEC.md:90 | Notes: assumptions and constraints attached to the nodes they affect (amber in the app). | R-MDL-25 |
| docs/SPEC.md:91 | Story: hand-declared chapters in the order a radar designer works (Waveform, Pulse compression, Phase error, Carrier and antenna, Geometry and platform, Resolution and synthetic aperture, PRF and timing, Link budget, Raw data, Presum), | R-MDL-26 |
| docs/SPEC.md:91 | each with Decide, Uses and Be aware. | R-MDL-27 |
| docs/SPEC.md:91 | The processing chapters are generated: one per block, in the merged block order of the registered pipelines | R-MDL-28 |
| docs/SPEC.md:91 | (Range correlation, Range FFT, Range matched filter, Squint correction, Range IFFT, Azimuth FFT, RCMC, Azimuth matched filter, Azimuth IFFT, Azimuth correlation), | dropped (user said yes): the enumerated order is false today (the model now orders Range FFT ... Azimuth IFFT, Azimuth correlation, Range correlation, Back-projection) and drifts with every new block; the rule is R-MDL-28 |
| docs/SPEC.md:91 | then one per analysis block (Point-target analysis). | R-MDL-28 |
| docs/SPEC.md:91 | Each takes its block's title, the Decide text and notes of its `BLOCK_STORIES` entry (`model/chapters.py`) and the nodes its stage owns (its primitives' nodes and its step and input nodes); | R-MDL-29 |
| docs/SPEC.md:91 | a block with no entry fails `build_model`. | R-MDL-30 |
| docs/SPEC.md:92 | Review: `unreviewed \| ok \| issue`, a date and a note per node id; a missing entry means unreviewed. | R-MDL-31 |
| docs/SPEC.md:92 | The user sets it during audits. | R-MDL-32 |
| docs/SPEC.md:93 | Where things live: `api/src/sar_sim/model/` (`types`, `lanes`, `notes`, `nodes`, `chapters`, `review`, `graph`, `docs`), served as `/catalog` `model`. | dropped (user said yes): code layout (the serving is R-MDL-03) |
| docs/SPEC.md:93 | `docs/MODEL.md` is generated by `cd api && uv run python -m sar_sim.model.docs` and never edited by hand. | R-MDL-04 |
| docs/SPEC.md:94 | Validation (`validate_model`, run by `build_model`): | R-MDL-33 |
| docs/SPEC.md:94 | unique lane, branch, note, node and chapter ids; | R-MDL-34 |
| docs/SPEC.md:94 | titles of letters, digits, spaces and hyphens, unique and not reserved; | R-MDL-35 |
| docs/SPEC.md:94 | known lanes, params, primitives, steps (with an equation), branch tags and notes; | R-MDL-36, R-MDL-37 (the checks the code adds: one node per lane and order, a role per node, inputs in the inputs lane with a known group: api/src/sar_sim/model/graph.py:129-173) |
| docs/SPEC.md:94 | one node per primitive, or one per block stage that uses it (each naming a distinct stage that lists the primitive); | R-MDL-38 |
| docs/SPEC.md:94 | a block branch names a registered block and has the options off and on; | R-MDL-39 |
| docs/SPEC.md:94 | an edge has at most one tag per branch; | R-MDL-40 |
| docs/SPEC.md:94 | edges with known endpoints, no self-loop, no duplicate, a quantity, none into an input; | R-MDL-40 |
| docs/SPEC.md:94 | every non-input node has an incoming edge and every input an outgoing one; | R-MDL-41 |
| docs/SPEC.md:94 | no cycle; | R-MDL-42 |
| docs/SPEC.md:94 | every node in a chapter and every note cited; | R-MDL-43 |
| docs/SPEC.md:94 | reviews of known nodes with a date. | R-MDL-44 |
| docs/SPEC.md:95 | Coverage: `tests/model/test_coverage.py` fails when a primitive used by a stage is neither a node nor in the `NOT_YET_PLACED` allowlist. | R-MDL-45 |
| docs/SPEC.md:95 | The allowlist is empty since Plan 4. | dropped (user said yes): false today (`NOT_YET_PLACED` holds 8 primitives: api/tests/model/test_coverage.py:6) and a history reference |
| docs/SPEC.md:95 | New primitives are placed following the `primitive-function` skill. | AGENTS.md Conventions (already there: "New primitives/stages: follow the `primitive-function` skill") |
| docs/SPEC.md:96 | App (`/model`, `web/src/components/model/`): a full-viewport read-only React Flow canvas under the nav with floating glass panels (left: the Story \| Explore toggle and its panel, and the Legend; right: the node details on selection). | R-MDL-50 |
| docs/SPEC.md:96 | All ten lanes are drawn; an empty one is a narrow dashed "No nodes yet" column, | R-MDL-51 |
| docs/SPEC.md:96 | and the Legend lists the primitives "Not yet placed" and "Not used by any stage". | R-MDL-52 |
| docs/SPEC.md:96 | A node shows its title with a review dot (gray unreviewed, teal ok, rose issue), an amber note count, its branch option tag and its equation in small KaTeX, clipped to the node with a fade; | R-MDL-53 |
| docs/SPEC.md:96 | inputs are compact chips (symbol, title, unit). | R-MDL-54 |
| docs/SPEC.md:96 | The scenario's active branch options are lit; nodes and edges of an inactive option are dashed and one light level dimmer, | R-MDL-55 |
| docs/SPEC.md:96 | and the Legend option buttons change the view on this page only (never the scenario) with a "Reset to scenario" button. | R-MDL-56, R-MDL-57 |
| docs/SPEC.md:96 | Story shows one chapter at a time as a notebook: a column of full-width cells, one per non-input node the chapter lists, in topological order of the chapter's edges (ties in declared order), so a cell always comes after the cells that feed it. | R-MDL-59 |
| docs/SPEC.md:96 | Each cell shows its step number, title and badges, the full equation in display KaTeX (never scaled; wide ones scroll sideways), its role, and three link groups: uses (the input chips it reads; a click shows that input's details), | R-MDL-60, R-MDL-61, R-MDL-62 |
| docs/SPEC.md:96 | fed by and feeds (one link per cell in the chapter, which scrolls to it, or per other chapter, named after the first chapter listing that node, which opens it). | R-MDL-63 |
| docs/SPEC.md:96 | A "Comes from" row of chapter links heads the page and a "Used later in" row ends it. | R-MDL-64 |
| docs/SPEC.md:96 | The page opens with no current cell; | R-MDL-65 |
| docs/SPEC.md:96 | → makes the next cell current and scrolls it to the centre, → after the last cell opens the next chapter, | R-MDL-66 |
| docs/SPEC.md:96 | and ← mirrors it (from a chapter's top it opens the previous chapter at its last cell). | R-MDL-67 |
| docs/SPEC.md:96 | The current cell has a sky ring, the cells feeding it a teal left bar and the cells it feeds a violet one. | R-MDL-68 |
| docs/SPEC.md:96 | Story has no left column: a top bar shows the chapter, ‹ ›, a path of one dot per chapter, a chapter list, the Story \| Explore toggle and a Key button (the Legend, closed by default); | R-MDL-69 |
| docs/SPEC.md:96 | a right panel always shows Decide, Be aware (a click lights that note's cells amber) and the current cell's details. | R-MDL-70, R-MDL-71 |
| docs/SPEC.md:96 | Explore has hover (direct inputs and outputs), click (whole upstream chain tinted teal, downstream violet), search, review/kind/notes filters and collapsible lanes (edges to a collapsed lane merge at its bar). | R-MDL-72, R-MDL-73, R-MDL-74, R-MDL-75 |
| docs/SPEC.md:96 | Edges in Explore are drawn only when lit: the hovered node's edges, or the selected node's direct input and output edges (teal in, violet out, labelled), and none otherwise. | R-MDL-76 |
| docs/SPEC.md:96 | Edges out of an input are drawn only when that input is hovered or selected; each equation card instead shows a chip per input it uses (dashed when inactive), and a click on a chip selects that input. | R-MDL-77, R-MDL-78 |
| docs/SPEC.md:96 | The Legend's All edges switch (page only, off by default) draws every other edge faint. | R-MDL-79 |
| docs/SPEC.md:96 | Forward edges are beziers from the right side to the left side, backward ones the reverse, and same-lane edges are brackets in the lane's right gutter. | R-MDL-80 |
| docs/SPEC.md:96 | The details panel shows the role, the equation and symbol legend (or the stage step, or the input's symbol, unit and a "Set in" link to its workspace), the notes, the review, and clickable Inputs and Outputs lists. | R-MDL-81 |
| docs/SPEC.md:96 | The URL holds the state (`?mode=story\|explore&chapter=<id>&node=<id>`), so back/forward and links work; | R-MDL-87 |
| docs/SPEC.md:96 | a bare `/model` opens Story at chapter 1. | R-MDL-88 |
| docs/SPEC.md:96 | A new model branch needs a line in `web/src/lib/model/branches.ts`. | Assumption (MDL) (convention for agents; no rules file holds it yet) |
| docs/SPEC.md:96 | A branch may light several options; a Legend option button shows only that option on this page. | R-MDL-58 |
| docs/SPEC.md:96 | The details panel of a per-block node shows 'Use in <block>', and the Processing blocks inputs link to `/processing`. | R-MDL-82 |
| docs/SPEC.md:96 | The details panel shows the node's code location (`file:line` with Copy; the stage's for step and input nodes) | R-MDL-83 |
| docs/SPEC.md:96 | and, for a primitive, Try equation: a form of its arguments (prefilled from the scenario where `from_scenario`, else the default) | R-MDL-84 |
| docs/SPEC.md:96 | that runs `POST /primitives/{name}/evaluate` and compares a single result with an Expected value (teal under 1e-6 relative). | R-MDL-85 |
| docs/SPEC.md:96 | A "How to audit" pill above the zoom controls opens the ten manual audit steps, filled in for the selected node with a ready `review.py` entry dated today. | R-MDL-86 |
| docs/SPEC.md:97 | Status: Plans 1-4 implemented. 174 nodes, 487 edges, 37 notes, 11 branches, 19 chapters; every primitive used by a stage is placed. | dropped (user said yes): drifting counts and plan history (the model has 176 nodes, 493 edges, 22 chapters today; 8 used primitives are not yet placed, see the "Coverage" row above) |

## Area DAT (`docs/spec/datasets.md`)

No old spec lines: every row below is code-only (the old `docs/SPEC.md` does not mention real data sets), so each requirement is kept only with the user's yes. Plan rows cite `docs/changes/real-raw-datasets/plan.md`.

| Source file:line | Text | Destination |
| --- | --- | --- |
| code: api/src/sar_sim/datasets/store.py:18 | `datasets_dir()`: `SAR_SIM_DATASETS_DIR`, else `<repo>/data/datasets` | R-DAT-01 (code-only, kept only with the user's yes) |
| code: compose.yaml:9 | `SAR_SIM_DATASETS_DIR: /datasets` and the mount `./data/datasets:/datasets:ro` (compose.yaml:12) | R-DAT-02 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:15 | `DATASET_ID = ^[a-z0-9][a-z0-9-]{0,63}$`, file `<id>.h5` | R-DAT-03 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/routers/datasets.py:11 | `GET /datasets`: every `*.h5`, sorted by id | R-DAT-04 (code-only, kept only with the user's yes); endpoint listing: R-API-01 (area API) |
| code: api/src/sar_sim/datasets/store.py:40 | `if not root.is_dir(): return []` | R-DAT-04 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/datasets.py:22 | `DatasetOut`: id, valid, title, sensor, source, license, shape, prf, sampling_rate, near_range, near_range_ref, doppler_centroid, scenario | R-DAT-05 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/datasets.py:96 | `dataset_out`: an invalid entry is listed with `valid` false and its reason | R-DAT-06 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/store.py:10 | listing cache keyed by (path, mtime_ns, size) | R-DAT-07 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:189 | Dataset `/samples`: complex64, shape `(num_pulses, num_samples)` (rows = azimuth pulses, columns = range samples) | R-DAT-08 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:115 | `chunks=(min(64, num_pulses), num_samples)`, gzip level 4, shuffle | R-DAT-09 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:62 | `_REQUIRED` root attributes | R-DAT-10 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:192 | Root attribute table: units of `prf`, `sampling_rate`, `wavelength`, `pulse_duration`, `chirp_bandwidth`, `near_range`, `doppler_centroid`, `effective_velocity`, `antenna_length` | R-DAT-11 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:209 | `antenna_height` (float, optional, m, default 1.0) and `altitude` (float, optional, m) | R-DAT-12 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:194 | `format` exactly `"sar-sim-raw/1"`; `chirp_sign` +1 (up) or -1 (down) | R-DAT-13 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:205 | `near_range_ref`: `"window_start"` (echo of a target at R starts at 2R/c) or `"pulse_centre"` (centred on 2R/c, the simulator's convention) | R-DAT-14 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:197 | `sha256`: hex sha256 of `np.ascontiguousarray(samples, dtype="<c8").tobytes()` | R-DAT-15 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:110 | `write_dataset` writes `<path>.tmp` and `os.replace`s it | R-DAT-16 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:160 | `format: expected sar-sim-raw/1, got <x>` | R-DAT-17 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:157 | `missing attribute: <name>` (also for `/samples`, format.py:162) | R-DAT-18 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:166 | `shape: attribute <a> != samples <b>` | R-DAT-19 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:174 | `sha256: mismatch` | R-DAT-20 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:169 | `chirp_sign: must be +1 or -1` | R-DAT-21 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:172 | `near_range_ref: must be window_start or pulse_centre` | R-DAT-22 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/format.py:145 | `not an HDF5 file` | R-DAT-23 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/datasets.py:104 | `scenario: <reason>` when the squint is above 45 degrees or the altitude is not below the mid-swath range | R-DAT-24 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/datasets.py:78 | scenario of a data set: PRF, sampling rate, pulse duration, carrier `c / wavelength`, chirp rate `chirp_sign * chirp_bandwidth / pulse_duration`, velocity, antenna length and height (lines 76-93) | R-DAT-25 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/primitives/geometry/real_data.py:99 | `squint_from_doppler_centroid`: theta_rc = asin(f_dc lambda / (2 V_r)); ValueError above 45 degrees | R-DAT-26 (code-only, kept only with the user's yes); equation: theory candidate: docs/theory/real-data-geometry.md eq. (3) |
| code: api/src/sar_sim/primitives/geometry/real_data.py:19 | `pulse_centre_near_range`: R_0,pc = R_near - cT/4; `near_range_sample_index` (line 59): m_0 = round(2 R_0,pc f_s / c) | R-DAT-27 (code-only, kept only with the user's yes); equations: theory candidate: docs/theory/real-data-geometry.md eq. (1), eq. (2) |
| code: api/src/sar_sim/primitives/geometry/real_data.py:145 | `look_angle_from_range`: theta_l = acos(H / R), `0 < H < R` | R-DAT-28 (code-only, kept only with the user's yes); equation: theory candidate: docs/theory/real-data-geometry.md eq. (4) |
| code: api/src/sar_sim/schemas/datasets.py:47 | `mid_swath_range`: R_mid = c (m_0 + N_r // 2) / (2 f_s) | R-DAT-28 (code-only, kept only with the user's yes); equation: theory candidate: docs/theory/real-data-geometry.md eq. (5) |
| docs/changes/real-raw-datasets/plan.md:25 | A6: a dataset without `altitude` gets look angle 20 deg and H = R_mid cos(20 deg) | R-DAT-29 (code-only, kept only with the user's yes); equation: theory candidate: docs/theory/real-data-geometry.md eq. (6) |
| code: api/src/sar_sim/stages/real_data.py:43 | `real_data` source block (title "Real data", category source, chunk rows) | R-DAT-30 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/processing.py:39 | `RealDataNode`: `dataset` id with the id pattern | R-DAT-30 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/real_data.py:109 | `read_samples` rows `[a, b)` as a complex64 matrix, time-domain axes | R-DAT-31 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:27 | A8: the real block's azimuth axis starts at pulse index 0 (`first_index = 0`) | R-DAT-32 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/real_data.py:112 | range axis: sampling rate f_s, first index m_0 (`first_sample_index`, real_data.py:18) | R-DAT-33 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/real_data.py:105 | `output_rows` `[a, b)` read by a background job in row chunks | R-DAT-34 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/stages/real_data.py:28 | `check_acquisition`: PRF and f_s equal the data set's (rel 1e-9), message `prf <x> Hz differs from the dataset ...` | R-DAT-35 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/store.py:67 | `unknown dataset: <id>` | R-DAT-36 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/datasets/store.py:65 | `invalid dataset <id>: <reason>` | R-DAT-37 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/processing.py:229 | 422 "point-target analysis needs simulated targets; remove it with a real data source." | R-DAT-38 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/schemas/processing.py:234 | 422 "Back-projection region targets needs simulated targets; use region full with a real data source." | R-DAT-39 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:21 | A3: `ProcessingOut` gains `dataset`, and returns `targets: []` and `noise_power: None` for a real source | R-DAT-40 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:23 | A4: with a real source the scenario keeps sending the current `targets` and the real block ignores them; presum on real data is out of scope (routers/processing.py:57 uses presum 1) | R-DAT-41 (code-only, kept only with the user's yes) |
| code: api/src/sar_sim/routers/processing.py:99 | `_check_background_cap` for a data set: `The data set would hold <pulses> x <samples> samples; the limit is <n>.` | R-DAT-42 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/DatasetPanel.tsx:61 | `SourceSelect`: "Simulated" and the data sets, invalid ones disabled with the reason, "(not found)" for a missing one | R-DAT-43 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/DatasetPanel.tsx:102 | "No dataset on the API machine: copy a converted .h5 file into its datasets folder." | R-DAT-44 (code-only, kept only with the user's yes) |
| code: web/src/lib/datasets/datasetScenario.ts:29 | `applyDataset`: values to UI units, ideal antenna, default real graph or only the dataset changed | R-DAT-45 (code-only, kept only with the user's yes) |
| code: web/src/lib/datasets/datasetScenario.ts:57 | `simulatedBackup` keeps signal, scene and antenna before the first data set | R-DAT-46 (code-only, kept only with the user's yes) |
| code: web/src/lib/datasets/datasetScenario.ts:66 | `restoreSimulated`: the backup and `DEFAULT_GRAPH` | R-DAT-47 (code-only, kept only with the user's yes) |
| code: web/src/lib/datasets/datasetScenario.ts:7 | `LOCKED_FIELDS` (`prfHz`, `altitudeKm`, `lookAngleDeg`, `samplingRateMHz`) and the badge "from dataset <sensor>" (useDatasetLock.ts:12) | R-DAT-48 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:142 | Decision 4: acquisition values (PRF, f_s, near range) locked, processing values (V_r, K sign, f_dc, lambda, L_a) editable | R-DAT-49 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/DatasetPanel.tsx:17 | `DatasetPanel`: provenance and acquisition values, or the "not found" / "not valid" message | R-DAT-50 (code-only, kept only with the user's yes) |
| code: web/src/lib/processing/graph.ts:428 | `blockDisabledReason` ("point-target analysis needs simulated targets") and `defaultParamsFor` (Back-projection region `full`, graph.ts:435) | R-DAT-51 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/ProcessingWorkspace.tsx:57 | reset with a real source gives `realDataGraph(dataset)` | R-DAT-52 (code-only, kept only with the user's yes) |
| code: web/src/components/processing/DatasetPanel.tsx:62 | `SourceSelect` select `disabled={locked}` (`useScenarioLocked()`) | R-DAT-53 (code-only, kept only with the user's yes); lock behaviour: R-BG-77 (area BG) |
| code: api/scripts/datasets/convert_ers1_txt.py:70 | converter CLI: `--real`, `--imag`, `--out` (default the datasets folder), prints the path and the sha256 | R-DAT-54 (code-only, kept only with the user's yes) |
| code: api/scripts/datasets/convert_ers1_txt.py:66 | `SystemExit("<path>: expected 4194304 values, found <n>.")` | R-DAT-55 (code-only, kept only with the user's yes) |
| code: api/scripts/datasets/convert_ers1_txt.py:37 | `META` of ERS-1: PRF, f_s, lambda, T, B, chirp sign, V, f_dc, near range, L_a, antenna height, altitude | R-DAT-56 (code-only, kept only with the user's yes) |
| docs/changes/real-raw-datasets/plan.md:13 | the Doppler centroid of the note is used, not estimated (Out of scope: "Doppler-centroid estimation from the data") | Assumption (DAT) |
| docs/changes/real-raw-datasets/plan.md:27 | A8: real data has no absolute along-track origin | Assumption (DAT) |
| code: api/scripts/datasets/convert_ers1_txt.py:12 | "5-bit I/Q with the DC removed"; chirp sign +1 checked on the data; altitude and antenna height not in the note | Assumption (DAT) |
| docs/changes/real-raw-datasets/plan.md:144 | Decision 6: no data in git; converter + tests + README with the expected sha256 | D-entry candidate (history, reason); README.md (already: README.md:73, 105) |
| docs/changes/real-raw-datasets/plan.md:140 | Decision 2: one HDF5 file per dataset (decision 01-dataset-format) | D-entry candidate (reason) |
| docs/changes/real-raw-datasets/plan.md:141 | Decision 3: converter per source + folder on the API machine + `GET /datasets`; browser upload later | D-entry candidate (reason, not done) |

## Decisions (`docs/DECISIONS.md`)

| Source file:line | Text | Destination |
|---|---|---|
| docs/DECISIONS.md:5 | Processing algorithm: Basic Range-Doppler (C&W Fig. 6.1: sinc RCMC, no SRC) first, as a ... | D-02; behaviour: spec area FOC |
| docs/DECISIONS.md:6 | Back-projection region: `region = targets` (default; patches of `patch_size`², 128, around each target) or ... | D-03 |
| docs/DECISIONS.md:7 | Back-projection interpolation and grid: Pulses read with an 8-tap Kaiser sinc sharing the RCMC kernel table ... | D-04; behaviour: spec area FOC |
| docs/DECISIONS.md:8 | Presets / default parameters: Whole-scenario presets (Signal, Antenna, Scene, targets, flight, graph) from one "Presets" dialog ... | D-05; behaviour: spec area PRE |
| docs/DECISIONS.md:9 | System strip: A glass strip fixed at the top of every page shows the ... | D-06; behaviour: spec area APP |
| docs/DECISIONS.md:10 | Deployment: Local-only now; may become an app sent to the advisor. Would add ... | D-07 |
| docs/DECISIONS.md:11 | Fidelity beyond point targets: Distributed scenes, motion errors (receiver noise is implemented, see the Link budget ... | D-08 |
| docs/DECISIONS.md:12 | Frontend tests (Vitest/Playwright): Vitest (`cd web && pnpm test`) for the pure modules of `web/src/lib/`; ... | D-09 |
| docs/DECISIONS.md:13 | Model Story layout: Story on /model shows one chapter at a time as a notebook: ... | D-10; behaviour: spec area MDL |
| docs/DECISIONS.md:14 | Matched filter design: Both `replica` (default) and `analytic`, selected by `filter_design`. ... | D-11 |
| docs/DECISIONS.md:15 | Smoothing windows: Rectangular, Kaiser (default, beta = 2.5), Hamming, Hann, Taylor. ... | D-12 |
| docs/DECISIONS.md:16 | ISLR main lobe: `alpha = 2.8` times the IRW; a rectangle in 2D. ... | D-13 |
| docs/DECISIONS.md:17 | Point-target interpolation: 32-sample chip, FFT zero padding by 16. ... | D-14 |
| docs/DECISIONS.md:18 | Chirp parameterisation: Pulse duration `T`, signed chirp rate `K`, sampling rate `f_s`; bandwidth is ... | D-15 |
| docs/DECISIONS.md:19 | 2D quality metrics: Used by the Point-target analysis block of the Processing canvas on the ... | D-16 |
| docs/DECISIONS.md:20 | Glass library: `@avenra/liquid-glass` 1.2.0. `liquid-glass-react` reads `navigator` during render (breaks SSR) and positions itself ... | D-17 |
| docs/DECISIONS.md:21 | Pulse size limit: 16384 samples per request (`pulse_duration * sampling_rate`). ... | D-18 |
| docs/DECISIONS.md:22 | Web toolchain: Node 24 (nvm), pnpm via corepack, TypeScript 5.9.3 pinned because `openapi-typescript` 7.13.0 ... | D-19; behaviour: spec area SIG |
| docs/DECISIONS.md:23 | Web typecheck: `pnpm typecheck` runs `next typegen` first because Next 16 generates the global ... | D-20 |
| docs/DECISIONS.md:24 | Signal workspace UI: Sidebar + plot grid layout; live recompute debounced 300 ms, last good ... | D-21 |
| docs/DECISIONS.md:25 | Quadratic phase error model: Pure quadratic error on the matched filter, QPE = πΔK(T/2)^2; input ΔK/K ... | D-22 |
| docs/DECISIONS.md:26 | Dev launcher: `./dev.sh` loads Node from nvm (`web/.nvmrc`), runs uvicorn `--reload --reload-dir src` and ... | D-23; behaviour: spec area SCN |
| docs/DECISIONS.md:27 | Workspace data flow: One browser scenario in a `useSyncExternalStore` store persisted to `localStorage` (the `set-state-in-effect` ... | D-24 |
| docs/DECISIONS.md:28 | Scene geometry model: Flat Earth, straight track, airborne, rectilinear model with V_s = V_g = ... | D-25; behaviour: spec area TGT |
| docs/DECISIONS.md:29 | Scene 3D view: Schematic by default (the true-scale figure was unreadable): azimuth stretched (auto, 1-50, ... | D-26 |
| docs/DECISIONS.md:30 | Scene pointing and beam: Look angle `theta_l` (off-nadir) points the beam; the elevation beamwidth is `0.886 ... | D-27 |
| docs/DECISIONS.md:31 | Scene targets: Up to 16 point targets as offsets `(Delta x, Delta y)` from ... | D-28 |
| docs/DECISIONS.md:32 | Range resolution in Scene: Uses the `gamma_w` measured by Signal's point-target analysis, so Scene inherits the ... | D-29; behaviour: spec area ANT |
| docs/DECISIONS.md:33 | Scenario storage: One scenario (`signal` + `scene` + `antenna` + `targets` + `flight` + ... | D-30; behaviour: spec area ANT |
| docs/DECISIONS.md:34 | Handout notes: Table 2 gives `T_a` in microseconds but the values are seconds. (5.38) ... | D-31 |
| docs/DECISIONS.md:35 | Beam pattern: Selected by name (`beam_pattern`, `sinc2` or `array`; array patterns are measured: theta_3dB ... | D-32 |
| docs/DECISIONS.md:36 | Beam angles: `theta_az = arctan((x - V_r eta')/sqrt(H^2 + y^2)) - theta_rc`, `theta_el = ... | D-33 |
| docs/DECISIONS.md:37 | Beam pattern display: The Antenna workspace shows the pattern (the card moved from Scene, 2026-11-01) ... | D-34; behaviour: spec area RAW |
| docs/DECISIONS.md:38 | Raw data model: Handout (5.41) with stop-and-go, flat Earth, straight track, one squint for all ... | D-35; behaviour: spec area RAW |
| docs/DECISIONS.md:39 | Raw data grids: Pulses at `n/PRF` over the targets' azimuth main-lobe intervals; range samples at ... | D-36 |
| docs/DECISIONS.md:40 | Flight interval: Target placement sets the platform's recording interval [x_a, x_b] along track; Auto ... | D-37 |
| docs/DECISIONS.md:41 | Raw data limits: At most 16 targets and a gate within the receive window `N_max`; ... | D-38 |
| docs/DECISIONS.md:42 | Raw data display: Replaced by Processing display: Raw data is the canvas's source node (dB ... | D-39 (superseded by D-47); behaviour: spec area RAW |
| docs/DECISIONS.md:43 | Stage steps: Stages can declare ordered `Step`s next to the function; `/catalog` serves them ... | D-40; behaviour: spec area PRC |
| docs/DECISIONS.md:44 | Raw data views: `raw_data_grid` gives the sizes and runs the checks; `raw_data` evaluates any sub-grid ... | D-41 |
| docs/DECISIONS.md:45 | Azimuth presum: The Raw data block has a `presum` param k (1..16, default 1, ... | D-42; behaviour: spec area PRC |
| docs/DECISIONS.md:46 | Processing canvas: Processing becomes a block-diagram canvas (`@xyflow/react` 12.12.0, pinned) that replaces the stepper. ... | D-43; behaviour: spec area PRC |
| docs/DECISIONS.md:47 | Processing blocks and domains: A block is a stage that takes and returns processing data (a ... | D-44; behaviour: spec area PRC |
| docs/DECISIONS.md:48 | Algorithm groups: A complete algorithm is a collapsible group node defined by a backend ... | D-45; behaviour: spec area PRC |
| docs/DECISIONS.md:49 | Processing transport and cache: One `POST /processing/run {scenario, nodes}` returns every node's result. Full matrices stay ... | D-46 |
| docs/DECISIONS.md:50 | Processing display: Viridis dB magnitude (0 to -40 dB from the node's peak, decimated ... | D-47 |
| docs/DECISIONS.md:51 | Block parameters: Params live on the block and are edited in a panel. Window, ... | D-48 |
| docs/DECISIONS.md:52 | Processing execution: The graph reruns automatically 300 ms after any change. Each node shows ... | D-49; behaviour: spec area PTA |
| docs/DECISIONS.md:53 | Graph persistence: The graph (nodes, wires, params, positions) is part of the scenario: `sar-sim:scenario:v4` ... | D-50 |
| docs/DECISIONS.md:54 | Zero padding and Doppler axis: Range and azimuth FFTs zero-pad each line to the shortest 11-smooth length ... | D-51 |
| docs/DECISIONS.md:55 | Processing result: A Point-target analysis sink block, attachable to any output. Per target: interpolated ... | D-52; behaviour: spec area FOC |
| docs/DECISIONS.md:56 | Azimuth reference range: The Doppler centroid comes from the geometry. R_0 is taken per range ... | D-53; behaviour: spec area FOC |
| docs/DECISIONS.md:57 | Motion compensation: Needs a trajectory-error model in the raw data first (cross-track and vertical ... | D-54; behaviour: spec area PTA |
| docs/DECISIONS.md:58 | RCMC interpolator: 8-tap sinc, Kaiser beta 2.5, unit gain, tabulated every 1/256 sample, zero ... | D-55 |
| docs/DECISIONS.md:59 | Azimuth matched filter: `W_a exp(-j pi f^2/K_a(R_0))` with K_a from (5.39) per range bin (or ... | D-56; behaviour: spec area FOC |
| docs/DECISIONS.md:60 | Point-target analysis (2D): A sink on a time/time image. Per scenario target: peak within +/-32 ... | D-57; behaviour: spec area PRC |
| docs/DECISIONS.md:61 | Analysis blocks: Blocks of category `analysis` are sinks: no node may read them (422), ... | D-58 |
| docs/DECISIONS.md:62 | Pipelines: Registered linear chains of non-source, non-analysis blocks with declared accepted and produced ... | D-59; behaviour: spec area FOC |
| docs/DECISIONS.md:63 | Canvas editing: Blocks are dragged from a floating palette and wired by hand; a ... | D-60 |
| docs/DECISIONS.md:64 | Lazy phase: `/processing/run` returns only the magnitude PNG of each node; the phase of ... | D-61 |
| docs/DECISIONS.md:65 | Squint correction: A `squint_correction` block on range-compressed data (range frequency, slow time) removes the ... | D-62 |
| docs/DECISIONS.md:66 | 3D labels: Scene and beam-pattern labels are plain DOM in an overlay moved every ... | D-63 |
| docs/DECISIONS.md:67 | Plot style: Copied from the user's rda.py figure (viridis, -40 dB, colorbars, metre axes, ... | D-64 |
| docs/DECISIONS.md:68 | Help windows: Every "?" (equations, steps, explanations) opens a centered glass window titled after ... | D-65 |
| docs/DECISIONS.md:69 | Parameter help: A "?" per Signal panel section and per derived-value card. The text ... | D-66 |
| docs/DECISIONS.md:70 | Agent harnesses: `AGENTS.md` holds the shared rules (Codex and Copilot read it natively, Gemini ... | D-67; behaviour: spec area API |
| docs/DECISIONS.md:71 | Commit workflow: Agents never run `git add`, `git commit` or `git push`. At the ... | D-68; behaviour: spec area FOC |
| docs/DECISIONS.md:72 | Planning interview: Every plan starts with Matt Pocock's `grilling` skill (`/grill-me` calls it; `mattpocock-skills:grilling` ... | D-69; behaviour: spec area API |
| docs/DECISIONS.md:73 | Docker: `docker compose up --build` runs production-style images so others can try the ... | D-70; behaviour: spec area BG |
| docs/DECISIONS.md:74 | Backend performance: Stay in Python/NumPy/SciPy; no Rust rewrite. A profile of the default RDA ... | D-71; behaviour: spec area ANT |
| docs/DECISIONS.md:75 | Repository standards: MIT license (2026 Neuton Severo), `CITATION.cff`, `CONTRIBUTING.md` for people (agents keep `AGENTS.md`), ... | D-72; behaviour: spec area LNK |
| docs/DECISIONS.md:76 | Background processing: Grilled 2026-10-31 (T1) and 2026-11-01 (T2). T1: jobs, results on disk, static ... | D-73; behaviour: spec area BG |
| docs/DECISIONS.md:77 | Antenna workspace: Grilled 2026-11-01 (16 questions, recommended answers), split into two plans. Plan 1 ... | D-74; behaviour: spec area APP |
| docs/DECISIONS.md:78 | Link budget and thermal noise: Grilled 2026-11-01 (the to-do items on noise and on energy loss are ... | D-75; behaviour: spec area PRC |
| docs/DECISIONS.md:79 | Simulation lock: Grilled 2026-11-02 (8 questions, recommended answers). While a background job runs, every ... | D-76 |
| docs/DECISIONS.md:80 | Ambiguities and PRF timing: Not modelled. Today the PRF only has to exceed the Doppler bandwidth ... | Open: RAW; behaviour: spec area FOC |
| docs/DECISIONS.md:81 | Distributed-target sensitivity (NESZ): Not modelled. The link budget is for point targets (RCS `sigma`, ideal ... | Open: LNK; behaviour: spec area API |
| docs/DECISIONS.md:82 | Average power and duty cycle: Not modelled. The link budget uses the peak power `P_t`; the average ... | Open: LNK; behaviour: spec area API |
| docs/DECISIONS.md:83 | ADC and data rate: Not modelled. The raw data are complex floats: no ADC bit depth, ... | Open: RAW; behaviour: spec area API |
| docs/DECISIONS.md:84 | Hardware errors: Only the matched filter's chirp-rate error is modelled (QPE, the Phase error ... | Open: SIG; behaviour: spec area APP |
| docs/DECISIONS.md:85 | Radiometric calibration: Not modelled. The processor corrects neither the elevation pattern nor the range ... | Open: FOC |
| docs/DECISIONS.md:86 | Image geometry and terrain: Not modelled. The focused image stays in slant range and azimuth (skewed ... | Open: FOC |
| docs/DECISIONS.md:87 | Imaging modes and products: A scope question, not missing physics: only stripmap is simulated (other focusing ... | Open: FOC |
| docs/DECISIONS.md:88 | Save figures (PNG): Grilled 2026-11-09 (12 questions, recommended answers): the full figure (axes, colorbar), not ... | D-77 |
| docs/DECISIONS.md:89 | Canvas wiring: Grilled 2026-11-09 (8 questions, then 4 for the edge strips, recommended answers): ... | D-78 |
| docs/DECISIONS.md:90 | Window placement: Grilled 2026-11-09 (8 questions, recommended answers). The smoothing window is a reception ... | D-79 |
| docs/DECISIONS.md:91 | Time-domain compression: Grilled 2026-11-09 (recommended answers, except the azimuth replica, clarified first). New time-domain ... | D-80 |
| docs/DECISIONS.md:92 | Squint-corrected data in Azimuth correlation: `azimuth_correlation` refuses data flagged `squint_corrected`; its parabolic and hyperbolic replicas assume the ... | Open: FOC |
| docs/DECISIONS.md:93 | Parameter objects: Grilled 2026-11-10 (recommended answers, except the nested JSON). Option B of the ... | D-81 |
| docs/DECISIONS.md:94 | Import layers: Grilled 2026-11-10 (recommended answers). Plan 1 of 4 maintainability plans found with ... | D-82 |
| docs/DECISIONS.md:95 | Typed stage results: Grilled 2026-11-10 (recommended answers). Plans 2 and 3 of 4 maintainability plans. ... | D-83 |
| docs/DECISIONS.md:96 | Shared fetch hook: Grilled 2026-11-10 (recommended answers). Plan 4 of 4 maintainability plans. `useApiResult(input, fetcher, ... | D-84 |
