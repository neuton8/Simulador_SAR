# Link budget (R-LNK)

The two radiometries of the raw data, the radar equation, the receiver noise power, the ideal image SNR budget, the `link_budget` stage and the Link budget card of the Scene workspace. How the Raw data block adds the noise belongs to the Raw data area, and the measured image SNR to Point-target analysis.

## Requirements

### Radiometries

- **R-LNK-01** THE SYSTEM SHALL offer the radiometries `normalized` and `radar_equation` for the Raw data model, selected by `radiometry`, with `normalized` as the API default.
- **R-LNK-02** WHERE `radiometry` is `normalized` THE SYSTEM SHALL give every target the unitless amplitude `A_0`.
- **R-LNK-03** WHERE `radiometry` is `radar_equation` THE SYSTEM SHALL express the data in sqrt(W) at the receiver input, with `|s|^2 = P_r` over 1 ohm and no receiver gain.
- **R-LNK-04** WHERE `radiometry` is `radar_equation` THE SYSTEM SHALL give each target its radar cross section `rcs` in m^2 (default 10 m^2, dBsm in the UI) and, at each pulse, the amplitude sqrt(P_r(R(eta))) of docs/theory/link-budget.md eq. (1), with the two-way beam weight `w` outside the root.
- **R-LNK-05** IF an `rcs` is not finite and greater than 0 THEN THE SYSTEM SHALL return 422.

### Radar equation

- **R-LNK-06** THE SYSTEM SHALL take the gain `G` as the aperture directivity `D` of the Antenna workspace, taper efficiency included, as in docs/theory/link-budget.md eq. (3).
- **R-LNK-07** THE SYSTEM SHALL use the same antenna on transmit and receive, so that `G` enters the received power squared in docs/theory/link-budget.md eq. (1).
- **R-LNK-08** THE SYSTEM SHALL account for ohmic losses in the system loss `L_s`.
- **R-LNK-09** THE SYSTEM SHALL model the medium as a homogeneous atmosphere with the two-way loss `L_atm` of docs/theory/link-budget.md eq. (2), from the one-way specific attenuation `alpha` (dB/m in the API, dB/km in the UI).

### Noise power

- **R-LNK-10** THE SYSTEM SHALL compute the system noise temperature of docs/theory/link-budget.md eq. (5), with `T_0` = 290 K and `F` the linear noise figure.
- **R-LNK-11** THE SYSTEM SHALL compute the thermal noise power of docs/theory/link-budget.md eq. (6), with `B = |K| T` the chirp bandwidth.

### Image SNR budget

- **R-LNK-12** THE SYSTEM SHALL compute the SNR of one pulse before compression of docs/theory/link-budget.md eq. (7).
- **R-LNK-13** THE SYSTEM SHALL compute the range gain `BT` of docs/theory/link-budget.md eq. (8).
- **R-LNK-14** THE SYSTEM SHALL compute the azimuth gain `N_a` of docs/theory/link-budget.md eq. (9), with `T_a` the exposure time.
- **R-LNK-15** THE SYSTEM SHALL compute the ideal image SNR of docs/theory/link-budget.md eq. (10), for rectangular windows and with no beam or window loss.
- **R-LNK-16** THE SYSTEM SHALL scale the received power of each target by its two-way elevation weight squared, as in docs/theory/link-budget.md eq. (11), so that a target off the beam centre has a lower SNR.
- **R-LNK-17** THE SYSTEM SHALL define the expected image SNR of the Point-target analysis as in docs/theory/link-budget.md eq. (12).

### Hardware defaults and limits

- **R-LNK-18** THE SYSTEM SHALL default the API `Hardware` to `P_t` = 1 kW (peak), `L_s` = 3 dB, `alpha` = 0.013 dB/km (1.3e-5 dB/m), `F` = 3 dB and `T_ant` = 290 K.
- **R-LNK-19** THE SYSTEM SHALL default the reference `sigma` to 1 m^2 in `link_budget` and to 10 m^2 per target.
- **R-LNK-20** IF a request holds a `rcs` outside (0, 1e6] m^2, a transmit power outside (0, 1e7] W, a system loss outside [0, 60] dB, an attenuation outside [0, 0.01] dB/m, a noise figure outside [0, 30] dB or an antenna temperature outside [0, 1e4] K THEN THE SYSTEM SHALL return 422.

### Endpoints

- **R-LNK-21** WHEN `POST /stages/link_budget` is called THE SYSTEM SHALL return (`LinkBudgetOut`) the budget of a reference target at the scene centre at its beam-centre crossing `R(eta_c)` of docs/theory/link-budget.md eq. (4): wavelength, gain (dBi), `R_0`, `R(eta_c)`, `L_s` and `L_atm` (linear), `P_r` (W), `F` (linear), `T_sys` (K), `B` (Hz), `N` (W), `SNR_in` (dB), `BT`, range gain (dB), `T_a` (s), `N_a`, azimuth gain (dB) and the ideal image SNR (dB).
- **R-LNK-22** WHEN `POST /stages/link_budget` is called THE SYSTEM SHALL return with the budget the equations with the numbers filled in as KaTeX (`latex`: `received_power`, `noise_power`, `snr_in`, `image_snr`).
- **R-LNK-23** THE SYSTEM SHALL take `rcs` in the body of `POST /stages/link_budget` with 1 m^2 as default, take `hardware` as optional and ignore the sampling rate.
- **R-LNK-24** WHEN `POST /stages/raw_data_grid` or `/processing/run` is called THE SYSTEM SHALL return per target `rcs`, `received_power`, `snr_in` and `image_snr`, null in `normalized`.
- **R-LNK-25** WHEN `/processing/run` is called THE SYSTEM SHALL return `noise_power` (`N` in W), null in `normalized`.

### Link budget card

- **R-LNK-26** THE SYSTEM SHALL show the Link budget card on the Scene workspace after the Target placement card, recomputing the budget 300 ms after the last hardware change.
- **R-LNK-27** THE SYSTEM SHALL offer an "Amplitude model" select with the radar equation and the normalized amplitude, the radar equation being the web default for new scenarios, reset and presets.
- **R-LNK-28** WHERE the amplitude model is normalized THE SYSTEM SHALL show an amber note that the raw data uses each target's `A_0` and ignores the card, which only predicts.
- **R-LNK-29** THE SYSTEM SHALL show on the card the catalog equation of the step "The radar equation" in KaTeX.
- **R-LNK-30** THE SYSTEM SHALL show a symbol table with editable fields for `P_t`, `L_s`, `alpha` (dB/km), `F`, `T_ant` and the reference `sigma` (dBsm).
- **R-LNK-31** THE SYSTEM SHALL show in the symbol table the inherited values with links to their workspace: `G` and `lambda` from Antenna, `R` from Scene, `B` and `T` from Signal.
- **R-LNK-32** THE SYSTEM SHALL show the results `G`, `P_r`, `T_sys`, `N`, `SNR_in`, the range gain, `N_a` and the ideal image SNR.
- **R-LNK-33** THE SYSTEM SHALL show the four equations of the budget with the numbers filled in by the API.
- **R-LNK-34** WHERE the amplitude model is the radar equation THE SYSTEM SHALL show a muted line under the budget, with a link to Processing, that reads "The Raw data block adds this noise N to every sample (seed s)." while the Raw data block adds receiver noise and "Receiver noise is off on the Raw data block." otherwise.
- **R-LNK-35** WHERE the amplitude model is normalized THE SYSTEM SHALL hide the receiver-noise line.
- **R-LNK-36** THE SYSTEM SHALL offer on the card a step-by-step "?" of the budget.
- **R-LNK-39** WHILE the trajectory is curved THE SYSTEM SHALL label the range row of the Link budget card "Slant range to the scene centre R_c (middle of the arc)".

### Curved trajectories
- **R-LNK-37** WHERE the trajectory is curved THE SYSTEM SHALL compute the link budget of the reference target at the slant range `R_c` of docs/theory/curved-trajectories.md eq. (8), at the middle of the arc for a helix, and take the azimuth gain `N_a` as the number of pulses of the arc.
- **R-LNK-38** WHERE the trajectory is curved THE SYSTEM SHALL compute each target's received power, `SNR_in` and image SNR at its range and two-way beam weight at the middle pulse of the arc.

## Assumptions

- The homogeneous atmosphere overestimates satellite paths; it is to be revisited with the satellite scene.
- The reference target sits at the scene centre and is seen at the centre of both beams.
- The Raw data block's own `radiometry` is `normalized` unless the request says otherwise, while the web starts in `radar_equation`.

Retired: none
