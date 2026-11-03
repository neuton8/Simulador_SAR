"""Request and response models of the primitive evaluation endpoint."""

from typing import Literal

from pydantic import BaseModel


class EvaluateIn(BaseModel):
    """Argument values of one primitive call by argument name (SI)."""

    arguments: dict[str, bool | float]


class EvaluatedValueOut(BaseModel):
    """One returned value formatted for display."""

    kind: Literal["number", "complex", "boolean", "none", "array"]
    text: str
    value: float | None
    shape: list[int]
    head: list[str]
    tail: list[str]


class EvaluateOut(BaseModel):
    """The values a primitive returned: one per tuple item, else one."""

    values: list[EvaluatedValueOut]
