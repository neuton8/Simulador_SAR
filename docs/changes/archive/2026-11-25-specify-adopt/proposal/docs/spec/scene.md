# Scene geometry (R-SCN)

The Scene workspace: the acquisition geometry model and frame, the platform and pointing inputs, the derived range-sampling, resolution and azimuth values returned by `scene_geometry`, and the 3D view. The antenna belongs to R-ANT, the target map and flight to R-TGT and the Link budget card to R-LNK.

## Requirements

### Model and frame

- **R-SCN-01** THE SYSTEM SHALL model the scene as a flat Earth with a straight track and a side-looking airborne SAR, using the rectilinear range of docs/theory/scene-geometry.md eq. (9) with V_s = V_g = V_r.
- **R-SCN-02** THE SYSTEM SHALL express scene positions in metres in a frame with x along azimuth (the flight direction), y in ground range (right-looking) and z up, with the ground at z = 0.
- **R-SCN-03** THE SYSTEM SHALL place the reference target at T = (0, G, 0), the platform at closest approach (eta = 0) at P2 = (0, 0, H) and the platform at the beam-centre crossing at P1 = (V_r eta_c, 0, H).
- **R-SCN-04** THE SYSTEM SHALL treat a positive squint theta_rc as looking forward, which makes eta_c negative by docs/theory/scene-geometry.md eq. (8).
- **R-SCN-05** THE SYSTEM SHALL take angles in radians in the API and in degrees in the UI.

### Inputs

- **R-SCN-06** THE SYSTEM SHALL let the user edit in the Scene workspace the altitude H (km), the velocity V_r (m/s), the PRF (Hz), the look angle theta_l (degrees, off-nadir, in the zero-Doppler plane) and the squint theta_rc (degrees).
- **R-SCN-07** THE SYSTEM SHALL default the Scene inputs to 10 km, 250 m/s, 600 Hz, 70.5 degrees and 1 degree, the airborne X-band column of the handout's Table 2 with a squint of 1 degree.
- **R-SCN-08** THE SYSTEM SHALL show the carrier and the antenna in a read-only Antenna block with an "Edit in Antenna" link, listing the mode, the size in m, the carrier in GHz and the measured theta_3dB in degrees of both planes.
- **R-SCN-09** THE SYSTEM SHALL show the transmitted pulse (T, K, f_s) inherited read-only from Signal, with an "Edit in Signal" link and the unweighted chirp plot.
- **R-SCN-10** THE SYSTEM SHALL take the range IRW broadening gamma_w of docs/theory/scene-geometry.md eq. (18) from the irw_broadening of the point-target analysis of Signal.
- **R-SCN-11** THE SYSTEM SHALL place the Link budget card after the Target placement card.

### Geometry stage

- **R-SCN-12** THE SYSTEM SHALL return from `scene_geometry` the wavelength lambda of docs/theory/scene-geometry.md eq. (1).
- **R-SCN-13** WHERE `beam_pattern` is `sinc2` THE SYSTEM SHALL return the azimuth beamwidth of docs/theory/scene-geometry.md eq. (2) and the elevation beamwidth of docs/theory/scene-geometry.md eq. (3).
- **R-SCN-14** THE SYSTEM SHALL return the look angles of the near and far beam edges of docs/theory/scene-geometry.md eq. (4).
- **R-SCN-15** THE SYSTEM SHALL return the closest-approach range R_0 of docs/theory/scene-geometry.md eq. (5) and the ground range G of the scene centre of docs/theory/scene-geometry.md eq. (6).
- **R-SCN-16** THE SYSTEM SHALL return the beam-centre range R(eta_c) of docs/theory/scene-geometry.md eq. (7) and the beam-centre crossing time eta_c of docs/theory/scene-geometry.md eq. (8).
- **R-SCN-17** THE SYSTEM SHALL return the footprint as a 64-point contour (x, y) in m of docs/theory/scene-geometry.md eq. (10).
- **R-SCN-18** THE SYSTEM SHALL return the near and far closest ranges of docs/theory/scene-geometry.md eq. (5), the near and far ground ranges of docs/theory/scene-geometry.md eq. (6) and the near and far beam-centre ranges of docs/theory/scene-geometry.md eq. (7), each evaluated at the near and far edge angle.
- **R-SCN-19** THE SYSTEM SHALL return the slant swath and the ground swath of docs/theory/scene-geometry.md eq. (11).
- **R-SCN-20** THE SYSTEM SHALL return the positions (x, y, z) in m of P1, P2, their nadir points, the target and the two ends of the synthetic aperture.
- **R-SCN-21** THE SYSTEM SHALL return the receive window T_win of docs/theory/scene-geometry.md eq. (12) and its slant extent of docs/theory/scene-geometry.md eq. (13).
- **R-SCN-22** THE SYSTEM SHALL return the echo duration of the swath of docs/theory/scene-geometry.md eq. (14), the samples the window holds of docs/theory/scene-geometry.md eq. (15) and the samples the swath needs of docs/theory/scene-geometry.md eq. (16).
- **R-SCN-23** THE SYSTEM SHALL return the pulses in flight of docs/theory/scene-geometry.md eq. (17) as information only, without rejecting a scene for its absolute range.
- **R-SCN-24** THE SYSTEM SHALL return the slant-range resolution of docs/theory/scene-geometry.md eq. (18) and the ground-range resolution of docs/theory/scene-geometry.md eq. (19) at the near edge, the centre and the far edge, with the incidence angle theta_i equal to the near edge angle, theta_l and the far edge angle.
- **R-SCN-25** THE SYSTEM SHALL return the Doppler centroid of docs/theory/scene-geometry.md eq. (20), the Doppler bandwidth of docs/theory/scene-geometry.md eq. (21) and the azimuth oversampling ratio of docs/theory/scene-geometry.md eq. (22).
- **R-SCN-26** THE SYSTEM SHALL return the exposure time T_a of docs/theory/scene-geometry.md eq. (23), the azimuth FM rate K_a of docs/theory/scene-geometry.md eq. (24) and the synthetic aperture length L_s of docs/theory/scene-geometry.md eq. (25).
- **R-SCN-27** THE SYSTEM SHALL return the azimuth resolution of docs/theory/scene-geometry.md eq. (26), the real-aperture resolution of docs/theory/scene-geometry.md eq. (27) and the azimuth samples per target of docs/theory/scene-geometry.md eq. (28).
- **R-SCN-28** THE SYSTEM SHALL compute every azimuth quantity without the chirp, leaving the range resolution as the only chirp-dependent resolution.
- **R-SCN-29** IF the elevation beam includes the nadir or its far edge rises above the horizon THEN THE SYSTEM SHALL return 422 from `scene_geometry`.
- **R-SCN-30** IF the pulse leaves no receive window (1/PRF - T is not positive) THEN THE SYSTEM SHALL return 422 from `scene_geometry`.
- **R-SCN-31** IF the sum of the absolute squint and half the azimuth beamwidth reaches pi/2 rad THEN THE SYSTEM SHALL return 422 from `scene_geometry`.

### Derived cards

- **R-SCN-32** THE SYSTEM SHALL show a Range sampling card listing the receive window in us, the longest slant swath in km, the echo of the swath in us, the samples in the window, the samples needed with a "fits" or "exceeds window" badge, and the pulses in flight.
- **R-SCN-33** THE SYSTEM SHALL show a Range resolution card listing gamma_w, the time resolution in ns, the slant rho_r, the ground rho_g at the near edge, the centre and the far edge, and the incidence angle at the near and far edge.
- **R-SCN-34** THE SYSTEM SHALL show an Azimuth card listing lambda, the azimuth and elevation beamwidth, the Doppler centroid, the Doppler bandwidth, the oversampling PRF/Delta f_dop, K_a, T_a, L_s, rho_a, the azimuth samples per target and the real-aperture resolution.
- **R-SCN-35** THE SYSTEM SHALL give each derived card a "?" button that shows the equations of the primitives it uses.
- **R-SCN-36** WHERE the absolute Doppler centroid exceeds half the PRF THE SYSTEM SHALL mark it "ambiguous (> PRF/2)" on the Azimuth card.
- **R-SCN-37** THE SYSTEM SHALL badge the azimuth oversampling ratio "aliasing" below 1, "tight" below 1.1, "typical" up to 1.4 and "oversampled" above 1.4.

### 3D view

- **R-SCN-38** THE SYSTEM SHALL draw a schematic 3D figure of the acquisition geometry in the style of Cumming and Wong Fig. 4.1, with the sensor path, the radar track, P1 and P2, the nadir, R, R_0, the squint and look arcs, the plane of zero Doppler, G, X, the beam fan, the footprint, the near and far edges, the swath, the synthetic aperture and the target.
- **R-SCN-39** THE SYSTEM SHALL draw the placed point targets as dots in the 3D view.
- **R-SCN-40** THE SYSTEM SHALL stretch the azimuth axis of the figure by a factor that is by default round(ground swath / azimuth footprint), limited to 1 to 50.
- **R-SCN-41** THE SYSTEM SHALL offer a 1 to 50 slider and "Auto" and "True scale" buttons for the azimuth stretch factor.
- **R-SCN-42** WHEN the squint is not zero THE SYSTEM SHALL draw it with at least 6 degrees in the figure.
- **R-SCN-43** THE SYSTEM SHALL draw points, arcs and lines of the figure larger than their true size.
- **R-SCN-44** WHILE the figure is not to scale THE SYSTEM SHALL show a "Not to scale" badge with the azimuth stretch factor.
- **R-SCN-45** THE SYSTEM SHALL tag the figure only with the short symbols P1, P2, H, R(eta_c), R_0, theta_l, G, X, Near, Far and L_s.
- **R-SCN-46** THE SYSTEM SHALL draw the squint arc, without a tag, from a dashed zero-Doppler reference line out of P1 to R(eta_c).
- **R-SCN-47** THE SYSTEM SHALL keep each tag over its anchor as the camera moves and hide it while the anchor is behind the camera.
- **R-SCN-48** THE SYSTEM SHALL list beside the figure a legend of every element with its true value, including the range samples (needed against in the window, "fits" or "exceeds") and the resolutions.
- **R-SCN-49** THE SYSTEM SHALL give each legend row a "?" button that shows the symbolic equation and the symbol legend of its primitives, without substituted values.
- **R-SCN-50** WHEN the user hovers a legend row or an element of the figure THE SYSTEM SHALL highlight it and dim the rest.
- **R-SCN-51** THE SYSTEM SHALL offer the camera presets "3/4 view", "Cross-track", "Footprint" and "Fit".
- **R-SCN-52** THE SYSTEM SHALL reframe the camera on load and when the scene size changes by more than 3 times.
- **R-SCN-53** WHILE the screen is wide THE SYSTEM SHALL place the legend beside the 640 px figure and scroll it inside the figure's height.

## Assumptions

- The Earth is flat and targets lie on the ground (z = 0); curved-Earth equations are not used.
- Scene inherits only the chirp parameters T, K and f_s from Signal; the carrier and the antenna come from Antenna.
- The Scene 3D view trades fidelity for readability: only the legend shows true values.

Retired: none
