"""Convert the ERS-1 course raw scene (two text files) into a ``sar-sim-raw/1`` HDF5 data set.

The source is ``raw_data_ers1_real.txt`` and ``raw_data_ers1_imag.txt``: 2048 x 2048 floats each
(5-bit I/Q with the DC removed), one echo per row of 2048 consecutive samples. The radar values
are those of the data note that comes with it:

    PRF 1679.902 Hz, f_s 18.9624680 MHz, wavelength 0.056666 m, pulse duration 37.12 us,
    chirp bandwidth 15.5083 MHz, V 7120.7327 m/s, Doppler centroid 490.51826 Hz,
    slant range of the first sample 850931 m (receive-window start), antenna length 12 m.

The altitude (785 km) and the antenna height (1 m, ERS-1 W_a) are not in the note. The chirp sign
+1 (an up chirp) was checked on the data: range compression with K > 0 peaks higher over the mean
than with K < 0. The near range is a window-start value; the real_data block moves it by cT/4 to
the simulator's pulse-centre convention.

Run::

    cd api && uv run python scripts/datasets/convert_ers1_txt.py \\
        --real ../real_data_ERS1/raw_data_ers1_real.txt \\
        --imag ../real_data_ERS1/raw_data_ers1_imag.txt [--out <dir>]

``--out`` defaults to the datasets folder (``SAR_SIM_DATASETS_DIR``, else ``data/datasets``).
The script prints the path and the sha256 of the samples.
"""

import argparse
import sys
from pathlib import Path

import numpy as np

from sar_sim.datasets.format import DatasetMeta, samples_sha256, write_dataset
from sar_sim.datasets.store import datasets_dir

SIZE = 2048  # pulses and samples per pulse
CONVERTER = "api/scripts/datasets/convert_ers1_txt.py"
META = DatasetMeta(
    id="ers1",
    title="ERS-1 raw scene (course data set)",
    sensor="ERS-1",
    source="ESA ERS-1 raw data distributed as a course data set (raw_data_ers1_real/imag.txt)",
    license="not redistributable; not part of this repository",
    converter=CONVERTER,
    shape=(SIZE, SIZE),
    sha256="",
    prf=1679.902,
    sampling_rate=18.9624680e6,
    wavelength=0.0566660,
    pulse_duration=37.12e-6,
    chirp_bandwidth=1.55083e7,
    chirp_sign=1,
    near_range=850931.0,
    near_range_ref="window_start",
    doppler_centroid=490.51826,
    effective_velocity=7120.7327,
    antenna_length=12.0,
    antenna_height=1.0,
    altitude=785e3,
)


def _load(path: Path) -> np.ndarray:
    """The SIZE x SIZE float32 matrix of a text file; SystemExit(1) if it holds another count."""
    values = np.loadtxt(path, dtype=np.float32)
    if values.size != SIZE * SIZE:
        raise SystemExit(f"{path}: expected {SIZE * SIZE} values, found {values.size}.")
    return values.reshape(SIZE, SIZE)


def main(argv: list[str] | None = None) -> int:
    """Convert the two text files; returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--real", type=Path, required=True, help="text file of the I samples")
    parser.add_argument("--imag", type=Path, required=True, help="text file of the Q samples")
    parser.add_argument("--out", type=Path, default=None, help="output folder (datasets folder)")
    args = parser.parse_args(argv)
    samples = (_load(args.real) + 1j * _load(args.imag)).astype(np.complex64)
    out = args.out if args.out is not None else datasets_dir()
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{META.id}.h5"
    write_dataset(path, samples, META)
    print(path)
    print(f"sha256 of the samples: {samples_sha256(samples)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
