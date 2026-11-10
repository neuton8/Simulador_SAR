"""Flattening of the grouped request models into the keyword arguments of the scalar stages."""

import dataclasses
from collections.abc import Collection
from typing import Any

from pydantic import BaseModel


def flat_fields(params: BaseModel, drop: Collection[str] = ()) -> dict[str, Any]:
    """Keyword arguments of a scalar stage: each group's fields spread in, other fields as they are.

    A field holding a parameter object (a dataclass of ``core/scenario.py``) is spread with
    ``dataclasses.asdict``, so a nested ``array`` becomes a dict. ``drop`` names the fields the
    stage does not take (``prf`` for ``antenna_pattern``, ``sampling_rate`` for ``link_budget``).

    Raises
    ------
    ValueError
        If a field name appears twice, or a name in ``drop`` is not among the fields.
    """
    fields: dict[str, Any] = {}
    for name in type(params).model_fields:
        value = getattr(params, name)
        if dataclasses.is_dataclass(value) and not isinstance(value, type):
            items = dataclasses.asdict(value).items()
        else:
            items = ((name, value),)
        for key, item in items:
            if key in fields:
                raise ValueError(f"{key!r} appears twice in {type(params).__name__}.")
            fields[key] = item
    for name in drop:
        if name not in fields:
            raise ValueError(f"{name!r} is not a field of {type(params).__name__}.")
        del fields[name]
    return fields
