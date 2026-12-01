# Presets (R-PRE)

Built-in and saved whole-scenario presets: the dialog, the ten built-in configurations and their link budgets, saving, export, import and loading. What the scenario holds belongs to the areas of each workspace.

## Requirements

### Dialog

- **R-PRE-01** THE SYSTEM SHALL offer whole-scenario presets that hold Signal, Antenna, Scene, targets, flight, link budget and the processing graph.
- **R-PRE-02** THE SYSTEM SHALL show a "Presets" button in the navigation pill that opens a glass dialog, shared with the "?" windows, with three sections: save the current configuration, built-in and saved.

### Built-in presets

- **R-PRE-03** THE SYSTEM SHALL offer twelve built-in presets: airborne X-band (handout Table 2, the defaults), X-band phased array (Taylor -30 dB), C-band airborne squint 0 deg (Table 5), squint 22.8 deg (Table 5), squint 3.5 deg (Table 6), squint 21.9 deg (Table 6), drone with a wide beam, circular drone, helical drone (one turn), ERS-1/2, RADARSAT-1 (Cumming & Wong data set) and UAVSAR.
- **R-PRE-04** THE SYSTEM SHALL configure the X-band phased-array preset with Taylor -30 dB in both planes, 64 x 15 elements and the PRF raised to 750 Hz.
- **R-PRE-05** THE SYSTEM SHALL configure the drone preset with `L_a` = 0.1 m, PRF 500 Hz and three targets.
- **R-PRE-06** THE SYSTEM SHALL give the squint 22.8 deg, squint 3.5 deg, squint 21.9 deg, drone and RADARSAT-1 presets the Squinted RDA group, the circular and helical drone presets the graph Raw data, Back-projection group (Range correlation, then Back-projection with `grid` `ground`, `region` `targets`, `patch_size` 48, `window` rectangular), Point-target analysis (2D), and the other built-in presets the default graph.
- **R-PRE-07** THE SYSTEM SHALL keep every built-in preset except UAVSAR focusing with receiver noise on (seed 1), with each peak within 0.1 IRW of the noise-free run.
- **R-PRE-23** THE SYSTEM SHALL configure the circular drone preset at 9.6 GHz with L_a = W_a = 0.1 m, H = 200 m, V_r = 15 m/s, PRF 400 Hz, T = 2 us, K = 50 MHz/us, f_s = 120 MHz, a circular trajectory of r_c = 300 m, phi_0 = 0 deg and Delta phi = 360 deg, and one target at the scene centre.
- **R-PRE-24** THE SYSTEM SHALL configure the helical drone preset as the circular drone preset with a helical trajectory of pitch 20 m per turn and Delta phi = 360 deg.
- **R-PRE-25** WHEN the circular or the helical drone preset runs its graph THE SYSTEM SHALL run it live, its raw data within 2^24 samples and its ground Back-projection within 2^27 pixel-pulses.

### Link budget of the built-ins

- **R-PRE-08** THE SYSTEM SHALL give every built-in preset the radar-equation radiometry and the default hardware of R-LNK-18, except as set by R-PRE-09 to R-PRE-11.
- **R-PRE-09** THE SYSTEM SHALL give the ERS-1/2 preset `P_t` = 4.8 kW and `alpha` = 6e-5 dB/km.
- **R-PRE-10** THE SYSTEM SHALL give the RADARSAT-1 preset `P_t` = 5 kW and `alpha` = 5e-5 dB/km.
- **R-PRE-11** THE SYSTEM SHALL give the UAVSAR preset `P_t` = 3.1 kW, `F` = 2.25 dB and `alpha` = 0.006 dB/km.

### Saved presets

- **R-PRE-12** WHEN the user saves the current configuration THE SYSTEM SHALL accept a name trimmed to 1 to 60 characters that is not a built-in name, compared case-insensitively.
- **R-PRE-13** THE SYSTEM SHALL keep at most 50 saved presets.
- **R-PRE-14** WHEN the user saves under the name of a saved preset THE SYSTEM SHALL replace that preset in place and label the button "Replace".
- **R-PRE-15** THE SYSTEM SHALL store the saved presets in `localStorage` under `sar-sim:presets:v1`.
- **R-PRE-16** WHEN the user presses "Export saved" THE SYSTEM SHALL download `sar-sim-presets.json` holding `{format: "sar-sim-presets", version: 1, presets}`.
- **R-PRE-17** WHEN the user imports a file or a bare array THE SYSTEM SHALL merge it into the saved presets, replacing the preset of the same name and appending new names.
- **R-PRE-18** WHEN an imported preset has a built-in name THE SYSTEM SHALL append " (imported)" to its name.
- **R-PRE-19** WHEN an import holds an invalid item or items past the limit of 50 THE SYSTEM SHALL skip them.
- **R-PRE-20** WHEN the user presses Delete on a saved preset THE SYSTEM SHALL remove it after a confirmation.

### Loading

- **R-PRE-21** WHEN the user loads a preset THE SYSTEM SHALL ask for confirmation before replacing the scenario.
- **R-PRE-22** WHEN the user confirms THE SYSTEM SHALL replace the whole scenario and remount the workspace forms so that they show the new values.

## Assumptions

- `F`, `L_s` and `T_ant` of ERS-1/2 and RADARSAT-1 are not published, so those presets use the generic defaults.
- The satellite presets use an effective `alpha` with `2 alpha R` of about 0.1 dB, the clear-air C-band slant loss.

Retired: none
