from sar_sim.core.blocks import Domains
from sar_sim.core.catalog import load_catalog
from sar_sim.core.pipelines import get_pipeline, list_pipelines
from sar_sim.pipelines.rda import RDA_BLOCKS

TIME = Domains("time", "time")


def test_rda_chain():
    load_catalog()
    rda = get_pipeline("rda")
    assert rda.blocks == RDA_BLOCKS
    assert RDA_BLOCKS == (
        "range_fft",
        "range_compression",
        "range_ifft",
        "azimuth_fft",
        "rcmc",
        "azimuth_compression",
        "azimuth_ifft",
    )
    assert rda.accepts == rda.produces == TIME
    assert rda.title == "Range-Doppler algorithm"


def test_only_the_rda_is_registered():
    load_catalog()
    assert [p.name for p in list_pipelines()] == ["rda"]
