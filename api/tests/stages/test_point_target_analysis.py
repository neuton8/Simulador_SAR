import numpy as np
import pytest

from sar_sim.primitives.signal.axes import time_axis
from sar_sim.primitives.signal.window import kaiser_window
from sar_sim.stages.point_target_analysis import point_target_analysis

# N_p = 240, N_FFT = 512, alpha_os = 1.2, TBP = 200
T = 10e-6
K = 2e12
FS = 24e6


def run(**kwargs):
    return point_target_analysis(T, K, FS, **kwargs)


# window, kwargs, gamma_w, PSLR dB, ISLR dB (None = not asserted)
REPLICA_CASES = [
    ("rectangular", {}, (1.00, 0.01), (-13.3, 0.2), (-10.3, 0.2)),
    ("kaiser", {"kaiser_beta": 2.5}, (1.18, 0.01), (-20.8, 0.3), (-18.7, 0.3)),
    ("hamming", {}, (1.47, 0.02), (-42.3, 0.5), None),
    ("hann", {}, (1.63, 0.02), (-31.5, 0.5), None),
    ("taylor", {"taylor_nbar": 4, "taylor_sidelobe_level": 30.0}, (1.27, 0.02), (-29.7, 0.5), None),
]


class TestReplicaFilter:
    @pytest.mark.parametrize("window, kwargs, gamma, pslr, islr", REPLICA_CASES)
    def test_quality_parameters(self, window, kwargs, gamma, pslr, islr):
        r = run(window=window, **kwargs)
        assert r["irw_broadening"] == pytest.approx(gamma[0], abs=gamma[1])
        assert r["pslr"] == pytest.approx(pslr[0], abs=pslr[1])
        if islr is not None:
            assert r["islr"] == pytest.approx(islr[0], abs=islr[1])

    @pytest.mark.parametrize("window, kwargs, gamma, pslr, islr", REPLICA_CASES)
    def test_peak_phase_is_zero(self, window, kwargs, gamma, pslr, islr):
        assert run(window=window, **kwargs)["peak_phase"] == pytest.approx(0.0, abs=1e-6)

    def test_rectangular_peak_magnitude_is_pulse_duration(self):
        assert run(window="rectangular")["peak_magnitude"] == pytest.approx(T, rel=1e-9)

    def test_kaiser_peak_magnitude_is_window_integral(self):
        expected = np.sum(kaiser_window(time_axis(240, FS), T, 2.5)) / FS
        assert run(window="kaiser")["peak_magnitude"] == pytest.approx(expected, rel=1e-3)

    def test_rectangular_resolution_in_samples(self):
        r = run(window="rectangular")
        assert r["irw_samples"] == pytest.approx(0.886 * r["oversampling_ratio"], rel=0.01)

    def test_target_delay_registers_peak(self):
        delay = 0.3 / FS
        r = run(window="kaiser", target_delay=delay)
        assert abs(r["peak_position"] - delay) <= 0.5 / (16 * FS)

    def test_derived_scalars_and_shapes(self):
        r = run()
        assert r["fft_length"] == 512
        assert r["oversampling_ratio"] == pytest.approx(1.2)
        assert r["time_bandwidth_product"] == pytest.approx(200.0)
        assert r["bandwidth"] == pytest.approx(20e6)
        assert r["compressed"].shape == r["time"].shape == r["matched_filter"].shape == (512,)
        assert r["chip"].shape == r["chip_time"].shape == (32 * 16,)


class TestAnalyticFilter:
    def test_quality_parameters(self):
        r = run(window="kaiser", filter_design="analytic")
        assert r["irw_broadening"] == pytest.approx(1.19, abs=0.01)
        assert r["pslr"] == pytest.approx(-20.6, abs=0.3)
        assert abs(r["peak_position"]) <= 0.5 / (16 * FS)

    @pytest.mark.parametrize("rate, sign", [(2e12, 1), (-2e12, -1)])
    def test_peak_phase_follows_chirp_sign(self, rate, sign):
        r = point_target_analysis(T, rate, FS, filter_design="analytic")
        assert r["peak_phase"] == pytest.approx(sign * np.pi / 4, abs=0.02 * np.pi)


class TestValidation:
    def test_unknown_filter_design(self):
        with pytest.raises(ValueError, match="filter_design"):
            run(filter_design="bogus")

    def test_unknown_window(self):
        with pytest.raises(ValueError, match="bogus"):
            run(window="bogus")
