"""Field metadata: Quantity constraints for Pydantic and the catalog Params of dataclass groups."""

from dataclasses import dataclass
from typing import Annotated

import annotated_types as at
import pytest
from pydantic import AllowInfNan, TypeAdapter, ValidationError

from sar_sim.core.quantity import Option, Quantity, field_param, params_of
from sar_sim.core.registry import Param
from sar_sim.core.scenario import Flight, Platform, PointTarget


@dataclass(frozen=True)
class _Group:
    a: Annotated[float, Quantity("m", "x", "first", gt=0)]
    b: Annotated[str, Option("a choice")]
    c: Annotated[float, Quantity("s", "t", param="c_name")] = 1.0


@dataclass(frozen=True)
class _Other:
    d: Annotated[float, Quantity("Hz")]


@dataclass(frozen=True)
class _Bare:
    d: float


class TestQuantity:
    def test_constraints(self):
        assert list(Quantity("m", gt=0, le=10)) == [AllowInfNan(False), at.Gt(0), at.Le(10)]

    def test_only_finite_without_bounds(self):
        assert list(Quantity("m")) == [AllowInfNan(False)]

    def test_all_four_bounds_in_order(self):
        constraints = list(Quantity("m", gt=0, ge=1, lt=5, le=4))
        assert constraints == [AllowInfNan(False), at.Gt(0), at.Ge(1), at.Lt(5), at.Le(4)]

    @pytest.mark.parametrize("value", [0.0, 11.0, float("inf"), float("nan")])
    def test_pydantic_rejects(self, value):
        adapter = TypeAdapter(Annotated[float, Quantity("m", gt=0, le=10)])
        with pytest.raises(ValidationError):
            adapter.validate_python(value)

    def test_pydantic_accepts(self):
        adapter = TypeAdapter(Annotated[float, Quantity("m", gt=0, le=10)])
        assert adapter.validate_python(5.0) == 5.0


class TestParams:
    def test_params_of_group(self):
        assert params_of(_Group) == (
            Param("a", "m", "first", "x"),
            Param("b", "", "a choice"),
            Param("c_name", "s", "", "t"),
        )

    def test_field_param_option(self):
        assert field_param(_Group, "b") == Param("b", "", "a choice")

    def test_groups_concatenate_in_argument_order(self):
        assert [p.name for p in params_of(_Other, _Group)] == ["d", "a", "b", "c_name"]
        assert [p.name for p in params_of(_Group, _Other)] == ["a", "b", "c_name", "d"]

    def test_not_a_dataclass(self):
        with pytest.raises(ValueError, match="is not a dataclass"):
            params_of(int)

    def test_unknown_field(self):
        with pytest.raises(ValueError, match="_Group has no field 'z'"):
            field_param(_Group, "z")

    def test_field_without_metadata(self):
        with pytest.raises(ValueError, match="_Bare.d declares no Quantity or Option"):
            params_of(_Bare)


class TestScenarioGroups:
    def test_platform_names(self):
        names = tuple(p.name for p in params_of(Platform))
        assert names == ("altitude", "look_angle", "squint", "velocity", "prf")

    def test_flight_names_use_the_catalog_spelling(self):
        assert tuple(p.name for p in params_of(Flight)) == ("flight_start", "flight_stop")

    def test_target_rcs(self):
        assert field_param(PointTarget, "rcs") == Param(
            "target_rcs", "m^2", "RCS of each target", r"\sigma"
        )
