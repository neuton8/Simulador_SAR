"""Metadata of scenario fields: unit, symbol, description and bounds, declared next to the field."""

import dataclasses
import typing
from collections.abc import Iterator
from dataclasses import dataclass

import annotated_types as at
from pydantic import AllowInfNan

from sar_sim.core.registry import Param


@dataclass(frozen=True)
class Quantity(at.GroupedMetadata):
    """A numeric field: unit, LaTeX symbol, description and bounds (SI).

    Used as ``Annotated[float, Quantity(...)]`` on a dataclass field. Pydantic unpacks it into
    ``AllowInfNan(False)`` and the set bounds; the catalog reads the rest through ``params_of``.
    ``param`` is the catalog Param name when it differs from the field name.
    """

    unit: str
    symbol: str = ""
    description: str = ""
    gt: float | None = None
    ge: float | None = None
    lt: float | None = None
    le: float | None = None
    param: str = ""

    def __iter__(self) -> Iterator[object]:
        """Constraints Pydantic applies: finite, then gt, ge, lt, le where set."""
        yield AllowInfNan(False)
        for constraint, bound in (
            (at.Gt, self.gt),
            (at.Ge, self.ge),
            (at.Lt, self.lt),
            (at.Le, self.le),
        ):
            if bound is not None:
                yield constraint(bound)


@dataclass(frozen=True)
class Option:
    """A non-numeric field (a choice, a nested group, a list): its catalog description.

    Pydantic ignores it; ``param`` is the catalog Param name when it differs from the field name.
    """

    description: str
    param: str = ""


def field_param(group: type, name: str) -> Param:
    """The catalog Param of field ``name`` of the dataclass ``group``.

    Quantity -> ``Param(param or name, unit, description, symbol)``; Option ->
    ``Param(param or name, "", description)``.

    Raises
    ------
    ValueError
        If ``group`` is not a dataclass, has no field ``name``, or the field declares neither a
        Quantity nor an Option.
    """
    if not dataclasses.is_dataclass(group):
        raise ValueError(f"{group!r} is not a dataclass.")
    if name not in {f.name for f in dataclasses.fields(group)}:
        raise ValueError(f"{group.__name__} has no field {name!r}.")
    hint = typing.get_type_hints(group, include_extras=True)[name]
    metadata = hint.__metadata__ if typing.get_origin(hint) is typing.Annotated else ()
    for item in metadata:
        if isinstance(item, Quantity):
            return Param(item.param or name, item.unit, item.description, item.symbol)
        if isinstance(item, Option):
            return Param(item.param or name, "", item.description)
    raise ValueError(f"{group.__name__}.{name} declares no Quantity or Option.")


def params_of(*groups: type) -> tuple[Param, ...]:
    """Catalog Params of every field of each dataclass, in declaration order.

    Raises
    ------
    ValueError
        As ``field_param``, for any field of the groups.
    """
    params: list[Param] = []
    for group in groups:
        if not dataclasses.is_dataclass(group):
            raise ValueError(f"{group!r} is not a dataclass.")
        params.extend(field_param(group, f.name) for f in dataclasses.fields(group))
    return tuple(params)
