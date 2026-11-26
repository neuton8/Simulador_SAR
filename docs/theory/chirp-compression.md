# Chirp and pulse compression

Status: Draft

## Question
What is computed: the transmitted linear-FM pulse (chirp) of one point target on a centred fast-time axis, its derived parameters (bandwidth, time-bandwidth product, oversampling ratio, sample counts, 3 dB resolution), its spectrum, and the compression of the echo by a matched filter of one pulse (the `replica` or the `analytic` design), with the quadratic phase error that a chirp-rate mismatch of the filter adds. The data are one complex 1D line of N samples at the sampling rate $f_s$, with time and frequency axes centred on index $\lfloor N/2 \rfloor$. The Signal workspace shows the chirp, its spectrum, the compressed pulse and the phase-error sweep; the point-target metrics read from the compressed pulse are in `point-target-analysis.md`.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $\mathrm{rect}(u)$ | rectangular function, 1 on $[-1/2, 1/2)$, else 0 | 1 | mask `(x >= -L/2) & (x < L/2)` in `primitives/signal/window.py` |
| $t_n$ | sample time of index $n$ | s | `time_axis` |
| $f_k$ | frequency of bin $k$ | Hz | `frequency_axis` |
| $N$ | number of samples of the line | 1 | `num_samples` |
| $f_s$ | sampling rate | Hz | `sampling_rate` |
| $\Delta t$ | sampling period $1/f_s$ | s | none (`1 / sampling_rate`) |
| $\Delta f$ | frequency step $f_s/N$ | Hz | none |
| $g$, $G$ | time signal and its spectrum | 1, s | `x`, `spectrum` |
| $s(t)$ | complex baseband chirp | 1 | `chirp` |
| $T$ | pulse duration | s | `pulse_duration` |
| $K$ | signed chirp rate | Hz/s | `chirp_rate` |
| $t_0$ | target delay | s | `delay`, `target_delay` |
| $\varphi(t)$ | chirp phase | rad | `chirp_phase` |
| $f_i(t)$ | instantaneous frequency | Hz | `instantaneous_frequency` |
| $B$ | bandwidth $\lvert K\rvert T$ | Hz | `bandwidth` |
| $\mathrm{TBP}$ | time-bandwidth product | 1 | `time_bandwidth_product` |
| $\alpha_{os}$ | oversampling ratio | 1 | `oversampling_ratio` |
| $N_p$ | samples of the pulse | 1 | `num_samples` of `chirp_num_samples` |
| $N_{\mathrm{FFT}}$ | FFT length of the point-target analysis | 1 | `fft_length` |
| $\rho$ | 3 dB resolution (rectangular window) | s | `resolution_3db` |
| $\gamma_w$ | window IRW broadening factor, 1 for the rectangular window | 1 | `broadening_factor` |
| $w$, $W$ | window weight in time (replica) and in frequency (analytic) | 1 | `window` |
| $H$ | matched filter | s | `matched_filter`, `filter_spectrum` |
| $S_r$ | received (echo) spectrum | s | `signal_spectrum` |
| $s_{out}$ | compressed pulse | 1 | `compressed` |
| $\Delta K$ | chirp-rate error of the filter | Hz/s | `chirp_rate_error` |
| $\mathrm{QPE}$ | quadratic phase error at the band edge | rad | `qpe` |
| $H_e$ | matched filter with the phase error | s | `quadratic_phase_error_filter` |

## Equations
$$
\mathrm{rect}(u) = \begin{cases} 1, & -\tfrac12 \le u < \tfrac12 \\ 0, & \text{otherwise} \end{cases} \tag{1}
$$

**In words**: The unit window that gates the chirp and every smoothing window: it is 1 inside half a length on each side of zero and 0 outside, with the left edge included and the right edge excluded. The half-open rule makes the mask `(x >= -L/2) & (x < L/2)` pick exactly the same samples on every axis, so a window and the chirp it multiplies have the same support.

Source: to be found (old spec `docs/SPEC.md` line 251 states it without a source).

$$
t_n = \frac{n - \lfloor N/2 \rfloor}{f_s} \tag{2}
$$

**In words**: Fast time in seconds of sample $n$, with zero at index $\lfloor N/2 \rfloor$ so that a centred chirp or a centred peak sits in the middle of the line. A shift of the whole line by $t_0$ appears as a shift of the axis, not as a change of the stored index.

Source: to be found (old spec `docs/SPEC.md` line 252 gives `t_n = (n - N//2)/f_s` without a source).

$$
f_k = \left(k - \lfloor N/2 \rfloor\right)\frac{f_s}{N} \tag{3}
$$

**In words**: Frequency in hertz of bin $k$, zero at index $\lfloor N/2 \rfloor$. Spectra are stored in fftshift order, so the lowest frequency comes first and the bins run from $-f_s/2$ up to just below $f_s/2$.

Source: to be found (old spec `docs/SPEC.md` line 252 gives `f_k = (k - N//2) f_s/N` without a source).

$$
G(f_k) = \Delta t \sum_{n} g(t_n)\, e^{-j 2\pi f_k t_n}, \qquad G = \frac{1}{f_s}\,\mathrm{fftshift}\!\left(\mathrm{fft}\!\left(\mathrm{ifftshift}(g)\right)\right) \tag{4}
$$

**In words**: The Fourier transform of a sampled line, scaled by $\Delta t = 1/f_s$ so that it approximates the continuous transform instead of the bare DFT sum. With this scaling a compression with the replica filter equals the continuous convolution, and its peak equals $T$ for a rectangular window.

Source: to be found (old spec `docs/SPEC.md` line 253 gives the scaling without a source).

$$
g(t_n) = \Delta f \sum_{k} G(f_k)\, e^{j 2\pi f_k t_n}, \qquad \Delta f = \frac{f_s}{N} \tag{5}
$$

**In words**: The inverse of (4): the inverse multiplies by $f_s$ where the forward transform divides by it. A transform followed by its inverse returns the original line.

Source: to be found (old spec `docs/SPEC.md` line 253: "the inverse multiplies by `f_s`").

$$
s(t) = \mathrm{rect}\!\left(\frac{t - t_0}{T}\right)\exp\left\{j\pi K (t - t_0)^{2}\right\} \tag{6}
$$

**In words**: A unit-amplitude pulse of duration $T$ whose phase grows with the square of time, so its frequency sweeps linearly at the rate $K$. A positive $K$ sweeps up and a negative $K$ sweeps down. The delay $t_0$ moves the pulse in time and is the delay of the simulated point-target echo.

Source: to be found (the old spec names the chirp without writing the formula; the form is the declaration of the `chirp` primitive in the code).

$$
\varphi(t) = \pi K t^{2} \tag{7}
$$

**In words**: The phase of the chirp of (6) at zero delay, in radians. It is the quantity the Signal workspace plots as phase.

Source: to be found (the old spec names the phase without writing the formula; the form is the declaration of the `chirp_phase` primitive in the code).

$$
f_i(t) = \frac{1}{2\pi}\frac{d\varphi}{dt} = K t \tag{8}
$$

**In words**: The derivative of the phase of (7) over $2\pi$: the frequency grows linearly in time with slope $K$. It is the straight line the Signal workspace plots as instantaneous frequency.

Source: to be found (the old spec names the quantity without writing the formula; the form is the declaration of the `instantaneous_frequency` primitive in the code).

$$
G(f) \approx \frac{1}{\sqrt{|K|}}\,\mathrm{rect}\!\left(\frac{f}{|K|T}\right)\exp\left\{-j\pi\frac{f^{2}}{K} + j\frac{\pi}{4}\operatorname{sgn}(K)\right\} \tag{9}
$$

**In words**: The spectrum of the chirp from the principle of stationary phase: a flat magnitude $1/\sqrt{|K|}$ over the band $|K|T$ and a quadratic phase. The Signal workspace plots it against the DFT of (4), and the two agree when the time-bandwidth product exceeds 100. The constant phase $\pi/4\,\mathrm{sgn}(K)$ is what the analytic filter (17) leaves out.

Source: to be found (the old spec cites the principle of stationary phase without a source; the form is the declaration of the `posp_spectrum` primitive in the code).

$$
B = |K|\,T \tag{10}
$$

**In words**: The bandwidth swept by the chirp, in hertz: the absolute rate times the duration. Only $|K|$ enters, so an up-chirp and a down-chirp of equal $|K|$ and $T$ have the same bandwidth.

Source: to be found (old spec `docs/SPEC.md` line 102 gives it without a source).

$$
\mathrm{TBP} = |K|\,T^{2} \tag{11}
$$

**In words**: The pulse duration times the bandwidth, the compression ratio of the chirp. The stationary-phase spectrum of (9) is accurate for a value above 100.

Source: to be found (old spec `docs/SPEC.md` line 102 gives it without a source).

$$
\alpha_{os} = \frac{f_s}{|K|\,T} \tag{12}
$$

**In words**: The sampling rate over the bandwidth. A value between 1.1 and 1.4 is typical and a value below 1 aliases, because the band is then wider than the sampled spectrum.

Source: to be found (old spec `docs/SPEC.md` line 102 gives it without a source).

$$
N_p = \operatorname{round}(T f_s) \tag{13}
$$

**In words**: The number of samples of the pulse, the pulse duration times the sampling rate rounded to an integer.

Source: to be found (old spec `docs/SPEC.md` line 102 names "pulse samples $N_p$" without the formula; the form is the declaration of the `chirp_num_samples` primitive in the code).

$$
N_{\mathrm{FFT}} = 2^{\lceil \log_2(2 N_p) \rceil} \tag{14}
$$

**In words**: The FFT length of the point-target analysis: the smallest power of two that holds at least twice the pulse samples. The echo and its compressed output then fit without circular wrap-around.

Source: to be found (old spec `docs/SPEC.md` line 102 names "FFT length $N_{FFT}$" without the formula; the form is the declaration of the `fft_length` primitive in the code).

$$
\rho = \frac{0.886}{|K|\,T} \tag{15}
$$

**In words**: The 3 dB width of the compressed peak for the rectangular window, in seconds. A window that tapers the band widens it by the factor $\gamma_w$ (the code's `resolution_3db` takes $\gamma_w$ as an argument, 1 by default).

Source: to be found (old spec `docs/SPEC.md` line 102: "rectangular 3 dB resolution `0.886/(|K|T)`").

$$
H(f) = \left\{\mathcal{F}\left[w(t, T)\, s(t)\right]\right\}^{*} \tag{16}
$$

**In words**: The `replica` matched filter: the complex conjugate of the spectrum of the windowed chirp, built from a replica centred at zero delay. The target registers at its delay and the compressed peak phase is 0. The window $w$ spans the pulse duration $T$ in time.

Source: to be found (old spec `docs/SPEC.md` line 254; the docstring of `replica_matched_filter` calls it "lecture Option 2").

$$
H(f) = W(f, |K|T)\exp\left\{j\pi\frac{f^{2}}{K}\right\} \tag{17}
$$

**In words**: The `analytic` matched filter built directly in frequency: a window $W$ over the bandwidth $|K|T$ times the conjugate quadratic phase of the chirp. The constant $\pi/4\,\mathrm{sgn}(K)$ of (9) is not in $H$, so the compressed peak phase is $+\pi/4\,\mathrm{sgn}(K)$.

Source: to be found (old spec `docs/SPEC.md` line 255; the docstring of `analytic_matched_filter` calls it "lecture Option 3").

$$
s_{out}(t) = \mathcal{F}^{-1}\left\{S_r(f)\,H(f)\right\} \tag{18}
$$

**In words**: Pulse compression: multiply the echo spectrum by the matched filter and transform back, which collapses the long chirp into a narrow peak at the target delay. The transforms are those of (4) and (5), so with the `replica` filter and a rectangular window the peak magnitude is $T$.

Source: to be found (the old spec uses it in lines 253 to 255 without writing the formula; the form is the declaration of the `pulse_compression` primitive in the code).

$$
\mathrm{QPE} = \pi\,\Delta K\left(\frac{T}{2}\right)^{2} \tag{19}
$$

**In words**: The quadratic phase error at the band edge caused by a matched filter designed with chirp rate $K + \Delta K$ instead of $K$, in radians and signed like $\Delta K$. In the workspace $\Delta K = (\Delta K/K)\,K$ is set as a percentage of $K$. The sweep of the point-target metrics against $|\mathrm{QPE}|$ follows Cumming and Wong, Fig. 3.14 [CW].

Source: to be found. The sweep of the metrics over $|\mathrm{QPE}|$ follows [CW], Fig. 3.14, per the old spec (`docs/SPEC.md` line 104); its page and equation number are not given.

$$
H_e(f) = H(f)\exp\left\{-j\,\mathrm{QPE}\left(\frac{2f}{B}\right)^{2}\right\} \tag{20}
$$

**In words**: The matched filter with a pure quadratic phase error across the band: the phase is 0 at $f = 0$ and equals $-\mathrm{QPE}$ at $|f| = B/2$, and the magnitude of $H$ is unchanged. It is a first-order model of a filter with chirp rate $K + \Delta K$.

Source: to be found (old spec `docs/SPEC.md` line 264 states the model without a source).

## Assumptions
- Equation (4) and (5) use continuous scaling on a uniform, centred axis (old spec line 253).
- Equation (9) is the stationary-phase approximation: accurate for TBP above 100 and approximate at 100 or below (old spec line 106).
- Equation (20) is a first-order model of a filter with chirp rate $K + \Delta K$ (old spec line 264).
- The window is a reception setting: the transmitted pulse and the echo are never weighted (the chirp of (6) carries only the rect of (1)); the window is inside $H$ (old spec line 100).

## Choices
1. Matched-filter design: `replica` (16) or `analytic` (17). Recommended: offer both, default `replica`, as the old spec has them. User: to confirm at review.

## Edge cases
- A negative $K$ is a down-chirp; only $|K|$ enters (10), (11), (12), (15).
- With $\alpha_{os} < 1$ the band is wider than the sampled spectrum and the compressed peak degrades (aliasing).
- The `analytic` filter has a compressed peak phase of $+\pi/4\,\mathrm{sgn}(K)$, the `replica` filter 0.
- $K = 0$, $T \le 0$ or $f_s \le 0$ are rejected by the primitives with a `ValueError`.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| Compressed peak magnitude | $T$ | `replica` filter, rectangular window | 253 |
| Compressed peak phase | 0 rad | `replica` filter | 254 |
| Compressed peak phase | $+\pi/4\,\mathrm{sgn}(K)$ rad | `analytic` filter | 255 |
| Rectangular 3 dB resolution | $0.886/(\lvert K\rvert T)$ | rectangular window | 102 |
| Typical oversampling ratio | 1.1 to 1.4 | | 106 |
| Stationary-phase spectrum accurate | TBP above 100 | | 106 |
| $B$, TBP, $\alpha_{os}$ | 100 MHz, 1000, 1.2 | $T = 10$ µs, $K = 10$ MHz/µs, $f_s = 120$ MHz (code: `web/src/lib/help/signalHelp.ts`, `web/src/lib/scenario/signalParams.ts`) | none |
| QPE | $0.5\pi$ rad | default chirp, $\Delta K/K = 0.2$ % (code: `web/src/lib/scenario/signalParams.ts`) | none |

## References
[CW] Cumming, I. G. and Wong, F. H. (2005), Digital Processing of Synthetic Aperture Radar Data, Artech House. Listed in `papers/TO_DOWNLOAD.md`.
