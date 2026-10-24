# Open decisions

| Topic | Status | Notes |
|---|---|---|
| Processing algorithm (Range-Doppler, Chirp Scaling, Omega-K, Back-projection) | Undecided | Range compression primitives exist; the 2D algorithm is undecided. Pipelines are pluggable, so nothing blocks Milestone 1. |
| Presets / default parameters | None for now | Course notebooks (`../Atividade1_rotacao`, `../Atividade2`, `../Atividade3`) could seed them later. |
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
