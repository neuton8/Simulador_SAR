"""Every registered stage returns a frozen dataclass, never a dict (primitive-function skill)."""

import dataclasses
import importlib
import pkgutil
import typing

import pytest

import sar_sim.stages
from sar_sim.core.registry import StageMeta, list_stages

# A stage registers when its module is imported: import every module of sar_sim.stages.
for _module in pkgutil.iter_modules(sar_sim.stages.__path__):
    importlib.import_module(f"{sar_sim.stages.__name__}.{_module.name}")

TYPED = {
    "antenna_design",
    "antenna_pattern",
    "link_budget",
    "phase_error_analysis",
    "point_target_analysis",
    "point_target_analysis_2d",
    "raw_data",
    "raw_data_grid",
    "scene_geometry",
    "signal_design",
}


@pytest.mark.parametrize("meta", list_stages(), ids=lambda m: m.name)
def test_stage_returns_a_frozen_dataclass(meta: StageMeta):
    result = typing.get_type_hints(meta.function)["return"]
    assert dataclasses.is_dataclass(result), f"{meta.name} returns {result}"
    assert result.__dataclass_params__.frozen, f"{result.__name__} is not frozen"


def test_the_stages_with_named_outputs_are_checked():
    assert TYPED <= {m.name for m in list_stages()}
