import numpy as np
import pytest

from sar_sim.core import blocks, registry
from sar_sim.core.blocks import (
    BLOCK_CATEGORIES,
    CHUNK_AXES,
    AxisState,
    Domains,
    ProcessingData,
    col_span,
    domain_mismatch,
    get_block,
    list_blocks,
    output_domains,
    row_span,
)
from sar_sim.core.catalog import load_catalog
from sar_sim.core.registry import Param, primitive, stage

ANY = Domains(None, None)
TIME = Domains("time", "time")
FREQ = Domains("frequency", "time")


@pytest.fixture
def isolated(monkeypatch):
    monkeypatch.setattr(blocks, "_BLOCKS", {})
    monkeypatch.setattr(registry, "_STAGES", {})
    monkeypatch.setattr(registry, "_PRIMITIVES", {})


def _stage(name="dummy_stage"):
    @primitive(name=f"{name}_prim", group="signal", equation="y = x", symbols={"x": "input"})
    def prim(x):
        """Return x."""
        return x

    @stage(name=name, title="Dummy", primitives=[prim], params=[Param("x", "s")])
    def fn(x):
        """Dummy stage."""
        return x

    return fn


def _block(name="dummy", **kwargs):
    args = {"title": "Dummy", "category": "transform", "accepts": ANY, "produces": ANY}
    args.update(kwargs)
    fn = args.pop("fn", None) or _stage(f"{name}_stage")
    return blocks.block(name=name, **args)(fn)


@pytest.mark.usefixtures("isolated")
class TestBlockDecorator:
    def test_returns_the_function_and_attaches_meta(self):
        fn = _block()
        assert fn.__block__.name == "dummy"
        assert fn.__block__.stage == "dummy_stage"
        assert get_block("dummy") is fn.__block__

    def test_chunk_defaults_to_whole(self):
        assert _block().__block__.chunk == "whole"

    @pytest.mark.parametrize("chunk", CHUNK_AXES)
    def test_chunk_is_stored(self, chunk):
        assert _block(chunk=chunk).__block__.chunk == chunk

    def test_unknown_chunk_raises(self):
        with pytest.raises(ValueError, match="chunk must be one of"):
            _block(chunk="tiles")

    def test_stage_argument_names_the_stage(self):
        owner = _stage("owner")

        def source(x):
            return x

        blocks.block(name="src", title="Src", category="source", produces=TIME, stage=owner)(source)
        assert get_block("src").stage == "owner"

    def test_name_must_not_be_empty(self):
        with pytest.raises(ValueError, match="empty"):
            _block(name="")

    def test_name_must_be_unique(self):
        _block()
        with pytest.raises(ValueError, match="already registered"):
            _block()

    def test_title_must_not_be_empty(self):
        with pytest.raises(ValueError, match="title"):
            _block(title="")

    def test_category_must_be_known(self):
        with pytest.raises(ValueError, match="category"):
            _block(category="nope")

    def test_source_cannot_accept_an_input(self):
        with pytest.raises(ValueError, match="cannot accept"):
            _block(category="source", accepts=ANY, produces=TIME)

    def test_source_must_produce_both_axes(self):
        with pytest.raises(ValueError, match="both axes"):
            _block(category="source", accepts=None, produces=Domains("time", None))

    def test_non_source_must_declare_accepts(self):
        with pytest.raises(ValueError, match="accepts"):
            _block(accepts=None)

    def test_scenario_names_must_be_unique(self):
        with pytest.raises(ValueError, match="repeats"):
            _block(scenario=("a", "a"))

    def test_function_must_be_a_stage(self):
        def plain(x):
            return x

        with pytest.raises(ValueError, match="registered stage"):
            blocks.block(name="p", title="P", category="transform", accepts=ANY, produces=ANY)(
                plain
            )


@pytest.mark.usefixtures("isolated")
class TestLookup:
    def test_unknown_block(self):
        with pytest.raises(KeyError, match="Unknown block"):
            get_block("missing")

    def test_list_follows_the_category_order(self):
        _block("zeta", category="analysis")
        _block("beta", category="transform")
        _block("alpha", category="transform")
        _block("src", category="source", accepts=None, produces=TIME)
        assert [b.name for b in list_blocks()] == ["src", "alpha", "beta", "zeta"]
        assert BLOCK_CATEGORIES.index("source") < BLOCK_CATEGORIES.index("analysis")


@pytest.mark.usefixtures("isolated")
class TestDomains:
    def test_none_keeps_the_given_axis(self):
        _block("rc", produces=Domains(None, None))
        assert output_domains(get_block("rc"), FREQ) == FREQ

    def test_produced_axis_overrides(self):
        _block("fft", produces=Domains("frequency", None))
        assert output_domains(get_block("fft"), TIME) == Domains("frequency", "time")

    def test_source_returns_produces(self):
        _block("src", category="source", accepts=None, produces=TIME)
        assert output_domains(get_block("src"), None) == TIME

    def test_mismatch_is_none_when_accepted(self):
        _block("rc", accepts=Domains("frequency", None))
        assert domain_mismatch(get_block("rc"), FREQ) is None

    def test_range_mismatch_message(self):
        _block("rc", accepts=Domains("frequency", None))
        assert domain_mismatch(get_block("rc"), TIME) == "needs range frequency, got range time"

    def test_both_axes_are_joined(self):
        _block("both", accepts=Domains("frequency", "frequency"))
        assert domain_mismatch(get_block("both"), TIME) == (
            "needs range frequency, got range time; needs azimuth frequency, got azimuth time"
        )


class TestCatalogBlocks:
    def test_registered_blocks(self):
        load_catalog()
        by_name = {b.name: b for b in list_blocks()}
        assert set(by_name) == {
            "raw_data",
            "real_data",
            "range_fft",
            "range_ifft",
            "azimuth_fft",
            "azimuth_ifft",
            "range_compression",
            "range_correlation",
            "squint_correction",
            "rcmc",
            "azimuth_compression",
            "azimuth_correlation",
            "backprojection",
            "point_target_analysis_2d",
        }
        assert by_name["raw_data"].accepts is None
        assert by_name["raw_data"].produces == TIME
        assert by_name["range_fft"].accepts == Domains("time", None)
        assert by_name["range_fft"].produces == Domains("frequency", None)
        assert by_name["azimuth_fft"].accepts == Domains(None, "time")
        assert by_name["azimuth_fft"].produces == Domains(None, "frequency")
        assert by_name["range_ifft"].accepts == Domains("frequency", None)
        assert by_name["azimuth_ifft"].accepts == Domains(None, "frequency")
        assert by_name["range_compression"].accepts == Domains("frequency", None)
        assert by_name["range_compression"].produces == ANY
        assert by_name["squint_correction"].accepts == Domains("frequency", "time")
        assert by_name["rcmc"].accepts == Domains("time", "frequency")
        assert by_name["azimuth_compression"].accepts == Domains("time", "frequency")
        assert by_name["range_correlation"].accepts == Domains("time", None)
        assert by_name["azimuth_correlation"].accepts == TIME
        assert by_name["point_target_analysis_2d"].accepts == TIME

    def test_chunk_axes(self):
        load_catalog()
        assert {b.name: b.chunk for b in list_blocks()} == {
            "raw_data": "rows",
            "real_data": "rows",
            "range_fft": "rows",
            "range_ifft": "rows",
            "azimuth_fft": "columns",
            "azimuth_ifft": "columns",
            "range_compression": "rows",
            "range_correlation": "rows",
            "squint_correction": "rows",
            "rcmc": "rows",
            "azimuth_compression": "rows",
            "azimuth_correlation": "columns",
            "backprojection": "matrix",
            "point_target_analysis_2d": "whole",
        }


class TestSpans:
    def test_spans_follow_the_offsets(self):
        axis = AxisState("time", 1.0, 0, 10, 10)
        chunk = ProcessingData(
            np.zeros((3, 4), np.complex64), axis, axis, row_offset=5, col_offset=2
        )
        assert row_span(chunk) == slice(5, 8)
        assert col_span(chunk) == slice(2, 6)

    def test_whole_matrix_spans_start_at_zero(self):
        axis = AxisState("time", 1.0, 0, 10, 10)
        whole = ProcessingData(np.zeros((6, 4), np.complex64), axis, axis)
        assert row_span(whole) == slice(0, 6)
        assert col_span(whole) == slice(0, 4)


@pytest.mark.usefixtures("isolated")
class TestSink:
    def test_analysis_blocks_are_sinks(self):
        _block("ana", category="analysis")
        assert get_block("ana").sink is True

    def test_other_blocks_are_not(self):
        _block("t")
        assert get_block("t").sink is False
