import numpy as np
import pytest

from sar_sim.stages.phase_error_analysis import phase_error_analysis
from sar_sim.stages.point_target_analysis import point_target_analysis

T = 10e-6
K = 2e12
FS = 24e6


def run(**kwargs):
    return phase_error_analysis(T, K, FS, **kwargs)


class TestOperatingPoint:
    def test_zero_error_equals_ideal(self):
        r = run(chirp_rate_error=0.0)
        ideal = point_target_analysis(T, K, FS)
        assert r["qpe"] == 0.0
        assert r["irw"] == pytest.approx(ideal["irw"], rel=1e-12)
        assert r["irw_broadening_percent"] == pytest.approx(0.0, abs=1e-9)
        np.testing.assert_allclose(r["chip"], r["ideal_chip"], atol=1e-12)

    def test_positive_error(self):
        r = run(chirp_rate_error=2e10)
        assert r["qpe"] == pytest.approx(0.5 * np.pi, rel=1e-12)
        assert r["irw_broadening_percent"] == pytest.approx(8.46, abs=0.2)
        assert r["pslr"] == pytest.approx(-22.2, abs=0.3)
        assert r["islr"] == pytest.approx(-15.5, abs=0.3)
        ratio = np.abs(r["chip"]).max() / np.abs(r["ideal_chip"]).max()
        assert ratio == pytest.approx(0.920, abs=0.01)

    def test_negative_error(self):
        r = run(chirp_rate_error=-2e10)
        assert r["qpe"] == pytest.approx(-0.5 * np.pi, rel=1e-12)
        assert r["irw_broadening_percent"] == pytest.approx(7.51, abs=0.2)


class TestSweep:
    def test_axis_and_broadening(self):
        r = run(chirp_rate_error=2e10)
        q = r["sweep_qpe"]
        b = np.array(r["sweep_irw_broadening_percent"], dtype=float)
        assert len(q) == 41
        assert q[0] == 0.0
        assert q[-1] == pytest.approx(0.8 * np.pi)
        assert np.all(np.diff(b) >= -1e-9)
        assert b[10] == pytest.approx(1.26, abs=0.1)
        assert b[20] == pytest.approx(5.14, abs=0.2)
        assert b[40] == pytest.approx(28.9, abs=0.5)

    def test_pslr_jump_when_sidelobe_merges(self):
        r = run(chirp_rate_error=2e10)
        assert r["sweep_pslr"][20] < r["sweep_pslr"][10] - 3

    @pytest.mark.parametrize("dk", [2e10, -2e10])
    def test_operating_point_on_curve(self, dk):
        r = run(chirp_rate_error=dk)
        assert r["sweep_irw_broadening_percent"][25] == pytest.approx(
            r["irw_broadening_percent"], abs=1e-9
        )
        if dk < 0:
            assert np.all(r["sweep_qpe"] <= 0)

    def test_sweep_extends_to_large_qpe(self):
        r = run(chirp_rate_error=4.8e10)
        assert r["qpe"] == pytest.approx(1.2 * np.pi, rel=1e-9)
        assert r["sweep_qpe"][-1] == pytest.approx(1.2 * np.pi, rel=1e-9)


class TestUnmeasurable:
    def test_metrics_become_none(self):
        r = phase_error_analysis(T, K, 80e6, window="hamming", chip_size=16, chirp_rate_error=2e10)
        assert r["pslr"] is None
        assert r["sweep_pslr"][0] is not None
        assert None in r["sweep_pslr"]
