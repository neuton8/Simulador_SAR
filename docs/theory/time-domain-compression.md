# Time-domain compression

Status: Draft

## Question
What is computed: the compression of the range lines and of the azimuth columns by direct correlation with a replica in the time domain, instead of the FFT, filter product and IFFT of the frequency path. The input is the matrix of the Processing canvas (rows azimuth, columns range): range lines in range time for the Range correlation block, range columns in azimuth time (after RCMC and the Azimuth IFFT) for the Azimuth correlation block. The replica of the range path is the windowed chirp; the replicas of the azimuth path are a parabolic chirp (the one of the Azimuth matched filter) or the exact hyperbolic range history. The project returns the compressed matrix as the output of each block, so the time-domain and frequency paths can be compared by fan-out on the canvas. The frequency path is in `docs/theory/rda.md` and `docs/theory/chirp-compression.md`.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $y_n$ | compressed sample $n$ | 1 | return of `replica_correlation` |
| $x$ | input line of $N$ samples, 0 outside | 1 | `signal` |
| $N$ | samples of the input line | 1 | `signal.size` |
| $n$ | output sample index | 1 | none |
| $i$ | replica sample index | 1 | none |
| $M$ | replica length | samples | `replica.size` |
| $l_0$ | lag of the first replica sample | 1 | `first_lag` |
| $l$ | lag of a replica sample | 1 | `lags` of `replica_lags` |
| $w_i$ | window weight of replica sample $i$ | 1 | `window` |
| $r_i$ | replica sample $i$, at lag $l_0 + i$ | 1 | `replica` |
| $f_s$ | sampling rate: $f_s$ in range, PRF in azimuth | Hz | `sampling_rate` |
| $\mathcal{F}$ | scaled Fourier transform of docs/theory/chirp-compression.md eq. (4) | s | `fourier_transform_axis` |
| $X$ | spectrum of the input line | s | none |
| $L$ | length of the replica support | s | `length` of `replica_lags` |
| $t_c$ | centre time of the replica | s | `center` of `replica_lags` |
| $\eta$ | slow time from the zero-Doppler time | s | `eta` |
| $\eta_c$ | beam-centre crossing time, docs/theory/scene-geometry.md eq. (8) | s | `centre`, `beam_center_crossing_time` |
| $T_a$ | 3 dB exposure time, docs/theory/scene-geometry.md eq. (23) | s | `length`, `exposure_time` |
| $\Delta f_{dop}$ | 3 dB Doppler bandwidth, docs/theory/scene-geometry.md eq. (21) | Hz | `doppler_bandwidth` |
| $K_a$ | azimuth FM rate, docs/theory/scene-geometry.md eq. (24) | Hz/s | `fm_rate`, `azimuth_fm_rate` |
| $R_0$ | closest-approach range | m | `closest_range` |
| $\theta_{r,c}$ | squint angle at the beam centre | rad | `squint` |
| $V_r$ | platform velocity | m/s | `velocity` |
| $\lambda$ | wavelength | m | `wavelength` |
| $R(\eta)$ | slant range at slow time $\eta$, docs/theory/scene-geometry.md eq. (9) | m | `range_equation` |
| $W_a$ | azimuth window over the Doppler band | 1 | `window` |
| $r(\eta)$ | azimuth replica | 1 | `parabolic_azimuth_replica`, `hyperbolic_azimuth_replica` |

## Equations
$$
y_n = \frac{1}{f_s}\sum_{i=0}^{M-1} x_{n + l_0 + i}\, w_i\, r_i^{*} \tag{1}
$$

**In words**: Every output sample is the sum of the products of the input line, shifted by the lag, with the conjugate of the windowed replica, divided by $f_s$. The input is 0 outside its $N$ samples, and the sum is computed directly (`np.correlate`, $N M$ products per line instead of $N \log N$). In the default scene the range correlation uses $M = 1200$ lags and the azimuth correlation $M = 2085$ lags on the full 4591 x 1231 matrix.

Source: to be found (old spec `docs/SPEC.md` line 260 gives it without a source).

$$
y = \mathcal{F}^{-1}\left\{X(f)\left[\mathcal{F}\{w\,r\}(f)\right]^{*}\right\} \tag{2}
$$

**In words**: With the default zero padding ($N \ge 2n$ of docs/theory/rda.md eq. (1)) the direct correlation (1) equals the IFFT of the spectrum times the conjugate of the spectrum of the windowed replica, the matched filter of the frequency path. The $1/f_s$ scaling of (1) is the scaling that the range path has too. On the default scene the Range correlation equals Range FFT, Range matched filter and Range IFFT within 2e-7 of the peak, for the rectangular and the Kaiser window.

Source: to be found (old spec `docs/SPEC.md` line 260 states the equality without a source).

$$
l \in \mathbb{Z}:\ -\frac{L}{2} \le \frac{l}{f_s} - t_c < \frac{L}{2} \tag{3}
$$

**In words**: The replica lags are the integers whose time $l/f_s$ lies in the half-open interval of length $L$ around $t_c$. It is the same mask as the one of the windows and of the chirp, so the replica, the window and the chirp have the same support.

Source: to be found (old spec `docs/SPEC.md` line 260 gives the mask without a source).

$$
\eta \in \left[\eta_c - \frac{T_a}{2},\ \eta_c + \frac{T_a}{2}\right) \text{ at the PRF}, \qquad \eta_c = -\frac{R_0\tan\theta_{r,c}}{V_r}, \qquad T_a = \frac{\Delta f_{dop}}{K_a} \tag{4}
$$

**In words**: Both azimuth replicas span the exposure $T_a$ centred on the beam-centre crossing $\eta_c$ of the closest range of the column, sampled at the PRF with the lags of (3). The window of the replica follows the Doppler band $\Delta f_{dop}$. At zero squint $\eta_c$ is the zero-Doppler time itself.

Source: to be found (old spec `docs/SPEC.md` line 261: "$T_a$ of (5.38)", with $\eta_c = -R_0\tan\theta_{rc}/V_r$).

$$
r(\eta) = \sqrt{K_a}\,\exp\left(-j\pi K_a\eta^{2}\right) \tag{5}
$$

**In words**: The parabolic replica, the chirp of rate $-K_a$ that the Azimuth matched filter assumes. The gain $\sqrt{K_a}$ makes $|\mathcal{F}\{r\}|$ about $W_a$, so the time path keeps the gain of the frequency path. Its compressed peak phase is +$\pi/4$ above that of the Azimuth matched filter, because the frequency filter drops the stationary-phase constant, and the azimuth error is 0.13 m on both paths.

Source: to be found (old spec `docs/SPEC.md` line 261 gives it without a source).

$$
r(\eta) = \sqrt{K_a}\,\exp\left\{-j\frac{4\pi}{\lambda}\left[R(\eta) - R_0\right]\right\}, \qquad R(\eta) - R_0 = \frac{V_r^{2}\eta^{2}}{R(\eta) + R_0} \tag{6}
$$

**In words**: The hyperbolic replica, the exact range history of the target with the same gain as (5). The range difference is evaluated as $V_r^2\eta^2/(R + R_0)$, without the cancellation of subtracting two nearly equal ranges. Its azimuth error is 0.00 m.

Source: to be found (old spec `docs/SPEC.md` line 261 gives it without a source).

## Assumptions
- The correlation is the matched filter of the replica, with the input 0 outside its samples (old spec line 260).
- Equation (2) holds with the default zero padding ($N \ge 2n$) (old spec line 260).
- The parabolic replica (5) fits $K_a$ at the Doppler centroid only (old spec line 261, by the 0.13 m azimuth error).
- The azimuth correlation takes data that are not squint-corrected: with squint-corrected data the replica would have to be the one of `docs/theory/squint-correction.md` (old spec line 214: "refuses squint-corrected data for now").

## Choices
1. Azimuth replica: parabolic (5) or hyperbolic (6). Recommended: parabolic, the default of the block and the one that reproduces the Azimuth matched filter (old spec line 214). User: not recorded in the old spec.
2. Reference range of the azimuth replica: per range bin or scene centre (one replica). Recommended: per range bin (old spec line 214 lists both). User: not recorded in the old spec.

## Edge cases
- The input is taken as 0 outside its $N$ samples (old spec line 260).
- An azimuth correlation of squint-corrected data is refused: the node ends in error and the nodes below it are blocked (old spec line 214).

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| Range correlation against Range FFT, Range matched filter, Range IFFT | equal within 2e-7 of the peak | default scene, rectangular and Kaiser windows | 214 |
| Range correlation lags $M$ | 1200 | default scene | 214 |
| Azimuth correlation lags $M$ | 2085 | default scene | 214 |
| Matrix | 4591 x 1231 | default scene | 214 |
| Parabolic Azimuth correlation against the Azimuth matched filter path: chip maximum difference | 9.3e-4 of the peak | default scene | 214 |
| Same: peak magnitude ratio | 1.0001 | default scene | 214 |
| Same: peak phase | +$\pi/4$ | default scene | 214 |
| Same: PTA azimuth error | 0.130 m | default scene, both paths | 214 |
| Hyperbolic Azimuth correlation: PTA azimuth error | 0.000 m | default scene | 214 |
| Hyperbolic against parabolic: peak | 8.5 % higher (rectangular), 6.6 % higher (Kaiser) | default scene | 214 |
| $L_a$ in time | -1.7776 dB (rectangular), -1.6671 dB (Kaiser 2.5) | default scene | 214, 262 |
| $L_a$ in frequency | -1.7766 dB (rectangular), -1.6663 dB (Kaiser 2.5) | default scene | 214 |

## References
[H] Course handout (SAR lecture notes), chapter 5 and 7. Listed in `papers/TO_DOWNLOAD.md`.
