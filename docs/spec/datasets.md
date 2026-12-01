# Real data sets (R-DAT)

Real raw data sets stored as `sar-sim-raw/1` HDF5 files on the API machine: the folder, the file format and its validation, `GET /datasets`, the `real_data` source block, the picker on the Processing canvas, the dataset lock and the ERS-1 converter. The processing blocks that run on the data belong to Processing canvas and Focusing algorithms.

## Requirements

### Folder and listing

- **R-DAT-01** THE SYSTEM SHALL read the data sets from the datasets folder of the API machine: `SAR_SIM_DATASETS_DIR`, by default `<repo>/data/datasets`.
- **R-DAT-02** WHEN the user runs `docker compose up` THE SYSTEM SHALL mount `./data/datasets` read-only at `/datasets` and set `SAR_SIM_DATASETS_DIR` to `/datasets` for the API.
- **R-DAT-03** THE SYSTEM SHALL store a data set as one file `<id>.h5` whose id matches `^[a-z0-9][a-z0-9-]{0,63}$`.
- **R-DAT-04** WHEN `GET /datasets` is called THE SYSTEM SHALL list every `*.h5` file of the datasets folder sorted by id, and an empty list when the folder does not exist.
- **R-DAT-05** THE SYSTEM SHALL list a valid data set with `valid` true, its id, title, sensor, source, license, shape (pulses x samples), `prf` (Hz), `sampling_rate` (Hz), `near_range` (m) with its `near_range_ref`, `doppler_centroid` (Hz) and the scenario it implies in SI units and radians.
- **R-DAT-06** THE SYSTEM SHALL list an invalid file with `valid` false and the reason.
- **R-DAT-07** THE SYSTEM SHALL cache the validation of a file by its path, modification time and size, so that a file is hashed once until it changes.

### File format `sar-sim-raw/1`

- **R-DAT-08** THE SYSTEM SHALL read the samples from the dataset `/samples`, a complex64 matrix whose rows are the azimuth pulses and whose columns are the range samples.
- **R-DAT-09** THE SYSTEM SHALL write `/samples` in chunks of `min(64, num_pulses)` rows with gzip level 4 and shuffle.
- **R-DAT-10** THE SYSTEM SHALL require the root attributes `format`, `title`, `sensor`, `source`, `license`, `converter`, `shape`, `sha256`, `prf`, `sampling_rate`, `wavelength`, `pulse_duration`, `chirp_bandwidth`, `chirp_sign`, `near_range`, `near_range_ref`, `doppler_centroid`, `effective_velocity` and `antenna_length`.
- **R-DAT-11** THE SYSTEM SHALL read `prf`, `sampling_rate`, `chirp_bandwidth` and `doppler_centroid` in Hz, `wavelength`, `near_range` and `antenna_length` in m, `pulse_duration` in s and `effective_velocity` in m/s.
- **R-DAT-12** THE SYSTEM SHALL accept the optional attributes `antenna_height` (m, default 1.0 m) and `altitude` (m).
- **R-DAT-13** THE SYSTEM SHALL take `format` as exactly `sar-sim-raw/1` and `chirp_sign` as +1 for an up chirp or -1 for a down chirp.
- **R-DAT-14** THE SYSTEM SHALL take `near_range` as the slant range of column 0 and `near_range_ref` as `window_start` (the echo of a target at range R starts at 2R/c) or `pulse_centre` (the echo is centred on 2R/c, the simulator's convention).
- **R-DAT-15** THE SYSTEM SHALL take `sha256` as the hex sha256 of the samples as contiguous little-endian complex64 bytes.
- **R-DAT-16** THE SYSTEM SHALL write a data set file to `<path>.tmp` and rename it, so that a reader never sees a partial file.

### Validation

- **R-DAT-17** IF `format` is not `sar-sim-raw/1` THEN THE SYSTEM SHALL mark the file invalid with the reason `format: expected sar-sim-raw/1, got <x>`.
- **R-DAT-18** IF a required attribute or `/samples` is missing THEN THE SYSTEM SHALL mark the file invalid with the reason `missing attribute: <name>`.
- **R-DAT-19** IF the `shape` attribute differs from the shape of `/samples` THEN THE SYSTEM SHALL mark the file invalid with the reason `shape: attribute <a> != samples <b>`.
- **R-DAT-20** IF the sha256 of the samples differs from the `sha256` attribute THEN THE SYSTEM SHALL mark the file invalid with the reason `sha256: mismatch`.
- **R-DAT-21** IF `chirp_sign` is not +1 or -1 THEN THE SYSTEM SHALL mark the file invalid with the reason `chirp_sign: must be +1 or -1`.
- **R-DAT-22** IF `near_range_ref` is neither `window_start` nor `pulse_centre` THEN THE SYSTEM SHALL mark the file invalid with the reason `near_range_ref: must be window_start or pulse_centre`.
- **R-DAT-23** IF the file is not an HDF5 file THEN THE SYSTEM SHALL mark it invalid with the reason `not an HDF5 file`.
- **R-DAT-24** IF the Doppler centroid implies a squint above 45 degrees, or the altitude is not below the mid-swath range, THEN THE SYSTEM SHALL mark the file invalid with a reason that starts with `scenario:`.

### Scenario implied by a data set

- **R-DAT-25** THE SYSTEM SHALL give the scenario of a data set the PRF, the sampling rate and the pulse duration of the file, the carrier frequency `c / wavelength`, the chirp rate `chirp_sign * chirp_bandwidth / pulse_duration`, the velocity `effective_velocity`, the antenna length and the antenna height.
- **R-DAT-26** THE SYSTEM SHALL give the scenario of a data set the squint that gives its Doppler centroid, from docs/theory/real-data-geometry.md eq. (3).
- **R-DAT-27** THE SYSTEM SHALL place the first range sample under the pulse-centre convention, moving a `window_start` near range by cT/4 with docs/theory/real-data-geometry.md eq. (1) and taking the index of column 0 from docs/theory/real-data-geometry.md eq. (2).
- **R-DAT-28** WHERE a data set has an `altitude` THE SYSTEM SHALL set the look angle of its scenario from docs/theory/real-data-geometry.md eq. (4), taking the mid-swath range from docs/theory/real-data-geometry.md eq. (5), so that the closest-approach range equals the mid-swath range.
- **R-DAT-29** WHERE a data set has no `altitude` THE SYSTEM SHALL set the look angle of its scenario to 20 degrees and the altitude from docs/theory/real-data-geometry.md eq. (6).

### Real data source block

- **R-DAT-30** THE SYSTEM SHALL offer a `real_data` source block (title "Real data") that reads the stored data set named by its `dataset` id, which matches `^[a-z0-9][a-z0-9-]{0,63}$`.
- **R-DAT-31** THE SYSTEM SHALL return the samples of the data set as a complex64 matrix, rows azimuth pulses and columns range samples, both axes in the time domain.
- **R-DAT-32** THE SYSTEM SHALL start the azimuth axis of a real source at pulse 0, sampled at the PRF.
- **R-DAT-33** THE SYSTEM SHALL start the range axis of a real source at the index of column 0 of R-DAT-27, sampled at the data set's sampling rate.
- **R-DAT-34** WHEN a background job runs a real source THE SYSTEM SHALL read the data set in chunks of rows `[a, b)` of `[0, num_pulses]`.
- **R-DAT-35** IF the scenario's PRF or sampling rate differs from the data set's by more than 1e-9 relative THEN THE SYSTEM SHALL return 422 with `prf <x> Hz differs from the dataset <id>'s <y> Hz.` or `sampling_rate <x> Hz differs from the dataset <id>'s <y> Hz.`.
- **R-DAT-36** IF a processing request names an unknown data set THEN THE SYSTEM SHALL return 422 with `unknown dataset: <id>`.
- **R-DAT-37** IF a processing request names an invalid data set THEN THE SYSTEM SHALL return 422 with `invalid dataset <id>: <reason>`.
- **R-DAT-38** IF the graph of a real source holds a Point-target analysis node THEN THE SYSTEM SHALL return 422 with "point-target analysis needs simulated targets; remove it with a real data source.".
- **R-DAT-39** IF the graph of a real source holds a Back-projection node with region `targets` THEN THE SYSTEM SHALL return 422 with "Back-projection region targets needs simulated targets; use region full with a real data source.".
- **R-DAT-40** WHEN the source is a real data set THE SYSTEM SHALL return its id as `dataset` in the run result, no `targets`, no `noise_power` and the raw grid size of the data set's shape.
- **R-DAT-41** THE SYSTEM SHALL ignore the scenario's targets and apply no presum for a real source.
- **R-DAT-42** IF a data set holds more samples than `background_limit` THEN THE SYSTEM SHALL refuse it with "The data set would hold <pulses> x <samples> samples; the limit is <n>.".

### Source picker and dataset lock

- **R-DAT-43** THE SYSTEM SHALL offer on the source node of the Processing canvas a Source select with "Simulated" and the data sets of `GET /datasets`, an invalid one disabled and labelled with its reason.
- **R-DAT-44** IF no data set is listed THEN THE SYSTEM SHALL show "No dataset on the API machine: copy a converted .h5 file into its datasets folder.".
- **R-DAT-45** WHEN the user picks a data set THE SYSTEM SHALL apply its scenario like a preset (Signal, Scene and Antenna in UI units, ideal antenna) and replace the graph with the default real graph, Real data then the RDA group and no Point-target analysis, or change only the dataset of a graph that already reads one.
- **R-DAT-46** WHEN the user picks the first data set THE SYSTEM SHALL keep the Signal, Scene, Antenna and trajectory of before in a backup and set the trajectory to straight.
- **R-DAT-47** WHEN the user picks "Simulated" THE SYSTEM SHALL restore the backed-up Signal, Scene, Antenna and trajectory and the default simulated graph.
- **R-DAT-48** WHILE a data set is the source THE SYSTEM SHALL lock the PRF, the altitude, the look angle and the sampling rate fields, each with the badge "from dataset <sensor>".
- **R-DAT-49** WHILE a data set is the source THE SYSTEM SHALL keep the velocity, the pulse duration, the chirp rate and its sign, the squint, the carrier and the antenna length editable.
- **R-DAT-50** THE SYSTEM SHALL show on the details of a Real data node the sensor, source, license, shape, PRF, sampling rate, near range with its reference and Doppler centroid of the data set, or a message when the data set is not found or not valid.
- **R-DAT-51** WHILE a data set is the source THE SYSTEM SHALL show the Point-target analysis block disabled in the palette with the reason "point-target analysis needs simulated targets", and give a new Back-projection node the region `full`.
- **R-DAT-52** WHEN the user resets the graph while a data set is the source THE SYSTEM SHALL replace it with the default real graph for that data set.
- **R-DAT-53** WHILE a background job runs THE SYSTEM SHALL disable the Source select.

### ERS-1 converter

- **R-DAT-54** WHEN the user runs `cd api && uv run python scripts/datasets/convert_ers1_txt.py --real <I text file> --imag <Q text file> [--out <folder>]` THE SYSTEM SHALL write `ers1.h5` into `--out`, by default the datasets folder, and print its path and the sha256 of the samples.
- **R-DAT-55** IF a text file of the converter does not hold 2048 x 2048 values THEN THE SYSTEM SHALL exit with `<path>: expected 4194304 values, found <n>.`.
- **R-DAT-56** THE SYSTEM SHALL write `ers1.h5` with the PRF 1679.902 Hz, the sampling rate 18.962468 MHz, the wavelength 0.056666 m, the pulse duration 37.12 us, the chirp bandwidth 15.5083 MHz, the chirp sign +1, the effective velocity 7120.7327 m/s, the Doppler centroid 490.51826 Hz, the near range 850931 m (`window_start`), the antenna length 12 m, the antenna height 1 m and the altitude 785 km.

## Assumptions

- The Doppler centroid of the data note is used as it is; the simulator does not estimate it from the data.
- A real data set has no absolute along-track origin, so its azimuth axis starts at pulse 0.
- The ERS-1 samples are 5-bit I/Q with the DC removed; the chirp sign +1 was checked on the data.
- The altitude (785 km) and the antenna height (1 m) of ERS-1 are not in the data note.

Retired: none
