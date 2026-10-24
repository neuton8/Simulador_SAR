from dataclasses import dataclass

import numpy as np
import pytest

from sar_sim.core import blocks, registry
from sar_sim.core.blocks import AxisState, Domains, ProcessingData, block
from sar_sim.core.cache import LruCache
from sar_sim.core.graph import MAX_NODES, NodeSpec, evaluate, node_keys, order_graph
from sar_sim.core.registry import primitive, stage

TIME = Domains("time", "time")


@dataclass(frozen=True)
class Report:
    total: complex
    nbytes: int = 16


@pytest.fixture(autouse=True)
def test_blocks(monkeypatch):
    monkeypatch.setattr(blocks, "_BLOCKS", {})
    monkeypatch.setattr(registry, "_STAGES", {})
    monkeypatch.setattr(registry, "_PRIMITIVES", {})

    @primitive(name="p", group="signal", equation="y = x", symbols={"x": "input"})
    def p(x):
        """Return x."""
        return x

    def make(name):
        return stage(name=name, title=name, primitives=[p])

    calls = []

    def data(array, domain="time"):
        axis = AxisState(domain, 1.0, 0, array.shape[1], array.shape[1])
        return ProcessingData(
            array, AxisState("time", 1.0, 0, array.shape[0], array.shape[0]), axis
        )

    @block(name="src", title="Src", category="source", produces=TIME)
    @make("src")
    def src():
        calls.append("src")
        return data(np.ones((2, 3), dtype=np.complex64))

    @block(
        name="fft_r",
        title="Fft r",
        category="transform",
        accepts=Domains("time", None),
        produces=Domains("frequency", None),
    )
    @make("fft_r")
    def fft_r(x):
        calls.append("fft_r")
        return data(x.data * 2, "frequency")

    @block(
        name="scale",
        title="Scale",
        category="range",
        accepts=Domains(None, None),
        produces=Domains(None, None),
    )
    @make("scale")
    def scale(x, k=1.0):
        calls.append("scale")
        if k < 0:
            raise ValueError("k must be >= 0.")
        return ProcessingData(x.data * k, x.azimuth, x.range)

    @block(
        name="sum",
        title="Sum",
        category="analysis",
        accepts=Domains(None, None),
        produces=Domains(None, None),
    )
    @make("sum")
    def total(x):
        calls.append("sum")
        return Report(complex(x.data.sum()))

    return calls


def _spec(id, block, input=None, **params):
    return NodeSpec(id, block, input, params)


def _cache():
    return LruCache(16, 2**20, lambda d: d.nbytes)


class TestOrderGraph:
    def test_empty(self):
        with pytest.raises(ValueError, match="at least one node"):
            order_graph([])

    def test_too_many_nodes(self):
        nodes = [_spec("src", "src")] + [_spec(f"n{i}", "scale", "src") for i in range(MAX_NODES)]
        with pytest.raises(ValueError, match=f"At most {MAX_NODES} nodes, got {MAX_NODES + 1}"):
            order_graph(nodes)

    def test_duplicate_id(self):
        with pytest.raises(ValueError, match="Duplicate node id 'a'"):
            order_graph([_spec("a", "src"), _spec("a", "scale", "a")])

    def test_unknown_block(self):
        with pytest.raises(ValueError, match="Unknown block 'nope'"):
            order_graph([_spec("a", "nope")])

    def test_needs_one_source(self):
        with pytest.raises(ValueError, match="exactly one source node, got 0"):
            order_graph([_spec("a", "scale", "a")])
        with pytest.raises(ValueError, match="exactly one source node, got 2"):
            order_graph([_spec("a", "src"), _spec("b", "src")])

    def test_source_cannot_have_an_input(self):
        with pytest.raises(ValueError, match="Source node 'a' cannot have an input"):
            order_graph([_spec("a", "src", "b"), _spec("b", "scale", "a")])

    def test_node_needs_an_input(self):
        with pytest.raises(ValueError, match="Node 'b' needs an input"):
            order_graph([_spec("a", "src"), _spec("b", "scale")])

    def test_unknown_input(self):
        with pytest.raises(ValueError, match="Node 'b' reads unknown node 'zz'"):
            order_graph([_spec("a", "src"), _spec("b", "scale", "zz")])

    def test_cycle(self):
        nodes = [_spec("a", "src"), _spec("b", "scale", "c"), _spec("c", "scale", "b")]
        with pytest.raises(ValueError, match="not connected to the source"):
            order_graph(nodes)

    def test_domain_mismatch(self):
        nodes = [_spec("a", "src"), _spec("b", "fft_r", "a"), _spec("c", "fft_r", "b")]
        with pytest.raises(
            ValueError,
            match=r"Node 'c' \(Fft r\) needs range time, got range frequency from node 'b'",
        ):
            order_graph(nodes)

    def test_fan_out_order_follows_the_request(self):
        nodes = [
            _spec("c", "scale", "a"),
            _spec("b", "scale", "src"),
            _spec("a", "scale", "src"),
            _spec("src", "src"),
        ]
        assert [n.id for n in order_graph(nodes)] == ["src", "b", "a", "c"]


class TestSinks:
    def test_nothing_reads_a_sink(self):
        nodes = [_spec("src", "src"), _spec("s", "sum", "src"), _spec("c", "scale", "s")]
        with pytest.raises(ValueError, match="reads node 's', but Sum has no output"):
            order_graph(nodes)

    def test_a_sink_can_be_a_leaf(self):
        order = order_graph([_spec("src", "src"), _spec("s", "sum", "src")])
        assert [n.id for n in order] == ["src", "s"]


class TestNodeKeys:
    def _graph(self, a_k=2.0):
        return order_graph(
            [
                _spec("src", "src"),
                _spec("a", "scale", "src", k=a_k),
                _spec("b", "scale", "src", k=3.0),
                _spec("c", "scale", "a"),
            ]
        )

    def test_same_graph_same_keys(self):
        assert node_keys(self._graph(), "s") == node_keys(self._graph(), "s")

    def test_ids_do_not_matter(self):
        renamed = order_graph([_spec("src", "src"), _spec("z", "scale", "src", k=2.0)])
        base = order_graph([_spec("src", "src"), _spec("a", "scale", "src", k=2.0)])
        assert node_keys(renamed, "s")["z"] == node_keys(base, "s")["a"]

    def test_params_change_descendants_only(self):
        before = node_keys(self._graph(2.0), "s")
        after = node_keys(self._graph(5.0), "s")
        assert before["src"] == after["src"]
        assert before["b"] == after["b"]
        assert before["a"] != after["a"]
        assert before["c"] != after["c"]

    def test_scenario_changes_all(self):
        a, b = node_keys(self._graph(), "s1"), node_keys(self._graph(), "s2")
        assert all(a[k] != b[k] for k in a)


class TestEvaluate:
    def _setup(self):
        order = order_graph(
            [_spec("src", "src"), _spec("a", "scale", "src", k=3.0), _spec("f", "fft_r", "a")]
        )
        return {n.id: n for n in order}, node_keys(order, "s")

    def test_values(self):
        nodes, keys = self._setup()
        out = evaluate("f", nodes, keys, {}, _cache())
        np.testing.assert_allclose(out.data, np.full((2, 3), 6.0))
        assert out.range.domain == "frequency"

    def test_second_call_hits_the_cache(self, test_blocks):
        nodes, keys = self._setup()
        cache = _cache()
        evaluate("f", nodes, keys, {}, cache)
        misses = cache.misses
        evaluate("f", nodes, keys, {}, cache)
        assert cache.misses == misses
        assert cache.hits >= 1
        assert test_blocks == ["src", "scale", "fft_r"]

    def test_shared_upstream_is_computed_once(self, test_blocks):
        order = order_graph(
            [
                _spec("src", "src"),
                _spec("a", "scale", "src", k=2.0),
                _spec("b", "scale", "src", k=4.0),
            ]
        )
        nodes, keys, cache = {n.id: n for n in order}, node_keys(order, "s"), _cache()
        evaluate("a", nodes, keys, {}, cache)
        evaluate("b", nodes, keys, {}, cache)
        assert test_blocks.count("src") == 1

    def test_sink_returns_its_report_and_is_cached(self, test_blocks):
        order = order_graph([_spec("src", "src"), _spec("s", "sum", "src")])
        nodes, keys, cache = {n.id: n for n in order}, node_keys(order, "s"), _cache()
        assert evaluate("s", nodes, keys, {}, cache) == Report(6 + 0j)
        hits = cache.hits
        assert evaluate("s", nodes, keys, {}, cache) == Report(6 + 0j)
        assert cache.hits == hits + 1
        assert test_blocks.count("sum") == 1

    def test_block_error_propagates(self):
        order = order_graph([_spec("src", "src"), _spec("a", "scale", "src", k=-1.0)])
        with pytest.raises(ValueError, match="k must be"):
            evaluate("a", {n.id: n for n in order}, node_keys(order, "s"), {}, _cache())
