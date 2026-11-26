# Antenna pattern

Status: Draft

## Question
What is computed: the one-way amplitude pattern $p(\theta)$ of each antenna plane (azimuth and elevation) and the two-way weight $w = p_{az}^2 p_{el}^2$ that scales every echo, for two antenna models: an ideal uniformly lit aperture (`sinc2`) and a separable planar phased array of $N$ elements with real amplitude weights (`array`). For the array it also computes the beam metrics measured on the pattern (half-power beamwidth, first minimum, equivalent length, sidelobe ratios, taper efficiency, grating-lobe angles) and the aperture directivity. The data are the carrier wavelength, the aperture dimensions or the element positions and weights, and angles in rad; the project shows the cuts and metrics in the Antenna workspace (`antenna_design`) and the two-way weight on an angle grid and on the ground (`antenna_pattern`), and the raw data echo uses the main lobe of the same pattern. The geometry that turns a ground point into the two angles is in `scene-geometry.md`.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $\lambda$ | carrier wavelength | m | `wavelength` |
| $\theta$ | angle from the beam centre (array normal) in one plane | rad | `angle` |
| $\theta_{bw}$ | one-way half-power beamwidth of the ideal aperture | rad | `beamwidth` |
| $D$ (in (1)) | antenna dimension in the beam plane | m | `antenna_dimension` |
| $\theta_s$ | first-null angle, edge of the simulated main lobe | rad | `support` |
| $p$ | one-way pattern amplitude, 1 at the beam centre | 1 | `pattern` |
| $p_{az}$, $p_{el}$ | one-way azimuth and elevation pattern | 1 | `azimuth_pattern`, `elevation_pattern` |
| $w$ | two-way weight on the echo amplitude | 1 | `two_way_pattern` |
| $N$ | number of elements of a plane | 1 | `num_elements` |
| $d$ | element spacing (and element width) | m | `spacing` |
| $m$ | element index, $0 \dots N-1$ | 1 | `m` |
| $x_m$ | position of element $m$, centred on the aperture | m | `positions` |
| $L$ | aperture length $N d$ of a plane | m | `length` |
| $a_m$ | amplitude weight of element $m$, maximum 1 | 1 | `weights` |
| $w(x; L)$ (window) | taper window of support $L$ | 1 | `evaluate_window` |
| $\mathrm{SLL}$ | sidelobe level below the peak (Taylor, Chebyshev) | dB | `sidelobe_level` |
| $W_k$, $T_{N-1}$, $x_0$ | Dolph-Chebyshev spectrum sample, Chebyshev polynomial, polynomial scale | 1 | `chebyshev_weights` |
| $u$ | direction sine $\sin\theta$ | 1 | `sine` |
| $AF$ | array factor, 1 at $u = 0$ | 1 | `array_factor` |
| $EF$ | element factor of a uniform element of width $d$ | 1 | `element_factor` |
| $p_{ml}$ | main-lobe pattern used in the echo | 1 | `array_beam_pattern` |
| $u_3$ | direction sine of the half-power point | 1 | `u_3` (local in `array_main_lobe`) |
| $u_0$ | direction sine of the first minimum | 1 | `u_0` (local in `array_main_lobe`) |
| $\theta_{3dB}$ | measured one-way half-power beamwidth | rad | `beamwidth` (of `PlaneBeam`) |
| $L_{eq}$ | equivalent uniform aperture length of the measured beam | m | `equivalent_length` |
| $\mathrm{PSLR}$ | peak sidelobe ratio | dB | `pslr` |
| $\mathrm{ISLR}$ | integrated sidelobe ratio | dB | `islr` |
| $\eta$, $\eta_{az}$, $\eta_{el}$ | taper (illumination) efficiency of a plane | 1 | `taper_efficiency`, `efficiency` |
| $D$ (in (18)) | aperture directivity | dBi | `directivity` |
| $W$ (in (18)) | aperture height | m | `height` |
| $\theta_k$ | angle of grating lobe $k$ | rad | `grating_lobes` |
| $k$ | grating-lobe order | 1 | `k` |
| $f_0$ | carrier frequency | Hz | `carrier_frequency` |

## Equations
$$
\theta_s = \frac{\theta_{bw}}{0.886} = \frac{\lambda}{D} \tag{1}
$$

**In words**: The first null of the sinc pattern of an ideal aperture: the angle where the argument $0.886\,\theta/\theta_{bw}$ of (2) reaches 1. It is the half width of the simulated main lobe. For the default 1 m aperture at 9.4 GHz it is 0.0318928 rad (1.827 deg) in azimuth, and for the 0.24 m height 0.1328867 rad (7.614 deg) in elevation.

Source: [H] eq. (5.26) (the old spec states the first null together with the pattern of (5.26)).

$$
p(\theta) = \begin{cases} \mathrm{sinc}\!\left(\dfrac{0.886\,\theta}{\theta_{bw}}\right), & \left|\dfrac{0.886\,\theta}{\theta_{bw}}\right| < 1 \\ 0, & \text{otherwise} \end{cases} \tag{2}
$$

**In words**: The one-way amplitude pattern of an ideal aperture inside its main lobe, with $\mathrm{sinc}(u) = \sin(\pi u)/(\pi u)$; from the first null $\theta_s$ outwards the simulated pattern is 0. The sidelobes of the untruncated sinc are drawn only in the Antenna workspace cuts (first sidelobe $-13.26$ dB). The elevation pattern uses the same law with the elevation beamwidth, by analogy.

Source: [H] eq. (5.26); the elevation pattern is by analogy with the elevation beamwidth (the handout has none), per the old spec.

$$
w(\theta_{az}, \theta_{el}) = p_{az}^{2}(\theta_{az})\,p_{el}^{2}(\theta_{el}) \tag{3}
$$

**In words**: The two-way weight on the echo amplitude: the same antenna transmits and receives, so each plane's one-way pattern enters squared and the two planes multiply (separable aperture). It is 1 at the beam centre and 0.5 at $\pm\theta_{bw}/2$ in a plane.

Source: [H] eq. (5.27), per plane.

$$
x_m = \left(m - \frac{N-1}{2}\right) d, \qquad m = 0, \dots, N-1 \tag{4}
$$

**In words**: The positions of the $N$ elements of a uniform linear array of spacing $d$, centred on the aperture. They are the sample points of the taper and of the array factor.

Source: to be found (old spec `docs/SPEC.md` line 147 states it without a source).

$$
L = N\,d \tag{5}
$$

**In words**: The physical aperture length of a plane. In array mode the antenna dimensions of a request must equal $N d$ of their plane. For the default array, $64 \times 15.625$ mm gives 1 m in azimuth and $15 \times 16$ mm gives 0.24 m in elevation.

Source: to be found (old spec `docs/SPEC.md` line 147 states it without a source).

$$
a_m = \frac{w_{\mathrm{win}}(x_m;\,L)}{\max_k w_{\mathrm{win}}(x_k;\,L)} \tag{6}
$$

**In words**: The weights of the window-family tapers (uniform, Taylor, Kaiser, Hamming, Hann): the window of that name, of support $L$, evaluated at the element positions and divided by its maximum so that the largest weight is 1. A uniform taper is the rectangular window, all ones. The Taylor taper takes $\bar{n}$ and the sidelobe level, the Kaiser taper takes $\beta$.

Source: to be found (old spec `docs/SPEC.md` line 147: "the window families evaluate `evaluate_window` at `x_m` with support `L`").

$$
W_k = T_{N-1}\!\left(x_0 \cos\frac{\pi k}{N}\right),\quad x_0 = \cosh\!\left(\frac{\cosh^{-1} 10^{\mathrm{SLL}/20}}{N-1}\right),\quad a_m = \frac{\mathrm{IDFT}\{W_k\}_m}{\max_m \mathrm{IDFT}\{W_k\}_m} \tag{7}
$$

**In words**: The Dolph-Chebyshev taper: the spectrum $W_k$ is a Chebyshev polynomial scaled so that all sidelobes sit at the level SLL below the peak, and the element weights are its inverse DFT normalised to a maximum of 1. With SLL = 30 dB all array sidelobes are about 30 dB down.

Source: to be found (the old spec names the Chebyshev taper with its sidelobe level but gives no equation; the primitive `chebyshev_weights` declares this one).

$$
AF(u) = \frac{\sum_{m} a_m\, e^{\,j 2\pi x_m u/\lambda}}{\sum_m a_m}, \qquad u = \sin\theta \tag{8}
$$

**In words**: The complex array factor of the weighted elements as a function of the direction sine: each element contributes its weight with the phase of its position, and the sum is divided by $\sum a_m$ so that $AF(0) = 1$. Because the weights are real and symmetric, $|AF|$ is symmetric and the beam stays centred (no electronic steering).

Source: to be found (old spec `docs/SPEC.md` line 147 states it without a source).

$$
EF(u) = \mathrm{sinc}\!\left(\frac{d\,u}{\lambda}\right) \tag{9}
$$

**In words**: The element factor of a uniform element of width $d$: each element radiates with a sinc pattern that tapers the array factor at large angles.

Source: to be found (old spec `docs/SPEC.md` line 147 states it without a source).

$$
p(\theta) = \left|AF(\sin\theta)\,EF(\sin\theta)\right| \tag{10}
$$

**In words**: The one-way pattern of the phased array: the magnitude of the array factor times the element factor. A uniform array equals the continuous aperture $\mathrm{sinc}(N d \sin\theta/\lambda)$ exactly. The same array is used on transmit and receive, so the two-way weight is $p^2$ per plane, as in (3).

Source: to be found (old spec `docs/SPEC.md` line 147 states it without a source).

$$
p(\arcsin u_3) = \frac{1}{\sqrt{2}}, \qquad \theta_{3dB} = 2\arcsin u_3 \tag{11}
$$

**In words**: The measured half-power beamwidth: the one-way amplitude falls to $1/\sqrt{2}$ (3 dB) at the direction sine $u_3$, and the full width is twice that angle. For the default array (64 elements, $d = 1/64$ m, $\lambda = 0.0318928$ m) a uniform taper measures 0.028255 rad (0.028257 rad for the ideal aperture); a Taylor taper (4, 30 dB) widens it to 0.035868 rad and a Chebyshev taper (30 dB) to 0.034214 rad.

Source: to be found (old spec `docs/SPEC.md` line 148 states it without a source).

$$
\theta_s = \arcsin u_0, \qquad u_0 = \min\{u > 0 : p'(\arcsin u) = 0\} \tag{12}
$$

**In words**: The first null of the array: the first local minimum of the one-way pattern for $u > 0$. It is the edge of the main lobe that the echo keeps. For the default array a Taylor taper (4, 30 dB) has $\theta_s = 0.048148$ rad.

Source: to be found (old spec `docs/SPEC.md` line 148 states it without a source).

$$
p_{ml}(\theta) = \begin{cases} p(\theta), & |\theta| < \theta_s \\ 0, & \text{otherwise} \end{cases} \tag{13}
$$

**In words**: The main-lobe pattern used in the echo: the array pattern (10) inside $|\theta| < \theta_s$ and 0 outside, so the sidelobes appear only in the cuts of the Antenna workspace, never in the simulated echo.

Source: to be found (old spec `docs/SPEC.md` line 148 states it without a source).

$$
L_{eq} = \frac{0.886\,\lambda}{\theta_{3dB}} \tag{14}
$$

**In words**: The length of the uniform aperture whose half-power beamwidth equals the measured $\theta_{3dB}$ (the inverse of (2) of `scene-geometry.md`); $L_{eq} = L$ for the ideal aperture. Every quantity that depended on the antenna length now follows the measured beam through $L_{eq}$: a taper widens the beam, lowers $L_{eq}$, raises the Doppler bandwidth and refines the azimuth resolution $L_{eq}/2$ (0.394 m for a Taylor taper of 30 dB).

Source: to be found (old spec `docs/SPEC.md` line 149 states it without a source).

$$
\mathrm{PSLR} = 20\log_{10}\max_{\theta > \theta_s} p(\theta) \tag{15}
$$

**In words**: The peak sidelobe ratio: the highest one-way sidelobe amplitude beyond the first null, in dB below the peak (the peak is 1). The ideal aperture has a $-13.26$ dB first sidelobe; a Taylor taper (4, 30 dB) measures $-30.30$ dB and a Chebyshev taper (30 dB) $-30.01$ dB.

Source: to be found (the old spec shows PSLR and its measured values but gives no equation; the primitive `pattern_sidelobe_ratios` declares it).

$$
\mathrm{ISLR} = 10\log_{10}\frac{\int_{\theta_s}^{\pi/2} p^2(\theta)\,d\theta}{\int_0^{\theta_s} p^2(\theta)\,d\theta} \tag{16}
$$

**In words**: The integrated sidelobe ratio: the energy of the one-way pattern beyond the first null over its energy inside the main lobe, in dB, integrated with the trapezoid rule on the one-sided cut. It is null when the pattern has no sidelobe energy.

Source: to be found (the old spec shows ISLR but gives no equation; the primitive `pattern_sidelobe_ratios` declares it).

$$
\eta = \frac{\left(\sum_m a_m\right)^2}{N \sum_m a_m^2} \tag{17}
$$

**In words**: The taper (illumination) efficiency of a plane: 1 for a uniform taper and lower for a taper that illuminates the centre more than the edges. The directivity (18) multiplies the efficiencies of the two planes.

Source: to be found (old spec `docs/SPEC.md` line 153 states it without a source).

$$
D = 10\log_{10}\frac{4\pi\,L\,W\,\eta_{az}\,\eta_{el}}{\lambda^{2}} \tag{18}
$$

**In words**: The directivity of the rectangular aperture $L \times W$ in dBi, from its area and the taper efficiencies of the two planes (1 for the ideal aperture). It is shown for information in the Antenna workspace.

Source: to be found (old spec `docs/SPEC.md` line 153 states it without a source).

$$
\theta_k = \arcsin\frac{k\,\lambda}{d}, \qquad k = \pm 1, \pm 2, \dots,\ \left|\frac{k\lambda}{d}\right| \le 1 \tag{19}
$$

**In words**: The angles of the grating lobes of an unsteered array in visible space: they exist when the spacing is at least one wavelength ($d \ge \lambda$) and are listed but not simulated, because the echo keeps only the main lobe. For $d < \lambda$ the list is empty.

Source: to be found (old spec `docs/SPEC.md` line 153 states it without a source).

$$
N = \mathrm{round}\!\left(\frac{2L}{\lambda}\right), \qquad d = \frac{L}{N} \tag{20}
$$

**In words**: The rule of the "Match ideal aperture" button: it resizes a plane of the array so that $N d$ equals the ideal aperture length $L$ with about half-wavelength spacing, with $N$ limited to 1 to 1024.

Source: to be found (a UI rule of the old spec `docs/SPEC.md` line 159, not from the handout).

## Assumptions
- The one-way pattern is a separable product of an azimuth and an elevation plane, so $w = p_{az}^2 p_{el}^2$ (3). The elevation plane of the ideal aperture follows the azimuth law by analogy because the handout has none.
- Same antenna on transmit and receive (two-way weight $p^2$ per plane), (3) and (10).
- The array weights are real, so $|AF|$ is symmetric and the beam stays centred on $(\theta_l, \theta_{r,c})$; there is no electronic steering. Applies to (8) and (10).
- Each element is a uniform element of width $d$ (element factor (9)); mutual coupling is not modelled.
- The echo keeps the main lobe only, up to the first minimum (13); sidelobes and grating lobes (19) are not simulated.
- At most 1024 elements per plane.
- $\theta_{3dB}$ and $\theta_s$ are measured on the pattern by a numerical search: the first local minimum is bracketed on a grid of 64 points per $\lambda/(N d)$ and refined with a bounded scalar minimisation, and the half-power point is refined with a root finder.

## Choices
1. Beam of the ideal aperture: the closed form $\theta_{bw} = 0.886\lambda/D$ or a measured pattern. Chosen in the old spec: closed form for `sinc2`, measured for `array`. User: decided (see `docs/DECISIONS.md`, row "Beam pattern").
2. Phased array model: separable planar array with no electronic steering, same array on transmit and receive, at most 1024 elements per plane, grating lobes listed not simulated. User: decided (see `docs/DECISIONS.md`, row "Antenna workspace").
3. Taper families: uniform, Taylor, Chebyshev, Kaiser, Hamming, Hann and custom weights. User: decided (see `docs/DECISIONS.md`, row "Antenna workspace").
4. Directivity: the aperture formula (18) with the taper efficiency, information only (it also feeds the link budget gain). User: decided (see `docs/DECISIONS.md`, row "Link budget and thermal noise").

## Edge cases
- A pattern with no minimum before 90 deg (the main lobe does not end in visible space) is rejected: "increase the aperture `num_elements * spacing`".
- A pattern that never falls 3 dB before its first minimum is rejected: "The pattern does not fall 3 dB below its peak before its first minimum".
- A custom taper needs $N$ weights $\ge 0$ with a positive sum; any other taper must not carry weights.
- When the first null is beyond the visible space there is no sidelobe, so PSLR and ISLR are null; they are also null when the pattern has no sidelobe energy.
- For $d < \lambda$ there is no grating lobe and the list (19) is empty; for $d = \lambda$ the lobes lie at $\pm 90$ deg.
- The array pattern is defined for $|\theta| \le \pi/2$ only.

## References
[H] Course handout (SAR lecture notes), chapter 5 and 7. Listed in `papers/TO_DOWNLOAD.md`.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| uniform array $\theta_{3dB}$ | 0.028255 rad | $\lambda = 0.0318928$ m, $N = 64$, $d = 1/64$ m | 151 |
| ideal aperture $\theta_{3dB}$ | 0.028257 rad | same, `sinc2` | 151 |
| Taylor (nbar 4, 30 dB) $\theta_{3dB}$ | 0.035868 rad (x1.269) | same | 151 |
| Taylor (nbar 4, 30 dB) $\theta_s$ | 0.048148 rad | same | 151 |
| Taylor (nbar 4, 30 dB) PSLR | -30.30 dB | same | 151 |
| Chebyshev 30 dB $\theta_{3dB}$ | 0.034214 rad | same | 151 |
| Chebyshev 30 dB PSLR | -30.01 dB | same | 151 |
| azimuth resolution $\rho_a = L_{eq}/2$ | 0.394 m | Taylor 30 dB taper | 150 |
| ideal aperture sidelobe | -13.26 dB | full sinc cut | 160 |
| $\theta_{s,az}$, $\theta_{s,el}$ (ideal) | 0.0318928 rad (1.827 deg), 0.1328867 rad (7.614 deg) | $f_0 = 9.4$ GHz, $L_a = 1$ m, $W_a = 0.24$ m | 143 |
| two-way weight at the beam centre and at $\pm\theta_{bw}/2$ | 1 and 0.5 | one plane, ideal aperture | 140 |
| elevation weight $p_{el}^2$ | 0.978449 | target at $\Delta y = 1000$ m, default scene | 143 |
