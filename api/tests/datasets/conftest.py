import numpy as np
import pytest

from sar_sim.datasets import store
from sar_sim.datasets.format import DatasetMeta


@pytest.fixture
def ers_like_meta() -> DatasetMeta:
    """ERS-1 values of the data note on a tiny 8 x 16 grid (shape and sha256 are placeholders)."""
    return DatasetMeta(
        id="demo",
        title="Demo data set",
        sensor="ERS-1",
        source="synthetic test samples",
        license="test only",
        converter="api/tests/datasets/conftest.py",
        shape=(8, 16),
        sha256="",
        prf=1679.902,
        sampling_rate=18.962468e6,
        wavelength=0.056666,
        pulse_duration=37.12e-6,
        chirp_bandwidth=15.5083e6,
        chirp_sign=1,
        near_range=850931.0,
        near_range_ref="window_start",
        doppler_centroid=490.51826,
        effective_velocity=7120.7327,
        antenna_length=12.0,
        antenna_height=1.0,
        altitude=785e3,
    )


@pytest.fixture
def samples() -> np.ndarray:
    return (np.arange(128).reshape(8, 16) * (1 + 1j)).astype(np.complex64)


@pytest.fixture
def datasets_root(tmp_path, monkeypatch):
    """Point SAR_SIM_DATASETS_DIR at tmp_path and empty the store cache (``store.clear_cache``)."""
    monkeypatch.setenv("SAR_SIM_DATASETS_DIR", str(tmp_path))
    store.clear_cache()
    yield tmp_path
    store.clear_cache()
