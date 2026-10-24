# Open decisions

| Topic | Status | Notes |
|---|---|---|
| Processing algorithm (Range-Doppler, Chirp Scaling, Omega-K, Back-projection) | Undecided | Range compression primitives exist; the 2D algorithm is undecided. Pipelines are pluggable, so nothing blocks Milestone 1. |
| Presets / default parameters | Defaults only | No preset list. Signal and Scene default to the airborne X-band column of the handout's Table 2 (squint 1 deg). |
| Deployment | Deferred | Local-only now; may become an app sent to the advisor. Would add hosting, CORS, persistence decisions. |
| Fidelity beyond point targets | Deferred | Distributed scenes, noise, motion errors. The antenna pattern is covered (sinc2 main lobe in azimuth and elevation); sidelobes and other patterns are deferred. |
| Frontend tests (Vitest/Playwright) | Not planned | pytest only; user validates visually. |
| Matched filter design | Decided | Both `replica` (default) and `analytic`, selected by `filter_design`. |
| Smoothing windows | Decided | Rectangular, Kaiser (default, beta = 2.5), Hamming, Hann, Taylor. |
| ISLR main lobe | Decided | `alpha = 2.8` times the IRW; a rectangle in 2D. |
| Point-target interpolation | Decided | 32-sample chip, FFT zero padding by 16. |
| Chirp parameterisation | Decided | Pulse duration `T`, signed chirp rate `K`, sampling rate `f_s`; bandwidth is derived. |
| 2D quality metrics | Decided | Primitives only until a 2D image exists. |
| Glass library | Decided | `@avenra/liquid-glass` 1.2.0. `liquid-glass-react` reads `navigator` during render (breaks SSR) and positions itself with `top/left 50%` + `translate(-50%,-50%)`, so it cannot be an in-flow panel. |
| Pulse size limit | Decided | 16384 samples per request (`pulse_duration * sampling_rate`). |
| Web toolchain | Decided | Node 24 (nvm), pnpm via corepack, TypeScript 5.9.3 pinned because `openapi-typescript` 7.13.0 needs TypeScript 5. |
| Web typecheck | Decided | `pnpm typecheck` runs `next typegen` first because Next 16 generates the global `LayoutProps` type; bare `tsc` fails on a clean checkout. |
| Signal workspace UI | Decided for the frontend plan | Sidebar + plot grid layout; live recompute debounced 300 ms, last good plots kept on invalid input; inputs in engineering units (us, MHz, MHz/us) converted to SI client-side. |
| Quadratic phase error model | Decided | Pure quadratic error on the matched filter, QPE = πΔK(T/2)^2; input ΔK/K in %; sweep of 41 points to max(0.8π, abs(QPE)) with the sign of QPE; abs(QPE) <= 2π; unmeasurable metrics are null. |
| Dev launcher | Decided | `./dev.sh` loads Node from nvm (`web/.nvmrc`), runs uvicorn `--reload --reload-dir src` and `next dev`, prefixes logs `[api]`/`[web]`, stops both on Ctrl+C or when either exits. |
| Workspace data flow | Decided | One browser scenario in a `useSyncExternalStore` store persisted to `localStorage` (the `set-state-in-effect` lint rule rules out load-in-effect). Signal edits it; later workspaces read it. Scene inherits only T, K and f_s from Signal. |
| Scene geometry model | Decided | Flat Earth, straight track, airborne, rectilinear model with V_s = V_g = V_r (handout 5.8); curved-Earth equations 5.1-5.9 are not used. |
| Scene 3D view | Decided | Schematic by default (the true-scale figure was unreadable): azimuth stretched (auto, 1-50, true scale on demand), small squints drawn at 6 deg, oversized marks, "Not to scale" badge. Values and "?" live in a side legend with hover highlight; the scene shows symbol tags only. three.js via `@react-three/fiber` 9.8.1 and `@react-three/drei` 10.7.9 (`three` 0.186.1), loaded with `next/dynamic` (`ssr: false`). Exception to "Canvas + D3", which is for plots. |
| Scene pointing and beam | Decided | Look angle `theta_l` (off-nadir) points the beam; the elevation beamwidth is `0.886 lambda/W_a`, by analogy with (5.26) because the handout has no elevation formula. |
| Scene targets | Decided | Up to 16 point targets as offsets `(Delta x, Delta y)` from the scene centre `(0, G)` with a real amplitude. Placed on a true-scale top-view map (drag, double-click to add, Delete to remove, synced table); the cross-track bound is the footprint near/far 3 dB edges of the current Scene (a target outside is rejected); along-track is unbounded. The elevation weight is applied inside the footprint. |
| Range resolution in Scene | Decided | Uses the `gamma_w` measured by Signal's point-target analysis, so Scene inherits the window as well as T, K and f_s. |
| Scenario storage | Decided | One scenario (`signal` + `scene` + `targets`) in `localStorage` under `sar-sim:scenario:v3`; `v2` is read once when `v3` is missing; bump the suffix when its shape changes. |
| Handout notes | Recorded | Table 2 gives `T_a` in microseconds but the values are seconds. (5.38) `T_a` and (5.51) `L_s` differ by `1/cos theta_rc` for nonzero squint; both are implemented as printed. |
| Beam pattern | Decided | Selected by name (`beam_pattern`, `sinc2` now). One-way `sinc(0.886 theta/theta_bw)` in its main lobe, zero from the first null `theta_bw/0.886`, in azimuth (5.26) and in elevation by analogy; two-way weight `w = p_az^2 p_el^2` (5.27). Adding a pattern is a primitive pair plus one branch and one schema value. |
| Beam angles | Decided | `theta_az = arctan((x - V_r eta')/sqrt(H^2 + y^2)) - theta_rc`, `theta_el = arctan(y/H) - theta_l`; (5.30) is its small-angle form. The 3D views and the echo use the same primitive. |
| Beam pattern display | Decided | Scene shows the pattern as a ground heat map in the 3D view (from P1, 0 to -40 dB, toggle) and as a rotatable lobe surface with azimuth/elevation cuts (dB or linear); grids are 101 x 101 JSON. |
| Raw data model | Decided | Handout (5.41) with stop-and-go, flat Earth, straight track, one squint for all targets, `eta = eta' - eta_ca` per target, carrier phase `exp(-j 4 pi f_0 R/c)`, delayed chirp at the exact sample times, no noise. Stop-and-go error for the defaults: about 2.5 cm constant azimuth shift. |
| Raw data grids | Decided | Pulses at `n/PRF` over the targets' azimuth main-lobe intervals; range samples at `m/f_s`, gate fitted to the targets (earliest to latest echo, including the pulse length). |
| Raw data limits | Decided | At most 16 targets and a gate within the receive window `N_max`; a target outside the footprint or not illuminated is rejected (422). The 2^24-sample cap applies only to a full matrix requested in one piece, not to the views. |
| Raw data display | Decided | Processing step 0, read-only: four grayscale PNG views (all subsampled when decimated) of at most 1024 pixels per axis, computed on the displayed grid so any matrix size is shown, drag-to-zoom re-render of a sample window at full resolution, targets table, step-by-step "?" from catalog `steps`. |
| Stage steps | Decided | Stages can declare ordered `Step`s next to the function; `/catalog` serves them and `StepsButton` renders them with KaTeX. |
| Raw data views | Decided | Never build the full matrix for display: `raw_data_grid` gives the sizes and runs the checks, `raw_data` evaluates only the displayed pulses and range samples (at most 1024 x 1024). Overview magnitude is subsampled (not block max); interference fringes may alias when decimated. |
