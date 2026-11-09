import math

import pytest

from sar_sim.stages.azimuth_compression import azimuth_compression
from sar_sim.stages.range_compression import range_compression
from sar_sim.stages.raw_data import raw_data_source
from sar_sim.stages.rcmc import rcmc
from sar_sim.stages.squint_correction import squint_correction
from sar_sim.stages.transforms import azimuth_fft, azimuth_ifft, range_fft, range_ifft

AIRCRAFT = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
    antenna_height=0.24,
    prf=600.0,
    pulse_duration=10e-6,
    chirp_rate=10e12,
    sampling_rate=120e6,
)
GEOMETRY = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
    antenna_length=1.0,
)
SQUINT_GEOMETRY = dict(
    altitude=10e3,
    look_angle=math.radians(70.5),
    squint=math.radians(1.0),
    velocity=250.0,
    carrier_frequency=9.4e9,
)


@pytest.fixture(scope="session")
def range_doppler_rect():
    """Default scene, one centre target, rectangular range window, after the azimuth FFT."""
    raw = raw_data_source(**AIRCRAFT, targets=[(0.0, 0.0, 1.0)])
    compressed = range_compression(range_fft(raw), 10e-6, 10e12, 120e6, window="rectangular")
    return azimuth_fft(range_ifft(compressed), math.radians(1.0), 250.0, 9.4e9)


@pytest.fixture(scope="session")
def rcmc_rect(range_doppler_rect):
    return rcmc(range_doppler_rect, 10e3, math.radians(70.5), 250.0, 9.4e9)


@pytest.fixture(scope="session")
def focused_rect(rcmc_rect):
    return azimuth_ifft(azimuth_compression(rcmc_rect, **GEOMETRY, window="rectangular"))


@pytest.fixture(scope="session")
def squint_corrected():
    """Default scene, one centre target, range-compressed and squint-corrected."""
    raw = raw_data_source(**AIRCRAFT, targets=[(0.0, 0.0, 1.0)])
    compressed = range_compression(range_fft(raw), 10e-6, 10e12, 120e6)
    return squint_correction(compressed, **SQUINT_GEOMETRY)


@pytest.fixture(scope="session")
def squint_range_doppler(squint_corrected):
    return azimuth_fft(range_ifft(squint_corrected), math.radians(1.0), 250.0, 9.4e9)


@pytest.fixture(scope="session")
def squint_rcmc(squint_range_doppler):
    return rcmc(
        squint_range_doppler, 10e3, math.radians(70.5), 250.0, 9.4e9, squint=math.radians(1.0)
    )


@pytest.fixture(scope="session")
def squint_focused(squint_rcmc):
    return azimuth_ifft(azimuth_compression(squint_rcmc, **GEOMETRY))


@pytest.fixture(scope="session")
def rcmc_time_rect(rcmc_rect):
    """After RCMC, back in azimuth time (the input of the Azimuth correlation)."""
    return azimuth_ifft(rcmc_rect)
