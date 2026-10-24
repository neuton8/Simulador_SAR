"""Response models of the catalog endpoint."""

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


class CatalogOut(BaseModel):
    """All registered primitives and stages."""

    primitives: list[PrimitiveOut]
    stages: list[StageOut]
