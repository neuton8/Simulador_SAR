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


class StageOut(BaseModel):
    """A stage and the primitives it composes."""

    name: str
    title: str
    summary: str
    params: list[ParamOut]
    primitives: list[str]


class CatalogOut(BaseModel):
    """All registered primitives and stages."""

    primitives: list[PrimitiveOut]
    stages: list[StageOut]
