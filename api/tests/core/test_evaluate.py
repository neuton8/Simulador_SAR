import inspect
from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pytest

import sar_sim
from sar_sim.core.catalog import load_catalog
from sar_sim.core.evaluate import (
    Argument,
    argument_kind,
    call_arguments,
    describe_result,
    evaluate_primitive,
    function_arguments,
    scenario_arguments,
    source_location,
)
from sar_sim.core.registry import get_primitive, list_primitives, list_stages

load_catalog()

REPO_ROOT = Path(sar_sim.__file__).resolve().parents[3]


def test_argument_kind():
    assert argument_kind(bool) == "bool"
    assert argument_kind(int) == "int"
    assert argument_kind(float) == "float"
    assert argument_kind(np.ndarray | float) == "float"
    assert argument_kind(np.ndarray) == "array"
    assert argument_kind(Sequence[int]) == "array"
    assert argument_kind(tuple[int, int]) == "array"
    assert argument_kind(inspect.Parameter.empty) == "array"


def test_function_arguments():
    def f(
        a: float,
        n: int = 4,
        flag: bool = True,
        x: np.ndarray | float = 1.0,
        arr: np.ndarray | None = None,
    ):
        return a

    arguments = function_arguments(f)
    assert [a.name for a in arguments] == ["a", "n", "flag", "x", "arr"]
    assert [a.kind for a in arguments] == ["float", "int", "bool", "float", "array"]
    assert [a.default for a in arguments] == [None, 4.0, True, 1.0, None]
    assert type(arguments[2].default) is bool


def test_source_location():
    location = source_location(get_primitive("chirp").function)
    assert location.split(":")[0] == "api/src/sar_sim/primitives/signal/chirp.py"


def test_source_location_points_at_decorator():
    for meta in [*list_primitives(), *list_stages()]:
        path, line = source_location(meta.function).rsplit(":", 1)
        text = (REPO_ROOT / path).read_text().splitlines()[int(line) - 1]
        assert text.startswith("@"), (meta.name, text)


def test_names_match_function_names():
    for meta in [*list_primitives(), *list_stages()]:
        assert meta.name == meta.function.__name__


def test_scenario_arguments():
    stages = list_stages()
    assert scenario_arguments(get_primitive("bandwidth"), stages) == {
        "pulse_duration",
        "chirp_rate",
    }
    received = scenario_arguments(get_primitive("received_power"), stages)
    assert {"transmit_power", "rcs"} <= received
    assert "system_loss" not in received
    assert "gain" not in received


ARGS = (
    Argument("n", "int"),
    Argument("x", "float"),
    Argument("flag", "bool"),
    Argument("opt", "float", 2.0),
)


def test_call_arguments_int_is_int():
    call = call_arguments(ARGS, {"n": 1024.0, "x": 1.0, "flag": False})
    assert call["n"] == 1024
    assert type(call["n"]) is int


def test_call_arguments_rejects():
    ok = {"n": 1.0, "x": 1.0, "flag": True}
    with pytest.raises(ValueError, match="integer"):
        call_arguments(ARGS, {**ok, "n": 10.5})
    with pytest.raises(ValueError, match="limit"):
        call_arguments(ARGS, {**ok, "n": 2_000_000.0})
    with pytest.raises(ValueError, match="must be a number"):
        call_arguments(ARGS, {**ok, "x": True})
    with pytest.raises(ValueError, match="true or false"):
        call_arguments(ARGS, {**ok, "flag": 1.0})
    with pytest.raises(ValueError, match="finite"):
        call_arguments(ARGS, {**ok, "x": float("nan")})
    with pytest.raises(ValueError, match="Unknown argument"):
        call_arguments(ARGS, {**ok, "zzz": 1.0})
    with pytest.raises(ValueError, match="Missing argument"):
        call_arguments(ARGS, {"n": 1.0, "flag": True})


def test_call_arguments_missing_default_is_omitted():
    call = call_arguments(ARGS, {"n": 1.0, "x": 1.0, "flag": True})
    assert "opt" not in call


def test_describe_result_numbers():
    (v,) = describe_result(3.0)
    assert (v.kind, v.text, v.value) == ("number", "3", 3.0)
    (v,) = describe_result(7)
    assert v.text == "7"
    (v,) = describe_result(np.float64(np.inf))
    assert (v.text, v.value) == ("inf", None)
    assert len(describe_result((1.0, 2.0))) == 2
    (v,) = describe_result(np.array(5.0))
    assert (v.kind, v.value) == ("number", 5.0)


def test_describe_result_arrays():
    (v,) = describe_result(np.arange(20.0))
    assert v.kind == "array"
    assert v.shape == (20,)
    assert v.head == ("0", "1", "2", "3", "4")
    assert v.tail == ("15", "16", "17", "18", "19")
    (v,) = describe_result(np.arange(4.0))
    assert len(v.head) == 4
    assert v.tail == ()


def test_describe_result_other_kinds():
    (v,) = describe_result(1 + 2j)
    assert (v.kind, v.text) == ("complex", "1+2j")
    assert describe_result(None)[0].kind == "none"
    (v,) = describe_result(True)
    assert (v.kind, v.text) == ("boolean", "true")
    with pytest.raises(ValueError):
        describe_result(object())


def test_evaluate_primitive():
    (v,) = evaluate_primitive(
        get_primitive("bandwidth"), {"pulse_duration": 1e-5, "chirp_rate": 1e13}
    )
    assert v.value == pytest.approx(1e8, rel=1e-12)
    with pytest.raises(ValueError, match=r"needs array inputs \(t\)"):
        evaluate_primitive(get_primitive("chirp"), {})
    with pytest.raises(ValueError):
        evaluate_primitive(get_primitive("bandwidth"), {"pulse_duration": -1.0, "chirp_rate": 1e13})


def test_tryable_count():
    tryable = [
        m
        for m in list_primitives()
        if all(a.kind != "array" for a in function_arguments(m.function))
    ]
    assert len(tryable) == 100
