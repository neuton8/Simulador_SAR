# SAR Simulator: specification

Source of truth for project decisions. Read this before adding any feature. Open questions live in `DECISIONS.md`.

## Purpose
A SAR (Synthetic Aperture Radar) simulator app. The user builds the signal, defines the imaging area, and follows the processing chain to the final image. Local-only research tool for now; it may later be sent to the advisor, so keep it deployable (configurable API URL, no hardcoded paths).

## Stack
- Backend: Python 3.14 (`api/.python-version`), FastAPI, NumPy/SciPy. Tooling: `uv`, `ruff`, `pytest`.
- Frontend: Next.js (App Router), TypeScript strict, pnpm, Tailwind.
- Language: English for UI text, code, identifiers, comments and docs.

## Look and feel
- Dark only, with an ambient gradient background.
- Glass panels (navigation, stepper, parameter panels, cards) use `GlassPanel`, which runs `@avenra/liquid-glass` on an empty background layer (refraction in Chromium via `backdrop-filter: url()`; blur + saturate fallback elsewhere). The library is loaded with a dynamic import inside an effect, so SSR never touches the DOM.
- Plots follow a matplotlib-like style: viridis for dB magnitude (0 to -40 dB), gray for phase and the real part, a colorbar beside every raster, axes in metres in time (slant range R = c tau/2, azimuth position x = V_r eta) and MHz/Hz in frequency.
- Plot canvases are opaque dark surfaces, never glass, so image contrast stays accurate. The Scene 3D view is an opaque canvas too (three.js through `@react-three/fiber` and `@react-three/drei`); its label chips are small dark pills.

## Plots and data transport
- The beam-pattern stage returns small JSON grids (101 x 101 linear weights); processing nodes return a viridis dB-magnitude PNG data URL, and `POST /processing/image` any component and sample window of one node (see Processing canvas).
- 1D stages return JSON profiles: complex data is split into real/imaginary parts, magnitude in dB or phase (radians, None outside the band).
- Custom Canvas + D3 (axes, zoom, overlays).
- The API returns colormapped PNGs plus small JSON profiles (spectra, cuts), not raw arrays. An optional binary endpoint can be added later.

## API and state
- Endpoints: `GET /catalog` (primitives with equation + symbols, stages), `POST /stages/signal_design`, `POST /stages/point_target_analysis`, `POST /stages/phase_error_analysis` (|QPE| > 2π is rejected with 422), `POST /stages/scene_geometry` (beam including the nadir or rising above the horizon, or a pulse that leaves no receive window, is rejected with 422), `POST /stages/antenna_pattern` (two-way beam pattern versus angle and on the ground; unknown `beam_pattern` is 422), `POST /stages/raw_data_grid` (the `RawDataParams` scenario sized without computing a sample: pulses and range samples of the matrix, `sample_limit` 2^24, the flight used and the auto one, and each target as in `/processing/run`; a scenario error is 422). Bodies are SI; a pulse longer than 16384 samples is rejected (422). Domain `ValueError`s also return 422 with `{"detail": str}`.
- `POST /processing/run` takes `{scenario, nodes}` (the raw data model and a graph; node kinds are a discriminated union on `block`) and returns one result per node (`done` with its views, `error` with a message when the block raised, `blocked` when a parent failed) plus the raw data grid and the simulated targets. A scenario error (a target outside the footprint near/far edges, a target no pulse illuminates, echoes wider than the receive window, no target or more than 16, an unknown `beam_pattern`) or a graph error (cycle, unknown input, two sources, wrong domain, more than 32 nodes) is rejected with 422. An analysis block (a sink) returns `analysis` (per target: chip PNG, dB cuts, IRW/PSLR/ISLR, position error) instead of `view`; a node that reads it is rejected with 422. `GET /catalog` also lists the `blocks` with the domains they accept and produce (sink blocks are marked with `sink`) and the `pipelines` (blocks in order, accepted and produced domains).
- `POST /processing/image` takes `{scenario, nodes, node, component, rows, cols}`: `component` is `magnitude` (default, viridis, dB relative to the peak of the whole matrix so a zoomed window keeps the colours of the full view), `phase` (gray, -pi to pi) or `real` (gray, symmetric about zero); `rows` and `cols` are optional half-open `[start, stop)` sample windows (the whole axis when omitted), clamped to the matrix and decimated to at most 1024 pixels per axis (block maximum for magnitude, subsampling otherwise). It returns `{png, row_start, row_stop, col_start, col_stop, row_stride, col_stride, image_width, image_height, limit}`. It uses the matrix the run cached, or computes it again if it was evicted, and caches the PNG in the view cache. An unknown node, an analysis node, a window with `start >= stop` or `start < 0`, a window starting past the last sample or a graph error is rejected with 422.
- CORS origins come from `SAR_SIM_CORS_ORIGINS` (comma-separated, default `http://localhost:3000`); the web app reads `NEXT_PUBLIC_API_URL`.
- Run: `./dev.sh` starts both (API :8000 with reload, web :3000; `API_PORT`/`WEB_PORT` override; Ctrl+C stops both). Separately: `cd api && uv run uvicorn sar_sim.main:app --port 8000`; `cd web && pnpm dev` (Node 24 via nvm, pnpm via corepack).
- Docker: `docker compose up --build` builds and runs production images: `api/Dockerfile` (python:3.14-slim, uv, one uvicorn worker) and `web/Dockerfile` (node:24-slim, Next `output: "standalone"`). Ports bind to 127.0.0.1; `API_PORT`/`WEB_PORT` override as in `./dev.sh`. `NEXT_PUBLIC_API_URL` is baked into the web bundle at build time, so a new `API_PORT` needs `--build`. No hot reload: develop with `./dev.sh`. See `README.md`.
- `uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json` then `pnpm gen:api` regenerates the frontend types.
- Stateless API. The browser holds the parameter set; each call carries params.
- The browser holds one scenario (`web/src/lib/scenario/scenarioStore.ts`: `signal`, `scene`, `targets`, `flight`, `graph`), persisted in `localStorage` under `sar-sim:scenario:v5` (bump the suffix whenever `Scenario` changes shape; `v4`, which had no flight, `v3`, which had no graph, and `v2`, which had no targets, are read once when `v5` is missing). Workspaces read it with `useScenario()`; invalid or missing stored values fall back to the defaults.
- The API caches intermediates keyed by a hash of the params.
- Scenarios are saved/loaded as JSON files (`api/scenarios/`).
- Frontend API types are generated from the FastAPI OpenAPI schema (openapi-typescript), not hand-written.
- Units are SI (Hz, s, m, m/s). Presets: see Presets.

## Navigation
Three workspaces:
1. Signal: waveform/chirp design.
2. Scene: imaging area, geometry, targets.
3. Processing: the block-diagram canvas of the processing chain.

Workspaces form a chain: each one designs its part of the one browser scenario, and later workspaces use it read-only with a link back to edit it.

## Milestone 1
Signal + Scene + raw echo generation, plus the registry, catalog and "?" equation system. The Signal workspace also covers range compression of the designed chirp and the 1D point-target analysis. The Processing workspace has its first step, "Raw data" (the unprocessed echo of the point targets); the later steps are placeholders because the 2D processing algorithm is undecided.

## Milestone 2
The Processing canvas, in three tasks. T1, the API engine: block registry, graph runner with a matrix cache, Range/Azimuth FFT and IFFT blocks, range compression, the Raw data source block, `POST /processing/run` and the catalog `blocks`. T2: RCMC, azimuth compression, the RDA group (pipeline) and the Point-target analysis block. T3: the web canvas, the removal of the old Raw data zoom view and `POST /stages/raw_data`, and scenario `v4`. T3 is implemented.

## Fidelity
Point targets, ideal chirp, stop-and-go model. Architecture must allow later extension to distributed scenes, noise and motion errors.

## Atomic design (backend)
Three tiers (primitive groups: `signal | geometry | echo | processing | quality`):
- Primitives: one pure function, one equation (e.g. `chirp`, `fft`, `matched_filter`, `phase_ramp`). Each is individually unit-tested.
- Stages: declarative compositions of primitives (e.g. `range_compression`).
- Pipelines: ordered stages; a pipeline is an "algorithm".
- Blocks: stages registered with `@block` (`core/blocks.py`) that take and return processing data, a complex64 matrix (rows azimuth, columns range) plus the sampling of its axes (`AxisState`). Each block declares, per axis, the domain (time or frequency) it accepts and produces; categories are source, transform, range, azimuth and analysis. Analysis blocks are sinks: they return a report, not processing data, and nothing reads them. Pipelines are registered linear chains of blocks (`core/pipelines.py`, defined in `pipelines/`), checked for domains at registration; the browser expands a group into its blocks. A group is a pipeline of blocks.

The stepper UI is generated from the selected pipeline and can drill from a stage down into its primitives. Equation control is the point of the atomicity: every function's math and output must be inspectable.

## Equations
- Each primitive declares its LaTeX equation plus a symbol legend (and param names) in metadata, next to the Python function.
- A stage may also declare ordered `Step`s (title, text with inline math between `$` signs, optional display equation, primitives of the stage) next to its function. `/catalog` serves them in `stages[].steps` and the frontend shows them in a numbered step-by-step "?" (`StepsButton`, KaTeX), so the explanation lives with the code. The Raw data block has one (ten steps).
- The API serves a catalog of this metadata.
- The frontend renders it with KaTeX behind a small "?" button so the user can check that the math makes sense. Code and equation cannot drift apart because they live together. Every "?" opens a centered glass help window (a modal dialog) over the dimmed page; a click outside it, Escape or its close button closes it.

## Signal workspace
Inputs (SI): pulse duration `T` (s), signed chirp rate `K` (Hz/s), sampling rate `f_s` (Hz), smoothing window (rectangular, Kaiser with roll-off beta, Hamming, Hann, Taylor), matched-filter design (`replica` or `analytic`), target delay, chip size, upsampling factor and the matched-filter chirp-rate error `ΔK/K` (%).

Derived values: bandwidth `B = |K|T`, time-bandwidth product `TBP = |K|T^2`, oversampling ratio `alpha_os = f_s/(|K|T)`, pulse samples `N_p`, FFT length `N_FFT`, rectangular 3 dB resolution `0.886/(|K|T)`.

Outputs: the `signal_design` stage (chirp, phase, instantaneous frequency, window, DFT spectrum vs principle-of-stationary-phase spectrum) and the `point_target_analysis` stage (matched filter, compressed pulse, interpolated chip, IRW, IRW broadening gamma_w, PSLR, ISLR, peak position for geometric calibration, peak magnitude for radiometric calibration, peak phase). the `phase_error_analysis` stage (`QPE = πΔK(T/2)^2`, chip with QPE versus the ideal chip, IRW broadening % relative to QPE = 0, PSLR, ISLR, and their sweep over |QPE| ∈ [0, max(0.8π, |QPE|)] in 41 points signed like the QPE; Cumming & Wong Fig. 3.14). The 2D metrics are used by the Point-target analysis block of the Processing canvas.

UI hints: the stationary-phase spectrum is accurate for TBP > 100; alpha_os between 1.1 and 1.4 is typical and below 1 aliases.

Each parameter section (Pulse, Window, Compression, Point-target analysis, Phase error) and each derived-value card has a "?" that explains what it represents and does, with its default, badge thresholds and the plot that shows its effect (`ExplainButton`, static text in `web/src/lib/help/signalHelp.ts`).

## Scene workspace
Model: flat Earth, straight track, side-looking airborne SAR, rectilinear model with V_s = V_g = V_r (handout chapter 5). The point targets are edited here (see Target placement); the scene centre `(0, G)` is the reference for their offsets. The transmitted pulse is inherited read-only from Signal (T, K, f_s) with an "Edit in Signal" link and the unweighted chirp plot; the smoothing window and matched filter apply on reception, in Processing. The range-resolution broadening `gamma_w` is the `irw_broadening` of Signal's point-target analysis.

Frame (SI): x azimuth (flight direction), y ground range (right-looking), z up, ground at z = 0. Target `T = (0, G, 0)`; P2 (closest approach, eta = 0) `= (0, 0, H)`; P1 (beam-centre crossing) `= (V_r eta_c, 0, H)`. Squint `theta_rc > 0` looks forward, so `eta_c < 0`. Angles are radians in the API and degrees in the UI.

Inputs: altitude `H` (km), velocity `V_r` (m/s), carrier `f_0` (GHz), PRF (Hz), antenna length `L_a` and height `W_a` (m), look angle `theta_l` (off-nadir, in the zero-Doppler plane, deg), squint `theta_rc` (deg). Defaults are the airborne X-band column of the handout's Table 2 with squint 1 deg: `10 km, 250 m/s, 9.4 GHz, 600 Hz, 1 m, 0.24 m, 70.5 deg, 1 deg`. The Signal defaults match (10 us, 10 MHz/us, 120 MHz, B = 100 MHz).

Equations (handout numbers; every one is a `geometry` primitive whose LaTeX the "?" buttons show):
- `lambda = c/f_0`; `theta_bw = 0.886 lambda/L_a` (5.26); elevation `theta_el = 0.886 lambda/W_a` by analogy (the handout has no elevation formula); edge angles `theta_l -/+ theta_el/2`.
- `R_0 = H/cos theta_l`; `G = H tan theta_l`; `R(eta_c) = R_0/cos theta_rc` (5.15); `eta_c = -R_0 tan theta_rc/V_r` (5.29); `R(eta) = sqrt(R_0^2 + V_r^2 eta^2)` (5.8).
- Footprint: `theta(phi) = theta_l + (theta_el/2) sin phi`, `theta_sq(phi) = theta_rc + (theta_bw/2) cos phi`, `x = x_P1 + H tan(theta_sq)/cos(theta)`, `y = H tan theta`.
- Receive window `T_win = 1/PRF - T` and its slant extent `c T_win/2` (p.105); echo of the swath `T_echo = 2(R_far - R_near)/c + T`; samples that fit `N_max = floor(T_win f_s)`; samples needed `N_swath = ceil(T_echo f_s)`; pulses in flight `floor(2 R_near PRF/c)`. The PRF limits the swath width, not the absolute range.
- Range resolution `rho_r = (c/2) 0.886 gamma_w/(|K| T)` (5.21); on the ground `rho_g = rho_r/sin theta_i` (5.4), with `theta_i = theta_l` on a flat Earth, so it differs at the near, centre and far edges. Only the range resolution depends on the chirp.
- Azimuth: `f_etac = 2 V_r sin theta_rc/lambda` (5.33); `Delta f_dop = 0.886 * 2 V_r cos theta_rc/L_a` (5.37); `alpha_os,a = PRF/Delta f_dop`; `T_a = 0.886 lambda R(eta_c)/(L_a V_r cos theta_rc)` (5.38); `K_a = 2 V_r^2 cos^3 theta_rc/(lambda R_0)` (5.39); `L_s = R_0 theta_bw/cos theta_rc` (5.51); `rho_a = (L_a/2) gamma_wa` (5.47); `rho'_a = R(eta_c) theta_bw` (5.46); `N_a = ceil(T_a PRF)`. The azimuth resolution does not depend on the chirp.

Handout notes: Table 2 gives `T_a` in microseconds but the values (3.4 s and 0.64 s) are seconds. (5.38) and (5.51) differ by `1/cos theta_rc` when the squint is not zero (`V_r T_a = R(eta_c) theta_bw/cos theta_rc` versus `L_s = R(eta_c) theta_bw`); both are implemented as printed.

Worked values for the defaults: `lambda = 3.18928 cm`, `R_0 = 29 957.4 m`, `G = 28 239.1 m`, `eta_c = -2.0916 s`, edges `67.127 deg` / `73.873 deg`, slant swath `10 275 m`, ground swath `10 880 m`, `T_win = 1656.7 us`, `N_max = 198 800`, `N_swath = 9 426`, `rho_r = 1.328 m`, `rho_g = 1.441 / 1.409 / 1.382 m`, `f_etac = 273.6 Hz`, `Delta f_dop = 442.9 Hz`, `alpha_os,a = 1.355`, `T_a = 3.387 s`, `K_a = 130.8 Hz/s`, `L_s = 846.6 m`, `rho_a = 0.5 m`.

3D view: schematic figure like Cumming & Wong Fig. 4.1 (sensor path, radar track, P1/P2, nadir, R, R_0, squint and look arcs, plane of zero Doppler, G, X, beam fan, footprint, near/far, swath, synthetic aperture, target). It trades fidelity for readability: the azimuth axis is stretched (auto factor `round(ground swath / azimuth footprint)`, 1-50, with a slider, "Auto" and "True scale"), a nonzero squint is drawn with at least 6 deg, and points, arcs and lines are oversized. A "Not to scale" badge shows the factor. The scene carries only short symbol tags (P1, P2, H, R(eta_c), R_0, theta_l, G, X, Near, Far, L_s; the squint arc, drawn without a tag, spans from a dashed zero-Doppler reference line out of P1 to R(eta_c)); a legend beside it lists every element with its true value and "?" button (symbolic equation and symbol legend, no substituted values), including range samples (needed versus in the window, fits/exceeds) and resolutions. Hovering a legend row or an element highlights it and dims the rest. The tags are plain DOM elements in an overlay moved every frame from the camera projection (`ProjectedLabels`), not drei `<Html>` (one React root per label logged unmount errors in development); the beam-pattern surface labels work the same way. Camera presets: 3/4 view, cross-track, footprint, fit; the camera reframes on load and when the scene size changes more than 3x. Cards below the figure list the range sampling, range resolution and azimuth values. On wide screens the legend sits beside the 640 px figure and scrolls inside its height.

## Target placement and beam pattern (Scene)
Point targets are offsets `(Delta x, Delta y)` in meters from the scene centre `(0, G)` plus a real amplitude `A_0 > 0`; at most 16. The Target placement card has a top-view map at true scale (along-track horizontal, ground range vertical with far at the top, zoom and pan) that draws the footprint's Near and Far edges as lines and shades the band between them; the scene centre G is a dashed line. Dragging a target moves it (clamped to the band, whole meters; only the drop commits), double-click inside the band adds one, Delete removes the selected one, and a numeric table below stays in sync (typing a `Delta y` outside the band flags it in amber). The bounds always come from the current Scene (`near_ground_range`, `far_ground_range` of `scene_geometry`), and targets stay as offsets from G, so they follow the scene centre. Along-track placement has no footprint bound (the beam slides with the platform); a large `Delta x` only adds pulses, limited by 2^24 samples after the optional azimuth presum of the Raw data block. Targets are also drawn as dots in the 3D view.

Flight: the platform records between two along-track positions `[x_a, x_b]`, Auto (default, the union of the targets' main lobes) or Manual (km in the UI, `flight_start`/`flight_stop` in m in the API, both null for Auto). Manual starts from the auto interval rounded outwards to whole metres. Sky-blue Start/Stop lines mark it on the map (dashed in Auto, draggable in Manual; the drop commits whole metres). A bar under each target shows the platform x that sees it in the azimuth main lobe, `x - R_0 tan(theta_rc +/- theta_s)`: green inside the flight, amber cut, gray outside. Each table row shows the aperture % and warns when the target's zero-Doppler position is outside the flight. The flight length and time, the matrix size against 2^24 and any error come from `POST /stages/raw_data_grid` (debounced 300 ms).

Beam pattern: the Scene parameter panel selects `beam_pattern` by name (`sinc2` now). The Beam pattern card shows a rotatable surface of the two-way weight `w(theta_az, theta_el)` (dB or linear) with azimuth and elevation cuts and the -6 dB / `theta_bw/2` marks. It comes from `antenna_pattern`, which uses the same primitives as the raw data (the stage still returns the ground grid, which the web app no longer draws).
- Angles of a ground point `(x, y)` seen from the platform at absolute slow time `eta'`, in the frame of the footprint equations: `theta_az = arctan((x - V_r eta')/sqrt(H^2 + y^2)) - theta_rc`, `theta_el = arctan(y/H) - theta_l`. The handout's (5.30), `theta = arctan(V_r (eta - eta_c)/R_0)`, is the small-angle form of `theta_az`; the exact form is used so the Beam pattern card and the echo agree.
- One-way pattern (5.26): `p(theta) = sinc(0.886 theta/theta_bw)` inside its main lobe, 0 from the first null `theta_s = theta_bw/0.886 (= lambda/D)` outwards. Two-way weight (5.27 per plane): `w = p_az^2 p_el^2`, 1 at the beam centre and 0.5 at `+/- theta_bw/2` in a plane. The elevation pattern is by analogy with the elevation beamwidth (the handout has none).
- Plug-in rule: a new pattern is one primitive pair (pattern, support angle), one branch in `evaluate_beam_pattern`/`beam_support_angle` and one value of `BeamPatternName`.
- Defaults: `theta_s,az = 0.0318928 rad (1.827 deg)`, `theta_s,el = 0.1328867 rad (7.614 deg)`; allowed `Delta y` from `-4534.6` to `+6345.4 m` (near/far ground range `23 704.5 / 34 584.5 m`); a target at `Delta y = 1000 m` has elevation weight `p_el^2 = 0.978449`.

## Presets
Whole-scenario presets: Signal, Scene, targets, flight and the processing graph. A "Presets" button in the nav pill opens a glass dialog (`GlassDialog`, shared with the "?" windows) with three sections: save the current configuration, built-in, saved.
- Built-in (nine, in `web/src/lib/scenario/presets.ts`, pinned by `api/tests/routers/test_presets.py`): airborne X-band (handout Table 2, the defaults); C-band airborne squint 0 deg (Table 5); squint 22.8 deg (Table 5); squint 3.5 deg and 21.9 deg (Table 6); drone with a wide beam (L_a = 0.1 m, PRF 500 Hz, three targets, migration of about 58 range cells); ERS-1/2; RADARSAT-1 (Cumming & Wong data set); UAVSAR (about 60 s and 2 GiB per run). Squinted ones carry the Squinted RDA group.
- Saved presets: name trimmed to 1-60 characters, not a built-in name (case-insensitive), at most 50; saving an existing name replaces it in place ("Replace"). Stored in `localStorage` under `sar-sim:presets:v1`. "Export saved" downloads `sar-sim-presets.json` (`{format: "sar-sim-presets", version: 1, presets}`); "Import..." merges a file (or a bare array): the same name replaces, new names are appended, a built-in name gets " (imported)", invalid items and those past 50 are skipped.
- Loading asks for confirmation, then `setScenario` replaces the whole scenario and bumps a revision counter (`useScenarioRevision`) that the workspaces add to their form keys so the forms remount with the new values.

## Raw data (source block)
The unprocessed, demodulated baseband echo `s_0(tau, eta)` of the point targets over one flight (handout (5.41)/(7.1)): rows are pulses (slow time), columns are range samples (fast time), complex64. The Processing canvas shows it as its source node, read-only, with links back to Scene (targets) and Signal (pulse).
- Model: flat Earth, straight track, one squint for all targets, stop-and-go (the platform moves between pulses but is frozen during each round trip; for the defaults it moves about 5 cm per round trip, a constant azimuth shift of about 2.5 cm, 1/20 of the azimuth resolution, and no defocus). Target i has `eta_ca = Delta x/V_r` (absolute time, `eta' = 0` at `x = 0`) and uses `eta = eta' - eta_ca` in `R(eta) = sqrt(R_0^2 + V_r^2 eta^2)` (handout note under 7.1), with `R_0 = sqrt(H^2 + y^2)`.
- Each range line is the transmitted chirp delayed by `2R/c` (evaluated at the exact sample times, so fractional delays are exact), times the carrier phase `exp(-j 4 pi f_0 R/c)`, the amplitude `A_0` and the two-way weight `w`; the scene is the sum over targets. The carrier phase is what creates the azimuth chirp that azimuth compression will focus.
- Grids: pulses at `n/PRF` from `floor(eta'_a PRF)` to `ceil(eta'_b PRF)`, where `[eta'_a, eta'_b]` is the union of the targets' azimuth main-lobe intervals `eta_ca - (R_0/V_r) tan(theta_rc +/- theta_s,az)`; range samples at `m/f_s` from the earliest echo start to the latest echo end (the gate fits the targets) (Auto flight). A manual flight `[x_a, x_b]` records the pulses `n = ceil(x_a PRF/V_r)` to `floor(x_b PRF/V_r)` (`flight_pulse_window`); each target is simulated on the pulses of its main lobe inside it, so a cut target keeps only part of its synthetic aperture (`aperture_fraction` = its lit pulses inside the flight over those of its whole main lobe), and the range gate fits the recorded echoes. A target whose zero-Doppler position is outside the flight focuses outside the image.
- Worked values (defaults, one target at the scene centre, `A_0 = 1`): `R_0 = 29 957.443 m`, `eta_c = -2.09164 s`, interval `(-5.917937, 1.730405) s`, first pulse `-3551`, `4591` pulses, first sample `23 382`, `1231` samples, beam-centre row `2296`. Manual flights on the same scene: -1000..433 m gives 3440 pulses from -2400, gate 1215, aperture 74.9 %, IRW_a 0.648 m unchanged (the cut lies outside the 3 dB Doppler band); -523..433 m gives 2295 pulses, aperture 50.0 %, IRW_a 1.154 m, PSLR_a -13.7 dB and half the peak.
- Limits: a target outside the footprint near/far ground range, a target no pulse illuminates, a gate wider than the receive window (`N_max`) or more than 16 targets is rejected with 422, and so are only one flight bound, `flight_stop <= flight_start`, a flight with no pulse, or a target with no lit pulse inside the flight; over the cap with a manual flight the hint says to shorten the flight. The `2^24`-sample cap (128 MiB complex64) applies to the matrix the Raw data block outputs, after the optional presum; with presum the full-rate grid it streams may hold up to `2^27` samples. Over the cap, the error names the smallest presum factor that fits. No noise yet.
- Azimuth presum: the Raw data block's `presum` param `k` (1 to 16, default 1, never chosen automatically) simulates the pulses in chunks of about `2^22` samples, low-pass filters them in slow time around `f_etac` (Kaiser-windowed sinc, `2Dk + 1` taps, `D = 16`, `beta = 8`, unit gain at `f_etac`, cut-off `PRF/(2k)`) and keeps the pulses `kq` (`q` from `ceil(n_0/k)`). The output rate is `PRF/k` and the full-rate matrix is never stored. Pass band within 1e-4 of 1 up to 0.8 PRF/(2k) from `f_etac`, -6 dB at the edge, below -80 dB from 1.3 PRF/(2k). PRF/k must stay above the Doppler bandwidth (about 0.886 `2V_r/L_a`, 443 Hz here). Worked values: one centre target at PRF 2400 Hz (18 358 x 1231 samples, over the cap) presums with `k = 4` to 4590 x 1231 (first pulse -3551) and focuses like the PRF 600 Hz scene (IRW_a 0.648 m, PSLR_a -24.9 dB). Three targets 1 km apart at PRF 2400 Hz (37 558 x 1231) presum in about 20 s, and the RDA finishes in about 30 s in total (peak 1.5 GiB).
- Rendering: `raw_data_grid` sizes the matrix and runs the checks without computing a sample; `raw_data` evaluates any sub-grid of pulses and range columns (`start + stride j`), the whole matrix by default, which is what the Raw data block uses. The canvas renders it like every node (dB magnitude, phase and real part, with drag-to-zoom). The Raw data node's details list each target's ground range, `R_0`, `eta_ca`, `eta_c` and elevation weight, main-lobe interval (platform x) and aperture fraction.

## Processing canvas
Design (grilling session, see DECISIONS.md): the Processing workspace is a block-diagram canvas that replaces the stepper.
- Topology: a DAG with fan-out only. Raw data is the one source; every other block has exactly one data input; no cycles; at most 32 nodes.
- Blocks are stages. Range and azimuth FFT/IFFT are blocks, so intermediates such as the range-Doppler image are visible. A wire joining incompatible domains is refused with a hint (and rejected by the API).
- Groups: a complete algorithm (RDA first: range FFT, range compression, range IFFT, azimuth FFT, RCMC, azimuth compression, azimuth IFFT; sinc RCMC, no SRC) is a collapsible group node defined by a backend pipeline. Expanding it shows its blocks inline in a frame.
- Display: viridis dB magnitude (0 to -40 dB from the node's peak, block-maximum decimation to at most 1024 pixels per axis) for every node, plus phase (gray) and, for Raw data, the real part (gray), each with a colorbar, a per-block caption and axes in metres or MHz/Hz. Dragging a rectangle on any plot of the node shown in the details panel re-renders that window from `POST /processing/image` at full resolution (up to 1024 samples per axis); Reset zoom returns to the full view. Phase and real part are fetched only for that node, after the run ends. A Point-target analysis sink block gives the final result: chips, cuts, IRW/PSLR/ISLR against rho_r and rho_a.
- Parameters are per block, with 'Same as Signal' for window, beta and filter design. The graph reruns 300 ms after any change.
- Server: full matrices in an LRU keyed by the hash of the node's upstream (1 GiB); views cached; one graph at a time.
- Persistence: the graph is part of the scenario (`v4`), default Raw data -> RDA -> Point-target analysis.
- Implemented (squint correction): the `squint_correction` block (range frequency, slow time) multiplies the range-compressed spectrum by `exp{-j 4 pi (f_0 + f_tau) V_r sin(theta_rc) (eta - eta_ref)/c}`, `eta_ref = -R_0c tan(theta_rc)/V_r`. It removes the linear range walk and moves the Doppler centroid to 0 Hz; the data are flagged `squint_corrected`. Azimuth FFT then centres on 0 Hz, RCMC uses the exact residual migration, azimuth compression the exact filter of the corrected geometry, and each target focuses at its beam-centre crossing `(x_w, R_w) = (x - R_0 tan(theta_rc), R_0 cos(theta_rc) + R_0c sin^2(theta_rc)/cos(theta_rc) + x sin(theta_rc))` (the image is skewed by `x sin(theta_rc)`). The `rda_squint` pipeline ("Squinted RDA") inserts the block after range compression. Measured: default 1 deg gives IRW 1.563/0.646 m, PSLR -20.90/-27.66 dB, errors below 0.02 m (plain RDA: PSLR_a -24.9 dB, +0.13 m); default 3 deg and Table 6 3.5 deg, which the plain RDA places outside the image, now focus (PSLR_a -27.67 / -28.33 dB); RADARSAT-1 (-1.584 deg) gives IRW 5.197/9.70 m, PSLR_a -28.29 dB.
- Motion compensation is deferred; the tilt of the raw data is nominal range cell migration, corrected by RCMC.
- Implemented (T1): `range_fft`, `range_ifft`, `azimuth_fft`, `azimuth_ifft`, `range_compression` and the `raw_data` source. Range FFT length 2464 and azimuth FFT length 9216 for the default scene; the azimuth FFT is centred on `k_c = 4203` (`f_etac = 273.61 Hz`, Doppler axis from -26.4 Hz to 573.6 Hz); the beam-centre row 2296 compresses at range column 604 (604.20 expected), with peak 0.955 T (rectangular window) or 0.711 T (Kaiser 2.5).
- Implemented (T2): `rcmc`, `azimuth_compression`, `point_target_analysis_2d` and the `rda` pipeline. In the default scene the range-Doppler migration is 4.56 m at `f_etac` and 14.94 m at the upper 3 dB Doppler edge (range cell 1.249 m); over the 3 dB band the range peak spans columns 601 to 613 before RCMC and sits in column 601 (600.55 expected) after it. The focused centre target peaks at row 3551, column 601. Rectangular windows: IRW_r 1.330 m (rho_r 1.328 m), IRW_a 0.552 m (rho_a 0.5 m, widened by the two-way antenna taper), PSLR -13.24 / -16.2 dB, ISLR -10.57 / -15.3 dB; Kaiser 2.5 in both axes (block defaults): IRW_r 1.562 m, IRW_a 0.648 m, PSLR -20.9 / -24.9 dB. Position error +0.13 m in azimuth (the parabolic filter fits K_a at `f_etac`) and +0.02 m in range. Without RCMC the peak drops 3.8 times and IRW_r grows to 2.24 m; with the scene-centre reference a target 1000 m farther in ground range defocuses (peak / 6) and shifts about 10 m in azimuth. A full RDA run of the default scene takes about 7 s in process (10.3 s before the performance pass); downstream edits reuse cached matrices.
- Implemented (T3): `@xyflow/react` 12.12.0 (pinned). The graph in the scenario is the single source of truth; React Flow nodes and edges are derived from it, with only node sizes, drag positions and the selected wire kept beside it, and positions written back at drag end. A floating glass palette lists the blocks by category and the catalog pipelines; entries are dragged onto the canvas and wired by hand. A new wire into a node replaces its input; a refused wire (wrong domain, loop, into Raw data, out of a sink) is never created and a hint shows the API's reason plus a fix, for example 'Range compression needs range frequency, got range time. Add a Range FFT before it.'. Delete or Backspace removes the selected block or wire (not Raw data); at most 32 blocks, a group counting each of its blocks. Only the part connected to Raw data is sent. A group expands inline (nodes to its right shift by the extra width); its inner blocks show thumbnails and open their views and params when clicked, which marks the group custom ('Restore defaults' undoes it); 'Ungroup' turns it into ordinary wired blocks; inner blocks cannot be wired out. Range compression and Azimuth compression have one 'Same as Signal' switch each, on by default (window, beta, Taylor; plus filter design for range); turning it off copies Signal's values. The graph reruns 300 ms after any change with one request in flight, keeping the last good image of every node. The graph lives only in `localStorage` (`v4`); scenario files are not implemented yet.

## Numerical conventions
- `rect(u) = 1` for `-1/2 <= u < 1/2`, else 0. Every window and the chirp use the mask `(x >= -L/2) & (x < L/2)`.
- Centered axes: `t_n = (n - N//2)/f_s`, `f_k = (k - N//2) f_s/N`; spectra are stored in fftshift order.
- Fourier transforms use continuous scaling: `G = (1/f_s) fftshift(fft(ifftshift(g)))`, and the inverse multiplies by `f_s`. Replica-filter compression then equals the continuous convolution (peak = T for a rectangular window).
- `replica` matched filter: `H = conj(FT{w s})`, centered replica, target registers at its delay, peak phase 0.
- `analytic` matched filter: `H = W(f, |K|T) exp(j pi f^2/K)`; peak phase is `+pi/4 sgn(K)` because the stationary-phase constant is not in `H`.
- Axis transforms: `fourier_transform_axis` pads with zeros at the end of the axis, puts `t = 0` at index `floor(N/2)` of the padded line and rolls the output by `-k_c` so bin `k_c` sits at the middle; `inverse_fourier_transform_axis` undoes the roll and keeps the first `n` samples. Frequency bin `k` is at `(k + k_c - floor(N/2)) f_s/N`.
- RCMC: `Delta R = lambda^2 R_0 f_eta^2/(8 V_r^2)` (C&W 6.25) on the absolute Doppler axis, shift `2 Delta R f_s/c` samples, 8-tap sinc kernel tapered by a Kaiser window (beta = 2.5), normalised to unit gain and tabulated every 1/256 sample; samples outside the gate are zero.
- Squint correction: `S_w = S exp{-j 4 pi (f_0 + f_tau) V_r sin(theta_rc) (eta - eta_ref)/c}`; residual migration `Delta R = R_0 [(1 - sin(theta_rc) sin(theta_eta))/cos(theta_eta) - cos(theta_rc)]`, `sin(theta_eta) = sin(theta_rc) + lambda f/(2 V_r)`; filter `W_a exp{j (4 pi R_0/lambda)[cos(theta_eta) - cos(theta_rc) + (lambda f/(2 V_r)) tan(theta_rc)]}`; column range `R_0 = (R - R_0c sin^2(theta_rc)/cos(theta_rc))/cos(theta_rc)`.
- Azimuth compression: `H = W_a(f_eta) exp(-j pi f_eta^2/K_a(R_0))`, K_a of (5.39) per range bin (or at the scene centre), window over `f_etac +/- Delta f_dop/2`.
- 2D point-target analysis: peak searched within +/-32 samples of `(eta_ca, 2R_0/c)`; the chip is demodulated by `exp(-j 2 pi f_etac eta)` before the FFT interpolation; chip axes in metres (`x = V_r eta`, `R = c tau/2`).
- Phase error: `H_e = H exp{-j QPE (2f/B)^2}`, a first-order model of a filter with chirp rate K+ΔK; metrics not measurable inside the chip are null.
- Point-target analysis: 32-sample chip around the coarse peak, FFT zero-padding interpolation by 16. PSLR main lobe is bounded by the first nulls. ISLR main lobe is `|t - t_p| <= 2.8 IRW / 2`; the 2D main lobe is the rectangle with the same rule per axis.

## Testing
- `pytest` validates code behavior (tests mirror `primitives/` and `stages/`).
- CI (`.github/workflows/ci.yml`, GitHub Actions) runs on pushes to `master` and on pull requests: the `api` job (ruff check, ruff format --check, pytest on Python 3.14) and the `web` job (pnpm lint, typecheck, build, and a check that `openapi.json` and `schema.d.ts` match the API).
- The user validates the app visually.
- Use the `primitive-function` skill to write primitives and their tests; the `docstring-test-generator` agent audits docstrings and fills missing tests.

## Working agreement
Shared agent rules live in `AGENTS.md`, which Codex and Copilot read natively and Gemini CLI reads through `.gemini/settings.json`. `CLAUDE.md` imports it and adds Claude Code notes. Project skills live in `.claude/skills/`, and `.agents/skills` links to it for Codex and Gemini CLI.
- Planning is done by the strongest model (Claude: Opus or higher); implementation by a smaller one (Claude: Sonnet or Haiku at effort <= high). Plans must therefore be executable without judgment calls: small atomic tasks, exact file paths, function signatures, LaTeX equation text, acceptance criteria (tests to pass, commands to run), no open design questions. See `PLANNING_TEMPLATE.md`.
- Always plan before acting, even for small changes. Every plan starts with grilling: Matt Pocock's `grilling` skill, or the same interview where it is not installed. It is skipped with one line when no decision is open.
- Git is used. The user runs every `git add`, `git commit` and `git push`; agents run none of them and stage nothing (all three are denied in `.claude/settings.json`, which only Claude Code enforces). When a whole plan (one approved plan or request) is done, the agent posts its commit as one fenced `bash` block for the user to review, edit and run: `git add <paths>` (never `-A` or `.`), then `git commit -F - <<'EOF'` with a Conventional Commits message and `EOF`. Exactly one commit per plan, with code, tests and docs together; a task too big for one commit is split into several plans, never into several commits, and never one commit per edit. The plan's `## Commit` section gives its paths and message. Never add an agent as co-author: no `Co-Authored-By` or `Claude-Session` trailers in commits, no "Generated with Claude Code" line in PRs. Use the `conventional-commits` skill.

## Directory tree
```
Simulador_SAR/
├── AGENTS.md                  # agent rules shared by Claude Code, Codex, Gemini CLI, Copilot
├── CLAUDE.md                  # imports AGENTS.md + Claude Code notes
├── README.md                  # overview, screenshots, quick start: Docker, ./dev.sh, tests
├── CONTRIBUTING.md            # contributor guide for people
├── LICENSE                    # MIT
├── CITATION.cff               # citation metadata (GitHub "Cite this repository")
├── .editorconfig
├── .github/workflows/ci.yml   # CI: ruff, pytest, eslint, tsc, next build, API types drift
├── .claude/                   # skills/, agents/, agent-memory/, settings.json
├── .agents/skills             # symlink to .claude/skills (Codex, Gemini CLI)
├── .gemini/settings.json      # makes Gemini CLI read AGENTS.md
├── dev.sh                     # starts API + web together
├── compose.yaml               # production images of api + web (docker compose up --build)
├── docs/                      # SPEC.md, DECISIONS.md, PLANNING_TEMPLATE.md, images/ (README screenshots)
├── api/                       # Python / FastAPI (uv project)
│   ├── .python-version        # 3.14
│   ├── Dockerfile             # python:3.14-slim + uv, uvicorn
│   ├── pyproject.toml
│   ├── src/sar_sim/
│   │   ├── main.py
│   │   ├── core/              # registry, blocks, graph, pipelines, metadata decorators, param schemas, hash caches
│   │   ├── primitives/        # signal/ geometry/ (acquisition, beam, swath, azimuth, targets) echo/ (antenna, sampling, raw_data) processing/ quality/
│   │   ├── stages/
│   │   ├── pipelines/         # registered block chains (rda, rda_squint)
│   │   ├── render/            # array -> JSON profiles (dB, wrapped/unwrapped phase); raster.py: viridis/gray PNG views; colormaps.py: viridis table
│   │   ├── routers/           # catalog, stages, processing (scenarios later)
│   │   └── schemas/           # Pydantic models
│   ├── scenarios/
│   └── tests/                 # mirrors primitives/ and stages/
└── web/                       # Next.js (pnpm)
    ├── Dockerfile             # node:24-slim, Next standalone server
    └── src/
        ├── app/               # signal/ scene/ processing/
        ├── components/        # glass/ params/ plots/ equation/ presets/ signal/ scene/ processing/ stepper/
        ├── lib/               # api/ (generated types + client), scenario/, processing/ (graph model, domains, request)
        └── styles/            # Tailwind tokens, ambient background
```
