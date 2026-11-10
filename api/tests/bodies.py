"""Request bodies of the API tests: today's flat scenario fields, grouped into the nested JSON."""

from collections.abc import Mapping
from dataclasses import fields
from typing import Any

from sar_sim.core.scenario import Antenna, Chirp, Hardware, Platform

GROUPS = {"platform": Platform, "antenna": Antenna, "chirp": Chirp, "hardware": Hardware}
_GROUP_OF = {f.name: group for group, cls in GROUPS.items() for f in fields(cls)}
_FLIGHT = {"flight_start": "start", "flight_stop": "stop"}


def nest(flat: Mapping[str, Any]) -> dict[str, Any]:
    """The nested body of ``flat``: group fields under their group, flight bounds under ``flight``.

    Other keys (``radiometry``, ``targets``, ``broadening_factor``, ...) stay at the top.
    """
    body: dict[str, Any] = {}
    for key, value in flat.items():
        if key in _FLIGHT:
            body.setdefault("flight", {})[_FLIGHT[key]] = value
        elif key in _GROUP_OF:
            body.setdefault(_GROUP_OF[key], {})[key] = value
        else:
            body[key] = value
    return body
