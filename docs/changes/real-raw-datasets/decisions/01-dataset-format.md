# 01: What on-disk format does a real raw-data set take?

Status: decided: B (2026-11-23)
User's reason: HDF5 is the interchange format other SAR tools expect, useful later. h5py 3.16.0 (HDF5 2.0.0) installs as a wheel on Python 3.14.
Blocks: 02 how a dataset is inserted (drop in a folder vs upload), the converter script, the source block's parameters, the scenario fields a dataset fills

## Context

The user wants a standard every future real data set is converted into, reproducibly, then inserted into the app; ERS-1 is the first. Today no external raw data exists anywhere (`api/src/sar_sim/stages/raw_data.py` only simulates targets). The ERS-1 delivery is two text files of 2048x2048 floats (one echo = 2048 consecutive values) plus a Word note with the parameters (`real_data_ERS1/`). The samples are 5-bit I/Q with the DC removed (32 levels, offsets 15.341 / 15.411). The processing blocks need, per dataset: PRF, f_s, lambda (or f_0), pulse duration T, signed chirp rate K, effective velocity V_r, Doppler centroid f_dc (mapped to squint), slant range of the first sample R_near, antenna length L_a (`api/src/sar_sim/core/scenario.py:77-119`). The API depends only on NumPy/SciPy today (`api/pyproject.toml:8-10`). The data lives on the API machine (remote-server goal).

All options share the same metadata fields; they differ in the container.

```json
{
  "format": "sar-sim-raw/1",
  "id": "ers1-sample",
  "title": "ERS-1 raw scene (course data set)",
  "sensor": "ERS-1",
  "source": "where it came from, license",
  "shape": [2048, 2048],
  "layout": "rows=azimuth pulses, cols=range samples",
  "dtype": "complex64",
  "sha256": "<of the sample array>",
  "radar": {"prf": 1679.902, "sampling_rate": 18.962468e6, "wavelength": 0.056666,
            "pulse_duration": 37.12e-6, "chirp_bandwidth": 15.5083e6, "chirp_sign": 1,
            "near_range": 850931.0, "near_range_ref": "first sample, pulse leading edge",
            "doppler_centroid": 490.51826, "effective_velocity": 7120.7327,
            "antenna_length": 12.0},
  "geometry": {"altitude": null, "look_angle": null},
  "converter": "api/scripts/datasets/convert_ers1_txt.py"
}
```

## Options

### A: Folder with `metadata.json` + `samples.npy`

`<data dir>/datasets/<id>/metadata.json` plus `samples.npy` (complex64, rows = pulses). One converter script per source writes both and the checksum.

- **Pros**: no new dependency; `np.load(mmap_mode="r")` reads in milliseconds and memory-maps chunks for the background worker; the metadata is human-readable and diffable; any tool (MATLAB via a small reader, Python) can produce it.
- **Cons**: two files to keep together; complex64 costs 8 bytes/sample (32 MiB for ERS-1) even when the source is 5-bit.
- **Cost**: S: a loader, a JSON schema (Pydantic), one converter.
- **Risk**: low: a folder missing a file, caught by the loader's validation.

### B: One HDF5 file (`<id>.h5`) with the array and the metadata as attributes

- **Pros**: one self-describing file; chunked + compressed storage; the de facto container for SAR products (NISAR L0B/RSLC, many ESA tools), readable from MATLAB (`h5read`).
- **Cons**: adds `h5py` (C library, wheel size, Docker image); attributes are less pleasant to read/edit than JSON; harder to diff or review in a PR.
- **Cost**: M: new dependency, reader/writer, attribute schema.
- **Risk**: med: HDF5 build/locking quirks in Docker and on network file systems.

### C: Folder with `metadata.json` + raw integer samples (`samples.i8`, interleaved I/Q) + scale/offset in the metadata

Stores the quantised integers as received (ERS-1: int8, 8 MiB) and the loader applies `(x - offset) * scale` into complex64.

- **Pros**: closest to the original data (bit-exact, reproducible); 4x smaller, small enough to commit or ship in the Docker image.
- **Cons**: every source needs its own dtype/offset/interleave description (int8, uint8, int16, block floating point...), so the loader grows a decoding table; a source delivered as floats (like this one, after DC removal) has to be re-quantised, which is only exact when the levels are exact.
- **Cost**: M: decoding table + tests per dtype.
- **Risk**: med: wrong offset/interleave silently gives a garbage image.

## Comparison

| | A | B | C |
| --- | --- | --- | --- |
| Any source can be converted to it | yes (anything ends as complex64) | yes | only integer sources without re-quantising |
| Reproducible (converter + checksum) | yes | yes | yes, bit-exact |
| New dependency | none | h5py | none |
| Load speed / chunked read | mmap, instant | chunked, fast | decode on load |
| ERS-1 size | 32 MiB | ~8-12 MiB compressed | 8 MiB |
| Cost | S | M | M |
| Risk | low | med | med |

## Recommendation

**A**, because it accepts any source with one rule (convert to complex64 + JSON), needs no new dependency and memory-maps straight into the existing chunked background worker. Choose B instead if you plan to exchange files with other SAR tools or MATLAB users who expect HDF5; C only if the datasets must be committed to git.

## How to answer

Reply in chat with a letter (`B`), a combination (`A+C`), or a tweak (`B, but ...`).
