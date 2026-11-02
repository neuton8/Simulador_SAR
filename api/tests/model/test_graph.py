import dataclasses

import pytest

from sar_sim.core.registry import get_stage
from sar_sim.model.graph import (
    build_model,
    placed_primitives,
    review_of,
    validate_model,
)
from sar_sim.model.types import BranchTag, Edge, Node, Note, Review


def _replace_node(graph, node_id, **changes):
    return tuple(dataclasses.replace(n, **changes) if n.id == node_id else n for n in graph.nodes)


class TestBuildModel:
    def test_counts(self):
        g = build_model()
        assert len(g.lanes) == 10
        assert len(g.branches) == 5
        assert len(g.notes) == 18
        assert len(g.nodes) == 68
        assert len(g.edges) == 131
        assert len(g.chapters) == 7
        assert len(g.reviews) == 4

    def test_kinds(self):
        kinds = [n.kind for n in build_model().nodes]
        assert kinds.count("input") == 23
        assert kinds.count("primitive") == 42
        assert kinds.count("step") == 3

    def test_cached(self):
        assert build_model() is build_model()

    def test_primitives_placed(self):
        expected = set(get_stage("raw_data_source").primitives) | {
            "aperture_directivity",
            "taper_efficiency",
            "element_positions",
        }
        assert placed_primitives(build_model()) == expected

    def test_review_default(self):
        assert review_of(build_model(), "range_gate") == Review("unreviewed")


class TestValidation:
    def _bad(self, **changes):
        return dataclasses.replace(build_model(), **changes)

    def test_duplicate_node_id(self):
        g = build_model()
        chirp = next(n for n in g.nodes if n.id == "chirp")
        bad = self._bad(nodes=(*g.nodes, dataclasses.replace(chirp, order=9)))
        with pytest.raises(ValueError, match="Duplicate node id"):
            validate_model(bad)

    def test_unknown_lane(self):
        bad = self._bad(nodes=_replace_node(build_model(), "chirp", lane="nowhere"))
        with pytest.raises(ValueError, match="unknown lane"):
            validate_model(bad)

    def test_shared_order(self):
        bad = self._bad(nodes=_replace_node(build_model(), "bandwidth", order=0))
        with pytest.raises(ValueError, match="share lane"):
            validate_model(bad)

    def test_bad_title(self):
        bad = self._bad(nodes=_replace_node(build_model(), "chirp", title="Chirp $s$"))
        with pytest.raises(ValueError, match="must match"):
            validate_model(bad)

    def test_reserved_title(self):
        bad = self._bad(nodes=_replace_node(build_model(), "chirp", title="Notes"))
        with pytest.raises(ValueError, match="is reserved"):
            validate_model(bad)

    def test_title_used_twice(self):
        bad = self._bad(nodes=_replace_node(build_model(), "chirp", title="Stop-and-go"))
        with pytest.raises(ValueError, match="used twice"):
            validate_model(bad)

    def test_unknown_param(self):
        bad = self._bad(nodes=_replace_node(build_model(), "input.prf", param="nope"))
        with pytest.raises(ValueError, match="unknown param"):
            validate_model(bad)

    def test_unknown_primitive(self):
        bad = self._bad(nodes=_replace_node(build_model(), "chirp", primitive="nope"))
        with pytest.raises(ValueError, match="unknown primitive"):
            validate_model(bad)

    def test_unknown_step(self):
        bad = self._bad(nodes=_replace_node(build_model(), "step.amplitude", step="Nope"))
        with pytest.raises(ValueError, match="unknown step"):
            validate_model(bad)

    def test_step_without_equation(self):
        bad = self._bad(nodes=_replace_node(build_model(), "step.amplitude", step="Stop-and-go"))
        with pytest.raises(ValueError, match="has no equation"):
            validate_model(bad)

    def test_primitive_placed_twice(self):
        g = build_model()
        copy = Node(
            "chirp_copy", "primitive", "Chirp copy", "signal", 9, "Copy.", primitive="chirp"
        )
        with pytest.raises(ValueError, match="placed in nodes"):
            validate_model(self._bad(nodes=(*g.nodes, copy)))

    def test_unknown_edge_endpoint(self):
        g = build_model()
        bad = self._bad(edges=(*g.edges, Edge("chirp", "nope", "x")))
        with pytest.raises(ValueError, match="unknown node"):
            validate_model(bad)

    def test_self_loop(self):
        g = build_model()
        with pytest.raises(ValueError, match="self-loop"):
            validate_model(self._bad(edges=(*g.edges, Edge("chirp", "chirp", "x"))))

    def test_duplicate_edge(self):
        g = build_model()
        bad = self._bad(edges=(*g.edges, Edge("input.pulse_duration", "chirp", "T")))
        with pytest.raises(ValueError, match="declared twice"):
            validate_model(bad)

    def test_edge_into_input(self):
        g = build_model()
        bad = self._bad(edges=(*g.edges, Edge("chirp", "input.prf", "x")))
        with pytest.raises(ValueError, match="enters input node"):
            validate_model(bad)

    def test_no_incoming_edge(self):
        bad = self._bad(edges=build_model().edges[2:])
        with pytest.raises(ValueError, match="'chirp' has no incoming edge"):
            validate_model(bad)

    def test_cycle(self):
        g = build_model()
        bad = self._bad(edges=(*g.edges, Edge("range_gate", "relative_slow_time", "x")))
        with pytest.raises(ValueError, match="cycle"):
            validate_model(bad)

    def test_unknown_chapter_node(self):
        g = build_model()
        first = dataclasses.replace(g.chapters[0], nodes=(*g.chapters[0].nodes, "nope"))
        bad = self._bad(chapters=(first, *g.chapters[1:]))
        with pytest.raises(ValueError, match="refers to unknown node"):
            validate_model(bad)

    def test_node_in_no_chapter(self):
        bad = self._bad(chapters=build_model().chapters[:-1])
        with pytest.raises(ValueError, match="belongs to no chapter"):
            validate_model(bad)

    def test_unknown_note_on_node(self):
        bad = self._bad(nodes=_replace_node(build_model(), "chirp", notes=("nope",)))
        with pytest.raises(ValueError, match="unknown note"):
            validate_model(bad)

    def test_note_cited_nowhere(self):
        g = build_model()
        bad = self._bad(notes=(*g.notes, Note("extra", "assumption", "Extra note", "Text.")))
        with pytest.raises(ValueError, match="cited by no node or chapter"):
            validate_model(bad)

    def test_review_of_unknown_node(self):
        g = build_model()
        bad = self._bad(reviews={**g.reviews, "nope": Review("ok", "2026-11-02")})
        with pytest.raises(ValueError, match="unknown node"):
            validate_model(bad)

    def test_review_without_date(self):
        g = build_model()
        bad = self._bad(reviews={**g.reviews, "range_gate": Review("ok")})
        with pytest.raises(ValueError, match="needs a date"):
            validate_model(bad)

    def test_bad_branch_tag(self):
        bad = self._bad(
            nodes=_replace_node(build_model(), "chirp", branch=BranchTag("antenna", "maybe"))
        )
        with pytest.raises(ValueError, match="Unknown branch tag"):
            validate_model(bad)
