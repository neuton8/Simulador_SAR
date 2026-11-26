# Scene geometry

Status: Draft

## Question
What is computed: the flat-Earth, straight-track acquisition geometry of a side-looking SAR from the platform (altitude, velocity, PRF, look angle, squint), the antenna beamwidths and the carrier. From these the Scene workspace derives the closest-approach and beam-centre ranges, the ground range of the scene centre, the 3 dB footprint on the ground and its near and far edges, the receive window, the range sampling of the swath, the range resolution on the slant range and on the ground, the azimuth quantities (Doppler centroid, bandwidth, exposure time, FM rate, synthetic aperture, resolution) and the azimuth and elevation angle of any ground point seen from the platform. The data are scalars in SI units (angles in rad) and the 64-point footprint contour; the project shows them in the Scene workspace (3D view, derived cards) and returns them from `POST /stages/scene_geometry`; the beam angles also feed the beam pattern on the ground and the raw data echo weights.

## Notation
| Symbol | Meaning | Unit | Name in the code |
|---|---|---|---|
| $c$ | speed of light | m/s | `SPEED_OF_LIGHT` |
| $f_0$ | carrier frequency | Hz | `carrier_frequency` |
| $\lambda$ | wavelength | m | `wavelength` |
| $L_a$ | azimuth antenna length (for a phased array, the equivalent length $L_{eq}$) | m | `antenna_length` |
| $W_a$ | elevation antenna dimension | m | `antenna_height` |
| $z$ | height of the point above the ground plane, 0 by default | m | `height` |
| $\theta_{bw}$ | azimuth half-power beamwidth | rad | `azimuth_beamwidth` |
| $\theta_{el}$ | elevation half-power beamwidth | rad | `elevation_beamwidth` |
| $H$ | platform altitude | m | `altitude` |
| $V_r$ | platform velocity ($V_s = V_g = V_r$) | m/s | `velocity` |
| $\mathrm{PRF}$ | pulse repetition frequency | Hz | `prf` |
| $\theta_l$ | look (off-nadir) angle of the beam centre | rad | `look_angle` |
| $\theta_{r,c}$ | squint angle at the beam centre, positive forward | rad | `squint` |
| $\theta_{near}$, $\theta_{far}$ | off-nadir angle of the near and far beam edge | rad | `near_angle`, `far_angle` |
| $R_0$ | slant range at closest approach | m | `closest_range` |
| $G$ | ground range of the scene centre | m | `ground_range` |
| $R(\eta_c)$ | slant range at the beam-centre crossing | m | `beam_center_range` |
| $\eta$ | slow time relative to closest approach | s | `slow_time` (`eta`) |
| $\eta'$ | absolute slow time | s | `slow_time` |
| $\eta_c$ | beam-centre crossing time | s | `beam_center_time` |
| $\varphi$ | parameter along the 3 dB contour | rad | `phi` (local in `footprint_boundary`) |
| $\theta_{sq}$ | squint angle along the contour | rad | `theta_sq` (local in `footprint_boundary`) |
| $x_{P_1}$ | along-track position of the platform at the beam-centre crossing | m | `platform_x` |
| $x$, $y$ | along-track and ground-range coordinate of a ground point | m | `x`, `y` |
| $W$ | swath width | m | `slant_swath`, `ground_swath` |
| $R_{near}$, $R_{far}$ | slant range of the near and far edge (also ground range for the ground swath) | m | `near_range`, `far_range` |
| $T$ | pulse duration | s | `pulse_duration` |
| $T_{win}$ | longest receive window | s | `receive_window` |
| $\Delta R_{max}$ | slant-range extent of the receive window | m | `window_slant_extent` |
| $T_{echo}$ | duration of the echo of the swath | s | `echo_duration` |
| $f_s$ | complex range sampling rate | Hz | `sampling_rate` |
| $N_{max}$ | range samples the receive window holds | 1 | `max_samples` |
| $N_{swath}$ | range samples the echo of the swath needs | 1 | `swath_samples` |
| $n$ | pulses in flight | 1 | `pulses_in_flight` |
| $K$ | signed chirp rate | Hz/s | `chirp_rate` |
| $\gamma_w$ | range IRW broadening factor of the compression window | 1 | `broadening_factor` |
| $\rho_r$ | slant-range resolution | m | `slant_resolution` |
| $\rho_g$ | ground-range resolution | m | `ground_resolution_near`, `ground_resolution_center`, `ground_resolution_far` |
| $\theta_i$ | incidence angle ($= \theta_l$ on a flat Earth) | rad | `incidence_angle` |
| $f_{\eta_c}$ | Doppler centroid | Hz | `doppler_centroid` |
| $\Delta f_{dop}$ | Doppler bandwidth | Hz | `doppler_bandwidth` |
| $\alpha_{os,a}$ | azimuth oversampling ratio | 1 | `azimuth_oversampling` |
| $T_a$ | target exposure time | s | `exposure_time` |
| $K_a$ | azimuth FM rate | Hz/s | `azimuth_fm_rate` |
| $L_s$ | synthetic aperture length | m | `synthetic_aperture` |
| $\gamma_{w,a}$ | azimuth IRW broadening factor | 1 | `broadening_factor` (default 1 in `azimuth_resolution`) |
| $\rho_a$ | azimuth resolution | m | `azimuth_resolution` |
| $\rho'_a$ | real-aperture azimuth resolution | m | `real_aperture_resolution` |
| $N_a$ | azimuth samples (pulses) in the exposure time | 1 | `azimuth_samples` |
| $\theta_{az}$, $\theta_{el}$ (angle form) | azimuth and elevation angle of a ground point from the beam centre | rad | `theta_az`, `theta_el` |

## Equations
$$
\lambda = \frac{c}{f_0} \tag{1}
$$

**In words**: Converts the carrier frequency into the wavelength that scales every beam angle and the Doppler quantities. A 9.4 GHz carrier gives $\lambda = 3.18928$ cm.

Source: to be found (old spec `docs/SPEC.md` line 120 states it without a source).

$$
\theta_{bw} = \frac{0.886\,\lambda}{L_a} \tag{2}
$$

**In words**: The half-power beamwidth of a uniformly lit aperture of length $L_a$ in the azimuth plane: a longer antenna gives a narrower beam. For $L_a = 1$ m at $\lambda = 3.18928$ cm the first null $\theta_s = \theta_{bw}/0.886$ is 0.0318928 rad (1.827 deg). For a phased array, $\theta_{bw}$ is the measured $\theta_{3dB}$ instead (see `antenna-pattern.md`).

Source: [H] eq. (5.26).

$$
\theta_{el} = \frac{0.886\,\lambda}{W_a} \tag{3}
$$

**In words**: The same beamwidth law in the elevation plane, with the antenna height $W_a$. It sets the swath: a taller antenna narrows the elevation beam. For $W_a = 0.24$ m the first null is 0.1328867 rad (7.614 deg).

Source: to be found (by analogy with handout eq. (5.26), per the old spec; the handout has no elevation formula).

$$
\theta_{near} = \theta_l - \frac{\theta_{el}}{2}, \qquad \theta_{far} = \theta_l + \frac{\theta_{el}}{2} \tag{4}
$$

**In words**: The off-nadir angles of the near and far half-power edges of the elevation beam, symmetric about the look angle. They bound the illuminated swath. For the default scene ($\theta_l = 70.5$ deg, $W_a = 0.24$ m) they are 67.127 deg and 73.873 deg.

Source: to be found (old spec `docs/SPEC.md` line 120 states it without a source).

$$
R_0 = \frac{H}{\cos\theta_l} \tag{5}
$$

**In words**: The slant range at closest approach of a target seen at look angle $\theta_l$ from altitude $H$ (flat Earth). For $H = 10$ km and $\theta_l = 70.5$ deg it is 29 957.4 m. Applied at $\theta_{near}$ and $\theta_{far}$ it gives the closest range of each edge.

Source: to be found (old spec `docs/SPEC.md` line 121 states it without a source).

$$
G = H\tan\theta_l \tag{6}
$$

**In words**: The ground range of the point at look angle $\theta_l$, which is the scene centre. For the default scene it is 28 239.1 m. Applied at $\theta_{near}$ and $\theta_{far}$ it gives the near and far ground range of the footprint, which bound the target band.

Source: to be found (old spec `docs/SPEC.md` line 121 states it without a source).

$$
R(\eta_c) = \frac{R_0}{\cos\theta_{r,c}} \tag{7}
$$

**In words**: The slant range at the instant the beam centre crosses the target, longer than $R_0$ by $1/\cos\theta_{r,c}$ when the beam is squinted. With zero squint it equals $R_0$.

Source: [H] eq. (5.15).

$$
\eta_c = -\frac{R_0\tan\theta_{r,c}}{V_r} \tag{8}
$$

**In words**: The time of the beam-centre crossing relative to closest approach. A forward squint ($\theta_{r,c} > 0$) makes it negative: the beam centre hits the target before the platform reaches closest approach. For the default scene it is $-2.0916$ s.

Source: [H] eq. (5.29).

$$
R(\eta) = \sqrt{R_0^{2} + V_r^{2}\,\eta^{2}} \tag{9}
$$

**In words**: The slant range of the straight-track (rectilinear, $V_s = V_g = V_r$) model as a function of slow time $\eta$: a hyperbola with its minimum $R_0$ at $\eta = 0$. The curved-Earth equations of the handout are not used.

Source: [H] eq. (5.8).

$$
\begin{aligned}
\theta(\varphi) &= \theta_l + \frac{\theta_{el}}{2}\sin\varphi, \qquad \theta_{sq}(\varphi) = \theta_{r,c} + \frac{\theta_{bw}}{2}\cos\varphi, \\
x &= x_{P_1} + \frac{H}{\cos\theta}\tan\theta_{sq}, \qquad y = H\tan\theta
\end{aligned} \tag{10}
$$

**In words**: Traces the 3 dB footprint on the ground: an ellipse in (elevation angle, squint angle) space, with half-axes $\theta_{el}/2$ and $\theta_{bw}/2$, mapped to ground coordinates $(x, y)$. The Scene workspace draws it as the contour of the beam on the map and the 3D view, and its extreme $y$ values are the near and far edges.

Source: to be found (old spec `docs/SPEC.md` line 122 states it without a source).

$$
W = R_{far} - R_{near} \tag{11}
$$

**In words**: The width of the illuminated swath, from the near edge to the far edge, taken on the slant range (slant swath) or on the ground range (ground swath). For the default scene the slant swath is 10 275 m and the ground swath 10 880 m.

Source: to be found (the old spec lists the swath values in its worked values but gives no equation; the primitive `swath_width` declares it).

$$
T_{win} = \frac{1}{\mathrm{PRF}} - T \tag{12}
$$

**In words**: The longest time between the end of one transmitted pulse and the start of the next, in which the echo can be received. For the default scene it is 1656.7 us. A pulse as long as the pulse repetition interval leaves no window.

Source: [H] p. 105.

$$
\Delta R_{max} = \frac{c\,T_{win}}{2} \tag{13}
$$

**In words**: The slant-range extent whose echo fits the receive window, using the two-way travel time $2R/c$. It limits the swath width, not the absolute range.

Source: [H] p. 105.

$$
T_{echo} = \frac{2\,(R_{far} - R_{near})}{c} + T \tag{14}
$$

**In words**: The duration of the echo of the whole swath: the two-way delay across the swath plus one pulse length. It must fit inside $T_{win}$ for the swath to be recorded.

Source: to be found (old spec `docs/SPEC.md` line 123 states it without a source).

$$
N_{max} = \left\lfloor T_{win}\,f_s \right\rfloor \tag{15}
$$

**In words**: The number of range samples the receive window holds at sampling rate $f_s$. For the default scene it is 198 800.

Source: to be found (old spec `docs/SPEC.md` line 123 states it without a source).

$$
N_{swath} = \left\lceil T_{echo}\,f_s \right\rceil \tag{16}
$$

**In words**: The number of range samples the echo of the swath needs. The scene is recorded in full when $N_{swath} \le N_{max}$; for the default scene $N_{swath}$ is 9 426, well inside the 198 800 samples of the window.

Source: to be found (old spec `docs/SPEC.md` line 123 states it without a source).

$$
n = \left\lfloor \frac{2\,R_{near}\,\mathrm{PRF}}{c} \right\rfloor \tag{17}
$$

**In words**: The number of pulses already on their way to the ground when the echo of the near edge returns: the two-way delay to the near edge in units of the pulse repetition interval. It is informational: the PRF limits the swath width, not the absolute range.

Source: to be found (old spec `docs/SPEC.md` line 123 states it without a source).

$$
\rho_r = \frac{c}{2}\cdot\frac{0.886\,\gamma_w}{|K|\,T} \tag{18}
$$

**In words**: The slant-range resolution after pulse compression: the 3 dB time resolution $0.886\,\gamma_w/(|K|T)$ of the chirp converted to range with $c/2$, where $\gamma_w$ is the broadening of the compression window. For the default chirp it is 1.328 m. Only the range resolution depends on the chirp.

Source: [H] eq. (5.21).

$$
\rho_g = \frac{\rho_r}{\sin\theta_i} \tag{19}
$$

**In words**: Projects the slant-range resolution onto the ground, where $\theta_i$ is the incidence angle ($\theta_i = \theta_l$ on a flat Earth, $\theta_{near}$ and $\theta_{far}$ at the edges). The ground resolution therefore differs at the near, centre and far edges: for the default scene 1.441, 1.409 and 1.382 m.

Source: [H] eq. (5.4).

$$
f_{\eta_c} = \frac{2\,V_r\sin\theta_{r,c}}{\lambda} \tag{20}
$$

**In words**: The Doppler centroid: the Doppler frequency at the beam-centre crossing, positive for a forward squint. For the default scene it is 273.6 Hz.

Source: [H] eq. (5.33).

$$
\Delta f_{dop} = \frac{0.886\cdot 2\,V_r\cos\theta_{r,c}}{L_a} \tag{21}
$$

**In words**: The Doppler bandwidth swept while the target is inside the 3 dB azimuth beam. A shorter antenna has a wider beam and a larger bandwidth. For the default scene it is 442.9 Hz.

Source: [H] eq. (5.37).

$$
\alpha_{os,a} = \frac{\mathrm{PRF}}{\Delta f_{dop}} \tag{22}
$$

**In words**: The azimuth oversampling ratio: how many times the PRF exceeds the Doppler bandwidth. Below 1 the azimuth spectrum aliases. For the default scene it is 1.355.

Source: [H] p. 109 (per the primitive's `reference`; the old spec gives none).

$$
T_a = \frac{0.886\,\lambda\,R(\eta_c)}{L_a\,V_r\cos\theta_{r,c}} \tag{23}
$$

**In words**: The time a target stays inside the 3 dB azimuth beam (the exposure time). For the default scene it is 3.387 s.

Source: [H] eq. (5.38).

$$
K_a = \frac{2\,V_r^{2}\cos^{3}\theta_{r,c}}{\lambda\,R_0} \tag{24}
$$

**In words**: The azimuth FM rate: the rate at which the Doppler frequency of a target sweeps during the exposure. For the default scene it is 130.8 Hz/s.

Source: [H] eq. (5.39).

$$
L_s = \frac{R_0\,\theta_{bw}}{\cos\theta_{r,c}} \tag{25}
$$

**In words**: The length of the synthetic aperture: the path flown while a target is in the beam. For the default scene it is 846.6 m. When the squint is not zero it differs from $V_r T_a$ of (23) by $1/\cos\theta_{r,c}$ (see Assumptions).

Source: [H] eq. (5.51).

$$
\rho_a = \frac{L_a}{2}\,\gamma_{w,a} \tag{26}
$$

**In words**: The azimuth resolution after focusing: half the antenna length, times the azimuth window broadening (1 without a window). It does not depend on the chirp. For $L_a = 1$ m it is 0.5 m.

Source: [H] eq. (5.47).

$$
\rho'_a = R(\eta_c)\,\theta_{bw} \tag{27}
$$

**In words**: The azimuth resolution of the real aperture without synthetic-aperture processing: the azimuth footprint on the ground, the slant range times the beamwidth.

Source: [H] eq. (5.46).

$$
N_a = \left\lceil T_a\,\mathrm{PRF} \right\rceil \tag{28}
$$

**In words**: The number of pulses a target stays in the beam: the exposure time (23) times the pulse rate, rounded up.

Source: to be found (old spec `docs/SPEC.md` line 125 states it without a source).

$$
\theta_{az} = \arctan\frac{x - V_r\,\eta'}{\sqrt{(H - z)^{2} + y^{2}}} - \theta_{r,c}, \qquad \theta_{el} = \arctan\frac{y}{H - z} - \theta_l \tag{29}
$$

**In words**: The azimuth and elevation angle, measured from the beam centre, of a point $(x, y, z)$ ($z = 0$ on the ground) seen from the platform at absolute slow time $\eta'$, in the same frame as the footprint (10). It is the exact form used so that the Beam pattern card and the echo agree. The beam weight of the point is the pattern evaluated at these two angles.

Source: to be found (the project's exact form; the handout's (5.30), $\theta = \arctan(V_r(\eta - \eta_c)/R_0)$, is its small-angle form (30), per the old spec).

$$
\theta = \arctan\frac{V_r\,(\eta - \eta_c)}{R_0} \tag{30}
$$

**In words**: The handout's azimuth angle of a target from the beam centre, valid for small angles. It is the small-angle form of the azimuth angle in (29).

Source: [H] eq. (5.30).

## Assumptions
- Flat Earth, straight track, side-looking airborne SAR, rectilinear model with $V_s = V_g = V_r$ (handout chapter 5, eq. (5.8)); the curved-Earth equations (5.1)-(5.9) are not used. Applies to every equation.
- Targets are on the ground, $z = 0$; the frame is $x$ azimuth (flight direction), $y$ ground range (right-looking), $z$ up. Target $T = (0, G, 0)$, closest-approach platform position P2 $= (0, 0, H)$, beam-centre-crossing position P1 $= (V_r\eta_c, 0, H)$.
- Angles are in radians in the API and degrees in the UI. A positive squint looks forward, so $\eta_c < 0$ (8).
- Table 2 of the handout gives $T_a$ in microseconds, but its values (3.4 s and 0.64 s) are seconds. Applies to (23).
- (23) and (25) differ by $1/\cos\theta_{r,c}$ when the squint is not zero ($V_r T_a = R(\eta_c)\,\theta_{bw}/\cos\theta_{r,c}$ versus $L_s = R(\eta_c)\,\theta_{bw}$); both are implemented as printed in the handout.
- For a phased array, $\theta_{bw}$ and $\theta_{el}$ are the measured half-power beamwidths and $L_a$ in (21), (23) and (26) is the equivalent length $L_{eq}$ (see `antenna-pattern.md`).
- The elevation beamwidth (3) follows the azimuth law by analogy because the handout has no elevation formula.

## Choices
1. Elevation beamwidth: the analogous law (3) or a measured elevation pattern. Chosen in the old spec: the analogous law for the ideal aperture (a phased array measures it). User: decided (see `docs/DECISIONS.md`, row "Scene pointing and beam").
2. Beam angles of a ground point: the handout's small-angle form (30) or the exact form (29). Chosen in the old spec: the exact form, so the Beam pattern card and the echo agree. User: decided (see `docs/DECISIONS.md`, row "Beam pattern").
3. $T_a$ (23) versus $L_s/V_r$ (25): both as printed in the handout. User: decided (old spec, "Handout notes").

## Edge cases
- The elevation beam includes the nadir ($\theta_{near} \le 0$, (4)): rejected, "The beam includes the nadir".
- The far beam edge is above the horizon ($\theta_{far} \ge \pi/2$): rejected, "The far beam edge is above the horizon".
- The pulse leaves no receive window ($1/\mathrm{PRF} - T \le 0$, (12)): rejected, "The pulse leaves no receive window".
- The footprint (10) needs $|\theta_{r,c}| + \theta_{bw}/2 < \pi/2$; otherwise it is rejected.
- $\theta_l$ must lie in $(0, \pi/2)$ and $|\theta_{r,c}| < \pi/2$; $H$, $V_r$, $\lambda$, the antenna dimensions, the PRF and $T$ must be positive.
- A swath that needs more samples than the window holds ($N_{swath} > N_{max}$) is not an error: the result reports both counts.
- A Doppler centroid above $\mathrm{PRF}/2$ is ambiguous; the result still returns it.

## References
[H] Course handout (SAR lecture notes), chapter 5 and 7. Listed in `papers/TO_DOWNLOAD.md`.

## Test-case candidates
| Quantity | Value | Conditions | Old spec line |
|---|---|---|---|
| $\lambda$ | 3.18928 cm | $f_0 = 9.4$ GHz | 129 |
| $R_0$ | 29 957.4 m | defaults: $H = 10$ km, $\theta_l = 70.5$ deg | 129 |
| $G$ | 28 239.1 m | defaults | 129 |
| $\eta_c$ | -2.0916 s | defaults, $\theta_{r,c} = 1$ deg | 129 |
| edge angles | 67.127 deg / 73.873 deg | defaults, $W_a = 0.24$ m | 129 |
| slant swath | 10 275 m | defaults | 129 |
| ground swath | 10 880 m | defaults | 129 |
| $T_{win}$ | 1656.7 us | defaults, PRF 600 Hz, $T = 10$ us | 129 |
| $N_{max}$ | 198 800 | defaults, $f_s = 120$ MHz | 129 |
| $N_{swath}$ | 9 426 | defaults | 129 |
| $\rho_r$ | 1.328 m | defaults, chirp 10 us, 10 MHz/us | 129 |
| $\rho_g$ near / centre / far | 1.441 / 1.409 / 1.382 m | defaults | 129 |
| $f_{\eta_c}$ | 273.6 Hz | defaults | 129 |
| $\Delta f_{dop}$ | 442.9 Hz | defaults, $L_a = 1$ m | 129 |
| $\alpha_{os,a}$ | 1.355 | defaults | 129 |
| $T_a$ | 3.387 s | defaults | 129 |
| $K_a$ | 130.8 Hz/s | defaults | 129 |
| $L_s$ | 846.6 m | defaults | 129 |
| $\rho_a$ | 0.5 m | defaults, $L_a = 1$ m | 129 |
| $\theta_{s,az}$ | 0.0318928 rad (1.827 deg) | defaults | 143 |
| $\theta_{s,el}$ | 0.1328867 rad (7.614 deg) | defaults, $W_a = 0.24$ m | 143 |
| allowed $\Delta y$ | -4534.6 to +6345.4 m | defaults; near / far ground range 23 704.5 / 34 584.5 m | 143 |
| $p_{el}^2$ at $\Delta y = 1000$ m | 0.978449 | defaults, target at $\Delta y = 1000$ m | 143 |
