# Focusing algorithms (R-FOC)

The processing blocks and pipelines that focus the raw data: the Range-Doppler algorithm and its transforms, RCMC and azimuth matched filter, the squint correction and the Squinted RDA, the time-domain correlation blocks and the Time-domain RDA, back-projection and the benchmark script. The canvas that hosts the blocks belongs to the processing canvas area; the SNR loss they record belongs to the point-target analysis area.

## Requirements

### Range-Doppler blocks and pipeline

- **R-FOC-01** THE SYSTEM SHALL provide the blocks `range_fft`, `range_ifft`, `azimuth_fft`, `azimuth_ifft`, `range_compression`, `rcmc` and `azimuth_compression` for the Range-Doppler algorithm.
- **R-FOC-02** THE SYSTEM SHALL title the blocks `range_compression` and `azimuth_compression` "Range matched filter" and "Azimuth matched filter".
- **R-FOC-03** THE SYSTEM SHALL register the pipeline `rda`, titled "Range-Doppler algorithm", as the blocks `range_fft`, `range_compression`, `range_ifft`, `azimuth_fft`, `rcmc`, `azimuth_compression` and `azimuth_ifft`, accepting and producing range time and azimuth time, with RCMC by sinc interpolation and no secondary range compression.
- **R-FOC-04** THE SYSTEM SHALL declare Range FFT as accepting range time and producing range frequency, Range IFFT the reverse, Azimuth FFT as accepting azimuth time and producing azimuth frequency and Azimuth IFFT the reverse, each leaving the other axis unchanged.

### Axis transforms

- **R-FOC-05** WHERE zero padding is on, which is the default, THE SYSTEM SHALL pad every line of the Range FFT and of the Azimuth FFT with zeros at its end to the length N of docs/theory/rda.md eq. (1).
- **R-FOC-06** THE SYSTEM SHALL transform each axis of a matrix with the centred transform of docs/theory/rda.md eq. (2), placing t = 0 at index floor(N/2) of the padded line and rolling the output by -k_c so that bin k_c sits at the middle of the axis.
- **R-FOC-07** THE SYSTEM SHALL undo the roll and keep the first n samples of each line in the inverse transform of docs/theory/rda.md eq. (3).
- **R-FOC-08** THE SYSTEM SHALL place frequency bin k of a transformed axis at the frequency f_k of docs/theory/rda.md eq. (5).
- **R-FOC-09** THE SYSTEM SHALL centre the Azimuth FFT on the Doppler centroid, with the centre bin k_c of docs/theory/rda.md eq. (4).
- **R-FOC-10** WHERE the data are squint-corrected THE SYSTEM SHALL centre the Azimuth FFT on 0 Hz.

### RCMC

- **R-FOC-11** THE SYSTEM SHALL compute the range cell migration of RCMC from docs/theory/rda.md eq. (6) on the absolute Doppler axis.
- **R-FOC-12** THE SYSTEM SHALL shift each range line by the number of samples of docs/theory/rda.md eq. (7).
- **R-FOC-13** THE SYSTEM SHALL interpolate the shifted range lines with the kernel of docs/theory/rda.md eq. (8): 8 taps tapered by a Kaiser window of beta 2.5, normalised to unit gain and tabulated every 1/256 sample, with samples outside the range gate counted as zero.
- **R-FOC-14** THE SYSTEM SHALL take the closest-approach range R_0 of each range column as c tau / 2 of the column when `reference_range` is `per_bin`, the default, and as one scene-centre range for every column when it is `scene_centre`.
- **R-FOC-15** WHERE the data are squint-corrected THE SYSTEM SHALL compute the migration of RCMC from docs/theory/squint-correction.md eq. (4), the exact residual migration, with the instantaneous squint angle of docs/theory/squint-correction.md eq. (5).

### Azimuth compression

- **R-FOC-16** THE SYSTEM SHALL multiply each range bin in the range-Doppler domain by the azimuth matched filter of docs/theory/rda.md eq. (9), with the window over the Doppler band f_etac +/- Delta f_dop / 2.
- **R-FOC-17** THE SYSTEM SHALL take the azimuth FM rate K_a of the azimuth matched filter at the R_0 of each range bin when `reference_range` is `per_bin`, the default, and at the scene centre for every bin when it is `scene_centre`.
- **R-FOC-18** WHERE the data are squint-corrected THE SYSTEM SHALL use the azimuth matched filter of docs/theory/squint-correction.md eq. (6), the exact filter of the corrected geometry.

### Squint correction

- **R-FOC-19** THE SYSTEM SHALL provide the block `squint_correction`, titled "Squint correction", accepting range frequency and azimuth time.
- **R-FOC-20** THE SYSTEM SHALL multiply the range-compressed spectrum by the phase of docs/theory/squint-correction.md eq. (1), with the reference time of docs/theory/squint-correction.md eq. (2).
- **R-FOC-21** THE SYSTEM SHALL flag the output of the Squint correction as `squint_corrected`, its linear range walk removed and its Doppler centroid moved to 0 Hz.
- **R-FOC-22** WHERE the data are squint-corrected THE SYSTEM SHALL map the slant range R of each range column to the closest-approach range R_0 of docs/theory/squint-correction.md eq. (7).
- **R-FOC-23** WHERE the data are squint-corrected THE SYSTEM SHALL focus each target at its beam-centre crossing (x_w, R_w) of docs/theory/squint-correction.md eq. (3), the image being skewed by x sin(theta_rc) in range.
- **R-FOC-24** THE SYSTEM SHALL register the pipeline `rda_squint`, titled "Squinted RDA", as the pipeline `rda` with the block `squint_correction` inserted after `range_compression`.
- **R-FOC-25** IF the input of the Squint correction is already squint-corrected THEN THE SYSTEM SHALL end the node in `error`.

### Time-domain compression

- **R-FOC-26** THE SYSTEM SHALL provide the block `range_correlation`, titled "Range correlation", accepting range time and any azimuth domain and processing the matrix by rows.
- **R-FOC-27** THE SYSTEM SHALL compress each range line in Range correlation by the direct correlation of docs/theory/time-domain-compression.md eq. (1) with the windowed chirp replica, instead of the FFT, filter product and IFFT of the frequency path.
- **R-FOC-28** THE SYSTEM SHALL take the lags of a replica from docs/theory/time-domain-compression.md eq. (3).
- **R-FOC-29** WHERE the frequency path uses the default zero padding THE SYSTEM SHALL make Range correlation equal to the inverse transform of the spectrum times the conjugate spectrum of the windowed replica of docs/theory/time-domain-compression.md eq. (2).
- **R-FOC-30** THE SYSTEM SHALL provide the block `azimuth_correlation`, titled "Azimuth correlation", accepting range time and azimuth time, after RCMC and the Azimuth IFFT, and processing the matrix by columns.
- **R-FOC-31** THE SYSTEM SHALL compress each range column in Azimuth correlation by the direct correlation of docs/theory/time-domain-compression.md eq. (1) with its azimuth replica.
- **R-FOC-32** THE SYSTEM SHALL span the azimuth replica over the interval of docs/theory/time-domain-compression.md eq. (4) at the PRF.
- **R-FOC-33** WHERE `replica` is `parabolic`, the default, THE SYSTEM SHALL use the azimuth replica of docs/theory/time-domain-compression.md eq. (5), which reproduces the Azimuth matched filter.
- **R-FOC-34** WHERE `replica` is `hyperbolic` THE SYSTEM SHALL use the azimuth replica of docs/theory/time-domain-compression.md eq. (6), the exact range history.
- **R-FOC-35** THE SYSTEM SHALL take the closest-approach range of the azimuth replica of each range column per bin when `reference_range` is `per_bin`, the default, and at the scene centre when it is `scene_centre`.
- **R-FOC-36** IF the input of Azimuth correlation is squint-corrected THEN THE SYSTEM SHALL end the node in `error` with a message and mark the nodes below it `blocked`.
- **R-FOC-37** THE SYSTEM SHALL register the pipeline `rda_time`, titled "Time-domain RDA", as the blocks `range_correlation`, `azimuth_fft`, `rcmc`, `azimuth_ifft` and `azimuth_correlation`.

### Back-projection

- **R-FOC-38** THE SYSTEM SHALL provide the block `backprojection`, titled "Back-projection", in the azimuth category, taking range-compressed data with range time and azimuth time.
- **R-FOC-39** THE SYSTEM SHALL compute each pixel (eta_a, R_0 = c tau / 2) as the sum of docs/theory/backprojection.md eq. (3) over the pulses of its exposure T_a around the beam-centre crossing eta_c, with the window of the Azimuth matched filter.
- **R-FOC-40** THE SYSTEM SHALL read each pulse of the Back-projection at the exact range R_n of docs/theory/backprojection.md eq. (1).
- **R-FOC-41** THE SYSTEM SHALL read each pulse of the Back-projection at the delay 2 R_n / c with the 8-tap Kaiser sinc kernel of docs/theory/rda.md eq. (8), as in docs/theory/backprojection.md eq. (2).
- **R-FOC-42** THE SYSTEM SHALL refer the phase of the Back-projection to R_0 cos(theta_rc), so that the image has no range phase ramp.
- **R-FOC-43** THE SYSTEM SHALL start the azimuth axis of the Back-projection image the number of rows of docs/theory/backprojection.md eq. (4) after the input's, so that squinted targets focus inside the image without squint correction.
- **R-FOC-44** IF the input of Back-projection is squint-corrected THEN THE SYSTEM SHALL end the node in `error`.
- **R-FOC-45** THE SYSTEM SHALL take the parameters `window`, `region`, `patch_size`, `interpolation_taps` and `interpolation_beta` on Back-projection, the last two being 8 and 2.5 by default.
- **R-FOC-46** WHERE `region` is `targets`, the default, THE SYSTEM SHALL sum a `patch_size` x `patch_size` patch of pixels around each target's expected cell, 128 x 128 by default, and leave every other pixel zero.
- **R-FOC-47** WHERE `region` is `full` THE SYSTEM SHALL sum every pixel.
- **R-FOC-48** THE SYSTEM SHALL register the pipeline `backprojection`, titled "Back-projection", as the blocks `range_correlation` and `backprojection`, with no FFT in the chain.
- **R-FOC-49** IF `patch_size` is outside 16 to 512, `interpolation_taps` is odd or outside 2 to 16, or `interpolation_beta` is outside 0 to 20 THEN THE SYSTEM SHALL reject the request with 422.
- **R-FOC-50** THE SYSTEM SHALL offer the pipelines `rda_time` and `backprojection` in the palette only and leave the default graph unchanged.

### Benchmark

- **R-FOC-51** THE SYSTEM SHALL provide the script `api/scripts/benchmark_processors.py`, which times the RDA, the Time-domain RDA, Back-projection with `region` `targets` and Back-projection with `region` `full` as the sum of their block calls, with Raw data in its own column.
- **R-FOC-52** THE SYSTEM SHALL run the benchmark on the default scene and on 256, 512, 1024, 2048 and 4096 pulses, with a manual flight centred on the aperture.
- **R-FOC-53** THE SYSTEM SHALL compute every benchmark run in full and report the median of 3 repeats.
- **R-FOC-54** THE SYSTEM SHALL write the benchmark results, with the host and the CPU, to `docs/benchmarks/processors.md` and `docs/benchmarks/processors.csv`.
- **R-FOC-55** WHERE the benchmark runs with `--quick` THE SYSTEM SHALL run 256 and 512 pulses once and write only `tmp/benchmarks/processors-quick.csv`.

### Curved trajectories
- **R-FOC-56** WHERE the trajectory is curved THE SYSTEM SHALL run RCMC, Azimuth matched filter, Squint correction, Azimuth correlation and Back-projection with a straight-equivalent platform (velocity `V_r`, squint 0, look angle `atan(r_c / h_mid)` with `h_mid` the altitude at the middle of the arc) and mark their result with the warning "Assumes a straight track; on a circular or helical trajectory the result shows the model mismatch."

## Assumptions

- Motion compensation is deferred: the tilt of the raw data is nominal range cell migration, corrected by RCMC.
- The default scene is the scene of the course handout (table 2) that the default scenario holds.
- The SNR loss that the correlation blocks, Azimuth matched filter and Back-projection record on the data belongs to the point-target analysis area.

Retired: none
