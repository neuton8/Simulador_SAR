import pytest

import sar_sim.stages.backprojection  # noqa: F401  (registers the block for get_block lookups)
from sar_sim.stages.azimuth_compression import azimuth_compression
from sar_sim.stages.range_compression import range_compression
from sar_sim.stages.raw_data import raw_data_source
from sar_sim.stages.rcmc import rcmc
from sar_sim.stages.squint_correction import squint_correction
from sar_sim.stages.transforms import azimuth_fft, azimuth_ifft, range_fft, range_ifft
from scenes import ANTENNA, CENTRE, CHIRP, PLATFORM, SCENE


@pytest.fixture(scope="session")
def range_doppler_rect():
    """Default scene, one centre target, rectangular range window, after the azimuth FFT."""
    raw = raw_data_source(**SCENE, targets=CENTRE)
    compressed = range_compression(range_fft(raw), CHIRP, window="rectangular")
    return azimuth_fft(range_ifft(compressed), PLATFORM, ANTENNA)


@pytest.fixture(scope="session")
def rcmc_rect(range_doppler_rect):
    return rcmc(range_doppler_rect, PLATFORM, ANTENNA)


@pytest.fixture(scope="session")
def focused_rect(rcmc_rect):
    return azimuth_ifft(azimuth_compression(rcmc_rect, PLATFORM, ANTENNA, window="rectangular"))


@pytest.fixture(scope="session")
def squint_corrected():
    """Default scene, one centre target, range-compressed and squint-corrected."""
    raw = raw_data_source(**SCENE, targets=CENTRE)
    compressed = range_compression(range_fft(raw), CHIRP)
    return squint_correction(compressed, PLATFORM, ANTENNA)


@pytest.fixture(scope="session")
def squint_range_doppler(squint_corrected):
    return azimuth_fft(range_ifft(squint_corrected), PLATFORM, ANTENNA)


@pytest.fixture(scope="session")
def squint_rcmc(squint_range_doppler):
    return rcmc(squint_range_doppler, PLATFORM, ANTENNA)


@pytest.fixture(scope="session")
def squint_focused(squint_rcmc):
    return azimuth_ifft(azimuth_compression(squint_rcmc, PLATFORM, ANTENNA))


@pytest.fixture(scope="session")
def rcmc_time_rect(rcmc_rect):
    """After RCMC, back in azimuth time (the input of the Azimuth correlation)."""
    return azimuth_ifft(rcmc_rect)
