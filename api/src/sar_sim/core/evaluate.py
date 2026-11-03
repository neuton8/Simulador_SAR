"""Run one registered primitive on plain numbers, for the model page's Try equation."""

import inspect
import math
import numbers
import types
import typing
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np

from sar_sim.core.registry import PrimitiveMeta, StageMeta

ArgumentKind = Literal["float", "int", "bool", "array"]
ValueKind = Literal["number", "complex", "boolean", "none", "array"]
MAX_INT_ARGUMENT = 1_000_000
PREVIEW = 5


@dataclass(frozen=True)
class Argument:
    """One argument of a function: its name, what a number form can pass, and its default."""

    name: str
    kind: ArgumentKind
    default: float | bool | None = None


@dataclass(frozen=True)
class Value:
    """One returned value formatted for display; arrays keep their shape and a preview."""

    kind: ValueKind
    text: str = ""
    value: float | None = None
    shape: tuple[int, ...] = ()
    head: tuple[str, ...] = ()
    tail: tuple[str, ...] = ()


def argument_kind(annotation: object) -> ArgumentKind:
    """Map a resolved type hint to what a number form can pass.

    ``bool`` -> "bool", ``int`` -> "int", ``float`` -> "float", a union holding ``float``
    (``np.ndarray | float``) -> "float"; anything else (arrays, sequences, tuples, a missing
    hint) -> "array". ``bool`` is tested before ``int``.
    """
    if annotation is bool:
        return "bool"
    if annotation is int:
        return "int"
    if annotation is float:
        return "float"
    if typing.get_origin(annotation) in (typing.Union, types.UnionType) and (
        float in typing.get_args(annotation)
    ):
        return "float"
    return "array"


def function_arguments(fn: Callable[..., Any]) -> tuple[Argument, ...]:
    """Arguments of ``fn`` in signature order, kinds from ``typing.get_type_hints(fn)``.

    ``default`` is the signature default when it is a bool (kept as bool) or a real number
    (as float); otherwise None.
    """
    hints = typing.get_type_hints(fn)
    arguments = []
    for name, parameter in inspect.signature(fn).parameters.items():
        default = parameter.default
        if isinstance(default, bool):
            kept: float | bool | None = default
        elif isinstance(default, numbers.Real):
            kept = float(default)
        else:
            kept = None
        arguments.append(
            Argument(name, argument_kind(hints.get(name, inspect.Parameter.empty)), kept)
        )
    return tuple(arguments)


def source_location(fn: Callable[..., Any]) -> str:
    """Repo-relative ``file:line`` of ``fn``: ``"api/src/" + module path + ".py:" + line``.

    The line is ``fn.__code__.co_firstlineno``, the first decorator line (``@primitive(``,
    ``@stage(`` or ``@block(``), where the equation metadata starts.
    """
    path = fn.__module__.replace(".", "/")
    return f"api/src/{path}.py:{fn.__code__.co_firstlineno}"


def scenario_arguments(meta: PrimitiveMeta, stages: Sequence[StageMeta]) -> frozenset[str]:
    """Argument names of ``meta`` the web form may fill from the scenario.

    A name qualifies when stage Params with that name exist, all with one unit, and the
    primitive either declares no Param of that name or declares it with that same unit
    (``received_power.system_loss`` is linear in the primitive, dB in the stages: excluded).
    """
    stage_units: dict[str, set[str]] = {}
    for stage in stages:
        for p in stage.params:
            stage_units.setdefault(p.name, set()).add(p.unit)
    declared = {p.name: p.unit for p in meta.params}
    names = set()
    for argument in function_arguments(meta.function):
        units = stage_units.get(argument.name)
        if units is None or len(units) != 1:
            continue
        if argument.name in declared and declared[argument.name] not in units:
            continue
        names.add(argument.name)
    return frozenset(names)


def call_arguments(
    arguments: Sequence[Argument], values: Mapping[str, float | bool]
) -> dict[str, float | int | bool]:
    """Check and convert form values into keyword arguments.

    Raises
    ------
    ValueError
        "Unknown argument(s): a, b." for names not in ``arguments``;
        "Missing argument 'x'." for a missing argument without default (a missing one with a
        default is omitted so the default applies); "x must be true or false." for a bool
        argument given a number; "x must be a number." for a number argument given a bool;
        "x must be finite." for NaN/inf; "x must be an integer, got 10.5." for an int
        argument with a fractional value; "x = 2000000 is above the Try equation limit of
        1000000." when |int| > MAX_INT_ARGUMENT. Ints are passed as ``int``.
    """
    known = {a.name for a in arguments}
    unknown = sorted(set(values) - known)
    if unknown:
        raise ValueError(f"Unknown argument(s): {', '.join(unknown)}.")
    call: dict[str, float | int | bool] = {}
    for a in arguments:
        if a.name not in values:
            if a.default is None:
                raise ValueError(f"Missing argument {a.name!r}.")
            continue
        value = values[a.name]
        if a.kind == "bool":
            if not isinstance(value, bool):
                raise ValueError(f"{a.name} must be true or false.")
            call[a.name] = value
            continue
        if isinstance(value, bool):
            raise ValueError(f"{a.name} must be a number.")
        if not math.isfinite(value):
            raise ValueError(f"{a.name} must be finite.")
        if a.kind == "int":
            if value != int(value):
                raise ValueError(f"{a.name} must be an integer, got {value:g}.")
            if abs(value) > MAX_INT_ARGUMENT:
                raise ValueError(
                    f"{a.name} = {int(value)} is above the Try equation limit "
                    f"of {MAX_INT_ARGUMENT}."
                )
            call[a.name] = int(value)
        else:
            call[a.name] = float(value)
    return call


def format_number(x: complex | float | int) -> str:
    """Display text: ints as ``str(int)``, reals as ``f"{x:.12g}"`` ("inf", "nan" included),
    complex as ``f"{re:.12g}{sign}{abs(im):.12g}j"`` (sign "+" when im >= 0, else "-")."""
    if isinstance(x, numbers.Integral):
        return str(int(x))
    if isinstance(x, numbers.Real):
        return f"{float(x):.12g}"
    z = complex(x)
    sign = "+" if z.imag >= 0 else "-"
    return f"{z.real:.12g}{sign}{abs(z.imag):.12g}j"


def _array_item(x: Any) -> str:
    """Text of one array element (bools as true/false)."""
    if isinstance(x, (bool, np.bool_)):
        return "true" if x else "false"
    return format_number(x)


def _describe_one(result: object) -> Value:
    """Describe a single (non-tuple) result."""
    if result is None:
        return Value("none", "None")
    if isinstance(result, (bool, np.bool_)):
        return Value("boolean", "true" if result else "false")
    if isinstance(result, np.ndarray):
        if result.ndim == 0:
            return _describe_one(result.item())
        flat = result.ravel().tolist()
        if len(flat) <= 2 * PREVIEW:
            head, tail = flat, []
        else:
            head, tail = flat[:PREVIEW], flat[-PREVIEW:]
        return Value(
            "array",
            shape=tuple(int(n) for n in result.shape),
            head=tuple(_array_item(x) for x in head),
            tail=tuple(_array_item(x) for x in tail),
        )
    if isinstance(result, numbers.Integral):
        return Value("number", str(int(result)), float(result))
    if isinstance(result, numbers.Real):
        x = float(result)
        return Value("number", format_number(x), x if math.isfinite(x) else None)
    if isinstance(result, numbers.Complex):
        return Value("complex", format_number(complex(result)))
    raise ValueError(f"Unsupported result type {type(result).__name__}.")


def describe_result(result: object) -> tuple[Value, ...]:
    """One Value per item of a tuple result, or one Value for any other result.

    None -> kind "none", text "None"; bool / np.bool_ -> "boolean", text "true"/"false";
    0-d ndarray -> described as its ``.item()``; ndarray -> "array" with ``shape``, and the
    flattened values formatted by ``format_number``: all of them in ``head`` when
    ``size <= 2 * PREVIEW``, else the first PREVIEW in ``head`` and the last PREVIEW in
    ``tail``; integers (``numbers.Integral``) -> "number", text ``str``, ``value`` float;
    reals -> "number", ``value`` the float when finite else None; complex -> "complex",
    text only. Any other type raises ValueError("Unsupported result type <name>.").
    """
    if isinstance(result, tuple):
        return tuple(_describe_one(item) for item in result)
    return (_describe_one(result),)


def evaluate_primitive(
    meta: PrimitiveMeta, values: Mapping[str, float | bool]
) -> tuple[Value, ...]:
    """Run ``meta.function`` on form values and describe its result.

    Raises
    ------
    ValueError
        "<name> needs array inputs (t, window); it cannot be tried with numbers." when any
        argument kind is "array"; the errors of ``call_arguments``; the primitive's own
        ValueError; ZeroDivisionError, OverflowError and FloatingPointError re-raised as
        ValueError("<name> failed: <message>."). The call runs under
        ``np.errstate(all="ignore")``.
    """
    arguments = function_arguments(meta.function)
    arrays = [a.name for a in arguments if a.kind == "array"]
    if arrays:
        raise ValueError(
            f"{meta.name} needs array inputs ({', '.join(arrays)}); "
            "it cannot be tried with numbers."
        )
    call = call_arguments(arguments, values)
    try:
        with np.errstate(all="ignore"):
            result = meta.function(**call)
    except (ZeroDivisionError, OverflowError, FloatingPointError) as exc:
        raise ValueError(f"{meta.name} failed: {exc}.") from exc
    return describe_result(result)
