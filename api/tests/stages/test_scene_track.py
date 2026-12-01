"""Tests of the scene track record of circular and helical trajectories (R-SCN-55 to R-SCN-57).

Equation numbers refer to docs/theory/curved-trajectories.md. Scenario CD ("circular drone") and
H1 (the helical drone HD cut to one turn) come from tests/scenes.py.
"""

import dataclasses
import math

import numpy as np
import pytest

from sar_sim.stages.scene_geometry import scene_track
from scenes import CD, HD

H1_TRAJECTORY = dataclasses.replace(HD["trajectory"], arc_span=2 * math.pi)


def _cd():
    return scene_track(CD["platform"], CD["antenna"], CD["trajectory"])


def _h1():
    return scene_track(HD["platform"], HD["antenna"], H1_TRAJECTORY)


def test_centre_range_and_depression():
    """R-SCN-57, docs/theory/curved-trajectories.md eq. (8): R_c and psi at mid-arc."""
    cd = _cd()
    h1 = _h1()
    assert cd.centre_range == pytest.approx(360.555, rel=1e-5)
    assert cd.depression_angle == pytest.approx(0.588003, abs=1e-5)
    assert h1.centre_range == pytest.approx(366.197, rel=1e-5)
    assert h1.mid_altitude == pytest.approx(210.0, rel=1e-12)


def test_arc_time_and_pulses():
    """R-SCN-56, docs/theory/curved-trajectories.md eq. (5): T_arc = r_c * arc_span / V and N."""
    cd = _cd()
    assert cd.arc_duration == pytest.approx(125.664, rel=1e-5)
    assert cd.num_pulses == 50266


def test_climb_rate():
    """R-SCN-56, docs/theory/curved-trajectories.md eq. (4): v_z is 0 on a circle."""
    assert _cd().climb_rate == 0.0
    assert _h1().climb_rate == pytest.approx(0.159155, rel=1e-5)


def test_helix_polyline_ends():
    """R-SCN-55, docs/theory/curved-trajectories.md eq. (2), (3): the helix polyline ends."""
    positions = _h1().positions
    np.testing.assert_allclose(positions[0], (300.0, 300.0, 200.0), atol=1e-6)
    np.testing.assert_allclose(positions[-1], (300.0, 300.0, 220.0), atol=1e-6)


def test_circle_points_on_the_circle():
    """R-SCN-55, docs/theory/curved-trajectories.md eq. (2): every point lies on the circle."""
    cd = _cd()
    assert 2 <= len(cd.positions) <= 256
    for x, y, z in cd.positions:
        assert math.hypot(x, y - 300.0) == pytest.approx(300.0, abs=1e-6)
        assert z == pytest.approx(200.0, abs=1e-6)
    np.testing.assert_array_equal(cd.scene_centre, (0.0, 300.0, 0.0))
