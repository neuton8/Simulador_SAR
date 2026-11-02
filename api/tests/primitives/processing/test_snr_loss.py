import numpy as np
import pytest

from sar_sim.primitives.processing.snr_loss import matched_filter_snr_loss
from sar_sim.primitives.signal.axes import time_axis
from sar_sim.primitives.signal.window import evaluate_window

FS = 120e6
T = 10e-6


def _support_weights(window: str) -> np.ndarray:
    """Weights of ``window`` over the 1200 pulse samples of a 2464-sample line."""
    t = time_axis(2464, FS)
    support = (t >= -T / 2) & (t < T / 2)
    return evaluate_window(window, t, T)[support]


class TestMatchedFilterSnrLoss:
    def test_ideal_is_zero(self):
        assert matched_filter_snr_loss(np.ones(8), np.ones(8)) == pytest.approx(0.0, abs=1e-12)

    def test_single_active_weight(self):
        # envelope 1, weights [1, 0]: 1^2 / (2 * 1) = 0.5, so -3.0103 dB
        assert matched_filter_snr_loss(np.ones(2), np.array([1.0, 0.0])) == pytest.approx(
            -3.0103, abs=1e-4
        )

    def test_envelope_equals_weights(self):
        # a = w = [1, 0.5]: 1.25^2 / (2 * 1.25) = 0.625, so -2.0412 dB
        w = np.array([1.0, 0.5])
        assert matched_filter_snr_loss(w, w) == pytest.approx(-2.0412, abs=1e-4)

    def test_kaiser_range_window(self):
        assert matched_filter_snr_loss(np.ones(1200), _support_weights("kaiser")) == pytest.approx(
            -0.364613, abs=1e-5
        )

    def test_hann_is_the_textbook_loss(self):
        assert matched_filter_snr_loss(np.ones(1200), _support_weights("hann")) == pytest.approx(
            -1.760913, abs=1e-5
        )

    def test_never_positive_for_envelope_at_most_one(self):
        rng = np.random.default_rng(0)
        for _ in range(100):
            a = rng.uniform(0.01, 1.0, 50)
            w = rng.uniform(0.01, 1.0, 50)
            assert matched_filter_snr_loss(a, w) <= 1e-12

    def test_metadata(self):
        meta = matched_filter_snr_loss.__primitive__
        assert meta.group == "processing"
        assert meta.equation.strip()
        assert meta.symbols


class TestValidation:
    def test_shapes_differ(self):
        with pytest.raises(ValueError, match="same shape"):
            matched_filter_snr_loss(np.ones(3), np.ones(4))

    def test_2d_input(self):
        with pytest.raises(ValueError, match="1D"):
            matched_filter_snr_loss(np.ones((2, 2)), np.ones((2, 2)))

    def test_empty(self):
        with pytest.raises(ValueError, match="at least one"):
            matched_filter_snr_loss(np.array([]), np.array([]))

    def test_negative_weight(self):
        with pytest.raises(ValueError, match="weights"):
            matched_filter_snr_loss(np.ones(2), np.array([1.0, -0.1]))

    def test_negative_envelope(self):
        with pytest.raises(ValueError, match="envelope"):
            matched_filter_snr_loss(np.array([1.0, -0.1]), np.ones(2))

    def test_nan(self):
        with pytest.raises(ValueError, match="finite"):
            matched_filter_snr_loss(np.array([1.0, np.nan]), np.ones(2))

    def test_all_zero_weights(self):
        with pytest.raises(ValueError, match="all zero"):
            matched_filter_snr_loss(np.ones(2), np.zeros(2))

    def test_zero_signal(self):
        with pytest.raises(ValueError, match="must be > 0"):
            matched_filter_snr_loss(np.zeros(2), np.ones(2))
