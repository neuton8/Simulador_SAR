# Targets and flight (R-TGT)

The Target placement card (top-view map and numeric table), the flight interval controls and the per-target and grid results that `raw_data_grid` returns for the map. How the flight interval and the targets shape the raw data matrix (pulses fired, aperture fraction, range gate) belongs to R-RAW, and the link-budget values shown in the table to R-LNK.

## Requirements

### Target model

- **R-TGT-01** THE SYSTEM SHALL define a point target by offsets (Delta x, Delta y) in m from the scene centre (0, G), a height z in m above the ground plane (default 0) and a strength.
- **R-TGT-02** THE SYSTEM SHALL take the strength of a target as an amplitude A_0 > 0 (normalized radiometry) or an RCS sigma in dBsm from -40 to 60 (radar_equation radiometry), as set on the Link budget card.
- **R-TGT-03** THE SYSTEM SHALL hold at least 1 and at most 16 targets.
- **R-TGT-04** THE SYSTEM SHALL start with one target at Delta x = 0 m and Delta y = 0 m with A_0 = 1 and sigma = 10 dBsm.
- **R-TGT-05** THE SYSTEM SHALL keep each target as an offset from the scene centre, (0, G) on the straight track and (0, r_c) on a curved track, moving it with the centre when the Scene changes.
- **R-TGT-06** WHERE the trajectory is straight THE SYSTEM SHALL bound the cross-track placement by the near and far ground range of the current Scene (`near_ground_range` and `far_ground_range` of `scene_geometry`), and leave the along-track placement without a footprint bound.

### Target placement map

- **R-TGT-08** THE SYSTEM SHALL show the Target placement card with a top-view map at true scale, the along-track position horizontal and the ground range vertical with the far edge at the top, with zoom and pan.
- **R-TGT-09** WHILE the trajectory is straight THE SYSTEM SHALL draw on the map the Near and Far edges of the footprint as lines, shade the band between them and draw the scene centre G as a dashed line.
- **R-TGT-10** WHEN the user drags a target THE SYSTEM SHALL move it, clamped to the band on the straight track, rounded to whole metres, and commit it only on the drop.
- **R-TGT-11** WHEN the user double-clicks inside the band on the straight track THE SYSTEM SHALL add a target there.
- **R-TGT-12** WHEN the user presses Delete with a target selected THE SYSTEM SHALL remove it, unless it is the only target.
- **R-TGT-13** THE SYSTEM SHALL offer an "Add at centre" button and show the count of targets out of 16.
- **R-TGT-14** THE SYSTEM SHALL lay out below the map a numeric table with one row per target, kept in sync with the map.
- **R-TGT-15** IF the trajectory is straight and the user types a Delta y outside the band THEN THE SYSTEM SHALL flag the row in amber.
- **R-TGT-16** THE SYSTEM SHALL show in each row the strength field of the current radiometry, sigma in dBsm for radar_equation or A_0 for normalized.
- **R-TGT-17** WHILE the radiometry is radar_equation THE SYSTEM SHALL show in each row the target's SNR_in and ideal image SNR (dB) returned by `raw_data_grid`.
- **R-TGT-18** WHILE the trajectory is straight THE SYSTEM SHALL show in each row the aperture fraction as a percentage and the platform interval from which the target is seen.
- **R-TGT-19** IF the trajectory is straight and the zero-Doppler position of a target is outside the flight THEN THE SYSTEM SHALL warn in its row.
- **R-TGT-34** WHILE the trajectory is curved THE SYSTEM SHALL draw on the map the shaded placement disc of radius rho_fp around the scene centre, the scene-centre cross, the ground projection of the track, solid over the arc flown and dashed over the rest of its circle, and the start position with an arrow in the flight direction.
- **R-TGT-35** WHILE the trajectory is curved THE SYSTEM SHALL clamp a dragged target radially to the placement disc and add a double-clicked target only inside it.
- **R-TGT-36** WHILE the trajectory is curved THE SYSTEM SHALL fit the first view of the map to the track circle and offer a "Fit disc" button that zooms to the placement disc.
- **R-TGT-37** IF the trajectory is curved and a target lies farther than rho_fp from the scene centre THEN THE SYSTEM SHALL flag its row in amber with "Outside the placement disc (rho_fp = <value> m)".
- **R-TGT-38** WHILE the trajectory is curved THE SYSTEM SHALL hide the flight lines, the illumination bars and each row's aperture fraction, platform interval and outside-the-flight warning.
- **R-TGT-39** THE SYSTEM SHALL show a z (m) column in the placement table and in the Processing targets table, in whole metres, default 0, and keep z when the target is dragged.
- **R-TGT-40** IF a target's z is at least the lowest platform altitude minus 10 m THEN THE SYSTEM SHALL flag its row in amber naming that altitude.

### Flight interval

- **R-TGT-20** WHILE the trajectory is straight THE SYSTEM SHALL offer the flight as Auto (default) or Manual, with Start x and Stop x in km in Manual.
- **R-TGT-21** WHEN the user switches from Auto to Manual THE SYSTEM SHALL start from the auto interval rounded outwards to whole metres.
- **R-TGT-22** WHILE the trajectory is straight THE SYSTEM SHALL mark the flight on the map with sky-blue Start and Stop lines, dashed in Auto and draggable in Manual, a drop committing whole metres.
- **R-TGT-23** WHILE the trajectory is straight THE SYSTEM SHALL draw under each target a bar from its `illumination_start` to its `illumination_end`, green when it lies inside the flight, amber when the flight cuts it and gray when it lies outside.
- **R-TGT-24** THE SYSTEM SHALL show the flight length (km) and time (s) and the matrix size of pulses by range samples from `POST /stages/raw_data_grid`, requested 300 ms after the last change.
- **R-TGT-27** IF `raw_data_grid` returns an error THEN THE SYSTEM SHALL show it with the note that the raw data will not run.
- **R-TGT-33** WHILE the trajectory is curved THE SYSTEM SHALL show, in place of the flight controls, the arc time (s) and the pulse count.

### Result of `raw_data_grid`

- **R-TGT-28** THE SYSTEM SHALL return from `raw_data_grid` the pulses and range samples of the raw data matrix (`first_pulse`, `num_pulses`, `first_sample`, `num_samples`).
- **R-TGT-29** THE SYSTEM SHALL return from `raw_data_grid` the live cap `sample_limit` (samples) and the background cap `background_limit` (samples), both derived from the machine.
- **R-TGT-30** THE SYSTEM SHALL return from `raw_data_grid` the flight used (`flight_start`, `flight_stop` in m, the auto one when no flight is set) and the auto flight (`auto_flight_start`, `auto_flight_stop` in m).
- **R-TGT-31** THE SYSTEM SHALL return from `raw_data_grid` for each target its input offsets, amplitude and RCS, its ground range, closest range, zero-Doppler time and beam-centre time, its `illumination_start` and `illumination_end` (m), its `aperture_fraction` and, in radar_equation, its `received_power`, `snr_in` and `image_snr`.
- **R-TGT-32** THE SYSTEM SHALL return from `raw_data_grid` for each target its elevation angle of docs/theory/scene-geometry.md eq. (29) and its elevation weight, the squared one-way elevation pattern of docs/theory/antenna-pattern.md eq. (2) or docs/theory/antenna-pattern.md eq. (13).

## Assumptions

- The Auto flight is the default.
- A target dragged on the map is placed in whole metres.

Retired: none
