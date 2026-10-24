import pytest

from sar_sim.primitives.signal.parameters import (
    bandwidth,
    chirp_num_samples,
    fft_length,
    oversampling_ratio,
    resolution_3db,
    time_bandwidth_product,
)

# RADARSAT medium resolution
T = 42e-6
K = 0.41e12
FS = 18.5e6


def _check_metadata(fn):
    meta = fn.__primitive__
    assert meta.equation.strip()
    assert meta.symbols
    for p in meta.params:
        if p.symbol:
            assert p.symbol in meta.symbols


class TestBandwidth:
    def test_radarsat(self):
        # |K| T = 0.41e12 * 42e-6 = 17.22e6 Hz
        assert bandwidth(T, K) == pytest.approx(17.22e6, rel=1e-12)

    def test_down_chirp(self):
        assert bandwidth(T, -K) == pytest.approx(17.22e6, rel=1e-12)

    def test_metadata(self):
        _check_metadata(bandwidth)


class TestTimeBandwidthProduct:
    def test_radarsat(self):
        # |K| T^2 = 0.41e12 * (42e-6)^2 = 723.24
        assert time_bandwidth_product(T, K) == pytest.approx(723.24, rel=1e-9)

    def test_metadata(self):
        _check_metadata(time_bandwidth_product)


class TestOversamplingRatio:
    def test_radarsat(self):
        # 18.5e6 / 17.22e6 = 1.0743322
        assert oversampling_ratio(FS, T, K) == pytest.approx(1.0743322, rel=1e-6)

    def test_metadata(self):
        _check_metadata(oversampling_ratio)


class TestChirpNumSamples:
    def test_radarsat(self):
        # round(42e-6 * 18.5e6) = round(777.0)
        assert chirp_num_samples(T, FS) == 777

    def test_returns_int(self):
        assert isinstance(chirp_num_samples(T, FS), int)

    def test_metadata(self):
        _check_metadata(chirp_num_samples)


class TestFftLength:
    @pytest.mark.parametrize("n, expected", [(777, 2048), (1, 2), (1024, 2048), (240, 512)])
    def test_values(self, n, expected):
        assert fft_length(n) == expected

    def test_metadata(self):
        _check_metadata(fft_length)


class TestResolution3db:
    def test_rectangular(self):
        # 0.886 / 17.22e6 = 5.145180e-8
        assert resolution_3db(T, K) == pytest.approx(5.145180e-8, rel=1e-6)

    def test_with_broadening(self):
        # 0.886 * 1.18 / 17.22e6 = 6.071312e-8
        assert resolution_3db(T, K, 1.18) == pytest.approx(6.071312e-8, rel=1e-6)

    def test_metadata(self):
        _check_metadata(resolution_3db)


class TestValidation:
    def test_bandwidth_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            bandwidth(0.0, K)

    def test_bandwidth_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            bandwidth(T, 0.0)

    def test_tbp_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            time_bandwidth_product(-1.0, K)

    def test_tbp_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            time_bandwidth_product(T, 0.0)

    def test_oversampling_fs(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            oversampling_ratio(0.0, T, K)

    def test_oversampling_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            oversampling_ratio(FS, 0.0, K)

    def test_oversampling_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            oversampling_ratio(FS, T, 0.0)

    def test_num_samples_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            chirp_num_samples(0.0, FS)

    def test_num_samples_fs(self):
        with pytest.raises(ValueError, match="sampling_rate"):
            chirp_num_samples(T, 0.0)

    def test_num_samples_too_short(self):
        with pytest.raises(ValueError, match="round to >= 1"):
            chirp_num_samples(1e-9, 1e6)

    def test_fft_length(self):
        with pytest.raises(ValueError, match="num_samples"):
            fft_length(0)

    def test_resolution_pulse(self):
        with pytest.raises(ValueError, match="pulse_duration"):
            resolution_3db(0.0, K)

    def test_resolution_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            resolution_3db(T, 0.0)

    def test_resolution_broadening(self):
        with pytest.raises(ValueError, match="broadening_factor"):
            resolution_3db(T, K, 0.0)
