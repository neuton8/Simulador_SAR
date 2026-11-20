import numpy as np
import pytest
import scipy.fft

from sar_sim.core.catalog import load_catalog
from sar_sim.core.pipelines import get_pipeline, list_pipelines
from sar_sim.primitives.echo.sampling import sample_index
from sar_sim.primitives.geometry.acquisition import ground_range, two_way_delay
from sar_sim.primitives.geometry.targets import (
    target_closest_range,
    target_position,
    zero_doppler_time,
)
from sar_sim.stages.backprojection import backprojection
from sar_sim.stages.range_correlation import range_correlation
from sar_sim.stages.raw_data import raw_data_source
from scenes import ANTENNA, CENTRE, CHIRP, PLATFORM, SCENE

FFT_NAMES = (
    "fft",
    "ifft",
    "fft2",
    "ifft2",
    "fftn",
    "ifftn",
    "rfft",
    "irfft",
    "rfft2",
    "irfft2",
    "rfftn",
    "irfftn",
)


def test_catalog():
    load_catalog()
    assert [p.name for p in list_pipelines()] == ["backprojection", "rda", "rda_squint", "rda_time"]
    assert tuple(get_pipeline("backprojection").blocks) == ("range_correlation", "backprojection")


def _target_cell(data):
    x, y = (
        float(v)
        for v in target_position(0.0, 0.0, ground_range(PLATFORM.altitude, PLATFORM.look_angle))[:2]
    )
    r0 = target_closest_range(PLATFORM.altitude, y)
    eta = zero_doppler_time(x, PLATFORM.velocity)
    row = round(float(sample_index(eta, data.azimuth.first_index, data.azimuth.rate)))
    col = round(float(sample_index(two_way_delay(r0), data.range.first_index, data.range.rate)))
    return row, col


@pytest.mark.slow
def test_no_fft(monkeypatch):
    raw = raw_data_source(**SCENE, targets=CENTRE)

    def forbidden(*args, **kwargs):
        raise AssertionError("FFT called")

    for module in (np.fft, scipy.fft):
        for name in FFT_NAMES:
            if hasattr(module, name):
                monkeypatch.setattr(module, name, forbidden)
    compressed = range_correlation(raw, CHIRP, window="rectangular")
    image = backprojection(
        compressed, PLATFORM, ANTENNA, CENTRE, window="rectangular", region="targets"
    )
    peak = np.unravel_index(np.argmax(np.abs(image.data)), image.data.shape)
    assert tuple(int(i) for i in peak) == _target_cell(image)
