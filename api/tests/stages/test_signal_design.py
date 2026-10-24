import numpy as np
import pytest

from sar_sim.primitives.signal.spectrum import fourier_transform
from sar_sim.stages.signal_design import signal_design

# RADARSAT medium resolution
T = 42e-6
K = 0.41e12
FS = 18.5e6


@pytest.fixture(scope="module")
def result():
    return signal_design(T, K, FS, window="kaiser", kaiser_beta=2.5)


class TestSignalDesign:
    def test_array_lengths(self, result):
        for key in (
            "time",
            "chirp",
            "phase",
            "instantaneous_frequency",
            "window",
            "frequency",
            "spectrum",
            "posp_spectrum",
        ):
            assert result[key].shape == (777,), key
        assert result["num_samples"] == 777

    def test_scalars(self, result):
        assert result["bandwidth"] == pytest.approx(17.22e6, rel=1e-12)
        assert result["time_bandwidth_product"] == pytest.approx(723.24, rel=1e-9)
        assert result["oversampling_ratio"] == pytest.approx(1.0743322, rel=1e-6)
        assert result["resolution_3db"] == pytest.approx(5.145180e-8, rel=1e-6)

    def test_spectrum_is_dft_of_chirp(self, result):
        np.testing.assert_allclose(result["spectrum"], fourier_transform(result["chirp"], FS))

    def test_window_peaks_at_center(self, result):
        assert result["window"][777 // 2] == pytest.approx(1.0)

    def test_unknown_window(self):
        with pytest.raises(ValueError, match="bogus"):
            signal_design(T, K, FS, window="bogus")
