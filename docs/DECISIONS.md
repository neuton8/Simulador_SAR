# Decisions

## Open

- Ambiguities and PRF timing are not modelled: the PRF only has to exceed the Doppler bandwidth and leave the swath echo inside 1/PRF - T, the echo comes from the antenna main lobe only, and a real design picks the PRF in a timing diagram trading AASR against RASR and swath with MNR as the image-quality target; to grill: computed ratios only, or ambiguous echoes in the raw data (needs the antenna sidelobes) (raised 2026-11-25, area RAW)
- Distributed-target sensitivity (NESZ) is not modelled: the link budget covers point targets only, with no sigma0 and no noise-equivalent sigma zero; to grill: where it shows (Link budget card, across the swath) and whether it waits for distributed scenes (raised 2026-11-25, area LNK)
- Average power and duty cycle are not modelled: the link budget uses the peak power P_t and neither computes nor bounds P_avg = P_t T PRF or the duty cycle, although they set the NESZ and the transmitter limits; to grill: a derived value only, or a duty-cycle limit with a warning (raised 2026-11-25, area LNK)
- ADC and data rate are not modelled: the raw data are complex floats, with no ADC bit depth, quantization noise, saturation, receiver gain or raw data rate and volume; to grill: quantization in the raw data (and BAQ compression), or only a data-rate budget (raised 2026-11-25, area RAW)
- Hardware errors beyond the matched filter's chirp-rate error (QPE) are not modelled: phase noise, amplitude and phase ripple, I/Q imbalance, chirp nonlinearity, per-element errors or failed T/R modules of the array, which set the achievable PSLR and ISLR in real systems; to grill: which errors, where they enter (transmit, receive, array) and whether they get a sweep like the QPE (raised 2026-11-25, area SIG)
- Radiometric calibration is not modelled: the processor corrects neither the elevation pattern nor the range spreading loss, and no calibration constant converts image values to sigma or sigma0 (the 2D analysis measures the peak magnitude but nothing uses it); to grill: correction blocks in the processing chain and the calibration constant (raised 2026-11-25, area FOC)
- Image geometry and terrain are not modelled: the focused image stays in slant range and azimuth with no ground-range projection or geocoding, and with a flat Earth and targets at z = 0 there is no foreshortening, layover or shadow; to grill: a ground-range resampling block and terrain heights for targets (raised 2026-11-25, area FOC)
- Imaging modes and products are a scope question, not missing physics: only stripmap is simulated, and spotlight, ScanSAR, TOPS, polarimetry and interferometry are neither planned nor ruled out; to grill: which, if any, belong to the thesis scope (raised 2026-11-25, area FOC)
- Squint-corrected data in Azimuth correlation is deferred: azimuth_correlation refuses data flagged squint_corrected because its parabolic and hyperbolic replicas assume the uncorrected geometry, and a time-domain replica for the corrected geometry (the exact filter of squint_corrected_azimuth_matched_filter) is not designed yet (raised 2026-11-25, area FOC)
- Point-target analysis reads the measured SNR of a 48-pixel ground Back-projection patch about 88 dB below the ideal image SNR (circular drone preset: 17.0 dB against 104.8 dB): is the noise box or the ground gain wrong? (raised 2026-11-27, area PTA)

## D-01: Adopt constitution v1.0 (2026-11-25)
Status: accepted
Refs: AGENTS.md, docs/changes/archive/2026-11-25-constitution-adopt/
The rules already in AGENTS.md became numbered principles C-01 to C-18, all MUST, so agents and principia's /grill and /verify can cite and check them; principia's /grill and plan format come first, with Matt Pocock's grilling and docs/PLANNING_TEMPLATE.md as fallbacks for collaborators without the plugin. C-19 (Theory first) was added so every new computed quantity starts from equations the user approved against their papers; the PDFs stay out of git because the repo is shared.

## D-02: Processing algorithm (2026-11-20)
Status: accepted
Refs: area FOC, area PRC
Basic Range-Doppler (C&W Fig. 6.1: sinc RCMC, no SRC) comes first, as a group on the processing canvas; Chirp Scaling, Omega-K and back-projection follow as other groups and are compared with it through fan-out. Back-projection was added as its own group (Range correlation -> Back-projection, no FFT), with in-app block timing and a benchmark script.

## D-03: Back-projection region (2026-11-25)
Status: accepted
Refs: area FOC, area BG
`region = targets` (default, patches around each target) or `full` (every pixel); a graph with a full Back-projection always runs as a background job, where the worker gives the block the whole input matrix (chunk mode `matrix`). The block is NumPy only for now; Numba comes later.

## D-04: Back-projection interpolation and grid (2026-11-25)
Status: accepted
Refs: area FOC
Pulses are read with the 8-tap Kaiser sinc that already serves the RCMC (shared kernel table), not with FFT upsampling, and the block uses the same exposure and window as the Azimuth matched filter. The output sits on the zero-Doppler grid.

## D-05: Presets and default parameters (2026-11-25)
Status: accepted
Refs: area PRE
Presets cover the whole scenario (Signal, Antenna, Scene, targets, flight, graph) from one "Presets" dialog, with built-ins plus user-saved ones in `localStorage` and JSON export/import; the defaults stay the airborne X-band column of Table 2 (squint 1 deg). The drone preset uses L_a = 0.1 m and PRF 500 Hz because 0.3 m and 250 Hz migrate only about 6 cells.

## D-06: System strip (2026-11-25)
Status: accepted
Refs: area APP, area API
A glass strip on every page shows the machine running the API (the same PC locally, the server later), read from the API and never from the browser, so it stays true when the app connects to a remote server. It is information only: the simulator does not use the GPU.

## D-07: Deployment is deferred (2026-11-01)
Status: accepted
Refs: area API
The app stays local-only for now; hosting, CORS, persistence, authentication and choosing the server at runtime (today `NEXT_PUBLIC_API_URL` is fixed at build time) get their own plan. The stated goal is to connect the app to a remote server that runs the code.

## D-08: Fidelity beyond point targets is deferred (2026-11-25)
Status: accepted
Refs: area RAW, area ANT
Distributed scenes and motion errors are not modelled yet; receiver noise is implemented and the antenna main lobe is covered, but sidelobes in the echo and electronic steering wait for the Antenna workspace to need them.

## D-09: Frontend tests with Vitest (2026-11-25)
Status: accepted
Refs: area API
Vitest (`cd web && pnpm test`) covers the pure modules of `web/src/lib/`, while hooks and components are checked visually. A Playwright smoke test is deferred.

## D-10: Model Story as a notebook (2026-11-25)
Status: accepted
Refs: area MDL, docs/changes/model-story-chapters/plan-graph.md
Story on /model shows one chapter at a time as a notebook of full-width cells in dataflow order, each with its equation, the inputs it uses and links to the cells that feed it or that it feeds. Explore keeps lane plus order.
Considered: a per-chapter elkjs graph was built first and rejected after a visual check, because even a small graph made the student decode arrows instead of reading the derivation.

## D-11: Matched filter design (2026-11-25)
Status: accepted
Refs: area SIG
Both `replica` (default) and `analytic` matched filters exist, selected by `filter_design`.

## D-12: Smoothing windows (2026-11-25)
Status: accepted
Refs: area SIG
The offered windows are rectangular, Kaiser (default, beta = 2.5), Hamming, Hann and Taylor.

## D-13: ISLR main lobe (2026-11-25)
Status: accepted
Refs: area PTA, area SIG
The main lobe for ISLR is `alpha = 2.8` times the IRW, and a rectangle in 2D.

## D-14: Point-target interpolation (2026-11-25)
Status: accepted
Refs: area PTA
The point-target chip is 32 samples, interpolated by FFT zero padding by 16.

## D-15: Chirp parameterisation (2026-11-25)
Status: accepted
Refs: area SIG
The chirp is defined by pulse duration `T`, signed chirp rate `K` and sampling rate `f_s`; the bandwidth is derived.

## D-16: 2D quality metrics (2026-11-25)
Status: accepted
Refs: area PTA
The 2D quality metrics are used by the Point-target analysis block of the Processing canvas, on the focused image.

## D-17: Glass library (2026-11-25)
Status: accepted
Refs: area APP
The glass chrome uses `@avenra/liquid-glass` 1.2.0.
Considered: `liquid-glass-react`, rejected because it reads `navigator` during render (breaks SSR) and positions itself with `top/left 50%` plus a translate, so it cannot be an in-flow panel.

## D-18: Pulse size limit (2026-11-25)
Status: accepted
Refs: area SIG, area API
A request is limited to 16384 samples per pulse (`pulse_duration * sampling_rate`).

## D-19: Web toolchain (2026-11-25)
Status: accepted
Refs: area API
The web side uses Node 24 (nvm) and pnpm via corepack, with TypeScript pinned at 5.9.3 because `openapi-typescript` 7.13.0 needs TypeScript 5.

## D-20: Web typecheck runs next typegen first (2026-11-25)
Status: accepted
Refs: area API
`pnpm typecheck` runs `next typegen` before `tsc` because Next 16 generates the global `LayoutProps` type, and bare `tsc` fails on a clean checkout.

## D-21: Signal workspace UI (2026-11-25)
Status: accepted
Refs: area SIG
Signal is a sidebar plus plot grid with live recompute debounced 300 ms, keeping the last good plots on invalid input; inputs use engineering units (us, MHz, MHz/us) converted to SI client-side.

## D-22: Quadratic phase error model (2026-11-25)
Status: accepted
Refs: area SIG
The error is a pure quadratic phase on the matched filter, QPE = πΔK(T/2)^2, with ΔK/K as the input in percent; abs(QPE) is limited to 2π and unmeasurable metrics are null.

## D-23: Dev launcher (2026-11-25)
Status: accepted
Refs: area API
`./dev.sh` runs uvicorn (with reload) and `next dev` together, prefixes their logs `[api]` and `[web]`, and stops both when either exits or on Ctrl+C.

## D-24: Workspace data flow (2026-11-25)
Status: accepted
Refs: area API, area SIG
One browser scenario lives in a `useSyncExternalStore` store persisted to `localStorage`, because the `set-state-in-effect` lint rule rules out load-in-effect. Signal edits it and later workspaces read it; Scene inherits only T, K and f_s from Signal, and the carrier and antenna from Antenna.

## D-25: Scene geometry model (2026-11-25)
Status: accepted
Refs: area SCN
The scene is a flat Earth with a straight, airborne track and the rectilinear model V_s = V_g = V_r (handout 5.8); the curved-Earth equations 5.1-5.9 are not used.

## D-26: Scene 3D view is schematic (2026-11-25)
Status: accepted
Refs: area SCN, area APP
The 3D view is schematic by default (azimuth stretched, small squints exaggerated, oversized marks, a "Not to scale" badge), with values and "?" in a side legend and only symbol tags in the scene. It uses three.js through `@react-three/fiber`, loaded with `next/dynamic` (`ssr: false`), an exception to "Canvas + D3", which is for plots.
Considered: the true-scale figure, which was unreadable (true scale stays available on demand).

## D-27: Scene pointing and beam (2026-11-25)
Status: accepted
Refs: area SCN, area ANT
The look angle `theta_l` (off-nadir) points the beam, and the elevation beamwidth is `0.886 lambda/W_a`, by analogy with (5.26), because the handout gives no elevation formula.

## D-28: Scene targets (2026-11-25)
Status: accepted
Refs: area TGT
Up to 16 point targets are offsets `(Delta x, Delta y)` from the scene centre with a real amplitude, placed on a true-scale top-view map with a synced table. The cross-track bound is the footprint's near/far 3 dB edges (a target outside is rejected); along-track is unbounded.

## D-29: Range resolution in Scene (2026-11-25)
Status: accepted
Refs: area SCN, area SIG
Scene uses the `gamma_w` measured by Signal's point-target analysis, so it inherits the window as well as T, K and f_s.

## D-30: Scenario storage (2026-11-25)
Status: accepted
Refs: area API
One scenario (signal, scene, antenna, targets, flight, link, graph) is stored in `localStorage` under a versioned key (`sar-sim:scenario:v8`); older versions are read once when the current one is missing and migrated, and the suffix is bumped whenever the shape changes.

## D-31: Handout notes (2026-11-25)
Status: accepted
Refs: area SCN
Table 2 gives `T_a` in microseconds but the values are seconds, and (5.38) `T_a` and (5.51) `L_s` differ by `1/cos theta_rc` for nonzero squint; both formulas are implemented as printed.

## D-32: Beam pattern selected by name (2026-11-25)
Status: accepted
Refs: area ANT
The pattern is selected by `beam_pattern` (`sinc2` or `array`); `sinc2` is the one-way `sinc(0.886 theta/theta_bw)` main lobe in azimuth (5.26) and, by analogy, in elevation, combined as the two-way weight `w = p_az^2 p_el^2` (5.27). A new pattern is one `PlaneBeam` branch plus one schema value, and array patterns are measured (theta_3dB and first minimum).

## D-33: Beam angles (2026-11-25)
Status: accepted
Refs: area ANT, area SCN
Azimuth and elevation angles come from exact arctangents of the geometry, and (5.30) is only their small-angle form. The 3D views and the echo use the same primitive.

## D-34: Beam pattern display lives in Antenna (2026-11-01)
Status: accepted
Refs: area ANT
The Antenna workspace shows the pattern (the card moved from Scene) as a rotatable lobe surface with azimuth/elevation cuts. The 3D ground heat map and its Illumination toggle were removed.

## D-35: Raw data model (2026-11-25)
Status: accepted
Refs: area RAW
The echo follows handout (5.41) with stop-and-go, flat Earth, a straight track and one squint for all targets, with a carrier phase and a delayed chirp at the exact sample times; receiver noise is optional.
Consequences: stop-and-go costs about 2.5 cm of constant azimuth shift in the default scene.

## D-36: Raw data grids (2026-11-25)
Status: accepted
Refs: area RAW
Pulses are fired at `n/PRF` over the targets' azimuth main-lobe intervals and range samples sit at `m/f_s`, with the gate fitted to the targets (earliest to latest echo, pulse length included); with a manual flight the pulses are those fired between Start and Stop.

## D-37: Flight interval (2026-11-25)
Status: accepted
Refs: area TGT, area RAW
Target placement sets the platform's recording interval along track, with Auto (default) the union of the targets' main lobes; each target keeps the lit pulses of its main lobe inside the flight (partial aperture, coarser azimuth resolution), and a target with none is rejected (422).
Consequences: a target whose zero-Doppler position lies outside the flight focuses outside the image.

## D-38: Raw data limits follow the machine (2026-11-25)
Status: accepted
Refs: area RAW, area BG
At most 16 targets, a gate within the receive window `N_max`, and sample-count caps on the matrix the Raw data block outputs (after presumming), not on the views. The caps are computed from the machine (live cap from RAM, background cap from the store budget) and overridable by `SAR_SIM_LIVE_SAMPLES` and `SAR_SIM_BACKGROUND_SAMPLES`.

## D-39: Raw data display (2026-11-25)
Status: superseded by D-47
Refs: area RAW, area PRC
Raw data became the canvas's source node, shown through Processing display, so `POST /stages/raw_data` and the zoom view were removed.

## D-40: Stage steps (2026-11-25)
Status: accepted
Refs: area API, area APP
Stages declare ordered `Step`s next to the function; `/catalog` serves them and `StepsButton` renders them with KaTeX.

## D-41: Raw data views (2026-11-25)
Status: accepted
Refs: area RAW
`raw_data_grid` gives the sizes and runs the checks, and `raw_data` evaluates any sub-grid (`pulse_rows`, `sample_grid`). The Raw data block builds the full matrix, or streams it in pulse chunks through the azimuth presum.

## D-42: Azimuth presum (2026-11-25)
Status: accepted
Refs: area RAW
The Raw data block has a `presum` factor k (1..16, default 1, never chosen automatically) that simulates the pulses in chunks, low-pass filters them around f_etac and keeps every k-th, so the output rate is PRF/k. Over the cap, the error names the smallest k that fits.
Considered: raising the cap (about 5 GiB for a 62 M-sample RDA on a 7 GB machine) and out-of-core processing in every block; the latter is revisited in D-73.

## D-43: Processing canvas (2026-11-25)
Status: accepted
Refs: area PRC
Processing is a block-diagram canvas (`@xyflow/react` 12.12.0, pinned) that replaces the stepper. The graph is a DAG with fan-out only: one source (Raw data), exactly one data input on every other block, no cycles.

## D-44: Processing blocks and domains (2026-11-25)
Status: accepted
Refs: area PRC
A block is a stage that takes and returns processing data (a complex matrix plus its axes' sampling), and range and azimuth FFT/IFFT are blocks. Each block declares the domain (time or frequency) it accepts and produces per axis; the canvas refuses a wire with the wrong domain and the API rejects it with 422.

## D-45: Algorithm groups (2026-11-25)
Status: accepted
Refs: area PRC
A complete algorithm is a collapsible group node defined by a backend pipeline, expandable in place; inner params can be edited (the group is marked custom, with 'Restore defaults') and 'Ungroup' turns it into ordinary blocks for structural changes. The browser flattens groups before sending the graph.

## D-46: Processing transport and cache (2026-11-25)
Status: accepted
Refs: area PRC, area API
One `POST /processing/run {scenario, nodes}` returns every node's result, while full matrices stay on the server in an LRU keyed by the hash of the node's upstream (scenario, ancestors' blocks and params, own params), bounded by bytes. One graph runs at a time, and the browser sends one request at a time and aborts it on change.

## D-47: Processing display (2026-11-25)
Status: accepted
Refs: area PRC, area APP
Every node shows a viridis dB magnitude (0 to -40 dB from its peak) and a gray phase, with colorbars and metre/MHz/Hz axes; drag-to-zoom re-renders a sample window at full resolution through `POST /processing/image`, fetched only for the node in the details panel. This supersedes the earlier "no zoom" and the old `POST /processing/phase`.

## D-48: Block parameters (2026-11-25)
Status: accepted
Refs: area PRC
Params live on the block and are edited in a panel; window, beta and filter design offer 'Same as Signal' (default), which the browser resolves to concrete values before sending, while geometry always comes from the scenario. Turning the switch off starts from Signal's values.

## D-49: Processing execution (2026-11-25)
Status: accepted
Refs: area PRC
The graph reruns automatically 300 ms after any change, and the last good image is kept while a node runs or fails.

## D-50: Graph persistence (2026-11-25)
Status: accepted
Refs: area PRC, area API
The graph (nodes, wires, params, positions) is part of the scenario and its JSON. The default graph is Raw data -> RDA group -> Point-target analysis, with 'Reset to default'.

## D-51: Zero padding and Doppler axis (2026-11-25)
Status: accepted
Refs: area FOC
Range and azimuth FFTs zero-pad each line to the shortest 11-smooth length of at least 2n so the matched-filter correlation does not wrap, and padding can be turned off to show the circular wrap. The azimuth frequency axis is centred on the bin of the Doppler centroid f_etac so a squinted band is not split by the PRF alias.

## D-52: Processing result (2026-11-25)
Status: accepted
Refs: area PTA, area PRC
The processing result is a Point-target analysis sink block, attachable to any output, that reports static PNGs and numbers per target.

## D-53: Azimuth reference range (2026-11-25)
Status: accepted
Refs: area FOC
The Doppler centroid comes from the geometry, and R_0 is taken per range bin by default, with a block option to use the scene centre only to show the misregistration of one reference. Doppler centroid estimation and autofocus are deferred.

## D-54: Motion compensation is deferred (2026-11-25)
Status: accepted
Refs: area FOC, area RAW
Motion compensation is not done: it needs a trajectory-error model in the raw data first (cross-track and vertical deviations plus a measured track). The tilt of the raw data is the nominal range cell migration, corrected by RCMC, not by motion compensation.

## D-55: RCMC interpolator (2026-11-25)
Status: accepted
Refs: area FOC
RCMC uses an 8-tap sinc with Kaiser beta 2.5, unit gain, tabulated every 1/256 sample and zero outside the gate, with the shift from C&W 6.25 on the absolute Doppler axis and R_0 taken per range bin or at the scene centre.

## D-56: Azimuth matched filter (2026-11-25)
Status: accepted
Refs: area FOC
The filter is `W_a exp(-j pi f^2/K_a(R_0))` with K_a per range bin (or at the scene centre) and a window over `f_etac +/- Delta f_dop/2`; the parabolic phase fits the curvature at `f_etac`. An exact hyperbolic filter is a possible later option.
Consequences: the parabolic residual leaves a +0.13 m azimuth shift in the default scene.

## D-57: Point-target analysis (2D) (2026-11-25)
Status: accepted
Refs: area PTA
A sink on a time/time image measures, per scenario target, the peak near its expected cell, with the Doppler centroid removed before the FFT interpolation, and compares IRW/PSLR/ISLR per axis with the unweighted rho_r and rho_a. Unmeasurable metrics are null and a chip outside the image is a per-target error.

## D-58: Analysis blocks are sinks (2026-11-25)
Status: accepted
Refs: area PRC
Blocks of category `analysis` are sinks: no node may read them (422), and the API returns `analysis` instead of `view` for them.

## D-59: Pipelines (2026-11-25)
Status: accepted
Refs: area PRC, area FOC
A pipeline is a registered linear chain of non-source, non-analysis blocks with declared accepted and produced domains, checked at registration and served by `/catalog`; the browser expands a group into its blocks. RDA and the Time-domain RDA (`rda_time`) are such chains.

## D-60: Canvas editing (2026-11-25)
Status: accepted
Refs: area PRC
Blocks are dragged from a floating palette and wired by hand, and a new wire into a node replaces its input. There are at most 32 blocks (a group counts each block), only the part connected to Raw data runs, and a refused wire shows the API's reason and a fix.

## D-61: Lazy phase (2026-11-25)
Status: accepted
Refs: area PRC, area API
`/processing/run` returns only the magnitude PNG of each node, and the phase of the node on screen is fetched after the run from the cached matrix (now `POST /processing/image`), because phase PNGs were 4.6 of the 5.2 MB of PNGs in a default RDA run.

## D-62: Squint correction (2026-11-25)
Status: accepted
Refs: area FOC
A `squint_correction` block on range-compressed data removes the linear range walk and the Doppler centroid, so targets register at their beam-centre crossing with a skew in range; RCMC and azimuth compression then use the exact corrected models, chained in the "Squinted RDA" group (`rda_squint`).
Considered: the focus-window plan (squinted focusing with hyperbolic models), superseded and left unimplemented.

## D-63: 3D labels as a DOM overlay (2026-11-25)
Status: accepted
Refs: area SCN, area ANT
Scene and beam-pattern labels are plain DOM in an overlay moved every frame from the camera projection (`ProjectedLabels`).
Considered: drei `<Html>`, replaced because its per-label React roots logged "synchronously unmount a root" errors in development.

## D-64: Plot style (2026-11-25)
Status: accepted
Refs: area APP
Plots copy the user's rda.py figure (viridis, -40 dB, colorbars, metre axes, two-line titles), keeping the dark theme and gray phase.

## D-65: Help windows (2026-11-25)
Status: accepted
Refs: area APP
Every "?" opens a centered glass window in a modal `<dialog>` (top layer, so no stacking context covers it) over a dimmed page, closed by a click outside, Escape or the close button.
Considered: the popover under the button, replaced because other cards' buttons showed through it.

## D-66: Parameter help (2026-11-25)
Status: accepted
Refs: area APP, area SIG
Parameter help text is static in the frontend (`web/src/lib/help/signalHelp.ts`), not catalog metadata, because it describes UI fields (units, defaults, badges, which plot shows the effect) while the catalog keeps the math.

## D-67: Agent harnesses (2026-11-25)
Status: accepted
Refs: AGENTS.md
`AGENTS.md` holds the shared rules and `CLAUDE.md` imports it with `@AGENTS.md` and adds Claude Code notes, so every harness reads the same file. Skills stay in `.claude/skills/` with `.agents/skills` as a symlink to it, and the git deny rules are enforced only in Claude Code.

## D-68: Commit workflow (2026-10-26)
Status: accepted
Refs: AGENTS.md
Agents never run `git add`, `git commit` or `git push`; they post the commit commands as a quoted-heredoc block (which keeps backticks, `$` and `!` literal) for the user to edit and run. Each plan or minor change is exactly one commit, code, tests and docs together, and a task too big for one commit becomes several plans.
Considered: staging by the agent, and "a few logical commits for a big task", both replaced.

## D-69: Planning interview (2026-11-25)
Status: accepted
Refs: AGENTS.md
Every plan starts with the `grilling` skill or the same interview from the fallback in `AGENTS.md`, and it is skipped with one line when no decision is open.

## D-70: Docker (2026-11-25)
Status: accepted
Refs: area API
`docker compose up --build` runs production-style images so others can try the app without uv, Node or pnpm: `api` with one uvicorn worker so the LRU cache is shared, and `web` with Next `output: "standalone"`. The browser calls the API directly at a URL baked into the bundle at build time, images are built from a clone (no registry), and `./dev.sh` stays the development loop.

## D-71: Backend performance stays in Python (2026-11-25)
Status: accepted
Refs: area FOC, area BG
The backend stays in Python/NumPy/SciPy because a profile of the default RDA (10.3 s) found only 0.5 s in the FFTs; the rest was full-matrix copies and casts, now removed (7.0 s). Numba kernels behind the same primitive signatures are next for RCMC and the raw echo, and threads over chunks gave RCMC 0.79 s to 0.47 s with 4 threads.
Considered: a Rust rewrite, rejected; a Rust (PyO3) kernel only if Numba falls short.

## D-72: Repository standards (2026-11-25)
Status: accepted
Refs: AGENTS.md, area API
The repository carries an MIT license, `CITATION.cff`, `CONTRIBUTING.md` for people (agents keep `AGENTS.md`), `.editorconfig` and a README with badges and screenshots, and Python is pinned to 3.14. GitHub Actions CI runs API (ruff, pytest) and web (lint, typecheck, build, OpenAPI/types drift) checks on pushes to `master` and pull requests, with no Docker build in CI.

## D-73: Background processing (2026-10-31)
Status: accepted
Refs: area BG, area RAW, area PRC
A Raw data output over the live cap no longer runs live: a "Run in background" button starts one job at a time in a spawned worker process, which stores every node's matrix as `.npy` keyed by its upstream hash under `tmp/data` (NVMe, not the tmpfs `/tmp`) and renders static views, so edits reuse unchanged nodes. Every job runs in chunks (`ProcessingData` carries row/col offsets and each block declares its chunk mode), a corner turn goes tile by tile to scratch space, and every limit is computed from the machine and overridable by `SAR_SIM_*` variables.
Considered: a process pool (not used; four chunks run in threads, one per physical core, with Numba later) and T1's in-RAM path (gone).
Consequences: live mode is unchanged, and an API restart kills the job.

## D-74: Antenna workspace (2026-11-01)
Status: accepted
Refs: area ANT
`beam_pattern: "array"` is a separable planar phased array (real weights, uniform element of width d, same array on transmit and receive, no electronic steering, grating lobes listed not simulated) with uniform, Taylor, Chebyshev, Kaiser, Hamming, Hann and custom tapers. Theta_3dB is measured and every beam-dependent value follows through `L_eq = 0.886 lambda/theta_3dB`, so a taper widens the beam and refines rho_a, while the ideal aperture stays the default `sinc2`; the Antenna tab owns f0, the mode, L_a/W_a and the array, and each mode keeps its own values.

## D-75: Link budget and thermal noise (2026-11-01)
Status: accepted
Refs: area LNK, area RAW
Two radiometries exist: `normalized` (the unitless `A_0`, the API default) and `radar_equation` (target strength as RCS `sigma`, gain `G = D` from the Antenna workspace, `1/R^4` with a homogeneous medium, data in sqrt(W) at the receiver input; the web default for new scenarios). Receiver noise exists only in `radar_equation`: `N = k T_sys B` with `T_sys = T_ant + T_0 (F - 1)`, complex circular white Gaussian band-limited to `B` by an ideal receiver filter, seeded per pulse so live runs, chunks and presum overlaps agree.
Considered: the homogeneous 0.013 dB/km for satellites, rejected because it would give 22 dB of path loss; the ERS, RADARSAT-1 and UAVSAR presets use an effective `alpha` worth about 0.1 dB over the path.
Consequences: a cut aperture (manual flight) and the RCMC interpolation loss are not modelled in the measured-versus-expected image SNR.

## D-76: Simulation lock (2026-11-02)
Status: accepted
Refs: area BG, area APP
While a background job runs, every scenario edit is locked on every page (fields, map, link budget, blocks, params, presets), while viewing, navigation, zoom, help, preset management and Cancel stay allowed. Enforcement is a `useScenarioLocked()` hook in the controls plus a guard in `scenarioStore.commit()` and `setScenario()`, and a job left running by an API restart is reported as `error` so the user can press Run in background to continue.

## D-77: Save figures as PNG (2026-11-09)
Status: accepted
Refs: area APP
Figures are saved as the full figure (axes and colorbar), not the bare API raster, in a light theme at a fixed 1920 x 1200 px with the request JSON in iTXt metadata. The download is client side so files land on the user's machine even with a remote API.

## D-78: Canvas wiring (2026-11-09)
Status: accepted
Refs: area PRC
Each card gets a 16 px grab strip along both sides with a round port, and the whole card is the drop zone while a wire is dragged, because the default 6 px handles were only 3-4 px on screen after fitView. A selected wire can be moved by its end dots and dropping one off every card removes it.
Considered: an "Input from" dropdown and auto-wire on palette drop, left as possible follow-ups.

## D-79: Window placement (2026-11-09)
Status: accepted
Refs: area SIG, area FOC
The smoothing window is a reception setting: the transmitted pulse and echo are never weighted, because a saturated power amplifier sends a constant envelope and shaping the spectrum on transmit would be nonlinear FM, which is not modelled. It stays inside the matched filters of Range and Azimuth compression, not in a standalone block, with Signal keeping one "Matched-filter window" that is the default through 'Same as Signal'; the Kaiser tapers of the RCMC interpolator and presum filter are kernel tapers and stay fixed.
Considered: a standalone window block; azimuth antenna-pattern compensation and multilook stay later options.

## D-80: Time-domain compression (2026-11-09)
Status: accepted
Refs: area FOC
New time-domain blocks `range_correlation` and `azimuth_correlation` sit beside the unchanged frequency path and are compared by fan-out, and the multiplication blocks are retitled "Range matched filter" and "Azimuth matched filter" (ids unchanged, so no scenario migration). The correlation is direct O(N M), and the azimuth replica is `parabolic` (default, reproduces the frequency path) or `hyperbolic` (exact range history, removes the 0.13 m shift), grouped as "Time-domain RDA" (`rda_time`) in the palette only.
Considered: overlap-add, rejected for the direct `np.correlate` (about 1.6 s range and 4 s azimuth on the default matrix).

## D-81: Parameter objects (2026-11-10)
Status: accepted
Refs: area API
Frozen dataclasses (`core/scenario.py`) whose fields carry unit, symbol and bounds (`core/quantity.py`) are validated by Pydantic, read by the stages and the block engine, and turned into catalog Params. Groups follow the workspaces (Platform with PRF, Antenna, Chirp, Hardware, Flight, plus PointTarget), the API JSON nests to the groups, and catalog Param names stay unchanged.

## D-82: Import layers (2026-11-10)
Status: accepted
Refs: area API
Import-linter layers in `api/pyproject.toml` (`uv run lint-imports`, run in CI) keep imports going down from `openapi_export` to `core`, with no cycles between siblings and no `fastapi` below the routers; on the web side ESLint `no-restricted-imports` keeps `src/lib/` below `components/` and `app/`. Shared facts moved down a layer to fix the violations (`MAX_ARRAY_ELEMENTS` into `core/scenario.py`, the store given its eviction budget).

## D-83: Typed stage results (2026-11-10)
Status: accepted
Refs: area API
A stage with several named outputs returns a frozen dataclass defined next to it, never a dict (rule in the `primitive-function` skill, checked by `tests/stages/test_stage_results.py`). `raw_data_grid` returns `RawDataGrid` with one `TargetIllumination` per target (array of structs, since every consumer loops per target), and values the normalized radiometry lacks are None, not NaN.

## D-84: Shared fetch hook (2026-11-10)
Status: accepted
Refs: area APP
`useApiResult(input, fetcher, { keepOnError })` holds the fetch, abort and kept result that 8 hooks copied, keyed by the JSON of the input and handed the latest input through `useEffectEvent`, so no `eslint-disable`. One request is in flight and a superseded one writes nothing; a failure keeps the last good result, except `useNodeImage`, which shows its error.

## D-85: Curved trajectories share one geometry (2026-11-25)
Status: accepted
Refs: R-RAW-54, R-RAW-58, R-FOC-56, R-API-29, docs/theory/curved-trajectories.md eq. (6), docs/changes/archive/2026-11-25-curved-trajectories/
Circular and helical tracks are one platform position per pulse with the beam steered at the scene centre, so a simulated track and, later, a measured one feed the same echo and the same Back-projection. Straight-track blocks are not refused on a curved track: they run on a straight-equivalent platform and carry a warning, so the mismatch is visible to study. A straight request keeps its exact serialisation and cache keys.
Considered: refusing RCMC, the azimuth filters and squint correction on curved tracks; a second back-projection block for the ground grid.

## D-86: Ground back-projection on sub-aperture axes, referred to its mean wavenumber (2026-11-26)
Status: accepted
Refs: R-FOC-57, R-FOC-61, R-FOC-63, R-PTA-55, R-BG-88, docs/theory/curved-trajectories.md eq. (21), (22), docs/changes/archive/2026-11-27-curved-trajectories-b/
Back-projection has one ground grid for every track instead of a separate block. Its pixels lie on the ground-range (away from the platform) and cross-range axes of the sub-aperture centre, so the 2D analysis keeps its axis-aligned cuts and the straight-track ground image matches the zero-Doppler one. The image is referred to its mean wavenumber (eq. (21)) because a sub-aperture leaves a carrier the pixel spacing undersamples, which breaks the FFT interpolation of the chip. Expected IRW and PSLR come from the first-order cut of eq. (22), because on a full circle both cuts are J0 and the 2π/Δk resolutions of eq. (15) and (16) do not compare with a −3 dB width. A work cap of 2^27 pixel-pulses sends long sums to the background. Real circular data (`docs/circular/inputData.mat`) were left to a later plan so the algorithm is validated on known answers first.

## D-87: Scene geometry on a curved track (2026-11-27)
Status: accepted
Refs: R-SCN-54, R-SCN-55, R-SCN-56, R-SCN-57, R-API-31, docs/theory/curved-trajectories.md eq. (2), docs/changes/archive/2026-12-01-curved-trajectories-c/
`scene_geometry` takes the trajectory and returns its track from the trajectory primitives, and computes its straight cards on the straight-equivalent platform. Every number the Scene workspace shows is then computed once, in Python, and matches what the straight blocks assume on that track.
Considered: a TypeScript copy of eq. (1) to (4) (two implementations to keep in step) and a separate `trajectory_geometry` endpoint (a second fetch, and straight cards that keep the user's look angle).

## D-88: Live drone presets (2026-11-27)
Status: accepted
Refs: R-PRE-23, R-PRE-24, R-PRE-25, docs/changes/archive/2026-12-01-curved-trajectories-c/
The helical preset flies one turn, and both drone presets focus one centre target on a 48-pixel patch. This keeps the raw data at 0.75 of 2^24 samples and the ground work at 0.86 of 2^27 pixel-pulses. Three turns need 2.4 times the live cap, and a second target or the default 128-pixel patch exceed the work cap.
