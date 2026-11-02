import math

import pytest

from sar_sim.render.latex import latex_number, link_budget_latex
from sar_sim.stages.link_budget import link_budget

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


class TestLatexNumber:
    def test_scientific_notation(self):
        assert latex_number(2.3422979e-15) == r"2.342\times10^{-15}"
        assert latex_number(29962.006) == r"2.996\times10^{4}"

    def test_fixed_notation(self):
        assert latex_number(578.626) == "578.6"
        assert latex_number(1000.0) == "1000"
        assert latex_number(0.0318928) == "0.03189"
        assert latex_number(1.9952623) == "1.995"

    def test_rounding_carries_into_the_next_digit(self):
        assert latex_number(9.9996) == "10.00"

    def test_zero_and_sign(self):
        assert latex_number(0.0) == "0"
        assert latex_number(-25.3284) == "-25.33"

    def test_digits(self):
        assert latex_number(1.380649e-23, digits=3) == r"1.38\times10^{-23}"


@pytest.fixture(scope="module")
def latex():
    return link_budget_latex(link_budget(**AIRCRAFT), 1000.0, 1.0, 290.0)


class TestLinkBudgetLatex:
    def test_keys(self, latex):
        assert set(latex) == {"received_power", "noise_power", "snr_in", "image_snr"}

    def test_received_power(self, latex):
        assert r"2.342\times10^{-15}" in latex["received_power"]
        assert latex["received_power"].startswith(r"P_r = \frac{1000 \cdot")

    def test_noise_power(self, latex):
        assert r"7.989\times10^{-13}" in latex["noise_power"]
        assert r"1.381\times10^{-23}" in latex["noise_power"]

    def test_snr_in(self, latex):
        assert "-25.33" in latex["snr_in"]

    def test_image_snr(self, latex):
        assert "37.75" in latex["image_snr"]
        assert "2033" in latex["image_snr"]


class TestValidation:
    def test_not_finite(self):
        with pytest.raises(ValueError, match="finite"):
            latex_number(float("nan"))

    def test_digits(self):
        with pytest.raises(ValueError, match="digits"):
            latex_number(1.0, digits=0)
