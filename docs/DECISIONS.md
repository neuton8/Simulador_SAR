# Open decisions

| Topic | Status | Notes |
|---|---|---|
| Processing algorithm (Range-Doppler, Chirp Scaling, Omega-K, Back-projection) | Undecided | Range compression primitives exist; the 2D algorithm is undecided. Pipelines are pluggable, so nothing blocks Milestone 1. |
| Presets / default parameters | Defaults only | No preset list. Signal and Scene default to the airborne X-band column of the handout's Table 2 (squint 1 deg). |
| Deployment | Deferred | Local-only now; may become an app sent to the advisor. Would add hosting, CORS, persistence decisions. |
| Fidelity beyond point targets | Deferred | Distributed scenes, noise, motion errors, antenna pattern. |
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
| Scene targets | Decided | One reference target at the beam centre; the editable list of point targets comes with the raw-echo plan. |
| Range resolution in Scene | Decided | Uses the `gamma_w` measured by Signal's point-target analysis, so Scene inherits the window as well as T, K and f_s. |
| Scenario storage | Decided | One scenario (`signal` + `scene`) in `localStorage` under `sar-sim:scenario:v2`; bump the suffix when its shape changes. |
| Handout notes | Recorded | Table 2 gives `T_a` in microseconds but the values are seconds. (5.38) `T_a` and (5.51) `L_s` differ by `1/cos theta_rc` for nonzero squint; both are implemented as printed. |
