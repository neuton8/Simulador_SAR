"""Response models of the catalog endpoint."""

from typing import Literal

from pydantic import BaseModel


class ParamOut(BaseModel):
    """A user-settable argument."""

    name: str
    unit: str
    description: str
    symbol: str


class PrimitiveOut(BaseModel):
    """A primitive with its declared equation and symbol legend."""

    name: str
    group: str
    equation: str
    symbols: dict[str, str]
    params: list[ParamOut]
    summary: str


class StepOut(BaseModel):
    """One step of a stage's explanation (``$...$`` in ``text`` is inline LaTeX)."""

    title: str
    text: str
    equation: str
    primitives: list[str]


class StageOut(BaseModel):
    """A stage, the primitives it composes and its step-by-step explanation."""

    name: str
    title: str
    summary: str
    params: list[ParamOut]
    primitives: list[str]
    steps: list[StepOut]


class DomainsOut(BaseModel):
    """Domain of each axis of a processing matrix (None: any or unchanged)."""

    range: Literal["time", "frequency"] | None
    azimuth: Literal["time", "frequency"] | None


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


class PipelineOut(BaseModel):
    """A pipeline (algorithm group): its blocks in order and the domains it accepts and produces."""

    name: str
    title: str
    summary: str
    blocks: list[str]
    accepts: DomainsOut
    produces: DomainsOut


class CatalogOut(BaseModel):
    """All registered primitives, stages, processing blocks and pipelines."""

    primitives: list[PrimitiveOut]
    stages: list[StageOut]
    blocks: list[BlockOut]
    pipelines: list[PipelineOut]
