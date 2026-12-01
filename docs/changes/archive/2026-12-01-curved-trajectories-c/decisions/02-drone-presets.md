# 02: Which values do the circular and helical drone presets use, so that both run live?

Status: decided: A (2026-11-27)
The user picked the recommendation.
Blocks: the preset graph, the `test_presets.py` rows, R-PRE-03/06 delta

## Context

A graph runs live only when the raw data fit the live cap and every ground Back-projection fits the work cap (`api/src/sar_sim/routers/processing.py:104-138`): raw samples <= `live_samples` (2^24 = 16 777 216 on the 7 GiB dev machine and pinned in `api/tests/conftest.py:11`; `test_presets.py` asserts it for every preset), and pixels x sub-aperture pulses <= `GROUND_WORK_CAP` = 2^27 = 134 217 728 (`routers/processing.py:48`), with pixels = targets x patch_size^2 for `region = targets` (`stages/backprojection.py:552`). Plan A's drone scenes (`api/tests/scenes.py`: 9.6 GHz, H 200 m, V 15 m/s, r_c 300 m, PRF 400 Hz, T 2 us, B 100 MHz) give, from `raw_data_grid` run today:

| Scene | Pulses | Samples | Raw samples | / 2^24 |
| --- | --- | --- | --- | --- |
| CD, 1 turn | 50 266 | 242 | 12 164 372 | 0.73 (live) |
| HD, 3 turns, P 20 m | 150 797 | 271 | 40 865 987 | 2.44 (background) |
| helix, 1 turn, P 20 m | 50 266 | 251 | 12 616 766 | 0.75 (live) |
| helix, 2 turns, T 1 us (K 100 MHz/us, B unchanged) | 100 531 | 141 | 14 174 871 | 0.85 (live) |

The pulse count cannot drop much: B_D = 239.2 Hz (eq. (20)), so the PRF stays above about 240 Hz, and a presum would alias. On the ground grid the auto spacing on a full circle is 2.40 mm (1/4 of rho_cr = 9.58 mm); the default patch of 128 px gives 16 384 x 50 266 = 8.2e8, 6x over the work cap. A patch of 48 px (11.5 cm, holding the default 32-px Point-target analysis chip with margin) gives 2 304 x 50 266 = 1.16e8, 0.86 of the cap, for one target.

## Options

### A: Circle = CD; helix = one turn of HD; one target at the centre

Circle: the CD values verbatim, full circle. Helix: the same drone with pitch 20 m and an arc span of 360 deg (200 m to 220 m). Both: one target at the centre, radar_equation radiometry with the default hardware (R-PRE-08), graph Raw data -> Back-projection (`grid = ground`, `region = targets`, `patch_size` 48, `window` rectangular, auto spacing, whole arc) -> Point-target analysis (2D).

- **Pros**: both raw matrices 0.73-0.75 of the live cap and the work 0.86 of the cap; the circle is the theory doc's CD, so its expected J0 values (IRW 6.7281 mm, PSLR -7.900 dB) are already published in `docs/theory/curved-trajectories.md` (Test-case candidates); one graph for both.
- **Cons**: a one-turn helix differs from the circle only by a 20 m climb; one target only (two targets at patch 48 exceed the work cap).
- **Cost**: S.
- **Risk**: low; the work cap margin is 14 %.

### B: Circle = CD; helix = two turns with a 1 us pulse; patch 32

Helix: two turns (720 deg), T 1 us and K 100 MHz/us (B = 100 MHz unchanged), raw 0.85 of the cap. Its work at patch 48 is 2.3e8 (over), so both presets use patch 32 (1 024 x 100 531 = 1.03e8) and the analysis a 16-px chip.

- **Pros**: a real multi-turn helix.
- **Cons**: the 16-px chip covers 3.8 cm, about 5 null radii, so the PSLR cut sees only the first sidelobes; a different chirp from the circle; the second turn adds nothing a 2-D ground image shows (3-D imaging is out of scope, plan A).
- **Cost**: S.
- **Risk**: med; a 32-px patch with a 16-px chip is close to the analysis's fit check (`stages/point_target_analysis_2d.py:231`).

### C: Circle = CD; helix = HD with 3 turns, run in the background

Keep plan A's HD as it is; the helix preset is a background job (raw 2.44x the live cap).

- **Pros**: matches plan A's scene exactly.
- **Cons**: breaks "runs live"; `test_presets.py`'s 2^24 assertion needs an exception.
- **Cost**: S.
- **Risk**: low technically; fails the stated goal.

## Comparison

| | A | B | C |
| --- | --- | --- | --- |
| Both run live | yes | yes | no |
| Helix visibly a helix | one turn | two turns | three turns |
| Expected values already published | circle yes | circle yes | circle yes |
| Analysis chip | 32 px (default) | 16 px | 32 px |
| Cost | S | S | S |
| Risk | low | med | low |

## Recommendation

**A**, because both presets then run live with margin, the default analysis chip and the theory doc's published J0 values. B would win if seeing more than one turn in the 3D view matters more than the analysis chip.

## How to answer

Reply in chat with a letter (`B`), a combination (`A+C`), or a tweak (`B, but ...`).
