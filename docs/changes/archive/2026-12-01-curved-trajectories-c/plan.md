---
status: done
slug: curved-trajectories-c
created: 2026-11-27
lane: feature
mode: sdd
extras: []
areas: [SCN, TGT, PRE, API, LNK, DAT, BG]
constitution: v1.0
---

# Plan: Circular and helical trajectories, plan C (Scene UI and presets)

## Context

Plans A and B (archived in `docs/changes/archive/2026-11-25-curved-trajectories/` and `docs/changes/archive/2026-11-27-curved-trajectories-b/`) let the API simulate and focus circular and helical tracks, but the web app cannot set a trajectory, so none of it is reachable in the app. Plan C closes that gap. `scene_geometry` takes the trajectory: on a curved track it computes its straight cards on the straight-equivalent platform and returns a `track` record built from the existing trajectory primitives. The web scenario gains a top-level trajectory (key `v10`), a Trajectory group, a Track card, a curved 3D mode, a curved placement map and a height column, and it sends the trajectory with every request. Two built-in drone presets, circular and one-turn helical, focus one centre target live with ground Back-projection. The equations are in `docs/theory/curved-trajectories.md` (Approved).

## Review

### Assumptions

- A1: State of the art not surveyed (Web research unchecked): assumes the Scene UI needs no outside convention for showing circular-SAR tracks (how other tools draw the disc and track). Tasks: none.
- A2 [high]: The new API names are `SceneGeometryParams.trajectory` and `SceneGeometryOut.track: SceneTrackOut | None`, with the fields `kind, radius, start_angle, arc_span, pitch, climb_rate, scene_centre, positions, arc_duration, num_pulses, mid_altitude, centre_range, depression_angle, placement_radius, doppler_bandwidth, prf_below_doppler_bandwidth`. The function `scene_track` and the dataclass `SceneTrack` go in `api/src/sar_sim/stages/scene_geometry.py`, because the names mirror the theory symbols and `raw_data_grid`'s fields. Tasks: T1, T4. Instead: nest the curved fields under `scene_geometry`'s existing fields with a `curved_` prefix.
- A3 [high]: Three new pure web modules: `web/src/lib/scenario/trajectory.ts` (the UI trajectory, its parse, its body and the bound messages), `web/src/lib/scene/placement.ts` (disc clamp, outside check, arc split, height check) and `web/src/lib/scene/curvedModel.ts` (the curved 3D model), each with Vitest. They exist because C-16 wants pure logic in `lib/` with tests. Tasks: T3, T5. Instead: put the helpers inside the components (untestable under the node-only Vitest).
- A4 [high]: The two curved presets are excluded from `test_presets.py`'s measured-SNR check (as the drone already is). An `## Open` bullet in `docs/DECISIONS.md` records the gap: Point-target analysis reads 17.0 dB on the circular drone's 48-px ground patch against an ideal 104.8 dB (measured at HEAD 2f71e01). The peak and IRW checks stay. Tasks: T2, T12. Instead: fix the ground-image SNR measurement in this plan (a PTA change, outside the confirmed scope).
- A5: Preset names "Circular drone (X-band)" and "Helical drone, one turn (X-band)", placed after "Drone, wide beam (X-band)", with `chirpRateErrorPercent` 1 (200 / (K T²) with K T² = 200, the file's own rule), look angle 45 deg and squint 0 (unused on a curved track). Tasks: T7.
- A6: The polyline has N = min(256, max(2, ceil(64 · Δφ / π) + 1)) points (129 for one turn), because that is smooth at the 3D view's size. Tasks: T4.
- A7: The bound messages read "Radius must be 10 m to 1000 km.", "Start angle must be −360° to 360°.", "Arc span must be above 0° and at most 3600°.", "Pitch must be above 0 m and at most 10 km."; the height message reads "z must stay more than 10 m below the platform (lowest altitude <H> m).", matching the API's wording. Tasks: T3, T5.
- A8: The hooks `useSceneGeometry`, `useRawDataGrid` and `useLinkBudget` and the bodies `toSceneGeometryBody`, `toRawDataParams` and `toLinkBudgetBody` each gain a trailing `trajectory: TrajectoryUi` argument. Tasks: T6, T8.
- A9: The new `test_presets.py` rows add about 3 minutes to the full `uv run pytest` (6 runs of about 28 s, all `@pytest.mark.slow`). Tasks: T2.

### Files touched

- `api/src/sar_sim/stages/`: `scene_geometry.py` (`SceneTrack`, `scene_track`; the stage's `Param("trajectory")` if needed). (A2)
- `api/src/sar_sim/schemas/`: `scene.py` (trajectory field, validator, serializer, `SceneTrackOut`).
- `api/src/sar_sim/routers/`: `stages.py` (curved branch of `_run_scene_geometry`).
- `api/tests/`: `stages/test_scene_track.py`, `routers/test_scene_track.py` (new), `routers/test_presets.py`.
- `web/src/lib/api/`: `openapi.json`, `schema.d.ts` (regenerated), `client.ts` (type aliases, if missing).
- `web/src/lib/scenario/`: `trajectory.ts` (new, A3), `targets.ts`, `scenarioStore.ts`, `sceneParams.ts`, `rawDataParams.ts`, `linkBudget.ts`, `presets.ts` and their tests (`trajectory.test.ts`, `targets.test.ts`, `scenarioStore.test.ts`, `presetStore.test.ts`, `presets.test.ts` new; `sceneParams.test.ts`, `rawDataParams.test.ts`, `linkBudget.test.ts` extended).
- `web/src/lib/scene/`: `placement.ts`, `curvedModel.ts` and their tests (new, A3).
- `web/src/lib/`: `useSceneGeometry.ts`, `useRawDataGrid.ts`, `useLinkBudget.ts`, `processing/request.ts`, `processing/graph.ts`, `datasets/datasetScenario.ts` (+test), `model/branches.ts` (+test), `model/tryEquation.ts`. (A8)
- `web/src/test/`: `scenario.ts` (fixture gains `trajectory`).
- `web/src/components/scene/`: `SceneWorkspace.tsx`, `SceneParameterPanel.tsx`, `SceneDerived.tsx`, `LinkBudgetCard.tsx`, `SceneView3D.tsx`, `geometry3d.ts`, `sceneElements.ts`, `TargetPlacementCard.tsx`, `TargetMap.tsx`.
- `web/src/components/processing/`: `NodeDetails.tsx`, `TargetsTable.tsx` (and its parent), `BackgroundBar.tsx`, `BlockParamsForm.tsx` (comment only).
- `web/src/components/params/`: `NumberField.tsx` (a `disabled` prop, only if it has none).
- `docs/`: `spec/scene.md`, `spec/targets.md`, `spec/presets.md`, `spec/api.md`, `spec/link-budget.md`, `spec/datasets.md`, `spec/background.md`, `DECISIONS.md` (D-87, D-88, one Open bullet, A4).

### Risks

- A live drone run takes about 28 s on the development machine (48² pixels × 50 266 pulses through ground Back-projection), so "live" is slow. Mitigation: accepted for this plan; a smaller patch (40 px) or FFBP is the later fix.
- From T6 (wave 4) until wave 6, `pnpm typecheck` fails (the `TargetUi.heightM` field, the new hook arguments, the preset objects). Mitigation: waves 4 and 5 gate on Vitest only; the full typecheck gates after wave 6.
- `TargetMap.tsx` (544 lines of D3) is built around the straight band; the curved branch can break the straight map. Mitigation: T10 keeps every straight code path as it is and adds the curved branch beside it; the manual check covers both.
- Riskiest task: T10 (map and tables), because it rewires drag, double-click and the y domain of a large D3 component.

## User stories

CD = the circular drone of `api/tests/scenes.py` (9.6 GHz, L_a = W_a = 0.1 m, H 200 m, V_r 15 m/s, PRF 400 Hz, T 2 us, K 50 MHz/us, f_s 120 MHz; r_c 300 m, phi_0 0, Delta phi 2 pi). H1 = the same drone on a one-turn helix (Delta phi 2 pi, P 20 m).

### S1: Scene geometry returns the curved track

Given a scenario with a circular or helical trajectory, when `POST /stages/scene_geometry` runs, then it returns the straight cards of the straight-equivalent platform and a `track` record (polyline, scene centre, R_c and psi at the middle of the arc, arc time, pulses, v_z, placement radius and B_D at the start altitude, PRF flag); on a straight track `track` is null and nothing else changes.
Validation: automated `api/tests/routers/test_scene_track.py` and `api/tests/stages/test_scene_track.py`
Refs: R-SCN-01, R-SCN-54, R-SCN-55, R-SCN-56, R-SCN-57, R-API-03, R-API-04, R-API-31

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S1.1 | CD, `track.centre_range` | 360.555 m | published: docs/theory/curved-trajectories.md Test-case candidates (eq. (8)) | rtol 1e-5 |
| S1.2 | CD, `track.depression_angle` | 33.6901 deg (0.588003 rad) | published: same table | atol 1e-5 rad |
| S1.3 | CD, `track.arc_duration`, `track.num_pulses` | 125.664 s; 50 266 | analytic: 2 pi 300 / 15; floor(125.6637 x 400) + 1 (eq. (5), n = 0 ... floor) | rtol 1e-5; exact |
| S1.4 | CD, `track.climb_rate` | 0 m/s | analytic: circle | exact |
| S1.5 | H1, `track.climb_rate` | 0.159155 m/s | published: same table (eq. (4)) | rtol 1e-5 |
| S1.6 | H1, first and last polyline points | (300, 300, 200) m and (300, 300, 220) m | analytic: eq. (2), (3) at phi_0 and phi_0 + 2 pi | atol 1e-6 m |
| S1.7 | H1, `track.centre_range` (middle, h = 210 m) | 366.197 m | analytic: sqrt(300^2 + 210^2) | rtol 1e-5 |
| S1.8 | CD, every polyline point | horizontal distance to (0, 300) = 300 m; z = 200 m; 2 to 256 points | property: eq. (2) | atol 1e-6 m |
| S1.9 | CD, `track.scene_centre` | (0, 300, 0) m | analytic: scene centre (0, r_c) | exact |
| S1.10 | CD, `track.placement_radius`, `track.doppler_bandwidth`, `track.prf_below_doppler_bandwidth` | equal to `raw_data_grid`'s `placement_radius`, `doppler_bandwidth`, `prf_below_doppler_bandwidth` for the same scenario and a centre target | property: one definition (eq. (19), eq. (20)) | rtol 1e-12; equal |
| S1.11 | CD, the straight fields (e.g. `closest_range`, `exposure_time`) | equal to `scene_geometry` of the straight-equivalent platform (squint 0, look angle atan(300/200)) with no trajectory | property: D-85 equivalence | rtol 1e-12 |
| S1.12 | default straight scenario with and without `trajectory: {kind: "straight"}` | identical responses, `track` null, identical cache key | property: R-API-29 | equal |
| S1.13 | CD with `radius` 5 m | 422 | property: R-RAW-60 bound [10, 1e6] m | exact |

### S2: Two drone presets that run live and focus

Given the built-in presets "Circular drone (X-band)" and "Helical drone, one turn (X-band)", when each runs its graph Raw data -> Back-projection (`grid = ground`, `region = targets`, `patch_size` 48, `window` rectangular) -> Point-target analysis (2D), then it runs live (no background reason), and the centre target focuses with and without receiver noise.
Validation: automated `api/tests/routers/test_presets.py` (new rows, `@pytest.mark.slow`)
Refs: R-PRE-03, R-PRE-06, R-PRE-07, R-PRE-23, R-PRE-24, R-PRE-25

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S2.1 | circle, `raw_data_grid` | (first_pulse, num_pulses, first_sample, num_samples) = (0, 50266, 168, 242); 12 164 372 <= 2^24 | reference: `raw_data_grid` at HEAD 2f71e01 (code not changed by this plan) | exact |
| S2.2 | helix, `raw_data_grid` | (0, 50266, 168, 251); 12 616 766 <= 2^24 | reference: same | exact |
| S2.3 | each preset's graph | `_background_reason` None; ground work 48^2 x 50266 = 115 812 864 <= 2^27 | analytic | exact |
| S2.4 | circle, measured IRW of both cuts | 6.7281 mm | published: theory Test-case candidates (eq. (22), CD rectangular) | rtol 0.1 |
| S2.5 | circle, measured PSLR of both cuts | -7.900 dB | published: same | atol 1 dB |
| S2.6 | helix, measured IRW of both cuts | the analysis's `expected_irw` of the same cut | reference: Point-target analysis expected cuts (eq. (22), plan B code) | rtol 0.1 |
| S2.7 | each preset, receiver noise on (seed 1) | peak within 0.1 IRW of the noise-free run | property: R-PRE-07 | 0.1 IRW |

### S3: Trajectory selector and Track card

Given the Scene workspace, when the user switches the trajectory from Straight to Circular and then Helical, then a Trajectory group shows radius, start angle and arc span (and the pitch on the helix); the look angle and squint are disabled with "Not used: the beam is steered at the scene centre"; the flight interval is replaced by the arc time and pulse count; the Azimuth card is replaced by a Track card (r_c, phi_0, Delta phi, P and v_z on the helix, arc time, pulses, R_c, psi, rho_fp, B_D vs PRF with an amber badge when PRF < B_D, each row with a "?"); the Range sampling and Range resolution cards are subtitled "straight-equivalent platform"; switching back to Straight restores the earlier look angle and squint.
Validation: automated `web/src/lib/scenario/trajectory.test.ts` (S3.1-S3.4); manual: load the circular preset, then switch kinds in the Scene workspace and check each item; set PRF 200 Hz and see the amber badge.
Refs: R-SCN-34, R-SCN-58, R-SCN-59, R-SCN-60, R-SCN-61, R-SCN-62, R-SCN-63, R-TGT-33

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S3.1 | `toTrajectoryBody({kind: "circular", radiusM: 300, startAngleDeg: 90, arcSpanDeg: 360, pitchM: 20})` | `{kind: "circular", radius: 300, start_angle: pi/2, arc_span: 2 pi}` (no pitch) | analytic: deg -> rad | 1e-12 |
| S3.2 | same with `kind: "helical"` | the same plus `pitch: 20` | analytic | 1e-12 |
| S3.3 | `kind: "straight"` | `null` | property: R-API-29 | equal |
| S3.4 | `trajectoryIssues({radiusM: 5, ...})`, `arcSpanDeg: 0`, `arcSpanDeg: 3700`, `startAngleDeg: 400`, `pitchM: 0` on a helix | one message per field naming its bound | property: R-RAW-60 bounds | equal |
| S3.5 | PRF 200 Hz on CD | Track card amber "PRF below B_D" (B_D 239.2 Hz) | property: R-RAW-63 | manual |

### S4: The 3D view on a curved track

Given a curved trajectory, when the Scene 3D view renders, then it draws the track polyline (circle or helix) with a cone at the start, its dashed ground projection, the scene centre, the shaded placement disc, the beam line from the mid-arc position to the centre tagged R_c with the psi arc and the H drop line, and the targets at their height z with drop lines; it hides P1, P2, the zero-Doppler plane, the squint and look arcs, the beam fan, the footprint, the swath, the synthetic aperture, the stretch slider and the "Not to scale" badge; the legend lists start, R_c, psi, H, r_c and rho_fp with true values and "?"; the camera presets are "3/4 view", "Top", "Side" and "Fit". On the straight track a target with z != 0 is drawn at z with a drop line.
Validation: manual: load each drone preset and the default preset with a target at z = 500 m; check every element and camera preset. Pure helpers by Vitest (`web/src/lib/scene/curvedModel.test.ts`).
Refs: R-SCN-38, R-SCN-39, R-SCN-51, R-SCN-64, R-SCN-65, R-SCN-66, R-SCN-67

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S4.1 | `buildCurvedModel(track, targets)` on a CD-like track record (positions [[300, 300, 200], [0, 600, 200], [-300, 300, 200]]) | `model.track` equals `track.positions`, `model.groundTrack` the same with z = 0, `model.centre` = [0, 300, 0] | property: true scale, no stretch | 1e-9 |
| S4.2 | `targetPoint({alongTrackM: 10, crossTrackM: -5, heightM: 3, ...}, 300)` | `[10, 295, 3]` | analytic: (dx, r_c + dy, z) | 1e-9 |
| S4.3 | `targetPoint` of a target at dx = 0, dy = 0, z = 500 m with centre y = 28 284 m | `[0, 28284, 500]` | analytic | 1e-9 |

### S5: The placement map on a curved track

Given a curved trajectory, when the Target placement card renders, then the map draws the shaded placement disc, the scene-centre cross, the track's ground projection (solid over the arc, dashed for the rest of the circle) and the start position with a direction arrow, fits the whole circle first and offers "Fit disc"; dragging clamps to the disc; double-click adds only inside it; a row whose sqrt(dx^2 + dy^2) exceeds rho_fp is amber with "Outside the placement disc (rho_fp = ... m)"; the flight lines, illumination bars, "seen from", "outside the flight" and aperture lines are hidden; the SNR lines and matrix size stay.
Validation: automated `web/src/lib/scene/placement.test.ts` for the clamp and the check; manual for the drawing.
Refs: R-TGT-05, R-TGT-06, R-TGT-09, R-TGT-10, R-TGT-11, R-TGT-15, R-TGT-18, R-TGT-19, R-TGT-20, R-TGT-22, R-TGT-23, R-TGT-34, R-TGT-35, R-TGT-36, R-TGT-37, R-TGT-38

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S5.1 | `clampToDisc({dx: 30, dy: 40}, 25)` | `{dx: 15, dy: 20}` | analytic: radial projection, 50 -> 25 | 1e-12 |
| S5.2 | `clampToDisc({dx: 3, dy: 4}, 25)` | unchanged | analytic | exact |
| S5.3 | `clampToDisc({dx: 0, dy: 0}, 25)` | `{dx: 0, dy: 0}` | analytic | exact |
| S5.4 | `outsideDisc({dx: 30, dy: 40}, 49.9)`, `(..., 50)` | true, false | analytic: 50 m | exact |
| S5.5 | `trackGroundArc(0, Math.PI)`; `trackGroundArc(0, 6 * Math.PI)` | `{flown: [0, pi], rest: [pi, 2 pi]}`; `{flown: [0, 2 pi], rest: null}` | analytic | 1e-12 |

### S6: Target height

Given any trajectory, when the user types z in the placement table, then the value is kept in whole metres, sent as `height` to every request, kept by drag, shown in the Processing targets table, and flagged amber with the API's wording when z >= lowest platform altitude - 10 m.
Validation: automated `web/src/lib/scenario/targets.test.ts`, `web/src/lib/scenario/rawDataParams.test.ts`; manual for the table.
Refs: R-TGT-39, R-TGT-40

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S6.1 | `parseTargets([{alongTrackM: 0, crossTrackM: 0, amplitude: 1, rcsDbsm: 10}])` | `heightM` 0 | property: migration default | exact |
| S6.2 | `parseTargets` of a target with `heightM: 12.6` | `heightM` 13 | analytic: whole metres | exact |
| S6.3 | `toRawDataParams` of a target with `heightM: 5` | `height: 5` | analytic | exact |
| S6.4 | `heightIssue(190, 200)`, `heightIssue(189, 200)` | a message naming 200 m; null | analytic: 190 >= 200 - 10 | exact |

### S7: Scenario key v10

Given a browser holding `sar-sim:scenario:v9` (or older), when the app loads, then it migrates it to `sar-sim:scenario:v10` with a straight trajectory (radius 300 m, start 0 deg, span 360 deg, pitch 20 m) and z = 0 on every target; saved presets without these fields load with the same defaults.
Validation: automated `web/src/lib/scenario/scenarioStore.test.ts`, `web/src/lib/scenario/presetStore.test.ts`
Refs: R-API-21, R-API-22, R-API-32

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S7.1 | `parseScenario` of a v9 object (no trajectory) | `trajectory` = `DEFAULT_TRAJECTORY` (straight, 300, 0, 360, 20) | property: migration default | equal |
| S7.2 | `STORAGE_KEY`; `LEGACY_KEYS[0]` | `"sar-sim:scenario:v10"`; `"sar-sim:scenario:v9"` | user: Q7 | equal |
| S7.3 | a saved preset without `trajectory` | loads with `DEFAULT_TRAJECTORY` | property | equal |

### S8: Requests carry the trajectory

Given a curved trajectory, when the app requests `scene_geometry`, `raw_data_grid`, `link_budget` or a processing run, then each body carries the same `trajectory` in SI; on the straight track each body has `trajectory: null` (scene geometry and link budget) or no change at all; the Link budget card's R row reads "Slant range to the scene centre R_c (middle of the arc)".
Validation: automated `web/src/lib/scenario/sceneParams.test.ts`, `linkBudget.test.ts`, `rawDataParams.test.ts`; manual for the card label.
Refs: R-API-04, R-LNK-39

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S8.1 | `toSceneGeometryBody`, `toLinkBudgetBody`, `toRawDataParams` on a CD-like scenario | the same `trajectory` object in all three | property | equal |
| S8.2 | the same on the default scenario | `trajectory: null` | property: R-API-29 | equal |

### S9: Sub-aperture fields in the app

Given a curved trajectory and a Back-projection node with `grid = ground`, when the user opens its form, then the sub-aperture centre and span fields (degrees) are shown; on the straight track they are hidden.
Validation: manual: circular preset, open the Back-projection node. (Field filtering already pinned by `web/src/lib/processing/blocks.test.ts`.)
Refs: R-PRC-84

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S9.1 | circular preset, BP node | both fields visible | user: plan B decision 3 | manual |

### S10: Data sets and the model

Given a curved trajectory, when the user applies the ERS-1 data set, then the trajectory is backed up and set to straight, and restoring brings it back; `/model` lights the scenario's trajectory branch; and a background job sent for `long_backprojection` says so in the job bar.
Validation: automated `web/src/lib/datasets/datasetScenario.test.ts`, `web/src/lib/model/branches.test.ts`; manual for the job bar (S10.3)
Refs: R-DAT-46, R-DAT-47, R-MDL-89, R-BG-90

| Case | Input | Expected | Origin | Tolerance |
| --- | --- | --- | --- | --- |
| S10.1 | `applyDataset` on a circular scenario, then `restoreSimulated` | kind straight after apply; circular after restore | property | equal |
| S10.2 | `scenarioBranches` of a helical scenario | `trajectory: ["helical"]` | property: R-MDL-89 | equal |
| S10.3 | circular preset with `patch_size` 128 (work 8.2e8 > 2^27), run | job bar: "Ground back-projection over the live work cap (2^27 pixel-pulses): running in the background" | property: R-BG-88 | manual |

## Decisions

| # | Decision | Choice | Why | Ref |
| --- | --- | --- | --- | --- |
| 1 | Where the curved geometry comes from | `scene_geometry` takes the trajectory, computes its straight cards on the straight-equivalent platform and returns a `track` record from the existing primitives | one implementation of each equation; the cards match what the straight blocks assume | `decisions/01-curved-scene-geometry.md` |
| 2 | Straight-only parts on a curved track | look angle and squint disabled with a note (values kept); flight controls replaced by arc time and pulses; Range cards kept with the subtitle "straight-equivalent platform"; Azimuth card replaced by a Track card with an amber PRF < B_D badge | K_a, T_a, L_s and ρ_a describe a straight aperture | Q2 |
| 3 | 3D view on a curved track | true-scale track, cone, ground projection, centre, disc, beam line R_c with ψ arc and H drop, targets at z with drop lines; straight elements and the stretch hidden; tags Start, R_c, ψ, H, r_c, ρ_fp; cameras 3/4, Top, Side, Fit; straight view also draws z | the CSAR geometry at a glance | Q3 |
| 4 | Placement map on a curved track | disc, centre cross, ground track (solid flown, dashed rest), start arrow; fits the circle, "Fit disc" button; radial clamp; double-click only inside; amber outside-disc row; flight and illumination lines hidden; SNR and matrix size kept | the disc replaces the band | Q4 |
| 5 | Height | z column on every track, whole metres, default 0, kept on drag, amber at z ≥ H_min − 10 m; also in the Processing targets table, read from the scenario | layover also exists on the straight track; no API change | Q5 |
| 6 | Drone presets | circle = CD; helix = one turn of pitch 20 m; one centre target; radar equation; graph Raw data → Back-projection group (Range correlation, then Back-projection: ground, targets, patch 48, rectangular) → Point-target analysis (2D) | both live with margin and the published J0 values | `decisions/02-drone-presets.md` |
| 7 | Small points | top-level `trajectory` kept when straight and sent as null; Trajectory group after Platform with amber bounds; key v10 with migration, saved presets parse to defaults; data set backs up and resets the trajectory; link budget gets the trajectory and the R_c label; BP form gets the kind; `/model` lights the kind; `long_backprojection` job-bar text and the presum help text; stale z = 0 assumptions removed | each the obvious default | Q7 |

## Out of scope

- Real circular data (`docs/circular/inputData.mat`), because it is plan D.
- 3-D voxel imaging, helix height resolution and the beam footprint as it rotates over the arc, because the app's views are 2-D.
- Changing the canvas graph when the trajectory kind changes, because the straight blocks already run on a curved track with the amber warning (plan A, decision 6); only the two presets bring the Back-projection graph.
- Animating the platform along the track, and dragging the track (radius or start angle) on the map or in 3D, because the form sets them.
- Clockwise flight, motion errors and measured per-pulse tracks.
- A `height` field in `RawTargetOut`, because the Processing table reads z from the scenario.
- FFBP, polar format, and changes to the work cap or the Back-projection defaults.
- Fixing the measured SNR of ground Back-projection patches (A4), because it is a Point-target analysis change.

## Areas touched

| Area | Prefix | File | Why |
| --- | --- | --- | --- |
| Scene geometry | SCN | `docs/spec/scene.md` | track record, Trajectory group, Track card, curved 3D view |
| Targets and flight | TGT | `docs/spec/targets.md` | curved map, disc, z column |
| Presets | PRE | `docs/spec/presets.md` | two drone presets |
| API and state | API | `docs/spec/api.md` | request groups, scene_geometry key, v10 storage |
| Link budget | LNK | `docs/spec/link-budget.md` | R_c label |
| Real data sets | DAT | `docs/spec/datasets.md` | trajectory in the backup |
| Background processing | BG | `docs/spec/background.md` | job-bar text of `long_backprojection` |

## Constitution check

| Principle | Level | Applies because | Result |
| --- | --- | --- | --- |
| C-01 | MUST | code, docs and UI text are written | pass: English only |
| C-02, C-05, C-06 | MUST | this is a plan | pass: grilled, explicit plan, approval asked |
| C-03, C-04 | MUST | not a minor change (new API field, many files) | pass: planned |
| C-07, C-08, C-09, C-10 | MUST | the change is committed | pass: one commit, posted by the orchestrator, no co-author trailer |
| C-11 | MUST | `scene_track` composes existing primitives | pass: no new primitive; the equations stay in their registered primitives |
| C-12 | MUST | new modules in `web/src/lib/scene/` and a stage function | pass: `lib/` never imports `components/`; the stage imports only primitives and core |
| C-13 | MUST | the API returns the track | pass: SI; at most 256 × 3 floats; types regenerated from OpenAPI |
| C-14 | MUST | three fetch hooks change | pass: the trajectory joins each `useApiResult` input |
| C-15 | MUST | new UI | pass: glass panels, opaque dark canvases |
| C-16 | MUST | new and changed pure `lib/` modules | pass: a `<module>.test.ts` beside each |
| C-17 | MUST | the new preset runs take about 28 s | pass: `@pytest.mark.slow` |
| C-18 | MUST | done-when | pass: full `uv run pytest`, `uv run lint-imports`, `pnpm test` |
| C-19 | MUST | the track quantities are computed | pass: eq. (2), (4), (5), (8), (19), (20) of the Approved theory doc |

## Spec delta

Area: SCN (`docs/spec/scene.md`)
### ADDED
Group `### Geometry stage`:
- **R-SCN-54** WHERE the trajectory is curved THE SYSTEM SHALL compute every straight-track value of `scene_geometry` on the straight-equivalent platform of R-FOC-56 (velocity V_r, squint 0, look angle atan(r_c / h_mid)).
- **R-SCN-55** WHERE the trajectory is curved THE SYSTEM SHALL return from `scene_geometry` a `track` record holding the kind, r_c, phi_0, Delta phi and P of the trajectory, the scene centre (0, r_c, 0) in m and the platform positions of docs/theory/curved-trajectories.md eq. (2) at 2 to 256 equally spaced times over the arc, both ends included.
- **R-SCN-56** WHERE the trajectory is curved THE SYSTEM SHALL return in the `track` record the arc time and pulse count of docs/theory/curved-trajectories.md eq. (5) and the climb rate of docs/theory/curved-trajectories.md eq. (4), 0 on a circle.
- **R-SCN-57** WHERE the trajectory is curved THE SYSTEM SHALL return in the `track` record the slant range R_c of docs/theory/curved-trajectories.md eq. (8) and the depression angle at the middle of the arc, and the placement radius of docs/theory/curved-trajectories.md eq. (19), the Doppler bandwidth of docs/theory/curved-trajectories.md eq. (20) and `prf_below_doppler_bandwidth` at the start altitude, equal to those of `raw_data_grid`.
Group `### Inputs`:
- **R-SCN-58** THE SYSTEM SHALL offer in the Scene workspace, after the Platform group, a Trajectory group with the kind Straight, Circular or Helical and, on a curved track, the radius r_c (m), the start angle phi_0 (degrees) and the arc span Delta phi (degrees), plus the pitch P (m per turn) on the helix.
- **R-SCN-59** IF a typed trajectory value lies outside the bounds of R-RAW-60 THEN THE SYSTEM SHALL flag its field in amber with the bound.
- **R-SCN-60** WHILE the trajectory is curved THE SYSTEM SHALL disable the look angle and squint inputs with the note "Not used: the beam is steered at the scene centre" and keep their values.
Group `### Derived cards`:
- **R-SCN-61** WHILE the trajectory is curved THE SYSTEM SHALL show, in place of the Azimuth card, a Track card listing r_c, phi_0, Delta phi, P and v_z (helix only), the arc time, the pulses, R_c, the depression angle, rho_fp and B_D against the PRF, each row with a "?" button.
- **R-SCN-62** WHILE the trajectory is curved and `prf_below_doppler_bandwidth` is true THE SYSTEM SHALL badge the B_D row of the Track card "PRF below B_D" in amber.
- **R-SCN-63** WHILE the trajectory is curved THE SYSTEM SHALL subtitle the Range sampling and Range resolution cards "straight-equivalent platform".
Group `### 3D view`:
- **R-SCN-64** WHILE the trajectory is curved THE SYSTEM SHALL draw the 3D figure at true scale with the track polyline, a cone at its start, its dashed ground projection, the scene centre, the shaded placement disc, the beam line from the middle of the arc to the scene centre with the depression arc and the H drop line, and the targets.
- **R-SCN-65** WHILE the trajectory is curved THE SYSTEM SHALL hide P1, P2, the zero-Doppler plane, the squint and look arcs, the beam fan, the footprint, the swath, the synthetic aperture, the azimuth stretch controls and the "Not to scale" badge.
- **R-SCN-66** WHILE the trajectory is curved THE SYSTEM SHALL tag the figure only with Start, R_c, psi, H, r_c and rho_fp and list each in the legend with its true value and a "?" button.
- **R-SCN-67** WHILE the trajectory is curved THE SYSTEM SHALL offer the camera presets "3/4 view", "Top", "Side" and "Fit".
### MODIFIED
- **R-SCN-01**
  - Was: THE SYSTEM SHALL model the scene as a flat Earth with a straight track and a side-looking airborne SAR, using the rectilinear range of docs/theory/scene-geometry.md eq. (9) with V_s = V_g = V_r.
  - Now: THE SYSTEM SHALL model the scene as a flat Earth with a side-looking airborne SAR on a straight track, using the rectilinear range of docs/theory/scene-geometry.md eq. (9) with V_s = V_g = V_r, or on the circular or helical track of R-RAW-54.
- **R-SCN-34**
  - Was: THE SYSTEM SHALL show an Azimuth card listing lambda, the azimuth and elevation beamwidth, the Doppler centroid, the Doppler bandwidth, the oversampling PRF/Delta f_dop, K_a, T_a, L_s, rho_a, the azimuth samples per target and the real-aperture resolution.
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL show an Azimuth card listing lambda, the azimuth and elevation beamwidth, the Doppler centroid, the Doppler bandwidth, the oversampling PRF/Delta f_dop, K_a, T_a, L_s, rho_a, the azimuth samples per target and the real-aperture resolution.
- **R-SCN-38**
  - Was: THE SYSTEM SHALL draw a schematic 3D figure of the acquisition geometry in the style of Cumming and Wong Fig. 4.1, with the sensor path, the radar track, P1 and P2, the nadir, R, R_0, the squint and look arcs, the plane of zero Doppler, G, X, the beam fan, the footprint, the near and far edges, the swath, the synthetic aperture and the target.
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL draw a schematic 3D figure of the acquisition geometry in the style of Cumming and Wong Fig. 4.1, with the sensor path, the radar track, P1 and P2, the nadir, R, R_0, the squint and look arcs, the plane of zero Doppler, G, X, the beam fan, the footprint, the near and far edges, the swath, the synthetic aperture and the target.
- **R-SCN-39**
  - Was: THE SYSTEM SHALL draw the placed point targets as dots in the 3D view.
  - Now: THE SYSTEM SHALL draw the placed point targets as dots in the 3D view at their height z, each with a vertical line to the ground when z is not 0.
- **R-SCN-51**
  - Was: THE SYSTEM SHALL offer the camera presets "3/4 view", "Cross-track", "Footprint" and "Fit".
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL offer the camera presets "3/4 view", "Cross-track", "Footprint" and "Fit".
### REMOVED
- none
### Index and glossary
- In `docs/spec/scene.md` `## Assumptions`, replace "The Earth is flat and targets lie on the ground (z = 0); curved-Earth equations are not used." by "The Earth is flat; curved-Earth equations are not used."

Area: TGT (`docs/spec/targets.md`)
### ADDED
Group `### Target placement map`:
- **R-TGT-34** WHILE the trajectory is curved THE SYSTEM SHALL draw on the map the shaded placement disc of radius rho_fp around the scene centre, the scene-centre cross, the ground projection of the track, solid over the arc flown and dashed over the rest of its circle, and the start position with an arrow in the flight direction.
- **R-TGT-35** WHILE the trajectory is curved THE SYSTEM SHALL clamp a dragged target radially to the placement disc and add a double-clicked target only inside it.
- **R-TGT-36** WHILE the trajectory is curved THE SYSTEM SHALL fit the first view of the map to the track circle and offer a "Fit disc" button that zooms to the placement disc.
- **R-TGT-37** IF the trajectory is curved and a target lies farther than rho_fp from the scene centre THEN THE SYSTEM SHALL flag its row in amber with "Outside the placement disc (rho_fp = <value> m)".
- **R-TGT-38** WHILE the trajectory is curved THE SYSTEM SHALL hide the flight lines, the illumination bars and each row's aperture fraction, platform interval and outside-the-flight warning.
- **R-TGT-39** THE SYSTEM SHALL show a z (m) column in the placement table and in the Processing targets table, in whole metres, default 0, and keep z when the target is dragged.
- **R-TGT-40** IF a target's z is at least the lowest platform altitude minus 10 m THEN THE SYSTEM SHALL flag its row in amber naming that altitude.
Group `### Flight interval`:
- **R-TGT-33** WHILE the trajectory is curved THE SYSTEM SHALL show, in place of the flight controls, the arc time (s) and the pulse count.
### MODIFIED
- **R-TGT-05**
  - Was: THE SYSTEM SHALL keep each target as an offset from the scene centre (0, G), moving it with the centre when the Scene changes.
  - Now: THE SYSTEM SHALL keep each target as an offset from the scene centre, (0, G) on the straight track and (0, r_c) on a curved track, moving it with the centre when the Scene changes.
- **R-TGT-06**
  - Was: THE SYSTEM SHALL bound the cross-track placement by the near and far ground range of the current Scene (`near_ground_range` and `far_ground_range` of `scene_geometry`), and leave the along-track placement without a footprint bound.
  - Now: WHERE the trajectory is straight THE SYSTEM SHALL bound the cross-track placement by the near and far ground range of the current Scene (`near_ground_range` and `far_ground_range` of `scene_geometry`), and leave the along-track placement without a footprint bound.
- **R-TGT-09**
  - Was: THE SYSTEM SHALL draw on the map the Near and Far edges of the footprint as lines, shade the band between them and draw the scene centre G as a dashed line.
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL draw on the map the Near and Far edges of the footprint as lines, shade the band between them and draw the scene centre G as a dashed line.
- **R-TGT-10**
  - Was: WHEN the user drags a target THE SYSTEM SHALL move it, clamped to the band and rounded to whole metres, and commit it only on the drop.
  - Now: WHEN the user drags a target THE SYSTEM SHALL move it, clamped to the band on the straight track, rounded to whole metres, and commit it only on the drop.
- **R-TGT-11**
  - Was: WHEN the user double-clicks inside the band THE SYSTEM SHALL add a target there.
  - Now: WHEN the user double-clicks inside the band on the straight track THE SYSTEM SHALL add a target there.
- **R-TGT-15**
  - Was: IF the user types a Delta y outside the band THEN THE SYSTEM SHALL flag the row in amber.
  - Now: IF the trajectory is straight and the user types a Delta y outside the band THEN THE SYSTEM SHALL flag the row in amber.
- **R-TGT-18**
  - Was: THE SYSTEM SHALL show in each row the aperture fraction as a percentage and the platform interval from which the target is seen.
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL show in each row the aperture fraction as a percentage and the platform interval from which the target is seen.
- **R-TGT-19**
  - Was: IF the zero-Doppler position of a target is outside the flight THEN THE SYSTEM SHALL warn in its row.
  - Now: IF the trajectory is straight and the zero-Doppler position of a target is outside the flight THEN THE SYSTEM SHALL warn in its row.
- **R-TGT-20**
  - Was: THE SYSTEM SHALL offer the flight as Auto (default) or Manual, with Start x and Stop x in km in Manual.
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL offer the flight as Auto (default) or Manual, with Start x and Stop x in km in Manual.
- **R-TGT-22**
  - Was: THE SYSTEM SHALL mark the flight on the map with sky-blue Start and Stop lines, dashed in Auto and draggable in Manual, a drop committing whole metres.
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL mark the flight on the map with sky-blue Start and Stop lines, dashed in Auto and draggable in Manual, a drop committing whole metres.
- **R-TGT-23**
  - Was: THE SYSTEM SHALL draw under each target a bar from its `illumination_start` to its `illumination_end`, green when it lies inside the flight, amber when the flight cuts it and gray when it lies outside.
  - Now: WHILE the trajectory is straight THE SYSTEM SHALL draw under each target a bar from its `illumination_start` to its `illumination_end`, green when it lies inside the flight, amber when the flight cuts it and gray when it lies outside.
### REMOVED
- none
### Index and glossary
- In `docs/spec/targets.md` `## Assumptions`, delete the line "Targets lie on the ground (z = 0)."

Area: PRE (`docs/spec/presets.md`)
### ADDED
Group `### Built-in presets`:
- **R-PRE-23** THE SYSTEM SHALL configure the circular drone preset at 9.6 GHz with L_a = W_a = 0.1 m, H = 200 m, V_r = 15 m/s, PRF 400 Hz, T = 2 us, K = 50 MHz/us, f_s = 120 MHz, a circular trajectory of r_c = 300 m, phi_0 = 0 deg and Delta phi = 360 deg, and one target at the scene centre.
- **R-PRE-24** THE SYSTEM SHALL configure the helical drone preset as the circular drone preset with a helical trajectory of pitch 20 m per turn and Delta phi = 360 deg.
- **R-PRE-25** WHEN the circular or the helical drone preset runs its graph THE SYSTEM SHALL run it live, its raw data within 2^24 samples and its ground Back-projection within 2^27 pixel-pulses.
### MODIFIED
- **R-PRE-03**
  - Was: THE SYSTEM SHALL offer ten built-in presets: airborne X-band (handout Table 2, the defaults), X-band phased array (Taylor -30 dB), C-band airborne squint 0 deg (Table 5), squint 22.8 deg (Table 5), squint 3.5 deg (Table 6), squint 21.9 deg (Table 6), drone with a wide beam, ERS-1/2, RADARSAT-1 (Cumming & Wong data set) and UAVSAR.
  - Now: THE SYSTEM SHALL offer twelve built-in presets: airborne X-band (handout Table 2, the defaults), X-band phased array (Taylor -30 dB), C-band airborne squint 0 deg (Table 5), squint 22.8 deg (Table 5), squint 3.5 deg (Table 6), squint 21.9 deg (Table 6), drone with a wide beam, circular drone, helical drone (one turn), ERS-1/2, RADARSAT-1 (Cumming & Wong data set) and UAVSAR.
- **R-PRE-06**
  - Was: THE SYSTEM SHALL give the squint 22.8 deg, squint 3.5 deg, squint 21.9 deg, drone and RADARSAT-1 presets the Squinted RDA group and the other built-in presets the default graph.
  - Now: THE SYSTEM SHALL give the squint 22.8 deg, squint 3.5 deg, squint 21.9 deg, drone and RADARSAT-1 presets the Squinted RDA group, the circular and helical drone presets the graph Raw data, Back-projection group (Range correlation, then Back-projection with `grid` `ground`, `region` `targets`, `patch_size` 48, `window` rectangular), Point-target analysis (2D), and the other built-in presets the default graph.
### REMOVED
- none
### Index and glossary
- none

Area: API (`docs/spec/api.md`)
### ADDED
- **R-API-31** WHEN `scene_geometry` receives no trajectory, a null one or `{kind: "straight"}` THE SYSTEM SHALL serialise and hash the request exactly as one without the `trajectory` field and return `track` null.
- **R-API-32** WHEN a stored scenario or a saved preset lacks the trajectory or a target's height THE SYSTEM SHALL load the straight trajectory with r_c = 300 m, phi_0 = 0 deg, Delta phi = 360 deg and P = 20 m, and z = 0 m.
### MODIFIED
- **R-API-03**
  - Was: THE SYSTEM SHALL group scenario fields in requests as `platform`, `antenna`, `chirp`, `hardware`, `radiometry`, `targets` and `flight`, each validated by its parameter object.
  - Now: THE SYSTEM SHALL group scenario fields in requests as `platform`, `antenna`, `chirp`, `hardware`, `radiometry`, `targets`, `flight` and `trajectory`, each validated by its parameter object.
- **R-API-04**
  - Was: THE SYSTEM SHALL take `{platform, antenna, chirp, broadening_factor}` in `scene_geometry`, `{platform, antenna}` in `antenna_pattern`, `{antenna}` in `antenna_design`, `{platform, antenna, chirp, hardware, rcs}` in `link_budget` and `{chirp, ...}` with the window and analysis settings at the top level in the Signal stages.
  - Now: THE SYSTEM SHALL take `{platform, antenna, chirp, broadening_factor, trajectory}` in `scene_geometry`, `{platform, antenna}` in `antenna_pattern`, `{antenna}` in `antenna_design`, `{platform, antenna, chirp, hardware, rcs, trajectory}` in `link_budget` and `{chirp, ...}` with the window and analysis settings at the top level in the Signal stages.
- **R-API-21**
  - Was: THE SYSTEM SHALL hold one scenario in the browser (`signal`, `scene`, `antenna`, `targets`, `flight`, `link`, `graph`, `simulatedBackup`) persisted in `localStorage` under `sar-sim:scenario:v9`.
  - Now: THE SYSTEM SHALL hold one scenario in the browser (`signal`, `scene`, `antenna`, `targets`, `flight`, `trajectory`, `link`, `graph`, `simulatedBackup`) persisted in `localStorage` under `sar-sim:scenario:v10`.
- **R-API-22**
  - Was: WHEN `sar-sim:scenario:v9` is missing THE SYSTEM SHALL read the newest of `v8`, `v7`, `v6`, `v5`, `v4`, `v3` and `v2` once and migrate it (the v5 scene's carrier and antenna into `antenna`; a v8 scenario loads with no simulated backup).
  - Now: WHEN `sar-sim:scenario:v10` is missing THE SYSTEM SHALL read the newest of `v9`, `v8`, `v7`, `v6`, `v5`, `v4`, `v3` and `v2` once and migrate it (the v5 scene's carrier and antenna into `antenna`; a v8 scenario loads with no simulated backup; a v9 or older scenario loads with the straight trajectory of R-API-32).
### REMOVED
- none
### Index and glossary
- none

Area: LNK (`docs/spec/link-budget.md`)
### ADDED
Group `### Link budget card`:
- **R-LNK-39** WHILE the trajectory is curved THE SYSTEM SHALL label the range row of the Link budget card "Slant range to the scene centre R_c (middle of the arc)".
### MODIFIED
- none
### REMOVED
- none
### Index and glossary
- none

Area: DAT (`docs/spec/datasets.md`)
### ADDED
- none
### MODIFIED
- **R-DAT-46**
  - Was: WHEN the user picks the first data set THE SYSTEM SHALL keep the Signal, Scene and Antenna of before in a backup.
  - Now: WHEN the user picks the first data set THE SYSTEM SHALL keep the Signal, Scene, Antenna and trajectory of before in a backup and set the trajectory to straight.
- **R-DAT-47**
  - Was: WHEN the user picks "Simulated" THE SYSTEM SHALL restore the backed-up Signal, Scene and Antenna and the default simulated graph.
  - Now: WHEN the user picks "Simulated" THE SYSTEM SHALL restore the backed-up Signal, Scene, Antenna and trajectory and the default simulated graph.
### REMOVED
- none
### Index and glossary
- none

Area: BG (`docs/spec/background.md`)
### ADDED
- **R-BG-90** WHEN a job runs in the background for `long_backprojection` THE SYSTEM SHALL say in the job bar "Ground back-projection over the live work cap (2^27 pixel-pulses): running in the background".
### MODIFIED
- none
### REMOVED
- none
### Index and glossary
- none

## Decision records

## D-87: Scene geometry on a curved track (2026-11-27)
Status: accepted
Refs: R-SCN-54, R-SCN-55, R-SCN-56, R-SCN-57, R-API-31, docs/theory/curved-trajectories.md eq. (2), docs/changes/archive/YYYY-MM-DD-curved-trajectories-c/
`scene_geometry` takes the trajectory and returns its track from the trajectory primitives, and computes its straight cards on the straight-equivalent platform. Every number the Scene workspace shows is then computed once, in Python, and matches what the straight blocks assume on that track.
Considered: a TypeScript copy of eq. (1) to (4) (two implementations to keep in step) and a separate `trajectory_geometry` endpoint (a second fetch, and straight cards that keep the user's look angle).

## D-88: Live drone presets (2026-11-27)
Status: accepted
Refs: R-PRE-23, R-PRE-24, R-PRE-25, docs/changes/archive/YYYY-MM-DD-curved-trajectories-c/
The helical preset flies one turn, and both drone presets focus one centre target on a 48-pixel patch. This keeps the raw data at 0.75 of 2^24 samples and the ground work at 0.86 of 2^27 pixel-pulses. Three turns need 2.4 times the live cap, and a second target or the default 128-pixel patch exceed the work cap.

## Theory

Doc: `docs/theory/curved-trajectories.md` (Approved 2026-11-26)

| Eq. | Requirement | Function (path) | Test (path::name) |
| --- | --- | --- | --- |
| (2), (3) | R-SCN-55 | `api/src/sar_sim/stages/scene_geometry.py::scene_track` via `platform_track` | `api/tests/stages/test_scene_track.py::test_helix_polyline_ends`, `::test_circle_points_on_the_circle` |
| (4) | R-SCN-56 | `scene_track` via `helix_climb_rate` | `api/tests/stages/test_scene_track.py::test_climb_rate` |
| (5) | R-SCN-56 | `scene_track` via `arc_pulse_count` | `api/tests/stages/test_scene_track.py::test_arc_time_and_pulses` |
| (8) | R-SCN-57 | `scene_track` via `centre_range`, `depression_angle` | `api/tests/stages/test_scene_track.py::test_centre_range_and_depression` |
| (19), (20) | R-SCN-57 | `scene_track` via `placement_radius`, `disc_doppler_bandwidth` | `api/tests/routers/test_scene_track.py::test_disc_matches_raw_data_grid` |

## Tolerances

Deterministic:

| Test | rtol | atol | Reason | Derivation |
| --- | --- | --- | --- | --- |
| `test_scene_track.py` R_c, v_z, arc time (S1.1, S1.3, S1.5, S1.7) | 1e-5 | 0 | the published values have 6 significant digits | 360.555 has 6 digits, so rounding error ≤ 5e-4 / 360 ≈ 1.4e-6, giving rtol 1e-5 |
| `test_scene_track.py` ψ (S1.2) | 0 | 1e-5 rad | 6-digit degrees | 0.00005° = 8.7e-7 rad, giving atol 1e-5 |
| `test_scene_track.py` polyline (S1.6, S1.8) | 0 | 1e-6 m | float error | 300 m × 1e-15 per operation × ~10 operations ≪ 1e-6 |
| `test_scene_track.py` router equalities (S1.10, S1.11) | 1e-12 | 0 | float error | same functions on the same inputs; JSON round trip of float64 is exact |
| `test_presets.py` IRW (S2.4, S2.6) | 0.1 | 0 | model approximation | eq. (22) is first-order and the chip is sampled at 2.4 mm |
| `test_presets.py` PSLR (S2.5) | 0 | 1 dB | model approximation | as for R-PTA expected cuts |
| Vitest deg to rad, clamp, points (S3.1, S4, S5) | 0 | 1e-12 | float error | single multiplications |

Monte Carlo:

| Test | Seed | Trials N | Statistic | Acceptance band | False-failure rate |
| --- | --- | --- | --- | --- | --- |
| `test_presets.py::test_focuses_with_noise` (curved rows) | 1 | 1 | peak shift against the noise-free run | < 0.1 IRW per cut | deterministic for seed 1; ideal image SNR 104.8 dB makes the shift ≪ 0.1 IRW |

## Conventions

- Root: `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR`. Backend in `api/` (Python 3.14, `uv`), frontend in `web/` (Next.js, TypeScript strict, pnpm). English only. SI units inside code; degrees, km and µs only in the UI.
- Commands. API, from `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api`: `uv run pytest` (quick loop `uv run pytest -m "not slow"`), `uv run ruff check && uv run ruff format --check && uv run lint-imports`. Web, from `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web`: first `export PATH="$HOME/.nvm/versions/node/$(ls $HOME/.nvm/versions/node | grep '^v24' | tail -1)/bin:$PATH"`, then `pnpm lint && pnpm typecheck && pnpm test`; a single test file is `pnpm vitest run <path>`.
- Regenerate the API types after an API schema change: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api && uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json && cd ../web && pnpm gen:api`.
- Vitest runs `src/**/*.test.ts` in the node environment (no DOM, no `.tsx` tests). Test files import `describe`, `it`, `expect` from `vitest`. Shared fixtures are in `web/src/test/` (`testScenario(overrides)`).
- `web/src/lib/` never imports from `web/src/components/` (ESLint `no-restricted-imports`). API types come from `@/lib/api/client`.
- A pytest test of 1 s or more gets `@pytest.mark.slow`.
- Test docstrings and comments cite the R-ID and the equation as `docs/theory/curved-trajectories.md eq. (n)`.
- Executors never run `git add`, `git commit` or `git push`, and stage nothing.
- The CD scene in SI: carrier 9.6e9 Hz, `antenna_length` = `antenna_height` = 0.1 m, `beam_pattern` `sinc2`, altitude 200 m, velocity 15 m/s, PRF 400 Hz, look angle 1.0 rad, squint 0, `pulse_duration` 2e-6 s, `chirp_rate` 50e12 Hz/s, `sampling_rate` 120e6 Hz, trajectory `{kind: "circular", radius: 300, start_angle: 0, arc_span: 2π}`. H1 is the same with `{kind: "helical", ..., arc_span: 2π, pitch: 20}`. Both already exist as `CD` and (with `arc_span` 6π) `HD` in `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/scenes.py`.

## Tasks

### T1: Write the scene-track API tests (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/stages/test_scene_track.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/routers/test_scene_track.py` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/stages/scene_geometry.py` (modify: add the stub only)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/scenes.py` (read: `CD`, `HD`)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/bodies.py` (read: `nest`)
- **Instructions**:
  1. In `scene_geometry.py` add, after the `SceneGeometry` dataclass, a stub dataclass and function (import `Trajectory` from `sar_sim.core.scenario`):
     ```python
     @dataclass(frozen=True)
     class SceneTrack:
         """Curved track of the scene (R-SCN-55 ... R-SCN-57). Lengths in m, angles in rad, times in s."""

         kind: str  # "circular" | "helical"
         radius: float
         start_angle: float
         arc_span: float
         pitch: float | None
         climb_rate: float  # v_z (m/s), 0 on a circle
         scene_centre: np.ndarray  # (3,) = (0, r_c, 0)
         positions: np.ndarray  # (N, 3), 2 <= N <= 256, both ends of the arc included
         arc_duration: float  # T_arc (s)
         num_pulses: int
         mid_altitude: float  # h at the middle of the arc (m)
         centre_range: float  # R_c at the middle of the arc (m)
         depression_angle: float  # psi at the middle of the arc (rad)
         placement_radius: float  # rho_fp at the start altitude (m)
         doppler_bandwidth: float  # B_D at the start altitude (Hz)
         prf_below_doppler_bandwidth: bool


     def scene_track(platform: Platform, antenna: Antenna, trajectory: Trajectory) -> SceneTrack:
         """Track record of a circular or helical trajectory (docs/theory/curved-trajectories.md eq. (2) to (5), (8), (19), (20))."""
         raise NotImplementedError
     ```
  2. `tests/stages/test_scene_track.py` calls `scene_track(CD["platform"], CD["antenna"], CD["trajectory"])` and, for H1, `scene_track(HD["platform"], HD["antenna"], dataclasses.replace(HD["trajectory"], arc_span=2 * math.pi))`. Write these tests with the case values verbatim (cite the R-ID and the equation in each docstring):
     - `test_centre_range_and_depression` (R-SCN-57, eq. (8)): CD `centre_range` ≈ 360.555 m (rtol 1e-5); CD `depression_angle` ≈ 0.588003 rad (atol 1e-5); H1 `centre_range` ≈ 366.197 m (rtol 1e-5); H1 `mid_altitude` ≈ 210.0 (rtol 1e-12).
     - `test_arc_time_and_pulses` (R-SCN-56, eq. (5)): CD `arc_duration` ≈ 125.664 (rtol 1e-5), `num_pulses == 50266`.
     - `test_climb_rate` (R-SCN-56, eq. (4)): CD `climb_rate == 0.0`; H1 `climb_rate` ≈ 0.159155 (rtol 1e-5).
     - `test_helix_polyline_ends` (R-SCN-55, eq. (2), (3)): H1 `positions[0]` ≈ (300, 300, 200) and `positions[-1]` ≈ (300, 300, 220), atol 1e-6.
     - `test_circle_points_on_the_circle` (R-SCN-55, eq. (2)): CD `2 <= len(positions) <= 256`; every point has `hypot(x, y - 300)` ≈ 300 and z ≈ 200 (atol 1e-6); `scene_centre` == (0, 300, 0).
  3. `tests/routers/test_scene_track.py` uses `TestClient(app)` and `nest`. CD body: `nest({"altitude": 200.0, "look_angle": 1.0, "squint": 0.0, "velocity": 15.0, "prf": 400.0, "carrier_frequency": 9.6e9, "antenna_length": 0.1, "antenna_height": 0.1, "beam_pattern": "sinc2", "pulse_duration": 2e-6, "chirp_rate": 50e12, "sampling_rate": 120e6}) | {"trajectory": {"kind": "circular", "radius": 300.0, "start_angle": 0.0, "arc_span": 2 * math.pi}}`. Tests:
     - `test_disc_matches_raw_data_grid` (R-SCN-57, eq. (19), eq. (20)): `POST /stages/scene_geometry` with the CD body returns 200 and `"track"` is in the JSON (assert this first). Then `POST /stages/raw_data_grid` with the same body plus `"targets": [{"along_track": 0.0, "cross_track": 0.0, "amplitude": 1.0, "rcs": 10.0}]`: `track.placement_radius` and `track.doppler_bandwidth` equal the grid's (rtol 1e-12), and `track.prf_below_doppler_bandwidth` equals the grid's flag.
     - `test_straight_cards_use_the_equivalent_platform` (R-SCN-54): the CD response's `closest_range`, `ground_range`, `exposure_time` and `slant_swath` equal those of a straight request (no trajectory) with `look_angle = math.atan(300 / 200)` and `squint = 0` (rtol 1e-12).
     - `test_straight_request_unchanged` (R-API-31): the CD body without `trajectory` and the same body with `"trajectory": {"kind": "straight", "radius": 300.0, "start_angle": 0.0, "arc_span": 2 * math.pi}` give identical JSON, with the key `track` present and `None`; `SceneGeometryParams.model_validate(body).model_dump_json()` is identical for both and has no `"trajectory"`.
     - `test_radius_below_bound_is_422` (R-RAW-60): radius 5 m → 422.
  4. Mark a test `@pytest.mark.slow` only if it takes 1 s or more (check with `--durations=0`).
- **Acceptance criteria**:
  - [ ] Every test in both files is collected.
  - [ ] The stage tests fail with `NotImplementedError`; the router tests fail on an assertion, except `test_radius_below_bound_is_422`, which may pass by design (R-RAW-60 exists): report it.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api && uv run pytest tests/stages/test_scene_track.py tests/routers/test_scene_track.py -q` → every test fails as above, apart from the one allowed pass; no collection error.
- **Don't**:
  - Edit files not listed under Files.
  - Implement `scene_track` or change `SceneGeometryParams`.
  - Run the code to obtain an expected value.

### T2: Pin the drone presets on the API side

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/tests/routers/test_presets.py` (modify)
- **Instructions**:
  1. Let each entry of a preset's block chain (the 3rd tuple element) be either a block name (as today) or a dict of node fields. In `test_focuses` and `_run`, build each node as `spec = {"block": b} if isinstance(b, str) else dict(b)`, then `{"id": spec["block"], **spec, "input": previous}`, and set `previous = spec["block"]`.
  2. Above `PRESETS` define `GROUND_BP = {"block": "backprojection", "grid": "ground", "region": "targets", "patch_size": 48, "window": "rectangular"}` with the comment `# R-PRE-06: ground Back-projection of the drone presets; one centre target and a 48-px patch stay under the 2^27 work cap (R-PRE-25).` Add two rows after `"drone"`:
     ```python
     "circle_drone": (
         {
             **_scene(2, 50, 120, 0.2, 15, 9.6, 400, 0.1, 0.1, 45, 0),
             "trajectory": {"kind": "circular", "radius": 300.0, "start_angle": 0.0, "arc_span": 2 * math.pi},
         },
         CENTRE,
         [GROUND_BP],
         (0, 50266, 168, 242),
     ),
     "helix_drone": (
         {
             **_scene(2, 50, 120, 0.2, 15, 9.6, 400, 0.1, 0.1, 45, 0),
             "trajectory": {"kind": "helical", "radius": 300.0, "start_angle": 0.0, "arc_span": 2 * math.pi, "pitch": 20.0},
         },
         CENTRE,
         [GROUND_BP],
         (0, 50266, 168, 251),
     ),
     ```
  3. `IMAGE_SNR` gains `"circle_drone": 104.8269` and `"helix_drone": 104.5570` (reference: `raw_data_grid` and `link_budget` at HEAD 2f71e01, which this plan does not change). `HARDWARE` covers them already (GENERIC). Add both names to `SLOW_FOCUS` and `SLOW_FOCUS_WITH_NOISE`.
  4. Add `CURVED = {"circle_drone", "helix_drone"}`. In `test_focuses`, for a name in `CURVED`: assert `response.json()["mode"] == "live"` (S2.3, R-PRE-25). For `circle_drone`, each target's `irw_range` and `irw_azimuth` ≈ 6.7281e-3 m (rel 0.1) and `pslr_range`, `pslr_azimuth` ≈ -7.900 dB (abs 1) (S2.4, S2.5; published: docs/theory/curved-trajectories.md Test-case candidates, eq. (22)). For `helix_drone`, `irw_range` ≈ `expected_irw_range` and `irw_azimuth` ≈ `expected_irw_azimuth` (rel 0.1) (S2.6).
  5. In `test_focuses_with_noise`, change `if name != "drone":` to `if name not in {"drone", *CURVED}:`, with the comment `# The 48-px ground patch reads its measured SNR about 88 dB below the ideal (17.0 against 104.8 dB on the circle at HEAD 2f71e01): an open PTA question in docs/DECISIONS.md.`
  6. The module docstring cites R-PRE-03, R-PRE-06, R-PRE-07, R-PRE-23, R-PRE-24 and R-PRE-25.
- **Acceptance criteria**:
  - [ ] The new rows of `test_raw_data_grid`, `test_link_budget`, `test_focuses` and `test_focuses_with_noise` pass: they pin the API, which already supports these scenes (plans A and B); the web side of S2 turns red in T3c.
  - [ ] `test_scene_geometry[circle_drone]` and `[helix_drone]` return 200.
  - [ ] Every pre-existing row still passes.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api && uv run pytest tests/routers/test_presets.py -q` → all pass (about 3 to 4 minutes).
- **Don't**:
  - Edit files not listed under Files.
  - Change any pre-existing row's values or tolerances.
  - Drop the peak-shift check of the noise test for the curved rows.

### T3a: Write the tests of the new pure web modules (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/trajectory.ts` (create: stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/trajectory.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scene/placement.ts` (create: stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scene/placement.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scene/curvedModel.ts` (create: stub)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scene/curvedModel.test.ts` (create)
- **Instructions**:
  1. Stubs: each function body is `throw new Error("not implemented")`; the types and constants are real.
     ```ts
     // trajectory.ts
     import type { Trajectory } from "@/lib/api/client"; // if client.ts has no such alias, use components["schemas"]["Trajectory"] from "@/lib/api/schema"
     export type TrajectoryKind = "straight" | "circular" | "helical";
     export interface TrajectoryUi { kind: TrajectoryKind; radiusM: number; startAngleDeg: number; arcSpanDeg: number; pitchM: number }
     export const DEFAULT_TRAJECTORY: TrajectoryUi = { kind: "straight", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 };
     export function isCurved(t: TrajectoryUi): boolean
     export function parseTrajectory(stored: unknown): TrajectoryUi
     export function toTrajectoryBody(t: TrajectoryUi): Trajectory | null
     export type TrajectoryField = "radiusM" | "startAngleDeg" | "arcSpanDeg" | "pitchM";
     export function trajectoryIssues(t: TrajectoryUi): Partial<Record<TrajectoryField, string>>
     // placement.ts
     export interface Offset { dx: number; dy: number }
     export function clampToDisc(offset: Offset, radius: number): Offset
     export function outsideDisc(offset: Offset, radius: number): boolean
     export function trackGroundArc(startAngle: number, arcSpan: number): { flown: [number, number]; rest: [number, number] | null }
     export function heightIssue(heightM: number, lowestAltitudeM: number): string | null
     // curvedModel.ts
     import type { TargetUi } from "@/lib/scenario/targets";
     export interface SceneTrackOut { kind: string; radius: number; start_angle: number; arc_span: number; pitch: number | null; climb_rate: number; scene_centre: number[]; positions: number[][]; arc_duration: number; num_pulses: number; mid_altitude: number; centre_range: number; depression_angle: number; placement_radius: number; doppler_bandwidth: number; prf_below_doppler_bandwidth: boolean } // local until T4 regenerates the API types; T5 replaces it with the generated type
     export type Vec3 = [number, number, number];
     export interface CurvedModel { track: Vec3[]; groundTrack: Vec3[]; centre: Vec3; start: Vec3; mid: Vec3; discRadius: number; targets: Vec3[] }
     export function targetPoint(target: TargetUi, centreY: number): Vec3
     export function buildCurvedModel(track: SceneTrackOut, targets: TargetUi[]): CurvedModel
     ```
  2. `trajectory.test.ts` (R-SCN-58, R-SCN-59, R-API-29, R-API-32):
     - S3.1: `toTrajectoryBody({kind: "circular", radiusM: 300, startAngleDeg: 90, arcSpanDeg: 360, pitchM: 20})` has `kind "circular"`, `radius 300`, `start_angle Math.PI / 2`, `arc_span 2 * Math.PI` (numbers within 1e-12) and no `pitch` key.
     - S3.2: the same with `kind: "helical"` also has `pitch: 20`.
     - S3.3: `kind: "straight"` gives `null`.
     - S3.4 (bounds of R-RAW-60 in UI units: radius [10, 1e6] m; start angle [−360°, 360°]; arc span (0°, 3600°]; pitch (0, 1e4] m): `trajectoryIssues({...DEFAULT_TRAJECTORY, kind: "circular", radiusM: 5}).radiusM` is `"Radius must be 10 m to 1000 km."`; `arcSpanDeg: 0` and `arcSpanDeg: 3700` give `arcSpanDeg` `"Arc span must be above 0° and at most 3600°."`; `startAngleDeg: 400` gives `"Start angle must be −360° to 360°."` and `startAngleDeg: 300` gives none; `{kind: "helical", pitchM: 0}` gives `"Pitch must be above 0 m and at most 10 km."`; a straight trajectory gives `{}` even with `radiusM: 5`; a circular one with `pitchM: 0` gives no pitch issue.
     - S7.1: `parseTrajectory(undefined)` equals `DEFAULT_TRAJECTORY`; `parseTrajectory({kind: "loop"})` keeps the default kind; `parseTrajectory({kind: "helical", radiusM: 250})` gives kind helical, radius 250 and the other defaults.
  3. `placement.test.ts` (R-TGT-34, R-TGT-35, R-TGT-37, R-TGT-40): S5.1 to S5.5 and S6.4 verbatim from the plan's tables. Also `heightIssue(-190, 200)` gives the same message as `heightIssue(190, 200)` (the API checks |z|). The S6.4 message is exactly `"z must stay more than 10 m below the platform (lowest altitude 200 m)."`.
  4. `curvedModel.test.ts` (R-SCN-64, R-SCN-39): S4.1, S4.2 and S4.3 verbatim. For S4.1 build a `SceneTrackOut` literal with `positions [[300, 300, 200], [0, 600, 200], [-300, 300, 200]]`, `scene_centre [0, 300, 0]` and `placement_radius 44.9`; also assert `model.start` is the first position, `model.mid` the one at index `Math.floor((n - 1) / 2)` and `model.discRadius === 44.9`. Targets in the tests carry `heightM` (cast with `as never` until T6 adds the field).
- **Acceptance criteria**:
  - [ ] Every new test is collected and fails with "not implemented" (a test that only reads `DEFAULT_TRAJECTORY` may pass: report it).
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm vitest run src/lib/scenario/trajectory.test.ts src/lib/scene` → the new tests fail with "not implemented".
- **Don't**:
  - Edit files not listed under Files.
  - Implement the functions.
  - Import from `@/components/`.

### T3b: Write the request and target tests (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/targets.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/rawDataParams.test.ts` (modify: add cases)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/sceneParams.test.ts` (modify: add cases)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/linkBudget.test.ts` (modify: add cases)
- **Instructions**:
  1. Build the trajectories inline as plain objects (`@/lib/scenario/trajectory` is a stub until T5): `const CIRCLE = {kind: "circular", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20}` and `const STRAIGHT = {...CIRCLE, kind: "straight"}`, cast with `as never` where TypeScript needs it. The circle body is `{kind: "circular", radius: 300, start_angle: 0, arc_span: 2 * Math.PI}` (numbers within 1e-12).
  2. `targets.test.ts` (R-TGT-39, R-API-32): S6.1, S6.2, and `heightM: Infinity` gives 0.
  3. `rawDataParams.test.ts` (R-TGT-39, R-API-03): S6.3 (a target with `heightM: 5` gives `targets[0].height === 5`); S8.1/S8.2: `toRawDataParams(scene, antenna, signal, targets, flight, link, CIRCLE).trajectory` is the circle body and with `STRAIGHT` it is `null`. Reuse the existing test's scenario values.
  4. `sceneParams.test.ts` (R-API-04): `toSceneGeometryBody(scene, antenna, signal, 1, CIRCLE).trajectory` is the circle body; with `STRAIGHT` it is `null`.
  5. `linkBudget.test.ts` (R-API-04): `toLinkBudgetBody(scene, antenna, signal, link, CIRCLE).trajectory` is the circle body; with `STRAIGHT` it is `null`.
- **Acceptance criteria**:
  - [ ] The new cases are collected and fail on their assertions; every pre-existing case still passes.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm vitest run src/lib/scenario/targets.test.ts src/lib/scenario/rawDataParams.test.ts src/lib/scenario/sceneParams.test.ts src/lib/scenario/linkBudget.test.ts` → only the new cases fail.
- **Don't**:
  - Edit files not listed under Files.
  - Change or delete a pre-existing case.

### T3c: Write the store, data set, model and preset tests (red)

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: none
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/scenarioStore.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/presetStore.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/presets.test.ts` (create)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/datasets/datasetScenario.test.ts` (modify: add cases)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/branches.test.ts` (modify: add a case)
- **Instructions**:
  1. Use the plain-object trajectories `CIRCLE` (as in T3b) and `HELIX = {...CIRCLE, kind: "helical"}`, and `testScenario({trajectory: CIRCLE} as never)` from `@/test/scenario`. Import the store as `import * as store from "./scenarioStore"` so missing exports read as `undefined` (an assertion failure, not an import error).
  2. `scenarioStore.test.ts` (R-API-21, R-API-22, R-API-32): S7.1: `store.parseScenario({})` and `store.parseScenario(testScenario())` with its `trajectory` key deleted have `trajectory` deep-equal to `{kind: "straight", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20}` and every target `heightM === 0`. S7.2: `store.STORAGE_KEY === "sar-sim:scenario:v10"` and `store.LEGACY_KEYS[0] === "sar-sim:scenario:v9"`. `parseScenario({trajectory: HELIX}).trajectory.kind === "helical"`. A `simulatedBackup` `{signal, scene, antenna, trajectory: CIRCLE}` parses with `trajectory.kind === "circular"`; one without `trajectory` parses with the straight default.
  3. `presetStore.test.ts` (R-API-32): S7.3: a saved preset whose scenario has no `trajectory` parses (`parsePresets`) with `trajectory.kind === "straight"` (read `presetStore.ts` for the stored item shape first).
  4. `presets.test.ts` (R-PRE-03, R-PRE-06, R-PRE-23, R-PRE-24): `BUILT_IN_PRESETS.length === 12`; "Circular drone (X-band)" and "Helical drone, one turn (X-band)" are at indexes 7 and 8, right after "Drone, wide beam (X-band)". Circular: `scene` has `altitudeKm 0.2, velocityMps 15, prfHz 400`; antenna `carrierFrequencyGHz 9.6`, `antennaLengthM 0.1`, `antennaHeightM 0.1`; signal `pulseDurationUs 2, chirpRateMHzPerUs 50, samplingRateMHz 120`; trajectory `{kind: "circular", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360}` (pitch any); one target with `alongTrackM 0, crossTrackM 0, heightM 0`; `link.radiometry === "radar_equation"`. Helical: the same with `kind "helical"` and `pitchM 20`. Both graphs: the source node `raw`, then a block node with `input === "raw"` whose `instance.block === "backprojection"` and `instance.params` has `grid "ground"`, `region "targets"`, `patch_size 48`, `window "rectangular"`, then a `point_target_analysis_2d` block reading it. Every other preset has `trajectory.kind === "straight"`.
  5. `datasetScenario.test.ts` (R-DAT-46, R-DAT-47): S10.1: `applyDataset(testScenario({trajectory: CIRCLE} as never), <the valid dataset fixture the file already uses>)` has `trajectory.kind === "straight"` and `simulatedBackup.trajectory.kind === "circular"`; `restoreSimulated` of it has `trajectory.kind === "circular"`.
  6. `branches.test.ts` (R-MDL-89): S10.2: `scenarioBranches(testScenario({trajectory: HELIX} as never)).trajectory` deep-equals `["helical"]`. Keep the existing straight case.
- **Acceptance criteria**:
  - [ ] The new cases are collected and fail on assertions; pre-existing cases still pass.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm vitest run src/lib/scenario/scenarioStore.test.ts src/lib/scenario/presetStore.test.ts src/lib/scenario/presets.test.ts src/lib/datasets/datasetScenario.test.ts src/lib/model/branches.test.ts` → only the new cases fail.
- **Don't**:
  - Edit files not listed under Files.
  - Change a pre-existing case.

### T4: Return the curved track from scene_geometry

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T1
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/stages/scene_geometry.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/schemas/scene.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/routers/stages.py` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/api/openapi.json`, `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/api/schema.d.ts` (regenerate)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/api/client.ts` (modify only to export `SceneTrackOut` and `Trajectory` type aliases, following its pattern, if it has none)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/stages/raw_data.py`, `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/schemas/raw_data.py`, `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/stages/link_budget.py`, `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api/src/sar_sim/primitives/geometry/trajectory.py` (read)
- **Instructions**:
  1. Implement `scene_track(platform, antenna, trajectory)` in `scene_geometry.py` (R-SCN-55 to R-SCN-57) with the primitives of `sar_sim.primitives.geometry.trajectory` and the same beam functions as `raw_data.py::_curved_grid` (`wavelength` and `antenna_beams`, imported as there), so ρ_fp and B_D equal `raw_data_grid`'s exactly:
     - `H, V, prf = platform.altitude, platform.velocity, platform.prf`; `r = trajectory.radius`.
     - `climb = helix_climb_rate(trajectory.pitch, V, r) if trajectory.kind == "helical" else 0.0` (eq. (4)).
     - `t_arc = trajectory.arc_span * r / V` (eq. (5)); `num_pulses = arc_pulse_count(trajectory.arc_span, V, r, prf)`.
     - `n = min(256, max(2, math.ceil(64 * trajectory.arc_span / math.pi) + 1))`; `eta = np.linspace(0.0, t_arc, n)`; `positions = platform_track(eta, trajectory.start_angle, V, r, H, climb, r)` (scene ground range r; eq. (2), (3)).
     - `mid_altitude = H + climb * t_arc / 2`; `centre_range(r, mid_altitude)` and `depression_angle(r, mid_altitude)` (eq. (8)), called exactly as in `_curved_grid`.
     - At the start altitude H, as in `_curved_grid`: `psi0 = depression_angle(r, H)`, `rho = placement_radius(centre_range(r, H), az.beamwidth, el.beamwidth, psi0)` (eq. (19)), `b_d = disc_doppler_bandwidth(V, r, rho, psi0, lam)` (eq. (20)), flag `prf < b_d`.
     - `scene_centre = np.array([0.0, r, 0.0])`.
     Give it a NumPy docstring (Parameters, Returns, Raises) in the style of the file.
  2. `schemas/scene.py`: `SceneGeometryParams` gains `trajectory: Trajectory | None = None` with the `field_validator` (straight → None) and the `model_serializer(mode="wrap")` that drops `trajectory` while None, copied from `RawDataParams` (R-API-31). Add `class SceneTrackOut(BaseModel)` with the 16 fields of `SceneTrack` (arrays as `list[float]` and `list[list[float]]`, `kind: Literal["circular", "helical"]`, `pitch: float | None`), and `track: SceneTrackOut | None = None` at the end of `SceneGeometryOut`.
  3. `routers/stages.py::_run_scene_geometry`: with `params.trajectory is None`, behave exactly as today and set `track=None`. Otherwise run `scene_geometry(**flat_fields(base, drop=("trajectory",)))` with `base = SceneGeometryParams(platform=straight_equivalent(params.platform, params.trajectory), antenna=params.antenna, chirp=params.chirp, broadening_factor=params.broadening_factor)` (R-SCN-54; `straight_equivalent` from `sar_sim.core.scenario`), then add `track` from `scene_track(params.platform, params.antenna, params.trajectory)` (arrays converted with `.tolist()`). The straight path also calls `flat_fields(params, drop=("trajectory",))`. A `ValueError` maps to 422 as the existing code does.
  4. If `tests/schemas/test_requests.py` or the catalog tests require a stage `Param` for every request field, add `Param("trajectory")` to the `scene_geometry` stage's `params` exactly as `stages/link_budget.py` declares it. Do not add primitives to the stage's `primitives=[...]` list.
  5. Regenerate the API types (Conventions).
- **Acceptance criteria**:
  - [ ] T1's tests pass.
  - [ ] Every pre-existing scene-geometry and preset test passes; the straight cache key is unchanged (T1's `test_straight_request_unchanged`).
  - [ ] `schema.d.ts` has `SceneTrackOut` and `SceneGeometryParams.trajectory`; a second regeneration gives no diff.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api && uv run pytest tests/stages/test_scene_track.py tests/routers/test_scene_track.py tests/schemas -q && uv run pytest -m "not slow" -q && uv run ruff check && uv run ruff format --check && uv run lint-imports` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T1, with any tool, Bash included.
  - Loosen a tolerance.
  - Add or change a primitive, or change `raw_data.py`.

### T5: Implement the new pure web modules

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T3a, T4
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/trajectory.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scene/placement.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scene/curvedModel.ts` (modify)
- **Instructions**:
  1. `trajectory.ts`: `isCurved` is `kind !== "straight"`. `parseTrajectory` keeps each stored field whose type matches the default (finite numbers) and a `kind` among `"straight"`, `"circular"`, `"helical"`; anything else falls back to `DEFAULT_TRAJECTORY`'s value (R-API-32). `toTrajectoryBody` returns `null` for straight; otherwise `{kind, radius: radiusM, start_angle, arc_span}` with the angles converted by `toSI("angle", …)` from `@/lib/units`, plus `pitch: pitchM` only on the helix. `trajectoryIssues` returns `{}` on straight; on a curved track one message per field outside its bound (R-RAW-60): radius [10, 1e6] m → "Radius must be 10 m to 1000 km."; start angle [−360, 360]° → "Start angle must be −360° to 360°."; arc span (0, 3600]° → "Arc span must be above 0° and at most 3600°."; pitch (0, 1e4] m, checked only on the helix → "Pitch must be above 0 m and at most 10 km.".
  2. `placement.ts`: `clampToDisc` returns the offset unchanged when `Math.hypot(dx, dy) <= radius`, else scales it radially to length `radius`. `outsideDisc` is `Math.hypot(dx, dy) > radius`. `trackGroundArc(φ0, Δφ)` returns `flown = [φ0, φ0 + min(Δφ, 2π)]` and `rest = Δφ >= 2π ? null : [φ0 + Δφ, φ0 + 2π]`. `heightIssue(z, h)` returns "z must stay more than 10 m below the platform (lowest altitude <h> m)." with `<h>` = `String(Math.round(h))` when `Math.abs(z) >= h - 10`, else `null`.
  3. `curvedModel.ts`: replace the local `SceneTrackOut` with the generated type (`@/lib/api/client`). `targetPoint(t, centreY)` is `[t.alongTrackM, centreY + t.crossTrackM, t.heightM ?? 0]`. `buildCurvedModel` returns `track` = the positions as `Vec3`, `groundTrack` = the same with z = 0, `centre = scene_centre`, `start = positions[0]`, `mid = positions[Math.floor((n - 1) / 2)]`, `discRadius = placement_radius`, `targets = targets.map((t) => targetPoint(t, scene_centre[1]))`. Frame: x along, y ground range, z up, as `scene_geometry` (the 3D view converts with `toThree`).
- **Acceptance criteria**:
  - [ ] T3a's tests pass.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm vitest run src/lib/scenario/trajectory.test.ts src/lib/scene` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T3a, with any tool, Bash included.
  - Import from `@/components/`.

### T6: Carry the trajectory and the height through the scenario

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T3b, T3c, T5
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/targets.ts`, `scenarioStore.ts`, `sceneParams.ts`, `rawDataParams.ts`, `linkBudget.ts` (modify; in `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/`)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/datasets/datasetScenario.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/branches.ts`, `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/model/tryEquation.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/processing/request.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/useSceneGeometry.ts`, `useRawDataGrid.ts`, `useLinkBudget.ts` (modify; in `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/`)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/test/scenario.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/SceneWorkspace.tsx` (modify: only the three hook calls)
- **Instructions**:
  1. `targets.ts`: `TargetUi` gains `heightM: number` ("Height z above the ground plane, m, whole metres."); `DEFAULT_TARGETS[0].heightM = 0`; `parseTargets` keeps `Math.round(heightM)` when it is a finite number with |z| ≤ 1e4, else 0 (R-TGT-39, R-API-32). The interface doc says "offsets from the scene centre".
  2. `scenarioStore.ts`: `Scenario` gains `trajectory: TrajectoryUi` after `flight` ("Platform path (Scene); kept while straight so switching back restores it."); `SimulatedBackup` gains `trajectory: TrajectoryUi`. `export const STORAGE_KEY = "sar-sim:scenario:v10"`; `export const LEGACY_KEYS` starts with `"sar-sim:scenario:v9"` (its comment: v9 had no trajectory and no target heights). `DEFAULT_SCENARIO.trajectory = DEFAULT_TRAJECTORY`. `parseScenario` reads `trajectory: parseTrajectory(body.trajectory)`; `parseBackup` also returns `trajectory: parseTrajectory(stored.trajectory)`. Add `export function setTrajectory(trajectory: TrajectoryUi): void` like `setFlight`.
  3. `toSceneGeometryBody(scene, antenna, signal, broadeningFactor, trajectory)`, `toRawDataParams(scene, antenna, signal, targets, flight, link, trajectory)` and `toLinkBudgetBody(scene, antenna, signal, link, trajectory)` each add `trajectory: toTrajectoryBody(trajectory)`; `toRawDataParams` sends `height: target.heightM`.
  4. Callers: `request.ts::toProcessingRequest` passes `scenario.trajectory`. `useSceneGeometry(signal, scene, antenna, trajectory)`, `useRawDataGrid(scene, antenna, signal, targets, flight, link, trajectory)` and `useLinkBudget(scene, antenna, signal, link, trajectory)` put the trajectory in their `useApiResult` input (C-14). In `SceneWorkspace.tsx` only: `const debouncedTrajectory = useDebouncedValue(scenario.trajectory, 300)`, passed to the three hooks. `tryEquation.ts` passes the scenario's trajectory to `toLinkBudgetBody` and makes `flatFields` skip a `null` group, so straight scenarios give the same values as before (run `src/lib/model/tryEquation.test.ts` if it exists).
  5. `datasetScenario.ts::applyDataset` sets `trajectory: {...scenario.trajectory, kind: "straight"}` and adds `trajectory: scenario.trajectory` to the new backup (R-DAT-46); check that `restoreSimulated` restores it (R-DAT-47).
  6. `branches.ts`: `trajectory: [scenario.trajectory.kind]` (R-MDL-89), and its doc line.
  7. `src/test/scenario.ts::testScenario` adds `trajectory: DEFAULT_TRAJECTORY` in `Scenario`'s field order.
- **Acceptance criteria**:
  - [ ] T3b's and T3c's tests pass, except `presets.test.ts` (T7).
  - [ ] Every other Vitest file passes.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm test 2>&1 | tail -15` → only `src/lib/scenario/presets.test.ts` fails. `pnpm typecheck` may still fail in `src/components/` and `presets.ts` (later tasks); report its errors.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T3b and T3c, with any tool, Bash included.
  - Change anything else in `SceneWorkspace.tsx` (T8 owns it).

### T7: Add the two drone presets

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T6
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/scenario/presets.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/lib/processing/graph.ts` (modify)
- **Instructions**:
  1. `graph.ts`: add `export const GROUND_BP_GRAPH: ProcessingGraph` with block nodes `raw` (`newInstance("raw_data")`, position `{x: 0, y: 0}`), `bp` (`input: "raw"`, position `{x: BLOCK_W + COLUMN_GAP, y: 0}`, instance `newInstance("backprojection")` with its params extended by `grid: "ground", region: "targets", patch_size: 48, window: "rectangular"`) and `pta` (`newInstance("point_target_analysis_2d")`, `input: "bp"`, position `{x: 2 * (BLOCK_W + COLUMN_GAP), y: 0}`), `nextId: 1`. Doc: "Ground Back-projection of the drone presets: one centre target, a 48-px patch and a rectangular window stay under the 2^27 work cap (R-PRE-06, R-PRE-25)." Check that `parseGraph(GROUND_BP_GRAPH)` keeps every value.
  2. `presets.ts`: every preset gets a `trajectory`: the two inline presets `DEFAULT_TRAJECTORY`; `preset()` takes `trajectory = DEFAULT_TRAJECTORY` in its options object and puts it in the scenario. Every target literal gets `heightM: 0`. Insert right after "Drone, wide beam (X-band)":
     - `preset("Circular drone (X-band)", "9.6 GHz drone at 200 m circling the scene centre (r_c = 300 m, 15 m/s): one full turn, 50 266 pulses, focused by ground Back-projection; the response is the J0 cone (IRW 6.73 mm, PSLR −7.9 dB).", chirp(2, 50, 120, 1), geometry(0.2, 15, 9.6, 400, 0.1, 0.1, 45, 0), {graph: GROUND_BP_GRAPH, targets: [{alongTrackM: 0, crossTrackM: 0, heightM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM}], trajectory: {kind: "circular", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20}})` (R-PRE-23)
     - `preset("Helical drone, one turn (X-band)", "The circular drone climbing 20 m in one turn (200 m to 220 m), focused the same way.", ...)` with the same chirp, geometry, graph and targets and `trajectory: {kind: "helical", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20}` (R-PRE-24)
     Keep `link` the default (radar equation, R-PRE-08).
- **Acceptance criteria**:
  - [ ] `presets.test.ts` passes; `pnpm test` passes fully.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm test` → all pass.
- **Don't**:
  - Edit files not listed under Files.
  - Edit, overwrite or regenerate the test files written by T3c, with any tool, Bash included.
  - Change any existing preset's values beyond adding `trajectory` and `heightM: 0`.

### T8: Trajectory group, Track card and the Scene panels

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T7
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/SceneParameterPanel.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/SceneDerived.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/SceneWorkspace.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/LinkBudgetCard.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/params/NumberField.tsx` (modify only to add a `disabled` prop if it has none)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/params/` (read: `Group`, `DerivedValues` and the select or segmented control used elsewhere)
- **Instructions**:
  1. `SceneParameterPanel` gets the props `trajectory: TrajectoryUi` and `onTrajectoryChange: (next: TrajectoryUi) => void`. After the Platform group add a "Trajectory" group (R-SCN-58): a Straight / Circular / Helical switch (reuse a control from `components/params/`); on a curved kind, NumberFields "Radius r_c" (m), "Start angle φ₀" (°), "Arc span Δφ" (°) and, on the helix only, "Pitch P" (m/turn). Under each field, `trajectoryIssues(trajectory)[field]` in `text-xs text-amber-300` when set (R-SCN-59). On a curved kind, disable the look angle and squint fields and show "Not used: the beam is steered at the scene centre" under the Pointing group; their values stay (R-SCN-60).
  2. `SceneDerived` gets `track?: SceneTrackOut | null`. When `track` is set (R-SCN-61 to R-SCN-63): the Range sampling and Range resolution cards get the subtitle "straight-equivalent platform"; the Azimuth card is replaced by a "Track" card with rows r_c (m), φ₀ (°), Δφ (°), P (m/turn) and v_z (m/s) on the helix only, T_arc (s), pulses, R_c (m, middle of the arc), ψ (°, middle of the arc), ρ_fp (m) and B_D (Hz) against the PRF; the B_D row gets the amber badge "PRF below B_D" when `track.prf_below_doppler_bandwidth`. The card's "?" lists `["track_angle", "helix_climb_rate", "platform_track", "arc_pulse_count", "centre_range", "depression_angle", "placement_radius", "disc_doppler_bandwidth"]`, passed the way the other cards pass primitive names.
  3. `SceneWorkspace`: pass `trajectory={scenario.trajectory}` and `onTrajectoryChange={setTrajectory}` to the panel, `track={geometry.track}` to `SceneDerived` and `trajectory={scenario.trajectory}` to `LinkBudgetCard`.
  4. `LinkBudgetCard`: on a curved trajectory the range row reads "Slant range to the scene centre R_c (middle of the arc)" from "Scene (H, r_c)", and the subtitle drops "at its beam-centre crossing" (R-LNK-39).
- **Acceptance criteria**:
  - [ ] `pnpm lint` passes; `pnpm typecheck` reports no error in these files.
  - [ ] Straight scenarios render as before (no Track card, no subtitles, Pointing enabled).
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm lint && ! pnpm typecheck 2>&1 | grep -E "SceneParameterPanel|SceneDerived|SceneWorkspace|LinkBudgetCard|NumberField"` → exit 0.
- **Don't**:
  - Edit files not listed under Files.
  - Compute any track quantity in the UI: every number comes from `geometry.track`.
  - Touch `TargetPlacementCard.tsx`, `TargetMap.tsx` or `SceneView3D.tsx`.

### T9: Draw the curved track in the 3D view

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T7
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/SceneView3D.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/geometry3d.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/sceneElements.ts` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/SceneLegend.tsx`, `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/ProjectedLabels.tsx` (modify only if the new element ids need it)
- **Instructions**:
  1. `geometry3d.ts::buildModel`: place targets with `targetPoint(t, g.ground_range)` from `@/lib/scene/curvedModel`, then apply the azimuth stretch as today, so a target at z ≠ 0 is drawn at z (R-SCN-39). Add the views "top" (looking down z at the centre) and "side" (looking along x at the centre), both framing the curved model's bounds, for the curved scene.
  2. `SceneView3D`: when `geometry.track` is set, render a curved scene instead of `GeometryScene` (R-SCN-64, R-SCN-65): `buildCurvedModel(geometry.track, targets)` at true scale (no azimuth stretch); the track polyline (drei `Line`), a cone at `model.start` along the first segment, the dashed ground projection, the scene-centre point, the placement disc shaded on the ground (a circle of radius `discRadius` at the centre), the beam line from `model.mid` to the centre, the ψ arc at the centre between the ground and that line (`arcPoints`), the H drop line from `model.mid` to the ground, and each target as a dot with a thin vertical line to the ground when z ≠ 0. Hide the stretch slider, "Auto" and "True scale" buttons and the "Not to scale" badge. On the straight track draw the same drop line under a target with z ≠ 0 (R-SCN-39).
  3. Tags and legend (R-SCN-66): only Start, R_c, ψ, H, r_c and ρ_fp, with true values from `geometry.track` (R_c and ψ at the middle of the arc, H = `mid_altitude`, ρ_fp = `placement_radius`), each with "?" primitives (R_c: `centre_range`; ψ: `depression_angle`; Start, H, r_c: `platform_track`; ρ_fp: `placement_radius`). Add them in `sceneElements.ts` as a separate curved list; the straight list stays unchanged.
  4. Camera presets on a curved track: "3/4 view", "Top", "Side" and "Fit" (R-SCN-67); the straight track keeps its four (R-SCN-51).
- **Acceptance criteria**:
  - [ ] `pnpm lint` and `pnpm test` pass; `pnpm typecheck` reports no error in these files.
  - [ ] The straight figure is unchanged for targets at z = 0.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm lint && pnpm test && ! pnpm typecheck 2>&1 | grep -E "SceneView3D|geometry3d|sceneElements|SceneLegend|ProjectedLabels"` → exit 0.
- **Don't**:
  - Edit files not listed under Files.
  - Compute track positions in the UI: draw `geometry.track.positions`.
  - Change the straight figure's elements.

### T10: The placement map, the z column and the targets tables

- **Model**: sonnet
- **Agent**: principia:executor
- **Depends on**: T7
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/TargetPlacementCard.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/scene/TargetMap.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/TargetsTable.tsx` (modify)
  - the component that renders `TargetsTable` (find it with `grep -rln "TargetsTable" /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components`; modify only to pass the scenario targets)
- **Instructions**:
  1. Curved mode is `geometry.track != null`; the disc radius is `geometry.track.placement_radius` and the centre is `(0, geometry.track.radius)`; offsets stay relative to the centre (R-TGT-05). Keep every straight code path as it is (R-TGT-06, R-TGT-09 to R-TGT-11, R-TGT-15, R-TGT-18 to R-TGT-23).
  2. `TargetMap` on a curved track (R-TGT-34 to R-TGT-36): the shaded disc and its outline, the centre cross, the ground track (the circle of radius r_c around the centre, solid over `trackGroundArc(track.start_angle, track.arc_span).flown` and dashed over `rest`), and the start position `(r_c cos φ₀, r_c sin φ₀)` from the centre with an arrow in the anticlockwise direction. The first view fits the r_c circle with a 10 % margin; a "Fit disc" button fits the disc with a 20 % margin. Drag clamps with `clampToDisc`, then rounds to whole metres; double-click adds only where `!outsideDisc`. Hide the Near/Far band, the footprint outline, the dashed G line, the flight lines and the illumination bars.
  3. `TargetPlacementCard`: on a curved track, replace the flight controls with one line "Arc: <T_arc> s · <pulses> pulses" from `geometry.track` (R-TGT-33); keep the matrix-size line and the SNR lines; hide per row the aperture fraction, the "seen from" interval and the outside-the-flight warning (R-TGT-38); flag a row amber with "Outside the placement disc (ρ_fp = <value with 1 decimal> m)" when `outsideDisc`, instead of the band check (R-TGT-37). On every track add a "z" (m) column (R-TGT-39): a NumberField rounded to whole metres, default 0; new targets (Add at centre, double-click) get `heightM: 0`; a drag keeps `heightM`; the row is amber with `heightIssue(heightM, lowest)` when non-null, with `lowest` = the scene altitude in m (the start altitude on a helix) (R-TGT-40). Update the card's help text for the curved case (disc, no flight). Rows match `grid.targets` by index.
  4. `TargetsTable` (Processing): a "z (m)" column after Δy, read from the scenario's targets by index (R-TGT-39); its parent passes `scenario.targets`.
- **Acceptance criteria**:
  - [ ] `pnpm lint`, `pnpm typecheck` and `pnpm test` pass once T8 and T9 are in; otherwise no typecheck error in this task's files.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm lint && pnpm test && ! pnpm typecheck 2>&1 | grep -E "TargetPlacementCard|TargetMap|TargetsTable"` → exit 0.
- **Don't**:
  - Edit files not listed under Files.
  - Change the straight-track map behaviour.
  - Compute ρ_fp or the track in the UI.

### T11: Back-projection kind, presum text and job-bar text

- **Model**: haiku
- **Agent**: principia:executor-fast
- **Depends on**: T7
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/NodeDetails.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/BackgroundBar.tsx` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web/src/components/processing/BlockParamsForm.tsx` (modify: only the comment on `trajectoryKind`)
- **Instructions**:
  1. In `NodeDetails.tsx`, the second `<BlockParamsForm ...>` (the one for non-source blocks, about line 330) gets `trajectoryKind={scenario.trajectory.kind}` (R-PRC-84). In `BlockParamsForm.tsx`, replace the prop comment "The browser scenario has no trajectory yet" by "The scenario's trajectory kind; curved kinds show the sub-aperture fields.".
  2. In `NodeDetails.tsx`, when `scenario.trajectory.kind !== "straight"`, show instead of `PRESUM_TEXT`: "Presum: keep PRF/k above the Doppler bandwidth B_D of the placement disc (docs/theory/curved-trajectories.md eq. (20), on the Scene Track card), so that the presum does not alias." Keep `PRESUM_TEXT` on the straight track.
  3. In `BackgroundBar.tsx`, add a branch before the samples text: when `out.background_reason === "long_backprojection"`, show "Background mode · Ground back-projection over the live work cap (2^27 pixel-pulses):" followed by the existing " the graph runs only when you press Run, and its views are static." (R-BG-90).
- **Acceptance criteria**:
  - [ ] `pnpm lint` passes; no typecheck error in the three files.
- **Verify**: `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm lint && ! pnpm typecheck 2>&1 | grep -E "NodeDetails|BackgroundBar|BlockParamsForm"` → exit 0.
- **Don't**:
  - Edit files not listed under Files.
  - Change `visibleBackprojectionFields` or any block default.

### T12: Apply the spec delta and the decision records

- **Model**: haiku
- **Agent**: principia:executor-fast
- **Depends on**: T8, T9, T10, T11
- **Files**:
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/docs/spec/scene.md`, `targets.md`, `presets.md`, `api.md`, `link-budget.md`, `datasets.md`, `background.md` (modify; in `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/docs/spec/`)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/docs/DECISIONS.md` (modify)
  - `/home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/docs/changes/curved-trajectories-c/plan.md` (read: `## Spec delta`, `## Decision records`)
- **Instructions**:
  1. Apply every block of the plan's `## Spec delta` in order: append each ADDED line to the `### <group>` heading the delta names under `## Requirements` (no group named: the end of `## Requirements`); replace each MODIFIED Was line by its Now line, verbatim; apply the "Index and glossary" assumption edits verbatim.
  2. Append D-87 and D-88 of `## Decision records` to the end of `docs/DECISIONS.md` verbatim (keep `YYYY-MM-DD`; Closing replaces it).
  3. Add to `## Open` of `docs/DECISIONS.md`: `- Point-target analysis reads the measured SNR of a 48-pixel ground Back-projection patch about 88 dB below the ideal image SNR (circular drone preset: 17.0 dB against 104.8 dB): is the noise box or the ground gain wrong? (raised 2026-11-27, area PTA)`
- **Acceptance criteria**:
  - [ ] If a Was line or an assumption line is not found verbatim, stop with BLOCKED.
  - [ ] The greps of Closing step 1 match.
- **Verify**: the commands of `## Closing` step 1 → each prints the expected count.
- **Don't**:
  - Edit files not listed under Files.
  - Reword any line.

## Execution waves

| Wave | Tasks (in parallel) | Gate before the next wave |
| --- | --- | --- |
| 1 | T1, T2, T3a, T3b, T3c | each test task's red is valid and recorded in red.md (T1's radius case and T2's rows pass by design: record them as such); T2's file passes |
| 2 | T4 | T1 green; `uv run pytest -m "not slow"`, ruff, format, lint-imports clean; types regenerate with no diff |
| 3 | T5 | T3a green |
| 4 | T6 | Vitest passes except `presets.test.ts` |
| 5 | T7 | `pnpm test` passes |
| 6 | T8, T9, T10, T11 | `pnpm lint && pnpm typecheck && pnpm test` pass on the whole web |
| 7 | T12 | Closing step 1 greps match |

## Final verification

- `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api && uv run pytest` → all pass.
- `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api && uv run ruff check && uv run ruff format --check && uv run lint-imports` → clean.
- `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/web && pnpm lint && pnpm typecheck && pnpm test` → all pass.
- `cd /home/severo/Documentos/github_neuton/geral/developing/mestrado/SAR/Simulador_SAR/api && uv run python -m sar_sim.openapi_export ../web/src/lib/api/openapi.json && cd ../web && pnpm gen:api && git diff --stat src/lib/api` → no change from the wave-2 output.
- Automated stories: S1 `uv run pytest tests/stages/test_scene_track.py tests/routers/test_scene_track.py`; S2 `uv run pytest tests/routers/test_presets.py` and `pnpm vitest run src/lib/scenario/presets.test.ts`; S3 to S8 and S10 `pnpm vitest run src/lib/scenario src/lib/scene src/lib/datasets src/lib/model` → pass.
- Manual checklist (the orchestrator shows it to the user, after `./dev.sh`, and waits for "ok" on every line):
  - [ ] S3: Scene workspace: switch Straight → Circular → Helical; the Trajectory fields, the disabled look angle and squint with the note, the arc line in place of the flight, the Track card (amber "PRF below B_D" at PRF 200 Hz), the "straight-equivalent platform" subtitles; back to Straight restores look angle and squint; radius 5 m is flagged amber.
  - [ ] S4: the circular and helical drone presets in 3D: track, cone, ground projection, disc, R_c line with ψ arc and H drop, tags and legend, cameras 3/4 view, Top, Side, Fit; the default preset with a target at z = 500 m shows it raised with a drop line.
  - [ ] S5: the map on the circular preset: disc, centre cross, track circle (arc span 180°: solid half, dashed half), start arrow, "Fit disc"; drag clamps to the disc; double-click outside adds nothing; Δx = 60 m is flagged "Outside the placement disc"; the default preset's map is unchanged.
  - [ ] S6: z = 195 m on the circular preset is amber with the 200 m message; z shows in the Processing targets table.
  - [ ] S8: the Link budget card on the circular preset reads "Slant range to the scene centre R_c (middle of the arc)".
  - [ ] S9: circular preset, Processing, Back-projection node: the sub-aperture centre and span fields show; on the default preset with grid ground they do not.
  - [ ] S2: the circular preset runs live (no background job, about 30 s) and the analysis shows IRW about 6.7 mm in both cuts.
  - [ ] S10.3: the circular preset with patch size 128 runs as a job and the bar shows the ground back-projection text.

## Closing

1. Spec applied: for each ID of R-SCN-54 to R-SCN-67, R-TGT-33 to R-TGT-40, R-PRE-23 to R-PRE-25, R-API-31, R-API-32, R-LNK-39 and R-BG-90, `grep -c '^- \*\*<ID>\*\*' docs/spec/<its area file>` → 1. For each MODIFIED ID, `grep -cF '<its Now text>' docs/spec/<its area file>` → 1 (for example `grep -cF 'sar-sim:scenario:v10' docs/spec/api.md` → 2 and `grep -cF 'THE SYSTEM SHALL offer twelve built-in presets' docs/spec/presets.md` → 1). `grep -c 'targets lie on the ground' docs/spec/scene.md` and `grep -c 'Targets lie on the ground' docs/spec/targets.md` → 0.
2. Delta coverage: `grep -rnwE 'R-SCN-5[4-9]|R-SCN-6[0-7]|R-TGT-3[3-9]|R-TGT-40|R-PRE-2[3-5]|R-API-3[12]|R-LNK-39|R-BG-90' api/tests web/src` → at least one hit per ID (the UI-only IDs are cited in the Vitest file nearest their story or, as plans A and B did, by an orchestrator comment citation in that test); then `uv run pytest` passes.
3. Frozen tests unchanged: `grep '^sha256: ' docs/changes/curved-trajectories-c/red.md | sed 's/^sha256: //' | sha256sum -c --quiet` → exit 0, no output. Then the manual checklist of `## Final verification`: the user answers ok on every line.
4. Decision records present: `grep -c '^## D-87:' docs/DECISIONS.md` → 1 and `grep -c '^## D-88:' docs/DECISIONS.md` → 1; replace `YYYY-MM-DD-curved-trajectories-c` in both Refs lines by the archive folder name of step 5.
5. Set `status: done` in this file, then `mkdir -p docs/changes/archive && mv docs/changes/curved-trajectories-c docs/changes/archive/<today>-curved-trajectories-c`.
6. Commit per C-07 and C-09: post the block of `## Commit` for the user with the real archive date and every extra file the execution log adds.

## Commit

```bash
git add api/src/sar_sim/stages/scene_geometry.py api/src/sar_sim/schemas/scene.py api/src/sar_sim/routers/stages.py api/tests/stages/test_scene_track.py api/tests/routers/test_scene_track.py api/tests/routers/test_presets.py web/src/lib/api/openapi.json web/src/lib/api/schema.d.ts web/src/lib/api/client.ts web/src/lib/scenario/trajectory.ts web/src/lib/scenario/trajectory.test.ts web/src/lib/scenario/targets.ts web/src/lib/scenario/targets.test.ts web/src/lib/scenario/scenarioStore.ts web/src/lib/scenario/scenarioStore.test.ts web/src/lib/scenario/presetStore.test.ts web/src/lib/scenario/sceneParams.ts web/src/lib/scenario/sceneParams.test.ts web/src/lib/scenario/rawDataParams.ts web/src/lib/scenario/rawDataParams.test.ts web/src/lib/scenario/linkBudget.ts web/src/lib/scenario/linkBudget.test.ts web/src/lib/scenario/presets.ts web/src/lib/scenario/presets.test.ts web/src/lib/scene/placement.ts web/src/lib/scene/placement.test.ts web/src/lib/scene/curvedModel.ts web/src/lib/scene/curvedModel.test.ts web/src/lib/useSceneGeometry.ts web/src/lib/useRawDataGrid.ts web/src/lib/useLinkBudget.ts web/src/lib/processing/request.ts web/src/lib/processing/graph.ts web/src/lib/datasets/datasetScenario.ts web/src/lib/datasets/datasetScenario.test.ts web/src/lib/model/branches.ts web/src/lib/model/branches.test.ts web/src/lib/model/tryEquation.ts web/src/test/scenario.ts web/src/components/params/NumberField.tsx web/src/components/scene/SceneWorkspace.tsx web/src/components/scene/SceneParameterPanel.tsx web/src/components/scene/SceneDerived.tsx web/src/components/scene/LinkBudgetCard.tsx web/src/components/scene/SceneView3D.tsx web/src/components/scene/geometry3d.ts web/src/components/scene/sceneElements.ts web/src/components/scene/TargetPlacementCard.tsx web/src/components/scene/TargetMap.tsx web/src/components/processing/TargetsTable.tsx web/src/components/processing/NodeDetails.tsx web/src/components/processing/BackgroundBar.tsx web/src/components/processing/BlockParamsForm.tsx docs/spec/scene.md docs/spec/targets.md docs/spec/presets.md docs/spec/api.md docs/spec/link-budget.md docs/spec/datasets.md docs/spec/background.md docs/DECISIONS.md docs/changes/archive/YYYY-MM-DD-curved-trajectories-c
git commit -F - <<'EOF'
feat(scene): fly circular and helical tracks from the Scene workspace

The Scene workspace now sets the platform trajectory (straight,
circular or helical). scene_geometry takes the trajectory, computes
its straight cards on the straight-equivalent platform and returns
the track record from the trajectory primitives. The 3D view draws
the track, the placement disc and raised targets; the placement map
clamps targets to the disc; the targets tables gain a height column.
Two built-in drone presets (a circle and a one-turn helix) focus a
centre target live with ground Back-projection. The scenario key
moves to v10 with a migration, and data sets, the link budget, the
Back-projection form and the equation model read the trajectory.

Refs: R-SCN-54..67, R-TGT-33..40, R-PRE-23..25, R-API-31, R-API-32,
R-LNK-39, R-BG-90, D-87, D-88
EOF
```

## Execution log

Orchestrator notes, 2026-11-27. A new session resumes from here.

- Wave 1: T1, T3a, T3b, T3c reds valid, recorded in red.md with hashes. T2 passes by design (58 passed, recorded). T1's radius case is red too: SceneGeometryParams ignored the trajectory before T4.
- T4: the orchestrator updated three pre-existing tests that pin scene_geometry's field sets: tests/schemas/test_groups.py (trajectory: None in the flat fields), tests/schemas/test_requests.py (unused {"trajectory"}) and tests/stages/test_scene_geometry.py (SceneGeometryOut fields include track). No Param("trajectory") on the stage, because the stage function does not take it. Add these three files to ## Commit.
- T6: the trajectory argument of toSceneGeometryBody, toRawDataParams and toLinkBudgetBody is optional; it is omitted when undefined, so the old-arity tests keep passing. toProcessingRequest passes it only on a curved track, so straight requests are unchanged. The hooks always send it (null when straight).
- T9: SceneLegend.tsx edited (skips empty groups). T10: NodeDetails.tsx also edited (passes scenarioTargets to TargetsTable), and the z warning reads the live scene altitude through useScenario.
- The orchestrator's fix in TargetMap.tsx: a dragged target on a curved track truncates toward the centre instead of rounding, so it never leaves the disc.
- Closing step 2: the UI-only IDs are cited by a trailing "// Requirements:" comment in SceneParameterPanel, SceneDerived, SceneView3D, TargetPlacementCard, TargetMap, LinkBudgetCard, BackgroundBar and lib/scene/curvedModel.ts.
- Final verification (automated): uv run pytest 2394 passed (12 min); ruff, format, lint-imports clean; OpenAPI regeneration idempotent; pnpm lint, typecheck, 393 Vitest pass; red.md hashes intact. Closing step 1 greps all match. Waiting for the user's manual checklist.
- Extra files for ## Commit: api/tests/schemas/test_groups.py, api/tests/schemas/test_requests.py, api/tests/stages/test_scene_geometry.py, web/src/components/scene/SceneLegend.tsx. NumberField.tsx was not changed (drop it).
- User's check (2026-11-27): the user's own graph (Raw data → Back-projection group → PTA) showed the J0 rings; it revealed that the preset graph skipped range compression (Raw data wired straight into the Back-projection block, which accepts range-compressed pulses). The full-circle J0 checks passed anyway, because the J0 cone comes from the angular diversity. Fixed with the user's ok: GROUND_BP_GRAPH is now the Back-projection group (Range correlation + ground Back-projection, custom); presets.test.ts and test_presets.py check that chain (red.md changed lines); R-PRE-06's Now text and Decisions row 6 say "Back-projection group". Re-run: pnpm lint, typecheck, 393 Vitest pass; test_presets -k drone 15 passed (still live).
