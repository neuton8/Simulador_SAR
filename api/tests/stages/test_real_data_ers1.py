"""S1 and S2 on the real ERS-1 scene. Needs ``ers1.h5`` in the datasets folder (the converter
``scripts/datasets/convert_ers1_txt.py`` writes it); skipped otherwise. No data is in git."""

from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.blocks import AxisState, ProcessingData, get_block
from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.core.scenario import Antenna, Chirp, Platform
from sar_sim.datasets.format import read_meta, read_samples, samples_sha256
from sar_sim.datasets.store import datasets_dir
from sar_sim.pipelines.rda import RDA_BLOCKS
from sar_sim.primitives.geometry.real_data import (
    look_angle_from_range,
    near_range_sample_index,
    pulse_centre_near_range,
    squint_from_doppler_centroid,
)
from sar_sim.stages.real_data import real_data_source

PATH = datasets_dir() / "ers1.h5"
if not PATH.exists():
    pytest.skip(f"{PATH} not found; run the ERS-1 converter first", allow_module_level=True)

pytestmark = pytest.mark.slow

# The data note of the ERS-1 scene.
PRF = 1679.902
SAMPLING_RATE = 18.962468e6
WAVELENGTH = 0.056666
PULSE_DURATION = 37.12e-6
BANDWIDTH = 15.5083e6
NEAR_RANGE = 850931.0
VELOCITY = 7120.7327
DOPPLER_CENTROID = 490.51826
ALTITUDE = 785e3
NUM_SAMPLES = 2048
CHIRP_RATE = BANDWIDTH / PULSE_DURATION


def _scene(chirp_rate=CHIRP_RATE):
    """Platform, antenna and chirp of the scene; the look angle puts R_0 at the mid-swath range."""
    m0 = near_range_sample_index(pulse_centre_near_range(NEAR_RANGE, PULSE_DURATION), SAMPLING_RATE)
    r_mid = SPEED_OF_LIGHT * (m0 + NUM_SAMPLES // 2) / (2 * SAMPLING_RATE)
    platform = Platform(
        altitude=ALTITUDE,
        look_angle=look_angle_from_range(ALTITUDE, r_mid),
        squint=squint_from_doppler_centroid(DOPPLER_CENTROID, VELOCITY, WAVELENGTH),
        velocity=VELOCITY,
        prf=PRF,
    )
    antenna = Antenna(
        carrier_frequency=SPEED_OF_LIGHT / WAVELENGTH, antenna_length=12.0, antenna_height=1.0
    )
    chirp = Chirp(pulse_duration=PULSE_DURATION, chirp_rate=chirp_rate, sampling_rate=SAMPLING_RATE)
    return {
        "platform": platform,
        "antenna": antenna,
        "chirp": chirp,
        "targets": (),
        "trajectory": None,  # straight track
        "sample_limit": None,
    }


def _run(names, data, scene, **params):
    """Apply the blocks ``names`` in order, each with the scenario keys it declares."""
    for name in names:
        meta = get_block(name)
        data = meta.function(
            data, **{key: scene[key] for key in meta.scenario}, **params.get(name, {})
        )
    return data


def _source(scene):
    return real_data_source(dataset="ers1", platform=scene["platform"], chirp=scene["chirp"])


def _spread(magnitude):
    """std / mean of a magnitude image: grows when the scene focuses."""
    return float(magnitude.std() / magnitude.mean())


def _peak_over_mean(data, columns):
    """Mean over the rows of max / mean of |row| inside ``columns``."""
    magnitude = np.abs(data.data[:, columns])
    return float((magnitude.max(axis=1) / magnitude.mean(axis=1)).mean())


def test_checksum_matches_the_samples():
    """S1.3: the sha256 stored by the converter is the samples' sha256."""
    assert read_meta(PATH).sha256 == samples_sha256(read_samples(PATH))


def test_chirp_sign_up_compresses_better():
    """S1.1: range compression with K > 0 peaks higher over the mean than with K < 0."""
    valid = slice(0, NUM_SAMPLES - round(PULSE_DURATION * SAMPLING_RATE))
    peaks = {}
    for sign in (1, -1):
        scene = _scene(sign * CHIRP_RATE)
        raw = _source(scene)
        rows = replace(
            raw,
            data=raw.data[:256],
            azimuth=replace(raw.azimuth, num_time=256, length=256),
        )
        compressed = _run(
            ("range_fft", "range_compression", "range_ifft"),
            rows,
            scene,
            range_compression={"window": "rectangular"},
        )
        peaks[sign] = _peak_over_mean(compressed, valid)
    assert peaks[1] > peaks[-1]


def test_plain_rda_focuses_the_scene():
    """S1.2: the focused image has more contrast (std / mean) than the raw magnitude."""
    scene = _scene()
    raw = _source(scene)
    image = _run(RDA_BLOCKS, raw, scene)
    assert _spread(np.abs(image.data)) > _spread(np.abs(raw.data))


def _overlap(a, b):
    """Magnitudes of two images over the pulses both hold, aligned by azimuth first index."""
    start = max(a.azimuth.first_index, b.azimuth.first_index)
    stop = min(a.azimuth.first_index + a.data.shape[0], b.azimuth.first_index + b.data.shape[0])
    rows_a = slice(start - a.azimuth.first_index, stop - a.azimuth.first_index)
    rows_b = slice(start - b.azimuth.first_index, stop - b.azimuth.first_index)
    return np.abs(a.data[rows_a]), np.abs(b.data[rows_b])


def test_backprojection_matches_rda():
    """S2: back-projection (region full) of 256 range columns focuses and agrees with the RDA."""
    scene = _scene()
    compressed = _run(("range_correlation",), _source(scene), scene)
    columns = slice(600, 856)
    crop = ProcessingData(
        compressed.data[:, columns],
        compressed.azimuth,
        AxisState(
            "time",
            compressed.range.rate,
            compressed.range.first_index + columns.start,
            256,
            256,
        ),
    )
    rda = _run(("azimuth_fft", "rcmc", "azimuth_compression", "azimuth_ifft"), crop, scene)
    bp = _run(("backprojection",), crop, scene, backprojection={"region": "full"})
    bp_magnitude, rda_magnitude = _overlap(bp, rda)
    assert _spread(bp_magnitude) > _spread(np.abs(crop.data))  # S2.1
    assert np.corrcoef(bp_magnitude.ravel(), rda_magnitude.ravel())[0, 1] >= 0.9  # S2.2
