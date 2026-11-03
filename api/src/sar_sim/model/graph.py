"""Validation and assembly of the equation model, and its coverage of the registry."""

import functools
import re
from collections import Counter

from sar_sim.core.blocks import get_block
from sar_sim.core.catalog import load_catalog
from sar_sim.core.registry import get_stage, list_primitives, list_stages
from sar_sim.model.chapters import CHAPTERS, processing_chapters
from sar_sim.model.lanes import BRANCHES, INPUT_GROUPS, LANES
from sar_sim.model.nodes import EDGES, NODES
from sar_sim.model.notes import NOTES
from sar_sim.model.review import REVIEWS
from sar_sim.model.types import (
    NODE_KINDS,
    NOTE_KINDS,
    REVIEW_STATUSES,
    BranchTag,
    ModelGraph,
    Node,
    Review,
)

# Titles become Markdown headings and anchors: letters, digits, spaces and hyphens only.
TITLE_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 \-]*$")
# Headings that docs/MODEL.md already uses; no node or note may take them.
RESERVED_TITLES = frozenset(
    {
        "Contents",
        "Design story",
        "Diagram",
        "Overview",
        "Nodes",
        "Notes",
        "Assumptions",
        "Constraints",
        "Review status",
        "Not yet placed",
        "Not used by any stage",
    }
)
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _check_title(title: str) -> None:
    if not TITLE_PATTERN.match(title):
        raise ValueError(f"Title {title!r} must match {TITLE_PATTERN.pattern}.")


def _stage_params(stage_name: str) -> set[str] | None:
    """Param names of a stage, or None when the stage is not registered."""
    try:
        return {p.name for p in get_stage(stage_name).params}
    except KeyError:
        return None


def validate_model(graph: ModelGraph) -> None:
    """Check the whole graph and raise at the first problem.

    Parameters
    ----------
    graph : ModelGraph
        The graph to check.

    Raises
    ------
    ValueError
        If lanes, branches, notes, nodes, edges, chapters or reviews break a rule: ids and
        titles are unique, references resolve, a primitive has one node (or one per
        block stage that uses it), every non-input node has an incoming edge, every input an
        outgoing one, the graph has no cycle, every node is in a chapter and every note is
        cited.
    """
    load_catalog()
    node_ids = {n.id for n in graph.nodes}

    # 1. Lanes.
    lane_ids: set[str] = set()
    for lane in graph.lanes:
        if lane.id in lane_ids:
            raise ValueError(f"Duplicate lane id {lane.id!r}.")
        lane_ids.add(lane.id)
        _check_title(lane.title)
        if lane.id in node_ids:
            raise ValueError(f"Lane id {lane.id!r} clashes with a node id.")

    # 2. Branches.
    branch_ids: set[str] = set()
    for branch in graph.branches:
        if branch.id in branch_ids:
            raise ValueError(f"Duplicate branch id {branch.id!r}.")
        branch_ids.add(branch.id)
        if branch.param:
            params = _stage_params(branch.stage)
            if params is None or branch.param not in params:
                raise ValueError(
                    f"Branch {branch.id!r} refers to unknown param {branch.stage}.{branch.param}."
                )
        else:
            try:
                get_block(branch.stage)
            except KeyError:
                raise ValueError(
                    f"Branch {branch.id!r} refers to unknown block {branch.stage!r}."
                ) from None
            if [o.id for o in branch.options] != ["off", "on"]:
                raise ValueError(f"Block branch {branch.id!r} must have the options off and on.")
        if len({o.id for o in branch.options}) < 2:
            raise ValueError(f"Branch {branch.id!r} needs at least two distinct options.")
    options = {b.id: {o.id for o in b.options} for b in graph.branches}

    def known_tag(tag: BranchTag) -> bool:
        return tag.option in options.get(tag.branch, set())

    # 3. Notes.
    note_ids: set[str] = set()
    for note in graph.notes:
        if note.id in note_ids:
            raise ValueError(f"Duplicate note id {note.id!r}.")
        note_ids.add(note.id)
        if note.kind not in NOTE_KINDS:
            raise ValueError(f"Note {note.id!r} has an unknown kind {note.kind!r}.")
        _check_title(note.title)
        if not note.text.strip():
            raise ValueError(f"Note {note.id!r} needs a text.")

    # 4. Nodes.
    lane_titles = {lane.id: lane.title for lane in graph.lanes}
    reserved = set(RESERVED_TITLES)
    for title in lane_titles.values():
        reserved.update({f"{title} lane", f"{title} nodes"})
    registered = {m.name for m in list_primitives()}
    seen_ids: set[str] = set()
    positions: dict[tuple[str, int], str] = {}
    for node in graph.nodes:
        if node.id in seen_ids:
            raise ValueError(f"Duplicate node id {node.id!r}.")
        seen_ids.add(node.id)
        if node.kind not in NODE_KINDS:
            raise ValueError(f"Node {node.id!r} has an unknown kind {node.kind!r}.")
        _check_title(node.title)
        if node.title in reserved:
            raise ValueError(f"Title {node.title!r} is reserved.")
        if node.lane not in lane_ids:
            raise ValueError(f"Node {node.id!r} has an unknown lane {node.lane!r}.")
        if node.order < 0:
            raise ValueError(f"Node {node.id!r} has a negative order.")
        key = (node.lane, node.order)
        if key in positions:
            raise ValueError(
                f"Nodes {positions[key]!r} and {node.id!r} share lane {node.lane!r} "
                f"order {node.order}."
            )
        positions[key] = node.id
        if not node.role.strip():
            raise ValueError(f"Node {node.id!r} needs a role.")
        if node.branch is not None and not known_tag(node.branch):
            raise ValueError(
                f"Unknown branch tag {node.branch.branch}:{node.branch.option} on node {node.id!r}."
            )
        for note_id in node.notes:
            if note_id not in note_ids:
                raise ValueError(f"Node {node.id!r} cites unknown note {note_id!r}.")
        if node.kind == "input":
            if node.lane != "inputs":
                raise ValueError(f"Input node {node.id!r} must be in the inputs lane.")
            params = _stage_params(node.stage)
            if params is None or node.param not in params:
                raise ValueError(
                    f"Input node {node.id!r} refers to unknown param {node.stage}.{node.param}."
                )
            if node.group not in INPUT_GROUPS:
                raise ValueError(f"Input node {node.id!r} has an unknown group {node.group!r}.")
        else:
            if node.lane == "inputs":
                raise ValueError(
                    f"Node {node.id!r} of kind {node.kind!r} cannot be in the inputs lane."
                )
        if node.kind == "primitive":
            if node.primitive not in registered:
                raise ValueError(
                    f"Node {node.id!r} refers to unknown primitive {node.primitive!r}."
                )
        elif node.kind == "step":
            try:
                steps = get_stage(node.stage).steps
            except KeyError:
                steps = ()
            match = [s for s in steps if s.title == node.step]
            if not match:
                raise ValueError(
                    f"Node {node.id!r} refers to unknown step {node.step!r} "
                    f"of stage {node.stage!r}."
                )
            if not match[0].equation.strip():
                raise ValueError(f"Step {node.step!r} of stage {node.stage!r} has no equation.")

    # 5. Titles are unique across nodes and notes.
    titles: set[str] = set()
    for title in [n.title for n in graph.nodes] + [n.title for n in graph.notes]:
        if title.lower() in titles:
            raise ValueError(f"Title {title!r} is used twice.")
        titles.add(title.lower())

    # 6. A primitive is in one node, or in one node per block stage that uses it.
    placed: dict[str, list[Node]] = {}
    for node in graph.nodes:
        if node.kind != "primitive":
            continue
        if node.stage:
            try:
                used = get_stage(node.stage).primitives
            except KeyError:
                used = ()
            if node.primitive not in used:
                raise ValueError(
                    f"Node {node.id!r} names stage {node.stage!r}, which does not use "
                    f"{node.primitive!r}."
                )
        placed.setdefault(node.primitive, []).append(node)
    for name, uses in placed.items():
        stages = [n.stage for n in uses]
        if len(uses) > 1 and ("" in stages or len(set(stages)) < len(stages)):
            raise ValueError(
                f"Primitive {name!r} is placed in nodes {uses[0].id!r} and {uses[1].id!r}; "
                "a primitive with several nodes needs a distinct stage on each."
            )

    # 7. Edges.
    kinds = {n.id: n.kind for n in graph.nodes}
    pairs: set[tuple[str, str]] = set()
    for edge in graph.edges:
        label = f"{edge.source}->{edge.target}"
        for endpoint in (edge.source, edge.target):
            if endpoint not in kinds:
                raise ValueError(f"Edge {label} refers to unknown node {endpoint!r}.")
        if edge.source == edge.target:
            raise ValueError(f"Edge {label} is a self-loop.")
        if (edge.source, edge.target) in pairs:
            raise ValueError(f"Edge {label} is declared twice.")
        pairs.add((edge.source, edge.target))
        if not edge.quantity.strip():
            raise ValueError(f"Edge {label} needs a quantity.")
        if kinds[edge.target] == "input":
            raise ValueError(f"Edge {label} enters input node {edge.target!r}.")
        tagged: set[str] = set()
        for tag in edge.branches:
            if not known_tag(tag):
                raise ValueError(f"Unknown branch tag {tag.branch}:{tag.option} on edge {label}.")
            if tag.branch in tagged:
                raise ValueError(f"Edge {label} has two tags of branch {tag.branch!r}.")
            tagged.add(tag.branch)

    # 8. Connectivity.
    targets = {e.target for e in graph.edges}
    sources = {e.source for e in graph.edges}
    for node in graph.nodes:
        if node.kind != "input" and node.id not in targets:
            raise ValueError(f"Node {node.id!r} has no incoming edge.")
    for node in graph.nodes:
        if node.kind == "input" and node.id not in sources:
            raise ValueError(f"Input node {node.id!r} has no outgoing edge.")

    # 9. Acyclic (Kahn's algorithm).
    indegree = Counter({n.id: 0 for n in graph.nodes})
    for edge in graph.edges:
        indegree[edge.target] += 1
    ready = [n for n, d in indegree.items() if d == 0]
    done = 0
    while ready:
        current = ready.pop()
        done += 1
        for edge in graph.edges:
            if edge.source == current:
                indegree[edge.target] -= 1
                if indegree[edge.target] == 0:
                    ready.append(edge.target)
    if done < len(graph.nodes):
        left = sorted(n for n, d in indegree.items() if d > 0)
        raise ValueError(f"The model has a cycle through {left}.")

    # 10. Chapters.
    chapter_ids: set[str] = set()
    in_chapter: set[str] = set()
    cited_notes: set[str] = {note for n in graph.nodes for note in n.notes}
    for chapter in graph.chapters:
        if chapter.id in chapter_ids:
            raise ValueError(f"Duplicate chapter id {chapter.id!r}.")
        chapter_ids.add(chapter.id)
        if not chapter.title.strip() or not chapter.decide.strip() or not chapter.nodes:
            raise ValueError(
                f"Chapter {chapter.id!r} needs a title, a decide text and at least one node."
            )
        for node_id in chapter.nodes:
            if node_id not in kinds:
                raise ValueError(f"Chapter {chapter.id!r} refers to unknown node {node_id!r}.")
        for note_id in chapter.notes:
            if note_id not in note_ids:
                raise ValueError(f"Chapter {chapter.id!r} cites unknown note {note_id!r}.")
        in_chapter.update(chapter.nodes)
        cited_notes.update(chapter.notes)

    # 11. Every node is in a chapter.
    for node in graph.nodes:
        if node.id not in in_chapter:
            raise ValueError(f"Node {node.id!r} belongs to no chapter.")

    # 12. Every note is cited.
    for note in graph.notes:
        if note.id not in cited_notes:
            raise ValueError(f"Note {note.id!r} is cited by no node or chapter.")

    # 13. Reviews.
    for node_id, review in graph.reviews.items():
        if node_id not in kinds:
            raise ValueError(f"Review of unknown node {node_id!r}.")
        if review.status not in REVIEW_STATUSES:
            raise ValueError(f"Review of {node_id!r} has an unknown status {review.status!r}.")
        if review.date and not DATE_PATTERN.match(review.date):
            raise ValueError(
                f"Review of {node_id!r} has a bad date {review.date!r}; use YYYY-MM-DD."
            )
        if review.status != "unreviewed" and not review.date:
            raise ValueError(f"Review of {node_id!r} with status {review.status!r} needs a date.")


@functools.cache
def build_model() -> ModelGraph:
    """Assemble the declared graph and validate it.

    Returns
    -------
    ModelGraph
        The equation model; the same object on every call.

    Raises
    ------
    ValueError
        If the declarations break a rule of ``validate_model``.
    """
    load_catalog()
    chapters = CHAPTERS + processing_chapters(NODES)
    graph = ModelGraph(LANES, BRANCHES, NOTES, NODES, EDGES, chapters, dict(REVIEWS))
    validate_model(graph)
    return graph


def review_of(graph: ModelGraph, node_id: str) -> Review:
    """Return the review of a node, ``unreviewed`` when it has no entry."""
    return graph.reviews.get(node_id, Review("unreviewed"))


def placed_primitives(graph: ModelGraph) -> set[str]:
    """Return the names of the primitives that have a node."""
    return {n.primitive for n in graph.nodes if n.kind == "primitive"}


def _used_primitives() -> set[str]:
    load_catalog()
    return {name for stage in list_stages() for name in stage.primitives}


def unplaced_primitives(graph: ModelGraph) -> list[str]:
    """Return, sorted, the primitives used by a stage that have no node yet."""
    return sorted(_used_primitives() - placed_primitives(graph))


def unused_primitives() -> list[str]:
    """Return, sorted, the registered primitives that no stage uses."""
    load_catalog()
    return sorted({m.name for m in list_primitives()} - _used_primitives())
