import pytest

from sar_sim.core.catalog import load_catalog
from sar_sim.model import chapters
from sar_sim.model.chapters import BLOCK_STORIES, processing_block_order, processing_chapters
from sar_sim.model.nodes import NODES
from sar_sim.model.types import BlockStory

BLOCKS = [
    "range_fft",
    "range_compression",
    "squint_correction",
    "range_ifft",
    "azimuth_fft",
    "rcmc",
    "azimuth_compression",
    "azimuth_ifft",
    "azimuth_correlation",
    "range_correlation",
    "backprojection",
    "point_target_analysis_2d",
]


def test_processing_block_order():
    load_catalog()
    assert processing_block_order() == BLOCKS


def test_every_block_has_a_story():
    load_catalog()
    assert set(BLOCK_STORIES) == set(processing_block_order())


def test_titles_from_the_blocks():
    load_catalog()
    assert [c.title for c in processing_chapters(NODES)] == [
        "Range FFT",
        "Range matched filter",
        "Squint correction",
        "Range IFFT",
        "Azimuth FFT",
        "RCMC",
        "Azimuth matched filter",
        "Azimuth IFFT",
        "Azimuth correlation",
        "Range correlation",
        "Back-projection",
        "Point-target analysis",
    ]


def test_missing_story(monkeypatch):
    load_catalog()
    monkeypatch.delitem(chapters.BLOCK_STORIES, "rcmc")
    with pytest.raises(ValueError, match="'rcmc' has no chapter"):
        processing_chapters(NODES)


def test_stale_story(monkeypatch):
    load_catalog()
    monkeypatch.setitem(chapters.BLOCK_STORIES, "nope", BlockStory("Text."))
    with pytest.raises(ValueError, match=r"in no pipeline: \['nope'\]"):
        processing_chapters(NODES)
