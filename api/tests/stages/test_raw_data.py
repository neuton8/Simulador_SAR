import cmath
import math

import numpy as np
import pytest

import sar_sim.stages.raw_data as raw_data_module
from sar_sim.core.blocks import AxisState
from sar_sim.primitives.geometry.acquisition import wavelength
from sar_sim.primitives.geometry.azimuth import doppler_centroid
from sar_sim.primitives.processing.presum import presum_filter, presum_window
from sar_sim.stages.azimuth_compression import azimuth_compression
from sar_sim.stages.point_target_analysis_2d import point_target_analysis_2d
from sar_sim.stages.range_compression import range_compression
from sar_sim.stages.raw_data import raw_data, raw_data_grid, raw_data_source, raw_output_rows
from sar_sim.stages.rcmc import rcmc
from sar_sim.stages.transforms import azimuth_fft, azimuth_ifft, range_fft, range_ifft

C = 299_792_458.0
# Airborne X-band example (handout Table 2, aircraft column) with the aircraft chirp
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
CENTRE = [(0.0, 0.0, 1.0)]

UNIFORM = {
    "azimuth": {"num_elements": 64, "spacing": 1 / 64, "taper": "uniform"},
    "elevation": {"num_elements": 15, "spacing": 0.016, "taper": "uniform"},
}
TAYLOR = {
    "azimuth": {
        "num_elements": 64,
        "spacing": 1 / 64,
        "taper": "taylor",
        "taylor_nbar": 4,
        "sidelobe_level": 30.0,
    },
    "elevation": {
        "num_elements": 15,
        "spacing": 0.016,
        "taper": "taylor",
        "taylor_nbar": 4,
        "sidelobe_level": 30.0,
    },
}
FAR_APART = [(-2000.0, 0.0, 1.0), (2000.0, 0.0, 1.0)]


class TestRawDataGrid:
    def test_single_target(self):
        g = raw_data_grid(**AIRCRAFT, targets=CENTRE)
        assert g["first_pulse"] == -3551
        assert g["num_pulses"] == 4591
        assert g["first_sample"] == 23382
        assert g["num_samples"] == 1231
        assert "data" not in g
        assert g["target_num_pulses"][0] == 4591
        assert g["target_first_pulse"][0] == -3551
        assert g["auto_flight_start"] == g["flight_start"] == pytest.approx(-1479.4843, abs=1e-3)
        assert g["auto_flight_stop"] == g["flight_stop"] == pytest.approx(432.6012, abs=1e-3)
        assert g["target_aperture_fraction"][0] == 1.0
        assert g["target_illumination_start"][0] == pytest.approx(-1479.4843, abs=1e-3)

    def test_far_apart_targets_need_no_matrix(self):
        # eta_ca = -8 s and +8 s: 16 s x 600 Hz = 9600 more pulses than one target
        g = raw_data_grid(**AIRCRAFT, targets=FAR_APART)
        assert g["num_pulses"] > 4591 + 9000
        assert g["num_pulses"] * g["num_samples"] > 2**24


class TestPhasedArrayGrid:
    def test_uniform_array_matches_the_ideal_aperture(self):
        ideal = raw_data_grid(**AIRCRAFT, targets=CENTRE)
        arr = raw_data_grid(**AIRCRAFT, targets=CENTRE, beam_pattern="array", array=UNIFORM)
        assert abs(int(arr["num_pulses"]) - int(ideal["num_pulses"])) <= 2
        assert arr["first_sample"] == ideal["first_sample"]
        assert arr["target_elevation_weight"][0] == pytest.approx(
            ideal["target_elevation_weight"][0], rel=1e-3
        )

    def test_taylor_main_lobe_is_longer(self):
        uniform = raw_data_grid(**AIRCRAFT, targets=CENTRE, beam_pattern="array", array=UNIFORM)
        taylor = raw_data_grid(**AIRCRAFT, targets=CENTRE, beam_pattern="array", array=TAYLOR)
        # The main lobe ends at theta_s = 0.048148 rad against 0.031898 rad.
        assert 1.4 < taylor["num_pulses"] / uniform["num_pulses"] < 1.6

    def test_source_has_the_grid_rows(self):
        grid = raw_data_grid(**AIRCRAFT, targets=CENTRE, beam_pattern="array", array=TAYLOR)
        data = raw_data_source(**AIRCRAFT, targets=CENTRE, beam_pattern="array", array=TAYLOR)
        assert data.data.shape[0] == grid["num_pulses"]
        assert np.abs(data.data).max() > 0

    def test_array_mode_needs_the_array(self):
        with pytest.raises(ValueError, match="needs the array design"):
            raw_data_grid(**AIRCRAFT, targets=CENTRE, beam_pattern="array")


class TestFlight:
    @pytest.mark.slow
    def test_covering_flight_matches_auto(self):
        r = raw_data(**AIRCRAFT, targets=CENTRE, flight_start=-1479.6, flight_stop=433.0)
        assert r["first_pulse"] == -3551
        assert r["num_pulses"] == 4591
        assert r["num_samples"] == 1231
        assert np.array_equal(r["data"], raw_data(**AIRCRAFT, targets=CENTRE)["data"])

    def test_partial_flight_grid(self):
        g = raw_data_grid(**AIRCRAFT, targets=CENTRE, flight_start=-1000.0, flight_stop=433.0)
        assert g["first_pulse"] == -2400
        assert g["num_pulses"] == 3440
        assert g["first_sample"] == 23382
        assert g["num_samples"] == 1215
        assert g["target_aperture_fraction"][0] == pytest.approx(3439 / 4589)
        assert g["flight_start"] == -1000.0
        assert g["auto_flight_start"] == pytest.approx(-1479.4843, abs=1e-3)

    def test_wide_flight_adds_empty_pulses(self):
        r = raw_data(**AIRCRAFT, targets=CENTRE, flight_start=-1500.0, flight_stop=500.0)
        assert r["num_pulses"] == 4801
        assert r["target_aperture_fraction"][0] == 1.0
        # pulses -3600 .. -3552 come before the first lit one (-3551)
        assert not np.any(r["data"][: -3551 - r["first_pulse"]])

    @pytest.mark.slow
    def test_cut_outside_the_3db_band_keeps_the_resolution(self):
        data = raw_data_source(**AIRCRAFT, targets=CENTRE, flight_start=-1000.0, flight_stop=433.0)
        assert _quality(data).irw_azimuth == pytest.approx(0.6475, abs=2e-3)

    @pytest.mark.slow
    def test_half_aperture_coarsens_the_azimuth_resolution(self):
        g = raw_data_grid(**AIRCRAFT, targets=CENTRE, flight_start=-523.0, flight_stop=433.0)
        assert g["target_aperture_fraction"][0] == pytest.approx(2294 / 4589)
        data = raw_data_source(**AIRCRAFT, targets=CENTRE, flight_start=-523.0, flight_stop=433.0)
        quality = _quality(data)
        assert quality.irw_azimuth == pytest.approx(1.1536, abs=0.01)
        assert quality.irw_range == pytest.approx(1.563, abs=0.01)
        assert quality.peak_magnitude == pytest.approx(9.154e-5, rel=0.02)


class TestRawData:
    def test_single_target_grid(self):
        r = raw_data(**AIRCRAFT, targets=CENTRE)
        assert r["first_pulse"] == -3551
        assert r["num_pulses"] == 4591
        assert r["first_sample"] == 23382
        assert r["num_samples"] == 1231
        assert r["max_samples"] == 198800
        assert r["data"].shape == (4591, 1231)
        assert r["data"].dtype == np.complex64
        assert r["slow_time"].shape == (4591,)
        assert r["fast_time"].shape == (1231,)

    def test_single_target_geometry(self):
        r = raw_data(**AIRCRAFT, targets=CENTRE)
        assert r["target_closest_range"][0] == pytest.approx(29957.443, rel=1e-8)
        assert r["target_beam_center_time"][0] == pytest.approx(-2.09164, rel=1e-5)
        assert r["target_elevation_weight"][0] == pytest.approx(1.0, abs=1e-9)
        assert r["scene_ground_range"] == pytest.approx(28239.13, rel=1e-6)

    def test_energy_peaks_at_the_beam_centre_crossing(self):
        r = raw_data(**AIRCRAFT, targets=CENTRE)
        row = int(np.argmax(np.abs(r["data"]).sum(axis=1)))
        # eta_c = -2.09164 s -> pulse -1255 -> row -1255 - first_pulse = 2296
        assert abs(row - 2296) <= 1

    def test_sample_matches_the_equation(self):
        r = raw_data(**AIRCRAFT, targets=CENTRE)
        row = 2296
        eta = r["slow_time"][row]
        # target at x = 0: eta = eta', R = sqrt(R0^2 + (V eta)^2)
        r0 = r["target_closest_range"][0]
        rng = math.hypot(r0, 250.0 * eta)
        delay = 2 * rng / C
        col = int(np.argmax(np.abs(r["data"][row])))
        tau = r["fast_time"][col]
        assert abs(tau - delay) < 5e-6
        # beam weight at this pulse: azimuth angle from the exact frame
        theta_az = math.atan((0.0 - 250.0 * eta) / math.hypot(10e3, r["target_ground_range"][0]))
        theta_az -= math.radians(1.0)
        u = 0.886 * theta_az / (0.886 * C / 9.4e9 / 1.0)
        weight = (np.sinc(u) ** 2) * 1.0
        expected = (
            weight
            * cmath.exp(-1j * 4 * math.pi * 9.4e9 * rng / C)
            * cmath.exp(1j * math.pi * 10e12 * (tau - delay) ** 2)
        )
        assert r["data"][row, col] == pytest.approx(expected, rel=1e-4, abs=1e-5)

    @pytest.mark.slow
    def test_superposition(self):
        one = raw_data(**AIRCRAFT, targets=CENTRE)["data"]
        two = raw_data(**AIRCRAFT, targets=[(0.0, 0.0, 1.0), (0.0, 0.0, 2.0)])["data"]
        np.testing.assert_allclose(two, 3 * one, atol=1e-5)

    @pytest.mark.slow
    def test_two_targets_widen_the_gate(self):
        r = raw_data(**AIRCRAFT, targets=[(0.0, 0.0, 1.0), (200.0, 1000.0, 1.0)])
        assert r["num_samples"] > 1231
        assert r["target_zero_doppler_time"][1] == pytest.approx(0.8)
        rows = np.abs(r["data"]).sum(axis=1)
        # two separate energy bumps in azimuth: the second target is 0.8 s later
        assert np.count_nonzero(rows) > 4591

    def test_elevation_weight_inside_the_footprint(self):
        # p_el^2 = sinc(0.886 theta_el / theta_bw_el)^2 at dy = 1000 m
        r = raw_data(**AIRCRAFT, targets=[(0.0, 1000.0, 1.0)])
        theta_el = math.atan((10e3 * math.tan(math.radians(70.5)) + 1000.0) / 10e3)
        theta_el -= math.radians(70.5)
        bw_el = 0.886 * C / 9.4e9 / 0.24
        expected = np.sinc(0.886 * theta_el / bw_el) ** 2
        assert expected == pytest.approx(0.978449, rel=1e-5)
        assert r["target_elevation_weight"][0] == pytest.approx(expected, rel=1e-9)
        assert np.abs(r["data"]).max() == pytest.approx(expected, rel=1e-3)

    @pytest.mark.slow
    def test_footprint_edges_are_accepted(self):
        for dy in (-4534.0, 6345.0):
            r = raw_data(**AIRCRAFT, targets=[(0.0, dy, 1.0)])
            assert r["target_elevation_weight"][0] == pytest.approx(0.5, abs=1e-3)


class TestSubGrid:
    @pytest.mark.slow
    def test_matches_the_subsampled_full_matrix(self):
        targets = [(0.0, 0.0, 1.0), (0.0, 300.0, 0.5)]
        full = raw_data(**AIRCRAFT, targets=targets)
        rows = np.arange(100, full["data"].shape[0], 7)
        sub = raw_data(**AIRCRAFT, targets=targets, pulse_rows=rows, sample_grid=(5, 3, 400))
        np.testing.assert_allclose(
            sub["data"], full["data"][100::7, 5 : 5 + 3 * 400 : 3], atol=1e-6
        )
        np.testing.assert_allclose(sub["slow_time"], full["slow_time"][100::7])
        np.testing.assert_allclose(sub["fast_time"], full["fast_time"][5 : 5 + 3 * 400 : 3])
        assert sub["sample_grid"] == (5, 3, 400)

    def test_far_apart_targets_render_on_a_coarse_grid(self):
        with pytest.raises(ValueError, match="the limit is 16777216"):
            raw_data(**AIRCRAFT, targets=FAR_APART)
        g = raw_data_grid(**AIRCRAFT, targets=FAR_APART)
        count = math.ceil(g["num_samples"] / 2)
        r = raw_data(
            **AIRCRAFT,
            targets=FAR_APART,
            pulse_rows=np.arange(0, g["num_pulses"], 16),
            sample_grid=(0, 2, count),
        )
        energy = np.abs(r["data"]).sum(axis=1)
        for eta_ca in (-8.0, 8.0):
            # rows near each beam-centre crossing (eta_ca + eta_c) carry the echo
            crossing = eta_ca - 2.09164
            row = int(np.argmin(np.abs(r["slow_time"] - crossing)))
            assert energy[row] > 0


class TestErrors:
    def test_beyond_the_far_edge(self):
        with pytest.raises(ValueError, match="outside the footprint"):
            raw_data(**AIRCRAFT, targets=[(0.0, 7000.0, 1.0)])

    def test_before_the_near_edge(self):
        with pytest.raises(ValueError, match="outside the footprint"):
            raw_data(**AIRCRAFT, targets=[(0.0, -5000.0, 1.0)])

    def test_too_many_samples(self):
        with pytest.raises(ValueError, match="the limit is 16777216"):
            raw_data(**AIRCRAFT, targets=[(-20000.0, 0.0, 1.0), (20000.0, 0.0, 1.0)])

    def test_flight_without_a_lit_pulse(self):
        with pytest.raises(ValueError, match="not illuminated during the flight"):
            raw_data(**AIRCRAFT, targets=CENTRE, flight_start=1000.0, flight_stop=2000.0)

    def test_flight_misses_the_second_target(self):
        with pytest.raises(ValueError, match="Target 1 is not illuminated during the flight"):
            raw_data_grid(**AIRCRAFT, targets=FAR_APART, flight_start=-1000.0, flight_stop=433.0)

    def test_one_flight_bound(self):
        with pytest.raises(ValueError, match="Set both flight_start and flight_stop"):
            raw_data_grid(**AIRCRAFT, targets=CENTRE, flight_start=0.0)

    def test_flight_without_a_pulse(self):
        with pytest.raises(ValueError, match="holds no pulse"):
            raw_data_grid(**AIRCRAFT, targets=CENTRE, flight_start=0.1, flight_stop=0.3)

    def test_long_flight_suggests_shortening_it(self):
        with pytest.raises(ValueError, match="shorten the flight"):
            raw_data_source(**AIRCRAFT, targets=CENTRE, flight_start=-20000.0, flight_stop=20000.0)

    def test_gate_wider_than_the_receive_window(self):
        with pytest.raises(ValueError, match="receive window holds only"):
            raw_data(**{**AIRCRAFT, "prf": 50e3}, targets=CENTRE)

    def test_no_targets(self):
        with pytest.raises(ValueError, match="At least one target"):
            raw_data(**AIRCRAFT, targets=[])

    def test_too_many_targets(self):
        with pytest.raises(ValueError, match="At most 16"):
            raw_data(**AIRCRAFT, targets=[(0.0, 0.0, 1.0)] * 17)

    def test_unknown_beam_pattern(self):
        with pytest.raises(ValueError, match="beam_pattern"):
            raw_data(**AIRCRAFT, targets=CENTRE, beam_pattern="rect")

    def test_pulse_rows_out_of_range(self):
        with pytest.raises(ValueError, match="pulse_rows"):
            raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=[-1])
        with pytest.raises(ValueError, match="pulse_rows"):
            raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=[4591])

    def test_bad_sample_grid(self):
        with pytest.raises(ValueError, match="stride"):
            raw_data(**AIRCRAFT, targets=CENTRE, sample_grid=(0, 0, 10))
        with pytest.raises(ValueError, match="count"):
            raw_data(**AIRCRAFT, targets=CENTRE, sample_grid=(0, 1, 0))
        with pytest.raises(ValueError, match="start"):
            raw_data(**AIRCRAFT, targets=CENTRE, sample_grid=(1231, 1, 1))


GEOMETRY = {
    k: AIRCRAFT[k]
    for k in ("altitude", "look_angle", "squint", "velocity", "carrier_frequency", "antenna_length")
}


@pytest.fixture(scope="module")
def presummed():
    return raw_data_source(**{**AIRCRAFT, "prf": 2400.0}, targets=CENTRE, presum=4)


def _quality(data):
    chain = range_compression(range_fft(data), 10e-6, 10e12, 120e6)
    chain = azimuth_fft(
        range_ifft(chain), AIRCRAFT["squint"], AIRCRAFT["velocity"], AIRCRAFT["carrier_frequency"]
    )
    chain = rcmc(
        chain,
        AIRCRAFT["altitude"],
        AIRCRAFT["look_angle"],
        AIRCRAFT["velocity"],
        AIRCRAFT["carrier_frequency"],
    )
    image = azimuth_ifft(azimuth_compression(chain, **GEOMETRY))
    report = point_target_analysis_2d(
        image, **GEOMETRY, pulse_duration=10e-6, chirp_rate=10e12, targets=CENTRE
    )
    return report.targets[0]


class TestRawDataSourcePresum:
    @pytest.mark.slow
    def test_axes_and_shape(self, presummed):
        assert presummed.data.shape == (4590, 1231)
        assert presummed.data.dtype == np.complex64
        assert presummed.azimuth == AxisState("time", 600.0, -3551, 4590, 4590)
        assert presummed.range == AxisState("time", 120e6, 23382, 1231, 1231)

    def test_presum_one_is_unchanged(self):
        one = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=1)
        default = raw_data_source(**AIRCRAFT, targets=CENTRE)
        assert np.array_equal(one.data, default.data)

    @pytest.mark.slow
    def test_chunks_do_not_change_the_result(self, presummed, monkeypatch):
        monkeypatch.setattr(raw_data_module, "PRESUM_CHUNK_SAMPLES", 2**18)
        small = raw_data_source(**{**AIRCRAFT, "prf": 2400.0}, targets=CENTRE, presum=4)
        np.testing.assert_allclose(
            small.data, presummed.data, rtol=0, atol=1e-5 * np.abs(presummed.data).max()
        )

    @pytest.mark.slow
    def test_focuses_like_the_lower_prf(self, presummed):
        a = _quality(presummed)
        b = _quality(raw_data_source(**AIRCRAFT, targets=CENTRE))
        assert a.irw_azimuth == pytest.approx(b.irw_azimuth, abs=1e-3)
        assert a.pslr_azimuth == pytest.approx(b.pslr_azimuth, abs=0.05)
        assert a.islr_azimuth == pytest.approx(b.islr_azimuth, abs=0.05)
        assert a.azimuth_error == pytest.approx(b.azimuth_error, abs=0.01)
        assert a.irw_range == pytest.approx(b.irw_range, abs=1e-3)
        assert a.peak_magnitude == pytest.approx(b.peak_magnitude, rel=1e-3)

    def test_block_stage(self):
        assert raw_data_source.__block__.stage == "raw_data_source"
        steps = raw_data_source.__stage__.steps
        assert len(steps) == 13
        assert steps[-1].title == "Presum (optional)"
        assert steps[-2].title == "Receiver noise (optional)"


class TestRawDataSourceErrors:
    @pytest.mark.parametrize("presum", [0, 17])
    def test_presum_out_of_range(self, presum):
        with pytest.raises(ValueError, match="presum must lie in"):
            raw_data_source(**AIRCRAFT, targets=CENTRE, presum=presum)

    def test_oversized_suggests_a_presum(self):
        with pytest.raises(
            ValueError,
            match="18358 x 1231 samples.*presum factor of the Raw data block to at least 2",
        ):
            raw_data_source(**{**AIRCRAFT, "prf": 2400.0}, targets=CENTRE, presum=1)

    def test_oversized_presummed_suggests_a_larger_factor(self):
        wide = [(-20000.0, 0.0, 1.0), (20000.0, 0.0, 1.0)]
        with pytest.raises(
            ValueError, match="presummed raw data would hold 50295 x 1231.*at least 8"
        ):
            raw_data_source(**AIRCRAFT, targets=wide, presum=2)

    def test_input_grid_cap(self):
        wide = [(-25000.0, 0.0, 1.0), (25000.0, 0.0, 1.0)]
        with pytest.raises(ValueError, match="before presumming"):
            raw_data_source(**AIRCRAFT, targets=wide, presum=10)


class TestRawOutputRows:
    def test_presum_one_keeps_the_grid(self):
        assert raw_output_rows(-3551, 4591, 1231, 1, False) == (-3551, 4591)

    def test_presum_uses_the_presum_window(self):
        assert raw_output_rows(-3551, 4591, 1231, 4, False) == presum_window(-3551, 4591, 4)

    def test_sample_limit_names_the_smallest_presum(self):
        limit = 1_000_000
        smallest = next(k for k in range(2, 17) if presum_window(-3551, 4591, k)[1] * 1231 <= limit)
        assert smallest == 6
        with pytest.raises(ValueError, match=f"the limit is {limit}.*at least {smallest}"):
            raw_output_rows(-3551, 4591, 1231, 1, False, sample_limit=limit)

    def test_presummed_output_over_the_limit(self):
        with pytest.raises(ValueError, match="presummed raw data would hold.*the limit is 1000000"):
            raw_output_rows(-3551, 4591, 1231, 2, False, sample_limit=1_000_000)

    @pytest.mark.parametrize("presum", [0, 17])
    def test_presum_out_of_range(self, presum):
        with pytest.raises(ValueError, match="presum must lie in"):
            raw_output_rows(-3551, 4591, 1231, presum, False)

    def test_manual_flight_changes_the_hint(self):
        with pytest.raises(ValueError, match="shorten the flight"):
            raw_output_rows(-3551, 4591, 1231, 1, True, sample_limit=1000)
        with pytest.raises(ValueError, match="move the targets closer together"):
            raw_output_rows(-3551, 4591, 1231, 1, False, sample_limit=1000)

    def test_presum_input_limit_is_named(self):
        with pytest.raises(ValueError, match="before presumming.*the limit is 1000"):
            raw_output_rows(-3551, 4591, 1231, 4, False, presum_input_limit=1000)

    def test_source_honours_sample_limit(self):
        with pytest.raises(ValueError, match="the limit is 1000"):
            raw_data_source(**AIRCRAFT, targets=CENTRE, sample_limit=1000)

    def test_chunked_fill_equals_the_one_shot_echo(self, monkeypatch):
        monkeypatch.setattr(raw_data_module, "PRESUM_CHUNK_SAMPLES", 2**16)
        chunked = raw_data_source(**AIRCRAFT, targets=CENTRE).data
        np.testing.assert_allclose(
            chunked, raw_data(**AIRCRAFT, targets=CENTRE)["data"], rtol=1e-6, atol=1e-6
        )


class TestRadarEquation:
    RADAR = dict(radiometry="radar_equation", target_rcs=[10.0])

    def test_amplitude_is_the_square_root_of_the_received_power(self):
        # Row 2296 is the beam-centre crossing, R(eta) = 29962.0066 m: sigma = 10 m^2 gives
        # P_r = 2.342298e-14 W, so the amplitude is sqrt(P_r) = 1.5304567e-7 sqrt(W)
        normalized = raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=[2296])["data"]
        radar = raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=[2296], **self.RADAR)["data"]
        inside = normalized != 0
        assert inside.any()
        np.testing.assert_allclose(
            np.abs(radar[inside]) / np.abs(normalized[inside]), 1.5304567e-07, rtol=1e-5
        )
        np.testing.assert_allclose(np.angle(radar[inside]), np.angle(normalized[inside]), atol=1e-4)

    def test_grid_budget_of_the_centre_target(self):
        # Same budget as the link_budget stage with sigma = 10 m^2 (+10 dB)
        g = raw_data_grid(**AIRCRAFT, targets=CENTRE, **self.RADAR)
        assert g["radiometry"] == "radar_equation"
        assert g["antenna_gain"] == pytest.approx(34.7204, abs=1e-4)
        assert g["target_rcs"][0] == 10.0
        assert g["target_received_power"][0] == pytest.approx(2.342298e-14, rel=1e-5)
        assert g["target_snr_in"][0] == pytest.approx(-15.3284, abs=1e-3)
        assert g["target_image_snr"][0] == pytest.approx(47.7530, abs=1e-3)
        assert g["noise_power"] == pytest.approx(7.988795e-13, rel=1e-6)

    def test_normalized_grid_has_no_budget(self):
        g = raw_data_grid(**AIRCRAFT, targets=CENTRE)
        assert g["radiometry"] == "normalized"
        assert g["antenna_gain"] == pytest.approx(34.7204, abs=1e-4)
        for key in ("target_rcs", "target_received_power", "target_snr_in", "target_image_snr"):
            assert np.isnan(g[key][0])
        assert np.isnan(g["noise_power"])

    def test_off_centre_target_has_a_lower_snr(self):
        # 1000 m further in ground range: the elevation weight and R^-4 both drop
        g = raw_data_grid(
            **AIRCRAFT,
            targets=[(0.0, 0.0, 1.0), (0.0, 1000.0, 1.0)],
            radiometry="radar_equation",
            target_rcs=[10.0, 10.0],
        )
        assert g["target_snr_in"][1] < g["target_snr_in"][0]

    def test_source_rows_equal_the_whole_matrix(self):
        whole = raw_data_source(**AIRCRAFT, targets=CENTRE, **self.RADAR).data
        part = raw_data_source(
            **AIRCRAFT, targets=CENTRE, output_rows=(100, 900), **self.RADAR
        ).data
        np.testing.assert_array_equal(part, whole[100:900])

    def test_normalized_ignores_the_rcs(self):
        plain = raw_data_source(**AIRCRAFT, targets=CENTRE, output_rows=(2000, 2400)).data
        with_rcs = raw_data_source(
            **AIRCRAFT,
            targets=CENTRE,
            output_rows=(2000, 2400),
            radiometry="normalized",
            target_rcs=[5.0],
        ).data
        np.testing.assert_array_equal(plain, with_rcs)


class TestRadarEquationErrors:
    def test_unknown_radiometry(self):
        with pytest.raises(ValueError, match="radiometry"):
            raw_data_grid(**AIRCRAFT, targets=CENTRE, radiometry="watts")

    def test_rcs_missing(self):
        with pytest.raises(ValueError, match="target_rcs"):
            raw_data_grid(**AIRCRAFT, targets=CENTRE, radiometry="radar_equation")

    def test_rcs_count(self):
        with pytest.raises(ValueError, match="target_rcs"):
            raw_data_grid(
                **AIRCRAFT, targets=CENTRE, radiometry="radar_equation", target_rcs=[1.0, 2.0]
            )

    def test_rcs_value(self):
        with pytest.raises(ValueError, match="RCS"):
            raw_data_grid(**AIRCRAFT, targets=CENTRE, radiometry="radar_equation", target_rcs=[0.0])
        with pytest.raises(ValueError, match="RCS"):
            raw_data_grid(
                **AIRCRAFT, targets=CENTRE, radiometry="radar_equation", target_rcs=[float("nan")]
            )


RADAR_ONLY = dict(radiometry="radar_equation", target_rcs=[10.0])
NOISY = dict(**RADAR_ONLY, noise="gaussian", noise_seed=1)
# N = k T_sys B with T_sys = 290 + 290 (10^0.3 - 1) = 578.6261 K and B = |K| T = 100 MHz
N = 7.988795e-13


@pytest.fixture(scope="module")
def radar_clean():
    return raw_data(**AIRCRAFT, targets=CENTRE, **RADAR_ONLY)["data"]


@pytest.fixture(scope="module")
def radar_noisy():
    return raw_data(**AIRCRAFT, targets=CENTRE, **NOISY)["data"]


@pytest.mark.slow
class TestNoise:
    def test_noise_power_is_k_tsys_b(self, radar_clean, radar_noisy):
        d = radar_noisy.astype(np.complex128) - radar_clean
        assert np.mean(np.abs(d) ** 2) == pytest.approx(N, rel=0.02)

    def test_noise_is_band_limited(self, radar_clean, radar_noisy):
        # f_s = 120 MHz, B = 100 MHz: white noise would put 8.3 % of its power above 55 MHz
        d = radar_noisy.astype(np.complex128) - radar_clean
        power = np.abs(np.fft.fft(d, axis=1)) ** 2
        outside = np.abs(np.fft.fftfreq(d.shape[1], 1 / 120e6)) > 0.55e8
        assert power[:, outside].sum() / power.sum() < 1e-3

    def test_noise_is_circular(self, radar_clean, radar_noisy):
        d = radar_noisy.astype(np.complex128) - radar_clean
        assert abs(np.mean(d**2)) < 0.02 * N
        assert abs(np.mean(d)) < 0.01 * math.sqrt(N)

    def test_none_is_noise_free(self, radar_clean):
        clean = raw_data(**AIRCRAFT, targets=CENTRE, **RADAR_ONLY, noise="none", noise_seed=5)
        assert np.array_equal(clean["data"], radar_clean)

    def test_rows_get_the_same_noise_alone(self, radar_noisy):
        rows = [10, 2296, 4590]
        part = raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=rows, **NOISY)["data"]
        np.testing.assert_allclose(part, radar_noisy[rows], rtol=0, atol=1e-12)

    def test_sub_grid_gets_the_same_noise(self, radar_noisy):
        rows = np.arange(0, 4591, 7)
        part = raw_data(
            **AIRCRAFT, targets=CENTRE, pulse_rows=rows, sample_grid=(5, 3, 400), **NOISY
        )["data"]
        np.testing.assert_allclose(part, radar_noisy[rows][:, 5::3][:, :400], rtol=0, atol=1e-12)

    def test_seed_sets_the_realization(self, radar_noisy):
        same = raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=[2296], **NOISY)["data"][0]
        np.testing.assert_allclose(same, radar_noisy[2296], rtol=0, atol=1e-12)
        other = raw_data(
            **AIRCRAFT, targets=CENTRE, pulse_rows=[2296], **{**NOISY, "noise_seed": 2}
        )["data"][0]
        assert not np.allclose(other, radar_noisy[2296], rtol=0, atol=1e-12)

    @pytest.mark.parametrize("presum", [1, 2])
    def test_source_rows_equal_the_whole_matrix(self, presum):
        whole = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=presum, **NOISY)
        rows = whole.data.shape[0]
        peak = np.abs(whole.data).max()
        for a, b in [(0, 7), (7, rows // 2), (rows // 2, rows)]:
            part = raw_data_source(
                **AIRCRAFT, targets=CENTRE, presum=presum, output_rows=(a, b), **NOISY
            )
            np.testing.assert_allclose(part.data, whole.data[a:b], rtol=1e-5, atol=1e-6 * peak)

    def test_presum_filters_the_noise(self):
        # The noise is added at full rate, so a presum k = 2 leaves N sum|h|^2 per sample
        # (sum|h|^2 = 0.484542 at the defaults); the edge filters reach unrecorded pulses
        clean = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=2, **RADAR_ONLY).data
        noisy = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=2, **NOISY).data
        d = noisy.astype(np.complex128) - clean
        assert d.shape == (2295, 1231)
        taps = presum_filter(
            2,
            doppler_centroid(250.0, math.radians(1.0), wavelength(9.4e9)),
            600.0,
            raw_data_module.PRESUM_HALF_LENGTH,
            raw_data_module.PRESUM_KAISER_BETA,
        )
        gain = np.sum(np.abs(taps) ** 2)
        assert np.mean(np.abs(d[20:-20]) ** 2) == pytest.approx(N * gain, rel=0.03)

    def test_presum_chunks_do_not_change_the_noise(self, monkeypatch):
        whole = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=2, **NOISY)
        monkeypatch.setattr(raw_data_module, "PRESUM_CHUNK_SAMPLES", 2**18)
        small = raw_data_source(**AIRCRAFT, targets=CENTRE, presum=2, **NOISY)
        np.testing.assert_allclose(
            small.data, whole.data, rtol=0, atol=1e-6 * np.abs(whole.data).max()
        )


class TestNoiseErrors:
    def test_noise_needs_the_radar_equation(self):
        with pytest.raises(ValueError, match="radar_equation"):
            raw_data(**AIRCRAFT, targets=CENTRE, pulse_rows=[0], noise="gaussian")

    def test_unknown_distribution(self):
        with pytest.raises(ValueError, match="noise must be one of"):
            raw_data(**AIRCRAFT, targets=CENTRE, **RADAR_ONLY, noise="uniform")

    @pytest.mark.parametrize("seed", [-1, 2**32])
    def test_seed_out_of_range(self, seed):
        with pytest.raises(ValueError, match="noise_seed"):
            raw_data(**AIRCRAFT, targets=CENTRE, **RADAR_ONLY, noise="gaussian", noise_seed=seed)


class TestNoiseFlag:
    def test_clean_output_is_not_flagged(self):
        out = raw_data_source(**AIRCRAFT, targets=CENTRE, output_rows=(2296, 2298))
        assert out.thermal_noise is False

    def test_noisy_output_is_flagged(self):
        out = raw_data_source(**AIRCRAFT, targets=CENTRE, output_rows=(2296, 2298), **NOISY)
        assert out.thermal_noise is True

    def test_presummed_noisy_output_is_flagged(self):
        out = raw_data_source(
            **AIRCRAFT, targets=CENTRE, presum=2, output_rows=(1148, 1150), **NOISY
        )
        assert out.thermal_noise is True
