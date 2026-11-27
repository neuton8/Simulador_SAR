import dataclasses

import pytest

from sar_sim.core.registry import list_stages
from sar_sim.model.chapters import BLOCK_STORIES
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
        assert len(g.branches) == 13
        assert len(g.notes) == 37
        assert len(g.nodes) == 200
        assert len(g.edges) == 566
        assert len(g.chapters) == 22
        assert len(g.reviews) == 4

    def test_kinds(self):
        kinds = [n.kind for n in build_model().nodes]
        assert kinds.count("input") == 38
        assert kinds.count("primitive") == 157
        assert kinds.count("step") == 5

    def test_cached(self):
        assert build_model() is build_model()

    def test_primitives_placed(self):
        expected = {name for stage in list_stages() for name in stage.primitives}
        # Placed by Plan 2 (time-domain compression in the Model diagram); the real-data ones with
        # the Model diagram of the real_data source block.
        expected -= {
            "pulse_centre_near_range",
            "near_range_sample_index",
            "squint_from_doppler_centroid",
            "look_angle_from_range",
            "replica_lags",
            "replica_correlation",
            "parabolic_azimuth_replica",
            "hyperbolic_azimuth_replica",
        }
        assert placed_primitives(build_model()) == expected

    def test_review_default(self):
        assert review_of(build_model(), "range_gate") == Review("unreviewed")

    def test_window_branch_tags_the_filter_edges(self):
        g = build_model()
        nodes = {n.id: n for n in g.nodes}
        edges = {(e.source, e.target): e for e in g.edges}
        for option in ("rectangular", "kaiser", "hamming", "hann", "taylor"):
            window = f"{option}_window"
            assert nodes[window].branch is None
            for target in ("replica_matched_filter", "analytic_matched_filter"):
                assert edges[(window, target)].branches == (BranchTag("window", option),)

    def test_filter_design_tags_the_filters(self):
        nodes = {n.id: n for n in build_model().nodes}
        assert nodes["replica_matched_filter"].branch == BranchTag("filter_design", "replica")
        assert nodes["analytic_matched_filter"].branch == BranchTag("filter_design", "analytic")

    def test_array_pattern_feeds_the_main_lobe(self):
        pairs = {(e.source, e.target) for e in build_model().edges}
        for target in ("array_main_lobe", "array_beam_pattern"):
            assert ("array_pattern", target) in pairs
            for source in ("input.array", "element_positions", "wavelength"):
                assert (source, target) not in pairs

    def test_gamma_w_feeds_the_resolution(self):
        edges = {(e.source, e.target): e for e in build_model().edges}
        assert edges[("irw_broadening", "resolution_3db")].quantity == r"\gamma_w"

    def test_scene_nodes_untagged(self):
        nodes = {n.id: n for n in build_model().nodes}
        assert nodes["doppler_centroid"].branch is None
        assert nodes["aperture_directivity"].branch is None

    def test_chapter_order(self):
        assert [c.id for c in build_model().chapters] == [
            "waveform",
            "pulse_compression",
            "phase_error",
            "carrier_antenna",
            "geometry",
            "resolution",
            "timing",
            "link_budget",
            "raw_data",
            "presum",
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

    def test_signal_inputs(self):
        nodes = {n.id: n for n in build_model().nodes}
        new = (
            "kaiser_beta",
            "taylor_nbar",
            "taylor_sidelobe_level",
            "target_delay",
            "chip_size",
            "upsample_factor",
            "main_lobe_factor",
            "chirp_rate_error",
        )
        for param in new:
            node = nodes[f"input.{param}"]
            assert node.group == "Signal"
            expected = (
                "phase_error_analysis" if param == "chirp_rate_error" else ("point_target_analysis")
            )
            assert node.stage == expected
        assert nodes["input.kaiser_beta"].branch == BranchTag("window", "kaiser")
        assert nodes["input.taylor_nbar"].branch == BranchTag("window", "taylor")
        assert nodes["input.taylor_sidelobe_level"].branch == BranchTag("window", "taylor")

    def test_transform_nodes_per_block(self):
        nodes = build_model().nodes
        forward = {n.id: n.stage for n in nodes if n.primitive == "fourier_transform_axis"}
        assert forward == {
            "fourier_transform_axis.range": "range_fft",
            "fourier_transform_axis.azimuth": "azimuth_fft",
        }
        inverse = {n.id: n.stage for n in nodes if n.primitive == "inverse_fourier_transform_axis"}
        assert inverse == {
            "inverse_fourier_transform_axis.range": "range_ifft",
            "inverse_fourier_transform_axis.azimuth": "azimuth_ifft",
        }

    def test_window_edges_of_the_compression_blocks(self):
        edges = {(e.source, e.target): e for e in build_model().edges}
        for option in ("rectangular", "kaiser", "hamming", "hann", "taylor"):
            window = f"{option}_window"
            range_edge = edges[(window, "matched_filter_snr_loss")]
            assert range_edge.branches == (BranchTag("window", option),)
            azimuth_edge = edges[(window, "step.doppler_band")]
            assert azimuth_edge.branches == (BranchTag("azimuth_window", option),)

    def test_squint_branch_tags_the_models(self):
        nodes = {n.id: n for n in build_model().nodes}
        on = (
            "range_walk_correction",
            "squint_corrected_closest_range",
            "squint_corrected_range_migration",
            "squint_corrected_azimuth_matched_filter",
            "squint_corrected_position",
        )
        for node_id in on:
            assert nodes[node_id].branch == BranchTag("squint", "on")
        for node_id in ("range_cell_migration", "azimuth_matched_filter"):
            assert nodes[node_id].branch == BranchTag("squint", "off")

    def test_edges_with_several_tags(self):
        edges = {(e.source, e.target): e for e in build_model().edges}
        sum_edge = edges[("step.sum_targets", "fourier_transform_axis.range")]
        assert sum_edge.branches == (BranchTag("presum", "off"), BranchTag("noise", "off"))
        fm_edge = edges[("slant_range_of_delay", "azimuth_fm_rate")]
        assert fm_edge.branches == (
            BranchTag("azimuth_reference", "per_bin"),
            BranchTag("squint", "off"),
        )

    def test_reference_range_edges(self):
        edges = {(e.source, e.target): e for e in build_model().edges}
        per_bin = edges[("slant_range_of_delay", "range_cell_migration")]
        assert per_bin.branches == (BranchTag("rcmc_reference", "per_bin"),)
        centre = edges[("closest_approach_range", "range_cell_migration")]
        assert centre.branches == (BranchTag("rcmc_reference", "scene_centre"),)

    def test_trajectory_branch(self):
        """The model has a trajectory branch on the raw data trajectory kind (S9.1).

        Refs: R-MDL-17, R-MDL-89.
        """
        branch = next((b for b in build_model().branches if b.id == "trajectory"), None)
        assert branch is not None
        assert (branch.stage, branch.param) == ("raw_data_source", "trajectory_kind")
        assert tuple(o.id for o in branch.options) == ("straight", "circular", "helical")

    def test_backprojection_grid_branch(self):
        """The model has a branch on the Back-projection grid (R-MDL-90, S9.1)."""
        branch = next((b for b in build_model().branches if b.id == "backprojection_grid"), None)
        assert branch is not None
        assert (branch.stage, branch.param) == ("backprojection", "grid")
        assert tuple(o.id for o in branch.options) == ("zero_doppler", "ground")

    def test_block_branch(self):
        branch = next(b for b in build_model().branches if b.id == "squint")
        assert (branch.stage, branch.param) == ("squint_correction", "")
        assert [o.id for o in branch.options] == ["off", "on"]

    def test_processing_chapters(self):
        chapters = {c.id: c for c in build_model().chapters}
        assert chapters["range_fft"].nodes == ("padded_length", "fourier_transform_axis.range")
        assert chapters["azimuth_ifft"].nodes == ("inverse_fourier_transform_axis.azimuth",)
        analysis = chapters["point_target_analysis_2d"].nodes
        assert analysis[:3] == (
            "input.chip_size_2d",
            "input.upsample_factor_2d",
            "input.main_lobe_factor_2d",
        )
        assert "step.geometric_error" in analysis
        assert "step.doppler_band" in chapters["azimuth_compression"].nodes
        assert "fourier_transform_axis.range" not in chapters["azimuth_fft"].nodes
        for block, story in BLOCK_STORIES.items():
            assert chapters[block].decide == story.decide
            assert chapters[block].notes == story.notes

    def test_processing_inputs(self):
        nodes = {n.id: n for n in build_model().nodes}
        for param in ("chip_size", "upsample_factor", "main_lobe_factor"):
            node = nodes[f"input.{param}_2d"]
            assert (node.group, node.stage, node.param) == (
                "Processing blocks",
                "point_target_analysis_2d",
                param,
            )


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
            "chirp_copy", "primitive", "Chirp copy", "signal", 99, "Copy.", primitive="chirp"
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
        bad = self._bad(edges=tuple(e for e in build_model().edges if e.target != "chirp"))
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

    def test_repeated_primitive_without_stage(self):
        bad = self._bad(
            nodes=_replace_node(build_model(), "fourier_transform_axis.range", stage="")
        )
        with pytest.raises(ValueError, match="needs a distinct stage"):
            validate_model(bad)

    def test_repeated_primitive_same_stage(self):
        bad = self._bad(
            nodes=_replace_node(build_model(), "fourier_transform_axis.range", stage="azimuth_fft")
        )
        with pytest.raises(ValueError, match="needs a distinct stage"):
            validate_model(bad)

    def test_node_stage_without_the_primitive(self):
        bad = self._bad(
            nodes=_replace_node(build_model(), "fourier_transform_axis.range", stage="rcmc")
        )
        with pytest.raises(ValueError, match="does not use"):
            validate_model(bad)

    def test_edge_with_two_tags_of_one_branch(self):
        g = build_model()
        tags = (BranchTag("noise", "on"), BranchTag("noise", "off"))
        bad = self._bad(edges=(*g.edges, Edge("chirp", "posp_spectrum", "x", branches=tags)))
        with pytest.raises(ValueError, match="two tags of branch 'noise'"):
            validate_model(bad)

    def test_bad_edge_tag(self):
        g = build_model()
        tags = (BranchTag("squint", "maybe"),)
        bad = self._bad(edges=(*g.edges, Edge("chirp", "posp_spectrum", "x", branches=tags)))
        with pytest.raises(ValueError, match="Unknown branch tag squint:maybe on edge"):
            validate_model(bad)

    def test_block_branch_unknown_block(self):
        g = build_model()
        branches = tuple(
            dataclasses.replace(b, stage="nope") if b.id == "squint" else b for b in g.branches
        )
        with pytest.raises(ValueError, match="unknown block 'nope'"):
            validate_model(self._bad(branches=branches))

    def test_block_branch_options(self):
        g = build_model()
        branches = tuple(
            dataclasses.replace(b, options=b.options[::-1]) if b.id == "squint" else b
            for b in g.branches
        )
        with pytest.raises(ValueError, match="options off and on"):
            validate_model(self._bad(branches=branches))
