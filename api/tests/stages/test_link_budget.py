import dataclasses
import math

import pytest
from fastapi.testclient import TestClient

from sar_sim.core.scenario import PointTarget
from sar_sim.main import app
from sar_sim.schemas.link_budget import LinkBudgetOut
from sar_sim.schemas.raw_data import RawDataParams, scenario_groups
from sar_sim.stages.link_budget import LinkBudget, link_budget
from sar_sim.stages.raw_data import raw_data_grid
from scenes import CD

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
)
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


class TestLinkBudget:
    def test_default_numbers(self):
        # Hand-checked chain for sigma = 1 m^2: G = 4 pi * 0.24 / lambda^2 = 2965.0731
        # (34.7204 dBi), R(eta_c) = 29957.443 / cos(1 deg) = 29962.006 m, L_atm = 10^0.07790
        # = 1.196468, so P_r = 2.342298e-15 W; T_sys = 290 + 290 (10^0.3 - 1) = 578.6261 K,
        # N = k T_sys B = 7.988795e-13 W, SNR_in = -25.3284 dB; BT = 1000 (30 dB),
        # T_a = 3.38707 s, N_a = ceil(3.38707 * 600) = 2033 (33.0814 dB), image 37.7530 dB.
        r = link_budget(**AIRCRAFT)
        assert r.wavelength == pytest.approx(0.0318928, rel=1e-6)
        assert r.gain == pytest.approx(34.7204, abs=1e-4)
        assert r.closest_range == pytest.approx(29957.443, rel=1e-6)
        assert r.beam_center_range == pytest.approx(29962.006, rel=1e-6)
        assert r.system_loss_factor == pytest.approx(10**0.3, rel=1e-12)
        assert r.atmospheric_loss_factor == pytest.approx(1.196468, rel=1e-6)
        assert r.received_power == pytest.approx(2.342298e-15, rel=1e-6)
        assert r.noise_factor == pytest.approx(10**0.3, rel=1e-12)
        assert r.system_temperature == pytest.approx(578.6261, rel=1e-6)
        assert r.bandwidth == pytest.approx(1e8, rel=1e-9)
        assert r.noise_power == pytest.approx(7.988795e-13, rel=1e-6)
        assert r.snr_in == pytest.approx(-25.3284, abs=1e-3)
        assert r.time_bandwidth_product == pytest.approx(1000.0, rel=1e-9)
        assert r.range_gain == pytest.approx(30.0, abs=1e-9)
        assert r.exposure_time == pytest.approx(3.38707, rel=1e-5)
        assert r.azimuth_samples == 2033
        assert isinstance(r.azimuth_samples, int)
        assert r.azimuth_gain == pytest.approx(33.0814, abs=1e-3)
        assert r.image_snr == pytest.approx(37.7530, abs=1e-3)

    def test_ten_times_the_rcs_adds_ten_db(self):
        base = link_budget(**AIRCRAFT)
        strong = link_budget(**AIRCRAFT, rcs=10.0)
        assert strong.received_power == pytest.approx(10 * base.received_power, rel=1e-12)
        assert strong.snr_in == pytest.approx(base.snr_in + 10.0, abs=1e-9)
        assert strong.image_snr == pytest.approx(base.image_snr + 10.0, abs=1e-9)
        assert strong.snr_in == pytest.approx(-15.3284, abs=1e-3)
        assert strong.image_snr == pytest.approx(47.7530, abs=1e-3)

    def test_ideal_receiver_and_reference_antenna(self):
        # F = 0 dB adds no receiver noise: T_sys = T_ant = 290 K
        r = link_budget(**AIRCRAFT, noise_figure=0.0, antenna_temperature=290.0)
        assert r.system_temperature == pytest.approx(290.0)

    def test_taylor_array_has_less_gain(self):
        sinc2 = link_budget(**AIRCRAFT)
        array = link_budget(**AIRCRAFT, beam_pattern="array", array=TAYLOR)
        assert array.gain < sinc2.gain
        assert array.received_power < sinc2.received_power

    def test_no_atmosphere_and_no_loss(self):
        r = link_budget(**AIRCRAFT, atmospheric_attenuation=0.0, system_loss=0.0)
        assert r.atmospheric_loss_factor == 1.0
        assert r.system_loss_factor == 1.0

    def test_output_fields_match_schema(self):
        # LinkBudgetOut is built from dataclasses.asdict(result) plus the latex strings
        names = {f.name for f in dataclasses.fields(LinkBudget)}
        assert names == set(LinkBudgetOut.model_fields) - {"latex"}

    def test_declares_five_steps(self):
        meta = link_budget.__stage__
        assert len(meta.steps) == 5
        assert "T_{ant}" in meta.steps[3].equation
        assert meta.steps[3].primitives == ("pulse_snr",)
        assert {p.name for p in meta.params} >= {"transmit_power", "rcs", "noise_figure"}


class TestValidation:
    def test_transmit_power(self):
        with pytest.raises(ValueError, match="transmit_power"):
            link_budget(**AIRCRAFT, transmit_power=0.0)

    def test_rcs(self):
        with pytest.raises(ValueError, match="rcs"):
            link_budget(**AIRCRAFT, rcs=0.0)

    def test_system_loss(self):
        with pytest.raises(ValueError, match="system_loss"):
            link_budget(**AIRCRAFT, system_loss=-1.0)

    def test_atmospheric_attenuation(self):
        with pytest.raises(ValueError, match="attenuation"):
            link_budget(**AIRCRAFT, atmospheric_attenuation=-1.0)

    def test_noise_figure(self):
        with pytest.raises(ValueError, match="noise_figure"):
            link_budget(**AIRCRAFT, noise_figure=-1.0)

    def test_antenna_temperature(self):
        with pytest.raises(ValueError, match="antenna_temperature"):
            link_budget(**AIRCRAFT, antenna_temperature=-1.0)

    def test_chirp_rate(self):
        with pytest.raises(ValueError, match="chirp_rate"):
            link_budget(**{**AIRCRAFT, "chirp_rate": 0.0})

    def test_array_mode_needs_the_array(self):
        with pytest.raises(ValueError, match="array"):
            link_budget(**AIRCRAFT, beam_pattern="array")


def test_curved_reference_range_and_gain():
    """S7.1, S7.2, S7.3, R-LNK-37, R-LNK-38: the reference range is R_c and N_a counts the arc.

    Hand calculation (CD): R_c = sqrt(300^2 + 200^2) = 360.5551275 m (eq. 8); the arc of one turn
    has floor(2 pi / 0.05 * 400) + 1 = 50 266 pulses (eq. 5). For the centre target of CD, the
    raw data grid sees the same range R_c and the two-way weight 1, so its received power is the
    link budget's for the same RCS (10 m^2).
    """
    scene = {**CD, "radiometry": "radar_equation"}
    body = {
        "platform": dataclasses.asdict(CD["platform"]),
        "antenna": dataclasses.asdict(CD["antenna"]),
        "chirp": dataclasses.asdict(CD["chirp"]),
        "trajectory": dataclasses.asdict(CD["trajectory"]),
        "rcs": 10.0,
    }
    response = TestClient(app).post("/stages/link_budget", json=body)
    assert response.status_code == 200
    budget = response.json()
    assert budget["beam_center_range"] == pytest.approx(360.5551275464, rel=1e-9)
    assert budget["azimuth_samples"] == 50266
    grid = raw_data_grid(**scenario_groups(RawDataParams(**scene, targets=[PointTarget(0.0, 0.0)])))
    assert grid.targets[0].received_power == pytest.approx(budget["received_power"], rel=1e-9)
