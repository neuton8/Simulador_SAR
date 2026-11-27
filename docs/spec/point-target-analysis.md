# Point-target analysis (R-PTA)

The measurement of a compressed or focused point target: the 1D analysis and the phase-error analysis of the Signal workspace, the 2D analysis of the Processing canvas, and the image SNR measurement. The chirp, the matched filter and the Signal inputs belong to the signal area (R-SIG); the block's place on the canvas and the link budget's ideal SNR belong to R-PRC and R-LNK.

## Requirements

### 1D point-target analysis

- **R-PTA-01** THE SYSTEM SHALL serve `POST /stages/point_target_analysis`, which compresses the echo of a chirp delayed by `target_delay` by docs/theory/chirp-compression.md eq. (18) and returns the compressed pulse in dB.
- **R-PTA-02** THE SYSTEM SHALL cut a chip of `chip_size` samples (default 32) around the coarse peak of the compressed pulse and interpolate it by `upsample_factor` (default 16) with the FFT zero padding of docs/theory/point-target-analysis.md eq. (1), returning the chip magnitude in dB and its phase in rad.
- **R-PTA-03** THE SYSTEM SHALL return the IRW of the interpolated chip, the width between its -3 dB crossings, in s by docs/theory/point-target-analysis.md eq. (8).
- **R-PTA-04** THE SYSTEM SHALL return the IRW in samples of f_s by docs/theory/point-target-analysis.md eq. (9).
- **R-PTA-05** THE SYSTEM SHALL return the IRW broadening gamma_w over the unweighted 0.886 / B resolution by docs/theory/point-target-analysis.md eq. (10).
- **R-PTA-06** THE SYSTEM SHALL return the PSLR in dB of the interpolated chip by docs/theory/point-target-analysis.md eq. (12), with the main lobe bounded by the first nulls.
- **R-PTA-07** THE SYSTEM SHALL return the ISLR in dB of the interpolated chip by docs/theory/point-target-analysis.md eq. (13), with the main lobe `|t - t_p| <= alpha IRW / 2` and `main_lobe_factor` alpha.
- **R-PTA-08** THE SYSTEM SHALL return the peak position of the interpolated chip, in s, for geometric calibration by docs/theory/point-target-analysis.md eq. (3).
- **R-PTA-09** THE SYSTEM SHALL return the peak magnitude of the interpolated chip for radiometric calibration by docs/theory/point-target-analysis.md eq. (6).
- **R-PTA-10** THE SYSTEM SHALL return the peak phase of the interpolated chip, in rad, by docs/theory/point-target-analysis.md eq. (7).
- **R-PTA-11** IF the interpolated chip holds no -3 dB crossing, or no sidelobe on one side of the main lobe, THEN THE SYSTEM SHALL return 422 from `POST /stages/point_target_analysis`.
- **R-PTA-12** IF a point-target stage request has `chip_size` outside 8 to 128, `upsample_factor` outside 1 to 64, `main_lobe_factor` outside (0, 10] or an unknown `filter_design` THEN THE SYSTEM SHALL return 422.

### Phase error analysis

- **R-PTA-13** THE SYSTEM SHALL serve `POST /stages/phase_error_analysis`, which takes the parameters of `point_target_analysis` and the matched-filter chirp-rate error `chirp_rate_error` (Hz/s).
- **R-PTA-14** THE SYSTEM SHALL return the quadratic phase error QPE, in rad and signed like the chirp-rate error, by docs/theory/chirp-compression.md eq. (19).
- **R-PTA-15** IF abs(QPE) is greater than 2 pi rad THEN THE SYSTEM SHALL reject `POST /stages/phase_error_analysis` with 422.
- **R-PTA-16** THE SYSTEM SHALL compress the echo with the matched filter carrying the phase error of docs/theory/chirp-compression.md eq. (20) and return its chip with the QPE together with the ideal chip.
- **R-PTA-17** THE SYSTEM SHALL return the IRW of the chip with the QPE by docs/theory/point-target-analysis.md eq. (8).
- **R-PTA-18** THE SYSTEM SHALL return the IRW broadening of the chip with the QPE, in percent relative to the IRW with QPE = 0, by docs/theory/point-target-analysis.md eq. (11).
- **R-PTA-19** THE SYSTEM SHALL return the PSLR of the chip with the QPE by docs/theory/point-target-analysis.md eq. (12).
- **R-PTA-20** THE SYSTEM SHALL return the ISLR of the chip with the QPE by docs/theory/point-target-analysis.md eq. (13).
- **R-PTA-21** THE SYSTEM SHALL return the IRW broadening, the PSLR and the ISLR over a sweep of 41 QPE values from 0 to max(0.8 pi, abs(QPE)) rad, signed like the QPE.
- **R-PTA-22** IF a metric cannot be measured inside the chip THEN THE SYSTEM SHALL return null for it in the phase error analysis.

### 2D point-target analysis

- **R-PTA-23** THE SYSTEM SHALL measure every scenario target of a focused time-domain image by searching its coarse peak within +/-32 samples, on each axis, of the position (eta_ca, 2 R_0 / c) of docs/theory/point-target-analysis.md eq. (15).
- **R-PTA-24** THE SYSTEM SHALL demodulate the chip rows by exp(-j 2 pi f_etac eta) of docs/theory/point-target-analysis.md eq. (16) before the FFT interpolation.
- **R-PTA-25** THE SYSTEM SHALL cut a chip of `chip_size` x `chip_size` samples (default 32) around the coarse peak and interpolate it by `upsample_factor` (default 16) on both axes with docs/theory/point-target-analysis.md eq. (2).
- **R-PTA-26** THE SYSTEM SHALL give the chip axes in metres, along-track x = V_r eta and slant range R = c tau / 2 of docs/theory/point-target-analysis.md eq. (17).
- **R-PTA-27** THE SYSTEM SHALL return the peak position of the 2D chip, in m on each axis, by docs/theory/point-target-analysis.md eq. (4).
- **R-PTA-28** THE SYSTEM SHALL return the position error of each target, the peak position minus the expected position in m along track and in range, by docs/theory/point-target-analysis.md eq. (18).
- **R-PTA-29** THE SYSTEM SHALL take the azimuth and range cuts through the peak of docs/theory/point-target-analysis.md eq. (5).
- **R-PTA-30** THE SYSTEM SHALL return the IRW in m of each cut by docs/theory/point-target-analysis.md eq. (8).
- **R-PTA-31** THE SYSTEM SHALL return the PSLR in dB of each cut by docs/theory/point-target-analysis.md eq. (12).
- **R-PTA-32** THE SYSTEM SHALL return the ISLR in dB of each cut by docs/theory/point-target-analysis.md eq. (13).
- **R-PTA-33** THE SYSTEM SHALL return the 2D ISLR in dB, with the main lobe the rectangle that applies the rule of the ISLR with `main_lobe_factor` (default 2.8) on each axis, by docs/theory/point-target-analysis.md eq. (14).
- **R-PTA-34** THE SYSTEM SHALL return the peak magnitude of the 2D chip by docs/theory/point-target-analysis.md eq. (6).
- **R-PTA-35** THE SYSTEM SHALL return the peak phase of the 2D chip, in rad, by docs/theory/point-target-analysis.md eq. (7).
- **R-PTA-36** IF a metric of a target cannot be measured inside its chip THEN THE SYSTEM SHALL return null for it.
- **R-PTA-37** IF the expected position of a target lies outside the image, or its chip does not fit in the image, THEN THE SYSTEM SHALL report an error text for that target and no metrics.

### Image SNR

- **R-PTA-38** WHERE the Raw data block adds receiver noise (`noise` other than `none`) THE SYSTEM SHALL flag its processing data `thermal_noise`.
- **R-PTA-39** WHEN a range compression block (matched filter or correlation) runs THE SYSTEM SHALL set or add to `range_snr_loss`, in dB, the loss L of docs/theory/point-target-analysis.md eq. (21), with a_k = 1 over the pulse samples for the replica filter and over the band bins for the analytic filter.
- **R-PTA-40** WHEN an azimuth compression block (matched filter or correlation) runs THE SYSTEM SHALL set or add to `azimuth_snr_loss`, in dB, the loss L of docs/theory/point-target-analysis.md eq. (21) with the envelope of docs/theory/point-target-analysis.md eq. (22) over the 3 dB Doppler band of the whole azimuth axis.
- **R-PTA-41** THE SYSTEM SHALL keep `range_snr_loss` and `azimuth_snr_loss` at None in processing data that no range or azimuth compression block has processed.
- **R-PTA-42** THE SYSTEM SHALL save `thermal_noise`, `range_snr_loss` and `azimuth_snr_loss` in the `axes.json` of a stored node.
- **R-PTA-43** WHEN a stored node written before these fields is loaded THE SYSTEM SHALL read `thermal_noise` as False and both losses as None.
- **R-PTA-44** WHERE the data carry `thermal_noise` THE SYSTEM SHALL estimate the noise floor of each target by docs/theory/point-target-analysis.md eq. (19) over +/-64 samples per axis around its coarse peak, leaving out the rows and columns within 16 samples of the peak and of the expected cell of every other target.
- **R-PTA-45** WHERE the data carry `thermal_noise` THE SYSTEM SHALL return the measured image SNR of each target, in dB, by docs/theory/point-target-analysis.md eq. (20).
- **R-PTA-46** IF the data carry no `thermal_noise`, no sample is left in the noise box, or the peak power is at most the noise floor, THEN THE SYSTEM SHALL return null for the measured image SNR.
- **R-PTA-47** WHERE receiver noise is on THE SYSTEM SHALL note in the analysis view that PSLR and ISLR include the noise floor.
- **R-PTA-48** WHERE receiver noise is on THE SYSTEM SHALL show an Image SNR card with, per target, the ideal, expected, measured and measured minus expected image SNR in dB.
- **R-PTA-49** THE SYSTEM SHALL compute the expected image SNR of the Image SNR card from the ideal image SNR and the range and azimuth losses by docs/theory/point-target-analysis.md eq. (23).
- **R-PTA-50** IF the measured minus expected image SNR of a target exceeds 3 dB in magnitude THEN THE SYSTEM SHALL show that value in amber.
- **R-PTA-51** IF the data carry no range or no azimuth loss THEN THE SYSTEM SHALL show "—" for the expected image SNR and the gap.
- **R-PTA-52** IF the trajectory is curved and the data do not have `ground` axes THEN THE SYSTEM SHALL report each target of a Point-target analysis with the per-target error "A curved trajectory needs Back-projection with grid = ground.".

### Ground images
- **R-PTA-53** WHERE the data have `ground` axes THE SYSTEM SHALL measure every scenario target around its expected cell (u, v) of its true (x, y), with the chip axes u and v in m and the ground-range and cross-range cuts along the chip's columns and rows.
- **R-PTA-54** WHERE the data have `ground` axes THE SYSTEM SHALL return the position error of each target as the peak position minus the expected position in u and v, in m.
- **R-PTA-55** WHERE the data have `ground` axes on a curved track THE SYSTEM SHALL return as the expected IRW and PSLR of each cut the IRW and PSLR of docs/theory/curved-trajectories.md eq. (22) evaluated on the chip's axis.
- **R-PTA-56** WHERE the data have `ground` axes on the straight track THE SYSTEM SHALL return as the expected resolutions the slant-range resolution divided by cos ψ and the azimuth resolution.

## Assumptions

- The image SNR does not model a cut aperture (a target cut by the flight) or the RCMC interpolation.
- The phase error is a first-order model of a matched filter with chirp rate K + ΔK.
- The ideal image SNR of a target comes from the link budget (R-LNK).

Retired: none
