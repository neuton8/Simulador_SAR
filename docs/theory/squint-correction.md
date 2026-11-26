# Squint correction

Status: Draft

## Question
What is computed: the removal of the linear range walk and of the Doppler centroid of squinted data, and the exact models that the later blocks use on the corrected data. The input is the range-compressed matrix in range frequency and slow time. A phase multiplication per pulse (1) moves the Doppler centroid to 0 Hz and straightens the range walk; the RCMC then removes the residual curvature (4), the azimuth filter is the exact one of the corrected geometry (6), and each target focuses at its beam-centre crossing (3). The project returns the corrected matrix as the output of the Squint correction block and the focused image of the Squinted RDA pipeline. The RDA blocks themselves are in `docs/theory/rda.md`.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $S$, $S_w$ | range-compressed spectrum before and after the correction | s | `spectrum`, output of `range_walk_correction` |
| $f_\tau$ | range frequency | Hz | `range_frequency` |
| $f_0$ | carrier frequency | Hz | `carrier_frequency` |
| $\eta$ | slow (azimuth) time | s | `slow_time` |
| $\eta_{ref}$ | reference time: the scene centre's beam-centre crossing | s | `reference_time` |
| $V_r$ | platform velocity | m/s | `velocity` |
| $\theta_{r,c}$ | squint angle at the beam centre, positive forward | rad | `squint` |
| $c$ | speed of light | m/s | `SPEED_OF_LIGHT` |
| $R_{0c}$ | closest-approach range of the scene centre | m | `scene_closest_range` |
| $R_0$ | closest-approach range of a target or of a range column | m | `closest_range` |
| $R$ | slant range of a range column | m | `slant_range` |
| $x$ | along-track position of a target | m | `along_track` |
| $x_w$, $R_w$ | along-track position and slant range where the target focuses | m | return of `squint_corrected_position` |
| $\theta_\eta$ | instantaneous squint angle at the Doppler frequency $f_\eta$ | rad | `_sine_instantaneous` |
| $f_\eta$ | azimuth (Doppler) frequency after the correction | Hz | `doppler_frequency` |
| $\Delta R$ | range migration left after the correction | m | `squint_corrected_range_migration` |
| $\lambda$ | wavelength | m | `wavelength` |
| $H_{az}$ | azimuth matched filter of squint-corrected data | 1 | `squint_corrected_azimuth_matched_filter` |
| $W_a$ | azimuth window over the Doppler band, centred on 0 Hz | 1 | `window` |

## Equations
$$
S_w(f_\tau, \eta) = S(f_\tau, \eta)\exp\left\{-j\frac{4\pi (f_0 + f_\tau)}{c}V_r\sin\theta_{r,c}\,(\eta - \eta_{ref})\right\} \tag{1}
$$

**In words**: Every pulse is multiplied by a phase that is linear in range frequency (a delay) and in slow time, which adds $V_r\sin\theta_{r,c}(\eta - \eta_{ref})$ to the range of each pulse. The $f_0$ part of the phase moves the Doppler centroid to 0 Hz and the $f_\tau$ part removes the linear range walk. The scene centre keeps its range because $\eta_{ref}$ is its beam-centre crossing time.

Source: to be found (old spec `docs/SPEC.md` lines 213 and 258 give it without a source).

$$
\eta_{ref} = -\frac{R_{0c}\tan\theta_{r,c}}{V_r} \tag{2}
$$

**In words**: The slow time at which the beam centre crosses the scene centre, with $\eta = 0$ the zero-Doppler time. It is the reference of (1): a target there is not displaced in range.

Source: to be found (old spec `docs/SPEC.md` line 213 gives it without a source).

$$
x_w = x - R_0\tan\theta_{r,c}, \qquad R_w = R_0\cos\theta_{r,c} + \frac{R_{0c}\sin^{2}\theta_{r,c}}{\cos\theta_{r,c}} + x\sin\theta_{r,c} \tag{3}
$$

**In words**: Where a point target at along-track position $x$ and closest range $R_0$ focuses in the corrected image: at its beam-centre crossing, not at its zero-Doppler position. The image is skewed, because a target at $x$ appears $x\sin\theta_{r,c}$ farther in range; the Point-target analysis looks for the target there. At zero squint the two positions coincide with the unsquinted ones.

Source: to be found (old spec `docs/SPEC.md` line 213 gives it without a source).

$$
\Delta R(f_\eta) = R_0\left[\frac{1 - \sin\theta_{r,c}\sin\theta_\eta}{\cos\theta_\eta} - \cos\theta_{r,c}\right] \tag{4}
$$

**In words**: The range migration that remains after the correction, as a function of the Doppler frequency: only the curvature of the corrected geometry, with no linear walk. It is 0 at 0 Hz, where $\theta_\eta = \theta_{r,c}$, and the RCMC block removes it with the interpolation of docs/theory/rda.md eq. (8) after converting it to samples with docs/theory/rda.md eq. (7).

Source: to be found (old spec `docs/SPEC.md` line 258 gives it without a source).

$$
\sin\theta_\eta = \sin\theta_{r,c} + \frac{\lambda f_\eta}{2 V_r} \tag{5}
$$

**In words**: The instantaneous squint angle seen at Doppler frequency $f_\eta$: the beam-centre angle shifted by the Doppler offset. With $f_\eta = 0$ it is the squint $\theta_{r,c}$ itself, because the corrected band is centred on 0 Hz.

Source: to be found (old spec `docs/SPEC.md` line 258 gives it without a source).

$$
H_{az}(f_\eta, R_0) = W_a(f_\eta)\exp\left\{j\frac{4\pi R_0}{\lambda}\left[\cos\theta_\eta - \cos\theta_{r,c} + \frac{\lambda f_\eta}{2V_r}\tan\theta_{r,c}\right]\right\} \tag{6}
$$

**In words**: The exact azimuth matched filter of the corrected geometry, in place of the parabolic one of docs/theory/rda.md eq. (9). It leaves out the linear phase that would move each target to its zero-Doppler time, so targets focus at their beam-centre crossing (3). With the higher-order phase kept, the default scene at 1 degree of squint gives PSLR$_a$ of -27.66 dB instead of -24.9 dB of the plain RDA.

Source: to be found (old spec `docs/SPEC.md` line 258 gives it without a source).

$$
R_0 = \frac{R - R_{0c}\sin^{2}\theta_{r,c}/\cos\theta_{r,c}}{\cos\theta_{r,c}} \tag{7}
$$

**In words**: The closest-approach range of the targets that a range column of squint-corrected data holds, mapped back from the column's slant range $R$ and assuming targets at the scene centre's along-track position. RCMC and the azimuth filter use it in place of $R_0 = c\tau/2$. It is the inverse of the range term of (3) at $x = 0$.

Source: to be found (old spec `docs/SPEC.md` line 258 gives it without a source).

## Assumptions
- Targets lie at the scene centre's along-track position when a column's $R_0$ is mapped back with (7) (old spec line 258; the code docstring of `squint_corrected_closest_range`).
- Flat Earth and a straight track, as everywhere in the simulator (index Constraints).
- At zero squint the phase of (1) is 1, and only the downstream models change to the exact hyperbolic ones (code step text of the block; not stated in the old spec).

## Choices
1. Where to place the block: after the range matched filter, in range frequency and slow time, before the Range IFFT (the `rda_squint` pipeline of the old spec, line 213). Recommended: as the old spec has it. User: not recorded in the old spec.

## Edge cases
- The data are flagged as squint-corrected: the Azimuth FFT then centres on 0 Hz (docs/theory/rda.md eq. (4) with $f_c = 0$) and a second Squint correction in the same chain is an error (code: `squint_correction`).
- Time-domain azimuth correlation and back-projection do not take squint-corrected data (old spec lines 214 and 215).

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| IRW range / azimuth | 1.563 m / 0.646 m | default scene, squint 1 deg, Squinted RDA | 213 |
| PSLR range / azimuth | -20.90 dB / -27.66 dB | default scene, squint 1 deg, Squinted RDA | 213 |
| Position errors | below 0.02 m | default scene, squint 1 deg, Squinted RDA | 213 |
| PSLR azimuth, plain RDA | -24.9 dB, +0.13 m position error | default scene, squint 1 deg | 213 |
| PSLR azimuth | -27.67 dB | default scene, squint 3 deg, Squinted RDA (the plain RDA places the target outside the image) | 213 |
| PSLR azimuth | -28.33 dB | Table 6, squint 3.5 deg, Squinted RDA (the plain RDA places the target outside the image) | 213 |
| IRW range / azimuth | 5.197 m / 9.70 m | RADARSAT-1, squint -1.584 deg | 213 |
| PSLR azimuth | -28.29 dB | RADARSAT-1, squint -1.584 deg | 213 |

## References
None cited yet: every equation above has "Source: to be found".
