"""Response models of the catalog endpoint."""

from typing import Literal

from pydantic import BaseModel


class ParamOut(BaseModel):
    """A user-settable argument."""

    name: str
    unit: str
    description: str
    symbol: str


class ArgumentOut(BaseModel):
    """One argument of a primitive, for the Try equation form."""

    name: str
    kind: Literal["float", "int", "bool", "array"]
    default: bool | float | None
    symbol: str  # declared Param symbol, "" when not declared
    unit: str | None  # declared Param unit, None when the argument has no Param
    from_scenario: bool  # the web form may prefill it from the scenario


class PrimitiveOut(BaseModel):
    """A primitive with its declared equation and symbol legend."""

    name: str
    group: str
    equation: str
    symbols: dict[str, str]
    params: list[ParamOut]
    summary: str
    reference: str
    module: str
    source: str
    arguments: list[ArgumentOut]


class StepOut(BaseModel):
    """One step of a stage's explanation (``$...$`` in ``text`` is inline LaTeX)."""

    title: str
    text: str
    equation: str
    primitives: list[str]
    reference: str


class StageOut(BaseModel):
    """A stage, the primitives it composes and its step-by-step explanation."""

    name: str
    title: str
    summary: str
    params: list[ParamOut]
    primitives: list[str]
    steps: list[StepOut]
    module: str
    source: str


class DomainsOut(BaseModel):
    """Domain of each axis of a processing matrix (None: any or unchanged)."""

    range: Literal["time", "frequency", "ground"] | None
    azimuth: Literal["time", "frequency", "ground"] | None


class ProducesWhenOut(BaseModel):
    """Domains a block produces when one of its parameters has a given value."""

    param: str
    value: str
    produces: DomainsOut


class BlockOut(BaseModel):
    """A processing block: the domains it accepts and produces and its explaining stage."""

    name: str
    title: str
    category: str
    stage: str
    accepts: DomainsOut | None
    produces: DomainsOut
    scenario: list[str]
    sink: bool
    accepts_ground: bool = False
    produces_when: ProducesWhenOut | None = None


class PipelineOut(BaseModel):
    """A pipeline (algorithm group): its blocks in order and the domains it accepts and produces."""

    name: str
    title: str
    summary: str
    blocks: list[str]
    accepts: DomainsOut
    produces: DomainsOut


class ModelLaneOut(BaseModel):
    """A column of the equation model diagram."""

    id: str
    title: str


class ModelBranchOptionOut(BaseModel):
    """One option of a scenario branch."""

    id: str
    title: str


class ModelBranchOut(BaseModel):
    """A scenario choice that switches part of the chain.

    A stage param, or (empty param) whether a block is in the processing graph.
    """

    id: str
    title: str
    stage: str
    param: str
    options: list[ModelBranchOptionOut]


class ModelBranchTagOut(BaseModel):
    """The branch option a node or an edge belongs to."""

    branch: str
    option: str


class ModelNoteOut(BaseModel):
    """An assumption or a constraint (``$...$`` in ``text`` is inline LaTeX)."""

    id: str
    kind: Literal["assumption", "constraint"]
    title: str
    text: str


class ModelReviewOut(BaseModel):
    """The audit status of a node."""

    status: Literal["unreviewed", "ok", "issue"]
    date: str
    note: str


class ModelNodeOut(BaseModel):
    """One equation of the model: an input, a primitive or a stage step."""

    id: str
    kind: Literal["input", "primitive", "step"]
    title: str
    lane: str
    order: int
    role: str
    primitive: str | None
    stage: str | None
    param: str | None
    step: str | None
    group: str | None
    branch: ModelBranchTagOut | None
    notes: list[str]
    review: ModelReviewOut


class ModelEdgeOut(BaseModel):
    """The target's equation uses the quantity (a LaTeX symbol) the source produces.

    Active when all of ``branches`` are.
    """

    source: str
    target: str
    quantity: str
    branches: list[ModelBranchTagOut]


class ModelChapterOut(BaseModel):
    """A chapter of the design story."""

    id: str
    title: str
    decide: str
    nodes: list[str]
    notes: list[str]


class ModelOut(BaseModel):
    """The equation model: lanes, branches, notes, nodes, edges and the design story."""

    lanes: list[ModelLaneOut]
    branches: list[ModelBranchOut]
    notes: list[ModelNoteOut]
    nodes: list[ModelNodeOut]
    edges: list[ModelEdgeOut]
    chapters: list[ModelChapterOut]
    unplaced: list[str]
    unused: list[str]


class CatalogOut(BaseModel):
    """All registered primitives, stages, processing blocks, pipelines and the equation model."""

    primitives: list[PrimitiveOut]
    stages: list[StageOut]
    blocks: list[BlockOut]
    pipelines: list[PipelineOut]
    model: ModelOut
