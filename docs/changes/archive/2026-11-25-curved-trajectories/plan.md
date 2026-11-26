---
status: done
slug: curved-trajectories
created: 2026-11-25
lane: feature
mode: sdd
extras: [web-research, paper-search]
areas: [RAW, API, TGT, LNK, FOC, PRC, PTA, MDL]
constitution: v1.0
---

# Plan: Circular and helical trajectories, plan A (trajectory and echo)

## Context

The simulator only flies a straight track, so circular SAR (CSAR) and helical tracks, their J0 response, the height-defocus ring and the methods that focus them cannot be studied. This is plan A of three (A trajectory and echo, B Back-projection on a ground grid with Point-target analysis, C Scene UI and presets), one commit each. Plan A adds an optional `trajectory` to the scenario (straight, circular, helical; beam steered at the scene centre), simulates the raw echo with the exact range from one platform position per pulse and targets with a height, keeps every straight-track result and cache key unchanged, and lets the straight-track focusing blocks run on a curved track with an amber warning so their failure is visible. The equations are in `docs/theory/curved-trajectories.md` (Approved 2026-11-25).

## Review

### Assumptions

- A1 [high]: On a curved trajectory the engine replaces `platform` by a straight-equivalent platform (squint 0, look angle `atan(r_c / h_mid)`, so `G = r_c`) for every block, because the straight-track blocks then compute a well-defined mismatch (f_etac = 0 Hz, R_0 per bin, scene-centre R_0 = R_c) without new code paths. Tasks: T4, T6. Instead: pass the trajectory to each straight-track block and branch inside it.
- A2 [high]: `RawTargetOut.zero_doppler_time`, `beam_center_time`, `illumination_start`, `illumination_end` and `RawDataGridOut.flight_start`, `flight_stop`, `auto_flight_start`, `auto_flight_stop` become nullable (null on a curved trajectory), and `RawDataGridOut` gains `placement_radius`, `doppler_bandwidth`, `prf_below_doppler_bandwidth` (null on a straight track); `NodeResultOut` gains `warning`. Public API change, so the web types are regenerated and the web reads them null-safe. Tasks: T4, T6, T9. Instead: fill the curved case with sentinel numbers.
- A3: `PointTarget` gains `height` (m, default 0, bounds ±1e4) and `RawDataParams` gains `trajectory` (default None); a wrap serializer on `RawDataParams` drops `trajectory` when None and `height` when 0, so every dump, hash and cache key of a straight request stays byte-identical. Tasks: T3, T4. Instead: accept a one-time invalidation of every cached and stored node.
- A4: Trajectory bounds: radius [10, 1e6] m, start angle [-2π, 2π] rad, arc span (0, 20π] rad (up to 10 turns), pitch (0, 1e4] m and only with `helical`, because they keep (1)–(5) defined and the data finite. Tasks: T3, T4. Instead: other bounds.
- A5: The new primitives live in a new module `api/src/sar_sim/primitives/geometry/trajectory.py` (primitives layer, no new import-linter layer). Tasks: T1, T2. Instead: spread them over `acquisition.py` and `echo/antenna.py`.

### Files touched

- `api/src/sar_sim/primitives/geometry/`: new `trajectory.py`. The equations (1)–(10), (19), (20) as primitives (A5)
- `api/src/sar_sim/core/`: `scenario.py` (Trajectory, PointTarget.height), `blocks.py` (`straight_track` flag) (A1, A3)
- `api/src/sar_sim/schemas/`: `raw_data.py`, `processing.py`, `link_budget.py` (A2, A3)
- `api/src/sar_sim/stages/`: `raw_data.py`, `link_budget.py`, `point_target_analysis_2d.py`, and the `straight_track=True` flag on `rcmc.py`, `azimuth_compression.py`, `squint_correction.py`, `azimuth_correlation.py`, `backprojection.py`
- `api/src/sar_sim/routers/`: `processing.py`, `stages.py`; `api/src/sar_sim/background/worker.py` (warning and equivalent platform in jobs)
- `api/src/sar_sim/model/`: `lanes.py`, `nodes.py`, `notes.py`; `docs/MODEL.md` (generated)
- `api/tests/`: new `primitives/geometry/test_trajectory.py`, `primitives/echo/test_steered_beam.py`, `stages/test_raw_data_curved.py`, `routers/test_processing_curved.py`, `schemas/test_trajectory_compat.py`; additions to `stages/test_raw_data.py`, `stages/test_link_budget.py`, `model/test_graph.py`
- `web/src/lib/api/`: `openapi.json`, `schema.d.ts` (regenerated); `web/src/lib/model/branches.ts` (+ test); `web/src/components/processing/`: `BlockNode.tsx`, `NodeDetails.tsx`, `TargetsTable.tsx`; any web file the regenerated nullable fields break (A2)
- `docs/spec/`, `docs/DECISIONS.md`, `docs/theory/raw-echo.md`, `docs/theory/scene-geometry.md` (height `z`, edited during the interview)

### Risks

- Cache keys: a straight request must hash exactly as before; a stray `"trajectory": null` or `"height": 0.0` in a dump re-keys every LRU entry and orphans every stored background node. Mitigation: T3's S4 tests pin the dump string itself, not a recomputed key.
- Memory: a curved echo has every target on every pulse (no main-lobe window), so a full circle costs `N_pulses × N_targets` range lines. Mitigation: the existing live and background caps still apply to the output matrix; tests use the CD scenario (about 1.5e7 samples, under 2^24).
- Riskiest task: T6 Raw data on a curved trajectory, because `raw_data_grid`, `raw_data` and `raw_data_source` (about 600 lines) assume one contiguous main-lobe window per target, and the curved path must not change any straight-track number.

## User stories

Common scenario "circular drone" (CD): carrier 9.6 GHz (λ = 0.0312284 m), ideal aperture L_a = W_a = 0.1 m (`sinc2`), pulse T = 2 µs, K = 50 MHz/µs (B = 100 MHz), f_s = 120 MHz, PRF 400 Hz, V_r = 15 m/s, H = 200 m, trajectory `circular` with radius 300 m, start angle 0, arc span 2π, normalized radiometry, no noise, presum 1. Helical drone (HD): the same with trajectory `helical`, arc span 6π (3 turns), pitch 20 m. Derived (docs/theory/curved-trajectories.md): ω = 0.05 rad/s, ψ = 33.6901°, R_c = 360.5551 m, θ_3dB = 0.276683 rad, ρ_fp = 44.8918 m, B_D = 239.22 Hz.

### S1: A circular track gives the exact range history

Given the CD scenario with a target at the scene centre, when the raw data grid and the Raw data block run, then the platform fires one pulse every 1/PRF over one turn and the echo of every pulse sits at the constant range R_c.
Validation: automated `api/tests/stages/test_raw_data_curved.py::test_circle_centre_target_range_is_constant`, `::test_circle_pulse_count`, `::test_off_centre_target_range_span`
Refs: R-RAW-54, R-RAW-56, R-RAW-57, R-RAW-64, R-API-05

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 | CD, `raw_data_grid` pulses | 50 266 (n = 0 … 50 265) | analytic: eq. (5), ⌊2π/0.05 · 400⌋ + 1 | exact |
| S1.2 | CD, centre target `(0, 0, 0)`, range of every pulse | 360.5551 m | analytic: eq. (6) = eq. (8) | rtol 1e-9 |
| S1.3 | CD, target at Δx = 15 m, min and max range over the turn | 348.1738 m and 373.1287 m | analytic: eq. (6), √(285² + 200²), √(315² + 200²) | rtol 1e-6 |
| S1.4 | CD, centre target, carrier phase of the echo peak at pulses 0 and 25 133 | equal | property: constant range ⇒ constant phase | atol 1e-6 rad |
| S1.5 | CD, `raw_data_grid`: `flight_start`, centre target `zero_doppler_time`, `aperture_fraction`, `closest_range` | null, null, 1, 360.5551 m | analytic: R-RAW-64, eq. (8) | rtol 1e-9 |

### S2: A helix climbs by its pitch every turn

Given the HD scenario with a target at the scene centre, when the raw data grid runs, then the pulses cover three turns and the platform altitude grows linearly from 200 m by 20 m per turn.
Validation: automated `api/tests/primitives/geometry/test_trajectory.py::test_helix_altitude`, `api/tests/stages/test_raw_data_curved.py::test_helix_pulse_count`
Refs: R-RAW-54, R-RAW-55, R-RAW-56

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 | HD, `raw_data_grid` pulses | 150 797 | analytic: eq. (5), ⌊6π/0.05 · 400⌋ + 1 | exact |
| S2.2 | HD, altitude after one turn (η = 2π/ω) | 220 m | analytic: eq. (3)–(4) | rtol 1e-12 |
| S2.3 | HD, altitude at the last pulse | 259.9998220 m | analytic: 200 + v_z · 150 796/400 | rtol 1e-9 |
| S2.4 | HD, centre target range at η | √(300² + h(η)²) | analytic: eq. (6) | rtol 1e-9 |

### S3: The beam stays on the scene centre

Given the CD scenario, when the Raw data block runs, then a target at the centre gets the full two-way beam weight on every pulse, a target inside the placement disc is simulated, and one outside it is refused.
Validation: automated `api/tests/primitives/echo/test_steered_beam.py::test_centre_target_on_boresight`, `api/tests/routers/test_processing_curved.py::test_target_outside_placement_disc_is_422`
Refs: R-RAW-58, R-RAW-59, R-RAW-60, R-RAW-62, R-RAW-63

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 | CD, centre target, θ_az and θ_el at any pulse | 0 and 0 | analytic: eq. (9) | atol 1e-12 rad |
| S3.2 | CD, centre target, two-way weight at any pulse | 1 | analytic: pattern at (0, 0) | rtol 1e-12 |
| S3.3 | CD, `raw_data_grid` `placement_radius` and `doppler_bandwidth` | 44.8918 m and 239.22 Hz | analytic: eq. (19), eq. (20) | rtol 1e-4 |
| S3.4 | CD, target at Δx = 44 m | simulated (200) | analytic: 44 < 44.8918 | — |
| S3.5 | CD, target at Δx = 46 m | 422, message names the placement radius | analytic: 46 > 44.8918 | — |
| S3.6 | CD with PRF 200 Hz | `prf_below_doppler_bandwidth` true | analytic: 200 < 239.22 | — |
| S3.7 | CD with kind `helical` and no pitch; CD (`circular`) with pitch 20 m | 422 each | analytic: R-RAW-60 | — |

### S4: The straight track is unchanged

Given any request without a trajectory (or with `trajectory: {kind: "straight"}`), when it runs, then its scenario key and every result are exactly those of today.
Validation: automated `api/tests/schemas/test_trajectory_compat.py::test_straight_scenario_key_unchanged`, and the full existing suite (`uv run pytest`)
Refs: R-API-05, R-API-29, R-RAW-02, R-RAW-17, R-RAW-65

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 | default scenario JSON without `trajectory` | `scenario_key` equals the sha256 of the same JSON dumped before this change (no `trajectory` key in the dump) | property: the field is excluded when null | exact |
| S4.2 | same with `trajectory: null` and with `{kind: "straight"}` | the same key as S4.1 | property | exact |
| S4.4 | default straight scene, target Δy = +7000 m (beyond the far edge, +6345.4 m) | 422 | analytic: R-RAW-65 (today's behaviour) | — |
| S4.3 | existing pinned tests (`test_raw_data.py`, `test_scene_geometry.py`, `test_backprojection.py`, `test_rda.py`, presets) | pass unchanged | property: no straight-track behaviour changed | as pinned |

### S5: A raised target on the straight track

Given the default straight scenario with the centre target raised by z = 100 m, when the raw data grid runs, then its closest-approach range uses the height above the target.
Validation: automated `api/tests/stages/test_raw_data.py::test_raised_target_closest_range`
Refs: R-TGT-01, R-RAW-61

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 | default scene, target z = 0, `closest_range` | 29 957.443 m | analytic: raw-echo.md eq. (1) (unchanged) | rtol 1e-9 |
| S5.2 | default scene, target z = 100 m, `closest_range` | 29 924.211 m | analytic: √(9900² + 28 239.129²) | rtol 1e-9 |
| S5.3 | CD, target z = 191 m (h − z = 9 m) | 422 | analytic: \|z\| ≥ h − 10 m | — |

### S6: Straight-track blocks run on a circle and say so

Given the CD scenario and a graph Raw data → RDA group → Point-target analysis, when it runs, then RCMC, Azimuth matched filter, Squint correction and Azimuth correlation (and Back-projection, until its ground grid exists) end `done` with the amber warning, and the Point-target analysis reports that a curved track needs the ground grid.
Validation: automated `api/tests/routers/test_processing_curved.py::test_rda_blocks_warn_on_curved_track`, `::test_pta_on_curved_track_reports`; manual: open a CD graph on the canvas (built by hand from the API body in the plan) and see the amber warning on the cards.
Refs: R-FOC-56, R-PRC-83, R-PTA-52

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 | CD + default RDA graph | RCMC and Azimuth matched filter `done`, `warning` = "Assumes a straight track; on a circular or helical trajectory the result shows the model mismatch." | user: agreed text | exact text |
| S6.2 | same, Range FFT / Range matched filter / Range IFFT / Azimuth FFT / IFFT | `done`, `warning` null | property: trajectory-free blocks | — |
| S6.3 | same, Point-target analysis | per-target error "A curved trajectory needs Back-projection with grid = ground." | user: agreed behaviour | exact text |
| S6.4 | default straight scenario, same graph | every `warning` null | property | — |

### S7: Link budget on a curved track

Given the CD scenario in the radar-equation radiometry, when `link_budget` runs, then the reference range is the slant range to the centre and the azimuth gain counts the pulses of the arc.
Validation: automated `api/tests/stages/test_link_budget.py::test_curved_reference_range_and_gain`
Refs: R-LNK-37, R-LNK-38

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S7.1 | CD, `link_budget` `beam_center_range` | 360.5551 m | analytic: eq. (8) | rtol 1e-9 |
| S7.2 | CD, `azimuth_gain` N_a | 50 266 | analytic: S1.1 | exact |
| S7.3 | CD in radar_equation, centre target `received_power` in `raw_data_grid` | the `received_power` of `link_budget` for the same scenario with rcs 10 m² | property: same range R_c and weight 1 (R-LNK-38) | rtol 1e-9 |

### S8: Presum on a circle

Given the CD scenario with presum k = 2, when the Raw data block runs, then the output has every second pulse and the centre target keeps its amplitude, because the filter is centred on 0 Hz.
Validation: automated `api/tests/stages/test_raw_data_curved.py::test_presum_centred_on_zero_doppler`
Refs: R-RAW-42

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S8.1 | CD, k = 2, output pulses | ⌈50 266/2⌉ = 25 133 | analytic: R-RAW-44 | exact |
| S8.2 | CD, k = 2, centre target peak magnitude over k = 1 | 1 | property: unit gain at 0 Hz (R-RAW-43) | rtol 1e-3 |

### S9: The equation model shows the trajectory

Given the catalog, when `/catalog` `model` is built, then it has a `trajectory` branch (straight, circular, helical) and every new trajectory primitive is a node.
Validation: automated `api/tests/model/test_coverage.py` (existing), `api/tests/model/test_graph.py::test_trajectory_branch`, `web/src/lib/model/branches.test.ts` (trajectory case)
Refs: R-MDL-17, R-MDL-89

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S9.1 | `build_model()` branches | contains `trajectory` with options `straight`, `circular`, `helical` | user: agreed | exact |
| S9.2 | coverage test | passes, `NOT_YET_PLACED` unchanged | property | — |
| S9.3 | `docs/MODEL.md` | regenerated; `test_docs.py` passes | property | — |

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 1 | Scope | Circle and helix echoes, targets with a height z, 2-D ground image at a focus height; 3-D voxel imaging later | shows the CSAR effects (J0 cone, height ring) while keeping 2-D views | interview Q1 |
| 2 | Antenna pointing | Beam steered at the scene centre (circular spotlight) | the standard CSAR mode; full 360° aperture for targets near the centre | Q2, theory eq. (7) |
| 3 | Real circular data | Out of this change; the trajectory is one platform position per pulse so it can plug in later | user will get the data later | Q3 |
| 4 | Trajectory parameters | kind straight/circular/helical, radius r_c, start angle φ0, arc span Δφ, pitch P; altitude, speed, PRF reused | pitch is the quantity the helix literature reasons with | Q4 |
| 5 | Focusing block | One Back-projection block with `grid = zero_doppler | ground` (plan B), not a second block | it is one algorithm; only the track and the pixels differ | Q5 |
| 6 | Straight-track blocks on a curved track | Run with a straight-equivalent platform and an amber warning, not refused | the user sees the mismatch and studies why | Q6 |
| 7 | Point-target analysis on ground images | true (x, y) expected position, cuts along ground range and cross-range of φ_c, J0 PSLR expected (plan B) | the response rotates with the sub-aperture | Q7 |
| 8 | Target height and placement | height z on every target, exact range on all tracks; placement disc on curved tracks | one geometry for all tracks | Q8, eq. (19) |
| 9 | Default scenarios | circular and helical drone presets that run live (plan C) | a full airborne circle is ~10^8 samples | Q9 |
| 10 | Small points | 3D view and map draw the track; link budget R_c and N_a = arc pulses; presum at 0 Hz; stop-and-go; flight interval straight only; model branch; hash unchanged for straight; scenario key v10 (plan C); three plans | each the obvious default | Q10 |
| 11 | Theory choices | anticlockwise only; ground gain 1/PRF; pixel spacing ¼ min(ρ_gr, ρ_cr); placement margin 0.9; PRF check is an amber note | user picked the recommendations | theory Choices 1–5 |

## Out of scope

- Real circular flight data and measured per-pulse tracks in the data-set format, because the user will get the data later.
- Back-projection `grid = ground`, Point-target analysis on ground images: plan B.
- Scene UI (trajectory selector, track in the 3D view and map, height column), presets and the scenario key `v10`: plan C.
- 3-D voxel imaging and helix height resolution, because the app's views are 2-D (a later change).
- Polar format and fast factorized back-projection, because they are later blocks to compare against Back-projection.
- Arc-aware RCMC or azimuth filters, FMCW and non-stop-and-go echoes, clockwise flight, anisotropic targets, motion errors and compensation, electronic beam-steering limits.

## Areas touched

| Area | Prefix | File | Why |
| --- | --- | --- | --- |
| Raw data | RAW | `docs/spec/raw-data.md` | curved track, steered beam, placement, height |
| API and state | API | `docs/spec/api.md` | `trajectory` field, unchanged hash |
| Targets and flight | TGT | `docs/spec/targets.md` | target height |
| Link budget | LNK | `docs/spec/link-budget.md` | R_c and N_a on a curved track |
| Focusing algorithms | FOC | `docs/spec/focusing.md` | straight-track blocks with a warning |
| Processing canvas | PRC | `docs/spec/processing-canvas.md` | node warning |
| Point-target analysis | PTA | `docs/spec/point-target-analysis.md` | curved track reported |
| Equation model | MDL | `docs/spec/model.md` | trajectory branch |

## Constitution check

| Principle | Level | Applies because | Result |
| --- | --- | --- | --- |
| C-01 | MUST | new code, messages and docs | pass: English only |
| C-02, C-05, C-06 | MUST | behaviour change | pass: grilled, planned, approval asked |
| C-07, C-08, C-09, C-10 | MUST | the change ends in a commit | pass: one commit block posted by the orchestrator after the user's check, no co-author |
| C-11 | MUST | new primitives | pass: one equation each, LaTeX and legend in metadata, `primitive-function` skill |
| C-12 | MUST | new module in `primitives/geometry/` | pass: primitives layer, imports only `core` |
| C-13 | MUST | API returns change | pass: SI, JSON only, web types regenerated (T10) |
| C-14 | MUST | web reads new fields | pass: no new fetch hook |
| C-16 | MUST | `web/src/lib/model/branches.ts` changes | pass: test in `branches.test.ts` (T10) |
| C-17 | MUST | curved echo tests may take ≥ 1 s | pass: such tests carry `@pytest.mark.slow` |
| C-18 | MUST | plan done-when | pass: Final verification runs full pytest, lint-imports and pnpm test |
| C-19 | MUST | new computed quantities | pass: `docs/theory/curved-trajectories.md` Approved 2026-11-25 |

## Spec delta

Area: RAW (`docs/spec/raw-data.md`)
### ADDED
(new group `### Curved trajectories` at the end of `## Requirements`)
- **R-RAW-54** WHERE the trajectory is `circular` or `helical` THE SYSTEM SHALL place the platform at pulse n at the position of docs/theory/curved-trajectories.md eq. (2), with the track angle of docs/theory/curved-trajectories.md eq. (1) and the altitude of docs/theory/curved-trajectories.md eq. (3), around the scene centre (0, G).
- **R-RAW-55** WHERE the trajectory is `helical` THE SYSTEM SHALL climb at the vertical speed of docs/theory/curved-trajectories.md eq. (4) from the pitch `P` (m per turn).
- **R-RAW-56** WHERE the trajectory is curved THE SYSTEM SHALL fire the pulses `n/PRF` of docs/theory/curved-trajectories.md eq. (5) over the arc span and simulate every target on every pulse.
- **R-RAW-57** WHERE the trajectory is curved THE SYSTEM SHALL evaluate the range history of each target as in docs/theory/curved-trajectories.md eq. (6), including its height `z`.
- **R-RAW-58** WHERE the trajectory is curved THE SYSTEM SHALL steer the beam at the scene centre as in docs/theory/curved-trajectories.md eq. (7) and weight each pulse of a target by the two-way pattern at the beam angles of docs/theory/curved-trajectories.md eq. (9).
- **R-RAW-59** IF the trajectory is curved and a target lies farther from the scene centre than the placement radius of docs/theory/curved-trajectories.md eq. (19) THEN THE SYSTEM SHALL return 422 with a message that names the placement radius in m.
- **R-RAW-60** IF a trajectory has a radius outside [10, 1e6] m, a start angle outside [-2π, 2π] rad, an arc span outside (0, 20π] rad, a pitch outside (0, 1e4] m, a pitch with a kind other than `helical`, or the kind `helical` without a pitch THEN THE SYSTEM SHALL return 422.
- **R-RAW-61** IF a target's height `z` satisfies |z| ≥ h − 10 m for the platform altitude h of any pulse THEN THE SYSTEM SHALL return 422.
- **R-RAW-62** WHERE the trajectory is curved THE SYSTEM SHALL return from `raw_data_grid` the placement radius of docs/theory/curved-trajectories.md eq. (19) in m and the Doppler bandwidth of docs/theory/curved-trajectories.md eq. (20) in Hz, and null for both on a straight track.
- **R-RAW-63** WHERE the trajectory is curved THE SYSTEM SHALL return `prf_below_doppler_bandwidth` true when the PRF is below the Doppler bandwidth of docs/theory/curved-trajectories.md eq. (20) and false otherwise, and null on a straight track.
- **R-RAW-64** WHERE the trajectory is curved THE SYSTEM SHALL ignore the flight interval and return null for `flight_start`, `flight_stop`, `auto_flight_start`, `auto_flight_stop` and each target's `zero_doppler_time`, `beam_center_time`, `illumination_start` and `illumination_end`, with `aperture_fraction` 1 and `closest_range` the smallest range over the arc.
- **R-RAW-65** IF the trajectory is straight and a target lies outside the footprint's near or far ground range THEN THE SYSTEM SHALL return 422.
### MODIFIED
- **R-RAW-02**
  - Was: THE SYSTEM SHALL model a flat Earth, a straight track and one squint for all targets.
  - Now: WHERE the trajectory is straight or absent THE SYSTEM SHALL model a flat Earth, a straight track and one squint for all targets.
- **R-RAW-17**
  - Was: IF a target lies outside the footprint's near or far ground range, a target is illuminated by no pulse, the echoes span more range samples than the receive window holds (`N_max`) or there are more than 16 targets THEN THE SYSTEM SHALL return 422.
  - Now: IF a target is illuminated by no pulse, the echoes span more range samples than the receive window holds (`N_max`) or there are more than 16 targets THEN THE SYSTEM SHALL return 422.
- **R-RAW-42**
  - Was: WHERE `k` is above 1 THE SYSTEM SHALL low-pass filter the pulses in slow time around `f_etac` with the Kaiser-windowed sinc of docs/theory/azimuth-presum.md eq. (1): `2Dk + 1` taps, `D` = 16, `beta` = 8, unit gain at `f_etac` and cut-off `PRF/(2k)`, and apply it as in docs/theory/azimuth-presum.md eq. (3).
  - Now: WHERE `k` is above 1 THE SYSTEM SHALL low-pass filter the pulses in slow time around `f_etac` (0 Hz on a curved trajectory) with the Kaiser-windowed sinc of docs/theory/azimuth-presum.md eq. (1): `2Dk + 1` taps, `D` = 16, `beta` = 8, unit gain at `f_etac` and cut-off `PRF/(2k)`, and apply it as in docs/theory/azimuth-presum.md eq. (3).
### REMOVED
none

Area: API (`docs/spec/api.md`)
### ADDED
(group `### Endpoints and requests`, after R-API-12)
- **R-API-29** WHEN a scenario has no trajectory, a null one or `{kind: "straight"}` THE SYSTEM SHALL serialise and hash it exactly as a scenario without the `trajectory` field and without the targets' zero `height`.
### MODIFIED
- **R-API-05**
  - Was: THE SYSTEM SHALL take `RawDataParams` `{platform, antenna, chirp, hardware, radiometry, targets, flight}` as the processing scenario, with `hardware` optional (defaults), `radiometry` `normalized` by default, 1 to 16 `targets` and `flight` `{start, stop}` or null for Auto.
  - Now: THE SYSTEM SHALL take `RawDataParams` `{platform, antenna, chirp, hardware, radiometry, targets, flight, trajectory}` as the processing scenario, with `hardware` optional (defaults), `radiometry` `normalized` by default, 1 to 16 `targets`, `flight` `{start, stop}` or null for Auto, and `trajectory` `{kind, radius, start_angle, arc_span, pitch}` or null for a straight track.
### REMOVED
none

Area: TGT (`docs/spec/targets.md`)
### ADDED
none
### MODIFIED
- **R-TGT-01**
  - Was: THE SYSTEM SHALL define a point target by offsets (Delta x, Delta y) in m from the scene centre (0, G) plus a strength.
  - Now: THE SYSTEM SHALL define a point target by offsets (Delta x, Delta y) in m from the scene centre (0, G), a height z in m above the ground plane (default 0) and a strength.
### REMOVED
none

Area: LNK (`docs/spec/link-budget.md`)
### ADDED
(at the end of `## Requirements`, new group `### Curved trajectories`)
- **R-LNK-37** WHERE the trajectory is curved THE SYSTEM SHALL compute the link budget of the reference target at the slant range `R_c` of docs/theory/curved-trajectories.md eq. (8), at the middle of the arc for a helix, and take the azimuth gain `N_a` as the number of pulses of the arc.
- **R-LNK-38** WHERE the trajectory is curved THE SYSTEM SHALL compute each target's received power, `SNR_in` and image SNR at its range and two-way beam weight at the middle pulse of the arc.
### MODIFIED
none
### REMOVED
none

Area: FOC (`docs/spec/focusing.md`)
### ADDED
(at the end of `## Requirements`, new group `### Curved trajectories`)
- **R-FOC-56** WHERE the trajectory is curved THE SYSTEM SHALL run RCMC, Azimuth matched filter, Squint correction, Azimuth correlation and Back-projection with a straight-equivalent platform (velocity `V_r`, squint 0, look angle `atan(r_c / h_mid)` with `h_mid` the altitude at the middle of the arc) and mark their result with the warning "Assumes a straight track; on a circular or helical trajectory the result shows the model mismatch."
### MODIFIED
none
### REMOVED
none

Area: PRC (`docs/spec/processing-canvas.md`)
### ADDED
(at the end of `## Requirements`)
- **R-PRC-83** WHEN a node result carries a warning THE SYSTEM SHALL return it as `warning` in the node result and show it as an amber line on the node card and in the details panel.
### MODIFIED
none
### REMOVED
none

Area: PTA (`docs/spec/point-target-analysis.md`)
### ADDED
(at the end of `## Requirements`)
- **R-PTA-52** IF the trajectory is curved THEN THE SYSTEM SHALL report each target of a Point-target analysis with the per-target error "A curved trajectory needs Back-projection with grid = ground.".
### MODIFIED
none
### REMOVED
none

Area: MDL (`docs/spec/model.md`)
### ADDED
(after R-MDL-17)
- **R-MDL-89** THE SYSTEM SHALL light the `trajectory` branch option of the scenario, `straight`, `circular` or `helical`, and `straight` when the scenario has none.
### MODIFIED
- **R-MDL-17**
  - Was: THE SYSTEM SHALL put every scenario option in the graph as a branch: antenna model, amplitude model, receiver noise, presum, flight, window, matched filter, azimuth window, squint correction, RCMC reference range and azimuth reference range.
  - Now: THE SYSTEM SHALL put every scenario option in the graph as a branch: trajectory, antenna model, amplitude model, receiver noise, presum, flight, window, matched filter, azimuth window, squint correction, RCMC reference range and azimuth reference range.
### REMOVED
none

### Index and glossary
- `docs/SPEC.md` Glossary, after the **Flight** entry, add: `- **Trajectory**: the platform's path, \`straight\` (the default), \`circular\` or \`helical\` around the scene centre with the beam steered at it. _Avoid_: orbit, flight path`
- `docs/SPEC.md` Constraints: replace the line `- Geometry is flat Earth, airborne or spaceborne platform on a straight track, point targets on the ground (\`z = 0\`).` with `- Geometry is flat Earth; the platform flies a straight, circular or helical track; point targets sit at a height \`z\` above the ground plane.`

## Decision records

```md
## D-85: Curved trajectories share one geometry (2026-11-25)
Status: accepted
Refs: R-RAW-54, R-RAW-58, R-FOC-56, R-API-29, docs/theory/curved-trajectories.md eq. (6), docs/changes/archive/2026-11-25-curved-trajectories/
Circular and helical tracks are one platform position per pulse with the beam steered at the scene centre, so a simulated track and, later, a measured one feed the same echo and the same Back-projection. Straight-track blocks are not refused on a curved track: they run on a straight-equivalent platform and carry a warning, so the mismatch is visible to study. A straight request keeps its exact serialisation and cache keys.
Considered: refusing RCMC, the azimuth filters and squint correction on curved tracks; a second back-projection block for the ground grid.
```

## Theory

Doc: `docs/theory/curved-trajectories.md` (Approved 2026-11-25). Plan A implements eq. (1)–(10), (19), (20); eq. (11)–(18) are plan B. Also `docs/theory/raw-echo.md` eq. (1) and `docs/theory/scene-geometry.md` eq. (29) (Draft, height `z` added).

| Eq. | Requirement | Function (path) | Test (path::name) |
| --- | --- | --- | --- |
| curved (1) | R-RAW-54 | `api/src/sar_sim/primitives/geometry/trajectory.py::track_angle` | `api/tests/primitives/geometry/test_trajectory.py::test_track_angle` |
| curved (2) | R-RAW-54 | `trajectory.py::platform_track` | `test_trajectory.py::test_circle_positions` |
| curved (3) | R-RAW-54 | `trajectory.py::track_altitude` | `test_trajectory.py::test_helix_altitude` |
| curved (4) | R-RAW-55 | `trajectory.py::helix_climb_rate` | `test_trajectory.py::test_helix_climb_rate` |
| curved (5) | R-RAW-56 | `trajectory.py::arc_pulse_count` | `test_trajectory.py::test_arc_pulse_count` |
| curved (6) | R-RAW-57 | `trajectory.py::range_from_track` | `test_trajectory.py::test_range_from_track` |
| curved (7) | R-RAW-58 | `trajectory.py::boresight` | `api/tests/primitives/echo/test_steered_beam.py::test_boresight_points_at_centre` |
| curved (8) | R-LNK-37 | `trajectory.py::depression_angle`, `trajectory.py::centre_range` | `test_trajectory.py::test_depression_and_centre_range` |
| curved (9) | R-RAW-58 | `trajectory.py::steered_beam_angles` | `test_steered_beam.py::test_centre_target_on_boresight` |
| curved (10) | R-RAW-63 | `trajectory.py::track_doppler` | `test_trajectory.py::test_centre_doppler_is_zero` |
| curved (19) | R-RAW-59, R-RAW-62 | `trajectory.py::placement_radius` | `test_trajectory.py::test_placement_radius` |
| curved (20) | R-RAW-62, R-RAW-63 | `trajectory.py::disc_doppler_bandwidth` | `test_trajectory.py::test_disc_doppler_bandwidth` |
| raw-echo (1) | R-RAW-04, R-TGT-01 | `api/src/sar_sim/primitives/geometry/targets.py::target_closest_range` | `api/tests/stages/test_raw_data.py::test_raised_target_closest_range` |
| scene-geometry (29) | R-RAW-07 | `api/src/sar_sim/primitives/echo/antenna.py::beam_angles` | `api/tests/primitives/echo/test_antenna.py` (existing, z = 0) and `test_steered_beam.py::test_straight_beam_angles_with_height` |

## Tolerances

Deterministic:

| Test | rtol | atol | Reason | Derivation |
| --- | --- | --- | --- | --- |
| `test_trajectory.py` (positions, ranges, angles, counts) | 1e-9 | 1e-12 | float error | values up to 1e3 m, a few operations of 2.2e-16 each → 1e-13 relative; 1e-9 leaves margin for `np.hypot` and trig |
| `test_raw_data_curved.py::test_off_centre_target_range_span` | 1e-6 | 0 | float error + pulse sampling | the min/max over pulses misses the exact extremum by at most (ω/PRF)²/2 · ρ r_c / R ≈ 1e-11 relative; 1e-6 is the case's tolerance |
| `test_raw_data_curved.py::test_circle_centre_target_range_is_constant` (phase) | — | 1e-6 rad | float error | phase 4π R/λ ≈ 1.45e5 rad × 2.2e-16 ≈ 3e-11 rad |
| `test_raw_data_curved.py::test_presum_centred_on_zero_doppler` | 1e-3 | 0 | model approximation | R-RAW-43 pass band within 1e-4 of 1; 1e-3 covers the peak sampling of the compressed pulse |
| `test_trajectory.py::test_disc_doppler_bandwidth` and placement radius | 1e-4 | 0 | float error | the case quotes 239.22 Hz and 44.8918 m to 5–6 digits |
| `test_trajectory_compat.py` | exact | — | — | string equality of the JSON dump |

Monte Carlo: none.

## Conventions

- Repo root `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR` (`<root>`). Read `<root>/AGENTS.md` (constitution C-01..C-19) before editing.
- Backend: Python 3.14 via `uv`. Run from `<root>/api`: `uv run pytest -m "not slow"` (quick), `uv run pytest` (full), `uv run ruff check`, `uv run ruff format --check`, `uv run lint-imports`. A test of 1 s or more gets `@pytest.mark.slow`.
- Web: from `<root>/web`, with Node 24 first on PATH (`export PATH="$HOME/.nvm/versions/node/$(ls $HOME/.nvm/versions/node | grep '^v24' | tail -1)/bin:$PATH"`): `pnpm lint`, `pnpm typecheck`, `pnpm test`.
- New primitives follow the skill `<root>/.claude/skills/primitive-function/SKILL.md` (validate first, NumPy docstring, `@primitive` metadata with LaTeX equation, symbol legend and `reference`, mirrored pytest file). Each primitive's docstring and its tests cite the equation as `docs/theory/curved-trajectories.md eq. (n)` and the R-ID they implement.
- SI units inside the code; angles in rad.
- Frame (theory doc): x along the straight track, y ground range, z up; the scene centre is `(0, G, 0)` with `G = H tan(look_angle)` of the platform; targets are offsets `(along_track, cross_track)` from it plus `height` z.
- Common test scenario CD ("circular drone"): `Platform(altitude=200.0, look_angle=1.0, squint=0.0, velocity=15.0, prf=400.0)`, `Antenna(carrier_frequency=9.6e9, antenna_length=0.1, antenna_height=0.1)`, `Chirp(pulse_duration=2e-6, chirp_rate=50e12, sampling_rate=120e6)`, `Trajectory(kind="circular", radius=300.0, start_angle=0.0, arc_span=2*math.pi)`. HD ("helical drone"): the same with `Trajectory(kind="helical", radius=300.0, start_angle=0.0, arc_span=6*math.pi, pitch=20.0)`. Both live in `<root>/api/tests/scenes.py` as `CD` and `HD` dicts of `platform`, `antenna`, `chirp`, `trajectory` (T5 adds them; T1 uses plain numbers).
- Executors never run `git add`, `git commit` or `git push`.

## Tasks

### T1: Trajectory primitives tests and stubs (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `<root>/api/src/sar_sim/primitives/geometry/trajectory.py` (create: stubs)
  - `<root>/api/tests/primitives/geometry/test_trajectory.py` (create)
  - `<root>/api/tests/primitives/echo/test_steered_beam.py` (create)
  - `<root>/docs/theory/curved-trajectories.md` (read)
- **Instructions**:
  1. Read `docs/theory/curved-trajectories.md` eq. (1)–(10), (19), (20) and the primitive-function skill.
  2. Create `trajectory.py` with these stubs, each decorated with `@primitive` (see an existing module such as `primitives/geometry/acquisition.py` for the decorator, `Param`s and `reference`), each body `raise NotImplementedError`:
     - `track_angle(slow_time: np.ndarray | float, start_angle: float, velocity: float, radius: float) -> np.ndarray` — eq. (1).
     - `track_altitude(slow_time, altitude: float, climb_rate: float) -> np.ndarray` — eq. (3) (`climb_rate` 0 for a circle).
     - `helix_climb_rate(pitch: float, velocity: float, radius: float) -> float` — eq. (4).
     - `platform_track(slow_time, start_angle, velocity, radius, altitude, climb_rate, scene_ground_range: float) -> np.ndarray` shape (N, 3) — eq. (2), centre `(0, scene_ground_range)`.
     - `arc_pulse_count(arc_span: float, velocity: float, radius: float, prf: float) -> int` — eq. (5), returns `floor(T_arc PRF) + 1`.
     - `range_from_track(track: np.ndarray (N,3), target: np.ndarray (3,)) -> np.ndarray (N,)` — eq. (6).
     - `boresight(track: (N,3), scene_centre: (3,)) -> (N,3)` — eq. (7).
     - `depression_angle(radius, altitude) -> float|ndarray` and `centre_range(radius, altitude)` — eq. (8) (two primitives, one equation each).
     - `steered_beam_angles(track: (N,3), track_angle: (N,), target: (3,), scene_centre: (3,)) -> tuple[np.ndarray, np.ndarray]` (theta_az, theta_el) — eq. (9).
     - `track_doppler(range_history: (N,), prf: float, wavelength: float) -> (N,)` — eq. (10) with `np.gradient(R, 1/PRF)`.
     - `placement_radius(centre_range, azimuth_beamwidth, elevation_beamwidth, depression_angle) -> float` — eq. (19) with the 0.9 margin.
     - `disc_doppler_bandwidth(velocity, radius, placement_radius, depression_angle, wavelength) -> float` — eq. (20), ω = V_r / r_c.
     Validate inputs first (radius > 0, velocity > 0, prf > 0, arc_span > 0, altitude > 0 → `ValueError`).
  3. Write `test_trajectory.py` and `test_steered_beam.py` with these cases (expected values verbatim; cite R-ID and equation in each test docstring):
     - `test_track_angle`: φ0 = 0, V_r = 15, r_c = 300 → φ(1 s) = 0.05 rad (rtol 1e-12).
     - `test_arc_pulse_count`: CD → 50266; HD (arc 6π) → 150797 (exact).
     - `test_helix_climb_rate`: P = 20, V_r = 15, r_c = 300 → 0.159154943 m/s (rtol 1e-9).
     - `test_helix_altitude`: H0 = 200, v_z from above: altitude at η = 2π/0.05 is 220 m (rtol 1e-12); at η = 150796/400 is 259.99982 m (rtol 1e-9).
     - `test_circle_positions`: φ0 = 0, G = 300 (any): position at η = 0 is (300, 300, 200); at η = (π/2)/0.05 it is (0, 600, 200) (atol 1e-9).
     - `test_range_from_track`: centre target (0, G, 0) on CD: every range 360.5551275 m (rtol 1e-9); target (15, G, 0): min 348.1738072 and max 373.1286641 over a dense track of 50266 pulses (rtol 1e-6).
     - `test_depression_and_centre_range`: r_c 300, H 200 → 0.5880026 rad (33.6900675°) and 360.5551275 m (rtol 1e-9).
     - `test_centre_doppler_is_zero`: range of the centre target on CD → `track_doppler` all 0 (atol 1e-8 Hz).
     - `test_placement_radius`: R_c 360.5551275, θ_az = θ_el = 0.276683456 rad, ψ 0.5880026 → 44.8918 m (rtol 1e-4).
     - `test_disc_doppler_bandwidth`: V_r 15, r_c 300, ρ_fp 44.8918, ψ 0.5880026, λ 0.0312283810 → 239.22 Hz (rtol 1e-4).
     - `test_boresight_points_at_centre`: CD track → every boresight times `centre_range` plus the position equals the centre (atol 1e-9).
     - `test_centre_target_on_boresight`: CD, centre target → θ_az = θ_el = 0 at every pulse (atol 1e-12).
     - `test_straight_beam_angles_with_height`: `beam_angles` of `primitives/echo/antenna.py` with a target height (added in T6: parameter `height: float = 0.0`); for height 0 it equals today's call (rtol 1e-15); for H = 10 km, y = 28239.129, height 100, look angle 70.5°: θ_el = arctan(28239.129/9900) − 1.230457 rad (rtol 1e-12). Do not mark it xfail: it fails red with `TypeError` from the missing `height` keyword, and that `TypeError` is its valid red (the only exception to the NotImplementedError rule).
- **Acceptance criteria**:
  - [ ] Every new test is collected.
  - [ ] Every test of `test_trajectory.py` fails with `NotImplementedError`; `test_steered_beam.py` fails with `NotImplementedError` or (only `test_straight_beam_angles_with_height`) `TypeError`.
  - [ ] Existing tests still pass (`uv run pytest -m "not slow"` shows no other failure).
- **Verify**: `cd <root>/api && uv run pytest tests/primitives/geometry/test_trajectory.py tests/primitives/echo/test_steered_beam.py -q` → every test fails, all with `NotImplementedError` except the one `TypeError`.
- **Don't**:
  - Edit files not listed under Files.
  - Implement any primitive (bodies stay `raise NotImplementedError`).
  - Run the code to obtain an expected value.

### T2: Implement the trajectory primitives

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `<root>/api/src/sar_sim/primitives/geometry/trajectory.py` (modify)
  - `<root>/api/src/sar_sim/core/catalog.py` (modify: add `"sar_sim.primitives.geometry.trajectory"` to the module list after `"sar_sim.primitives.geometry.real_data"`)
  - `<root>/docs/theory/curved-trajectories.md` (read)
- **Instructions**:
  1. Replace every stub of `trajectory.py` by the equation of `docs/theory/curved-trajectories.md` named in its docstring: (1) φ = φ0 + (V_r/r_c) η; (2) p = (r_c cos φ, G + r_c sin φ, h); (3) h = H + v_z η; (4) v_z = P ω/(2π); (5) `math.floor(arc_span / ω * prf) + 1`; (6) `np.linalg.norm(track - target, axis=1)`; (7) `(centre - p)/‖centre - p‖`; (8) `atan(h / r_c)`, `hypot(r_c, h)`; (9) t̂ = (−sin φ, cos φ, 0), ê = û × t̂, d = T − p, θ_az = atan2(d·t̂, d·û), θ_el = atan2(d·ê, d·û); (10) `-(2/λ) np.gradient(R, 1/prf)`; (19) `0.9 * min(Rc θ_az/2, Rc θ_el/(2 sin ψ))`; (20) `4 (V_r/r_c) ρ_fp cos ψ / λ`.
  2. Fill each `@primitive` LaTeX and legend from the doc, `reference="docs/theory/curved-trajectories.md eq. (n)"`.
- **Acceptance criteria**:
  - [ ] `test_trajectory.py` passes; `test_steered_beam.py` passes except `test_straight_beam_angles_with_height` (still `TypeError`, T6).
- **Verify**: `cd <root>/api && uv run pytest tests/primitives/geometry/test_trajectory.py tests/primitives/echo/test_steered_beam.py -q` → all pass but the one height test; `uv run ruff check && uv run lint-imports` → clean.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, with any tool, Bash included.
  - Loosen a tolerance.

### T3: Scenario, serialisation and validation tests (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `<root>/api/src/sar_sim/core/scenario.py` (modify: stub `Trajectory` dataclass with its fields, defaults and bounds but a `__post_init__` that raises `NotImplementedError`; add `PointTarget.height` field)
  - `<root>/api/tests/schemas/test_trajectory_compat.py` (create)
  - `<root>/api/tests/core/test_scenario.py` (modify: add trajectory validation tests)
- **Instructions**:
  1. In `core/scenario.py` add, after `Flight`:
     ```python
     TrajectoryKind = Literal["straight", "circular", "helical"]

     @dataclass(frozen=True)
     class Trajectory:
         """Platform path around the scene centre (0, G); the beam is steered at the centre on a curved track."""
         kind: Annotated[TrajectoryKind, Option("straight, circular or helical", param="trajectory_kind")] = "straight"
         radius: Annotated[float, Quantity("m", "r_c", "ground radius of the track", ge=10, le=1e6)] = 300.0
         start_angle: Annotated[float, Quantity("rad", r"\varphi_0", "start angle", ge=-2 * math.pi, le=2 * math.pi)] = 0.0
         arc_span: Annotated[float, Quantity("rad", r"\Delta\varphi", "arc span", gt=0, le=20 * math.pi)] = 2 * math.pi
         pitch: Annotated[float | None, Quantity("m", "P", "climb per turn of the helix", gt=0, le=1e4)] = None

         def __post_init__(self) -> None:
             raise NotImplementedError
     ```
     (check how `Option(..., param=...)` and `Quantity(..., param=...)` are spelled in `core/quantity.py` and in `PointTarget.rcs`; adapt to the real signature). Add to `PointTarget`, after `cross_track`: `height: Annotated[float, Quantity("m", "z", "height above the ground plane", ge=-1e4, le=1e4)] = 0.0`.
  2. `test_scenario.py`: `Trajectory(kind="helical", pitch=None)` → `ValueError`; `Trajectory(kind="circular", pitch=20.0)` → `ValueError`; `Trajectory(kind="helical", pitch=20.0)` constructs; `Trajectory()` constructs. (Red: `NotImplementedError`.) Cite R-RAW-60.
  3. `test_trajectory_compat.py` (cite R-API-29, R-API-05):
     - `test_straight_scenario_key_unchanged`: build the default `RawDataParams` from `tests/scenes.py` (`PLATFORM`, `ANTENNA`, `CHIRP`, `CENTRE`) and assert its `model_dump_json()` equals the literal JSON string that the same object dumped before this change. Get that literal by running, at the start of this task and BEFORE editing `scenario.py`, `cd <root>/api && uv run python -c "from tests.scenes import *; from sar_sim.schemas.raw_data import RawDataParams; print(RawDataParams(platform=PLATFORM, antenna=ANTENNA, chirp=CHIRP, targets=list(CENTRE)).model_dump_json())"` and pasting the output into the test (this is the pre-change behaviour, not the output of code being written).
     - `test_null_and_straight_trajectory_dump_the_same`: `trajectory=None` and `trajectory={"kind": "straight"}` dump the same string as the case above.
     - `test_zero_height_is_not_dumped`: a target with `height=0.0` dumps no `height` key; with `height=5.0` the dump contains `"height":5.0`.
     - `test_curved_trajectory_is_dumped`: `trajectory={"kind":"circular","radius":300.0}` dumps a `"trajectory"` key.
     Red for these: assertion failures (the field exists after step 1 but is still dumped) — valid red.
- **Acceptance criteria**:
  - [ ] The new tests are collected and fail: `test_scenario.py` additions with `NotImplementedError`, compat tests with assertion errors that show `"trajectory":null` or `"height":0.0` in the dump.
  - [ ] The literal JSON in `test_straight_scenario_key_unchanged` was captured before editing `scenario.py`.
- **Verify**: `cd <root>/api && uv run pytest tests/schemas/test_trajectory_compat.py tests/core/test_scenario.py -q` → the new tests fail as stated; old tests of `test_scenario.py` pass.
- **Don't**:
  - Edit files not listed under Files.
  - Touch `schemas/raw_data.py` (T4).

### T4: Trajectory on the scenario, serialisation and equivalent platform

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T2, T3
- **Files**:
  - `<root>/api/src/sar_sim/core/scenario.py` (modify: `Trajectory.__post_init__`, helper)
  - `<root>/api/src/sar_sim/schemas/raw_data.py` (modify)
  - `<root>/api/src/sar_sim/stages/raw_data.py` (modify: only `SCENE_PARAMS` gets `*params_of(Trajectory)`)
- **Instructions**:
  1. `Trajectory.__post_init__`: `ValueError("Set pitch exactly with kind 'helical'.")` when `(kind == "helical") != (pitch is not None)` (R-RAW-60). Add a method `is_curved(self) -> bool` (`kind != "straight"`).
  2. Add to `core/scenario.py` a function `straight_equivalent(platform: Platform, trajectory: Trajectory) -> Platform`: `h_mid = platform.altitude + (0 if pitch is None else pitch * trajectory.arc_span / (2 math.pi) / 2)`; returns `dataclasses.replace(platform, squint=0.0, look_angle=math.atan(trajectory.radius / h_mid))` (R-FOC-56, Assumption A1).
  3. `RawDataParams`: add `trajectory: Trajectory | None = None`; a `field_validator("trajectory", mode="after")` that maps `kind == "straight"` to None; a `@model_serializer(mode="wrap")` that calls the handler and then deletes `"trajectory"` when it is None and the `"height"` key of each target dict when it equals 0.0 (R-API-29). Update the class docstring.
  4. `scenario_groups(params)`: add `"trajectory": params.trajectory`, and when `params.trajectory` is curved set `"platform": straight_equivalent(params.platform, params.trajectory)`; keep the real platform under `"track_platform": params.platform` for the raw data stages (T6 reads it).
  5. Make the four nullable `RawTargetOut` fields and four `RawDataGridOut` flight fields `float | None`; add to `RawDataGridOut`: `placement_radius: float | None = None`, `doppler_bandwidth: float | None = None`, `prf_below_doppler_bandwidth: bool | None = None` (A2). Mirror them in `stages/raw_data.py`'s `TargetIllumination`/`RawDataGrid` only as type annotations (`float | None`) and new fields with default None so `tests/schemas/test_raw_data.py` keeps passing; T6 fills them.
- **Acceptance criteria**:
  - [ ] T3's tests pass; `tests/schemas/test_raw_data.py` passes.
  - [ ] `uv run pytest -m "not slow"` passes.
- **Verify**: `cd <root>/api && uv run pytest tests/schemas tests/core -q && uv run pytest -m "not slow" -q && uv run lint-imports` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1 or T3, with any tool, Bash included.
  - Change any straight-track computation.

### T5: Raw data, router and link-budget tests on curved tracks (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T4
- **Files**:
  - `<root>/api/tests/scenes.py` (modify: add `CD` and `HD` as in Conventions)
  - `<root>/api/tests/stages/test_raw_data_curved.py` (create)
  - `<root>/api/tests/stages/test_raw_data.py` (modify: add `test_raised_target_closest_range`)
  - `<root>/api/tests/stages/test_link_budget.py` (modify: add `test_curved_reference_range_and_gain`)
  - `<root>/api/tests/routers/test_processing_curved.py` (create)
  - `<root>/docs/changes/curved-trajectories/plan.md` (read: `## User stories` S1–S8)
- **Instructions**:
  1. Copy each case of stories S1–S8 of `plan.md` verbatim (Input, Expected, Tolerance) into a test named as in the story's Validation line; docstrings cite the story case and the R-IDs of its Refs line. Use CD and HD from `tests/scenes.py`. Call the stages directly: `raw_data_grid(**groups)` and `raw_data(**groups)` / `raw_data_source` with `groups = scenario_groups(RawDataParams(...))` plus, for the stages, the keyword `trajectory=` and `track_platform=` that T6 adds; and the routers through FastAPI's `TestClient` (see `tests/routers/test_processing.py` for a body builder).
  2. S6 body: nodes Raw data → the `rda` pipeline's blocks (see `tests/routers/test_processing.py` for how the default RDA graph is written) → Point-target analysis.
  3. Mark tests that build the full CD matrix (about 1.5e7 samples) `@pytest.mark.slow`.
- **Acceptance criteria**:
  - [ ] Every new test is collected and fails on an assertion or a `TypeError` for the not-yet-accepted `trajectory=` keyword, or a 422/200 mismatch; none passes.
- **Verify**: `cd <root>/api && uv run pytest tests/stages/test_raw_data_curved.py tests/routers/test_processing_curved.py "tests/stages/test_raw_data.py::test_raised_target_closest_range" "tests/stages/test_link_budget.py::test_curved_reference_range_and_gain" -q` → all fail, none errors at collection.
- **Don't**:
  - Edit files not listed under Files.
  - Change an expected value or tolerance from the stories.

### T6: Raw data on a curved trajectory and target height

- **Model**: opus
- **Hard because**: `raw_data_grid`, `raw_data` and `raw_data_source` (about 600 lines) are built around one contiguous main-lobe window per target, a fixed elevation weight and straight-track pulse indices; the curved path must be added beside them without moving any straight-track number, the chunked/presum path must work, and the background worker must see the same groups.
- **Agent**: principia:executor
- **Depends on**: T5
- **Files**:
  - `<root>/api/src/sar_sim/stages/raw_data.py` (modify)
  - `<root>/api/src/sar_sim/primitives/geometry/targets.py` (modify: `target_position` and `target_closest_range` take `height: float = 0.0`)
  - `<root>/api/src/sar_sim/primitives/echo/antenna.py` (modify: `beam_angles` takes `height: float = 0.0`)
  - `<root>/api/src/sar_sim/background/worker.py` (modify: pass the new groups)
  - `<root>/api/src/sar_sim/routers/stages.py` (modify: `raw_data_grid` route passes the groups)
- **Instructions**:
  1. Height on the straight track: `target_closest_range(altitude, ground_range, height=0.0)` returns `hypot(altitude - height, ground_range)` (raw-echo.md eq. (1)); `target_position(..., height=0.0)` returns z = height; `beam_angles(..., height=0.0)` uses `altitude - height` in both arctangents (scene-geometry.md eq. (29)). Thread `target.height` through `raw_data_grid` and `raw_data` (R-TGT-01).
  2. `raw_data_grid`, `raw_data`, `raw_data_source` take `trajectory: Trajectory | None = None` and `track_platform: Platform | None = None` keywords (add both names to the Raw data block's `scenario=` tuple). When the trajectory is None or straight, the code path is today's, unchanged.
  3. Curved path (`trajectory.is_curved()`), with `P = track_platform` (the user's altitude, velocity, PRF) and `G = platform.altitude * tan(platform.look_angle)` from the equivalent platform (equals `radius`):
     - pulses `n = 0 … arc_pulse_count − 1`, `first_pulse = 0`, slow time `n / PRF` (R-RAW-56);
     - `v_z = helix_climb_rate(...)` or 0; track `platform_track(...)` (R-RAW-54, R-RAW-55);
     - per target: position with height; reject (ValueError → 422) a target farther than `placement_radius` from `(0, G)` horizontally with the message `f"Target {i+1} is {d:.1f} m from the scene centre; on a curved trajectory targets must lie within the placement radius {r:.1f} m."` (R-RAW-59); reject |z| ≥ min altitude − 10 m (R-RAW-61); ranges `range_from_track` (R-RAW-57); beam weight per pulse = the existing two-way pattern evaluated at `steered_beam_angles` (R-RAW-58); `closest_range = min(R)`; the nullable fields None; `aperture_fraction = 1.0`; elevation angle/weight at the middle pulse (R-RAW-64);
     - range gate from the min/max range over all targets and pulses (existing `range_gate`), `N_max` check as today (R-RAW-17);
     - grid `flight_*` None; `placement_radius`, `doppler_bandwidth` and `prf_below_doppler_bandwidth` filled (R-RAW-62, R-RAW-63);
     - radar equation per target at the middle pulse's range and weight (R-LNK-38).
     - skip the near/far footprint check (it stays on the straight path, R-RAW-65).
  4. `raw_data` on the curved path computes each requested pulse row with `point_target_echo(fast_time, R_rows, weight_rows, amplitude, ...)` — the primitive already takes any range history.
  5. Presum: keep calling `doppler_centroid(platform.velocity, platform.squint, λ)` with the equivalent platform (squint 0 ⇒ 0 Hz) (R-RAW-42).
  6. `routers/stages.py` and `background/worker.py` already spread `scenario_groups(...)`; make sure `track_platform` and `trajectory` reach the stage/block and are dropped for stages that do not accept them (filter by the function's signature or by the block's `scenario` tuple as the engine does).
  7. Add `trajectory` primitives to the Raw data stage's `primitives=[...]` list.
- **Acceptance criteria**:
  - [ ] T5's raw-data and grid tests pass (S1, S2, S3.3–S3.7, S5, S8).
  - [ ] The full existing suite passes unchanged (S4.3).
- **Verify**: `cd <root>/api && uv run pytest tests/stages/test_raw_data_curved.py "tests/stages/test_raw_data.py" tests/primitives -q && uv run pytest -q` → all pass except the T5 tests owned by T8 (router warning, PTA, link budget).
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, T3 or T5, with any tool, Bash included.
  - Loosen a tolerance.
  - Change a straight-track number or refactor the straight path.

### T7: Node warning, PTA on curved tracks and link budget

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T6
- **Files**:
  - `<root>/api/src/sar_sim/core/blocks.py` (modify: `BlockMeta.straight_track: bool = False`, `block(..., straight_track=False)`)
  - `<root>/api/src/sar_sim/stages/rcmc.py`, `azimuth_compression.py`, `squint_correction.py`, `azimuth_correlation.py`, `backprojection.py` (modify: `straight_track=True` in `@block` only)
  - `<root>/api/src/sar_sim/stages/point_target_analysis_2d.py` (modify)
  - `<root>/api/src/sar_sim/schemas/processing.py` (modify: `NodeResultOut.warning: str | None = None`)
  - `<root>/api/src/sar_sim/routers/processing.py` (modify)
  - `<root>/api/src/sar_sim/background/worker.py` (modify: store and return the warning)
  - `<root>/api/src/sar_sim/stages/link_budget.py`, `<root>/api/src/sar_sim/schemas/link_budget.py`, `<root>/api/src/sar_sim/routers/stages.py` (modify)
- **Instructions**:
  1. Warning: constant `STRAIGHT_TRACK_WARNING = "Assumes a straight track; on a circular or helical trajectory the result shows the model mismatch."` in `core/blocks.py`. In `routers/processing.py` (live loop) and `background/worker.py`, when the request's trajectory is curved and the node's block (or any block of the node, for a group's inner node) has `straight_track`, set `NodeResultOut.warning`; in the worker store it beside the view so a stored result returns it (R-FOC-56, R-PRC-83).
  2. `point_target_analysis_2d`: add `"trajectory"` to its `scenario=` tuple and a `trajectory=None` keyword; when curved, return the report with every target's error `"A curved trajectory needs Back-projection with grid = ground."` and no metrics (R-PTA-52).
  3. Link budget: `LinkBudgetParams` gains `trajectory: Trajectory | None = None` (same straight→None validator and serializer rule as `RawDataParams`); on a curved track the stage uses `R = centre_range(radius, h_mid)` and `N_a = arc_pulse_count(...)` (R-LNK-37).
- **Acceptance criteria**:
  - [ ] All T5 tests pass; S6.4 (straight graph) has every `warning` null.
- **Verify**: `cd <root>/api && uv run pytest -q && uv run ruff check && uv run ruff format --check && uv run lint-imports` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, T3 or T5, with any tool, Bash included.
  - Change what a straight-track block computes.

### T8: Equation model branch and nodes

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T7
- **Files**:
  - `<root>/api/tests/model/test_graph.py` (modify: add `test_trajectory_branch` first, red, then implement)
  - `<root>/api/tests/core/test_catalog.py`, `<root>/api/tests/core/test_evaluate.py`, `<root>/api/tests/routers/test_catalog.py` (modify: only the count assertions that the 13 new primitives change, each new count derived by counting the primitives, never by reading the failing output alone)
  - `<root>/api/src/sar_sim/model/lanes.py`, `nodes.py`, `notes.py` (modify)
  - `<root>/docs/MODEL.md` (regenerate)
- **Instructions**:
  1. Add `test_trajectory_branch`: `build_model()` has a branch `trajectory` on stage `raw_data_source`, param `trajectory_kind`, options `("straight", "circular", "helical")` (S9.1; cite R-MDL-17, R-MDL-89). Run it: it must fail on its assertion before step 2.
  2. Add `Branch("trajectory", "Trajectory", "raw_data_source", "trajectory_kind", ("straight", "circular", "helical"))` to `BRANCHES` in `lanes.py`; input nodes for `trajectory_radius` (r_c), `start_angle`, `arc_span`, `pitch` in the Scene inputs group; a primitive node for every function of `primitives/geometry/trajectory.py` in the Geometry lane (Echo lane for `steered_beam_angles`), each tagged with the `circular`/`helical` options (pitch nodes `helical` only) and edges by the quantity each uses (see `flight_pulse_window` entries in `nodes.py` for the pattern); update the `flat_earth` note text to "Flat Earth; straight, circular or helical track".
  3. `cd <root>/api && uv run python -m sar_sim.model.docs` to regenerate `docs/MODEL.md`.
- **Acceptance criteria**:
  - [ ] `test_trajectory_branch`, `tests/model/test_coverage.py` and `tests/model/test_docs.py` pass; `NOT_YET_PLACED` unchanged.
- **Verify**: `cd <root>/api && uv run pytest tests/model -q` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Add primitives to `NOT_YET_PLACED`.

### T9: Web types, warning on cards, null-safe fields, branch line

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T8
- **Files**:
  - `<root>/web/src/lib/api/openapi.json`, `<root>/web/src/lib/api/schema.d.ts` (regenerate)
  - `<root>/web/src/lib/model/branches.ts`, `<root>/web/src/lib/model/branches.test.ts` (modify)
  - `<root>/web/src/components/processing/BlockNode.tsx`, `NodeDetails.tsx`, `TargetsTable.tsx` (modify)
  - any other file under `<root>/web/src/` that `pnpm typecheck` flags after the regeneration (modify, null-safe reads only)
- **Instructions**:
  1. Regenerate: `cd <root>/api && uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json` then `cd <root>/web && pnpm gen:api`.
  2. `branches.test.ts`: add a case: the default test scenario gives `trajectory: ["straight"]` (red first), then add `trajectory: ["straight"]` to `scenarioBranches` in `branches.ts` (the scenario has no trajectory until plan C) (R-MDL-89).
  3. `BlockNode.tsx`: when the node result has `warning`, show it as one amber line (`text-amber-300`, small) under the caption; `NodeDetails.tsx`: the same line at the top of the details (R-PRC-83).
  4. `TargetsTable.tsx` and every flagged file: show "—" where `zero_doppler_time`, `beam_center_time`, `illumination_start`, `illumination_end` or a `flight_*` field is null.
- **Acceptance criteria**:
  - [ ] `pnpm lint`, `pnpm typecheck`, `pnpm test` pass.
  - [ ] The OpenAPI drift check of CI would pass: `git diff --quiet` is not required, but re-running step 1 produces no further change.
- **Verify**: `cd <root>/web && pnpm lint && pnpm typecheck && pnpm test` → pass.
- **Don't**:
  - Edit files not listed under Files.
  - Add a trajectory field to the browser scenario or a UI control (plan C).
  - Disable `react-hooks/exhaustive-deps`.

### T10: Apply the spec delta and the decision record

- **Model**: haiku
- **Agent**: principia:executor-fast
- **Depends on**: T9
- **Files**:
  - `<root>/docs/spec/raw-data.md`, `api.md`, `targets.md`, `link-budget.md`, `focusing.md`, `processing-canvas.md`, `point-target-analysis.md`, `model.md` (modify)
  - `<root>/docs/SPEC.md` (modify: glossary, constraints)
  - `<root>/docs/DECISIONS.md` (modify: append D-85)
- **Instructions**:
  1. Apply `## Spec delta` of `<root>/docs/changes/curved-trajectories/plan.md` verbatim: each ADDED line in the named group (create the group heading where it says "new group"), each MODIFIED Was line replaced by its Now line, the Index and glossary edits.
  2. Append the D-85 entry of `## Decision records` verbatim at the end of `docs/DECISIONS.md`.
- **Acceptance criteria**:
  - [ ] Every Closing step 1 grep matches.
  - [ ] If a Was line is not found verbatim, stop with BLOCKED.
- **Verify**: the greps of `## Closing` step 1 → each prints the count stated.
- **Don't**:
  - Reword any line.
  - Edit files not listed under Files.

## Execution waves

| Wave | Tasks (in parallel) | Gate before the next wave |
| --- | --- | --- |
| 1 | T1, T3 | both reds valid (T1: NotImplementedError + one TypeError; T3: NotImplementedError + assertion failures showing the dumped null/zero); record in `red.md` |
| 2 | T2 | T1 tests pass except the height test |
| 3 | T4 | T3 tests pass; `uv run pytest -m "not slow"` passes |
| 4 | T5 | red valid (assertions / TypeError, no collection error); record in `red.md` |
| 5 | T6 | raw-data tests of T5 pass; full suite passes except T7-owned tests |
| 6 | T7 | full `uv run pytest` passes |
| 7 | T8 | `tests/model` passes |
| 8 | T9 | `pnpm lint && pnpm typecheck && pnpm test` pass |
| 9 | T10 | Closing step 1 greps match |

Known exception between waves 2 and 7 (added during execution): the 13 new primitives register in the global catalog, so `tests/core/test_catalog.py`, `tests/core/test_evaluate.py::test_tryable_count`, `tests/model/test_coverage.py`, `tests/model/test_docs.py` and `tests/routers/test_catalog.py` (counts, placement, `docs/MODEL.md`) fail in a full run until T8. T2 adds `sar_sim.primitives.geometry.trajectory` to the module list of `api/src/sar_sim/core/catalog.py`; T8 updates those count assertions and places the nodes. The gates of waves 3–6 accept exactly these failures.

## Final verification

- `cd <root>/api && uv run pytest` → all pass (slow included).
- `cd <root>/api && uv run ruff check && uv run ruff format --check && uv run lint-imports` → clean.
- `cd <root>/web && pnpm lint && pnpm typecheck && pnpm test` → pass.
- Automated stories: `cd <root>/api && uv run pytest tests/stages/test_raw_data_curved.py tests/primitives/geometry/test_trajectory.py tests/primitives/echo/test_steered_beam.py tests/schemas/test_trajectory_compat.py tests/routers/test_processing_curved.py "tests/stages/test_raw_data.py::test_raised_target_closest_range" "tests/stages/test_link_budget.py::test_curved_reference_range_and_gain" tests/model` → pass; `cd <root>/web && pnpm test src/lib/model/branches.test.ts` → pass.
- Manual checklist (the orchestrator shows it to the user and waits for "ok" on every line):
  - [ ] S6: with `./dev.sh` running, POST the CD scenario and the default RDA graph to `/processing/run` (the orchestrator gives the curl command) and confirm the RCMC and Azimuth matched filter results carry the amber warning text; open the Processing canvas on the default (straight) scenario and confirm no card shows a warning.

## Closing

1. Spec applied: for each ID in R-RAW-54 … R-RAW-65, R-API-29, R-LNK-37, R-LNK-38, R-FOC-56, R-PRC-83, R-PTA-52, R-MDL-89: `grep -c '^- \*\*<ID>\*\*' docs/spec/*.md` summed → 1 each; `grep -cF 'WHERE the trajectory is straight or absent THE SYSTEM SHALL model a flat Earth' docs/spec/raw-data.md` → 1; `grep -cF '(0 Hz on a curved trajectory)' docs/spec/raw-data.md` → 1; `grep -cF 'a height z in m above the ground plane (default 0)' docs/spec/targets.md` → 1; `grep -cF 'branch: trajectory, antenna model' docs/spec/model.md` → 1; `grep -cF 'flight, trajectory}' docs/spec/api.md` → 1; `grep -cF 'IF a target is illuminated by no pulse, the echoes span' docs/spec/raw-data.md` → 1; `grep -c '^- \*\*Trajectory\*\*' docs/SPEC.md` → 1.
2. Delta coverage: `grep -rnwE 'R-RAW-5[4-9]|R-RAW-6[0-5]|R-RAW-02|R-RAW-17|R-RAW-42|R-API-05|R-API-29|R-TGT-01|R-LNK-37|R-LNK-38|R-FOC-56|R-PRC-83|R-PTA-52|R-MDL-17|R-MDL-89' api/tests web/src` → at least one hit per ID; then `cd api && uv run pytest` passes.
3. Frozen tests unchanged: `grep '^sha256: ' docs/changes/curved-trajectories/red.md | sed 's/^sha256: //' | sha256sum -c --quiet` → exit 0, no output. Then the manual checklist of `## Final verification`: the user answers ok on every line.
4. Decision records present: `grep -c '^## D-85:' docs/DECISIONS.md` → 1.
5. Set `status: done` in this file, then `mkdir -p docs/changes/archive && mv docs/changes/curved-trajectories docs/changes/archive/2026-11-25-curved-trajectories`.
6. Commit per C-07/C-09: post the block of `## Commit` for the user after their check.

## Commit

```bash
git add api/src/sar_sim/primitives/geometry/trajectory.py api/src/sar_sim/primitives/geometry/targets.py api/src/sar_sim/primitives/echo/antenna.py api/src/sar_sim/core/scenario.py api/src/sar_sim/core/blocks.py api/src/sar_sim/schemas/raw_data.py api/src/sar_sim/schemas/processing.py api/src/sar_sim/schemas/link_budget.py api/src/sar_sim/stages/raw_data.py api/src/sar_sim/stages/link_budget.py api/src/sar_sim/stages/point_target_analysis_2d.py api/src/sar_sim/stages/rcmc.py api/src/sar_sim/stages/azimuth_compression.py api/src/sar_sim/stages/squint_correction.py api/src/sar_sim/stages/azimuth_correlation.py api/src/sar_sim/stages/backprojection.py api/src/sar_sim/routers/processing.py api/src/sar_sim/routers/stages.py api/src/sar_sim/background/worker.py api/src/sar_sim/model/lanes.py api/src/sar_sim/model/nodes.py api/src/sar_sim/model/notes.py api/tests/scenes.py api/tests/primitives/geometry/test_trajectory.py api/tests/primitives/echo/test_steered_beam.py api/tests/stages/test_raw_data_curved.py api/tests/stages/test_raw_data.py api/tests/stages/test_link_budget.py api/tests/routers/test_processing_curved.py api/tests/schemas/test_trajectory_compat.py api/tests/core/test_scenario.py api/tests/model/test_graph.py web/src/lib/api/openapi.json web/src/lib/api/schema.d.ts web/src/lib/model/branches.ts web/src/lib/model/branches.test.ts web/src/components/processing/BlockNode.tsx web/src/components/processing/NodeDetails.tsx web/src/components/processing/TargetsTable.tsx docs/MODEL.md docs/SPEC.md docs/spec docs/DECISIONS.md docs/theory/raw-echo.md docs/theory/scene-geometry.md docs/changes/archive/2026-11-25-curved-trajectories
git commit -F - <<'EOF'
feat: simulate circular and helical trajectories

Add an optional trajectory to the scenario (straight, circular,
helical) with the beam steered at the scene centre, and targets with a
height. The raw echo uses one platform position per pulse and the exact
range, a placement disc and a PRF check; straight requests keep their
exact serialisation and cache keys. Straight-track blocks run on a
curved track with a straight-equivalent platform and an amber warning,
so their model mismatch is visible. The equation model gains a
trajectory branch.

Plan A of three; Back-projection on a ground grid and the Scene UI
follow.

Refs: R-RAW-54..65, R-API-29, R-LNK-37, R-LNK-38, R-FOC-56, R-PRC-83, R-PTA-52, R-MDL-89, D-85
EOF
```

(The orchestrator adds to the `git add` line any extra web file T9 changed.)

## Execution log

Orchestrator notes, 2026-11-25/26. A new session resumes from here: read this section, `## Conventions`, and the task it starts.

### Done (gate re-run by the orchestrator)

- T1, T3 (wave 1): reds valid, recorded in `red.md` with hashes.
- T2 (wave 2): green. Two frozen values fixed with the user's ok (S2.3 expected 259.9998220 m; centre Doppler atol 1e-8 Hz), recorded in `red.md` as `changed:`.
- T4 (wave 3): green.
- T5 (wave 4): red valid, recorded; `test_target_beyond_the_far_edge_is_422_on_the_straight_track` passes by design (S4.4 regression guard).
- T6 (wave 5): green. Full suite: only the known catalog/model-count failures and the T7 tests.
- T7 (wave 6): green on `tests/routers/test_processing_curved.py`, `tests/stages/test_link_budget.py`, `tests/routers/test_processing*.py`, `tests/background`, `tests/schemas`. The full suite was not re-run after the last one-line fix; run it at the T8 gate.
- T8 (wave 7): green. Gate: full `uv run pytest` 2340 passed; ruff, format, lint-imports clean; red.md hashes intact.
- T9 (wave 8): green. Gate: `pnpm lint && pnpm typecheck && pnpm test` 329 passed; OpenAPI regeneration idempotent. Extra web files (typecheck-flagged or on the warning path): `web/src/components/processing/flow.ts`, `web/src/components/scene/TargetPlacementCard.tsx`, `web/src/lib/scenario/rawDataParams.ts` (`height: 0`, dropped by the server serializer); add them to `## Commit`.
- T10 (wave 9): Closing step 1 greps all 1; D-85 present.
- Final verification (automated): `uv run pytest` 2340 passed; ruff, format, lint-imports clean; web lint, typecheck, 329 tests pass; red.md hashes intact. Closing step 2 found no test citing R-RAW-02 or R-RAW-17; the orchestrator added comment citations to `api/tests/primitives/geometry/test_targets.py` and `api/tests/routers/test_processing.py` (add both to `## Commit`). Waiting for the user's manual check (S6).

### Decisions taken during execution

- `track_platform` was dropped: `scenario_groups` returns `trajectory` and, on a curved track, the straight-equivalent `platform` (altitude, velocity, PRF unchanged; squint 0; look angle atan(r_c / h_mid)). The curved path reads H, V_r, PRF from it.
- On a curved track the scene centre is `(0, trajectory.radius)`; `scene_ground_range = radius`.
- R-RAW-61 on the straight track is checked only when a target's height is non-zero; on a curved track against the start altitude (lowest point).
- `PointTarget.height` is the LAST field (after `rcs`), because existing code builds targets positionally.
- Placement radius and Doppler bandwidth on a helix use the start altitude H.
- The node warning: `core/blocks.py` has `STRAIGHT_TRACK_WARNING`, `BlockMeta.straight_track`, `track_warning(meta, curved)`; live in `routers/processing.py::run_processing`, background via `warning.txt` (`WARNING_FILE`) beside the stored views, read by `_stored_results`.
- Link budget on a curved track: R = centre_range(radius, H + climb/2), N_a = arc_pulse_count, exposure arc_span·radius/V; `Param("trajectory")` added to the link_budget stage (required by `tests/schemas/test_requests.py`).
- Integration edits by the orchestrator to pre-existing tests that pin a block's `scenario` tuple exactly: `tests/stages/test_range_compression.py::TestRawDataSource::test_block_metadata` (adds "trajectory" after "flight") and `tests/stages/test_point_target_analysis_2d.py::TestBlock::test_metadata` (adds "trajectory" at the end). Add both files to `## Commit`.

- T8 (orchestrator, 2026-11-26): `model/chapters.py` gets the new nodes (geometry; `arc_pulse_count` in timing); `track_doppler` is used by no stage, so it stays unplaced and joins the expected unused list in `tests/model/test_coverage.py` and `tests/routers/test_catalog.py`; `tests/model/test_docs.py::test_structure` count updated; a node holds one branch tag, so only helical-only items (`helix_climb_rate`, `input.pitch`, their edge) carry `trajectory:helical` and the other curved nodes are untagged (no `types.py` change). Add `api/src/sar_sim/model/chapters.py`, `api/tests/model/test_coverage.py`, `api/tests/model/test_docs.py` to `## Commit`.

### Known failures until T8

`tests/core/test_catalog.py` (test_modules_listed, test_primitive_names, test_references_cited), `tests/core/test_evaluate.py::test_tryable_count`, `tests/model/test_coverage.py` (2), `tests/model/test_docs.py` (2), `tests/model/test_graph.py::TestBuildModel::test_primitives_placed`, `tests/routers/test_catalog.py` (2). T8 places the 12 trajectory primitives (now also used by `link_budget`: `centre_range`, `arc_pulse_count`) as model nodes, adds the `trajectory` branch, updates these count assertions (derived by counting) and regenerates `docs/MODEL.md`.

### Remaining

T8 (wave 7), T9 (wave 8), T10 (wave 9), then `## Final verification` and `## Closing`. `## Commit` must also list `api/src/sar_sim/core/catalog.py`, `api/tests/stages/test_range_compression.py`, `api/tests/stages/test_point_target_analysis_2d.py`, `api/tests/core/test_catalog.py`, `api/tests/core/test_evaluate.py`, `api/tests/routers/test_catalog.py` and `docs/changes/archive/2026-11-25-curved-trajectories` (with `red.md`).
