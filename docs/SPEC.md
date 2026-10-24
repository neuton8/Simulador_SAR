# SAR Simulator: specification

Source of truth for project decisions. Read this before adding any feature. Open questions live in `DECISIONS.md`.

## Purpose
A SAR (Synthetic Aperture Radar) simulator app. The user builds the signal, defines the imaging area, and follows the processing chain to the final image. Local-only research tool for now; it may later be sent to the advisor, so keep it deployable (configurable API URL, no hardcoded paths).

## Stack
- Backend: Python, FastAPI, NumPy/SciPy. Tooling: `uv`, `ruff`, `pytest`.
- Frontend: Next.js (App Router), TypeScript strict, pnpm, Tailwind.
- Language: English for UI text, code, identifiers, comments and docs.

## Look and feel
- Dark only, with an ambient gradient background.
- Glass panels (navigation, stepper, parameter panels, cards) use `GlassPanel`, which runs `@avenra/liquid-glass` on an empty background layer (refraction in Chromium via `backdrop-filter: url()`; blur + saturate fallback elsewhere). The library is loaded with a dynamic import inside an effect, so SSR never touches the DOM.
- Plot canvases are opaque dark surfaces, never glass, so image contrast stays accurate. The Scene 3D view is an opaque canvas too (three.js through `@react-three/fiber` and `@react-three/drei`); its label chips are small dark pills.

## Plots and data transport
- 1D stages return JSON profiles: complex data is split into real/imaginary parts, magnitude in dB or phase (radians, None outside the band).
- Custom Canvas + D3 (axes, zoom, overlays).
- The API returns colormapped PNGs plus small JSON profiles (spectra, cuts), not raw arrays. An optional binary endpoint can be added later.

## API and state
- Endpoints: `GET /catalog` (primitives with equation + symbols, stages), `POST /stages/signal_design`, `POST /stages/point_target_analysis`, `POST /stages/phase_error_analysis` (|QPE| > 2π is rejected with 422), `POST /stages/scene_geometry` (beam including the nadir or rising above the horizon, or a pulse that leaves no receive window, is rejected with 422). Bodies are SI; a pulse longer than 16384 samples is rejected (422). Domain `ValueError`s also return 422 with `{"detail": str}`.
- CORS origins come from `SAR_SIM_CORS_ORIGINS` (comma-separated, default `http://localhost:3000`); the web app reads `NEXT_PUBLIC_API_URL`.
- Run: `./dev.sh` starts both (API :8000 with reload, web :3000; `API_PORT`/`WEB_PORT` override; Ctrl+C stops both). Separately: `cd api && uv run uvicorn sar_sim.main:app --port 8000`; `cd web && pnpm dev` (Node 24 via nvm, pnpm via corepack).
- `uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json` then `pnpm gen:api` regenerates the frontend types.
- Stateless API. The browser holds the parameter set; each call carries params.
- The browser holds one scenario (`web/src/lib/scenario/scenarioStore.ts`), persisted in `localStorage` under `sar-sim:scenario:v2` (bump the suffix whenever `Scenario` changes shape). Workspaces read it with `useScenario()`; invalid or missing stored values fall back to the defaults.
- The API caches intermediates keyed by a hash of the params.
- Scenarios are saved/loaded as JSON files (`api/scenarios/`).
- Frontend API types are generated from the FastAPI OpenAPI schema (openapi-typescript), not hand-written.
- Units are SI (Hz, s, m, m/s). No presets for now.

## Navigation
Three workspaces:
1. Signal: waveform/chirp design.
2. Scene: imaging area, geometry, targets.
3. Processing: the stepper chain that produces the final image.

Workspaces form a chain: each one designs its part of the one browser scenario, and later workspaces use it read-only with a link back to edit it.

## Milestone 1
Signal + Scene + raw echo generation, plus the registry, catalog and "?" equation system. The Signal workspace also covers range compression of the designed chirp and the 1D point-target analysis. The Processing workspace is scaffolded but empty because the 2D processing algorithm is undecided.

## Fidelity
Point targets, ideal chirp, stop-and-go model. Architecture must allow later extension to distributed scenes, noise and motion errors.

## Atomic design (backend)
Three tiers (primitive groups: `signal | geometry | echo | processing | quality`):
- Primitives: one pure function, one equation (e.g. `chirp`, `fft`, `matched_filter`, `phase_ramp`). Each is individually unit-tested.
- Stages: declarative compositions of primitives (e.g. `range_compression`).
- Pipelines: ordered stages; a pipeline is an "algorithm".

The stepper UI is generated from the selected pipeline and can drill from a stage down into its primitives. Equation control is the point of the atomicity: every function's math and output must be inspectable.

## Equations
- Each primitive declares its LaTeX equation plus a symbol legend (and param names) in metadata, next to the Python function.
- The API serves a catalog of this metadata.
- The frontend renders it with KaTeX behind a small "?" button so the user can check that the math makes sense. Code and equation cannot drift apart because they live together.

## Signal workspace
Inputs (SI): pulse duration `T` (s), signed chirp rate `K` (Hz/s), sampling rate `f_s` (Hz), smoothing window (rectangular, Kaiser with roll-off beta, Hamming, Hann, Taylor), matched-filter design (`replica` or `analytic`), target delay, chip size, upsampling factor and the matched-filter chirp-rate error `ΔK/K` (%).

Derived values: bandwidth `B = |K|T`, time-bandwidth product `TBP = |K|T^2`, oversampling ratio `alpha_os = f_s/(|K|T)`, pulse samples `N_p`, FFT length `N_FFT`, rectangular 3 dB resolution `0.886/(|K|T)`.

Outputs: the `signal_design` stage (chirp, phase, instantaneous frequency, window, DFT spectrum vs principle-of-stationary-phase spectrum) and the `point_target_analysis` stage (matched filter, compressed pulse, interpolated chip, IRW, IRW broadening gamma_w, PSLR, ISLR, peak position for geometric calibration, peak magnitude for radiometric calibration, peak phase). the `phase_error_analysis` stage (`QPE = πΔK(T/2)^2`, chip with QPE versus the ideal chip, IRW broadening % relative to QPE = 0, PSLR, ISLR, and their sweep over |QPE| ∈ [0, max(0.8π, |QPE|)] in 41 points signed like the QPE; Cumming & Wong Fig. 3.14). 2D metrics exist as primitives only.

UI hints: the stationary-phase spectrum is accurate for TBP > 100; alpha_os between 1.1 and 1.4 is typical and below 1 aliases.

## Scene workspace
Model: flat Earth, straight track, side-looking airborne SAR, rectilinear model with V_s = V_g = V_r (handout chapter 5). One reference target at the beam centre; the editable target list comes with the raw-echo plan. The transmitted pulse is inherited read-only from Signal (T, K, f_s) with an "Edit in Signal" link and the unweighted chirp plot; the smoothing window and matched filter apply on reception, in Processing. The range-resolution broadening `gamma_w` is the `irw_broadening` of Signal's point-target analysis.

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

3D view: schematic figure like Cumming & Wong Fig. 4.1 (sensor path, radar track, P1/P2, nadir, R, R_0, squint and look arcs, plane of zero Doppler, G, X, beam fan, footprint, near/far, swath, synthetic aperture, target). It trades fidelity for readability: the azimuth axis is stretched (auto factor `round(ground swath / azimuth footprint)`, 1-50, with a slider, "Auto" and "True scale"), a nonzero squint is drawn with at least 6 deg, and points, arcs and lines are oversized. A "Not to scale" badge shows the factor. The scene carries only short symbol tags (P1, P2, H, R(eta_c), R_0, theta_l, theta_rc, G, X, Near, Far, L_s); a legend beside it lists every element with its true value and "?" button (symbolic equation and symbol legend, no substituted values), including range samples (needed versus in the window, fits/exceeds) and resolutions. Hovering a legend row or an element highlights it and dims the rest. Camera presets: 3/4 view, cross-track, footprint, fit; the camera reframes on load and when the scene size changes more than 3x. Cards below the figure list the range sampling, range resolution and azimuth values.

## Numerical conventions
- `rect(u) = 1` for `-1/2 <= u < 1/2`, else 0. Every window and the chirp use the mask `(x >= -L/2) & (x < L/2)`.
- Centered axes: `t_n = (n - N//2)/f_s`, `f_k = (k - N//2) f_s/N`; spectra are stored in fftshift order.
- Fourier transforms use continuous scaling: `G = (1/f_s) fftshift(fft(ifftshift(g)))`, and the inverse multiplies by `f_s`. Replica-filter compression then equals the continuous convolution (peak = T for a rectangular window).
- `replica` matched filter: `H = conj(FT{w s})`, centered replica, target registers at its delay, peak phase 0.
- `analytic` matched filter: `H = W(f, |K|T) exp(j pi f^2/K)`; peak phase is `+pi/4 sgn(K)` because the stationary-phase constant is not in `H`.
- Phase error: `H_e = H exp{-j QPE (2f/B)^2}`, a first-order model of a filter with chirp rate K+ΔK; metrics not measurable inside the chip are null.
- Point-target analysis: 32-sample chip around the coarse peak, FFT zero-padding interpolation by 16. PSLR main lobe is bounded by the first nulls. ISLR main lobe is `|t - t_p| <= 2.8 IRW / 2`; the 2D main lobe is the rectangle with the same rule per axis.

## Testing
- `pytest` validates code behavior (tests mirror `primitives/` and `stages/`).
- The user validates the app visually.
- Use the `primitive-function` skill to write primitives and their tests; the `docstring-test-generator` agent audits docstrings and fills missing tests.

## Working agreement
- Planning is done by Opus or a higher model; implementation by Sonnet or Haiku at effort <= high. Plans must therefore be executable without judgment calls: small atomic tasks, exact file paths, function signatures, LaTeX equation text, acceptance criteria (tests to pass, commands to run), no open design questions. See `PLANNING_TEMPLATE.md`.
- Always plan before acting, even for small changes.
- Git is used. The user commits; Claude never runs `git commit` or `git push` (both denied in `.claude/settings.json`). Claude stages nothing while working. When a whole task (one approved plan or request) is done, Claude stages the files it created or edited (`git add <paths>`, never `git add -A` or `git add .`) and posts in chat the staged file list plus a Conventional Commits message in a fenced block, for the user to review and commit manually. Commit granularity is one commit per task by default, or a few logical commits for a big task, never one per edit; the plan's `## Commit` section fixes the boundaries. When a task has several commits, Claude stages only the first group and lists the remaining groups as `git add` + message pairs. Never add Claude as co-author: no `Co-Authored-By` or `Claude-Session` trailers in commits, no "Generated with Claude Code" line in PRs. Use the `conventional-commits` skill.

## Directory tree
```
Simulador_SAR/
├── CLAUDE.md
├── dev.sh                     # starts API + web together
├── docs/                      # SPEC.md, DECISIONS.md, PLANNING_TEMPLATE.md
├── api/                       # Python / FastAPI (uv project)
│   ├── pyproject.toml
│   ├── src/sar_sim/
│   │   ├── main.py
│   │   ├── core/              # registry, metadata decorators, param schemas, hash cache
│   │   ├── primitives/        # signal/ geometry/ (acquisition, beam, swath, azimuth) echo/ processing/ quality/
│   │   ├── stages/
│   │   ├── pipelines/
│   │   ├── render/            # array -> JSON profiles (dB, wrapped/unwrapped phase); later PNG
│   │   ├── routers/           # catalog, stages (scenarios later)
│   │   └── schemas/           # Pydantic models
│   ├── scenarios/
│   └── tests/                 # mirrors primitives/ and stages/
└── web/                       # Next.js (pnpm)
    └── src/
        ├── app/               # signal/ scene/ processing/
        ├── components/        # glass/ params/ plots/ equation/ signal/ scene/ stepper/
        ├── lib/               # api/ (generated types + client), scenario/
        └── styles/            # Tailwind tokens, ambient background
```
