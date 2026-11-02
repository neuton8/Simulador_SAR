"""Registry of primitives and stages with their equation metadata."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any, TypeVar

GROUPS: tuple[str, ...] = ("signal", "geometry", "echo", "processing", "quality")

F = TypeVar("F", bound=Callable[..., Any])


@dataclass(frozen=True)
class Param:
    """A user-settable argument of a primitive or stage."""

    name: str
    unit: str
    description: str = ""
    symbol: str = ""


@dataclass(frozen=True)
class PrimitiveMeta:
    """Metadata declared next to a primitive function."""

    name: str
    group: str
    equation: str
    symbols: dict[str, str]
    params: tuple[Param, ...]
    summary: str
    module: str
    function: Callable[..., Any] = field(repr=False, compare=False)
    reference: str = ""


@dataclass(frozen=True)
class Step:
    """One step of a stage's explanation; inline math in ``text`` goes between ``$`` signs.

    ``reference`` cites the source of ``equation``.
    """

    title: str
    text: str
    equation: str = ""
    primitives: tuple[Callable[..., Any], ...] = ()
    reference: str = ""


@dataclass(frozen=True)
class StepMeta:
    """A stage step as served by the catalog (primitives by name)."""

    title: str
    text: str
    equation: str
    primitives: tuple[str, ...]
    reference: str = ""


@dataclass(frozen=True)
class StageMeta:
    """Metadata declared next to a stage function."""

    name: str
    title: str
    params: tuple[Param, ...]
    primitives: tuple[str, ...]
    summary: str
    module: str
    function: Callable[..., Any] = field(repr=False, compare=False)
    steps: tuple[StepMeta, ...] = ()


_PRIMITIVES: dict[str, PrimitiveMeta] = {}
_STAGES: dict[str, StageMeta] = {}


def _summary(fn: Callable[..., Any]) -> str:
    """First non-empty docstring line of ``fn``, or an empty string."""
    for line in (fn.__doc__ or "").splitlines():
        if line.strip():
            return line.strip()
    return ""


def _check_unique_params(params: Sequence[Param]) -> None:
    """Raise ValueError if two params share a name."""
    names = [p.name for p in params]
    for name in names:
        if names.count(name) > 1:
            raise ValueError(f"Duplicate param name {name!r}.")


def primitive(
    *,
    name: str,
    group: str,
    equation: str,
    symbols: dict[str, str],
    params: Sequence[Param] = (),
    reference: str = "",
) -> Callable[[F], F]:
    """Register a function as a primitive and attach its metadata.

    Parameters
    ----------
    name : str
        Unique primitive name.
    group : str
        One of ``GROUPS``.
    equation : str
        Raw LaTeX of the math the function implements.
    symbols : dict of str to str
        Legend for the symbols in ``equation``, with units.
    params : sequence of Param, default ()
        User-settable arguments.
    reference : str, default ""
        Source of the equation, e.g. "Handout eq. (5.8)"; empty when none is cited.

    Returns
    -------
    callable
        Decorator that returns the function unchanged, with ``__primitive__`` set.

    Raises
    ------
    ValueError
        If the name is empty or taken, the group is unknown, the equation is blank, the
        symbols are empty, or param names repeat.
    """
    if not name:
        raise ValueError("Primitive name must not be empty.")
    if name in _PRIMITIVES:
        raise ValueError(f"Primitive {name!r} is already registered.")
    if group not in GROUPS:
        raise ValueError(f"group must be one of {GROUPS}, got {group!r}.")
    if not equation.strip():
        raise ValueError(f"Primitive {name!r} must declare a non-empty equation.")
    if not symbols:
        raise ValueError(f"Primitive {name!r} must declare its symbols.")
    _check_unique_params(params)

    def decorator(fn: F) -> F:
        meta = PrimitiveMeta(
            name=name,
            group=group,
            equation=equation,
            symbols=dict(symbols),
            params=tuple(params),
            summary=_summary(fn),
            module=fn.__module__,
            function=fn,
            reference=reference,
        )
        _PRIMITIVES[name] = meta
        fn.__primitive__ = meta  # type: ignore[attr-defined]
        return fn

    return decorator


def stage(
    *,
    name: str,
    title: str,
    primitives: Sequence[Callable[..., Any]],
    params: Sequence[Param] = (),
    steps: Sequence[Step] = (),
) -> Callable[[F], F]:
    """Register a function as a stage composed of the given primitives.

    Parameters
    ----------
    name : str
        Unique stage name.
    title : str
        Human-readable title.
    primitives : sequence of callable
        Registered primitive functions the stage calls.
    params : sequence of Param, default ()
        User-settable arguments.
    steps : sequence of Step, default ()
        Ordered step-by-step explanation of the stage; each step may cite primitives of the
        stage.

    Returns
    -------
    callable
        Decorator that returns the function unchanged, with ``__stage__`` set.

    Raises
    ------
    ValueError
        If the name is empty or taken, the title is empty, ``primitives`` is empty or holds
        a non-primitive, param names repeat, a step has no title or text, or a step lists a
        primitive that is not one of the stage primitives.
    """
    if not name:
        raise ValueError("Stage name must not be empty.")
    if name in _STAGES:
        raise ValueError(f"Stage {name!r} is already registered.")
    if not title:
        raise ValueError(f"Stage {name!r} must have a title.")
    if not primitives:
        raise ValueError(f"Stage {name!r} must list at least one primitive.")
    for p in primitives:
        if not hasattr(p, "__primitive__"):
            raise ValueError(f"Stage {name!r} lists {p!r}, which is not a registered primitive.")
    _check_unique_params(params)
    primitive_names = tuple(p.__primitive__.name for p in primitives)
    step_metas = []
    for step in steps:
        if not step.title or not step.text:
            raise ValueError(f"Stage {name!r} has a step without a title or text.")
        step_names = []
        for p in step.primitives:
            if not hasattr(p, "__primitive__") or p.__primitive__.name not in primitive_names:
                raise ValueError(
                    f"Stage {name!r} step {step.title!r} lists {p!r}, "
                    "which is not one of the stage primitives."
                )
            step_names.append(p.__primitive__.name)
        step_metas.append(
            StepMeta(step.title, step.text, step.equation, tuple(step_names), step.reference)
        )

    def decorator(fn: F) -> F:
        meta = StageMeta(
            name=name,
            title=title,
            params=tuple(params),
            primitives=primitive_names,
            summary=_summary(fn),
            module=fn.__module__,
            function=fn,
            steps=tuple(step_metas),
        )
        _STAGES[name] = meta
        fn.__stage__ = meta  # type: ignore[attr-defined]
        return fn

    return decorator


def get_primitive(name: str) -> PrimitiveMeta:
    """Return the metadata of a registered primitive.

    Raises
    ------
    KeyError
        If ``name`` is not registered.
    """
    try:
        return _PRIMITIVES[name]
    except KeyError:
        raise KeyError(f"Unknown primitive {name!r}.") from None


def list_primitives(group: str | None = None) -> list[PrimitiveMeta]:
    """List registered primitives sorted by (group, name), optionally filtered by group.

    Raises
    ------
    ValueError
        If ``group`` is not in ``GROUPS``.
    """
    if group is not None and group not in GROUPS:
        raise ValueError(f"group must be one of {GROUPS}, got {group!r}.")
    metas = [m for m in _PRIMITIVES.values() if group is None or m.group == group]
    return sorted(metas, key=lambda m: (m.group, m.name))


def get_stage(name: str) -> StageMeta:
    """Return the metadata of a registered stage.

    Raises
    ------
    KeyError
        If ``name`` is not registered.
    """
    try:
        return _STAGES[name]
    except KeyError:
        raise KeyError(f"Unknown stage {name!r}.") from None


def list_stages() -> list[StageMeta]:
    """List registered stages sorted by name."""
    return sorted(_STAGES.values(), key=lambda m: m.name)
