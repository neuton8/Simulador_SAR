"""Dataclasses of the equation model and the helpers that declare its nodes."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

NodeKind = Literal["input", "primitive", "step"]
NoteKind = Literal["assumption", "constraint"]
ReviewStatus = Literal["unreviewed", "ok", "issue"]

NODE_KINDS: tuple[str, ...] = ("input", "primitive", "step")
NOTE_KINDS: tuple[str, ...] = ("assumption", "constraint")
REVIEW_STATUSES: tuple[str, ...] = ("unreviewed", "ok", "issue")


@dataclass(frozen=True)
class Lane:
    """A column of the diagram."""

    id: str
    title: str


@dataclass(frozen=True)
class BranchOption:
    """One value of a branch."""

    id: str
    title: str


@dataclass(frozen=True)
class Branch:
    """A scenario choice that switches part of the chain.

    Usually a param of ``stage``. An empty ``param`` makes it a block switch: ``stage`` names a
    processing block and the options are ``off`` and ``on``, whether the scenario's processing
    graph holds that block.
    """

    id: str
    title: str
    stage: str
    param: str
    options: tuple[BranchOption, ...]


@dataclass(frozen=True)
class BranchTag:
    """Marks a node or an edge as active only for one option of a branch."""

    branch: str
    option: str


@dataclass(frozen=True)
class Note:
    """An assumption or a constraint attached to the nodes it affects (``text`` has ``$math$``)."""

    id: str
    kind: NoteKind
    title: str
    text: str


@dataclass(frozen=True)
class Node:
    """One equation: an input parameter, a primitive or a step of a stage."""

    id: str
    kind: NodeKind
    title: str
    lane: str
    order: int
    role: str
    primitive: str = ""
    stage: str = ""
    param: str = ""
    step: str = ""
    group: str = ""
    branch: BranchTag | None = None
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Edge:
    """The target's equation uses the quantity (a LaTeX symbol) the source produces.

    ``branches`` lists the options this dataflow exists for; all of them must be active.
    """

    source: str
    target: str
    quantity: str
    branches: tuple[BranchTag, ...] = ()


@dataclass(frozen=True)
class Chapter:
    """A stop of the design story: what is decided, with its nodes and the points to watch."""

    id: str
    title: str
    decide: str
    nodes: tuple[str, ...]
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class BlockStory:
    """The hand-written part of a processing chapter: what is decided and what to watch."""

    decide: str
    notes: tuple[str, ...] = ()


@dataclass(frozen=True)
class Review:
    """The audit status of one node."""

    status: ReviewStatus
    date: str = ""
    note: str = ""


@dataclass(frozen=True)
class ModelGraph:
    """The whole equation model."""

    lanes: tuple[Lane, ...]
    branches: tuple[Branch, ...]
    notes: tuple[Note, ...]
    nodes: tuple[Node, ...]
    edges: tuple[Edge, ...]
    chapters: tuple[Chapter, ...]
    reviews: Mapping[str, Review]


def input_node(
    param: str,
    title: str,
    group: str,
    order: int,
    role: str,
    *,
    stage: str = "raw_data_source",
    branch: BranchTag | None = None,
    notes: tuple[str, ...] = (),
    node_id: str = "",
) -> Node:
    """Declare an input node: a user-settable param of a stage, in the inputs lane.

    Parameters
    ----------
    param : str
        Param name of ``stage``; the node id is ``input.{param}`` unless ``node_id`` is set.
    title : str
        Plain-text title (letters, digits, spaces, hyphens).
    group : str
        Where the app sets it, one of ``INPUT_GROUPS``.
    order : int
        Position in the inputs lane.
    role : str
        One sentence on what the input is, with inline ``$math$``.
    stage : str, default "raw_data_source"
        Stage that owns the param.
    branch : BranchTag or None, default None
        Branch option that makes the input active.
    notes : tuple of str, default ()
        Ids of the notes that affect the input.
    node_id : str, default ""
        Node id when two stages have a param of the same name (e.g. ``input.chip_size_2d``).

    Returns
    -------
    Node
        The node, not yet validated; ``validate_model`` checks it.
    """
    return Node(
        id=node_id or f"input.{param}",
        kind="input",
        title=title,
        lane="inputs",
        order=order,
        role=role,
        stage=stage,
        param=param,
        group=group,
        branch=branch,
        notes=notes,
    )


def primitive_node(
    name: str,
    title: str,
    lane: str,
    order: int,
    role: str,
    *,
    branch: BranchTag | None = None,
    notes: tuple[str, ...] = (),
    node_id: str = "",
    stage: str = "",
) -> Node:
    """Declare a primitive node: one registered primitive, one equation.

    Parameters
    ----------
    name : str
        Primitive name; it is also the node id unless ``node_id`` is set.
    title : str
        Plain-text title (letters, digits, spaces, hyphens).
    lane : str
        Lane id.
    order : int
        Position in the lane.
    role : str
        One sentence on what the primitive does in the chain, with inline ``$math$``.
    branch : BranchTag or None, default None
        Branch option that makes the node active.
    notes : tuple of str, default ()
        Ids of the notes that affect the node.
    node_id : str, default ""
        Node id of one use of a primitive that has a node per block, e.g.
        ``fourier_transform_axis.range``.
    stage : str, default ""
        The block stage this use serves; set together with ``node_id``.

    Returns
    -------
    Node
        The node, not yet validated; ``validate_model`` checks it.
    """
    return Node(
        id=node_id or name,
        kind="primitive",
        title=title,
        lane=lane,
        order=order,
        role=role,
        primitive=name,
        stage=stage,
        branch=branch,
        notes=notes,
    )


def step_node(
    node_id: str,
    title: str,
    lane: str,
    order: int,
    step: str,
    role: str,
    *,
    stage: str = "raw_data_source",
    branch: BranchTag | None = None,
    notes: tuple[str, ...] = (),
) -> Node:
    """Declare a step node: a stage step that carries an equation of its own.

    Parameters
    ----------
    node_id : str
        Node id, e.g. ``step.sum_targets``.
    title : str
        Plain-text title (letters, digits, spaces, hyphens).
    lane : str
        Lane id.
    order : int
        Position in the lane.
    step : str
        Title of the step in ``stage``, copied exactly.
    role : str
        One sentence on what the step does in the chain, with inline ``$math$``.
    stage : str, default "raw_data_source"
        Stage that owns the step.
    branch : BranchTag or None, default None
        Branch option that makes the node active.
    notes : tuple of str, default ()
        Ids of the notes that affect the node.

    Returns
    -------
    Node
        The node, not yet validated; ``validate_model`` checks it.
    """
    return Node(
        id=node_id,
        kind="step",
        title=title,
        lane=lane,
        order=order,
        role=role,
        stage=stage,
        step=step,
        branch=branch,
        notes=notes,
    )
