"""S3: a simulated grid written in the standard format and read back by the real_data source."""

from dataclasses import replace

import numpy as np
import pytest

from sar_sim.core.blocks import ProcessingData, get_block
from sar_sim.core.constants import SPEED_OF_LIGHT
from sar_sim.datasets import store
from sar_sim.datasets.format import DatasetMeta, write_dataset
from sar_sim.pipelines.rda import RDA_BLOCKS
from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.stages.raw_data import raw_data_source
from sar_sim.stages.real_data import real_data_source
from scenes import ANTENNA, BROADSIDE, CENTRE, CHIRP

# The tiny scene of the back-projection tests: T = 2 us at f_s = 120 MHz, so T f_s / 2 = 120.
TINY_ANTENNA = replace(ANTENNA, antenna_length=8.0)
TINY_CHIRP = replace(CHIRP, pulse_duration=2e-6, chirp_rate=50e12)
SCENE = {"platform": BROADSIDE, "antenna": TINY_ANTENNA, "chirp": TINY_CHIRP}
HALF_PULSE = round(TINY_CHIRP.pulse_duration * TINY_CHIRP.sampling_rate / 2)  # samples
FLOAT32_EPS = float(np.finfo(np.float32).eps)


@pytest.fixture(autouse=True)
def datasets_root(tmp_path, monkeypatch):
    """Point SAR_SIM_DATASETS_DIR at tmp_path and empty the store cache."""
    monkeypatch.setenv("SAR_SIM_DATASETS_DIR", str(tmp_path))
    store.clear_cache()
    yield tmp_path
    store.clear_cache()


@pytest.fixture(scope="module")
def sim():
    """The simulated raw data of one centred target on the tiny scene."""
    return raw_data_source(**SCENE, targets=CENTRE)


def _meta(name, near_range, near_range_ref, shape):
    """Metadata of the tiny scene; the near range and its reference are the case's."""
    return DatasetMeta(
        id=name,
        title=name,
        sensor="simulated",
        source="raw_data_source",
        license="test only",
        converter="api/tests/stages/test_real_data.py",
        shape=shape,
        sha256="",
        prf=BROADSIDE.prf,
        sampling_rate=TINY_CHIRP.sampling_rate,
        wavelength=wavelength(TINY_ANTENNA.carrier_frequency),
        pulse_duration=TINY_CHIRP.pulse_duration,
        chirp_bandwidth=abs(TINY_CHIRP.chirp_rate) * TINY_CHIRP.pulse_duration,
        chirp_sign=1,
        near_range=near_range,
        near_range_ref=near_range_ref,
        doppler_centroid=0.0,
        effective_velocity=BROADSIDE.velocity,
        antenna_length=TINY_ANTENNA.antenna_length,
        antenna_height=TINY_ANTENNA.antenna_height,
        altitude=BROADSIDE.altitude,
    )


def _real(name, tmp_path, samples, near_range, near_range_ref):
    """Write ``samples`` as data set ``name`` and read it with the real_data source."""
    meta = _meta(name, near_range, near_range_ref, samples.shape)
    write_dataset(tmp_path / f"{name}.h5", samples, meta)
    return real_data_source(dataset=name, platform=BROADSIDE, chirp=TINY_CHIRP)


def _near_range(first_index):
    """Slant range of the sample ``first_index`` of the absolute range-time axis."""
    return SPEED_OF_LIGHT * first_index / (2 * TINY_CHIRP.sampling_rate)


def _rda(data):
    """The plain RDA blocks (``RDA_BLOCKS`` order) of the tiny scene."""
    scene = {**SCENE, "targets": CENTRE}
    for name in RDA_BLOCKS:
        meta = get_block(name)
        data = meta.function(data, **{key: scene[key] for key in meta.scenario})
    return data


def _from_pulse_zero(data):
    """The same data with its azimuth axis starting at pulse 0, as a real data set does."""
    return replace(data, azimuth=replace(data.azimuth, first_index=0))


def _peak(data):
    """(row, absolute range sample) of the magnitude peak."""
    row, col = np.unravel_index(np.argmax(np.abs(data.data)), data.data.shape)
    return int(row), data.range.first_index + int(col)


def test_samples_and_axes_round_trip(tmp_path, sim):
    """S3.1: samples equal and the axes are the simulated ones (azimuth starts at 0)."""
    real = _real("sim", tmp_path, sim.data, _near_range(sim.range.first_index), "pulse_centre")
    tolerance = FLOAT32_EPS * float(np.abs(sim.data).max())
    np.testing.assert_allclose(real.data, sim.data, rtol=0, atol=tolerance)
    assert real.data.dtype == np.complex64
    for name in ("rate", "first_index", "num_time", "length", "domain"):
        assert getattr(real.range, name) == getattr(sim.range, name)
    assert real.azimuth.rate == sim.azimuth.rate
    assert real.azimuth.num_time == sim.azimuth.num_time
    assert real.azimuth.first_index == 0


def test_rda_equals_the_simulated_source(tmp_path, sim):
    """S3.2: the plain RDA of the stored grid equals the RDA of the simulated one."""
    real = _real("sim", tmp_path, sim.data, _near_range(sim.range.first_index), "pulse_centre")
    a = np.abs(_rda(_from_pulse_zero(sim)).data)
    b = np.abs(_rda(real).data)
    assert b.shape == a.shape
    assert np.abs(a - b).max() <= 1e-4 * a.max()


def test_window_start_reference_lands_in_the_same_cell(tmp_path, sim):
    """S3.3: the echo delayed by T/2 (window-start reference) focuses in the same cell as S3.2.

    The file is d = T f_s / 2 columns wider, so the delayed echo is not clipped.
    """
    delayed = np.zeros((sim.data.shape[0], sim.data.shape[1] + HALF_PULSE), dtype=np.complex64)
    delayed[:, HALF_PULSE:] = sim.data
    real = _real("delayed", tmp_path, delayed, _near_range(sim.range.first_index), "window_start")
    assert real.range.first_index == sim.range.first_index - HALF_PULSE
    assert _peak(_rda(real)) == _peak(_rda(_from_pulse_zero(sim)))


def test_mismatched_prf_and_sampling_rate_are_refused(tmp_path, sim):
    _real("sim", tmp_path, sim.data, _near_range(sim.range.first_index), "pulse_centre")
    with pytest.raises(ValueError, match="prf"):
        real_data_source(
            dataset="sim",
            platform=replace(BROADSIDE, prf=BROADSIDE.prf * 1.01),
            chirp=TINY_CHIRP,
        )
    with pytest.raises(ValueError, match="sampling_rate"):
        real_data_source(
            dataset="sim",
            platform=BROADSIDE,
            chirp=replace(TINY_CHIRP, sampling_rate=TINY_CHIRP.sampling_rate * 1.01),
        )


def test_unknown_dataset_is_refused():
    with pytest.raises(ValueError, match="unknown dataset: nope"):
        real_data_source(dataset="nope", platform=BROADSIDE, chirp=TINY_CHIRP)


def test_output_rows_give_a_chunk_of_the_whole_matrix(tmp_path, sim):
    real = _real("sim", tmp_path, sim.data, _near_range(sim.range.first_index), "pulse_centre")
    chunk = real_data_source(
        dataset="sim", platform=BROADSIDE, chirp=TINY_CHIRP, output_rows=(10, 30)
    )
    assert chunk.row_offset == 10
    np.testing.assert_array_equal(chunk.data, real.data[10:30])
    assert chunk.azimuth == real.azimuth
    assert chunk.range == real.range
    with pytest.raises(ValueError, match="output_rows"):
        real_data_source(dataset="sim", platform=BROADSIDE, chirp=TINY_CHIRP, output_rows=(30, 10))


@pytest.mark.slow
def test_backprojection_equals_the_simulated_source(tmp_path, sim):
    """S3.4: back-projection (region full) of a 256-pulse crop gives the same image."""
    first = sim.data.shape[0] // 2 - 128
    crop = sim.data[first : first + 256]
    axis = replace(
        sim.azimuth, first_index=sim.azimuth.first_index + first, num_time=256, length=256
    )
    simulated = ProcessingData(crop, axis, sim.range)
    expected_row = -axis.first_index  # the target's closest approach is pulse 0 of the flight
    real = _real("crop", tmp_path, crop, _near_range(sim.range.first_index), "pulse_centre")

    def image(data):
        compressed = get_block("range_correlation").function(data, TINY_CHIRP, window="rectangular")
        return get_block("backprojection").function(
            compressed, BROADSIDE, TINY_ANTENNA, CENTRE, window="rectangular", region="full"
        )

    a = np.abs(image(_from_pulse_zero(simulated)).data)
    b = np.abs(image(real).data)
    assert np.abs(a - b).max() <= 1e-4 * a.max()
    row, col = np.unravel_index(np.argmax(a), a.shape)
    assert abs(int(row) - expected_row) <= 1
    assert (int(row), int(col)) == tuple(int(i) for i in np.unravel_index(np.argmax(b), b.shape))
