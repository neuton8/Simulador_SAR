"""The built-in presets of the web app (web/src/lib/scenario/presets.ts), pinned through the API.

R-PRE-03, R-PRE-06, R-PRE-07, R-PRE-23, R-PRE-24 and R-PRE-25.
"""

import math

import pytest
from fastapi.testclient import TestClient

from bodies import nest
from sar_sim.core.cache import MATRIX_CACHE, NODE_VIEW_CACHE
from sar_sim.main import app
from sar_sim.pipelines.rda import RDA_BLOCKS, RDA_SQUINT_BLOCKS

client = TestClient(app)

CENTRE = [(0.0, 0.0, 1.0)]


def _scene(duration, rate, sampling, h, v, f0, prf, length, height, look, squint):
    """SI scene from the table of presets.ts: µs, MHz/µs, MHz, km, GHz, degrees."""
    return {
        "altitude": h * 1e3,
        "look_angle": math.radians(look),
        "squint": math.radians(squint),
        "velocity": v,
        "carrier_frequency": f0 * 1e9,
        "antenna_length": length,
        "antenna_height": height,
        "prf": prf,
        "pulse_duration": duration * 1e-6,
        "chirp_rate": rate * 1e12,
        "sampling_rate": sampling * 1e6,
    }


# Taylor -30 dB in both planes: 64 x 1/64 m (azimuth) and 15 x 16 mm (elevation).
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

# R-PRE-06: the drone presets run the Back-projection pipeline (Range correlation, then this
# ground Back-projection); one centre target and a 48-px patch stay under the 2^27 work cap
# (R-PRE-25).
GROUND_BP = {
    "block": "backprojection",
    "grid": "ground",
    "region": "targets",
    "patch_size": 48,
    "window": "rectangular",
}

# name -> (scene, targets, blocks, (first_pulse, num_pulses, first_sample, num_samples)); a block is
# its name or a dict of node fields
PRESETS = {
    "x_band": (
        _scene(10, 10, 120, 10, 250, 9.4, 600, 1, 0.24, 70.5, 1),
        CENTRE,
        RDA_BLOCKS,
        (-3551, 4591, 23382, 1231),
    ),
    "x_band_array": (
        {
            **_scene(10, 10, 120, 10, 250, 9.4, 750, 1, 0.24, 70.5, 1),
            "beam_pattern": "array",
            "array": TAYLOR,
        },
        CENTRE,
        RDA_BLOCKS,
        (-5905, 8666, 23382, 1254),
    ),
    "t5_0": (
        _scene(25, 0.25, 7.5, 10, 150, 5.3, 104, 3.32, 0.3, 60, 0),
        CENTRE,
        RDA_BLOCKS,
        (-237, 475, 906, 190),
    ),
    "t5_228": (
        _scene(25, 0.25, 7.5, 10, 150, 5.3, 104, 3.32, 0.3, 57.2, 22.8),
        CENTRE,
        RDA_SQUINT_BLOCKS,
        (-5639, 515, 901, 204),
    ),
    "t6_35": (
        _scene(2.5, 20, 60, 10, 150, 5.3, 100, 3.32, 0.3, 59.9, 3.5),
        CENTRE,
        RDA_SQUINT_BLOCKS,
        (-1041, 457, 7914, 168),
    ),
    "t6_219": (
        _scene(2.5, 20, 60, 10, 150, 5.3, 100, 3.32, 0.3, 57.4, 21.9),
        CENTRE,
        RDA_SQUINT_BLOCKS,
        (-5221, 491, 7879, 261),
    ),
    "drone": (
        _scene(1, 200, 240, 0.5, 20, 9.6, 500, 0.1, 0.1, 45, 0),
        [(0.0, 0.0, 1.0), (-20.0, -30.0, 1.0), (25.0, 40.0, 1.0)],
        RDA_SQUINT_BLOCKS,
        (-6039, 12605, 978, 382),
    ),
    "circle_drone": (
        {
            **_scene(2, 50, 120, 0.2, 15, 9.6, 400, 0.1, 0.1, 45, 0),
            "trajectory": {
                "kind": "circular",
                "radius": 300.0,
                "start_angle": 0.0,
                "arc_span": 2 * math.pi,
            },
        },
        CENTRE,
        ["range_correlation", GROUND_BP],
        (0, 50266, 168, 242),
    ),
    "helix_drone": (
        {
            **_scene(2, 50, 120, 0.2, 15, 9.6, 400, 0.1, 0.1, 45, 0),
            "trajectory": {
                "kind": "helical",
                "radius": 300.0,
                "start_angle": 0.0,
                "arc_span": 2 * math.pi,
                "pitch": 20.0,
            },
        },
        CENTRE,
        ["range_correlation", GROUND_BP],
        (0, 50266, 168, 251),
    ),
    "ers": (
        _scene(37.12, 0.41891, 18.96, 790, 7030, 5.3, 1679.9, 10, 1, 20.3, 0),
        CENTRE,
        RDA_BLOCKS,
        (-1139, 2279, 106190, 708),
    ),
    "radarsat": (
        _scene(41.75, 0.72135, 32.317, 798, 7062, 5.3, 1256.98, 15, 1.5, 37.8, -1.584),
        CENTRE,
        RDA_SQUINT_BLOCKS,
        (4292, 1359, 217123, 1397),
    ),
    "uavsar": (
        _scene(30, 2.6667, 100, 8, 230, 1.2575, 320, 1.6, 0.5, 45, 0),
        CENTRE,
        RDA_BLOCKS,
        (-2363, 4727, 6047, 3087),
    ),
}
NAMES = list(PRESETS)
FOCUS_NAMES = [n for n in NAMES if n != "uavsar"]
# Presets whose run takes 1 s or more; the others stay in the quick loop (-m "not slow").
SLOW_FOCUS = {"drone", "circle_drone", "helix_drone", "radarsat", "x_band", "x_band_array"}
SLOW_FOCUS_WITH_NOISE = {
    "drone",
    "circle_drone",
    "helix_drone",
    "ers",
    "radarsat",
    "x_band",
    "x_band_array",
}
# Curved-trajectory presets: live ground Back-projection (R-PRE-25).
CURVED = {"circle_drone", "helix_drone"}


def _focus_cases(slow: set[str]) -> list:
    """``FOCUS_NAMES`` as parametrize cases, the names in ``slow`` marked slow."""
    return [pytest.param(n, marks=pytest.mark.slow) if n in slow else n for n in FOCUS_NAMES]


GENERIC = {
    "transmit_power": 1000.0,
    "system_loss": 3.0,
    "atmospheric_attenuation": 1.3e-5,
    "noise_figure": 3.0,
    "antenna_temperature": 290.0,
}
# Link budget of presets.ts in SI (alpha in dB/m): published peak power, UAVSAR's noise figure,
# alpha with 2 alpha R ~ 0.1 dB on the satellites.
HARDWARE = {name: GENERIC for name in PRESETS} | {
    "ers": {**GENERIC, "transmit_power": 4800.0, "atmospheric_attenuation": 6e-8},
    "radarsat": {**GENERIC, "transmit_power": 5000.0, "atmospheric_attenuation": 5e-8},
    "uavsar": {
        **GENERIC,
        "transmit_power": 3100.0,
        "noise_figure": 2.25,
        "atmospheric_attenuation": 6e-6,
    },
}
# Ideal image SNR (dB) of a 10 m^2 target at the scene centre.
IMAGE_SNR = {
    "x_band": 47.7530,
    "x_band_array": 47.0027,
    "t5_0": 56.5378,
    "t5_228": 56.8728,
    "t6_35": 46.3897,
    "t6_219": 46.6763,
    "drone": 79.9892,
    "circle_drone": 104.8269,
    "helix_drone": 104.5570,
    "ers": 27.3595,
    "radarsat": 29.6888,
    "uavsar": 68.8320,
}


def _targets(targets):
    return [
        {"along_track": x, "cross_track": y, "amplitude": a, "rcs": 10.0} for x, y, a in targets
    ]


def _body(name):
    scene, targets, _, _ = PRESETS[name]
    return nest(
        {
            "beam_pattern": "sinc2",
            **scene,
            **HARDWARE[name],
            "radiometry": "radar_equation",
            "targets": _targets(targets),
        }
    )


@pytest.fixture(autouse=True)
def clear_caches():
    MATRIX_CACHE.clear()
    NODE_VIEW_CACHE.clear()


@pytest.mark.parametrize("name", NAMES)
def test_scene_geometry(name):
    response = client.post("/stages/scene_geometry", json=nest(PRESETS[name][0]))
    assert response.status_code == 200


@pytest.mark.parametrize("name", NAMES)
def test_raw_data_grid(name):
    response = client.post("/stages/raw_data_grid", json=_body(name))
    assert response.status_code == 200
    data = response.json()
    grid = (data["first_pulse"], data["num_pulses"], data["first_sample"], data["num_samples"])
    assert grid == PRESETS[name][3]
    assert data["num_pulses"] * data["num_samples"] <= 2**24
    assert data["targets"][0]["image_snr"] == pytest.approx(IMAGE_SNR[name], abs=1e-3)


@pytest.mark.parametrize("name", NAMES)
def test_link_budget(name):
    body = {**PRESETS[name][0], **HARDWARE[name], "rcs": 10.0}
    response = client.post("/stages/link_budget", json=nest(body))
    assert response.status_code == 200
    assert response.json()["image_snr"] == pytest.approx(IMAGE_SNR[name], abs=1e-3)


@pytest.mark.parametrize("name", _focus_cases(SLOW_FOCUS))
def test_focuses(name):
    # UAVSAR is left out: about 60 s and 2 GiB per run.
    blocks = PRESETS[name][2]
    nodes = [{"id": "raw", "block": "raw_data"}]
    previous = "raw"
    for b in blocks:
        spec = {"block": b} if isinstance(b, str) else dict(b)
        nodes.append({"id": spec["block"], **spec, "input": previous})
        previous = spec["block"]
    nodes.append({"id": "pta", "block": "point_target_analysis_2d", "input": previous})
    response = client.post("/processing/run", json={"scenario": _body(name), "nodes": nodes})
    assert response.status_code == 200
    if name in CURVED:
        assert response.json()["mode"] == "live"  # S2.3, R-PRE-25
    by_id = {n["id"]: n for n in response.json()["nodes"]}
    assert {n["status"] for n in by_id.values()} == {"done"}, by_id
    targets = by_id["pta"]["analysis"]["targets"]
    assert len(targets) == len(PRESETS[name][1])
    for t in targets:
        assert t["error"] is None
        assert abs(t["azimuth_error"]) < 0.2
        assert abs(t["range_error"]) < 0.2
        assert t["measured_snr"] is None
        if name == "circle_drone":
            # S2.4, S2.5: docs/theory/curved-trajectories.md Test-case candidates, eq. (22).
            assert t["irw_range"] == pytest.approx(6.7281e-3, rel=0.1)
            assert t["irw_azimuth"] == pytest.approx(6.7281e-3, rel=0.1)
            assert t["pslr_range"] == pytest.approx(-7.900, abs=1)
            assert t["pslr_azimuth"] == pytest.approx(-7.900, abs=1)
        elif name == "helix_drone":
            # S2.6: the measured widths follow the expected ones.
            assert t["irw_range"] == pytest.approx(t["expected_irw_range"], rel=0.1)
            assert t["irw_azimuth"] == pytest.approx(t["expected_irw_azimuth"], rel=0.1)


def _run(name, raw):
    """Point-target analysis and simulated targets of a preset's chain run from a Raw data node."""
    nodes = [raw]
    previous = "raw"
    for b in PRESETS[name][2]:
        spec = {"block": b} if isinstance(b, str) else dict(b)
        nodes.append({"id": spec["block"], **spec, "input": previous})
        previous = spec["block"]
    nodes.append({"id": "pta", "block": "point_target_analysis_2d", "input": previous})
    response = client.post("/processing/run", json={"scenario": _body(name), "nodes": nodes})
    assert response.status_code == 200
    by_id = {n["id"]: n for n in response.json()["nodes"]}
    assert {n["status"] for n in by_id.values()} == {"done"}, by_id
    analysis = by_id["pta"]["analysis"]
    assert len(analysis["targets"]) == len(PRESETS[name][1])
    assert all(t["error"] is None for t in analysis["targets"])
    return analysis, response.json()["targets"]


def _targets_of_run(name, raw):
    """Point-target analysis targets of a preset's chain run from the given Raw data node."""
    return _run(name, raw)[0]["targets"]


@pytest.mark.parametrize("name", _focus_cases(SLOW_FOCUS_WITH_NOISE))
def test_focuses_with_noise(name):
    # The X-band presets keep a noise-free azimuth bias of about +0.13 m, so the noise is judged
    # by how far it moves each peak from the noise-free run (seed 1).
    clean = _targets_of_run(name, {"id": "raw", "block": "raw_data"})
    analysis, simulated = _run(
        name, {"id": "raw", "block": "raw_data", "noise": "gaussian", "noise_seed": 1}
    )
    noisy = analysis["targets"]
    for c, n in zip(clean, noisy, strict=True):
        assert abs(n["azimuth_error"] - c["azimuth_error"]) < 0.1 * n["irw_azimuth"]
        assert abs(n["range_error"] - c["range_error"]) < 0.1 * n["irw_range"]
    # The drone's own RDA skirt (about -71 dB below its 80 dB peak) sits above the noise in the
    # floor box, so it reads about 11 dB low; the other presets stay within 0.6 dB.
    # The 48-px ground patch reads its measured SNR about 88 dB below the ideal (17.0 against
    # 104.8 dB on the circle at HEAD 2f71e01): an open PTA question in docs/DECISIONS.md.
    if name not in {"drone", *CURVED}:
        for t, s in zip(noisy, simulated, strict=True):
            expected = s["image_snr"] + analysis["range_snr_loss"] + analysis["azimuth_snr_loss"]
            assert abs(t["measured_snr"] - expected) < 1.0
