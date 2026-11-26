# Circular and helical trajectories

Status: Approved 2026-11-25

## Question
The simulator today flies a straight track. This doc defines the platform position on a circular and on a helical track around the scene centre, the range history and beam angles of a point target (with a height) seen from that track with the beam steered at the scene centre, the time-domain back-projection of the range-compressed data onto a ground grid at a focus height, and the resolution, sidelobe, layover and sampling values that the point-target analysis and the UI compare against. Data: the simulated raw data matrix (rows pulses at `n/PRF`, columns range samples), and its range-compressed form (range time, slow time). The output is a complex ground image on axes x, y (m) at height `z_f`.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $\eta$ | slow time from the first pulse | s | `slow_time` |
| $\eta_n$ | time of pulse $n$, $n/\mathrm{PRF}$ | s | `pulse_times` |
| $\mathrm{PRF}$ | pulse repetition frequency | Hz | `prf` |
| $r_c$ | ground radius of the track around the scene centre | m | `radius` |
| $(x_c, y_c)$ | scene centre on the ground, $(0, G)$ | m | `scene_centre` |
| $V_r$ | horizontal platform speed | m/s | `velocity` |
| $\omega$ | angular rate, $V_r / r_c$ | rad/s | `angular_rate` |
| $\varphi(\eta)$ | track angle of the platform around the centre | rad | `track_angle` |
| $\varphi_0$ | start angle | rad | `start_angle` |
| $\Delta\varphi$ | arc span (may exceed $2\pi$ on a helix) | rad | `arc_span` |
| $H$ | altitude (circle), start altitude $H_0$ (helix) | m | `altitude` |
| $P$ | climb per turn (pitch) of the helix | m | `pitch` |
| $v_z$ | vertical speed of the helix | m/s | `climb_rate` |
| $h(\eta)$ | platform altitude at $\eta$ | m | `platform_altitude` |
| $\mathbf{p}(\eta)$ | platform position | m | `platform_track` |
| $\mathbf{T} = (x, y, z)$ | point target; $x = \Delta x$, $y = G + \Delta y$, height $z$ | m | `target_position` |
| $R(\eta)$ | range from the platform to the target | m | `range_history` |
| $\psi(\eta)$ | depression angle of the beam centre | rad | `depression_angle` |
| $R_c(\eta)$ | slant range to the scene centre | m | `centre_range` |
| $\hat{\mathbf{u}}, \hat{\mathbf{t}}, \hat{\mathbf{e}}$ | boresight, along-track and elevation unit vectors of the steered antenna | 1 | `antenna_frame` |
| $\theta_{az}, \theta_{el}$ | beam angles of the target in the antenna frame | rad | `steered_beam_angles` |
| $f_D$ | Doppler frequency | Hz | `doppler_frequency` |
| $\lambda$ | wavelength | m | `wavelength` |
| $c$ | speed of light | m/s | `SPEED_OF_LIGHT` |
| $B$ | chirp bandwidth $\lvert K\rvert T$ | Hz | `bandwidth` |
| $s_{rc}(n, \tau)$ | range-compressed sample of pulse $n$ at fast time $\tau$ | √W·s or 1·s | `samples` |
| $\mathbf{q} = (x_q, y_q, z_f)$ | ground pixel at focus height $z_f$ | m | `pixel` |
| $R_{nq}$ | range from pulse $n$ to pixel $\mathbf{q}$ | m | `ranges` |
| $w_n$ | azimuth window weight of pulse $n$ in the sub-aperture | 1 | `weights` |
| $\varphi_c, \Delta\varphi_s$ | sub-aperture centre angle and width | rad | `subaperture_centre`, `subaperture_width` |
| $I(\mathbf{q})$ | ground back-projection image | √W·s or 1·s | `image` |
| $\rho$ | horizontal distance from a target | m | `radius_from_target` |
| $\rho_0$ | first-null radius of the full-circle response | m | `null_radius` |
| $\rho_{gr}, \rho_{cr}$ | ground-range and cross-range resolution | m | `ground_range_resolution`, `cross_range_resolution` |
| $\delta$ | layover shift of a target at height $z$ on the plane $z_f$ | m | `layover_shift` |
| $\hat{\mathbf{g}}, \hat{\mathbf{c}}$ | ground-range and cross-range cut directions | 1 | `cut_directions` |
| $\theta_{3dB,az}, \theta_{3dB,el}$ | measured 3 dB beamwidths (antenna-pattern.md) | rad | `beamwidth_az`, `beamwidth_el` |
| $\rho_{fp}$ | radius of the placement disc around the centre | m | `footprint_radius` |
| $B_D$ | Doppler bandwidth of the placement disc | Hz | `doppler_bandwidth` |

## Equations

### Track

$$
\varphi(\eta) = \varphi_0 + \omega\,\eta, \qquad \omega = \frac{V_r}{r_c} \tag{1}
$$

**In words**: The platform moves anticlockwise around the scene centre at constant angular rate, the horizontal speed divided by the radius. For the circular drone preset ($V_r$ = 15 m/s, $r_c$ = 300 m), ω = 0.05 rad/s, so one turn takes 125.66 s.

Source: [Du], eq. (1), p. 2 ("angular velocity ω along an ideal anti-clockwise circle"); [Vu], eq. (4), p. 96436 ($d\phi = (v/\rho)\,dt$).

$$
\mathbf{p}(\eta) = \big(x_c + r_c\cos\varphi(\eta),\; y_c + r_c\sin\varphi(\eta),\; h(\eta)\big) \tag{2}
$$

**In words**: The platform position is a point on a circle of radius $r_c$ around the scene centre, at altitude $h(\eta)$. The scene centre is the straight track's $(0, G)$, so the targets keep their offsets from it.

Source: [Du], eq. (1), p. 2 (platform at $(L\cos\omega t, L\sin\omega t, H)$ around the origin), shifted to the scene centre here.

$$
h(\eta) = H \ \text{(circle)}, \qquad h(\eta) = H_0 + v_z\,\eta \ \text{(helix)} \tag{3}
$$

**In words**: A circle keeps one altitude; a helix climbs at a constant vertical speed, which adds an aperture in height. A 3-turn helix of pitch 20 m starting at 200 m ends at 260 m.

Source: [Goes], p. 1 ("a cylindrical spiral flight pattern with constant vertical speed"); **Derived here** for the formula: constant vertical speed integrated from $H_0$. Check: $h(2\pi/\omega) - H_0 = v_z\,2\pi/\omega = P$ by (4).

$$
v_z = \frac{P\,\omega}{2\pi} \tag{4}
$$

**In words**: The climb per turn (pitch) fixes the vertical speed: one turn lasts $2\pi/\omega$, so the height gained in it is $P$. For the helical drone preset (P = 20 m, ω = 0.05 rad/s), v_z = 0.15915 m/s.

**Derived here** from (1) and (3): a turn lasts $2\pi/\omega$ and climbs $v_z\,2\pi/\omega = P$. Check (Wolfram): $20 \cdot 0.05/(2\pi) = 0.159155$.

$$
T_{arc} = \frac{\Delta\varphi}{\omega}, \qquad \eta_n = \frac{n}{\mathrm{PRF}}, \quad n = 0, \dots, \lfloor T_{arc}\,\mathrm{PRF}\rfloor \tag{5}
$$

**In words**: The arc span sets the recording time, and the pulses are fired at the PRF over it. One full turn of the circular drone preset at 400 Hz is 125.66 s and 50 265 pulses.

**Derived here** from (1): $\varphi(T_{arc}) - \varphi_0 = \Delta\varphi$. Check (Wolfram): $400 \cdot 2\pi \cdot 300/15 = 50265.5$.

### Range history and pointing

$$
R(\eta) = \lVert \mathbf{p}(\eta) - \mathbf{T} \rVert \tag{6}
$$

**In words**: The range is the exact Euclidean distance from the platform to the target, evaluated once per pulse (stop-and-go). It replaces the straight track's hyperbola and includes the target's height $z$.

Source: [Du], eq. (1), p. 2 ($R(t) = \sqrt{(L\cos\omega t - x_0)^2 + (L\sin\omega t - y_0)^2 + (H - z_0)^2}$).

$$
\hat{\mathbf{u}}(\eta) = \frac{(x_c, y_c, 0) - \mathbf{p}(\eta)}{\lVert (x_c, y_c, 0) - \mathbf{p}(\eta) \rVert} \tag{7}
$$

**In words**: The beam is steered at the scene centre at every pulse, so the boresight is the unit vector from the platform to the centre. Every target near the centre is then lit over the whole arc.

Source: [Vu], p. 96436 (the antenna "always illuminates" the scene); [Feng], p. 3 ("the antenna always illuminating the same spot"). **Derived here** for the vector form.

$$
\psi(\eta) = \arctan\frac{h(\eta)}{r_c}, \qquad R_c(\eta) = \sqrt{r_c^2 + h(\eta)^2} \tag{8}
$$

**In words**: The depression angle of the beam and the slant range to the centre follow from the radius and the altitude. For the circular drone preset (r_c = 300 m, H = 200 m), ψ = 33.690° and R_c = 360.555 m.

**Derived here** from (2) and (7): the horizontal and vertical legs of the platform-to-centre vector are $r_c$ and $h$. Check (Wolfram): $\arctan(200/300) = 33.6901°$, $\sqrt{300^2+200^2} = 360.555$. [Vu] p. 96436 uses the same geometry with the incidence angle $\theta = 90° - \psi$ (radius $r\sin\theta$, altitude $r\cos\theta$).

$$
\hat{\mathbf{t}} = (-\sin\varphi, \cos\varphi, 0), \quad \hat{\mathbf{e}} = \hat{\mathbf{u}} \times \hat{\mathbf{t}}, \quad \theta_{az} = \operatorname{atan2}(\mathbf{d}\cdot\hat{\mathbf{t}}, \mathbf{d}\cdot\hat{\mathbf{u}}), \quad \theta_{el} = \operatorname{atan2}(\mathbf{d}\cdot\hat{\mathbf{e}}, \mathbf{d}\cdot\hat{\mathbf{u}}), \quad \mathbf{d} = \mathbf{T} - \mathbf{p} \tag{9}
$$

**In words**: The steered antenna's frame has the boresight, the horizontal direction of flight and their cross product; a target's azimuth and elevation beam angles are the angles of its direction in that frame. The one-way patterns of antenna-pattern.md are evaluated at these angles, so a target at the scene centre sits at (0, 0) and gets the full beam weight.

**Derived here**: $\hat{\mathbf{t}}$ is horizontal and perpendicular to the radius, so $\hat{\mathbf{t}}\cdot\hat{\mathbf{u}} = 0$ and the frame is orthonormal. Check: for $\mathbf{T} = (x_c, y_c, 0)$, $\mathbf{d} = \lVert\mathbf{d}\rVert\hat{\mathbf{u}}$, so both angles are 0.

$$
f_D(\eta) = -\frac{2}{\lambda}\frac{dR(\eta)}{d\eta} \tag{10}
$$

**In words**: The Doppler frequency of a target is set by how fast its range changes. At the scene centre the range is constant on a circle, so its Doppler is 0 Hz; a target off the centre swings between $\pm 2\omega\rho\cos\psi/\lambda$ over the turn.

Source: [Du], eq. (6), p. 3.

### Ground back-projection

$$
I(\mathbf{q}) = \frac{1}{\mathrm{PRF}} \sum_{n} w_n\, s_{rc}\!\left(n, \frac{2R_{nq}}{c}\right) \exp\!\left(+j\frac{4\pi R_{nq}}{\lambda}\right), \qquad R_{nq} = \lVert \mathbf{p}(\eta_n) - \mathbf{q} \rVert \tag{11}
$$

**In words**: Each ground pixel at the focus height sums every pulse of the sub-aperture, read at the exact two-way delay from the platform to that pixel and multiplied by the conjugate of the carrier phase, so a target at the pixel adds up in phase. The $1/\mathrm{PRF}$ makes the sum the slow-time integral of [Du] eq. (3), as the range path's $1/f_s$ does for fast time.

Source: [Du], eq. (3), p. 3 ($I = \int S(t,\tau)\exp(j4\pi R/\lambda)\,dt$ on a Cartesian grid at a reference height); [Feng], eq. (3), p. 4. The $1/\mathrm{PRF}$ is **derived here** (rectangle rule for $dt$).

$$
\varphi_c - \frac{\Delta\varphi_s}{2} \le \varphi(\eta_n) < \varphi_c + \frac{\Delta\varphi_s}{2} \tag{12}
$$

**In words**: The sub-aperture keeps the pulses whose track angle lies in a window of width $\Delta\varphi_s$ around $\varphi_c$; the window of the block weights them. A full circle uses $\Delta\varphi_s = 2\pi$; a narrow sub-aperture of a few degrees gives a coarse cross-range resolution but stays valid for targets that reflect only over a small angle.

**Derived here** (the selection rule); the use of sub-apertures for anisotropic targets is from [Feng], Introduction.

### Response, resolution and layover

$$
\lvert I(\rho)\rvert \propto \left\lvert J_0\!\left(\frac{4\pi\rho\cos\psi}{\lambda}\right)\right\rvert \tag{13}
$$

**In words**: Over a full circle at the carrier frequency, a point target's image is a Bessel $J_0$ cone in the horizontal distance $\rho$ from it, the same in every direction. Its first sidelobe is 0.4028 of the peak, so the PSLR of a full circle is about −7.90 dB, not the −13.26 dB of a straight track.

**Derived here**: to first order $R \approx R_c - \rho\cos\psi\cos(\varphi - \varphi_T)$, so the phase of (11) at a distance $\rho$ is $\exp(j\,4\pi\rho\cos\psi\cos(\cdot)/\lambda)$, and $\int_0^{2\pi} e^{ja\cos t}\,dt = 2\pi J_0(\lvert a\rvert)$. Check (Wolfram): the integral returns $2\pi\,\mathrm{BesselJ}[0, \lvert a\rvert]$; the first maximum of $\lvert J_0\rvert$ after 0 is 0.402759, $20\log_{10} 0.402759 = -7.899$ dB. Consistent with the wavenumber support of [Vu], eqs. (14)–(16), p. 96437.

$$
\rho_0 = \frac{2.4048\,\lambda}{4\pi\cos\psi} = 0.1914\,\frac{\lambda}{\cos\psi} \tag{14}
$$

**In words**: The first null of the full-circle response sits at a fraction of a wavelength. At X-band (λ = 0.031893 m) and ψ = 33.690°, ρ_0 = 7.335 mm.

**Derived here** from (13): the first zero of $J_0$ is 2.404826. Check (Wolfram): $2.404826 \cdot 0.0318928/(4\pi \cdot 0.832050) = 0.0073353$ m.

$$
\rho_{gr} = \frac{c}{2B\cos\psi} \tag{15}
$$

**In words**: Along the line from the target to the platform, the resolution is the slant-range resolution projected on the ground. For B = 100 MHz and ψ = 33.690°, ρ_gr = 1.8015 m; it is the resolution of a narrow sub-aperture in its ground-range direction.

**Derived here** from the slant-range resolution $c/(2B)$ of [Moreira], p. 10, projected on the ground by $1/\cos\psi$ (the radial wavenumber span of [Vu], eq. (14), is $4\pi B\cos\psi/c$). Check (Wolfram): $299792458/(2 \cdot 10^8 \cdot 0.832050) = 1.80153$.

$$
\rho_{cr} = \frac{\lambda}{4\cos\psi\,\sin\!\big(\min(\Delta\varphi_s, \pi)/2\big)} \tag{16}
$$

**In words**: Across that line, the resolution comes from the arc: the wider the sub-aperture, the finer, down to λ/(4 cos ψ) from a half circle on. At X-band and ψ = 33.690°, a 10° sub-aperture gives 0.10995 m and a full circle 9.583 mm; for small arcs it equals the straight-track value λR_c/(2 r_c Δφ_s).

**Derived here** with the definition $2\pi/\Delta k$ of [Vu], eq. (17), p. 96437: the cross-range wavenumbers of an arc span $2(4\pi/\lambda)\cos\psi\sin(\Delta\varphi_s/2)$; from $\Delta\varphi_s = \pi$ on they span the full $\pm 4\pi\cos\psi/\lambda$, which is [Vu], eq. (18), $c/(4\nu\sin\theta)$ with $\sin\theta = \cos\psi$. Check (Wolfram): 10° gives 0.109948 m against the small-arc form 0.109808 m; full circle 0.0095826 m.

$$
\delta = (z - z_f)\tan\psi \tag{17}
$$

**In words**: A target above the focus plane appears shifted on the ground toward the platform by its height times tan ψ. On a straight track this is a plain shift (layover); over a full circle the direction turns with the platform, so the target smears into a ring of radius δ. A target 5 m up seen at ψ = 33.690° gives a 3.333 m ring.

Source: [Feng], eq. (14), p. 7 ($x_{P'} = x_P - z_P\cos\varphi/\tan\theta$, with θ the incidence angle, $\sin\theta = R/\bar r$, p. 6; $1/\tan\theta = \tan\psi$). **Derived here** as a check: $dR/dz = -\sin\psi$ and $dR/d\delta = \cos\psi$ (Wolfram), so equal ranges need $\delta\cos\psi = z\sin\psi$.

$$
\hat{\mathbf{g}} = (\cos\varphi_c, \sin\varphi_c), \qquad \hat{\mathbf{c}} = (-\sin\varphi_c, \cos\varphi_c) \tag{18}
$$

**In words**: The point-target analysis cuts the ground chip along the horizontal direction from the target toward the platform at the sub-aperture centre (ground range, resolution (15)) and across it (cross-range, resolution (16)). On a full circle the response is round, so these are just two perpendicular cuts.

**Derived here** from (2): the horizontal direction from the centre to the platform at $\varphi_c$.

### Placement and sampling

$$
\rho_{fp} = 0.9\,\min\!\left(\frac{R_c\,\theta_{3dB,az}}{2},\; \frac{R_c\,\theta_{3dB,el}}{2\sin\psi}\right) \tag{19}
$$

**In words**: With the beam on the centre, the lit ground is the 3 dB ellipse of the beam, and it turns with the platform; a target inside its smaller half-axis is lit over the whole arc. The 0.9 keeps targets away from the 3 dB edge, as the straight track's near/far band does.

**Derived here** from the 3 dB beamwidths of antenna-pattern.md and the ground projection $1/\sin\psi$ of the elevation extent; the 0.9 margin is a choice (Choices 4).

$$
B_D = \frac{4\,\omega\,\rho_{fp}\cos\psi}{\lambda}, \qquad \mathrm{PRF} \ge B_D \tag{20}
$$

**In words**: Targets within the disc have Doppler frequencies within $\pm 2\omega\rho_{fp}\cos\psi/\lambda$, so the PRF must exceed that band to sample their azimuth signal without aliasing. [Du] gives the stricter $2\omega L^2/(\lambda\sqrt{L^2+H^2})$, about 783 Hz for the drone preset, which ignores the beam.

**Derived here** from (10) with the first-order range of (13): $\lvert f_D\rvert \le 2\omega\rho\cos\psi/\lambda$. Compared with [Du], eq. (15), p. 5. Check (Wolfram): Du's bound for ω = 0.05 rad/s, L = 300 m, H = 200 m, λ = 0.0318928 m is 782.67 Hz.

## Assumptions
- Stop-and-go: one platform position per pulse, frozen during the round trip ((6), (11)), as on the straight track (raw-echo.md). [Tsynkov 2009] finds the displacement during the round trip negligible for pulsed radar; FMCW is out of scope.
- Flat Earth, targets at their own height $z$ above the plane $z = 0$ ((6), (17)).
- The beam is steered at the scene centre with no electronic steering limit; the same pattern is used on transmit and receive ((7), (9)).
- The first-order range $R \approx R_c - \rho\cos\psi\cos(\varphi - \varphi_T)$ (far field, $\rho \ll R_c$) holds for (13), (16), (17) and (20); the code uses the exact (6) and (11). Monochromatic for (13) and (14): the bandwidth adds a $\mathrm{sinc}$ factor ([Vu], eq. (19)).
- Isotropic point targets: the amplitude does not depend on the look angle around the circle.
- The resolutions (15) and (16) use the $2\pi/\Delta k$ definition; the measured −3 dB IRW is smaller by a window-dependent factor ([Vu], eq. (19), 0.2211 c/(ν sin θ) for a full circle).

## Choices
1. Direction of flight: anticlockwise only, or a direction switch. Recommended: anticlockwise only, as [Du]; a clockwise circle is the same image mirrored. User: recommended option (2026-11-25).
2. Back-projection gain: $1/\mathrm{PRF}$ (slow-time integral) or the straight block's $\sqrt{K_a}/\mathrm{PRF}$. Recommended: $1/\mathrm{PRF}$, because $K_a$ has no meaning on a curved track; on a straight track the `zero_doppler` grid keeps its gain. User: recommended option (2026-11-25).
3. Default pixel spacing of the ground grid: a quarter of $\min(\rho_{gr}, \rho_{cr})$ from (15) and (16). Recommended: a quarter, so the IRW spans about four pixels before the point-target analysis interpolates. User: recommended option (2026-11-25).
4. Placement margin in (19): 0.9 of the 3 dB half-axis. Recommended: 0.9. User: recommended option (2026-11-25).
5. PRF check (20): an amber note when PRF < B_D, or a 422. Recommended: an amber note, because aliasing is a teaching case. User: recommended option (2026-11-25).

## Edge cases
- $r_c \le 0$, $V_r \le 0$, $\Delta\varphi \le 0$ or $h(\eta) \le 0$ anywhere on the track: rejected (422), since (1) and (8) are undefined.
- A target with $\lvert z\rvert \ge h - 10$ m at some pulse: rejected (422), so the platform never reaches it.
- A target outside $\rho_{fp}$: rejected (422) like a target outside the straight track's near/far band.
- A sub-aperture holding no pulse of the arc: the block ends in `error` with that message.
- $\psi \to 90°$ ($r_c \to 0$): $\tan\psi$ in (17) diverges; $r_c$ is bounded below by the bound on the radius (the plan sets it).

## References
[Du] Du, B., Qiu, X., Huang, L., Lei, S., Lei, B., Ding, C. (2019), Analysis of the Azimuth Ambiguity and Imaging Area Restriction for Circular SAR Based on the Back-Projection Algorithm, Sensors 19(22):4920. DOI: https://doi.org/10.3390/s19224920. PDF: `papers/Du_2019_azimuth-ambiguity-CSAR-backprojection.pdf`. Read: full text.

[Vu] Vu, V. T., Ivanenko, Y., Lindberg, V., Pettersson, M. I. (2025), Resolution Equation for SAR Systems Synthesizing Circular Aperture, IEEE Access 13:96434–96444. DOI: https://doi.org/10.1109/ACCESS.2025.3572523. PDF: `papers/Vu_2025_resolution-equation-circular-aperture.pdf`. Read: full text.

[Feng] Feng, D., An, D., Wang, J., Chen, L., Huang, X. (2024), A Focusing Method of Buildings for Airborne Circular SAR, Remote Sensing 16(2):253. DOI: https://doi.org/10.3390/rs16020253. PDF: `papers/Feng_2024_focusing-buildings-airborne-CSAR.pdf`. Read: full text.

[Goes] Góes, J. A., Castro, V., Sant'Anna Bins, L., Hernandez-Figueroa, H. E. (2021), Spiral SAR Imaging with Fast Factorized Back-Projection: A Phase Error Analysis, Sensors 21(15):5099. DOI: https://doi.org/10.3390/s21155099. PDF: `papers/Goes_2021_spiral-SAR-FFBP-phase-error.pdf`. Read: full text.

[Moreira] Moreira, A., Prats-Iraola, P., Younis, M., Krieger, G., Hajnsek, I., Papathanassiou, K. (2013), A tutorial on synthetic aperture radar, IEEE GRSM 1(1):6–43. DOI: https://doi.org/10.1109/MGRS.2013.2248301. PDF: `papers/Moreira_2013_tutorial-on-SAR.pdf`. Read: full text.

[Soumekh] Soumekh, M. (1996), Reconnaissance with slant plane circular SAR imaging, IEEE TIP 5(8). DOI: https://doi.org/10.1109/83.506760. Listed in `papers/TO_DOWNLOAD.md`. Read: abstract only (context, no equation).

[Tsynkov 2009] Tsynkov, S. V. (2009), On the Use of Start-Stop Approximation for Spaceborne SAR Imaging, SIAM J. Imaging Sci. DOI: https://doi.org/10.1137/08074026x. Listed in `papers/TO_DOWNLOAD.md`. Read: abstract only (context, no equation).

## Test-case candidates
| Quantity | Value | Conditions | Source |
|---|---|---|---|
| ω | 0.05 rad/s | V_r = 15 m/s, r_c = 300 m | (1) |
| one turn | 125.664 s, 50 265 pulses | PRF 400 Hz | (5) |
| v_z | 0.159155 m/s | P = 20 m | (4) |
| ψ, R_c | 33.6901°, 360.555 m | r_c = 300 m, H = 200 m | (8) |
| ρ_0 | 7.3353 mm | λ = 0.0318928 m, ψ above | (14) |
| ρ_gr | 1.80153 m | B = 100 MHz | (15) |
| ρ_cr | 0.109948 m (10°), 9.5826 mm (360°) | λ, ψ above | (16) |
| full-circle PSLR | −7.899 dB | (13) | (13) |
| ring radius | 3.3333 m | z = 5 m, z_f = 0 | (17) |
| Du PRF bound | 782.67 Hz | drone values | (20) |
| target at the centre | θ_az = θ_el = 0, f_D = 0 Hz on a circle | any pulse | (9), (10) |
| straight-track limit | (6) equals raw-echo.md eq. (3) for a straight track | z = 0 | (6) |
