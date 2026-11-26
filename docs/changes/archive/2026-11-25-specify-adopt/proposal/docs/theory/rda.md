# Range-Doppler algorithm: axis transforms, RCMC and azimuth matched filter

Status: Draft

## Question
What is computed: the focusing of range-compressed point-target data in the range-Doppler domain. The input is a complex matrix with azimuth rows and range columns. Each axis is Fourier transformed on a zero-padded, centred grid (the azimuth one centred on the Doppler centroid); the range cell migration is removed by sinc interpolation of every range line (RCMC); and every range bin is multiplied by the azimuth matched filter. The project shows each intermediate matrix as the output of a block on the Processing canvas: Range FFT, Range IFFT, Azimuth FFT, Azimuth IFFT, RCMC and Azimuth matched filter. The range matched filter itself is in `docs/theory/chirp-compression.md`; the squint-corrected variants are in `docs/theory/squint-correction.md`.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $n$ | samples of a line before padding | 1 | `num_samples` (`padded_length`), `x.shape[axis]` |
| $m$ | candidate transform length | 1 | none |
| $a, b, c, d, e$ | non-negative integers of a fast length | 1 | none |
| $N$ | transform length after padding | 1 | `length` |
| $f_s$ | sampling rate of the axis: $f_s$ in range, PRF in azimuth | Hz | `sampling_rate` |
| $\Delta t$ | sampling period $1/f_s$ | s | none (`1 / sampling_rate`) |
| $\Delta f$ | frequency step $f_s/N$ | Hz | none |
| $g$, $G$ | signal and spectrum along the axis | 1, s | `x`, `spectrum` |
| $t_n$ | sample time, zero at index $\lfloor N/2 \rfloor$ | s | none |
| $f_k$ | frequency of bin $k$ | Hz | `shifted_frequency_axis` |
| $k$ | bin index | 1 | none |
| $k_c$ | centre bin: the bin placed at the middle of the axis | 1 | `center_bin` |
| $f_c$ | centre frequency of the band | Hz | `center_frequency` |
| $n_{out}$ | samples kept by the inverse transform | 1 | `length` of `inverse_fourier_transform_axis` |
| $f_{\eta c}$ | Doppler centroid, docs/theory/scene-geometry.md eq. (20) | Hz | `centroid`, `doppler_centroid` |
| $f_\eta$ | azimuth (Doppler) frequency | Hz | `doppler_frequency` |
| $\Delta R$ | range cell migration in the range-Doppler domain | m | `range_cell_migration` |
| $\lambda$ | wavelength | m | `wavelength` |
| $R_0$ | closest-approach range of a range column | m | `closest_range` |
| $V_r$ | platform velocity | m/s | `velocity` |
| $\Delta n$ | migration in range samples | 1 | `migration_samples` |
| $c$ | speed of light | m/s | `SPEED_OF_LIGHT` |
| $x$, $y$ | input and interpolated rows of the RCMC | 1 | `x`, output of `sinc_interpolation` |
| $j$ | output column | 1 | none |
| $\Delta n_{kj}$ | shift in samples of row $k$ at column $j$ | 1 | `shift` |
| $L$ | number of taps of the kernel | 1 | `taps` |
| $i$ | tap index | 1 | none |
| $h$ | interpolation kernel, unit gain | 1 | `sinc_kernel_table` |
| $u$ | distance from the read position to a tap | samples | none |
| $w_K$ | Kaiser window of length $L$ | 1 | `kaiser_window` |
| $\beta$ | Kaiser roll-off of the kernel (2.5 by default) | 1 | `beta` |
| $H_{az}$ | azimuth matched filter | 1 | `azimuth_matched_filter` |
| $W_a$ | azimuth window over the Doppler band $f_{\eta c} \pm \Delta f_{dop}/2$ | 1 | `window` |
| $\Delta f_{dop}$ | 3 dB Doppler bandwidth, docs/theory/scene-geometry.md eq. (21) | Hz | `band`, `doppler_bandwidth` |
| $K_a$ | azimuth FM rate of the range bin $R_0$, docs/theory/scene-geometry.md eq. (24) | Hz/s | `fm_rate`, `azimuth_fm_rate` |

## Equations
$$
N = \min\left\{m \ge 2n : m = 2^{a}3^{b}5^{c}7^{d}11^{e}\right\} \tag{1}
$$

**In words**: Each line of $n$ samples is padded with zeros to the shortest fast FFT length of at least $2n$, so that the correlation of a matched filter does not wrap around the ends of the line. With padding off the length stays $n$. In the default scene the range FFT length is 2464 and the azimuth FFT length is 9216.

Source: to be found (old spec `docs/SPEC.md` lines 219 and 260 state "N >= 2n" and the two lengths; the formula is the declaration of the `padded_length` primitive in the code).

$$
G(f_k) = \Delta t \sum_{n=0}^{N-1} g(t_n)\, e^{-j 2\pi f_k t_n}, \qquad t_n = \frac{n - \lfloor N/2 \rfloor}{f_s} \tag{2}
$$

**In words**: The centred Fourier transform of docs/theory/chirp-compression.md eq. (4) along one axis of the matrix. The line is padded with zeros at its end, $t = 0$ sits at index $\lfloor N/2 \rfloor$ of the padded line, and the output band is rolled by $-k_c$ (see (4) and (5)) so that bin $k_c$ lies at the middle of the axis. The sum is scaled by $\Delta t$ like the continuous transform.

Source: to be found (old spec `docs/SPEC.md` line 256 describes it in words; the formula is the declaration of the `fourier_transform_axis` primitive in the code).

$$
g(t_n) = \Delta f \sum_{k=0}^{N-1} G(f_k)\, e^{j 2\pi f_k t_n}, \qquad n < n_{out}, \qquad \Delta f = \frac{f_s}{N} \tag{3}
$$

**In words**: The inverse of (2), as docs/theory/chirp-compression.md eq. (5) is the inverse of its eq. (4). It undoes the roll by $k_c$ and keeps only the first $n_{out}$ samples, so the zero-padded tail is dropped and each line returns to its original length.

Source: to be found (old spec `docs/SPEC.md` line 256: "undoes the roll and keeps the first `n` samples"; the formula is the declaration of the `inverse_fourier_transform_axis` primitive in the code).

$$
k_c = \left\lfloor \frac{f_c N}{f_s} + \frac{1}{2} \right\rfloor \tag{4}
$$

**In words**: The bin of an $N$-point axis closest to the centre frequency $f_c$ of the band. For the azimuth FFT the centre frequency is the Doppler centroid $f_{\eta c}$, so a squinted band that would wrap around $\pm\mathrm{PRF}/2$ stays in one piece. In the default scene $f_{\eta c} = 273.61$ Hz gives $k_c = 4203$.

Source: to be found (old spec `docs/SPEC.md` line 219 gives the worked value; the formula is the declaration of the `frequency_center_bin` primitive in the code).

$$
f_k = \left(k + k_c - \lfloor N/2 \rfloor\right)\frac{f_s}{N} \tag{5}
$$

**In words**: The frequency of bin $k$ on an axis whose band is centred on bin $k_c$; with $k_c = 0$ it is the usual centred axis of docs/theory/chirp-compression.md eq. (3). In the default scene the azimuth axis, centred on $k_c = 4203$, runs from -26.4 Hz to 573.6 Hz.

Source: to be found (old spec `docs/SPEC.md` line 256 gives the formula without a source).

$$
\Delta R(f_\eta) = \frac{\lambda^{2} R_0 f_\eta^{2}}{8 V_r^{2}} \tag{6}
$$

**In words**: In the range-Doppler domain every target at closest range $R_0$ follows the same migration curve, whatever its azimuth position, so all targets at one range are corrected together. It is evaluated on the absolute Doppler axis, so a squinted band is offset as well as bent. In the default scene the migration is 4.56 m at $f_{\eta c}$ and 14.94 m at the upper 3 dB Doppler edge, against a range cell of 1.249 m.

Source: Cumming & Wong (2005), eq. (6.25).

$$
\Delta n = \frac{2\,\Delta R\,f_s}{c} \tag{7}
$$

**In words**: The migration (6) expressed in range samples: the two-way path $2\,\Delta R$ divided by $c$ is a delay, and the delay times $f_s$ is a number of samples. The shift is fractional, so it is applied by interpolation (8). Over the 3 dB Doppler band the range peak of the default scene spans columns 601 to 613 before RCMC.

Source: to be found (old spec `docs/SPEC.md` line 257: "shift `2 Delta R f_s/c` samples").

$$
\begin{aligned}
y[k, j] &= \sum_{i=0}^{L-1} x[k, n + i]\, h\!\left(j + \Delta n_{kj} - n - i\right), \qquad n = \left\lfloor j + \Delta n_{kj} \right\rfloor - \tfrac{L}{2} + 1, \\
h(u) &= \frac{\mathrm{sinc}(u)\, w_K(u)}{\sum_{i} \mathrm{sinc}(u_i)\, w_K(u_i)}
\end{aligned} \tag{8}
$$

**In words**: Each range line is read at column $j + \Delta n_{kj}$ with an $L$-tap sinc kernel tapered by a Kaiser window, and the kernel is normalised to unit gain so the interpolation does not change the energy of the target. The defaults are 8 taps and $\beta = 2.5$; the kernel is tabulated every 1/256 sample, and samples outside the range gate count as zero. After RCMC the range peak of the default scene sits in column 601 (600.55 expected).

Source: to be found (old spec `docs/SPEC.md` line 257 describes the kernel in words; the formula is the declaration of the `sinc_interpolation` primitive in the code).

$$
H_{az}(f_\eta, R_0) = W_a(f_\eta)\exp\left\{-j\pi\frac{f_\eta^{2}}{K_a(R_0)}\right\} \tag{9}
$$

**In words**: The carrier phase of a target is an azimuth chirp, whose spectrum is $e^{+j\pi f_\eta^2/K_a}$ by stationary phase; this filter is its conjugate, tapered by a window over $f_{\eta c} \pm \Delta f_{dop}/2$. $K_a$ is taken per range bin, or at the scene centre for every bin. Without RCMC the peak of the default scene drops 3.8 times, and with the scene-centre reference a target 1000 m farther in ground range defocuses (peak divided by 6) and shifts about 10 m in azimuth.

Source: to be found (old spec `docs/SPEC.md` line 259 gives the formula with $K_a$ of handout eq. (5.39) and no source for the filter).

## Assumptions
- Equation (6) is the parabolic (second-order) approximation of the range history, valid for a small squint and a narrow Doppler band (old spec line 257).
- Equation (9) uses $K_a$ at one Doppler frequency (the centroid), so the rest of the hyperbolic phase leaves a small azimuth shift: +0.13 m in the default scene (old spec line 220).
- There is no secondary range compression (SRC): the old spec's RDA is "sinc RCMC, no SRC" (line 208).
- Motion compensation is deferred: the tilt of the raw data is nominal range cell migration, corrected by RCMC (old spec line 218).
- The geometry is flat Earth with a straight track (index Constraints).

## Choices
1. Reference range of RCMC and of the azimuth filter: per range bin ($R_0 = c\tau/2$ of each column) or scene centre (one $R_0$ for every column). Recommended: per range bin (the default of the code); the scene-centre option shows the defocus of a single reference (old spec lines 220 and 259). User: not recorded in the old spec.
2. Zero padding of the FFTs: on (default, $N \ge 2n$ of (1)) or off (the line wraps around). Recommended: on, because the correlation of a matched filter would wrap around the ends of the line otherwise (old spec line 260). User: not recorded in the old spec.
3. RCMC kernel: 8 taps, Kaiser $\beta = 2.5$ (old spec line 257). User: not recorded in the old spec.

## Edge cases
- Samples read outside the range gate are zero (old spec line 257).
- A sub-sample shift is rounded to 1/256 of a sample (old spec line 257).
- A non-positive sampling rate, an empty input or a length outside $[1, N]$ in the inverse transform is rejected with a `ValueError` by the primitives.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| Range FFT length | 2464 | default scene | 219 |
| Azimuth FFT length | 9216 | default scene | 219 |
| Centre bin $k_c$ and Doppler centroid | 4203, 273.61 Hz | default scene | 219 |
| Doppler axis | -26.4 Hz to 573.6 Hz | default scene | 219 |
| Compressed column of the beam-centre row 2296 | 604 (604.20 expected) | default scene, range compression | 219 |
| Compressed peak | 0.955 T (rectangular window), 0.711 T (Kaiser 2.5) | default scene | 219 |
| Migration at $f_{\eta c}$ | 4.56 m | default scene | 220 |
| Migration at the upper 3 dB Doppler edge | 14.94 m | default scene | 220 |
| Range cell | 1.249 m | default scene | 220 |
| Range peak columns over the 3 dB band | 601 to 613 before RCMC, 601 after (600.55 expected) | default scene | 220 |
| Focused centre target peak | row 3551, column 601 | default scene | 220 |
| IRW range / azimuth | 1.330 m (rho_r 1.328 m) / 0.552 m (rho_a 0.5 m) | rectangular windows | 220 |
| PSLR range / azimuth | -13.24 / -16.2 dB | rectangular windows | 220 |
| ISLR range / azimuth | -10.57 / -15.3 dB | rectangular windows | 220 |
| IRW range / azimuth | 1.562 m / 0.648 m | Kaiser 2.5 in both axes | 220 |
| PSLR range / azimuth | -20.9 / -24.9 dB | Kaiser 2.5 in both axes | 220 |
| Position error | +0.13 m azimuth, +0.02 m range | default scene | 220 |
| Peak without RCMC | divided by 3.8, IRW range 2.24 m | default scene | 220 |
| Target 1000 m farther in ground range, scene-centre reference | peak divided by 6, shifted about 10 m in azimuth | default scene | 220 |

## References
[CW] Cumming, I. G. and Wong, F. H. (2005), Digital Processing of Synthetic Aperture Radar Data, Artech House. Listed in `papers/TO_DOWNLOAD.md`.

[H] Course handout (SAR lecture notes), chapter 5 and 7. Listed in `papers/TO_DOWNLOAD.md`.
