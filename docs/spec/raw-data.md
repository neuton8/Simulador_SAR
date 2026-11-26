# Raw data (R-RAW)

The Raw data source block: the echo model, the pulse and range-sample grids, the effect of the flight interval on them, the limits, the receiver noise, the azimuth presum, the `raw_data_grid` sizing and the content of the node's details panel. The amplitude of each target belongs to Link budget, the cap values to Background processing, the flight map to Targets and flight, and the canvas display to Processing canvas.

## Requirements

### Matrix and echo model

- **R-RAW-01** THE SYSTEM SHALL simulate the demodulated baseband echo `s_0(tau, eta)` of the point targets over one flight as a complex64 matrix whose rows are pulses (slow time) and whose columns are range samples (fast time).
- **R-RAW-02** WHERE the trajectory is straight or absent THE SYSTEM SHALL model a flat Earth, a straight track and one squint for all targets.
- **R-RAW-03** THE SYSTEM SHALL simulate stop-and-go: the platform moves between pulses and is frozen during each round trip.
- **R-RAW-04** THE SYSTEM SHALL give each target the closest-approach range `R_0` of docs/theory/raw-echo.md eq. (1).
- **R-RAW-05** THE SYSTEM SHALL give each target the zero-Doppler time `eta_ca` of docs/theory/raw-echo.md eq. (2), in absolute time with `eta' = 0` at `x = 0`.
- **R-RAW-06** THE SYSTEM SHALL evaluate the range history of each target as in docs/theory/raw-echo.md eq. (3), with `eta = eta' - eta_ca`.
- **R-RAW-07** THE SYSTEM SHALL build each range line of a target as in docs/theory/raw-echo.md eq. (4): the transmitted chirp delayed by `2R/c` and evaluated at the exact sample times so that fractional delays are exact, times the carrier phase, the amplitude (R-LNK-02 or R-LNK-04) and the two-way beam weight `w`.
- **R-RAW-08** THE SYSTEM SHALL sum the echoes of all targets to form the scene.

### Grids

- **R-RAW-09** THE SYSTEM SHALL take as the azimuth main-lobe interval of each target the interval of docs/theory/raw-echo.md eq. (5).
- **R-RAW-10** WHERE the flight is Auto THE SYSTEM SHALL place the pulses at `n/PRF` over the union of the targets' main-lobe intervals, as in docs/theory/raw-echo.md eq. (6).
- **R-RAW-11** THE SYSTEM SHALL place the range samples at `m/f_s` from the earliest echo start to the latest echo end, as in docs/theory/raw-echo.md eq. (8), so that the gate fits the targets.
- **R-RAW-12** WHERE the flight is manual `[x_a, x_b]` THE SYSTEM SHALL record the pulses of docs/theory/raw-echo.md eq. (7).
- **R-RAW-13** WHERE the flight is manual THE SYSTEM SHALL simulate each target on the pulses of its main lobe inside the flight, so that a target cut by the flight keeps only part of its synthetic aperture.
- **R-RAW-14** WHERE the flight is manual THE SYSTEM SHALL report for each target its `aperture_fraction` of docs/theory/raw-echo.md eq. (9).
- **R-RAW-15** WHERE the flight is manual THE SYSTEM SHALL fit the range gate to the recorded echoes.
- **R-RAW-16** IF the zero-Doppler position of a target is outside the flight THEN THE SYSTEM SHALL simulate it so that it focuses outside the image.

### Limits

- **R-RAW-17** IF a target is illuminated by no pulse, the echoes span more range samples than the receive window holds (`N_max`) or there are more than 16 targets THEN THE SYSTEM SHALL return 422.
- **R-RAW-18** IF a flight has no `start` or no `stop`, has `flight_stop <= flight_start`, holds no pulse, or leaves a target with no lit pulse inside it THEN THE SYSTEM SHALL return 422.
- **R-RAW-19** THE SYSTEM SHALL apply the live cap and the background cap (R-BG) to the matrix that the Raw data block outputs, after the optional presum.
- **R-RAW-20** IF the matrix the Raw data block outputs is over the cap THEN THE SYSTEM SHALL return 422 with an error that names the smallest presum factor that fits.
- **R-RAW-21** IF the matrix is over the cap and the flight is manual THEN THE SYSTEM SHALL say in the hint to shorten the flight.
- **R-RAW-22** IF the matrix is over the cap and the flight is Auto THEN THE SYSTEM SHALL say in the hint to move the targets closer together.
- **R-RAW-23** IF the presum factor k is above 1 and the full-rate grid it streams holds more samples than the presum input limit (R-BG) THEN THE SYSTEM SHALL return 422 with a hint to lower the PRF and to shorten the flight (manual) or move the targets closer together (Auto).
- **R-RAW-24** IF the presum factor leaves no pulse of the grid THEN THE SYSTEM SHALL return 422.

### Receiver noise

- **R-RAW-25** THE SYSTEM SHALL take the Raw data block's `noise` as `none` (the API default) or `gaussian`, and add thermal noise in the radar-equation radiometry only.
- **R-RAW-26** THE SYSTEM SHALL default the web to `gaussian` noise with `noise_seed` 1.
- **R-RAW-27** IF a request has `noise` other than `none` in the `normalized` radiometry THEN THE SYSTEM SHALL return 422.
- **R-RAW-28** IF `noise_seed` is outside [0, 2^32 - 1] THEN THE SYSTEM SHALL return 422.
- **R-RAW-29** THE SYSTEM SHALL draw for each pulse `n` `L = next_fast_len(N_r)` white complex samples of unit power as in docs/theory/raw-echo.md eq. (10), from a generator seeded by `(noise_seed, n)` with `n` the absolute pulse index.
- **R-RAW-30** THE SYSTEM SHALL give a pulse the same noise in live runs, background chunks, sub-grids and presum windows.
- **R-RAW-31** THE SYSTEM SHALL band-limit the noise with the ideal receiver filter of docs/theory/raw-echo.md eq. (11), which keeps `|f| <= B/2` with `B = |K| T`.
- **R-RAW-32** THE SYSTEM SHALL truncate the filtered noise to the gate and scale it as in docs/theory/raw-echo.md eq. (12), so that every sample has power `N` and one pulse has `SNR_in = P_r/N`.
- **R-RAW-33** THE SYSTEM SHALL filter the noise only and leave the echo unchanged.
- **R-RAW-34** THE SYSTEM SHALL add the noise at full rate before the presum, so that a presum `k` leaves the noise power of docs/theory/azimuth-presum.md eq. (5) and the image SNR unchanged.
- **R-RAW-35** WHERE receiver noise is on THE SYSTEM SHALL flag the output as thermal noise for the Image SNR of the Point-target analysis.
- **R-RAW-36** THE SYSTEM SHALL offer a "Receiver noise" select with Complex Gaussian (thermal) and Off.
- **R-RAW-37** THE SYSTEM SHALL offer a seed field with a "New realization" button that draws a random seed.
- **R-RAW-38** WHILE the amplitude model is normalized THE SYSTEM SHALL disable the receiver-noise fields under an amber note and send `none` in the request.
- **R-RAW-39** WHEN a stored scenario or preset has no receiver-noise fields THE SYSTEM SHALL use the default `gaussian` noise with seed 1.

### Azimuth presum

- **R-RAW-40** THE SYSTEM SHALL take the presum factor `k` of the Raw data block from 1 to 16, with default 1, and never choose it automatically.
- **R-RAW-41** WHERE `k` is above 1 THE SYSTEM SHALL simulate the pulses in chunks of about 2^22 samples and never store the full-rate matrix.
- **R-RAW-42** WHERE `k` is above 1 THE SYSTEM SHALL low-pass filter the pulses in slow time around `f_etac` (0 Hz on a curved trajectory) with the Kaiser-windowed sinc of docs/theory/azimuth-presum.md eq. (1): `2Dk + 1` taps, `D` = 16, `beta` = 8, unit gain at `f_etac` and cut-off `PRF/(2k)`, and apply it as in docs/theory/azimuth-presum.md eq. (3).
- **R-RAW-43** THE SYSTEM SHALL keep the filter response within 1e-4 of 1 up to `0.8 PRF/(2k)` from `f_etac`, at -6 dB at `PRF/(2k)` and below -80 dB from `1.3 PRF/(2k)`, as in docs/theory/azimuth-presum.md eq. (1).
- **R-RAW-44** WHERE `k` is above 1 THE SYSTEM SHALL keep the pulses `kq` of docs/theory/azimuth-presum.md eq. (2), with `q` from `ceil(n_0/k)`.
- **R-RAW-45** WHERE `k` is above 1 THE SYSTEM SHALL output the matrix at the rate `PRF/k` of docs/theory/azimuth-presum.md eq. (4).

### Sizing and sub-grids

- **R-RAW-46** WHEN `POST /stages/raw_data_grid` is called THE SYSTEM SHALL size the matrix and run the checks without computing a sample, and return the pulses and range samples of the matrix, `sample_limit` (the live cap), the flight used and the auto one, and each target as in `/processing/run`.
- **R-RAW-47** IF the scenario of `POST /stages/raw_data_grid` is invalid THEN THE SYSTEM SHALL return 422.
- **R-RAW-48** THE SYSTEM SHALL evaluate any sub-grid of pulses and range columns `start + stride j` of the raw matrix, the whole matrix by default, which is what the Raw data block uses.

### Block help and details

- **R-RAW-49** THE SYSTEM SHALL give the Raw data block a step-by-step "?" of twelve steps, whose tenth, after "One target's echo", is the amplitude (unitless or radar equation) and whose twelfth is the receiver noise, plus a thirteenth, the presum.
- **R-RAW-50** WHERE the amplitude model is the radar equation THE SYSTEM SHALL list in the node's details each target's `sigma` (dBsm), `P_r`, `SNR_in` and image SNR, and `A_0` where it is normalized.
- **R-RAW-51** THE SYSTEM SHALL show in the node's details a Receiver noise line with the distribution, `N` and the seed.
- **R-RAW-52** THE SYSTEM SHALL list in the node's details each target's ground range, `R_0`, `eta_ca`, `eta_c`, elevation weight, main-lobe interval (platform x) and aperture fraction.
- **R-RAW-53** THE SYSTEM SHALL show in the node's details the raw grid `Na x Nr`, the PRF, the PRF after the presum, the sampling rate, the number of targets and the beam pattern.

### Curved trajectories
- **R-RAW-54** WHERE the trajectory is `circular` or `helical` THE SYSTEM SHALL place the platform at pulse n at the position of docs/theory/curved-trajectories.md eq. (2), with the track angle of docs/theory/curved-trajectories.md eq. (1) and the altitude of docs/theory/curved-trajectories.md eq. (3), around the scene centre (0, G).
- **R-RAW-55** WHERE the trajectory is `helical` THE SYSTEM SHALL climb at the vertical speed of docs/theory/curved-trajectories.md eq. (4) from the pitch `P` (m per turn).
- **R-RAW-56** WHERE the trajectory is curved THE SYSTEM SHALL fire the pulses `n/PRF` of docs/theory/curved-trajectories.md eq. (5) over the arc span and simulate every target on every pulse.
- **R-RAW-57** WHERE the trajectory is curved THE SYSTEM SHALL evaluate the range history of each target as in docs/theory/curved-trajectories.md eq. (6), including its height `z`.
- **R-RAW-58** WHERE the trajectory is curved THE SYSTEM SHALL steer the beam at the scene centre as in docs/theory/curved-trajectories.md eq. (7) and weight each pulse of a target by the two-way pattern at the beam angles of docs/theory/curved-trajectories.md eq. (9).
- **R-RAW-59** IF the trajectory is curved and a target lies farther from the scene centre than the placement radius of docs/theory/curved-trajectories.md eq. (19) THEN THE SYSTEM SHALL return 422 with a message that names the placement radius in m.
- **R-RAW-60** IF a trajectory has a radius outside [10, 1e6] m, a start angle outside [-2π, 2π] rad, an arc span outside (0, 20π] rad, a pitch outside (0, 1e4] m, a pitch with a kind other than `helical`, or the kind `helical` without a pitch THEN THE SYSTEM SHALL return 422.
- **R-RAW-61** IF a target's height `z` satisfies |z| ≥ h − 10 m for the platform altitude h of any pulse THEN THE SYSTEM SHALL return 422.
- **R-RAW-62** WHERE the trajectory is curved THE SYSTEM SHALL return from `raw_data_grid` the placement radius of docs/theory/curved-trajectories.md eq. (19) in m and the Doppler bandwidth of docs/theory/curved-trajectories.md eq. (20) in Hz, and null for both on a straight track.
- **R-RAW-63** WHERE the trajectory is curved THE SYSTEM SHALL return `prf_below_doppler_bandwidth` true when the PRF is below the Doppler bandwidth of docs/theory/curved-trajectories.md eq. (20) and false otherwise, and null on a straight track.
- **R-RAW-64** WHERE the trajectory is curved THE SYSTEM SHALL ignore the flight interval and return null for `flight_start`, `flight_stop`, `auto_flight_start`, `auto_flight_stop` and each target's `zero_doppler_time`, `beam_center_time`, `illumination_start` and `illumination_end`, with `aperture_fraction` 1 and `closest_range` the smallest range over the arc.
- **R-RAW-65** IF the trajectory is straight and a target lies outside the footprint's near or far ground range THEN THE SYSTEM SHALL return 422.

## Assumptions

- The user keeps `PRF/k` above the Doppler bandwidth, about `0.886 * 2 V_r/L_a` of docs/theory/azimuth-presum.md eq. (6) (443 Hz in the default scene), so that the presum does not alias; the system does not check it.
- With stop-and-go, the platform's motion during a round trip is neglected; at the default scene it is a constant azimuth shift well below the azimuth resolution.

Retired: none
