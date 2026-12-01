# 01: Where does the Scene workspace get the curved-track geometry?

Status: decided: A (2026-11-27)
The user picked the recommendation.
Blocks: 02 (what the straight-only cards and inputs do on a curved track), 03 (3D view), 04 (map), the spec delta of R-SCN

## Context

The Scene workspace is driven by `POST /stages/scene_geometry`, which has no trajectory (`api/src/sar_sim/schemas/scene.py:8-14`) and gates the 3D view, the placement card, the link budget and the derived cards (`web/src/components/scene/SceneWorkspace.tsx:114`). No endpoint returns the track positions (`api/src/sar_sim/primitives/geometry/trajectory.py:187-236` has `platform_track`, used only inside the raw echo). `raw_data_grid` already returns `placement_radius` (eq. (19)), `doppler_bandwidth` (eq. (20)) and `prf_below_doppler_bandwidth` on a curved track (R-RAW-62, R-RAW-63). The footprint contour is already a precedent of the API returning a drawing as small JSON (R-SCN-17, 64 points). The 3D legend rows' "?" show the equations of the primitives they use (R-SCN-49).

## Options

### A: `scene_geometry` takes the trajectory and returns a `track` record

`SceneGeometryParams` gains `trajectory: Trajectory | None` (same validator as `RawDataParams`: straight becomes None, dropped from the dump, so straight cache keys are unchanged). On a curved track the stage evaluates its straight cards on the straight-equivalent platform of D-85 (squint 0, look angle atan(r_c / h_mid)) and adds a `track` record: a polyline of at most 256 points of eq. (2)/(3) over the arc, the scene centre (0, r_c), the start and end positions, R_c and ψ at the middle of the arc (eq. (8)), the placement radius (eq. (19)), B_D (eq. (20)), the arc time and pulse count (eq. (5)), v_z (eq. (4)). Every value comes from primitives that already exist.

- **Pros**: every computed number stays in one place (Python primitives), the legend "?" can cite `platform_track`, `centre_range`, `placement_radius`; the workspace keeps one geometry source; the straight cards show what the straight blocks actually assume on this track.
- **Cons**: an API contract change (OpenAPI and `schema.d.ts` regenerated); `scene_geometry` grows a branch.
- **Cost**: M, the stage branch, its pytest and the regeneration.
- **Risk**: low; the straight path and its keys are untouched (a regression test pins them).

### B: UI-only, the track computed in TypeScript

A pure `web/src/lib/scene/track.ts` evaluates eq. (1) to (4) for the polyline; the placement radius, B_D and the PRF note come from the `raw_data_grid` the workspace already fetches. `scene_geometry` stays straight-only, fed with the user's look angle and squint.

- **Pros**: no API change; less backend work.
- **Cons**: eq. (1)-(4) duplicated in TS (two implementations to keep in step); the straight cards keep showing the user's look angle and squint, which the curved track ignores; the R_c, ψ and arc time shown need either more TS math or new `raw_data_grid` fields anyway.
- **Cost**: S-M, the TS module and its Vitest.
- **Risk**: med; the TS track and the echo's track can drift apart silently.

### C: A new `POST /stages/trajectory_geometry` endpoint

A separate stage returns the `track` record of A; `scene_geometry` stays straight-only and untouched. The workspace fetches both on a curved track.

- **Pros**: no change to `scene_geometry`'s contract; clean separation.
- **Cons**: a second geometry fetch and hook; the straight cards still show the user's look angle (as in B) unless the UI also swaps the platform it sends; a new router entry and schema.
- **Cost**: M, similar to A plus a hook.
- **Risk**: low.

## Comparison

| | A | B | C |
| --- | --- | --- | --- |
| One implementation of each equation (C-11, C-19) | yes | no (TS copy) | yes |
| Straight cards consistent with what the blocks assume (D-85) | yes | no | only if the UI sends the equivalent platform |
| API contract change | yes | no | yes (new endpoint) |
| Cost | M | S-M | M |
| Risk | low | med | low |

## Recommendation

**A**, because it keeps every number the workspace shows on the Python side, where the echo computes it, and shows the straight cards on the same straight-equivalent platform the straight blocks run with. B would win if the API must stay frozen for this plan.

## How to answer

Reply in chat with a letter (`B`), a combination (`A+C`), or a tweak (`B, but ...`).
