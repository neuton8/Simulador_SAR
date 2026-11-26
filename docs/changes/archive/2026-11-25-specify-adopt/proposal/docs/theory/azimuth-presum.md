# Azimuth presum

Status: Draft

## Question
A low-pass filter in slow time, centred on the Doppler centroid, followed by a decimation by an integer factor $k$, applied to the pulses of the raw data inside the Raw data block. It is computed from the raw pulses (rows) of each range sample, and gives a matrix with $k$ times fewer pulses at the rate $\mathrm{PRF}/k$ without ever storing the full-rate matrix. The project returns the presummed matrix as the output of the Raw data block, under the sample caps.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $k$ | presum factor, 1 to 16 | 1 | `factor` (`presum` in the block) |
| $D$ | filter half length in presummed pulses, 16 | 1 | `half_length` (`PRESUM_HALF_LENGTH`) |
| $\beta$ | Kaiser window shape, 8 | 1 | `kaiser_beta` (`PRESUM_KAISER_BETA`) |
| $m$ | tap index in full-rate pulses | 1 | index of `taps` |
| $w[m]$ | Kaiser window of $2Dk + 1$ taps | 1 | `np.kaiser` in `presum_filter` |
| $h[m]$ | filter tap | 1 | `taps` |
| $f_c$ | centre frequency, the Doppler centroid $f_{\eta_c}$ | Hz | `center_frequency` |
| $\mathrm{PRF}$ | pulse repetition frequency | Hz | `prf` |
| $n_0$ | first full-rate pulse (absolute) | 1 | `first_pulse` |
| $N_p$ | number of full-rate pulses | 1 | `num_pulses` |
| $q_0$ | first presummed pulse, at $k q_0/\mathrm{PRF}$ | 1 | first item of `presum_window` |
| $N_q$ | number of presummed pulses | 1 | second item of `presum_window` |
| $H$ | filter half length in taps, $Dk$ | 1 | `half` |
| $x_n$, $y_q$ | input line $n$ and output line $q$ | 1 | rows of `x` and of the result of `presum_lines` |
| $N$ | thermal noise power before the presum | W | `noise_power` |
| $B_D$ | Doppler bandwidth | Hz | none (stated in the step text) |
| $V_r$, $L_a$ | platform velocity and antenna length | m/s, m | `velocity`, `antenna_length` |

## Equations
$$
h[m] = \frac{w[m]\,\mathrm{sinc}(m/k)}{\sum_{|m'| \le Dk} w[m']\,\mathrm{sinc}(m'/k)}\,e^{j 2\pi f_c m/\mathrm{PRF}}, \quad |m| \le Dk \tag{1}
$$

**In words**: A sinc low-pass of cut-off $\mathrm{PRF}/(2k)$ is windowed by a Kaiser window of $2Dk + 1$ taps with $D = 16$ and $\beta = 8$, normalised to unit sum, and shifted to the Doppler centroid by the complex exponential. The unit sum gives unit gain at $f_c$. Read the response from this table, whose values are the old spec's pass-band specification:

| Value | Meaning |
|---|---|
| within $10^{-4}$ of 1 up to $0.8\,\mathrm{PRF}/(2k)$ from $f_c$ | pass band |
| -6 dB at $\mathrm{PRF}/(2k)$ from $f_c$ | edge of the band |
| below -80 dB from $1.3\,\mathrm{PRF}/(2k)$ | stop band |

Source: to be found (the old spec gives no formula, only the prose description of the filter).

$$
q_0 = \left\lceil \frac{n_0}{k} \right\rceil, \qquad N_q = \left\lfloor \frac{n_0 + N_p - 1}{k} \right\rfloor - q_0 + 1 \tag{2}
$$

**In words**: Presummed pulse $q$ is full-rate pulse $kq$, so only the pulses $kq$ that fall inside the full-rate grid exist. The first one is $q_0$, and the count may be 0 when $k$ is large. For the default scene at PRF 2400 Hz with $k = 4$ the first full-rate pulse is -3551 and the result has 4590 pulses.

Source: to be found.

$$
y_q = \sum_{m=-H}^{H} h[m]\, x_{kq + H - m}, \qquad H = Dk \tag{3}
$$

**In words**: Each output line is the sum of $2H + 1$ full-rate lines weighted by the taps, centred on line $kq$ of the chunk, and only complete filter positions are kept. Taking one output for every $k$ input lines is the decimation. The pulses are simulated in chunks, filtered, and the full-rate matrix is never stored.

Source: to be found.

$$
\mathrm{PRF}_{out} = \frac{\mathrm{PRF}}{k} \tag{4}
$$

**In words**: Keeping one pulse in $k$ divides the pulse repetition frequency by $k$. The filter of equation (1) limits the band to $\mathrm{PRF}/(2k)$ around the centroid so that this lower rate does not alias the Doppler spectrum. For PRF 2400 Hz and $k = 4$ the output rate is 600 Hz.

Source: to be found.

$$
N_{out} = N \sum_{m=-H}^{H} |h[m]|^{2} \tag{5}
$$

**In words**: The receiver noise is white and added at full rate before the presum, so the filter shrinks its power by the sum of the squared taps. The echo keeps unit gain at the centroid, so the image SNR is unchanged. At the defaults with $k = 2$ the noise power is $0.4845\,N$.

Source: to be found.

$$
B_D \approx 0.886\,\frac{2V_r}{L_a}, \qquad \frac{\mathrm{PRF}}{k} > B_D \tag{6}
$$

**In words**: The presummed rate must stay above the Doppler bandwidth of a target, about 0.886 times $2V_r/L_a$, or the presum aliases the azimuth spectrum. It is a condition the user respects when choosing $k$. In the default scene $B_D$ is 443 Hz.

Source: to be found.

## Assumptions
- The filter is centred on the Doppler centroid of the scene, so the echo has unit gain there (old spec). Applies to (1).
- The user keeps $\mathrm{PRF}/k$ above the Doppler bandwidth; the system does not check it (old spec text; code has no check). Applies to (6).
- The noise is added before the presum, at full rate (old spec). Applies to (5).

## Choices
1. Presum factor: automatic or chosen by the user. Old spec: never chosen automatically, default $k = 1$. User: not recorded.

## Edge cases
- (1): $k \ge 1$, $f_c$ finite (negative allowed), $\mathrm{PRF} > 0$, $D \ge 1$, $\beta$ finite and at least 0 (code `ValueError` otherwise).
- (2): $N_p \ge 1$ and $k \ge 1$; the count $N_q$ is 0 when no pulse $kq$ falls on the grid, and the block then rejects the factor.
- (3): the input needs at least $2Dk + 1$ lines; output rows near the ends of the grid use lines off the grid as zeros.
- (5): $k = 1$ applies no filter, so $N_{out} = N$.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| presum factor range | 1 to 16, default 1 | Raw data block parameter | 201 |
| filter taps | $2Dk + 1$, $D = 16$, $\beta = 8$ | any $k$ | 201 |
| cut-off | $\mathrm{PRF}/(2k)$ | any $k$ | 201 |
| pass band deviation | within 1e-4 of 1 | up to $0.8\,\mathrm{PRF}/(2k)$ from $f_c$ | 201 |
| edge gain | -6 dB | at $\mathrm{PRF}/(2k)$ | 201 |
| stop band | below -80 dB | from $1.3\,\mathrm{PRF}/(2k)$ | 201 |
| $B_D$ | about 443 Hz | default scene, 0.886 $\cdot 2V_r/L_a$ | 201 |
| noise power after presum | 0.4845 $N$ | defaults, $k = 2$ | 194 |
| matrix before presum | 18 358 x 1231 samples (over the cap) | one centre target at PRF 2400 Hz | 201 |
| matrix after presum | 4590 x 1231, first pulse -3551 | same, $k = 4$ | 201 |
| IRW_a and PSLR_a after focusing | 0.648 m and -24.9 dB, like the PRF 600 Hz scene | same, $k = 4$ | 201 |
| matrix before presum | 37 558 x 1231 samples | three targets 1 km apart at PRF 2400 Hz | 201 |

## References
None cited by the old spec for these equations.
