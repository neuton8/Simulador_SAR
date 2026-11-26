# Point-target analysis

Status: Draft

## Question
What is computed: the quality of a focused point target, from the 1D compressed pulse of the Signal workspace (a complex line on a fast-time axis) and from the focused 2D image of the Processing canvas (a complex matrix with azimuth rows and range columns in the time domain). A short chip around the coarse peak is cut out and interpolated by FFT zero padding; from the interpolated chip the project reads the peak position, magnitude and phase, the impulse response width (IRW), the peak and integrated sidelobe ratios (PSLR, ISLR), the geometric position error and, with receiver noise on, the measured image SNR next to the expected one. The 1D results are returned by the `point_target_analysis` and `phase_error_analysis` stages, the 2D ones by the Point-target analysis block of the Processing canvas.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $h[n]$ | complex line or image around the target | 1 | `x`, `data.data` |
| $\tilde{h}$ | interpolated chip | 1 | `chip` |
| $\tilde{t}_m$ | chip axis coordinate (time, or metres in 2D) | s or m | `chip_time`, `chip_along_track`, `chip_range` |
| $n_p$ | coarse peak index | 1 | `center`, `peak_index` |
| $M$ | chip size | samples | `chip_size` |
| $U$ | upsampling factor | 1 | `upsample_factor` |
| $\Delta t$ | sampling period $1/f_s$ | s | none |
| $m_p$, $(i_p, j_p)$ | chip peak index | 1 | `peak` |
| $t_p$, $(x_p, y_p)$ | peak position | s, m | `peak_position`, `peak_position_2d` |
| $h_0$, $h_1$ | cuts through the peak along axis 0 and axis 1 | 1 | `peak_profile` |
| $\lvert h_p\rvert$ | peak magnitude | 1 | `peak_magnitude` |
| $\phi_p$ | peak phase | rad | `peak_phase` |
| $\mathrm{IRW}$ | impulse response width | s or m | `impulse_response_width` |
| $\gamma_w$ | window IRW broadening factor | 1 | `irw_broadening` |
| $\mathrm{IRW}_0$ | IRW without phase error | s | `reference_irw` |
| $\mathrm{PSLR}$, $\mathrm{ISLR}$ | peak and integrated sidelobe ratio | dB | `peak_sidelobe_ratio`, `integrated_sidelobe_ratio` |
| $\alpha$ | main-lobe width factor of the ISLR | 1 | `main_lobe_factor` |
| $\mathcal{M}$ | main-lobe region | none | none |
| $x$, $R_0$ | along-track position and closest-approach range of a target | m | `target_cell` |
| $V_r$ | platform velocity | m/s | `velocity` |
| $\eta$, $\tau$ | azimuth time and range delay | s | `eta_sub`, `tau_sub` |
| $\eta_{ca}$ | zero-Doppler time $x/V_r$ | s | `zero_doppler_time` |
| $f_{\eta c}$ | Doppler centroid | Hz | `centroid`, `doppler_centroid` |
| $c$ | speed of light | m/s | none |
| $\hat{N}$ | noise power estimate | image power unit | `noise_floor` |
| $s_k$ | image samples in the noise box | 1 | `samples` |
| $\mathrm{SNR}_{meas}$ | measured image SNR | dB | `measured_image_snr` |
| $\mathrm{SNR}_{img}$ | ideal image SNR of the link budget | dB | `ideal` (web: `idealSnr`) |
| $\mathrm{SNR}_{exp}$ | expected image SNR | dB | `expected` (web) |
| $L$, $L_r$, $L_a$ | SNR loss of a weighted matched filter: general, range, azimuth | dB | `matched_filter_snr_loss`, `range_snr_loss`, `azimuth_snr_loss` |
| $a_k$ | signal envelope on the support | 1 | `envelope` |
| $w_k$ | window weight | 1 | `weights` |
| $M_s$ | samples in the window's support | 1 | `a.size` |
| $p_{az}$ | azimuth beam amplitude pattern | 1 | `evaluate_plane(az, angle)` |
| $\theta_k$, $\theta_{rc}$ | Doppler direction of bin $k$ and squint angle | rad | `doppler_beam_angle`, `squint` |
| $\lambda$ | wavelength | m | `lam` |

## Equations
$$
\tilde{h} = \mathcal{F}^{-1}_{UM}\left\{Z_U\left(\mathcal{F}_{M}\{h[n_p - \lfloor M/2 \rfloor + m]\}\right)\right\}, \quad \tilde{t}_m = t_{n_p - \lfloor M/2 \rfloor} + \frac{m\,\Delta t}{U} \tag{1}
$$

**In words**: Cut $M$ samples around the coarse peak, transform them, pad the spectrum with zeros in the middle up to $UM$ bins and transform back: the chip is interpolated $U$ times finer without a new measurement. The defaults are a 32-sample chip interpolated by 16. The peak, the $-3$ dB crossings and the sidelobe maxima are then read on this finer grid.

Source: to be found (old spec `docs/SPEC.md` line 265 states "32-sample chip around the coarse peak, FFT zero-padding interpolation by 16" without a source).

$$
\tilde{h} = \mathcal{F}^{-1}_{UM \times UM}\left\{Z_U\left(\mathcal{F}_{M \times M}\{h[\mathbf{n}_p - \lfloor M/2 \rfloor + \mathbf{m}]\}\right)\right\} \tag{2}
$$

**In words**: The same interpolation on both axes of the image: an $M \times M$ chip around the coarse peak becomes a $UM \times UM$ chip. It is the chip from which the 2D analysis reads every metric.

Source: to be found (old spec `docs/SPEC.md` line 263 names the FFT interpolation without a source; the form is the declaration of the `interpolated_chip_2d` primitive in the code).

$$
t_p = \tilde{t}_{m_p}, \qquad m_p = \arg\max_m \left|\tilde{h}[m]\right| \tag{3}
$$

**In words**: The peak position of the 1D chip: the coordinate of its largest magnitude. It is reported as the peak position used for geometric calibration.

Source: to be found (old spec `docs/SPEC.md` line 104 names "peak position for geometric calibration"; the form is the declaration of the `peak_position` primitive in the code).

$$
(x_p, y_p) = (\tilde{x}_{i_p}, \tilde{y}_{j_p}), \qquad (i_p, j_p) = \arg\max_{i,j} \left|\tilde{h}[i, j]\right| \tag{4}
$$

**In words**: The peak position of the 2D chip along the two axes: the coordinates of its largest magnitude. The position error of (18) compares it with where the target should be.

Source: to be found (the form is the declaration of the `peak_position_2d` primitive in the code).

$$
h_0[i] = \tilde{h}[i, j_p], \qquad h_1[j] = \tilde{h}[i_p, j] \tag{5}
$$

**In words**: The two cuts through the peak of the 2D chip, one along each axis. The per-axis IRW, PSLR and ISLR are measured on these cuts as on a 1D chip.

Source: to be found (the form is the declaration of the `peak_profile` primitive in the code).

$$
|h_p| = \max_m \left|\tilde{h}[m]\right| \tag{6}
$$

**In words**: The magnitude of the interpolated peak, reported as the peak magnitude used for radiometric calibration.

Source: to be found (old spec `docs/SPEC.md` line 104 names "peak magnitude for radiometric calibration"; the form is the declaration of the `peak_magnitude` primitive in the code).

$$
\phi_p = \arg \tilde{h}[m_p] \tag{7}
$$

**In words**: The phase of the interpolated chip at its peak, in radians. For the `replica` filter of `chirp-compression.md` it is 0 and for the `analytic` filter it is $+\pi/4\,\mathrm{sgn}(K)$.

Source: to be found (old spec `docs/SPEC.md` line 104 names "peak phase"; the form is the declaration of the `peak_phase` primitive in the code).

$$
\mathrm{IRW} = \tilde{t}_{+} - \tilde{t}_{-}, \qquad \left|\tilde{h}(\tilde{t}_{\pm})\right| = \frac{|h_p|}{\sqrt{2}} \tag{8}
$$

**In words**: The width of the main lobe measured where the magnitude has dropped $3$ dB below the peak, that is to $1/\sqrt{2}$ of it, with each crossing found by linear interpolation. A crossing must lie inside the chip, otherwise the width is not measurable.

Source: to be found (old spec `docs/SPEC.md` lines 104 and 263 name the IRW without a formula; the form is the declaration of the `impulse_response_width` primitive in the code).

$$
\mathrm{IRW}_{samples} = \mathrm{IRW}\,f_s \tag{9}
$$

**In words**: The IRW expressed in samples of the sampling rate, so that a reader sees how many samples one resolution cell holds.

Source: to be found (the form is the declaration of the `samples_per_resolution` primitive in the code).

$$
\gamma_w = \frac{\mathrm{IRW}\,|K|\,T}{0.886} \tag{10}
$$

**In words**: The IRW over the unweighted resolution $0.886/(|K|T)$ of `chirp-compression.md`: 1 for the rectangular window and larger for a window that tapers the band.

Source: to be found (old spec `docs/SPEC.md` line 104 names "IRW broadening gamma_w"; the form is the declaration of the `irw_broadening` primitive in the code).

$$
\Delta_{\mathrm{IRW}} = 100\left(\frac{\mathrm{IRW}}{\mathrm{IRW}_0} - 1\right) \tag{11}
$$

**In words**: The IRW broadening in percent relative to the IRW without phase error: 0 when equal to the reference and positive when the phase error widens the peak.

Source: to be found (old spec `docs/SPEC.md` line 104 names "IRW broadening % relative to QPE = 0"; the form is the declaration of the `relative_irw_broadening` primitive in the code).

$$
\mathrm{PSLR} = 20\log_{10}\frac{\max_{m \notin \mathcal{M}} \left|\tilde{h}[m]\right|}{|h_p|} \tag{12}
$$

**In words**: The highest sidelobe over the main-lobe peak, in dB (negative). The main lobe $\mathcal{M}$ is bounded by the first nulls, the first local minima on each side of the peak, so the sidelobes are everything outside them. A chip with no sidelobe on one side gives no PSLR.

Source: to be found (old spec `docs/SPEC.md` line 265: "PSLR main lobe is bounded by the first nulls").

$$
\mathrm{ISLR} = 10\log_{10}\frac{P_{total} - P_{main}}{P_{main}}, \qquad P_{main} = \sum_{|\tilde{t}_m - t_p| \le \alpha\,\mathrm{IRW}/2} \left|\tilde{h}[m]\right|^{2} \tag{13}
$$

**In words**: The power outside the main lobe over the power inside it, in dB. The main lobe is the interval $|t - t_p| \le 2.8\,\mathrm{IRW}/2$, that is $\alpha = 2.8$ by default, around the peak. The chip holds only part of the sidelobe power, so a larger chip gives a more complete ISLR.

Source: to be found (old spec `docs/SPEC.md` line 265: "ISLR main lobe is `|t - t_p| <= 2.8 IRW / 2`").

$$
\mathrm{ISLR}_{2D} = 10\log_{10}\frac{P_{total} - P_{main}}{P_{main}}, \qquad \mathcal{M} = \left\{|x - x_p| \le \tfrac{\alpha\,\mathrm{IRW}_x}{2}\right\} \times \left\{|y - y_p| \le \tfrac{\alpha\,\mathrm{IRW}_y}{2}\right\} \tag{14}
$$

**In words**: The same ratio on the 2D chip, with the main lobe the rectangle that applies the rule of (13) on each axis with that axis's IRW.

Source: to be found (old spec `docs/SPEC.md` line 265: "the 2D main lobe is the rectangle with the same rule per axis").

$$
\eta_{ca} = \frac{x}{V_r}, \qquad \tau_0 = \frac{2R_0}{c} \tag{15}
$$

**In words**: Where target $i$ should focus: at its zero-Doppler time and at the two-way delay of its closest-approach range. The brightest sample within $\pm 32$ samples of this position, on each axis, is taken as the coarse peak.

Source: to be found (old spec `docs/SPEC.md` line 263: "peak searched within +/-32 samples of `(eta_ca, 2R_0/c)`").

$$
\tilde{s}(\eta_n, \tau) = s(\eta_n, \tau)\,e^{-j2\pi f_{\eta c}\eta_n} \tag{16}
$$

**In words**: A focused target still carries the azimuth carrier at the Doppler centroid, so its band straddles half the PRF and would break the FFT interpolation. Multiplying each row by the conjugate carrier before the interpolation moves the chip to baseband.

Source: to be found (old spec `docs/SPEC.md` line 263: "the chip is demodulated by `exp(-j 2 pi f_etac eta)` before the FFT interpolation").

$$
x = V_r\,\eta, \qquad R = \frac{c\,\tau}{2} \tag{17}
$$

**In words**: The chip axes are given in metres: azimuth time becomes along-track position and range delay becomes slant range.

Source: to be found (old spec `docs/SPEC.md` line 263: "chip axes in metres (`x = V_r eta`, `R = c tau/2`)").

$$
\Delta x = x_p - x, \qquad \Delta R = R_p - R_0 \tag{18}
$$

**In words**: The geometric error of a focused target: the peak position of (4) minus the position where the target should be, along track and in range, in metres. A value near 0 means the processing put the target where the geometry says it is.

Source: to be found (the form is the "Quality per axis" step of the `point_target_analysis_2d` stage in the code; the old spec names "peak position for geometric calibration").

$$
\hat{N} = \frac{\operatorname{median}_k |s_k|^{2}}{\ln 2} \tag{19}
$$

**In words**: The noise power around a target from the median of the sample power over the noise box, divided by $\ln 2$. The power of circular Gaussian noise is exponentially distributed and its median is $\ln 2$ times the mean, so a few bright samples such as sidelobes or other targets barely move the estimate.

Source: to be found (old spec `docs/SPEC.md` line 268: "Floor `N̂ = median|s|²/ln 2`").

$$
\mathrm{SNR}_{meas} = 10\log_{10}\frac{|h_p|^{2} - \hat{N}}{\hat{N}} \tag{20}
$$

**In words**: The measured image SNR of a target in dB: the peak power with the noise power subtracted, over the noise power. The floor is subtracted because the expected power of a peak plus noise is the peak power plus the noise power.

Source: to be found (old spec `docs/SPEC.md` line 268).

$$
L = 10\log_{10}\frac{\left(\sum_{k=1}^{M_s} a_k w_k\right)^{2}}{M_s\sum_{k=1}^{M_s} w_k^{2}} \tag{21}
$$

**In words**: The SNR loss of a weighted matched filter against the ideal coherent gain $M_s$, over the $M_s$ samples of the window's support. It is 0 dB for a rectangular window on a flat envelope and negative otherwise. For the Kaiser window with roll-off 2.5 the old spec gives $L_r = -0.3646$ dB in range and $L_a = -1.6663$ dB in azimuth, and $-1.7766$ dB for the rectangular window, which is the beam taper alone.

Source: to be found (old spec `docs/SPEC.md` line 267).

$$
a_k = p_{az}^{2}(\theta_k - \theta_{rc}), \qquad \sin\theta_k = \sin\theta_{rc} + \frac{\lambda\,(f_k - f_{\eta c})}{2V_r} \tag{22}
$$

**In words**: The signal envelope of the azimuth loss in (21): the two-way azimuth beam pattern at the direction of each Doppler bin of the 3 dB Doppler band. In range the envelope is 1 on every sample.

Source: to be found (old spec `docs/SPEC.md` line 267).

$$
\mathrm{SNR}_{exp} = \mathrm{SNR}_{img} + L_r + L_a \tag{23}
$$

**In words**: The expected image SNR of a target: the ideal image SNR of the link budget plus the range and azimuth losses of the compression blocks. The measured value of (20) is compared with it. The old spec's seed-1 X-band run gives ideal 47.75, expected 45.72 and measured 45.82 dB.

Source: to be found (old spec `docs/SPEC.md` lines 209 and 267 name "ideal, expected, measured" and the losses without the sum; the form is the "Image SNR" step of the `point_target_analysis_2d` stage in the code).

## Assumptions
- Equation (13) takes the main lobe as $\alpha\,\mathrm{IRW}$ wide; the first nulls of an unweighted sinc sit near $\pm 1.13$ IRW, so the interval also takes in the start of the first sidelobes (code help text).
- Equation (19) assumes the noise is circular Gaussian, so that $|s|^2$ is exponential, and that the noise box holds noise only: the 33-sample bands through every target are left out.
- Equation (23) does not model a cut aperture (a target cut by the flight) or the RCMC interpolation (old spec line 269).
- The chip must hold the main lobe and, for the PSLR, at least one sidelobe on each side.

## Choices
1. Noise-floor estimator: the median over a local box of $\pm 64$ samples per axis with the bands within 16 samples of every target left out, or a global median of the image. Recommended: the local box, because a global median read 1 to 3.5 dB low as the gate holds the targets (old spec line 268). User: to confirm at review.
2. Main-lobe width of the ISLR: $\alpha = 2.8$ times the IRW. Recommended: 2.8, the old spec's value (line 265). User: to confirm at review.

## Edge cases
- No $-3$ dB crossing inside the chip: the IRW is not measurable (a 422 in the 1D stage, none in the phase-error and 2D results).
- No sidelobe on one side of the main lobe: the PSLR is not measurable.
- No power outside the main lobe: the ISLR is not measurable.
- $|h_p|^2 \le \hat{N}$, an empty noise box or no receiver noise: the measured SNR is null (old spec line 268).
- A target whose expected position lies outside the image, or whose chip does not fit in it, has no metrics and carries an error text.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| Range SNR loss $L_r$ | $-0.3646$ dB | Kaiser 2.5 | 267 |
| Azimuth SNR loss $L_a$ | $-1.6663$ dB | Kaiser 2.5 | 267 |
| Azimuth SNR loss $L_a$ | $-1.7766$ dB | rectangular, the beam taper alone | 267 |
| Ideal, expected, measured image SNR | 47.75, 45.72, 45.82 dB | X-band preset, seed 1 | 269 |
| Ideal, expected, measured image SNR | 27.36, 25.33, 25.78 dB | ERS preset, seed 1 | 269 |
| Gap measured minus expected | within 0.6 dB | every preset except the drone, seed 1 | 269 |
| Gap measured minus expected | 11 dB low | drone preset (its $-71$ dB RDA skirt sits above the noise in the box) | 269 |
| Underestimate of a global median | 1 to 3.5 dB low | | 268 |
| Chip, interpolation | 32 samples, 16 | defaults | 265 |
| Coarse peak search | $\pm 32$ samples | | 263 |
| Noise box | $\pm 64$ samples per axis, bands of 16 samples left out | | 268 |

## References
None yet: the old spec gives no source for these equations.
