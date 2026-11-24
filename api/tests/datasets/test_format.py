import dataclasses

import h5py
import numpy as np
import pytest

from sar_sim.datasets.format import (
    DatasetError,
    read_meta,
    read_samples,
    samples_sha256,
    write_dataset,
)


def _write(tmp_path, samples, ers_like_meta):
    path = tmp_path / "demo.h5"
    write_dataset(path, samples, ers_like_meta)
    return path


def test_round_trip_samples_and_meta(tmp_path, samples, ers_like_meta):
    """S3.1 part one: write then read gives the same samples and attributes."""
    path = _write(tmp_path, samples, ers_like_meta)
    np.testing.assert_array_equal(read_samples(path), samples)
    assert read_samples(path).dtype == np.complex64
    expected = dataclasses.replace(ers_like_meta, sha256=samples_sha256(samples), shape=(8, 16))
    assert read_meta(path) == expected


def test_read_samples_rows(tmp_path, samples, ers_like_meta):
    path = _write(tmp_path, samples, ers_like_meta)
    np.testing.assert_array_equal(read_samples(path, (2, 5)), samples[2:5])


def test_optional_attributes_default(tmp_path, samples, ers_like_meta):
    meta = dataclasses.replace(ers_like_meta, altitude=None)
    path = _write(tmp_path, samples, meta)
    with h5py.File(path, "r+") as f:
        assert "altitude" not in f.attrs
        del f.attrs["antenna_height"]
    read = read_meta(path)
    assert read.altitude is None
    assert read.antenna_height == 1.0


def test_wrong_format_version(tmp_path, samples, ers_like_meta):
    """S4.1."""
    path = _write(tmp_path, samples, ers_like_meta)
    with h5py.File(path, "r+") as f:
        f.attrs["format"] = "sar-sim-raw/9"
    with pytest.raises(DatasetError) as err:
        read_meta(path)
    assert str(err.value) == "format: expected sar-sim-raw/1, got sar-sim-raw/9"


def test_missing_attribute(tmp_path, samples, ers_like_meta):
    """S4.2."""
    path = _write(tmp_path, samples, ers_like_meta)
    with h5py.File(path, "r+") as f:
        del f.attrs["prf"]
    with pytest.raises(DatasetError) as err:
        read_meta(path)
    assert str(err.value) == "missing attribute: prf"


def test_shape_mismatch(tmp_path, samples, ers_like_meta):
    """S4.3."""
    path = _write(tmp_path, samples, ers_like_meta)
    with h5py.File(path, "r+") as f:
        f.attrs["shape"] = [9, 16]
    with pytest.raises(DatasetError) as err:
        read_meta(path)
    reason = str(err.value)
    assert reason.startswith("shape:")
    assert "9" in reason


def test_checksum_mismatch(tmp_path, samples, ers_like_meta):
    """S4.4."""
    path = _write(tmp_path, samples, ers_like_meta)
    with h5py.File(path, "r+") as f:
        f["samples"][0, 0] = 99 + 0j
    with pytest.raises(DatasetError) as err:
        read_meta(path)
    assert str(err.value) == "sha256: mismatch"
    assert read_meta(path, verify=False).id == "demo"


def test_invalid_chirp_sign_and_reference(tmp_path, samples, ers_like_meta):
    path = _write(tmp_path, samples, ers_like_meta)
    with h5py.File(path, "r+") as f:
        f.attrs["chirp_sign"] = 2
    with pytest.raises(DatasetError, match="chirp_sign: must be"):
        read_meta(path)
    path = _write(tmp_path, samples, ers_like_meta)
    with h5py.File(path, "r+") as f:
        f.attrs["near_range_ref"] = "elsewhere"
    with pytest.raises(DatasetError, match="near_range_ref: must be"):
        read_meta(path)


def test_not_an_hdf5_file(tmp_path):
    path = tmp_path / "x.h5"
    path.write_text("not hdf5")
    with pytest.raises(DatasetError) as err:
        read_meta(path)
    assert str(err.value) == "not an HDF5 file"
