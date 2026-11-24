"""The ``sar-sim-raw/1`` HDF5 format: one file per data set, samples plus radar attributes."""

import dataclasses
import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import h5py
import numpy as np

FORMAT = "sar-sim-raw/1"
DATASET_ID = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
NearRangeRef = Literal["window_start", "pulse_centre"]


@dataclass(frozen=True)
class DatasetMeta:
    """Attributes of a data set file (see ``docs`` / README for the meaning of each)."""

    id: str
    title: str
    sensor: str
    source: str
    license: str
    converter: str
    shape: tuple[int, int]
    sha256: str
    prf: float
    sampling_rate: float
    wavelength: float
    pulse_duration: float
    chirp_bandwidth: float
    chirp_sign: int
    near_range: float
    near_range_ref: NearRangeRef
    doppler_centroid: float
    effective_velocity: float
    antenna_length: float
    antenna_height: float = 1.0
    altitude: float | None = None


class DatasetError(ValueError):
    """A file that is not a valid sar-sim-raw/1 dataset; str() is the reason."""


_STR_ATTRS = ("title", "sensor", "source", "license", "converter")
_FLOAT_ATTRS = (
    "prf",
    "sampling_rate",
    "wavelength",
    "pulse_duration",
    "chirp_bandwidth",
    "near_range",
    "doppler_centroid",
    "effective_velocity",
    "antenna_length",
)
_REQUIRED = (
    "format",
    *_STR_ATTRS,
    "shape",
    "sha256",
    "prf",
    "sampling_rate",
    "wavelength",
    "pulse_duration",
    "chirp_bandwidth",
    "chirp_sign",
    "near_range",
    "near_range_ref",
    "doppler_centroid",
    "effective_velocity",
    "antenna_length",
)


def samples_sha256(samples: np.ndarray) -> str:
    """Hex sha256 of the samples as contiguous little-endian complex64 bytes."""
    return hashlib.sha256(np.ascontiguousarray(samples, dtype="<c8").tobytes()).hexdigest()


def write_dataset(path: Path, samples: np.ndarray, meta: DatasetMeta) -> None:
    """Write /samples and the attributes; meta.sha256 and meta.shape are recomputed from samples.

    The file is written to ``<path>.tmp`` and renamed, so a reader never sees a partial file.

    Raises
    ------
    ValueError
        If ``samples`` is not 2-D, the id does not match ``DATASET_ID`` or ``path``'s stem,
        or ``chirp_sign`` / ``near_range_ref`` have a value outside the format.
    """
    samples = np.asarray(samples)
    if samples.ndim != 2:
        raise ValueError(f"samples must be 2-D (pulses, samples), got shape {samples.shape}.")
    if not DATASET_ID.match(meta.id) or meta.id != path.stem:
        raise ValueError(f"id {meta.id!r} must match {DATASET_ID.pattern} and the file stem.")
    if meta.chirp_sign not in (1, -1):
        raise ValueError("chirp_sign: must be +1 or -1")
    if meta.near_range_ref not in ("window_start", "pulse_centre"):
        raise ValueError("near_range_ref: must be window_start or pulse_centre")
    data = np.ascontiguousarray(samples, dtype=np.complex64)
    meta = dataclasses.replace(
        meta, shape=(int(data.shape[0]), int(data.shape[1])), sha256=samples_sha256(data)
    )
    tmp = path.with_name(path.name + ".tmp")
    with h5py.File(tmp, "w") as f:
        f.create_dataset(
            "samples",
            data=data,
            chunks=(min(64, data.shape[0]), data.shape[1]),
            compression="gzip",
            compression_opts=4,
            shuffle=True,
        )
        f.attrs["format"] = FORMAT
        for name in _STR_ATTRS:
            f.attrs[name] = getattr(meta, name)
        f.attrs["shape"] = np.array(meta.shape, dtype=np.int64)
        f.attrs["sha256"] = meta.sha256
        for name in _FLOAT_ATTRS:
            f.attrs[name] = float(getattr(meta, name))
        f.attrs["chirp_sign"] = int(meta.chirp_sign)
        f.attrs["near_range_ref"] = meta.near_range_ref
        f.attrs["antenna_height"] = float(meta.antenna_height)
        if meta.altitude is not None:
            f.attrs["altitude"] = float(meta.altitude)
    os.replace(tmp, path)


def _text(value: object) -> str:
    """An HDF5 string attribute as ``str`` (h5py may return bytes)."""
    return value.decode() if isinstance(value, bytes) else str(value)


def _open(path: Path) -> h5py.File:
    """Open ``path`` read-only; DatasetError("not an HDF5 file") when h5py cannot."""
    try:
        return h5py.File(path, "r")
    except OSError as exc:
        raise DatasetError("not an HDF5 file") from exc


def read_meta(path: Path, verify: bool = True) -> DatasetMeta:
    """Attributes of the file (raises DatasetError with the Conventions reason strings).

    ``verify=True`` also checks the sha256 of the samples.
    """
    with _open(path) as f:
        attrs = f.attrs
        for name in _REQUIRED:
            if name not in attrs:
                raise DatasetError(f"missing attribute: {name}")
        version = _text(attrs["format"])
        if version != FORMAT:
            raise DatasetError(f"format: expected {FORMAT}, got {version}")
        if "samples" not in f:
            raise DatasetError("missing attribute: samples")
        samples = f["samples"]
        shape = tuple(int(n) for n in attrs["shape"])
        if shape != tuple(samples.shape):
            raise DatasetError(f"shape: attribute {list(shape)} != samples {tuple(samples.shape)}")
        chirp_sign = int(attrs["chirp_sign"])
        if chirp_sign not in (1, -1):
            raise DatasetError("chirp_sign: must be +1 or -1")
        near_range_ref = _text(attrs["near_range_ref"])
        if near_range_ref not in ("window_start", "pulse_centre"):
            raise DatasetError("near_range_ref: must be window_start or pulse_centre")
        if verify and samples_sha256(samples[...]) != _text(attrs["sha256"]):
            raise DatasetError("sha256: mismatch")
        return DatasetMeta(
            id=path.stem,
            shape=(shape[0], shape[1]),
            sha256=_text(attrs["sha256"]),
            chirp_sign=chirp_sign,
            near_range_ref=near_range_ref,  # type: ignore[arg-type]
            antenna_height=float(attrs["antenna_height"]) if "antenna_height" in attrs else 1.0,
            altitude=float(attrs["altitude"]) if "altitude" in attrs else None,
            **{name: _text(attrs[name]) for name in _STR_ATTRS},
            **{name: float(attrs[name]) for name in _FLOAT_ATTRS},
        )


def read_samples(path: Path, rows: tuple[int, int] | None = None) -> np.ndarray:
    """Complex64 rows [a, b) of /samples (all when None).

    Raises
    ------
    DatasetError
        If the file is not HDF5 or has no ``/samples``.
    """
    with _open(path) as f:
        if "samples" not in f:
            raise DatasetError("missing attribute: samples")
        dataset = f["samples"]
        block = dataset[...] if rows is None else dataset[rows[0] : rows[1]]
        return np.asarray(block, dtype=np.complex64)
