# Antenna (R-ANT)

The carrier and the antenna: the ideal aperture, the separable phased array, the one-way and two-way beam pattern, the stages `antenna_pattern` and `antenna_design`, and the Antenna workspace with its Beam pattern card and Custom weights editor. The scene geometry that the beam feeds belongs to R-SCN and the use of the pattern in the echo to R-RAW.

## Requirements

### Carrier and ideal aperture

- **R-ANT-01** THE SYSTEM SHALL compute the wavelength lambda of the carrier f_0 (Hz) by docs/theory/scene-geometry.md eq. (1).
- **R-ANT-02** THE SYSTEM SHALL default the carrier to 9.4 GHz and the ideal aperture to L_a = 1 m (azimuth) by W_a = 0.24 m (elevation).
- **R-ANT-03** WHERE `beam_pattern` is `sinc2` THE SYSTEM SHALL model the antenna as an ideal uniformly lit aperture L_a x W_a, with the azimuth beamwidth of docs/theory/scene-geometry.md eq. (2) and the elevation beamwidth of docs/theory/scene-geometry.md eq. (3).
- **R-ANT-04** IF `carrier_frequency` is not in (0, 100 GHz] or `antenna_length` or `antenna_height` is not in (0, 100] m THEN THE SYSTEM SHALL return 422.

### Beam pattern selection

- **R-ANT-05** THE SYSTEM SHALL select the antenna model by `beam_pattern`, `sinc2` (default, the ideal aperture) or `array` (the phased array), on every stage that has the antenna: `scene_geometry`, `antenna_pattern`, `antenna_design`, `raw_data*`, `azimuth_compression` and `point_target_analysis_2d`.
- **R-ANT-06** IF `beam_pattern` is not `sinc2` or `array` THEN THE SYSTEM SHALL return 422.

### Ideal aperture pattern

- **R-ANT-07** WHERE `beam_pattern` is `sinc2` THE SYSTEM SHALL set the first null theta_s of each plane (rad) by docs/theory/antenna-pattern.md eq. (1).
- **R-ANT-08** WHERE `beam_pattern` is `sinc2` THE SYSTEM SHALL evaluate the one-way pattern p(theta) of each plane by docs/theory/antenna-pattern.md eq. (2), as a sinc inside the main lobe and 0 from the first null outwards, using the elevation beamwidth for the elevation plane.
- **R-ANT-09** THE SYSTEM SHALL evaluate the two-way weight w = p_az^2 p_el^2 of docs/theory/antenna-pattern.md eq. (3).
- **R-ANT-10** THE SYSTEM SHALL give the two-way weight of one plane the value 1 at the beam centre and 0.5 at +/- theta_bw/2.

### Phased array model

- **R-ANT-11** WHERE `beam_pattern` is `array` THE SYSTEM SHALL replace the ideal aperture by a separable planar phased array of N_az x N_el elements with real weights a_m b_n, giving the one-way pattern p = p_az(theta_az) p_el(theta_el).
- **R-ANT-12** THE SYSTEM SHALL place the N elements of a plane at the positions x_m of docs/theory/antenna-pattern.md eq. (4), centred on an aperture L = N d (m) of docs/theory/antenna-pattern.md eq. (5).
- **R-ANT-13** THE SYSTEM SHALL offer the tapers `uniform`, `taylor` (sidelobe level in dB, nbar), `chebyshev` (sidelobe level in dB), `kaiser` (beta), `hamming`, `hann` and `custom` (explicit weights >= 0), with taper weights a_m of maximum 1.
- **R-ANT-14** THE SYSTEM SHALL default the taper to `uniform`, the Kaiser beta to 2.5, the Taylor nbar to 4 and the sidelobe level to 30 dB.
- **R-ANT-15** THE SYSTEM SHALL set the weights of the `uniform`, `taylor`, `kaiser`, `hamming` and `hann` tapers by docs/theory/antenna-pattern.md eq. (6), evaluating the window of that name at x_m with support L.
- **R-ANT-16** THE SYSTEM SHALL set the weights of the `chebyshev` taper by docs/theory/antenna-pattern.md eq. (7).
- **R-ANT-17** THE SYSTEM SHALL compute the array factor AF(u) of docs/theory/antenna-pattern.md eq. (8), with u = sin(theta).
- **R-ANT-18** THE SYSTEM SHALL compute the element factor EF(u) of a uniform element of width d (m) by docs/theory/antenna-pattern.md eq. (9).
- **R-ANT-19** THE SYSTEM SHALL compute the one-way phased-array pattern p(theta) of docs/theory/antenna-pattern.md eq. (10).
- **R-ANT-20** THE SYSTEM SHALL give a uniform array the same one-way pattern as the continuous aperture sinc(N d sin(theta)/lambda).
- **R-ANT-21** THE SYSTEM SHALL keep the phased-array beam centred on (theta_l, theta_rc), without electronic steering, with |AF| symmetric for real weights.
- **R-ANT-22** THE SYSTEM SHALL use the same array on transmit and receive, giving the two-way weight w = p^2 per plane.

### Measured beam

- **R-ANT-23** WHERE `beam_pattern` is `array` THE SYSTEM SHALL measure the one-way half-power beamwidth theta_3dB (rad) of each plane by docs/theory/antenna-pattern.md eq. (11).
- **R-ANT-24** WHERE `beam_pattern` is `array` THE SYSTEM SHALL measure the first minimum theta_s (rad) of each plane by docs/theory/antenna-pattern.md eq. (12).
- **R-ANT-25** THE SYSTEM SHALL keep in the echo only the main lobe of the phased-array pattern, p(theta) for |theta| < theta_s and 0 otherwise, by docs/theory/antenna-pattern.md eq. (13), with the main lobe ending at the measured theta_s.
- **R-ANT-26** THE SYSTEM SHALL show the sidelobes of the phased-array pattern only in the cuts of `antenna_design`.
- **R-ANT-27** THE SYSTEM SHALL compute the equivalent length L_eq (m) of docs/theory/antenna-pattern.md eq. (14), equal to L for `sinc2`.
- **R-ANT-28** WHERE `beam_pattern` is `array` THE SYSTEM SHALL replace the azimuth and elevation beamwidth of docs/theory/scene-geometry.md eq. (2) and docs/theory/scene-geometry.md eq. (3) by the measured theta_3dB of each plane in the footprint, the near and far edges, the target band and the synthetic aperture length of docs/theory/scene-geometry.md eq. (25) of `scene_geometry`.
- **R-ANT-29** WHERE `beam_pattern` is `array` THE SYSTEM SHALL pass L_eq in place of the antenna length to the Doppler bandwidth of docs/theory/scene-geometry.md eq. (21), the exposure time of docs/theory/scene-geometry.md eq. (23) and the azimuth resolution rho_a = L_eq/2 of docs/theory/scene-geometry.md eq. (26) in `scene_geometry`.

### Antenna validation (422)

- **R-ANT-30** IF a request to a stage that has the antenna breaks a rule of this group THEN THE SYSTEM SHALL return 422, `antenna_design` and `antenna_pattern` included.
- **R-ANT-31** IF `array` is set when `beam_pattern` is not `array`, or missing when it is `array`, THEN THE SYSTEM SHALL return 422.
- **R-ANT-32** IF in array mode `antenna_length` or `antenna_height` differs from N d of its plane by more than a relative 1e-9 THEN THE SYSTEM SHALL return 422.
- **R-ANT-33** IF a plane has fewer than 1 or more than 1024 elements, or a non-integer count, THEN THE SYSTEM SHALL return 422.
- **R-ANT-34** IF `weights` are set when the taper is not `custom`, or missing when it is `custom`, THEN THE SYSTEM SHALL return 422.
- **R-ANT-35** IF the `custom` weights are not N values >= 0 with at least one > 0 THEN THE SYSTEM SHALL return 422.
- **R-ANT-36** IF a pattern has no minimum before 90 degrees THEN THE SYSTEM SHALL return 422 with the hint "increase the aperture `num_elements * spacing`".
- **R-ANT-37** IF a pattern never drops 3 dB below its peak before its first minimum THEN THE SYSTEM SHALL return 422.

### Grating lobes and directivity

- **R-ANT-38** WHERE the spacing d is at least lambda THE SYSTEM SHALL accept the array and list in `antenna_design` its grating-lobe angles of docs/theory/antenna-pattern.md eq. (19), without simulating them.
- **R-ANT-39** THE SYSTEM SHALL compute in `antenna_design` the aperture directivity D (dBi) of docs/theory/antenna-pattern.md eq. (18) with the taper efficiency of docs/theory/antenna-pattern.md eq. (17), for information only.

### Stage `antenna_pattern`

- **R-ANT-40** THE SYSTEM SHALL return from `antenna_pattern` the two-way weight w of docs/theory/antenna-pattern.md eq. (3) on a 101 x 101 grid of azimuth and elevation angle, as JSON linear weights.
- **R-ANT-41** THE SYSTEM SHALL return from `antenna_pattern` the two-way weight on a 101 x 101 ground grid (x, y in m) seen from the platform at the beam-centre crossing, with the beam angles of docs/theory/scene-geometry.md eq. (29).
- **R-ANT-42** THE SYSTEM SHALL return from `antenna_pattern` the angle and ground axes, the azimuth and elevation beamwidths (rad) and the azimuth and elevation first-null angles (rad).
- **R-ANT-43** THE SYSTEM SHALL evaluate the `antenna_pattern` weights with the primitives the raw data echo uses.
- **R-ANT-44** THE SYSTEM SHALL take `{platform, antenna}` in `antenna_pattern` and leave the PRF unused.
- **R-ANT-45** THE SYSTEM SHALL span the angle axes of `antenna_pattern` from -1.5 to +1.5 first-null angles of their plane.

### Stage `antenna_design`

- **R-ANT-46** THE SYSTEM SHALL return from `antenna_design` an `AntennaDesignOut` with the wavelength (m), the directivity (dBi) and, per plane, the beamwidth, the support, L, L_eq, d/lambda, the element positions and weights, the taper efficiency, the grating lobes, PSLR, ISLR and the cuts.
- **R-ANT-47** THE SYSTEM SHALL return the one-way pattern of each plane in dB (floored at -100 dB) over +/-90 degrees and over +/-3 theta_s (limited to 90 degrees, 401 points).
- **R-ANT-48** THE SYSTEM SHALL measure on the full one-way pattern of each plane the PSLR of docs/theory/antenna-pattern.md eq. (15) and the ISLR of docs/theory/antenna-pattern.md eq. (16), null where the pattern has no sidelobe.
- **R-ANT-49** THE SYSTEM SHALL take `{antenna}` in `antenna_design`.

### Antenna workspace

- **R-ANT-50** THE SYSTEM SHALL keep the carrier and the antenna in the scenario part `antenna`, edited only in the Antenna workspace and read by Scene and Processing.
- **R-ANT-51** THE SYSTEM SHALL lay the Antenna workspace out as a sidebar plus two plane columns, Azimuth and Elevation, then a directivity row with the grating-lobe warning, then the two-way 3D Beam pattern card in full width.
- **R-ANT-52** THE SYSTEM SHALL give each sidebar section a "?" button that shows static help text.
- **R-ANT-53** THE SYSTEM SHALL offer the Carrier section with f_0 in GHz and the lambda it gives.
- **R-ANT-54** THE SYSTEM SHALL offer the Mode section with two pills, "Ideal aperture (sinc²)" and "Phased array", and in array mode a "Match ideal aperture" button.
- **R-ANT-55** WHILE the mode is ideal THE SYSTEM SHALL offer the Aperture section with L_a (azimuth) and W_a (elevation) in m.
- **R-ANT-56** WHILE the mode is array THE SYSTEM SHALL offer the Azimuth array and Elevation array sections with the element count N (integer, 1 to 1024), the spacing d (mm), the line L = N d with d/lambda, and the taper select.
- **R-ANT-57** THE SYSTEM SHALL offer in the taper select Uniform, Taylor, Chebyshev, Kaiser, Hamming, Hann and Custom.
- **R-ANT-58** THE SYSTEM SHALL show for the Taylor taper its n-bar and sidelobe level (dB), for Chebyshev its sidelobe level (dB) and for Kaiser its beta, and for Custom no field, its weights being edited on the plane card.
- **R-ANT-59** THE SYSTEM SHALL keep the values of each mode separately.
- **R-ANT-60** THE SYSTEM SHALL default the array to 64 elements of 15.625 mm in azimuth and 15 elements of 16 mm in elevation, matching the default ideal aperture.
- **R-ANT-61** WHEN the user presses "Match ideal aperture" THE SYSTEM SHALL set N and d of both planes by docs/theory/antenna-pattern.md eq. (20), with N limited to 1 to 1024.
- **R-ANT-62** WHEN "Match ideal aperture" or a paste changes N or d THE SYSTEM SHALL show the new N and d in the sidebar fields.

### Plane cards and directivity row

- **R-ANT-63** WHILE the mode is array THE SYSTEM SHALL show on each plane card the element weights a_m as bars with a hover readout.
- **R-ANT-64** THE SYSTEM SHALL show on each plane card, from `antenna_design`, the one-way cut p(theta) over +/-90 degrees in dB (-60 to 0) with the -3 dB and PSL lines and the marks of the first nulls +/-theta_s and of the grating lobes.
- **R-ANT-65** THE SYSTEM SHALL show on each plane card a zoom of the main lobe (-40 to 0 dB) with the marks +/-theta_3dB/2 and +/-theta_s.
- **R-ANT-66** THE SYSTEM SHALL show on each plane card the metrics theta_3dB, the first null, the null-to-null width, L, L_eq, PSLR and ISLR, each with a "?" button.
- **R-ANT-67** WHILE the mode is array THE SYSTEM SHALL show on each plane card the metrics d/lambda, with the badge "grating lobes" in amber or "< 1" in green, and the taper efficiency, each with a "?" button.
- **R-ANT-68** WHILE the mode is ideal THE SYSTEM SHALL show the untruncated sinc cut and no weights chart on each plane card.
- **R-ANT-69** THE SYSTEM SHALL show angles of the plane cards in degrees.
- **R-ANT-70** THE SYSTEM SHALL show the directivity D in dBi, labelled as the aperture formula for information only.
- **R-ANT-71** WHEN a plane has grating lobes THE SYSTEM SHALL show an amber line that lists their angles and says they are not simulated.

### Beam pattern card

- **R-ANT-72** THE SYSTEM SHALL show a rotatable surface of the two-way weight w(theta_az, theta_el), in dB or linear.
- **R-ANT-73** THE SYSTEM SHALL show the azimuth and elevation cuts of the two-way weight with the -6 dB and +/-theta_bw/2 marks.
- **R-ANT-74** THE SYSTEM SHALL fetch the Beam pattern card from `antenna_pattern` with the platform and pointing values of Scene.
- **R-ANT-75** IF Scene has an error THEN THE SYSTEM SHALL show it only on the Beam pattern card.
- **R-ANT-76** THE SYSTEM SHALL draw only the angle pattern in the Beam pattern card, not the ground grid.
- **R-ANT-77** THE SYSTEM SHALL keep each label of the pattern surface over its anchor as the camera moves and hide it while the anchor is behind the camera.
- **R-ANT-78** THE SYSTEM SHALL label the antenna "sinc² (ideal aperture)" or "Phased array N_az × N_el (taper_az / taper_el)", for example "Phased array 64 × 15 (Taylor −30 dB, n̄ 4 / Taylor −30 dB, n̄ 4)", in the Antenna block of Scene and in the Processing Raw data node.

### Custom weights editor

- **R-ANT-79** WHILE the mode is array THE SYSTEM SHALL let the user paint the weights of a plane by dragging across its bars, clamped to [0, 1] and saved on release.
- **R-ANT-80** IF a stroke would leave every weight at 0 THEN THE SYSTEM SHALL discard it and show an amber note.
- **R-ANT-81** WHILE Mirror is on (default, per card, not saved) THE SYSTEM SHALL give bar N-1-m the value of bar m.
- **R-ANT-82** WHEN the user drags the bars of a formula taper or picks Custom in the taper select THE SYSTEM SHALL start from the shown weights of that taper, all ones when they are not loaded for this N, and make the formula taper the Reset target.
- **R-ANT-83** WHEN the user presses "Reset to <taper>" or picks another taper in the select THE SYSTEM SHALL discard the painted weights.
- **R-ANT-84** WHEN the user presses Copy THE SYSTEM SHALL put the shown weights of any taper on the clipboard as `0.1234, 0.5000, ...` with 4 decimals.
- **R-ANT-85** IF the clipboard is not available (API host over plain http) THEN THE SYSTEM SHALL open the paste box with the list filled in.
- **R-ANT-86** WHEN the user presses "Paste..." THE SYSTEM SHALL open a box under the bars that takes values >= 0 separated by commas, semicolons, spaces or new lines, with decimals as a point, divided by their maximum, whose count sets N while d stays (L = N d changes).
- **R-ANT-87** IF a pasted value is negative or not a number THEN THE SYSTEM SHALL reject the paste with a message.
- **R-ANT-88** WHEN N changes THE SYSTEM SHALL resample the custom weights by linear interpolation from end to end, element k of N' taking the value at t = k/(N'-1).
- **R-ANT-89** WHEN a stroke is released THE SYSTEM SHALL show the new weights at once on the live antenna and update the cuts 300 ms later.

## Assumptions

- The phased array is separable: the azimuth and elevation planes are independent.
- The elevation pattern of the ideal aperture follows the azimuth law with the elevation beamwidth, by analogy, because the handout has no elevation formula.
- Grating lobes and sidelobes are information only; the simulated echo keeps the main lobe.
- The directivity of the Antenna workspace is shown for information only.

Retired: none
