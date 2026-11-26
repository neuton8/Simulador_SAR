# Raw echo of point targets

Status: Draft

## Question
The unprocessed, demodulated baseband echo $s_0(\tau,\eta)$ of point targets over one flight: complex samples with pulses (slow time) as rows and range samples (fast time) as columns. It is computed from the platform, antenna, chirp and point targets of the scenario, on a pulse grid and a range-sample grid that fit the targets' illumination (or a manual flight), with optional thermal receiver noise. The project shows the matrix as the source node of the Processing canvas and lists each target's range history, main-lobe interval and aperture fraction in the node's details.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $H$ | platform altitude | m | `altitude` |
| $\Delta x$, $y$ | target along-track offset and ground range | m | `along_track`, `ground_range` |
| $z$ | target height above the ground plane, 0 by default | m | `height` |
| $V_r$ | platform velocity | m/s | `velocity` |
| $R_0$ | slant range at closest approach | m | `closest_range` |
| $\eta_{ca}$ | zero-Doppler time of the target | s | `zero_doppler_time` |
| $\eta'$ | absolute slow time, zero at $x = 0$ | s | `slow_time` |
| $\eta$ | slow time relative to the target, $\eta' - \eta_{ca}$ | s | `relative_slow_time` |
| $R(\eta)$ | slant range at each pulse | m | `range_equation` |
| $\tau$ | fast (range) time | s | `fast_time` |
| $c$ | speed of light | m/s | `SPEED_OF_LIGHT` |
| $f_0$ | carrier frequency | Hz | `carrier_frequency` |
| $T$ | pulse duration | s | `pulse_duration` |
| $K$ | chirp rate | Hz/s | `chirp_rate` |
| $f_s$ | complex range sampling rate | Hz | `sampling_rate` |
| $A_0$ | target amplitude (normalized radiometry) | 1 | `amplitude` |
| $P_r$ | received power (radar-equation radiometry) | W | `received_power` |
| $w$ | two-way beam weight at each pulse | 1 | `beam_weight` |
| $\theta_{r,c}$ | squint angle | rad | `squint` |
| $\theta_{s,az}$ | first-null angle of the azimuth pattern | rad | `support_angle` |
| $\eta'_a$, $\eta'_b$ | start and end of a target's azimuth main-lobe interval | s | `start`, `end` of `main_lobe_interval` |
| $\mathrm{PRF}$ | pulse repetition frequency | Hz | `prf` |
| $n_0$, $N_p$ | first pulse index and number of pulses | 1 | `first_pulse`, `num_pulses` |
| $x_a$, $x_b$ | along-track positions where a manual flight starts and stops | m | `flight.start`, `flight.stop` |
| $R_{min}$, $R_{max}$ | smallest and largest slant range of the echoes | m | `min_ranges`, `max_ranges` |
| $m_0$, $N_r$ | first range sample index and number of range samples | 1 | `first_sample`, `num_samples` |
| $\rho_i$ | aperture fraction of target $i$ | 1 | `aperture_fraction` |
| $w_n[m]$ | white complex noise of pulse $n$, unit power | 1 | `complex_gaussian_noise` |
| $x_{n,m}$, $y_{n,m}$ | independent standard normal draws | 1 | `standard_normal` of `pulse_generator(seed, n)` |
| $s$ | noise seed | 1 | `noise_seed` |
| $L$ | noise samples per pulse, `next_fast_len` of $N_r$ | 1 | `length` |
| $L_B$ | DFT bins kept by the receiver filter | 1 | `count_nonzero(keep)` |
| $H[k]$ | ideal receiver filter | 1 | `keep` mask of `ideal_receiver_filter` |
| $B$ | receiver bandwidth, $\lvert K\rvert T$ | Hz | `bandwidth` |
| $N$ | thermal noise power, $k T_{sys} B$ | W | `noise_power` |

## Equations
$$
R_0 = \sqrt{(H - z)^{2} + y^{2}} \tag{1}
$$

**In words**: The closest-approach range of a target is the hypotenuse of the platform's height above the target ($H - z$, with $z$ the target height, 0 on the ground) and the target's ground range. It is the range at the moment the platform is abeam of the target. In the default scene $R_0 = 29\,957.443$ m for the target at the scene centre.

Source: to be found.

$$
\eta_{ca} = \frac{\Delta x}{V_r} \tag{2}
$$

**In words**: A target at along-track offset $\Delta x$ is abeam of the platform at absolute time $\Delta x / V_r$, with $\eta' = 0$ at $x = 0$. This shifts each target's range history in time so that targets at different along-track positions are simulated on the same pulse grid. For the target at the scene centre $\eta_{ca} = 0$.

Source: to be found.

$$
R(\eta) = \sqrt{R_0^{2} + V_r^{2}\,\eta^{2}}, \qquad \eta = \eta' - \eta_{ca} \tag{3}
$$

**In words**: The slant range to the target at each pulse is a hyperbola in slow time, evaluated with the time measured from the target's own closest approach. It is the range history that sets both the echo delay and the carrier phase of equation (4). With stop-and-go the platform is frozen at the pulse position during each round trip, so this is the range used for both ways.

Source: handout, note under eq. (7.1) (per the old spec).

$$
s_0(\tau,\eta') = A\,w\,\mathrm{rect}\left(\frac{\tau - 2R(\eta)/c}{T}\right)
\exp\left\{-j\frac{4\pi f_0 R(\eta)}{c}\right\}
\exp\left\{j\pi K\left(\tau - \frac{2R(\eta)}{c}\right)^{2}\right\},
\qquad A = \begin{cases} A_0 & \text{normalized} \\ \sqrt{P_r(R(\eta))} & \text{radar equation} \end{cases} \tag{4}
$$

**In words**: Each range line is the transmitted chirp delayed by $2R/c$ (evaluated at the exact sample times, so fractional delays are exact), multiplied by the carrier phase $\exp(-j4\pi f_0 R/c)$, the amplitude and the two-way beam weight $w$; the scene is the sum over targets. The carrier phase changes from pulse to pulse as $R(\eta)$ changes, which creates the azimuth chirp that azimuth compression later focuses. In the radar-equation radiometry the amplitude is $\sqrt{P_r}$ of the link budget at each pulse, in sqrt(W), with $w$ kept outside the root.

Source: handout eq. (5.41), (7.1) (per the old spec).

$$
\eta'_{a,b} = \eta_{ca} - \frac{R_0}{V_r}\tan\left(\theta_{r,c} \pm \theta_{s,az}\right) \tag{5}
$$

**In words**: A target is inside the azimuth main lobe from $\eta'_a$ (the $+$ sign) to $\eta'_b$ (the $-$ sign), where its angle to the beam centre equals the first-null angle. The union of these intervals over all targets sets the pulse grid of the Auto flight. In the default scene with one target at the scene centre the interval is $(-5.917937,\ 1.730405)$ s.

Source: to be found.

$$
n_0 = \left\lfloor \eta'_a\,\mathrm{PRF} \right\rfloor, \qquad N_p = \left\lceil \eta'_b\,\mathrm{PRF} \right\rceil - n_0 + 1 \tag{6}
$$

**In words**: Pulses fire at $n/\mathrm{PRF}$; the grid runs from the first pulse at or before $\eta'_a$ to the last at or after $\eta'_b$. The absolute index $n$ keeps the same pulse on the same time whatever grid or chunk it is computed in. In the default scene this gives first pulse -3551 and 4591 pulses.

Source: to be found.

$$
n_0 = \left\lceil \frac{x_a\,\mathrm{PRF}}{V_r} \right\rceil, \qquad N_p = \left\lfloor \frac{x_b\,\mathrm{PRF}}{V_r} \right\rfloor - n_0 + 1 \tag{7}
$$

**In words**: A manual flight records the pulses fired while the platform is between $x_a$ and $x_b$, with the platform at $x = V_r n/\mathrm{PRF}$. Pulses outside the flight are not in the matrix, so a target whose main lobe is cut keeps only part of its synthetic aperture. For $x$ from -1000 m to 433 m on the default scene it gives 3440 pulses from -2400.

Source: to be found.

$$
m_0 = \left\lfloor \left(\frac{2R_{min}}{c} - \frac{T}{2}\right) f_s \right\rfloor, \qquad N_r = \left\lceil \left(\frac{2R_{max}}{c} + \frac{T}{2}\right) f_s \right\rceil - m_0 + 1 \tag{8}
$$

**In words**: Range samples sit at $m/f_s$ and cover from the start of the earliest echo to the end of the latest one, including the pulse length, so the gate fits the targets. $R_{min}$ and $R_{max}$ are taken over the pulses actually recorded. In the default scene this gives first sample 23 382 and 1231 samples.

Source: to be found.

$$
\rho_i = \frac{\text{lit pulses of target } i \text{ inside the flight}}{\text{lit pulses of its whole main lobe}} \tag{9}
$$

**In words**: The aperture fraction counts how much of a target's synthetic aperture the flight keeps: the pulses with a nonzero beam weight inside the flight over those of the whole main lobe. A fraction of 1 means the target is fully recorded; smaller values widen the azimuth impulse response. For a flight from -1000 m to 433 m on the default scene it is 74.9 %, and 50.0 % from -523 m to 433 m.

Source: to be found.

$$
w_n[m] = \frac{x_{n,m} + j\,y_{n,m}}{\sqrt{2}}, \qquad x_{n,m},\ y_{n,m} \sim \mathcal{N}(0, 1) \tag{10}
$$

**In words**: Each pulse $n$ draws $L$ independent complex samples from a generator seeded by the pair (seed $s$, pulse $n$), with the two parts standard normal and divided by $\sqrt{2}$. The result has unit mean power and is white along fast time. Seeding by the absolute pulse index gives a pulse the same noise in a live run, a background chunk, a sub-grid or a presum window.

Source: to be found.

$$
n_B = \sqrt{\frac{L}{L_B}}\;\mathcal{F}^{-1}\left\{H[k]\,\mathcal{F}\{w\}[k]\right\}, \qquad H[k] = \begin{cases} 1 & |f_k| \le B/2 \\ 0 & \text{otherwise} \end{cases} \tag{11}
$$

**In words**: The ideal receiver filter zeroes the DFT bins outside the chirp band $|f| \le B/2$ and rescales by $\sqrt{L/L_B}$, so that a unit-power white input stays at unit power. It acts on the noise only; the echo is not filtered. When $f_s \le B$ every bin is kept and the noise comes back unchanged.

Source: to be found.

$$
v_n[m] = \sqrt{N}\;n_B[m], \qquad N = k\,T_{sys}\,B \tag{12}
$$

**In words**: The band-limited noise is truncated to the range gate and scaled by $\sqrt{N}$, with $N$ the thermal noise power of docs/theory/link-budget.md eq. (6). Every sample then has power $N$ and one pulse has $\mathrm{SNR}_{in} = P_r/N$. In the default scene with $\sigma = 10$ m^2 the noise standard deviation is $8.94\times10^{-7}$ sqrt(W) against the echo's $1.53\times10^{-7}$ sqrt(W) at the beam centre.

Source: to be found.

## Assumptions
- Flat Earth, straight track, one squint for all targets (old spec). Applies to (1), (3), (5).
- Stop-and-go: the platform moves between pulses but is frozen during each round trip (old spec). Applies to (3) and (4).
- Target $i$ uses $\eta = \eta' - \eta_{ca}$ in $R(\eta)$ (old spec, handout note under (7.1)). Applies to (3).
- The noise is white and complex Gaussian with unit power before filtering, added in the radar-equation radiometry only (old spec). Applies to (10) to (12).
- Receiver noise is added at full rate, before any azimuth presum (old spec). Applies to (12).

## Choices
None recorded in the old spec.

## Edge cases
- (3): $R_0 > 0$ always; $\eta = 0$ gives $R = R_0$.
- (4): amplitude must be finite and greater than 0, $R > 0$, $T > 0$, $K \ne 0$ and $f_0 > 0$ (code `ValueError` otherwise).
- (5): $|\theta_{r,c}| + \theta_{s,az}$ must be below $\pi/2$ (code `ValueError`), so the tangent stays finite.
- (7): a flight shorter than the pulse spacing holds no pulse and is rejected; $x_b$ must be greater than $x_a$.
- (9): a target with no lit pulse inside the flight is rejected, so the denominator and the numerator are never 0.
- (10): the seed must lie in $[0, 2^{32}-1]$.
- (11): $L \ge 1$; $B$ and $f_s$ must be greater than 0.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| platform motion per round trip | about 5 cm | default scene | 186 |
| azimuth shift from stop-and-go | about 2.5 cm, 1/20 of the azimuth resolution, no defocus | default scene | 186 |
| $R_0$ | 29 957.443 m | defaults, one target at the scene centre, $A_0 = 1$ | 189 |
| $\eta_c$ | -2.09164 s | same | 189 |
| main-lobe interval | (-5.917937, 1.730405) s | same | 189 |
| first pulse | -3551 | same | 189 |
| number of pulses | 4591 | same | 189 |
| first sample | 23 382 | same | 189 |
| number of samples | 1231 | same | 189 |
| beam-centre row | 2296 | same | 189 |
| manual flight -1000..433 m: pulses, first pulse, gate, aperture | 3440, -2400, 1215, 74.9 % | same scene | 189 |
| manual flight -1000..433 m: IRW_a | 0.648 m, unchanged (the cut lies outside the 3 dB Doppler band) | same scene | 189 |
| manual flight -523..433 m: pulses, aperture | 2295, 50.0 % | same scene | 189 |
| manual flight -523..433 m: IRW_a, PSLR_a, peak | 1.154 m, -13.7 dB, half | same scene | 189 |
| $N$ | 7.988795e-13 W (-121.0 dBW) | defaults, $\sigma = 10$ m^2 | 197 |
| noise standard deviation | 8.94e-7 sqrt(W) | same | 197 |
| echo amplitude at the beam centre | 1.53e-7 sqrt(W) | same ($\mathrm{SNR}_{in}$ = -15.33 dB) | 197 |
| focused ERS target position shift with noise | about 0.3 m (3 % of its IRW) | ERS preset, receiver noise on | 198 |
| ERS ISLR_2D with noise | about +1 dB | same | 198 |

## References
[H] Course handout (SAR lecture notes), chapter 5 and 7. Listed in `papers/TO_DOWNLOAD.md`.
