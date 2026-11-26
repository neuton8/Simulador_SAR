# Geometry of a real raw data set

Status: Draft

## Question
A stored real raw data set (`sar-sim-raw/1` HDF5, rows pulses, columns range samples) gives its near range, sampling rate, pulse duration, Doppler centroid, wavelength, effective velocity and possibly the altitude. The simulator needs a scenario that matches it: the range sample index of column 0, the squint and the look angle, so the processing blocks see the same geometry as a simulated scene.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $R_{near}$ | near range as stored (window-start reference) | m | `near_range` |
| $R_{0,pc}$ | near range in the pulse-centre reference | m | `pulse_centre_near_range` |
| $T$ | pulse duration | s | `pulse_duration` |
| $c$ | speed of light | m/s | `SPEED_OF_LIGHT` |
| $f_s$ | range sampling rate | Hz | `sampling_rate` |
| $m_0$ | range sample index of column 0 | 1 | `near_range_sample_index` |
| $f_{\eta_c}$ | Doppler centroid | Hz | `doppler_centroid` |
| $\lambda$ | wavelength | m | `wavelength` |
| $V_r$ | effective velocity | m/s | `effective_velocity` |
| $\theta_{r,c}$ | squint | rad | `squint` |
| $H$ | platform altitude | m | `altitude` |
| $R_{mid}$ | slant range of the middle column | m | `mid_swath_range` |
| $N_r$ | number of range samples | 1 | `meta.shape[1]` |
| $\theta_l$ | look angle | rad | `look_angle` |

## Equations
$$
R_{0,pc} = R_{near} - \frac{c\,T}{4} \tag{1}
$$

**In words**: A data set whose near range refers to the start of the receive window is moved to the pulse-centre convention the simulator uses, by subtracting the quarter pulse length in range. Without it every target would focus a quarter pulse (in range) away from its true position.

Source: to be found (declared by `pulse_centre_near_range`, `api/src/sar_sim/primitives/geometry/real_data.py`).

$$
m_0 = \mathrm{round}\!\left(\frac{2 R_{0,pc} f_s}{c}\right) \tag{2}
$$

**In words**: The near range becomes the index of column 0 on the simulator's absolute range-sample grid, so the range axis of the real source starts where a simulated gate at that range would start.

Source: to be found (declared by `near_range_sample_index`).

$$
\theta_{r,c} = \arcsin\!\left(\frac{f_{\eta_c}\,\lambda}{2 V_r}\right) \tag{3}
$$

**In words**: The squint is the angle whose Doppler centroid equals the data set's, inverting the simulator's own Doppler centroid relation. For the ERS-1 scene it is about 1.9518e-3 rad (story S1.4 of the real-raw-datasets change).

Source: to be found (inverse of the Doppler centroid relation, handout eq. (5.33), per the old spec).

$$
\theta_l = \arccos\!\left(\frac{H}{R_{mid}}\right) \tag{4}
$$

**In words**: With a known altitude, the look angle is chosen so that the closest-approach range of the flat-Earth geometry equals the slant range of the middle column, putting the scene centre in the middle of the data.

Source: to be found (flat-Earth $R_0 = H/\cos\theta_l$, per the old spec).

$$
R_{mid} = \frac{c\,(m_0 + \lfloor N_r/2 \rfloor)}{2 f_s} \tag{5}
$$

**In words**: The mid-swath range is the slant range of the middle column, from the sample index of column 0 plus half the number of columns.

Source: to be found (declared by `mid_swath_range`, `api/src/sar_sim/schemas/datasets.py`).

$$
H = R_{mid} \cos(20^\circ) \tag{6}
$$

**In words**: A data set without an altitude gets a look angle of 20 degrees and the altitude that puts the closest-approach range at the mid-swath range.

Source: to be found (default of the real-raw-datasets change, plan assumption A6).

## Assumptions
- Flat Earth and a straight track, as in the simulated scene; the real orbit's curvature is ignored (eq. (4), eq. (6)).
- One squint for the whole data set, from one Doppler centroid (eq. (3)).

## Choices
1. Look angle without an altitude: a fixed 20 degrees, or ask the user. Recommended: 20 degrees, as the real-raw-datasets change decided. User: to confirm at review.

## Edge cases
- A Doppler centroid that implies a squint above 45 degrees is rejected (`ValueError`).
- An altitude not below the mid-swath range is rejected (`ValueError`), since eq. (4) has no real solution.

## References
None yet.

## Test-case candidates
| Quantity | Value | Conditions | Source |
|---|---|---|---|
| squint | 1.9518e-3 rad | ERS-1 scene | `docs/changes/real-raw-datasets/stories.md` S1.4 |
| effective near range | 848148.9 m | ERS-1 scene | `docs/changes/real-raw-datasets/stories.md` S1.5 |
| mid-swath range with H = 785 km | see S1.6 | ERS-1 scene | `docs/changes/real-raw-datasets/stories.md` S1.6 |
