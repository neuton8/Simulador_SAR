from sar_sim.core.blocks import Domains
from sar_sim.core.catalog import load_catalog
from sar_sim.core.pipelines import get_pipeline, list_pipelines
from sar_sim.pipelines.rda import RDA_BLOCKS, RDA_SQUINT_BLOCKS, RDA_TIME_BLOCKS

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


def test_squinted_rda_chain():
    load_catalog()
    pipeline = get_pipeline("rda_squint")
    assert pipeline.blocks == RDA_SQUINT_BLOCKS
    assert pipeline.title == "Squinted RDA"
    assert pipeline.accepts == pipeline.produces == TIME


def test_the_rdas_are_registered():
    load_catalog()
    assert [p.name for p in list_pipelines()] == ["backprojection", "rda", "rda_squint", "rda_time"]


def test_time_domain_rda():
    load_catalog()
    pipeline = get_pipeline("rda_time")
    assert pipeline.blocks == RDA_TIME_BLOCKS
    assert RDA_TIME_BLOCKS == (
        "range_correlation",
        "azimuth_fft",
        "rcmc",
        "azimuth_ifft",
        "azimuth_correlation",
    )
    assert pipeline.title == "Time-domain RDA"
    assert pipeline.accepts == pipeline.produces == TIME
