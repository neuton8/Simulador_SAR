# Time-domain back-projection

Status: Draft

## Question
What is computed: the focused image of range-compressed data by summing, for every pixel, the pulses of its exposure, each read at the exact range from the antenna to the pixel and phase-aligned. The input is the matrix of the Processing canvas after the Range correlation block (rows azimuth time, columns range time, both in the time domain). The project returns the focused matrix on the zero-Doppler grid as the output of the Back-projection block; no FFT is used anywhere in its chain, and no RCMC is needed because every pulse is read where the target really is.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $a$ | pixel row (zero-Doppler time $\eta_a$) | 1 | `row` |
| $j$ | pixel column (closest range $R_0 = c\tau_j/2$) | 1 | `col` |
| $R_0$ | closest-approach range of the pixel column | m | `closest_ranges` |
| $R_{0c}$ | closest-approach range of the scene centre | m | `scene_closest_range` |
| $\eta_a$ | zero-Doppler time of the pixel | s | none |
| $\eta_n$ | slow time of pulse $n$ | s | `eta` plus the pixel's row |
| $V_r$ | platform velocity | m/s | `velocity` |
| $R_n$ | antenna-to-pixel range at pulse $n$, the range history of docs/theory/scene-geometry.md eq. (9) | m | `ranges` (`range_equation`) |
| $s_{rc}[n, m]$ | range-compressed pulse $n$, sample $m$ | 1 | `lines`, `data.data` |
| $g_n$ | pulse $n$ read at the delay $2R_n/c$ | 1 | `samples`, `pulses` |
| $u_n$ | fractional column to read, relative to the first column held | samples | `positions` |
| $\tau_n$ | delay $2R_n/c$ | s | `two_way_delay` |
| $f_s$ | range sampling rate | Hz | `data.range.rate` |
| $m_0$ | absolute index of the first range sample | 1 | `data.range.first_index` |
| $m$, $L$, $i$ | first tap sample, number of taps (8 by default) and tap index of the kernel | 1 | `taps` |
| $h$ | Kaiser-sinc interpolation kernel of docs/theory/rda.md eq. (8) | 1 | `sinc_kernel_table` |
| $w_n$ | window weight of pulse $n$ at the pixel | 1 | `weights` |
| $\lambda$ | wavelength | m | `wavelength` |
| $\theta_{r,c}$ | squint angle at the beam centre | rad | `squint` |
| $K_a$ | azimuth FM rate, docs/theory/scene-geometry.md eq. (24) | Hz/s | `fm_rate` |
| $\mathrm{PRF}$ | pulse repetition frequency | Hz | `prf` |
| $G$ | gain $\sqrt{K_a}/\mathrm{PRF}$ | 1 | `gain`, `gains` |
| $I(a, j)$ | image pixel | 1 | output of `backprojection_sum` |
| $\eta_c$, $T_a$ | beam-centre crossing time and 3 dB exposure of the pixel's closest range, docs/theory/scene-geometry.md eq. (8) and docs/theory/scene-geometry.md eq. (23) | s | `centre`, `length` of `azimuth_aperture` |
| $\Delta a$ | rows by which the output azimuth axis starts after the input's | rows | `shift` |

## Equations
$$
R_n = \sqrt{R_0^{2} + V_r^{2}(\eta_n - \eta_a)^{2}} \tag{1}
$$

**In words**: The exact hyperbolic range from the antenna at slow time $\eta_n$ to the pixel whose zero-Doppler time is $\eta_a$ and whose closest range is $R_0$. There is no parabolic approximation and no range cell migration correction, because every pulse is read where the target really is.

Source: to be found (old spec `docs/SPEC.md` line 215 gives the formula without a source).

$$
g_n = \sum_{i=0}^{L-1} s_{rc}[n, m+i]\, h(u_n - m - i), \qquad u_n = \tau_n f_s - m_0, \qquad \tau_n = \frac{2R_n}{c} \tag{2}
$$

**In words**: The range-compressed pulse is sampled at the delay $2R_n/c$, which falls between two samples, with the 8-tap Kaiser-sinc kernel of the RCMC (docs/theory/rda.md eq. (8); table every 1/256 sample, Kaiser $\beta = 2.5$). The read is done without an FFT and samples outside the data count as zero.

Source: to be found (old spec `docs/SPEC.md` line 215 describes the read in words; the formula is the declaration of the `sinc_interpolate_at` primitive in the code).

$$
I(a, j) = G \sum_{n} w_n\, g_n\, e^{+j\frac{4\pi}{\lambda}\left(R_n - R_0\cos\theta_{r,c}\right)}, \qquad G = \frac{\sqrt{K_a}}{\mathrm{PRF}} \tag{3}
$$

**In words**: Each pulse of the exposure of docs/theory/time-domain-compression.md eq. (4) is weighted by the same window as the Azimuth matched filter, read by (2), multiplied by the carrier phase of its range and summed. The phase is referenced to $R_0\cos\theta_{r,c}$, so the image has no range phase ramp and its peak phase is arbitrary, as in the RDA. The gain $G$ is the one of the Azimuth correlation, so the images compare. On the default scene the SNR loss $L_a$ is -1.7776 dB.

Source: to be found (old spec `docs/SPEC.md` line 215 gives it without a source; the code of `backprojection_sum` cites Duersch & Long (2015), eq. (22)).

$$
\Delta a = \operatorname{round}\left(\frac{R_{0c}\tan\theta_{r,c}\,\mathrm{PRF}}{V_r}\right) \tag{4}
$$

**In words**: The image is on the zero-Doppler grid: its azimuth axis starts $\Delta a$ rows after the input's, so a squinted target focuses inside the matrix without squint correction. The shift is 1255 rows in the default scene and 0 at broadside.

Source: to be found (old spec `docs/SPEC.md` line 215 gives it without a source).

## Assumptions
- The data are not squint-corrected; squint-corrected data are refused (old spec line 215).
- The pulses of the exposure outside the input count as zero (code step text of the block; not stated in the old spec).
- Flat Earth and a straight track (index Constraints).

## Choices
1. Region: target patches (`targets`, the default: a $P \times P$ patch of 128 by 128 pixels around each target's expected cell, zeros elsewhere) or the full image (every pixel). Recommended: target patches, which take seconds; the full image sums every pixel (old spec line 215). User: not recorded in the old spec.
2. Interpolation: 8 taps and Kaiser $\beta = 2.5$ by default (old spec line 215). User: not recorded in the old spec.

## Edge cases
- The azimuth axis of the image starts $\Delta a$ rows later than the input's (4).
- Pixels outside the target patches are zero when the region is `targets` (old spec line 215).

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| Azimuth error | 0.000 m | default scene, rectangular windows, region `targets` | 215 |
| Range error | 0.021 m | same | 215 |
| IRW range | 1.330 m | same | 215 |
| PSLR range | -13.29 dB | same | 215 |
| IRW azimuth | 0.551 m | same | 215 |
| PSLR azimuth | -17.80 dB | same | 215 |
| IRW azimuth, PSLR azimuth, hyperbolic Azimuth correlation path | 0.551 m, -17.78 dB | same | 215 |
| $L_a$ | -1.7776 dB | same | 215 |
| Azimuth error, range error, IRW azimuth | 0.000 m, 0.021 m, 0.576 m | 10 deg squint without squint correction | 215 |
| Zero-Doppler shift $\Delta a$ | 1255 rows (0 at broadside) | default scene | 215 |

## References
[DL] Duersch, M. I. and Long, D. G. (2015), cited by the code of `backprojection_sum` (eq. (22)); not in the old spec and not yet in `papers/TO_DOWNLOAD.md`.
