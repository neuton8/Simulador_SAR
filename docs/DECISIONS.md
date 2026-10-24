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
| Signal workspace UI | Decided for the frontend plan | Sidebar + plot grid layout; live recompute debounced 300 ms, last good plots kept on invalid input; inputs in engineering units (us, MHz, MHz/us) converted to SI client-side. |
