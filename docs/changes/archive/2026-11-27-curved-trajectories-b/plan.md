---
status: done
slug: curved-trajectories-b
created: 2026-11-26
lane: feature
mode: sdd
extras: []
areas: [FOC, PTA, BG, API, PRC, MDL]
constitution: v1.0
---

# Plan: Circular and helical trajectories, plan B (ground back-projection and its analysis)

## Context

Plan A (archived in `docs/changes/archive/2026-11-25-curved-trajectories/`) simulates the echo of circular and helical tracks, but nothing focuses it correctly: Back-projection only has the straight-track zero-Doppler grid (it runs on a curved track with an amber warning), and Point-target analysis refuses curved tracks. So the J0 response of a full circle, the resolutions of a sub-aperture and the layover of a raised target cannot be seen or measured. This plan B adds `grid = ground` to the Back-projection block on every track (eq. (11), (12), (18), (21) of `docs/theory/curved-trajectories.md`, Approved 2026-11-26): pixels on rotated ground-range / cross-range axes at a focus height, a sub-aperture of track angles, the image referred to its mean wavenumber, a new `ground` axis domain that only Point-target analysis (2D) reads, and a work cap that sends long sums to the background. Point-target analysis measures ground images with the expected cuts of eq. (22). Synthetic data only; real circular data (`docs/circular/inputData.mat`) is a later plan D, and plan C (Scene UI, presets) follows.

## Review

### Assumptions

- A1: State of the art not surveyed (Web research unchecked): the assumption left untested is that plain ground-plane back-projection referred to a mean wavenumber is how practitioners prepare CSAR images for point-target measurement; the colleague's code in `docs/circular/` (grid, no weighting) and [Du], [Feng] agree with it. Tasks: none.
- A2 [high]: The static domain check learns two per-block facts: `BlockMeta.accepts_ground` (only Point-target analysis (2D) sets it) and `BlockMeta.produces_when = ("grid", "ground", Domains("ground", "ground"))` on Back-projection; the catalog's `BlockOut` carries both, and `web/src/lib/processing/domains.ts` mirrors them, because the canvas computes domains client-side from the catalog. Tasks: T3, T4, T9, T10. Instead: let the graph check run at evaluation time only (the canvas would not flag a block after a ground image until the run).
- A3 [high]: `BlockMeta.straight_track` stays a bool and gains `straight_track_unless: tuple[str, object] | None` (Back-projection: `("grid", "ground")`); `track_warning(meta, curved, params)` gains the node params, and its two callers (`routers/processing.py`, `background/worker.py`) pass them. Tasks: T3, T4. Instead: a callable on the block.
- A4 [high]: New public fields: `AxisOut.domain` gains `"ground"`; `NodeView.ground_grid: GroundGridOut | None`; `TargetQualityOut` gains `expected_irw_azimuth`, `expected_irw_range`, `expected_pslr_azimuth`, `expected_pslr_range` (null on time images; on ground images "azimuth" = cross-range v, "range" = ground range u); `PointTargetAnalysisOut.grid: Literal["time", "ground"]` (default "time"). The web types are regenerated. Tasks: T3, T4, T7, T9, T10. Instead: a separate ground-analysis schema.
- A5: New primitive modules `api/src/sar_sim/primitives/processing/ground_backprojection.py` (eq. (12), (18), (21) and the pixel grid) and `api/src/sar_sim/primitives/quality/ground_response.py` (eq. (15), (16), (22)), both in the primitives layer (no new import-linter layer). Tasks: T1, T2. Instead: add them to `trajectory.py`.
- A6: The 422 checks of R-FOC-66 that need the scenario (sub-aperture inside the arc, focus height below the track) run in `routers/processing.py` through a stage function `check_ground_parameters(...)` that raises `ValueError`, as the target placement checks do; the field bounds live in the Pydantic schema. Tasks: T5, T6, T8. Instead: check inside the block (it would end the node in `error`, not 422).
- A7: `docs/circular/inputData.mat` (274 MB, real data) gets a line in `.gitignore`; the colleague's `.py` files stay untracked and outside the commit. Tasks: T12. Instead: move the file out of the repo.

### Files touched

- `api/src/sar_sim/primitives/processing/`: new `ground_backprojection.py`; `backprojection.py` (gain legend) (A5)
- `api/src/sar_sim/primitives/quality/`: new `ground_response.py` (A5)
- `api/src/sar_sim/core/`: `blocks.py` (ground domain, `GroundGrid`, accepts_ground, produces_when, straight_track_unless), `graph.py`, `pipelines.py`, `catalog.py` (module list) (A2, A3)
- `api/src/sar_sim/stages/`: `backprojection.py` (ground grid), `point_target_analysis_2d.py` (ground analysis)
- `api/src/sar_sim/schemas/`: `processing.py` (node fields, serializer, axis/view/analysis outputs), `catalog.py` (A2, A4)
- `api/src/sar_sim/render/views.py`, `api/src/sar_sim/background/store.py`, `api/src/sar_sim/background/worker.py`, `api/src/sar_sim/routers/processing.py`, `api/src/sar_sim/routers/catalog.py` (A2, A3, A6)
- `api/src/sar_sim/model/`: `lanes.py`, `nodes.py`, `chapters.py`; `docs/MODEL.md` (generated)
- `api/tests/`: new `primitives/processing/test_ground_backprojection.py`, `primitives/quality/test_ground_response.py`, `core/test_ground_domain.py`, `schemas/test_backprojection_compat.py`, `stages/test_backprojection_ground.py`, `routers/test_processing_ground.py`; additions to `background/test_store.py`, `model/test_graph.py`; count updates in `core/test_catalog.py`, `core/test_evaluate.py`, `model/test_coverage.py`, `model/test_docs.py`, `routers/test_catalog.py`, and the metadata pins of `stages/test_backprojection.py`
- `web/src/lib/api/`: `openapi.json`, `schema.d.ts` (regenerated); `web/src/lib/processing/`: `blocks.ts`, `domains.ts` (+ tests); `web/src/components/processing/`: `axes.ts` (+ new `axes.test.ts`), `figures.ts`, `NodeDetails.tsx`, `AnalysisView.tsx`, `BlockParamsForm.tsx` (A2, A4)
- `docs/spec/` (focusing, point-target-analysis, background, api, processing-canvas, model), `docs/DECISIONS.md` (D-86), `.gitignore` (A7)

### Risks

- Run time: a full-circle ground patch sums 50 266 pulses per pixel (about 70 s for 128 × 128 pixels in NumPy). Mitigation: the work cap sends it to the background (R-BG-88); the stage tests use patch 64 or a 10° sub-aperture and mark slow tests `@pytest.mark.slow`.
- Phase sign and frame errors (ĝ toward the platform, u = −ĝ, k̄ sign) would focus nothing or mirror the image, and no straight-track test would catch a mirrored cross-range. Mitigation: S1 (straight equivalence), S3.7 (baseband chip), S3.8 (off-centre target at Δx = 15 m) and S4.1 (layover sign) pin each of them.
- Riskiest task: T6 Back-projection on the ground grid, because it adds a second geometry (per-pulse positions, rotated pixels, sub-aperture, exposure on the straight track, k̄ reference, tiling under the memory bound) to a 517-line block whose zero-Doppler numbers must not move.

## User stories

Scenes (`api/tests/scenes.py`): CD = circular drone (9.6 GHz, λ = 0.0312284 m, r_c = 300 m, H = 200 m, V_r = 15 m/s, PRF 400 Hz, B = 100 MHz; ψ = 33.6901°, cos ψ = 0.832050, k_c = 334.819 rad/m, 50 266 pulses per turn, ρ_fp = 44.8918 m); HD = the same helix, 3 turns, pitch 20 m; BROADSIDE = straight X-band aircraft, H = 10 km, look angle 70.5° (cos ψ = sin 70.5° = 0.942641), squint 0, B = 100 MHz. "BP" = the `backprojection` block; "PTA" = `point_target_analysis_2d`; "rect" = `window = rectangular` on BP (and a rectangular range window upstream). Ground image axes: columns u = −ĝ·(q − q₀) (ground range, positive away from the platform), rows v = ĉ·(q − q₀) (cross-range), ĝ, ĉ of eq. (18) at φ_c; on the straight track φ_c = −π/2, so u = y − G and v = x.

### S1: A straight-track ground image matches the zero-Doppler image

Given BROADSIDE with the centre target and rect windows, when BP runs with `grid = zero_doppler` and with `grid = ground` and PTA measures both, then the ground image measures the same target: the same cross-range IRW and PSLR as the azimuth cut, and a ground-range IRW equal to the slant-range IRW over cos ψ.
Validation: automated `api/tests/stages/test_backprojection_ground.py::test_straight_ground_matches_zero_doppler`
Refs: R-FOC-57, R-FOC-58, R-FOC-60, R-FOC-61, R-FOC-62, R-PTA-53, R-PTA-54, R-PTA-56

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 | ground IRW_g · cos ψ vs zero-Doppler range IRW | equal | property: R = R₀ + Δg cos ψ to first order | rtol 2e-2 |
| S1.2 | ground cross-range IRW vs zero-Doppler azimuth IRW | equal | property: v = x | rtol 2e-2 |
| S1.3 | PSLR of both cuts, ground vs zero-Doppler | equal | property | atol 0.3 dB |
| S1.4 | ground position errors (u, v) | 0, 0 | analytic: target at q₀ | atol 0.1 IRW of the cut |
| S1.5 | ground image axes | domain `ground`, `ground_grid.angle` = −π/2, origin (0, G) with G = 28 239.13 m | analytic: eq. (18), G = H tan 70.5° | rtol 1e-9 |
| S1.6 | auto pixel spacing | 0.125 m (¼ min(1.5902 m, ρ_a = 0.5 m)) | analytic: theory Choice 3, ρ_gr = c/(2B cos ψ) | rtol 1e-9 |

### S2: A full circle gives the J0 response

Given CD with the centre target, when BP runs with `grid = ground`, rect, `region = targets`, `patch_size` 128, defaults for the sub-aperture, and PTA measures it, then both cuts show the J0 main lobe and sidelobe, and PTA reports the expected values of eq. (22).
Validation: automated `api/tests/stages/test_backprojection_ground.py::test_full_circle_j0` (slow)
Refs: R-FOC-57, R-FOC-59, R-FOC-63, R-FOC-64, R-PTA-53, R-PTA-55

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 | default sub-aperture | φ_c = π, Δφ_s = 2π | analytic: middle and whole arc | rtol 1e-12 |
| S2.2 | auto pixel spacing | 2.34574 mm (¼ λ/(4 cos ψ)) | analytic: eq. (16) at 2π, Choice 3 | rtol 1e-5 |
| S2.3 | measured IRW, both cuts | 6.7282 mm | analytic: eq. (22) = J0 of eq. (13) | rtol 5e-2 |
| S2.4 | measured PSLR, both cuts | −7.90 dB | analytic: eq. (13) | atol 0.5 dB |
| S2.5 | PTA expected IRW, PSLR, both cuts | 6.7282 mm, −7.900 dB | analytic: eq. (22) (Wolfram 2·1.126364/k_c) | rtol 1e-3, atol 0.05 dB |
| S2.6 | `ground_grid.mean_wavenumber` | (0, 0) | analytic: eq. (21) on a full circle | atol 1e-2 rad/m |
| S2.7 | position errors | 0, 0 | analytic | atol 0.1 IRW |

### S3: A 10° sub-aperture gives an elongated, baseband response

Given CD with the centre target, when BP runs with `grid = ground`, rect, `subaperture_center` = π/2, `subaperture_span` = 10° (0.174533 rad), and PTA measures it, then the cross-range cut is sinc-like, the ground-range cut follows eq. (22), and the chip is at baseband.
Validation: automated `api/tests/stages/test_backprojection_ground.py::test_ten_degree_subaperture`
Refs: R-FOC-59, R-FOC-60, R-FOC-63, R-FOC-64, R-PTA-53, R-PTA-55

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 | pulses summed per pixel | ⌊10/360 · 50 266⌋ or ⌈…⌉ (1 396 or 1 397) | analytic: eq. (12) | exact |
| S3.2 | auto pixel spacing | 26.9144 mm (¼ ρ_cr(10°) = ¼ · 0.1076574 m) | analytic: eq. (16) | rtol 1e-5 |
| S3.3 | `ground_grid.mean_wavenumber` magnitude, direction | 334.394 rad/m along ĝ(π/2) = (0, 1) | analytic: eq. (21), k_c sin a / a | rtol 1e-4 |
| S3.4 | cross-range IRW, PSLR | 95.32 mm, −13.24 dB | analytic: eq. (22) (numerical check in the theory doc) | rtol 5e-2, atol 0.5 dB |
| S3.5 | ground-range IRW, PSLR | 1.5065 m, −17.47 dB | analytic: eq. (22) | rtol 5e-2, atol 1.0 dB |
| S3.6 | PTA expected values, both cuts | 95.32 mm / −13.24 dB; 1.5065 m / −17.47 dB | analytic: eq. (22) | rtol 2e-3, atol 0.05 dB |
| S3.7 | spectral centroid of the PTA chip (|FFT|² weighted), both axes | 0 | property: eq. (21) removes the carrier | within 2 bins |
| S3.8 | a target at Δx = 15 m, same run | focused: position errors within 0.1 IRW of each cut | property: placement disc, exact ranges | — |
| S3.9 | `warning` of the BP node | null | user: agreed (no straight-track warning on the ground grid) | exact |

### S4: A raised target lays over toward the platform

Given CD with a target at the centre raised to z = 1 m, when BP runs with `grid = ground`, rect, the 10° sub-aperture of S3, then it focuses δ = z tan ψ toward the platform; with `focus_height` = 1 m it focuses at its position.
Validation: automated `api/tests/stages/test_backprojection_ground.py::test_layover_toward_platform`
Refs: R-FOC-65, R-PTA-54

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 | z = 1 m, `focus_height` 0: ground-range position error (u) | −0.66667 m | analytic: eq. (17), 1 · 200/300, toward the platform is −u | atol 0.15 m (0.1 IRW_g) |
| S4.2 | same, cross-range position error | 0 | analytic | atol 0.01 m |
| S4.3 | z = 1 m, `focus_height` 1 m: both errors | 0, 0 | analytic: eq. (17), z = z_f | atol 0.1 IRW |
| S4.4 | `focus_height` ≥ h − 10 m (190 m on CD) | 422 | analytic: theory edge case | — |

### S5: Helix defaults and sub-aperture selection

Given HD, when the BP node is validated and run with `grid = ground`, then the default sub-aperture covers the three turns and a window over the middle turn keeps one turn of pulses.
Validation: automated `api/tests/stages/test_backprojection_ground.py::test_helix_subaperture`, `api/tests/routers/test_processing_ground.py::test_subaperture_validation`
Refs: R-FOC-45, R-FOC-59, R-FOC-66

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 | HD defaults | φ_c = 3π, Δφ_s = 6π | analytic | rtol 1e-12 |
| S5.2 | HD, φ_c = 3π, Δφ_s = 2π: pulses kept | ⌊2π/0.05 · 400⌋ (50 265) or + 1 | analytic: eq. (5), (12) | exact |
| S5.3 | CD, `subaperture_center` = 7 rad (outside [0, 2π]) | 422 | user: agreed bounds | — |
| S5.4 | CD, `subaperture_span` = 7 rad (> 2π) or 0 | 422 | user: agreed bounds | — |
| S5.5 | CD, `pixel_spacing` 5e-5 or 11 m | 422 | user: bounds [1e-4, 10] m | — |
| S5.6 | BROADSIDE, `subaperture_center` set | ignored: same image as unset | user: agreed | exact |

### S6: Full region, work cap and background

Given CD, when graphs with a ground BP are planned or run, then the full region is the placement-disc square, a full circle on a 128-pixel patch goes to the background, a 10° sub-aperture stays live, and a full image over the background cap ends in an error that names the pixel count and a spacing that fits.
Validation: automated `api/tests/routers/test_processing_ground.py::test_background_reasons`, `api/tests/stages/test_backprojection_ground.py::test_full_region_extent`, `::test_full_region_over_cap`
Refs: R-FOC-67, R-FOC-68, R-BG-88

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 | CD, 10° at φ_c = π/2, `region = full`, `pixel_spacing` 1 m: image shape | 90 × 90 (⌈2 · 44.8918 / 1⌉) | analytic: eq. (19) | exact |
| S6.2 | CD full circle, `targets`, patch 128 | `mode` background, `background_reason` `long_backprojection` (16 384 · 50 266 = 8.24e8 > 2^27) | user: work cap 2^27 | — |
| S6.3 | CD 10°, `targets`, patch 128 | `mode` live (16 384 · ≈1 397 = 2.29e7) | user: work cap | — |
| S6.4 | CD, `region = full`, auto spacing (2.34574 mm) | node `error` naming the pixel count and a spacing under which the image fits the background cap | property: (89.78 m / 2.35 mm)² ≈ 1.46e9 pixels | — |
| S6.5 | any `region = full` | `background_reason` `full_backprojection` (unchanged) | property: R-BG-08 | — |

### S7: Only the analysis reads a ground image; the old paths are unchanged

Given CD, when a block other than PTA follows a ground BP, the request is refused with 422 and the domain-mismatch text; a zero-Doppler BP on CD keeps its warning and PTA on it keeps its error; a straight-track BP request without the new fields keeps its params dump.
Validation: automated `api/tests/routers/test_processing_ground.py::test_downstream_domain_error`, `::test_zero_doppler_curved_unchanged`, `api/tests/schemas/test_backprojection_compat.py::test_default_dump_unchanged`
Refs: R-FOC-39, R-FOC-42, R-FOC-43, R-FOC-56, R-FOC-69, R-PTA-52, R-API-30, R-BG-89

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S7.1 | ground BP → Azimuth FFT (or any time-domain block) | 422 with the domain-mismatch text (as every domain mismatch today) | property: `domain_mismatch`, `order_graph` | — |
| S7.2 | CD, BP `grid = zero_doppler` | `done` with the R-FOC-56 warning | property: Plan A | exact text |
| S7.3 | CD, PTA after a zero-Doppler BP | per-target "A curved trajectory needs Back-projection with grid = ground." | property: R-PTA-52 | exact text |
| S7.4 | default BP node JSON (no new fields, or each at its default) | params dump string equal to the dump before this change | property: defaults excluded | exact |
| S7.5 | stored node with `axes.json` written before this change | loads with `ground_grid` null and time axes | property: back-compatible store | — |

### S8: The canvas shows the ground grid

Given the Processing canvas with a CD scenario, when the user sets Back-projection's `grid` to ground and opens its view and the PTA, then the form shows the ground fields, the plot is labelled in ground range and cross-range with the sub-aperture header, and the chip axes are in metres.
Validation: automated `web/src/components/processing/axes.test.ts` (ground axis labels and scales), `web/src/lib/processing/blocks.test.ts` (field visibility); manual: open the canvas, check the form, the plot, the header and the PTA chips.
Refs: R-PRC-84, R-PRC-85, R-PRC-86

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S8.1 | `grid = ground`, curved track | fields `subaperture_center`, `subaperture_span` (deg), `focus_height`, `pixel_spacing` (blank = auto) shown | user: agreed | — |
| S8.2 | `grid = ground`, straight track | `focus_height`, `pixel_spacing` shown; sub-aperture fields hidden | user: agreed | — |
| S8.3 | `grid = zero_doppler` | none of the four shown | user: agreed | — |
| S8.4 | ground view | x "Ground range u (m)", y "Cross-range v (m)", header "φ_c = …°, Δφ_s = …°, z_f = … m" | user: agreed | exact text |
| S8.5 | ground chip | "Ground range u − u₀ (m)", "Cross-range v − v₀ (m)" | user: agreed | exact text |

### S9: The equation model has the grid branch

Given the catalog, when `build_model()` runs, then Back-projection has a `grid` branch with options `zero_doppler` and `ground`, and every new primitive is a node.
Validation: automated `api/tests/model/test_graph.py::test_backprojection_grid_branch`, `api/tests/model/test_coverage.py` (existing), `api/tests/model/test_docs.py`
Refs: R-MDL-90

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S9.1 | branches | contains `backprojection_grid` with options `zero_doppler`, `ground` | user: agreed | exact |
| S9.2 | coverage test | passes, `NOT_YET_PLACED` unchanged | property | — |
| S9.3 | `docs/MODEL.md` | regenerated; `test_docs.py` passes | property | — |

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 1 | Tracks that take `grid = ground` | every track, straight included | the straight track gives a known answer (S1) to validate the ground focusing against | Q1 |
| 2 | Orientation of the ground image | aligned with the sub-aperture: columns u = −ĝ (ground range, away from the platform), rows v = ĉ at φ_c; row 0 drawn at the top | the analysis keeps its axis-aligned cuts; on the straight track it matches the zero-Doppler layout one to one | Q2, corrected after Q12 |
| 3 | Sub-aperture parameters | `subaperture_center` (default middle of the arc) and `subaperture_span` (default the whole arc) on the unwrapped track angle, rad in the API, degrees in the form; ignored on the straight track | correct for any trajectory without typing; a helix turn is never counted twice | Q3 |
| 4 | Weights over the sub-aperture | the block's `window` over the angle window, default unchanged (Kaiser 2.5); the J0 tests and plan C circle presets set rectangular | defaults cannot depend on another parameter | Q4 |
| 5 | Real circular data (`inputData.mat`) | a separate plan D; plan B reads platform positions through one function so measured tracks plug in later | validate on known answers first; real data need their own format, loader and DEM | Q5a |
| 6 | Extent and spacing | `region = targets` patches at each target's true (x, y); `region = full` the 2ρ_fp square (curved) or the input footprint (straight); `pixel_spacing` null = ¼ min(ρ_gr, ρ_cr), bounds [1e-4, 10] m; over the background cap → error with the count and a spacing that fits | the auto spacing makes a full disc impossible, the parameter makes it possible | Q5 |
| 7 | Focus height | `focus_height` z_f, default 0, ±1e4 m, below h − 10 m; the analysis expects the true (x, y) | layover (eq. (17)) becomes measurable | Q6 |
| 8 | Live or background | work cap: pixels × sub-aperture pulses > 2^27 → background, reason `long_backprojection` | a full-circle patch would block the API for a minute | Q7 |
| 9 | How a ground image describes itself | axis domain `ground` (sample n at (first_index + n)/rate m) plus a `ground_grid` record; only Point-target analysis (2D) accepts it | reuses the store, render, zoom and the domain check | Q8 |
| 10 | Carrier of a sub-aperture image | Back-projection refers the image to its mean wavenumber, eq. (21) | the analysis's FFT interpolation needs a baseband chip; the displayed phase is baseband too | Q9, theory Choice 6 |
| 11 | Expected values of the analysis | expected IRW and PSLR per cut from eq. (22) on curved tracks; slant resolution / cos ψ and ρ_a on the straight track | J0 in both cuts on a full circle; one definition for expected and measured | Q10, theory Choice 7 |
| 12 | Cache keys | the new node fields are dropped from the params dump at their defaults | no stored node or cached view is orphaned | Q11 |
| 13 | Small points | no warning on `ground`; `zero_doppler` keeps it; PTA on a curved zero-Doppler image keeps its error; gain 1/PRF of the input axis; positions from `trajectory` via `platform_track`; form and plot labels; model branch `backprojection_grid`; new primitive `ground_image_grid` (name `ground_grid` is taken); benchmark unchanged; `inputData.mat` ignored | each the obvious default | Q12 |

## Out of scope

- Real circular data in `docs/circular/inputData.mat` (measured per-pulse tracks, MATLAB loading, DEM, the 300 × 150 m grid), because it is plan D.
- Scene UI, trajectory presets and the scenario key `v10`, because they are plan C.
- 3-D voxel imaging and helix height resolution, because the app's views are 2-D.
- Fast factorized back-projection, polar format and Numba, because they are later blocks or speed-ups.
- The ground grid in `api/scripts/benchmark_processors.py`.
- Per-pixel focus heights from a DEM, anisotropic targets, clockwise flight.
- Committing the colleague's `.py` files in `docs/circular/`.

## Areas touched

| Area | Prefix | File | Why |
| --- | --- | --- | --- |
| Focusing algorithms | FOC | `docs/spec/focusing.md` | the ground grid of Back-projection |
| Point-target analysis | PTA | `docs/spec/point-target-analysis.md` | analysis of ground images |
| Background processing | BG | `docs/spec/background.md` | work cap, stored `ground_grid` |
| API and state | API | `docs/spec/api.md` | unchanged params dump |
| Processing canvas | PRC | `docs/spec/processing-canvas.md` | form, labels, header |
| Equation model | MDL | `docs/spec/model.md` | grid branch |

## Constitution check

| Principle | Level | Applies because | Result |
| --- | --- | --- | --- |
| C-01 | MUST | new code, messages, docs | pass: English only |
| C-02, C-05, C-06 | MUST | behaviour change | pass: grilled (Q1–Q12), planned, approval asked |
| C-07, C-08, C-09, C-10 | MUST | the change ends in a commit | pass: one commit block posted after the user's check, no co-author trailer |
| C-11 | MUST | new primitives | pass: one equation each, LaTeX and legend in metadata, `primitive-function` skill |
| C-12 | MUST | new primitive modules | pass: primitives layer; stages import them; routers import stages |
| C-13 | MUST | new API outputs | pass: SI (m, rad), PNG and small JSON, web types regenerated (T9) |
| C-14 | MUST | web reads new fields | pass: no new fetch hook |
| C-16 | MUST | `web/src/lib/processing/blocks.ts` and `domains.ts` change | pass: tests in `blocks.test.ts`, `domains.test.ts` (T9) |
| C-17 | MUST | full-circle tests take seconds | pass: marked `@pytest.mark.slow` |
| C-18 | MUST | done-when | pass: Final verification runs full pytest, lint-imports and pnpm test |
| C-19 | MUST | new computed quantities | pass: `docs/theory/curved-trajectories.md` eq. (11)–(22), Approved 2026-11-26 |

## Spec delta

Area: FOC (`docs/spec/focusing.md`)
### ADDED
New group `### Ground back-projection`, placed right after the `### Back-projection` group (before `### Benchmark`):
- **R-FOC-57** THE SYSTEM SHALL take the parameter `grid` on Back-projection, `zero_doppler` (default) or `ground`.
- **R-FOC-58** WHERE `grid` is `ground` THE SYSTEM SHALL compute each pixel q at the focus height by docs/theory/curved-trajectories.md eq. (11), reading each pulse at 2 R_nq / c with the kernel of R-FOC-41, with the platform position of each pulse from the trajectory (on the straight track, that of docs/theory/raw-echo.md) and the gain 1 / PRF of the input azimuth axis.
- **R-FOC-59** WHERE `grid` is `ground` and the trajectory is curved THE SYSTEM SHALL sum the pulses of the sub-aperture of docs/theory/curved-trajectories.md eq. (12) on the unwrapped track angle, with `subaperture_center` (rad, default the middle of the arc) and `subaperture_span` (rad, default the whole arc), weighted by the block's `window` over the angle window.
- **R-FOC-60** WHERE `grid` is `ground` and the trajectory is straight THE SYSTEM SHALL sum each pixel over the exposure and window of R-FOC-39 and ignore `subaperture_center` and `subaperture_span`.
- **R-FOC-61** WHERE `grid` is `ground` THE SYSTEM SHALL lay the pixels on the columns u = −ĝ·(q − q₀) (ground range, positive away from the platform) and the rows v = ĉ·(q − q₀) (cross-range) of docs/theory/curved-trajectories.md eq. (18) at φ_c (−π/2 on the straight track), with q₀ the scene centre at the focus height, as processing data whose axes have the domain `ground`.
- **R-FOC-62** WHERE `grid` is `ground` THE SYSTEM SHALL space the pixels by `pixel_spacing` (m), by default a quarter of min(ρ_gr, ρ_cr) of docs/theory/curved-trajectories.md eq. (15) and (16), and on the straight track a quarter of min(ρ_gr, ρ_a).
- **R-FOC-63** WHERE `grid` is `ground` THE SYSTEM SHALL refer the image to the mean wavenumber of docs/theory/curved-trajectories.md eq. (21).
- **R-FOC-64** WHERE `grid` is `ground` THE SYSTEM SHALL attach to the processing data a `ground_grid` record holding q₀, φ_c, Δφ_s, the focus height, the depression angle ψ at φ_c and the mean wavenumber.
- **R-FOC-65** THE SYSTEM SHALL take the parameter `focus_height` (m, default 0) on Back-projection and use it with `grid` `ground`.
- **R-FOC-66** IF `subaperture_center` lies outside the arc, `subaperture_span` lies outside (0, Δφ], `pixel_spacing` lies outside [1e-4, 10] m, or `focus_height` lies outside ±1e4 m or at or above h − 10 m THEN THE SYSTEM SHALL return 422; IF the sub-aperture holds no pulse THEN THE SYSTEM SHALL end the node in `error`.
- **R-FOC-67** WHERE `grid` is `ground` THE SYSTEM SHALL compute `region` `targets` as a `patch_size` × `patch_size` patch around each target's true (x, y), and `region` `full` as the square of side 2 ρ_fp of docs/theory/curved-trajectories.md eq. (19) around the scene centre on a curved track and as the input's footprint on the straight track.
- **R-FOC-68** IF a ground image holds more pixels than the background cap THEN THE SYSTEM SHALL end the node in `error` with the pixel count and a pixel spacing at which the image fits.
- **R-FOC-69** IF a block other than Point-target analysis (2D) takes processing data with `ground` axes THEN THE SYSTEM SHALL return 422 with the domain-mismatch text.
### MODIFIED
- **R-FOC-39**
  - Was: THE SYSTEM SHALL compute each pixel (eta_a, R_0 = c tau / 2) as the sum of docs/theory/backprojection.md eq. (3) over the pulses of its exposure T_a around the beam-centre crossing eta_c, with the window of the Azimuth matched filter.
  - Now: WHERE `grid` is `zero_doppler` THE SYSTEM SHALL compute each pixel (eta_a, R_0 = c tau / 2) as the sum of docs/theory/backprojection.md eq. (3) over the pulses of its exposure T_a around the beam-centre crossing eta_c, with the window of the Azimuth matched filter.
- **R-FOC-42**
  - Was: THE SYSTEM SHALL refer the phase of the Back-projection to R_0 cos(theta_rc), so that the image has no range phase ramp.
  - Now: WHERE `grid` is `zero_doppler` THE SYSTEM SHALL refer the phase of the Back-projection to R_0 cos(theta_rc), so that the image has no range phase ramp.
- **R-FOC-43**
  - Was: THE SYSTEM SHALL start the azimuth axis of the Back-projection image the number of rows of docs/theory/backprojection.md eq. (4) after the input's, so that squinted targets focus inside the image without squint correction.
  - Now: WHERE `grid` is `zero_doppler` THE SYSTEM SHALL start the azimuth axis of the Back-projection image the number of rows of docs/theory/backprojection.md eq. (4) after the input's, so that squinted targets focus inside the image without squint correction.
- **R-FOC-45**
  - Was: THE SYSTEM SHALL take the parameters `window`, `region`, `patch_size`, `interpolation_taps` and `interpolation_beta` on Back-projection, the last two being 8 and 2.5 by default.
  - Now: THE SYSTEM SHALL take the parameters `window`, `region`, `patch_size`, `interpolation_taps`, `interpolation_beta`, `grid`, `subaperture_center`, `subaperture_span`, `focus_height` and `pixel_spacing` on Back-projection, `interpolation_taps` and `interpolation_beta` being 8 and 2.5 by default.
- **R-FOC-56**
  - Was: WHERE the trajectory is curved THE SYSTEM SHALL run RCMC, Azimuth matched filter, Squint correction, Azimuth correlation and Back-projection with a straight-equivalent platform (velocity `V_r`, squint 0, look angle `atan(r_c / h_mid)` with `h_mid` the altitude at the middle of the arc) and mark their result with the warning "Assumes a straight track; on a circular or helical trajectory the result shows the model mismatch."
  - Now: WHERE the trajectory is curved THE SYSTEM SHALL run RCMC, Azimuth matched filter, Squint correction, Azimuth correlation and Back-projection with `grid` `zero_doppler` with a straight-equivalent platform (velocity `V_r`, squint 0, look angle `atan(r_c / h_mid)` with `h_mid` the altitude at the middle of the arc) and mark their result with the warning "Assumes a straight track; on a circular or helical trajectory the result shows the model mismatch."
### REMOVED
- none

Area: PTA (`docs/spec/point-target-analysis.md`)
### ADDED
New group `### Ground images`, placed right after the `### Image SNR` group (before `## Assumptions`):
- **R-PTA-53** WHERE the data have `ground` axes THE SYSTEM SHALL measure every scenario target around its expected cell (u, v) of its true (x, y), with the chip axes u and v in m and the ground-range and cross-range cuts along the chip's columns and rows.
- **R-PTA-54** WHERE the data have `ground` axes THE SYSTEM SHALL return the position error of each target as the peak position minus the expected position in u and v, in m.
- **R-PTA-55** WHERE the data have `ground` axes on a curved track THE SYSTEM SHALL return as the expected IRW and PSLR of each cut the IRW and PSLR of docs/theory/curved-trajectories.md eq. (22) evaluated on the chip's axis.
- **R-PTA-56** WHERE the data have `ground` axes on the straight track THE SYSTEM SHALL return as the expected resolutions the slant-range resolution divided by cos ψ and the azimuth resolution.
### MODIFIED
- **R-PTA-52**
  - Was: IF the trajectory is curved THEN THE SYSTEM SHALL report each target of a Point-target analysis with the per-target error "A curved trajectory needs Back-projection with grid = ground.".
  - Now: IF the trajectory is curved and the data do not have `ground` axes THEN THE SYSTEM SHALL report each target of a Point-target analysis with the per-target error "A curved trajectory needs Back-projection with grid = ground.".
### REMOVED
- none

Area: BG (`docs/spec/background.md`)
### ADDED
In the group `### Run mode and limits in the run result`, right after R-BG-08:
- **R-BG-88** WHEN the graph holds a Back-projection node with `grid` `ground` whose pixels times sub-aperture pulses exceed 2^27 THE SYSTEM SHALL return `mode` `background` with `background_reason` `long_backprojection`.
Right after R-BG-88:
- **R-BG-89** THE SYSTEM SHALL save the `ground_grid` record in the `axes.json` of a stored node and read it as null from a node written before it.
### MODIFIED
- none
### REMOVED
- none

Area: API (`docs/spec/api.md`)
### ADDED
In the group `### Endpoints and requests`, right after R-API-29:
- **R-API-30** THE SYSTEM SHALL leave each of `grid`, `subaperture_center`, `subaperture_span`, `focus_height` and `pixel_spacing` out of a Back-projection node's params dump while it holds its default.
### MODIFIED
- none
### REMOVED
- none

Area: PRC (`docs/spec/processing-canvas.md`)
### ADDED
In the group that holds R-PRC-83 (`### Persistence`), right after R-PRC-83:
- **R-PRC-84** THE SYSTEM SHALL show on the Back-projection form a `grid` select; with `ground`, the fields `focus_height` and `pixel_spacing` (blank = auto) and, on a curved track, `subaperture_center` and `subaperture_span` in degrees.
- **R-PRC-85** THE SYSTEM SHALL label a ground view "Ground range u (m)" and "Cross-range v (m)", draw row 0 at the top, and show the header "φ_c = …°, Δφ_s = …°, z_f = … m".
- **R-PRC-86** THE SYSTEM SHALL label the chip axes of a ground image "Ground range u − u₀ (m)" and "Cross-range v − v₀ (m)".
### MODIFIED
- none
### REMOVED
- none

Area: MDL (`docs/spec/model.md`)
### ADDED
In the group `### Nodes, edges, branches and notes`, right after R-MDL-89:
- **R-MDL-90** THE SYSTEM SHALL put the Back-projection grid in the graph as the branch `backprojection_grid` with the options `zero_doppler` and `ground`.
### MODIFIED
- none
### REMOVED
- none

### Index and glossary
- Glossary (`docs/SPEC.md`), after **Trajectory**: "- **Ground image**: a Back-projection image on a horizontal plane at the focus height, its columns along the ground range away from the platform and its rows along the cross-range of the sub-aperture. _Avoid_: ground grid (the antenna footprint primitive), map"

## Decision records

## D-86: Ground back-projection on sub-aperture axes, referred to its mean wavenumber (2026-11-26)
Status: accepted
Refs: R-FOC-57, R-FOC-61, R-FOC-63, R-PTA-55, R-BG-88, docs/theory/curved-trajectories.md eq. (21), (22), docs/changes/archive/2026-11-26-curved-trajectories-b/
Back-projection has one ground grid for every track instead of a separate block. Its pixels lie on the ground-range (away from the platform) and cross-range axes of the sub-aperture centre, so the 2D analysis keeps its axis-aligned cuts and the straight-track ground image matches the zero-Doppler one. The image is referred to its mean wavenumber (eq. (21)) because a sub-aperture leaves a carrier the pixel spacing undersamples, which breaks the FFT interpolation of the chip. Expected IRW and PSLR come from the first-order cut of eq. (22), because on a full circle both cuts are J0 and the 2π/Δk resolutions of eq. (15) and (16) do not compare with a −3 dB width. A work cap of 2^27 pixel-pulses sends long sums to the background. Real circular data (`docs/circular/inputData.mat`) were left to a later plan so the algorithm is validated on known answers first.

## Theory

Doc: `docs/theory/curved-trajectories.md` (Approved 2026-11-26). Plan B implements eq. (11), (12), (15), (16), (18), (21), (22); (13), (14), (17) are checked by tests only.

| Eq. | Requirement | Function (path) | Test (path::name) |
| --- | --- | --- | --- |
| (11) | R-FOC-58 | `api/src/sar_sim/primitives/processing/backprojection.py::backprojection_sum` (existing, gain 1/PRF) | `api/tests/stages/test_backprojection_ground.py::test_full_circle_j0` |
| (12) | R-FOC-59 | `primitives/processing/ground_backprojection.py::subaperture_mask` | `api/tests/primitives/processing/test_ground_backprojection.py::test_subaperture_mask` |
| (15) | R-FOC-62 | `primitives/quality/ground_response.py::ground_range_resolution` | `api/tests/primitives/quality/test_ground_response.py::test_ground_range_resolution` |
| (16) | R-FOC-62 | `ground_response.py::arc_cross_range_resolution` | `test_ground_response.py::test_arc_cross_range_resolution` |
| (18) | R-FOC-61 | `ground_backprojection.py::cut_directions`, `ground_backprojection.py::ground_image_grid` | `test_ground_backprojection.py::test_cut_directions`, `::test_ground_image_grid` |
| (21) | R-FOC-63 | `ground_backprojection.py::mean_wavenumber`, `ground_backprojection.py::wavenumber_reference` | `test_ground_backprojection.py::test_mean_wavenumber`, `::test_wavenumber_reference` |
| (22) | R-PTA-55 | `ground_response.py::expected_cut` | `test_ground_response.py::test_expected_cut_full_circle`, `::test_expected_cut_ten_degrees` |
| (13), (17) | R-PTA-55, R-FOC-65 | (tests only) | `test_backprojection_ground.py::test_full_circle_j0`, `::test_layover_toward_platform` |

## Tolerances

Deterministic:

| Test | rtol | atol | Reason | Derivation |
| --- | --- | --- | --- | --- |
| `test_ground_backprojection.py` (directions, grid, mask, k̄) | 1e-9 | 1e-12 | float error | a few trig operations on values ≤ 1e3 → 1e-13 relative |
| `test_ground_response.py` resolutions | 1e-9 | 0 | float error | closed forms |
| `test_ground_response.py` expected cuts (IRW, PSLR) | 2e-3 | 0.05 dB | model approximation | the cut is sampled at 4001 points over the case range and the IRW interpolated linearly: error ≈ (step/IRW)² ≪ 1e-3; PSLR from a sampled peak, < 0.05 dB |
| `test_backprojection_ground.py` measured IRW | 5e-2 | 0 | model approximation | first-order range (eq. (21)) vs the exact range, 8-tap interpolation, FFT-interpolated chip |
| `test_backprojection_ground.py` measured PSLR | — | 0.5 dB (S2, S3 across), 1.0 dB (S3 along) | model approximation | sidelobes in the chip are low (−17.5 dB along) and sensitive to the range window and the pulse sampling |
| `test_backprojection_ground.py::test_straight_ground_matches_zero_doppler` | 2e-2 | 0.3 dB | model approximation | ground projection to first order over a 1.6 m lobe at 28 km ground range |
| position errors | — | 0.1 IRW of the cut; S4.1 0.15 m | model approximation | as the existing BP position tests |
| `test_backprojection_compat.py` | exact | — | — | string equality of the JSON dump |

Monte Carlo: none.

## Conventions

- Repo root `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR` (`<root>`). Read `<root>/AGENTS.md` (constitution C-01..C-19) before editing.
- Backend: Python 3.14 via `uv`. From `<root>/api`: `uv run pytest -m "not slow"` (quick), `uv run pytest` (full), `uv run ruff check`, `uv run ruff format --check`, `uv run lint-imports`. A test of 1 s or more gets `@pytest.mark.slow`.
- Web: from `<root>/web`, with Node 24 first on PATH (`export PATH="$HOME/.nvm/versions/node/$(ls $HOME/.nvm/versions/node | grep '^v24' | tail -1)/bin:$PATH"`): `pnpm lint`, `pnpm typecheck`, `pnpm test`. Regenerate the API types with `(cd <root>/api && uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json) && (cd <root>/web && pnpm gen:api)`.
- New primitives follow `<root>/.claude/skills/primitive-function/SKILL.md` (validate first, NumPy docstring, `@primitive` metadata with LaTeX, symbol legend and `reference`, mirrored pytest file). Docstrings and tests cite `docs/theory/curved-trajectories.md eq. (n)` and the R-ID.
- SI units in the code; angles in rad (the web form shows degrees).
- Frame: x along the straight track, y ground range, z up. Straight track: platform at (V_r η, 0, H), scene centre (0, G) with G = H tan(look_angle). Curved track: scene centre (0, r_c) (Plan A: `scene_ground_range = trajectory.radius`), platform from `platform_track` of `api/src/sar_sim/primitives/geometry/trajectory.py` at η = (first_index + row) / rate of the input azimuth axis.
- Ground image frame: ĝ = (cos φ_c, sin φ_c) points from the scene centre toward the platform at φ_c; ĉ = (−sin φ_c, cos φ_c) (eq. (18)); on the straight track φ_c = −π/2, so ĝ = (0, −1), ĉ = (1, 0). Columns u = −ĝ·(q − q₀), rows v = ĉ·(q − q₀), q₀ = (scene centre, z_f). A pixel at (row j, column i) is q = q₀ − u_i ĝ + v_j ĉ with u_i = (range.first_index + i) / range.rate and v_j = (azimuth.first_index + j) / azimuth.rate, rate = 1 / pixel_spacing (pixels per metre).
- Scenes: `CD`, `HD`, `BROADSIDE` in `<root>/api/tests/scenes.py` (CD: `Platform(altitude=200.0, look_angle=1.0, squint=0.0, velocity=15.0, prf=400.0)`, `Antenna(carrier_frequency=9.6e9, antenna_length=0.1, antenna_height=0.1)`, `Chirp(pulse_duration=2e-6, chirp_rate=50e12, sampling_rate=120e6)`, `Trajectory(kind="circular", radius=300.0, start_angle=0.0, arc_span=2*math.pi)`; HD the same with `kind="helical", arc_span=6*math.pi, pitch=20.0`).
- Executors never run `git add`, `git commit` or `git push`.

## Tasks

### T1: Ground primitives tests and stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `<root>/api/src/sar_sim/primitives/processing/ground_backprojection.py` (create: stubs)
  - `<root>/api/src/sar_sim/primitives/quality/ground_response.py` (create: stubs)
  - `<root>/api/tests/primitives/processing/test_ground_backprojection.py` (create)
  - `<root>/api/tests/primitives/quality/test_ground_response.py` (create)
  - `<root>/docs/theory/curved-trajectories.md` (read: eq. (12), (15), (16), (18), (21), (22), Notation)
- **Instructions**:
  1. Read the primitive-function skill and an existing module (`primitives/processing/backprojection.py`) for `@primitive`, `Param` and `reference`.
  2. Create the stubs below, each with `@primitive` metadata (LaTeX of the cited equation, symbol legend, reference `docs/theory/curved-trajectories.md eq. (n)`), a NumPy docstring, input validation written out, and the body after validation `raise NotImplementedError`:
     In `ground_backprojection.py`:
     - `subaperture_mask(track_angle: np.ndarray, center: float, span: float) -> np.ndarray` (bool, shape of `track_angle`) — eq. (12): `center - span/2 <= φ < center + span/2`; `ValueError` if `span <= 0`.
     - `cut_directions(angle: float) -> tuple[np.ndarray, np.ndarray]` — eq. (18): ĝ = (cos φ_c, sin φ_c), ĉ = (−sin φ_c, cos φ_c), each shape (2,).
     - `ground_image_grid(origin: np.ndarray (3,), angle: float, u: np.ndarray (Nu,), v: np.ndarray (Nv,)) -> np.ndarray (Nv, Nu, 3)` — eq. (18): q = origin + (−u ĝ + v ĉ, 0); z equals `origin[2]`.
     - `mean_wavenumber(track: np.ndarray (N,3), origin: np.ndarray (3,), weights: np.ndarray (N,), wavelength: float) -> np.ndarray (2,)` — eq. (21) left: k̄ = (4π/λ) Σ w_n û_{n,h} / Σ w_n, with û_{n,h} the (x, y) part of (p_n − origin)/‖p_n − origin‖; `ValueError` if `weights.sum() <= 0`.
     - `wavenumber_reference(image: np.ndarray, pixels: np.ndarray (…,3), origin: np.ndarray (3,), mean_wavenumber: np.ndarray (2,)) -> np.ndarray` — eq. (21) right: `image * exp(+1j * k̄ · (q − q₀)_xy)`, complex64, same shape as `image`.
     In `ground_response.py`:
     - `ground_range_resolution(bandwidth: float, depression: float) -> float` — eq. (15): c / (2 B cos ψ).
     - `arc_cross_range_resolution(wavelength: float, depression: float, span: float) -> float` — eq. (16): λ / (4 cos ψ sin(min(Δφ_s, π)/2)).
     - `expected_cut(s: np.ndarray, direction: np.ndarray (2,), ground_directions: np.ndarray (N,2), depressions: np.ndarray (N,), weights: np.ndarray (N,), mean_wavenumber: np.ndarray (2,), wavelength: float, bandwidth: float) -> np.ndarray` — eq. (22): |Σ_n w_n sinc(2 s cos ψ_n (d̂·ĝ_n) B / c) exp(−j s (k_n d̂·ĝ_n − k̄·d̂))| normalized to its maximum, with k_n = 4π cos ψ_n / λ and `np.sinc` (sin πx/πx); evaluate in blocks of at most 2^22 elements of (s × N).
  3. Write the tests (docstrings cite R-ID and equation). Values for CD: λ = 299792458/9.6e9 = 0.0312283810 m, ψ = atan2(200, 300), cos ψ = 0.832050294, B = 100e6:
     - `test_subaperture_mask`: φ = [0, 0.1, 0.2, 0.3], center 0.2, span 0.2 → [False, True, True, False] (exact). (R-FOC-59)
     - `test_cut_directions`: angle π/2 → ĝ = (0, 1), ĉ = (−1, 0); angle −π/2 → ĝ = (0, −1), ĉ = (1, 0) (atol 1e-12). (R-FOC-61)
     - `test_ground_image_grid`: origin (0, 28239.13, 0), angle −π/2, u = [0, 1], v = [0, 2] → q[0,1] = (0, 28240.13, 0), q[1,0] = (2, 28239.13, 0) (atol 1e-9). (R-FOC-61)
     - `test_mean_wavenumber`: CD full circle, 50 266 pulses from `platform_track` (η = n/400, start 0, V 15, r 300, H 200, climb 0, scene_ground_range 300), origin (0, 300, 0), uniform weights → (0, 0) (atol 1e-2 rad/m); the pulses with φ in [π/2 − 5°, π/2 + 5°) → magnitude 334.394 rad/m (rtol 1e-4) along (0, 1) (atol 1e-3 on the unit direction). (S2.6, S3.3, R-FOC-63)
     - `test_wavenumber_reference`: image ones (1, 2), pixels (0, 300, 0) and (0.01, 300, 0), origin (0, 300, 0), k̄ = (100, 0) → [1, exp(+1j)] (atol 1e-6). (R-FOC-63)
     - `test_ground_range_resolution`: B 100e6, ψ = atan2(200, 300) → 1.80153 m (rtol 1e-5). (R-FOC-62)
     - `test_arc_cross_range_resolution`: CD λ and ψ: span 10° → 0.1076574 m; span 2π → 0.00938296 m (rtol 1e-6). (R-FOC-62)
     - `test_expected_cut_full_circle`: CD, 2001 uniformly spaced angles over 2π (offset by half a step), ĝ_n = (cos φ_n, sin φ_n), ψ_n = atan2(200, 300), uniform weights, k̄ = (0, 0), s = linspace(−0.05, 0.05, 4001), cut along ĉ(π) and along ĝ(π): IRW measured with `impulse_response_width`-style −3 dB crossings (use the existing IRW and PSLR primitives of `primitives/quality/metrics.py`) → 6.7282 mm both (rtol 2e-3), PSLR −7.900 dB both (atol 0.05 dB). (S2.5, R-PTA-55)
     - `test_expected_cut_ten_degrees`: 2001 angles over [π/2 − 5°, π/2 + 5°), k̄ from `mean_wavenumber`'s formula (k_c sin a / a along ĝ(π/2), k_c = 334.819), across (ĉ(π/2)) with s in ±1 m: IRW 95.32 mm (rtol 2e-3), PSLR −13.24 dB (atol 0.05); along (ĝ(π/2)) with s in ±8 m: IRW 1.5065 m (rtol 2e-3), PSLR −17.47 dB (atol 0.05). (S3.6, R-PTA-55)
- **Acceptance criteria**:
  - [ ] Every new test is collected and fails with `NotImplementedError`.
  - [ ] `uv run pytest -m "not slow"` shows no other new failure (the catalog count tests are untouched because the modules are not yet in `core/catalog.py`).
- **Verify**: `cd <root>/api && uv run pytest tests/primitives/processing/test_ground_backprojection.py tests/primitives/quality/test_ground_response.py -q` → every test fails with NotImplementedError, none errors at collection.
- **Don't**:
  - Edit files not listed under Files.
  - Add the modules to `core/catalog.py` (T2 does).
  - Compute an expected value by running a stub or any new code.

### T2: Implement the ground primitives

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `<root>/api/src/sar_sim/primitives/processing/ground_backprojection.py` (modify)
  - `<root>/api/src/sar_sim/primitives/quality/ground_response.py` (modify)
  - `<root>/api/src/sar_sim/primitives/processing/backprojection.py` (modify: `backprojection_sum` legend of G reads "gain: √K_a / PRF (zero-Doppler grid) or 1 / PRF (ground grid)")
  - `<root>/api/src/sar_sim/core/catalog.py` (modify: add `"sar_sim.primitives.processing.ground_backprojection"` after `...processing.backprojection` and `"sar_sim.primitives.quality.ground_response"` after `...quality.metrics_2d` in `MODULES`)
- **Instructions**:
  1. Replace each `raise NotImplementedError` with the equation written in its stub docstring (eq. (12), (15), (16), (18), (21), (22) of `docs/theory/curved-trajectories.md`).
  2. The catalog count tests (`tests/core/test_catalog.py`, `tests/core/test_evaluate.py::test_tryable_count`, `tests/model/test_coverage.py`, `tests/model/test_docs.py`, `tests/routers/test_catalog.py`, `tests/model/test_graph.py::TestBuildModel::test_primitives_placed`) will fail until T11 places the nodes; do not touch them.
- **Acceptance criteria**:
  - [ ] T1's tests pass.
- **Verify**: `cd <root>/api && uv run pytest tests/primitives/processing/test_ground_backprojection.py tests/primitives/quality/test_ground_response.py -q && uv run ruff check && uv run ruff format --check && uv run lint-imports` → pass, clean.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, with any tool, Bash included.
  - Loosen a tolerance.

### T3: Ground domain, data record and node fields: tests and types (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `<root>/api/src/sar_sim/core/blocks.py` (modify: types only)
  - `<root>/api/src/sar_sim/schemas/processing.py` (modify: fields only)
  - `<root>/api/src/sar_sim/schemas/catalog.py` (modify: fields only)
  - `<root>/api/tests/core/test_ground_domain.py` (create)
  - `<root>/api/tests/schemas/test_backprojection_compat.py` (create)
  - `<root>/api/tests/background/test_store.py` (modify: add two tests)
- **Instructions**:
  1. Types (no behaviour yet):
     - `core/blocks.py`: `Domain = Literal["time", "frequency", "ground"]`. Add `@dataclass(frozen=True) class GroundGrid` with fields `origin: tuple[float, float, float]` (q₀, m), `angle: float` (φ_c, rad), `span: float | None` (Δφ_s, rad; None on the straight track), `focus_height: float` (m), `depression: float` (ψ at φ_c, rad), `mean_wavenumber: tuple[float, float]` (k̄, rad/m), `curved: bool`, `window: tuple[str, float, int, float]` (the Back-projection window: name, kaiser_beta, taylor_nbar, taylor_sidelobe_level). Add `ground_grid: GroundGrid | None = None` as the LAST field of `ProcessingData`. Add to `BlockMeta` (after `straight_track`) `straight_track_unless: tuple[str, Any] | None = None`, `accepts_ground: bool = False`, `produces_when: tuple[str, Any, Domains] | None = None`, and the same three keyword arguments (same defaults) to `block(...)`, passed through to `BlockMeta`. Change `track_warning(meta, curved)` to `track_warning(meta: BlockMeta, curved: bool, params: Mapping[str, Any] | None = None) -> str | None` (body unchanged for now). Change `output_domains(meta, given)` to `output_domains(meta, given, params: Mapping[str, Any] | None = None)` (body unchanged for now).
     - `schemas/processing.py`: `AxisOut.domain: Literal["time", "frequency", "ground"]`; new `class GroundGridOut(BaseModel)` with `origin: tuple[float, float, float]`, `angle: float`, `span: float | None`, `focus_height: float`, `depression: float`, `mean_wavenumber: tuple[float, float]`, `curved: bool`, `window: tuple[str, float, int, float]`; `NodeView.ground_grid: GroundGridOut | None = None`; `TargetQualityOut` gains `expected_irw_azimuth`, `expected_irw_range`, `expected_pslr_azimuth`, `expected_pslr_range` (all `float | None = None`); `PointTargetAnalysisOut.grid: Literal["time", "ground"] = "time"`; `ProcessingOut.background_reason: Literal["samples", "full_backprojection", "long_backprojection"] | None`. `BackprojectionNode` gains, after `interpolation_beta`: `grid: Literal["zero_doppler", "ground"] = "zero_doppler"`, `subaperture_center: float | None = Field(None, ge=-4*math.pi, le=24*math.pi, allow_inf_nan=False)`, `subaperture_span: float | None = Field(None, gt=0, le=20*math.pi, allow_inf_nan=False)`, `focus_height: float = Field(0.0, ge=-1e4, le=1e4, allow_inf_nan=False)`, `pixel_spacing: float | None = Field(None, ge=1e-4, le=10, allow_inf_nan=False)` (no serializer yet).
     - `schemas/catalog.py` `BlockOut`: `accepts_ground: bool = False`, `produces_when: ProducesWhenOut | None = None` with `class ProducesWhenOut(BaseModel): param: str; value: str; produces: DomainsOut`; `DomainsOut` fields accept `"ground"`.
  2. Tests in `tests/core/test_ground_domain.py` (cite R-FOC-69, R-FOC-57, R-FOC-56):
     - `test_ground_refused_by_time_block`: `domain_mismatch(get_block("azimuth_fft") or any block accepting Domains("time","time") other than PTA, Domains("ground","ground"))` → `"needs range time, got range ground; needs azimuth time, got azimuth ground"` (exact). (S7.1)
     - `test_pta_accepts_ground`: `domain_mismatch(get_block("point_target_analysis_2d"), Domains("ground","ground"))` → None.
     - `test_backprojection_produces_ground`: `output_domains(get_block("backprojection"), Domains("time","time"), {"grid": "ground"})` → `Domains("ground","ground")`; with `{"grid": "zero_doppler"}` or `None` → `Domains("time","time")`.
     - `test_graph_order_flags_block_after_ground`: `graph_order` (`core/graph.py`) of Raw data → Range correlation → Back-projection `{"grid": "ground"}` → Azimuth FFT raises `ValueError` whose text contains `"needs range time, got range ground"`; the same graph ending in Point-target analysis (2D) passes.
     - `test_ground_backprojection_has_no_warning`: `track_warning(get_block("backprojection"), True, {"grid": "ground"})` → None; `{"grid": "zero_doppler"}` → `STRAIGHT_TRACK_WARNING`; `track_warning(get_block("rcmc"), True, {})` → `STRAIGHT_TRACK_WARNING`. (S3.9, S7.2)
     - `test_ground_axis_out`: `render.views.axis_out(AxisState("ground", 400.0, -64, 128, 128))` → `AxisOut(domain="ground", start=-0.16, step=0.0025, count=128)` (rtol 1e-12). (R-FOC-61)
  3. `tests/schemas/test_backprojection_compat.py` (cite R-API-30): `test_default_dump_unchanged`: `BackprojectionNode(id="n3", block="backprojection", input="n2").model_dump_json()` equals the literal string `'{"id":"n3","block":"backprojection","input":"n2","window":"kaiser","kaiser_beta":2.5,"taylor_nbar":4,"taylor_sidelobe_level":30.0,"region":"targets","patch_size":128,"interpolation_taps":8,"interpolation_beta":2.5}'` (S7.4), and the same node with each new field set explicitly to its default dumps the same string; `test_non_default_fields_dumped`: with `grid="ground"` the dump ends with `',"grid":"ground"}'`. The literal is today's dump: it lists today's fields in declaration order with their defaults.
  4. `tests/background/test_store.py` (cite R-BG-89): `test_ground_grid_round_trip`: write a `ProcessingData` with `ground` axes and a `GroundGrid` through the store's writer and read it back: equal `ground_grid`; `test_old_axes_json_reads_null_ground_grid`: an `axes.json` dict without the key → `ground_grid is None` (S7.5).
- **Acceptance criteria**:
  - [ ] Every new test is collected and fails on an assertion (or a `TypeError` from an unexpected keyword in `block(...)` calls of tests only); no collection error.
  - [ ] Existing tests still pass (`uv run pytest -m "not slow"`: no other new failure).
- **Verify**: `cd <root>/api && uv run pytest tests/core/test_ground_domain.py tests/schemas/test_backprojection_compat.py "tests/background/test_store.py::test_ground_grid_round_trip" "tests/background/test_store.py::test_old_axes_json_reads_null_ground_grid" -q` → all new tests fail on assertions; `test_default_dump_unchanged` fails (the new fields are dumped).
- **Don't**:
  - Edit files not listed under Files.
  - Implement the behaviour (T4 does).
  - Change any existing field, default or bound.

### T4: Wire the ground domain through the core, schemas, store, render and catalog

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T3
- **Files**:
  - `<root>/api/src/sar_sim/core/blocks.py`, `<root>/api/src/sar_sim/core/graph.py`, `<root>/api/src/sar_sim/core/pipelines.py` (modify)
  - `<root>/api/src/sar_sim/schemas/processing.py` (modify: serializer on `BackprojectionNode`)
  - `<root>/api/src/sar_sim/background/store.py`, `<root>/api/src/sar_sim/background/worker.py` (modify)
  - `<root>/api/src/sar_sim/render/views.py` (modify: `axis_out`, `render_node_view` fills `ground_grid`)
  - `<root>/api/src/sar_sim/routers/catalog.py` (modify: `BlockOut.accepts_ground`, `produces_when`)
  - `<root>/api/src/sar_sim/routers/processing.py` (modify: only the `track_warning` call at about L251)
- **Instructions**:
  1. `domain_mismatch(meta, given)`: when both axes of `given` are `"ground"`, return None if `meta.accepts_ground`, else the usual per-axis text. `output_domains(meta, given, params)`: if `meta.produces_when` is `(name, value, domains)` and `params` has `params.get(name) == value`, return `domains`; else today's rule. `graph_order` (`core/graph.py` about L102) and `core/pipelines.py` (about L87) pass the node's or block's params (`child.params`; in pipelines, the block instance params if available, else None).
  2. `track_warning(meta, curved, params)`: None when `meta.straight_track_unless == (name, value)` and `params` holds `params.get(name) == value`; else today's rule. Callers: `routers/processing.py` passes `by_id[node_id].model_dump()`; `background/worker.py` (about L374) passes the node's params dict.
  3. `BackprojectionNode`: a `@model_serializer(mode="wrap")` that drops `grid` when `"zero_doppler"`, `subaperture_center`, `subaperture_span`, `pixel_spacing` when None and `focus_height` when 0.0 (the pattern of `RawDataParams` in `schemas/raw_data.py`).
  4. Store: `write_axes` adds `"ground_grid": dataclasses.asdict(data.ground_grid) if data.ground_grid else None`; `_processing_data` reads `axes.get("ground_grid")` into `GroundGrid(**…)` (tuples from lists) or None.
  5. `axis_out`: for `"ground"` return `AxisOut(domain="ground", start=a.first_index / a.rate, step=1 / a.rate, count=a.length)`. `render_node_view` sets `ground_grid=GroundGridOut(**asdict(data.ground_grid))` when present.
  6. `routers/catalog.py`: `BlockOut(accepts_ground=m.accepts_ground, produces_when=None if m.produces_when is None else ProducesWhenOut(param=…, value=str(…), produces=_domains(…)))`.
  7. Do not set `accepts_ground`, `produces_when` or `straight_track_unless` on any block here (T5 sets them on the two blocks); T3's tests that need them stay red until T5 — that is expected: list them in your report.
- **Acceptance criteria**:
  - [ ] T3's tests pass except `test_pta_accepts_ground`, `test_backprojection_produces_ground`, `test_graph_order_flags_block_after_ground` (second half) and `test_ground_backprojection_has_no_warning` (first half), which need T5's block flags.
  - [ ] `uv run pytest -m "not slow"`: no other failure besides those and the catalog count tests named in T2.
- **Verify**: `cd <root>/api && uv run pytest tests/schemas tests/background tests/core/test_ground_domain.py -q` → only the four listed tests fail; `uv run ruff check && uv run ruff format --check && uv run lint-imports` → clean.
- **Don't**:
  - Edit files not listed under Files.
  - Edit the test files written by T3.
  - Change the dump of any node other than `BackprojectionNode`.

### T5: Ground Back-projection, analysis and router tests, block flags and stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T2, T4
- **Files**:
  - `<root>/api/src/sar_sim/stages/backprojection.py` (modify: signature, flags, stubs)
  - `<root>/api/src/sar_sim/stages/point_target_analysis_2d.py` (modify: flag, stub branch)
  - `<root>/api/tests/stages/test_backprojection_ground.py` (create)
  - `<root>/api/tests/routers/test_processing_ground.py` (create)
  - `<root>/api/tests/stages/test_backprojection.py` (modify: the `TestBlock` scenario-tuple pin only)
  - `<root>/docs/changes/curved-trajectories-b/plan.md` (read: `## User stories` S1–S7)
- **Instructions**:
  1. `stages/backprojection.py`: the `@block` gets `scenario=("platform", "antenna", "targets", "trajectory", "chirp", "sample_limit")`, `straight_track_unless=("grid", "ground")`, `produces_when=("grid", "ground", Domains("ground", "ground"))`; the `@stage` params gain `Param("grid", unit="", description="zero_doppler or ground")`, `Param("subaperture_center", unit="rad", symbol="\\varphi_c")`, `Param("subaperture_span", unit="rad", symbol="\\Delta\\varphi_s")`, `Param("focus_height", unit="m", symbol="z_f")`, `Param("pixel_spacing", unit="m", symbol="\\Delta")`, and its `primitives=[...]` list gains the T2 primitives `subaperture_mask`, `cut_directions`, `ground_image_grid`, `mean_wavenumber`, `wavenumber_reference`, `arc_ground_range_resolution`, `arc_cross_range_resolution` plus `platform_track` and `track_angle` (from `primitives/geometry/trajectory.py`). The function `backprojection(...)` gains keyword arguments `trajectory: Trajectory | None = None, chirp: Chirp | None = None, sample_limit: int | None = None, grid: str = "zero_doppler", subaperture_center: float | None = None, subaperture_span: float | None = None, focus_height: float = 0.0, pixel_spacing: float | None = None`; when `grid == "ground"` it raises `NotImplementedError` (the zero-Doppler path is unchanged). Add the stubs, each raising `NotImplementedError`: `pulse_positions(data: ProcessingData, platform: Platform, trajectory: Trajectory | None) -> np.ndarray (N,3)` (the one function that gives the platform position per input row; plan D replaces it for measured tracks), `check_ground_parameters(platform: Platform, trajectory: Trajectory | None, *, subaperture_center: float | None, subaperture_span: float | None, focus_height: float) -> None` (raises `ValueError` for R-FOC-66's scenario-dependent cases), `ground_work(data_rows: int, platform: Platform, antenna: Antenna, chirp: Chirp, targets, trajectory: Trajectory | None, *, region: str, patch_size: int, subaperture_center, subaperture_span, focus_height, pixel_spacing) -> int` (pixels times summed pulses, for the work cap).
  2. `stages/point_target_analysis_2d.py`: `@block(..., accepts_ground=True)`; at the start of the block function, when `data.ground_grid is not None`, raise `NotImplementedError`; the curved-track error (`CURVED_TRACK_ERROR`) stays for data without `ground_grid`; its `primitives` list gains `expected_cut`.
  3. Update the pin in `tests/stages/test_backprojection.py::TestBlock` to the new scenario tuple of step 1.
  4. Write `tests/stages/test_backprojection_ground.py` with S1, S2, S3, S4 (S4.1–S4.3), S5.1, S5.2, S5.6, S6.1, S6.4 and `tests/routers/test_processing_ground.py` with S4.4, S5.3–S5.5, S6.2, S6.3, S6.5, S7.1–S7.3, copying each case's Input, Expected and Tolerance verbatim from the plan's `## User stories`, test names as in each story's Validation line; docstrings cite the case and its Refs. Build the input with Raw data → Range correlation (rectangular window, `tests/stages/test_range_correlation.py` shows the call) → `backprojection(...)` → `point_target_analysis_2d(...)`, groups from `scenario_groups(RawDataParams(**CD, targets=[...]))`. S2 uses `patch_size=64` (the J0 lobe is 7.3 mm; 64 × 2.35 mm = 0.15 m holds it) and is `@pytest.mark.slow`; any test over 1 s is slow. Router tests use FastAPI's `TestClient` and the body builders of `tests/routers/test_processing_curved.py`; S6.2/S6.3 check `mode` and `background_reason` of the run planning response (the same field `test_processing_curved.py` or `tests/routers/test_processing.py` reads for `full_backprojection`). S3.7: FFT of the PTA chip (`TargetQualityOut.chip` data at `upsample_factor=1`), centroid of |FFT|² on each axis within 2 bins of 0.
- **Acceptance criteria**:
  - [ ] Every new test is collected and fails with `NotImplementedError`, an assertion, or a 422/200 or mode mismatch; none passes except those that check today's behaviour (S6.5, S7.2, S7.3) and T3's four tests that the block flags now turn green.
  - [ ] `uv run pytest -m "not slow"`: no other failure besides the new red tests and T2's catalog count tests.
- **Verify**: `cd <root>/api && uv run pytest tests/stages/test_backprojection_ground.py tests/routers/test_processing_ground.py tests/core/test_ground_domain.py tests/stages/test_backprojection.py -q` → the new ground tests fail as described, `test_ground_domain.py` and `test_backprojection.py` pass.
- **Don't**:
  - Edit files not listed under Files.
  - Change an expected value or tolerance from the stories.
  - Change the zero-Doppler path of Back-projection.

### T6: Back-projection on the ground grid

- **Model**: opus
  Hard because: a second geometry (per-pulse positions on two track kinds, rotated pixel grid, sub-aperture or straight exposure, k̄ reference, patches and full extent, tiling under the memory bound) inside a block whose zero-Doppler numbers must not move.
- **Agent**: principia:executor
- **Depends on**: T5
- **Files**:
  - `<root>/api/src/sar_sim/stages/backprojection.py` (modify)
- **Instructions**:
  1. Implement the requirements below, quoted verbatim:
     - R-FOC-58 WHERE `grid` is `ground` THE SYSTEM SHALL compute each pixel q at the focus height by docs/theory/curved-trajectories.md eq. (11), reading each pulse at 2 R_nq / c with the kernel of R-FOC-41, with the platform position of each pulse from the trajectory (on the straight track, that of docs/theory/raw-echo.md) and the gain 1 / PRF of the input azimuth axis.
     - R-FOC-59 WHERE `grid` is `ground` and the trajectory is curved THE SYSTEM SHALL sum the pulses of the sub-aperture of docs/theory/curved-trajectories.md eq. (12) on the unwrapped track angle, with `subaperture_center` (rad, default the middle of the arc) and `subaperture_span` (rad, default the whole arc), weighted by the block's `window` over the angle window.
     - R-FOC-60 WHERE `grid` is `ground` and the trajectory is straight THE SYSTEM SHALL sum each pixel over the exposure and window of R-FOC-39 and ignore `subaperture_center` and `subaperture_span`.
     - R-FOC-61 WHERE `grid` is `ground` THE SYSTEM SHALL lay the pixels on the columns u = −ĝ·(q − q₀) (ground range, positive away from the platform) and the rows v = ĉ·(q − q₀) (cross-range) of docs/theory/curved-trajectories.md eq. (18) at φ_c (−π/2 on the straight track), with q₀ the scene centre at the focus height, as processing data whose axes have the domain `ground`.
     - R-FOC-62 WHERE `grid` is `ground` THE SYSTEM SHALL space the pixels by `pixel_spacing` (m), by default a quarter of min(ρ_gr, ρ_cr) of docs/theory/curved-trajectories.md eq. (15) and (16), and on the straight track a quarter of min(ρ_gr, ρ_a).
     - R-FOC-63 WHERE `grid` is `ground` THE SYSTEM SHALL refer the image to the mean wavenumber of docs/theory/curved-trajectories.md eq. (21).
     - R-FOC-64, R-FOC-66 (the "no pulse" error), R-FOC-67, R-FOC-68 (as in the plan's Spec delta).
  2. `pulse_positions`: curved: `platform_track(η, trajectory.start_angle, platform.velocity, trajectory.radius, platform.altitude, climb, scene_ground_range=trajectory.radius)` with η = (azimuth.first_index + row) / azimuth.rate and `climb = helix_climb_rate(pitch, V, r)` for a helix, 0 for a circle; straight: (V η, 0, H). Track angle φ_n = `track_angle(η, ...)` (unwrapped).
  3. Grid: φ_c = `subaperture_center` or φ₀ + Δφ/2; Δφ_s = `subaperture_span` or Δφ (curved); straight φ_c = −π/2. q₀ = (0, r_c, z_f) curved, (0, G, z_f) straight. Δ = `pixel_spacing` or ¼ min(`arc_ground_range_resolution(B, ψ)`, `arc_cross_range_resolution(λ, ψ, Δφ_s)`) (straight: ¼ min(ρ_gr, ρ_a) with ρ_a the azimuth resolution the PTA already uses), ψ the depression from q₀ to the platform at φ_c (straight: atan2(H − z_f, G)). `AxisState("ground", rate=1/Δ, first_index=…, num_time=n, length=n)` on both axes (range ↔ columns u, azimuth ↔ rows v). Patches: per target, u_T = −ĝ·(T − q₀), v_T = ĉ·(T − q₀); the image spans the bounding box of all patches, zeros outside them; full: n = ⌈2 ρ_fp / Δ⌉ (ρ_fp from `placement_radius` as Plan A's raw data grid computes it) centred on q₀ (curved), the input footprint (straight). If n_rows · n_cols > `sample_limit` (when given), raise `ValueError(f"The ground image would hold {n_rows} x {n_cols} pixels; the limit is {sample_limit}. A pixel spacing of {Δ_fit:.3g} m fits.")` with Δ_fit = Δ · sqrt(n_rows n_cols / sample_limit) rounded up to 3 significant digits.
  4. Sum: for each tile of pixels (reuse `ROW_TILE`/`GROUP_COLUMNS` bounds), ranges R_nq = ‖p_n − q‖, samples by `sinc_interpolate_at` at `sample_index(two_way_delay(R), range.first_index, range.rate)`, `backprojection_sum(..., gain=1/azimuth.rate)` with weights w_n (curved: `subaperture_mask` then the block's window over the selected pulses in angle order; straight: the pixel's exposure and window as the zero-Doppler path computes them, from its along-track x and closest range). Raise `ValueError("The sub-aperture holds no pulse of the arc.")` when the mask is empty.
  5. k̄ = `mean_wavenumber(p[selected], q₀, w, λ)` once per image (straight: the exposure of q₀); apply `wavenumber_reference`. Attach `GroundGrid(origin=q₀, angle=φ_c, span=Δφ_s or None, focus_height=z_f, depression=ψ, mean_wavenumber=k̄, curved=…, window=(window, kaiser_beta, taylor_nbar, taylor_sidelobe_level))` and `pixels_summed`.
  6. `check_ground_parameters`: `ValueError` when (curved) `subaperture_center` outside [φ₀, φ₀ + Δφ] or `subaperture_span` > Δφ, or `focus_height >= min altitude − 10`. `ground_work`: patch pixels (per target, or the full n²) times the pulses in the sub-aperture (curved: count of the mask over all rows of the raw grid, rows = `data_rows`; straight: the exposure length in pulses).
- **Acceptance criteria**:
  - [ ] T5's stage tests of S1–S6 pass (slow included), except the assertions on PTA fields that T7 fills (`expected_*`, ground metrics), which still raise `NotImplementedError` from the PTA stub.
  - [ ] `tests/stages/test_backprojection.py` and `tests/pipelines/test_backprojection.py` pass unchanged.
- **Verify**: `cd <root>/api && uv run pytest tests/stages/test_backprojection.py tests/pipelines/test_backprojection.py tests/primitives/processing -q && uv run pytest tests/stages/test_backprojection_ground.py -q -k "full_region or helix"` → pass; `uv run ruff check && uv run ruff format --check && uv run lint-imports` → clean.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, T3 or T5, with any tool, Bash included.
  - Loosen a tolerance.
  - Change any zero-Doppler number or the block's zero-Doppler output axes.

### T7: Point-target analysis of ground images

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T6
- **Files**:
  - `<root>/api/src/sar_sim/stages/point_target_analysis_2d.py` (modify)
  - `<root>/api/src/sar_sim/render/views.py` (modify: `render_analysis` fills the new fields)
- **Instructions**:
  1. Requirements, verbatim:
     - R-PTA-53 WHERE the data have `ground` axes THE SYSTEM SHALL measure every scenario target around its expected cell (u, v) of its true (x, y), with the chip axes u and v in m and the ground-range and cross-range cuts along the chip's columns and rows.
     - R-PTA-54 WHERE the data have `ground` axes THE SYSTEM SHALL return the position error of each target as the peak position minus the expected position in u and v, in m.
     - R-PTA-55 WHERE the data have `ground` axes on a curved track THE SYSTEM SHALL return as the expected IRW and PSLR of each cut the IRW and PSLR of docs/theory/curved-trajectories.md eq. (22) evaluated on the chip's axis.
     - R-PTA-56 WHERE the data have `ground` axes on the straight track THE SYSTEM SHALL return as the expected resolutions the slant-range resolution divided by cos ψ and the azimuth resolution.
     - R-PTA-52 (modified) IF the trajectory is curved and the data do not have `ground` axes THEN THE SYSTEM SHALL report each target of a Point-target analysis with the per-target error "A curved trajectory needs Back-projection with grid = ground.".
  2. Replace the `NotImplementedError` branch: the expected cell of a target is (row, col) = `round(v_T · rate − first_index)`, `round(u_T · rate − first_index)` with u_T, v_T as in Conventions (target at its true (x, y), z ignored); then reuse `_analyse_target`'s search (±32 pixels), chip, FFT interpolation and metrics with the chip axes in metres directly (no `along_track_position`/`slant_range_of_delay`, no Doppler demodulation: the image is already at baseband). `expected_along_track`/`expected_range` hold v_T/u_T; errors are peak minus expected in v/u. The noise box logic is unchanged (pixels).
  3. Expected values: curved — rebuild the pulses of the sub-aperture as Back-projection did (`pulse_positions`, `track_angle`, `subaperture_mask` imported from `stages/backprojection.py`, φ_c and Δφ_s from `ground_grid`), their weights from `ground_grid.window` with the same window primitive Back-projection uses, ĝ_n from φ_n, ψ_n the depression from the target to each pulse, k̄ from `ground_grid.mean_wavenumber`; evaluate `expected_cut` along ĉ (azimuth cut, rows) and along −ĝ (range cut, columns; the sign does not change |A|) on the interpolated chip's axis relative to the expected position; IRW and PSLR by the same primitives as the measured cuts give `expected_irw_*` and `expected_pslr_*`. Straight — `expected_irw_range = slant_range_resolution / cos(ψ)`, `expected_irw_azimuth = azimuth_resolution`, PSLR null. Report `PointTargetAnalysisOut.grid = "ground"`; `range_resolution`/`azimuth_resolution` = ρ_gr and ρ_cr (eq. (15), (16)) on a curved track, the straight values above otherwise.
- **Acceptance criteria**:
  - [ ] All tests of `tests/stages/test_backprojection_ground.py` pass, slow included.
  - [ ] `tests/stages/test_point_target_analysis_2d.py` and `tests/routers/test_processing_curved.py` pass unchanged.
- **Verify**: `cd <root>/api && uv run pytest tests/stages/test_backprojection_ground.py tests/stages/test_point_target_analysis_2d.py tests/routers/test_processing_curved.py -q` → pass; ruff and lint-imports clean.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, T3 or T5.
  - Loosen a tolerance.

### T8: Router: ground checks (422) and the work cap

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T6
- **Files**:
  - `<root>/api/src/sar_sim/routers/processing.py` (modify)
- **Instructions**:
  1. Requirements, verbatim:
     - R-FOC-66 IF `subaperture_center` lies outside the arc, `subaperture_span` lies outside (0, Δφ], `pixel_spacing` lies outside [1e-4, 10] m, or `focus_height` lies outside ±1e4 m or at or above h − 10 m THEN THE SYSTEM SHALL return 422; IF the sub-aperture holds no pulse THEN THE SYSTEM SHALL end the node in `error`.
     - R-BG-88 WHEN the graph holds a Back-projection node with `grid` `ground` whose pixels times sub-aperture pulses exceed 2^27 THE SYSTEM SHALL return `mode` `background` with `background_reason` `long_backprojection`.
  2. Where the router validates the scenario before a run (where it already turns the target-placement `ValueError` into a 422), call `check_ground_parameters(platform, trajectory, subaperture_center=…, subaperture_span=…, focus_height=…)` (from `stages/backprojection.py`) for each `BackprojectionNode` with `grid == "ground"`, and turn its `ValueError` into the same 422 response. The field bounds are already enforced by the schema.
  3. In `_background_reason`, after the `samples` check and the `full_backprojection` check (unchanged order), add: any `BackprojectionNode` with `grid == "ground"` and `ground_work(extent.num_pulses (presummed rows), platform, antenna, chirp, targets, trajectory, region=…, patch_size=…, subaperture_center=…, subaperture_span=…, focus_height=…, pixel_spacing=…) > 2**27` → `"long_backprojection"`. Name the constant `GROUND_WORK_CAP = 2**27` at module level. Update the function's docstring.
- **Acceptance criteria**:
  - [ ] `tests/routers/test_processing_ground.py` passes.
  - [ ] `tests/routers` and `tests/background` pass unchanged otherwise.
- **Verify**: `cd <root>/api && uv run pytest tests/routers tests/background -q` → pass (except the catalog count tests named in T2 until T11); ruff and lint-imports clean.
- **Don't**:
  - Edit files not listed under Files.
  - Edit the test files written by T5.
  - Change the order or text of the existing background reasons.

### T9: Web: regenerate the types, tests and stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T7, T8
- **Files**:
  - `<root>/web/src/lib/api/openapi.json`, `<root>/web/src/lib/api/schema.d.ts` (regenerate)
  - `<root>/web/src/components/processing/axes.ts` (modify: stubs)
  - `<root>/web/src/components/processing/axes.test.ts` (create)
  - `<root>/web/src/lib/processing/blocks.ts` (modify: stub)
  - `<root>/web/src/lib/processing/blocks.test.ts` (modify: add cases)
  - `<root>/web/src/lib/processing/domains.ts` (modify: stub signature)
  - `<root>/web/src/lib/processing/domains.test.ts` (modify: add cases)
- **Instructions**:
  1. Regenerate with the command in Conventions; run it twice and check that the second run changes nothing.
  2. Stubs (each body `throw new Error("not implemented")`): in `axes.ts`, `groundAxisLabel(kind: "range" | "azimuth"): string` and `groundHeader(grid: GroundGridOut): string`; in `blocks.ts`, `visibleBackprojectionFields(params: Record<string, unknown>, curved: boolean): string[]`; in `domains.ts`, extend `domainMismatch(accepts, given)` to `domainMismatch(accepts: DomainsOut, given: DomainsOut, acceptsGround = false): string | null` and `applyProduces(produces, given)` to `applyProduces(produces, given, when?: { produces_when: ProducesWhenOut | null; params: Record<string, unknown> }): DomainsOut` (bodies still today's, so the new cases fail on assertions).
  3. Tests (Vitest, `import { describe, it, expect } from "vitest"`; cite R-PRC-84..86):
     - `axes.test.ts`: `axisScale({domain: "ground", start: -0.16, step: 0.0025, count: 128}, "range", 15)` → `{ scale: 1, label: "Ground range u (m)" }`; the same with `"azimuth"` → `{ scale: 1, label: "Cross-range v (m)" }`; `groundHeader({origin: [0, 300, 0], angle: Math.PI/2, span: 10*Math.PI/180, focus_height: 1, depression: 0.588, mean_wavenumber: [0, 334.4], curved: true, window: ["rectangular", 2.5, 4, 30]})` → `"φ_c = 90.0°, Δφ_s = 10.0°, z_f = 1.00 m"`; with `span: null` (straight) → `"φ_c = −90.0°, z_f = 0.00 m"` for angle −π/2 and focus 0. (S8.4)
     - `blocks.test.ts`: `visibleBackprojectionFields({grid: "ground"}, true)` contains `subaperture_center`, `subaperture_span`, `focus_height`, `pixel_spacing`; `(…, false)` contains only the last two of these four; `({grid: "zero_doppler"}, true)` contains none of the four. (S8.1–S8.3)
     - `domains.test.ts`: `domainMismatch({range: "time", azimuth: "time"}, {range: "ground", azimuth: "ground"})` → `"needs range time, got range ground; needs azimuth time, got azimuth ground"` (match the text format the existing tests pin); with `acceptsGround = true` → null; `applyProduces({range: null, azimuth: null}, {range: "time", azimuth: "time"}, {produces_when: {param: "grid", value: "ground", produces: {range: "ground", azimuth: "ground"}}, params: {grid: "ground"}})` → ground on both axes. (S7.1)
- **Acceptance criteria**:
  - [ ] `pnpm typecheck` passes; the new Vitest cases fail with "not implemented" or an assertion; the old ones pass.
- **Verify**: `cd <root>/web && pnpm typecheck && pnpm test` → typecheck clean; only the new cases fail.
- **Don't**:
  - Edit files not listed under Files.
  - Edit `schema.d.ts` by hand.

### T10: Web: ground form, labels, header, domains

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T9
- **Files**:
  - `<root>/web/src/components/processing/axes.ts`, `<root>/web/src/components/processing/figures.ts`, `<root>/web/src/components/processing/NodeDetails.tsx`, `<root>/web/src/components/processing/AnalysisView.tsx`, `<root>/web/src/components/processing/BlockParamsForm.tsx` (modify)
  - `<root>/web/src/lib/processing/blocks.ts`, `<root>/web/src/lib/processing/domains.ts` (modify)
  - any other web file that `pnpm typecheck` flags after T9's regeneration (list them in the report)
- **Instructions**:
  1. Requirements, verbatim:
     - R-PRC-84 THE SYSTEM SHALL show on the Back-projection form a `grid` select; with `ground`, the fields `focus_height` and `pixel_spacing` (blank = auto) and, on a curved track, `subaperture_center` and `subaperture_span` in degrees.
     - R-PRC-85 THE SYSTEM SHALL label a ground view "Ground range u (m)" and "Cross-range v (m)", draw row 0 at the top, and show the header "φ_c = …°, Δφ_s = …°, z_f = … m".
     - R-PRC-86 THE SYSTEM SHALL label the chip axes of a ground image "Ground range u − u₀ (m)" and "Cross-range v − v₀ (m)".
  2. `axes.ts`: `axisScale` returns `{scale: 1, label: groundAxisLabel(kind)}` for `domain === "ground"` (velocity ignored); implement `groundAxisLabel`, `groundHeader` (degrees with one decimal, metres with two; omit Δφ_s when `span` is null). `figures.ts`: chip and cut labels use the ground labels when `analysis.grid === "ground"`. `NodeDetails.tsx`: show `groundHeader(view.ground_grid)` above a ground view. `AnalysisView.tsx`: the ground labels and, when present, the expected IRW/PSLR next to the measured ones. Row 0 at the top is today's raster behaviour: do not flip.
  3. `blocks.ts`: `DEFAULT_PARAMS.backprojection` gains `grid: "zero_doppler"`, `focus_height: 0` (send `subaperture_center`, `subaperture_span`, `pixel_spacing` only when set); fields: a `grid` select (`zero_doppler` "Zero-Doppler", `ground` "Ground"); `subaperture_center` and `subaperture_span` in degrees (the form converts to rad), `focus_height` (m), `pixel_spacing` (m, blank = auto); implement `visibleBackprojectionFields` and use it in `BlockParamsForm.tsx` with the scenario's trajectory kind (curved = kind other than `straight`).
  4. `domains.ts`: implement `acceptsGround` and `produces_when` from the catalog's `BlockOut` and pass the node params where `applyProduces` is called.
- **Acceptance criteria**:
  - [ ] T9's tests pass; `pnpm lint && pnpm typecheck && pnpm test` pass.
- **Verify**: `cd <root>/web && pnpm lint && pnpm typecheck && pnpm test` → pass.
- **Don't**:
  - Edit files not listed under Files (except typecheck-flagged ones, reported).
  - Edit the test files written by T9.
  - Add a fetch effect (C-14).

### T11: Equation model: grid branch and ground nodes

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T7
- **Files**:
  - `<root>/api/src/sar_sim/model/lanes.py`, `<root>/api/src/sar_sim/model/nodes.py`, `<root>/api/src/sar_sim/model/chapters.py` (modify)
  - `<root>/api/tests/model/test_graph.py` (modify: add `test_backprojection_grid_branch`)
  - `<root>/api/tests/core/test_catalog.py`, `<root>/api/tests/core/test_evaluate.py`, `<root>/api/tests/model/test_coverage.py`, `<root>/api/tests/model/test_docs.py`, `<root>/api/tests/routers/test_catalog.py` (modify: count assertions only, derived by counting)
  - `<root>/docs/MODEL.md` (regenerate)
  - `<root>/web/src/lib/model/branches.ts` (modify: one line for the new branch, as `docs/spec/model.md` asks)
- **Instructions**:
  1. Requirement, verbatim: R-MDL-90 THE SYSTEM SHALL put the Back-projection grid in the graph as the branch `backprojection_grid` with the options `zero_doppler` and `ground`.
  2. Add the branch in `lanes.py` tied to `backprojection.grid` (a stage param since T5). Add one node per new primitive (`subaperture_mask`, `cut_directions`, `ground_image_grid`, `mean_wavenumber`, `wavenumber_reference`, `arc_ground_range_resolution`, `arc_cross_range_resolution` in lane `azimuth_processing` after `backprojection_sum`; `expected_cut` in lane `quality` with `stage="point_target_analysis_2d"`), tagged `backprojection_grid:ground`; place them in `chapters.py` next to the back-projection story. Write `test_backprojection_grid_branch`: `build_model()` has a branch `backprojection_grid` with options `("zero_doppler", "ground")` (S9.1).
  3. Regenerate `docs/MODEL.md` with the command `tests/model/test_docs.py` names; update the count assertions by counting the catalog, not by copying test output blindly (state each old → new count in the report).
- **Acceptance criteria**:
  - [ ] `uv run pytest tests/model tests/core tests/routers/test_catalog.py -q` passes; `NOT_YET_PLACED` unchanged (S9.2); `test_docs.py` passes (S9.3).
  - [ ] `cd <root>/web && pnpm test src/lib/model` passes.
- **Verify**: `cd <root>/api && uv run pytest tests/model tests/core tests/routers/test_catalog.py -q` → pass.
- **Don't**:
  - Edit files not listed under Files.
  - Remove or rename any existing node or branch.

### T12: Apply the spec delta, the decision record and the ignore line

- **Model**: haiku
- **Agent**: principia:executor-fast
- **Depends on**: T8, T10, T11
- **Files**:
  - `<root>/docs/spec/focusing.md`, `<root>/docs/spec/point-target-analysis.md`, `<root>/docs/spec/background.md`, `<root>/docs/spec/api.md`, `<root>/docs/spec/processing-canvas.md`, `<root>/docs/spec/model.md`, `<root>/docs/SPEC.md` (modify)
  - `<root>/docs/DECISIONS.md` (modify: append D-86)
  - `<root>/.gitignore` (modify)
  - `<root>/docs/changes/curved-trajectories-b/plan.md` (read: `## Spec delta`, `## Decision records`)
- **Instructions**:
  1. Apply every line of the plan's `## Spec delta` verbatim: each ADDED line into the place its block names; each MODIFIED line: replace the Was text with the Now text; the glossary line into `docs/SPEC.md` after the **Trajectory** entry.
  2. Append the D-86 entry of `## Decision records` verbatim at the end of `docs/DECISIONS.md`.
  3. Add the line `docs/circular/inputData.mat` to `.gitignore`.
- **Acceptance criteria**:
  - [ ] If a Was line is not found verbatim, stop with BLOCKED.
  - [ ] Closing step 1 greps print the counts stated.
- **Verify**: the greps of Closing step 1.
- **Don't**:
  - Reword any line.
  - Edit files not listed under Files.

## Execution waves

| Wave | Tasks (in parallel) | Gate before the next wave |
| --- | --- | --- |
| 1 | T1, T3 | reds valid (T1: NotImplementedError; T3: assertions); record both in `red.md` |
| 2 | T2, T4 | T1 tests pass; T3 tests pass except the four T4 lists; `uv run pytest -m "not slow"` shows only those and the catalog count tests |
| 3 | T5 | red valid (NotImplementedError / assertions / status mismatches, no collection error); T3's four tests now pass; record in `red.md` |
| 4 | T6 | T6's Verify; zero-Doppler tests unchanged |
| 5 | T7, T8 | `tests/stages/test_backprojection_ground.py` and `tests/routers/test_processing_ground.py` pass (slow included) |
| 6 | T9, T11 | T9: typecheck clean, new Vitest cases red (record in `red.md`); T11: `tests/model`, `tests/core` pass |
| 7 | T10 | `pnpm lint && pnpm typecheck && pnpm test` pass; full `uv run pytest` passes |
| 8 | T12 | Closing step 1 greps match |

Known exception between waves 2 and 6: the 8 new primitives register in the global catalog, so `tests/core/test_catalog.py`, `tests/core/test_evaluate.py::test_tryable_count`, `tests/model/test_coverage.py`, `tests/model/test_docs.py`, `tests/model/test_graph.py::TestBuildModel::test_primitives_placed` and `tests/routers/test_catalog.py` fail in a full run until T11. The gates of waves 2–5 accept exactly these failures.

## Final verification

- `cd <root>/api && uv run pytest` → all pass (slow included).
- `cd <root>/api && uv run ruff check && uv run ruff format --check && uv run lint-imports` → clean.
- `cd <root>/web && pnpm lint && pnpm typecheck && pnpm test` → pass.
- Automated stories: `cd <root>/api && uv run pytest tests/stages/test_backprojection_ground.py tests/routers/test_processing_ground.py tests/core/test_ground_domain.py tests/schemas/test_backprojection_compat.py tests/background/test_store.py tests/primitives/processing/test_ground_backprojection.py tests/primitives/quality/test_ground_response.py tests/model` → pass; `cd <root>/web && pnpm test src/components/processing/axes.test.ts src/lib/processing` → pass.
- Manual checklist (the orchestrator shows it to the user and waits for "ok" on every line):
  - [ ] S8: with `./dev.sh` running and a circular scenario (the orchestrator gives the scenario JSON to paste, since plan C's UI does not exist yet), place Raw data → Range correlation → Back-projection → Point-target analysis; set Back-projection's grid to Ground and a 10° sub-aperture: the form shows the four ground fields; the view is labelled "Ground range u (m)" / "Cross-range v (m)" with the header; the PTA chip is labelled in u − u₀ / v − v₀ and shows the expected IRW/PSLR; switch the scenario to straight: the sub-aperture fields disappear.

## Closing

1. Spec applied: `grep -cE '^- \*\*R-FOC-(5[7-9]|6[0-9])\*\*' docs/spec/focusing.md` → 13; `grep -cE '^- \*\*R-PTA-5[3-6]\*\*' docs/spec/point-target-analysis.md` → 4; `grep -cE '^- \*\*R-BG-8[89]\*\*' docs/spec/background.md` → 2; `grep -c '^- \*\*R-API-30\*\*' docs/spec/api.md` → 1; `grep -cE '^- \*\*R-PRC-8[4-6]\*\*' docs/spec/processing-canvas.md` → 3; `grep -c '^- \*\*R-MDL-90\*\*' docs/spec/model.md` → 1; `grep -cE 'WHERE .grid. is .zero_doppler.' docs/spec/focusing.md` → 3; `grep -cF 'and the data do not have' docs/spec/point-target-analysis.md` → 1; `grep -c '^- \*\*Ground image\*\*' docs/SPEC.md` → 1.
2. Delta coverage: `grep -rnwE 'R-FOC-(39|42|43|45|5[6-9]|6[0-9])|R-PTA-5[2-6]|R-BG-8[89]|R-API-30|R-MDL-90' api/tests` and `grep -rnwE 'R-PRC-8[4-6]' web/src` → at least one hit per ID; then `cd api && uv run pytest` passes.
3. Frozen tests unchanged: `grep '^sha256: ' docs/changes/curved-trajectories-b/red.md | sed 's/^sha256: //' | sha256sum -c --quiet` → exit 0, no output. Then the manual checklist of `## Final verification`: the user answers ok on every line.
4. Decision records present: `grep -c '^## D-86:' docs/DECISIONS.md` → 1.
5. Set `status: done` in this file, then `mkdir -p docs/changes/archive && mv docs/changes/curved-trajectories-b docs/changes/archive/2026-11-26-curved-trajectories-b` (use the actual date of closing in the folder name and in D-86's Refs).
6. Commit per C-07/C-09: post the block of `## Commit` for the user after their check.

## Commit

```bash
git add .gitignore docs/theory/curved-trajectories.md docs/spec/focusing.md docs/spec/point-target-analysis.md docs/spec/background.md docs/spec/api.md docs/spec/processing-canvas.md docs/spec/model.md docs/SPEC.md docs/DECISIONS.md docs/MODEL.md docs/changes/archive/2026-11-26-curved-trajectories-b api/src/sar_sim/primitives/processing/ground_backprojection.py api/src/sar_sim/primitives/quality/ground_response.py api/src/sar_sim/primitives/processing/backprojection.py api/src/sar_sim/core/blocks.py api/src/sar_sim/core/graph.py api/src/sar_sim/core/pipelines.py api/src/sar_sim/core/catalog.py api/src/sar_sim/stages/backprojection.py api/src/sar_sim/stages/point_target_analysis_2d.py api/src/sar_sim/schemas/processing.py api/src/sar_sim/schemas/catalog.py api/src/sar_sim/render/views.py api/src/sar_sim/background/store.py api/src/sar_sim/background/worker.py api/src/sar_sim/routers/processing.py api/src/sar_sim/routers/catalog.py api/src/sar_sim/model/lanes.py api/src/sar_sim/model/nodes.py api/src/sar_sim/model/chapters.py api/tests/primitives/processing/test_ground_backprojection.py api/tests/primitives/quality/test_ground_response.py api/tests/core/test_ground_domain.py api/tests/schemas/test_backprojection_compat.py api/tests/background/test_store.py api/tests/stages/test_backprojection_ground.py api/tests/stages/test_backprojection.py api/tests/routers/test_processing_ground.py api/tests/model/test_graph.py api/tests/core/test_catalog.py api/tests/core/test_evaluate.py api/tests/model/test_coverage.py api/tests/model/test_docs.py api/tests/routers/test_catalog.py web/src/lib/api/openapi.json web/src/lib/api/schema.d.ts web/src/lib/processing/blocks.ts web/src/lib/processing/blocks.test.ts web/src/lib/processing/domains.ts web/src/lib/processing/domains.test.ts web/src/lib/model/branches.ts web/src/components/processing/axes.ts web/src/components/processing/axes.test.ts web/src/components/processing/figures.ts web/src/components/processing/NodeDetails.tsx web/src/components/processing/AnalysisView.tsx web/src/components/processing/BlockParamsForm.tsx
git commit -F - <<'EOF'
feat(processing): focus curved tracks with ground back-projection

Back-projection gains grid = ground on every track: pixels on the
ground-range and cross-range axes of a sub-aperture at a focus height,
summed with exact ranges, gain 1/PRF and the block window over the track
angle, and referred to the mean wavenumber so the chip is at baseband.
A new ground axis domain carries the image; only the 2D point-target
analysis reads it, measuring the cuts against the expected IRW and PSLR
of the first-order response (J0 on a full circle). Long sums run as
background jobs; existing Back-projection keys are unchanged.

Refs: R-FOC-39, R-FOC-42, R-FOC-43, R-FOC-45, R-FOC-56..69,
R-PTA-52..56, R-BG-88, R-BG-89, R-API-30, R-PRC-84..86, R-MDL-90, D-86
EOF
```
The orchestrator adds the typecheck-flagged web files T10 reports and any count-test file T11 touched to the `git add` line before posting it.

## Execution log

Orchestrator notes. A new session resumes from here.

- Wave 1 (T1, T3): reds valid, recorded in `red.md`.
- T1: `arc_ground_range_resolution` is registered as `arc_ground_range_resolution` (a primitive `arc_ground_range_resolution` already exists in `primitives/geometry/swath.py`); the Python function keeps the plan's name. T11 uses the registered name for the model node.
- T1: S2.6 atol changed to 1e-2 rad/m with the user's ok (recorded in `red.md`).
- T3: `test_ground_refused_by_time_block` and `test_graph_order_flags_block_after_ground` use `azimuth_correlation` (accepts time/time) instead of Azimuth FFT (which accepts range None). `tests/routers/test_processing.py::TestSchemaMatchesRegistry::test_fields_match_function_parameters` fails until T5 adds the new parameters to `backprojection(...)`.
- T2: ρ_cr(2π) on CD corrected 0.00938291 → 0.00938296 m and S2.2 auto spacing 2.34573 → 2.34574 mm (planner's arithmetic slip; Wolfram λ/(4 cos ψ) = 0.009382960758; user's ok). `subaperture_mask` shifts both edges by EDGE_TOLERANCE = 1e-9 rad against float round-off (accepted).
- T4: `core/pipelines.py` unchanged (pipelines have no params); the router passes `NodeSpec.params` to `track_warning`; the graph function is `order_graph`.
- T2 gate: the function `arc_ground_range_resolution` of `ground_response.py` renamed `arc_ground_range_resolution` (the registered name must equal the function name); T1's test import updated (red.md changed line). Every later task uses `arc_ground_range_resolution`.
- Wave 2 gate: `pytest -m "not slow"` 14 failures = T3's four flag tests, the catalog count tests, `test_fields_match_function_parameters`; ruff, format, lint-imports clean.
- Wave 3 (T5): red valid (12 failed: 8 stage tests NotImplementedError, 3 router tests NotImplementedError, `test_downstream_domain_error` 422/200), recorded. `trajectory`, `chirp`, `sample_limit` are positional-or-keyword in scenario order (required by `test_groups_lead_the_block_signature`). T7 must add the four `expected_*` fields to the `TargetQuality` dataclass. S3.3 reads `ground_grid.mean_wavenumber` as the world (x, y) vector.
- S7.1 / R-FOC-69 changed with the user's ok: a block after a ground image is refused with 422 and the domain-mismatch text (the existing behaviour of every mismatch); the orchestrator rewrote `test_downstream_domain_error` accordingly (passes now, a regression guard).
- T11 runs beside T6 (its inputs, the stage params and primitive lists, landed in T5).
- Wave 4 (T6, T11): T6 green on its Verify; the 4 ground stage tests left fail only on the PTA stub (T7). T6 sums pulses in blocks of 2^20 pulse-pixels; straight-track weights from `evaluate_window(window, offset / L, 1.0)`; `ground_work` straight overcounts by the presum factor and estimates a full straight image from the elevation-beam swath; `pulse_positions` adds `row_offset`; the window SNR loss is not added on the ground grid. T11: 8 nodes, 24 edges, branch `backprojection_grid`; counts 158→166 primitives, 192→200 nodes, 542→566 edges; `tests/model tests/core tests/routers/test_catalog.py` 303 passed. Orchestrator fixed the `GroundGrid.mean_wavenumber` comment to "(x, y) in the scene frame".
- Wave 5 (T7, T8): green. T7 calls the trajectory primitives directly instead of importing `pulse_positions` (an import cycle with `backprojection.py`, which imports `target_cell` from the analysis); the expected curved cuts assume pulses at n / PRF over the whole arc (partial rows or presum would shift them slightly; untested). T8 also checks the ground nodes in `start_job`. S1's analysis call uses `chip_size=64` (user's ok, red.md changed line). Gate: ground stage and router tests 15 passed; ruff clean.
- Wave 6 (T9): red valid (10 new Vitest cases fail, 330 pass), recorded. Typecheck has 7 errors from the regenerated nullable fields (flow.ts, blocks.ts, graph.ts, useProcessingRun.ts, src/test/catalog.ts); T10 fixes them and may update the pre-existing block-defaults and block-tables tests in `blocks.test.ts` outside T9's new cases (report each).
- Full suite after wave 5: one failure, `tests/stages/test_real_data_ers1.py::test_backprojection_matches_rda` (its scene dict lacked the new scenario keys `trajectory`, `sample_limit` of Back-projection); the orchestrator added both (None) to its `_scene()` — add the file to `## Commit`.
- Wave 7 (T10): green (lint, typecheck, 340 Vitest). Extra web files: `flow.ts`, `useProcessingRun.ts` (cast to ProcessingOut: openapi-fetch reads GroundGridOut tuples as number[]), `src/test/catalog.ts`, `src/lib/processing/request.ts` (null params omitted). Pre-existing `blocks.test.ts` case "gives back-projection its defaults" updated. The web scenario has no trajectory until plan C, so `BlockParamsForm`'s `trajectoryKind` is not passed yet and the sub-aperture fields never show in the app (covered by Vitest); the S8 manual check runs on the straight track.
- Wave 8 (T12): spec delta, glossary, D-86 and `.gitignore` applied; Closing step 1 greps match. Closing step 2: R-FOC-39/42/43 had no citing test; the orchestrator added comment citations in `api/tests/stages/test_backprojection.py`. Step 3 hashes intact (T10's update of the pre-existing defaults case in `blocks.test.ts` recorded as changed). Final verification (automated): `uv run pytest` 2375 passed; ruff, format, lint-imports clean; web lint, typecheck, 340 Vitest pass. `core/pipelines.py` unchanged (drop it from `## Commit`). Waiting for the user's manual check (S8).
- User's manual check (S8): ok (2026-11-27). Closing steps 4–6 run; archived as `docs/changes/archive/2026-11-27-curved-trajectories-b/`.
