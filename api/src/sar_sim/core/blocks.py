"""Registry of processing blocks: stages that take and return domain-tagged matrices."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal, TypeVar

import numpy as np

Domain = Literal["time", "frequency", "ground"]

BLOCK_CATEGORIES: tuple[str, ...] = ("source", "transform", "range", "azimuth", "analysis")

ChunkAxis = Literal["rows", "columns", "whole", "matrix"]
CHUNK_AXES: tuple[str, ...] = ("rows", "columns", "whole", "matrix")

F = TypeVar("F", bound=Callable[..., Any])

STRAIGHT_TRACK_WARNING = (
    "Assumes a straight track; on a circular or helical trajectory the result shows the model "
    "mismatch."
)
WARNING_FILE = "warning.txt"  # beside the views of a stored node: its straight-track warning


@dataclass(frozen=True)
class Domains:
    """Domain of each axis; None means any (in ``accepts``) or unchanged (in ``produces``)."""

    range: Domain | None
    azimuth: Domain | None


@dataclass(frozen=True)
class AxisState:
    """Sampling of one matrix axis.

    Time: sample ``n`` is at ``(first_index + n) / rate`` and ``length == num_time``.
    Frequency: bin ``k`` is at ``(k + center_bin - length // 2) * rate / length``.
    """

    domain: Domain
    rate: float  # Hz: f_s (range) or PRF (azimuth)
    first_index: int  # absolute index of time sample 0 (m_0 or n_0)
    num_time: int  # time samples before zero padding
    length: int  # samples along the axis now
    center_bin: int = 0  # k_c, nonzero only for the azimuth frequency axis


@dataclass(frozen=True)
class GroundGrid:
    """Ground image frame of a Back-projection output (docs/theory/curved-trajectories.md)."""

    origin: tuple[float, float, float]  # q_0 (m): the scene centre at the focus height
    angle: float  # phi_c (rad): azimuth of the platform seen from the scene centre
    span: float | None  # Delta phi_s (rad): sub-aperture span; None on the straight track
    focus_height: float  # m
    depression: float  # psi (rad) at phi_c
    mean_wavenumber: tuple[float, float]  # k-bar (rad/m): (x, y) in the scene frame
    curved: bool  # the trajectory was circular or helical
    window: tuple[str, float, int, float]  # name, kaiser_beta, taylor_nbar, taylor_sidelobe_level


@dataclass(frozen=True)
class ProcessingData:
    """Complex64 matrix (rows = azimuth, columns = range) and the sampling of its axes."""

    data: np.ndarray
    azimuth: AxisState
    range: AxisState
    squint_corrected: bool = (
        False  # the squint_correction block removed the range walk and the Doppler centroid
    )
    # A chunk of the whole matrix: the axes above always describe the whole matrix; these give
    # the position of ``data`` in it (0 for a whole matrix).
    row_offset: int = 0
    col_offset: int = 0
    thermal_noise: bool = False  # the Raw data block added receiver noise
    range_snr_loss: float | None = (
        None  # dB against the ideal BT gain (Range matched filter or Range correlation)
    )
    azimuth_snr_loss: float | None = (
        None  # dB against the ideal N_a gain (Azimuth matched filter or Azimuth correlation)
    )
    pixels_summed: int | None = None  # Back-projection: pixels it summed (tile padding included)
    ground_grid: GroundGrid | None = None  # Back-projection on the ground grid: its image frame

    @property
    def domains(self) -> Domains:
        """Current domain of each axis."""
        return Domains(self.range.domain, self.azimuth.domain)

    @property
    def nbytes(self) -> int:
        """Bytes of the matrix (the cache size)."""
        return int(self.data.nbytes)


def row_span(data: ProcessingData) -> slice:
    """Rows of the whole matrix that ``data`` holds."""
    return slice(data.row_offset, data.row_offset + data.data.shape[0])


def col_span(data: ProcessingData) -> slice:
    """Columns of the whole matrix that ``data`` holds."""
    return slice(data.col_offset, data.col_offset + data.data.shape[1])


@dataclass(frozen=True)
class BlockMeta:
    """Metadata declared next to a block function."""

    name: str
    title: str
    category: str
    stage: str  # registered stage whose steps the "?" shows
    accepts: Domains | None  # None only for sources
    produces: Domains
    scenario: tuple[str, ...]  # scenario_groups() keys and run settings passed as keyword arguments
    chunk: ChunkAxis  # how a background job may split the input (see ``block``)
    function: Callable[..., Any] = field(repr=False, compare=False)  # may return a report
    straight_track: bool = False  # the block assumes a straight track (warns on a curved one)
    straight_track_unless: tuple[str, Any] | None = None  # (param, value): no warning at that value
    accepts_ground: bool = False  # the block takes processing data with ground axes
    produces_when: tuple[str, Any, Domains] | None = None  # (param, value, domains produced then)

    @property
    def sink(self) -> bool:
        """True for analysis blocks: they return a report and nothing reads them."""
        return self.category == "analysis"


_BLOCKS: dict[str, BlockMeta] = {}


def block(
    *,
    name: str,
    title: str,
    category: str,
    produces: Domains,
    accepts: Domains | None = None,
    scenario: Sequence[str] = (),
    chunk: ChunkAxis = "whole",
    stage: Callable[..., Any] | None = None,
    straight_track: bool = False,
    straight_track_unless: tuple[str, Any] | None = None,
    accepts_ground: bool = False,
    produces_when: tuple[str, Any, Domains] | None = None,
) -> Callable[[F], F]:
    """Register a function as a processing block and attach its metadata.

    Parameters
    ----------
    name : str
        Unique block name.
    title : str
        Human-readable title.
    category : str
        One of ``BLOCK_CATEGORIES``; ``"source"`` blocks take no input.
    produces : Domains
        Domain of each axis of the output; None keeps the input domain (no None for a source).
    accepts : Domains or None, default None
        Domain each axis of the input must have (None accepts any); required unless the block
        is a source.
    scenario : sequence of str, default ()
        Names in the engine map passed to the function as keyword arguments: ``scenario_groups``
        keys (``platform``, ``antenna``, ...) and the Raw data run settings.
    chunk : {"rows", "columns", "whole", "matrix"}, default "whole"
        How a background job may feed the block: ``"rows"`` = each output row depends only on
        the same input row (all columns), ``"columns"`` = the same for columns, ``"whole"`` =
        needs the whole input (read from a memmap), ``"matrix"`` = the block gets the whole
        input matrix and returns a whole matrix (not a sink). A chunk is a ``ProcessingData`` whose
        ``row_offset`` / ``col_offset`` give its place in the whole matrix; the block must read
        its per-row or per-column values at that place (see ``row_span`` and ``col_span``).
    stage : callable or None, default None
        Registered stage whose steps explain the block; defaults to the decorated function.
    straight_track : bool, default False
        True when the block models a straight track: on a circular or helical trajectory it
        still runs and its node shows ``STRAIGHT_TRACK_WARNING``.
    straight_track_unless : tuple of (str, object) or None, default None
        ``(param, value)``: the warning is not shown when the node's parameter has that value.
    accepts_ground : bool, default False
        True when the block takes processing data whose axes are both ``"ground"``.
    produces_when : tuple of (str, object, Domains) or None, default None
        ``(param, value, domains)``: the output domains when the node's parameter has that value.

    Returns
    -------
    callable
        Decorator that returns the function unchanged, with ``__block__`` set.

    Raises
    ------
    ValueError
        If the name is empty or taken, the title is empty, the category is unknown, ``chunk``
        is not one of ``CHUNK_AXES``, a source has ``accepts`` or a produced None axis, a
        non-source has no ``accepts``, scenario names repeat, or the function (or ``stage``) is
        not a registered stage.
    """
    if not name:
        raise ValueError("Block name must not be empty.")
    if name in _BLOCKS:
        raise ValueError(f"Block {name!r} is already registered.")
    if not title:
        raise ValueError(f"Block {name!r} must have a title.")
    if category not in BLOCK_CATEGORIES:
        raise ValueError(f"category must be one of {BLOCK_CATEGORIES}, got {category!r}.")
    if chunk not in CHUNK_AXES:
        raise ValueError(f"chunk must be one of {CHUNK_AXES}, got {chunk!r}.")
    if category == "source":
        if accepts is not None:
            raise ValueError(f"Source block {name!r} cannot accept an input.")
        if produces.range is None or produces.azimuth is None:
            raise ValueError(f"Source block {name!r} must produce a domain on both axes.")
    elif accepts is None:
        raise ValueError(f"Block {name!r} must declare the domains it accepts.")
    if len(set(scenario)) != len(scenario):
        raise ValueError(f"Block {name!r} repeats a scenario field.")

    def decorator(fn: F) -> F:
        owner = stage if stage is not None else fn
        if not hasattr(owner, "__stage__"):
            raise ValueError(f"Block {name!r} needs a registered stage, got {owner!r}.")
        meta = BlockMeta(
            name=name,
            title=title,
            category=category,
            stage=owner.__stage__.name,
            accepts=accepts,
            produces=produces,
            scenario=tuple(scenario),
            chunk=chunk,
            function=fn,
            straight_track=straight_track,
            straight_track_unless=straight_track_unless,
            accepts_ground=accepts_ground,
            produces_when=produces_when,
        )
        _BLOCKS[name] = meta
        fn.__block__ = meta  # type: ignore[attr-defined]
        return fn

    return decorator


def track_warning(
    meta: BlockMeta, curved: bool, params: Mapping[str, Any] | None = None
) -> str | None:
    """Warning of a node on a curved trajectory: ``STRAIGHT_TRACK_WARNING`` for a block that
    assumes a straight track, else None (also for every block on a straight track).

    A block with ``straight_track_unless == (name, value)`` shows no warning when
    ``params[name] == value``.
    """
    if not (curved and meta.straight_track):
        return None
    if meta.straight_track_unless is not None and params is not None:
        name, value = meta.straight_track_unless
        if params.get(name) == value:
            return None
    return STRAIGHT_TRACK_WARNING


def get_block(name: str) -> BlockMeta:
    """Return the metadata of a registered block.

    Raises
    ------
    KeyError
        If ``name`` is not registered.
    """
    try:
        return _BLOCKS[name]
    except KeyError:
        raise KeyError(f"Unknown block {name!r}.") from None


def list_blocks() -> list[BlockMeta]:
    """List registered blocks sorted by (category order, name)."""
    return sorted(_BLOCKS.values(), key=lambda m: (BLOCK_CATEGORIES.index(m.category), m.name))


def output_domains(
    meta: BlockMeta, given: Domains | None, params: Mapping[str, Any] | None = None
) -> Domains:
    """Domains of a block's output: ``produces`` where set, otherwise the input's.

    Parameters
    ----------
    meta : BlockMeta
        The block.
    given : Domains or None
        Domains of its input; None for a source.
    params : mapping or None, default None
        Parameters of the node (read by ``produces_when``).
    """
    if meta.produces_when is not None and params is not None:
        name, value, domains = meta.produces_when
        if params.get(name) == value:
            return domains
    if meta.accepts is None or given is None:
        return meta.produces
    return Domains(
        meta.produces.range if meta.produces.range is not None else given.range,
        meta.produces.azimuth if meta.produces.azimuth is not None else given.azimuth,
    )


def domain_mismatch(meta: BlockMeta, given: Domains) -> str | None:
    """Describe why ``given`` is not accepted by the block, or return None when it is.

    The text reads like ``"needs range frequency, got range time"``; range comes first and
    both axes are joined by ``"; "``.
    """
    if meta.accepts is None:
        return None
    if meta.accepts_ground and given.range == "ground" and given.azimuth == "ground":
        return None
    parts = []
    for axis in ("range", "azimuth"):
        wanted = getattr(meta.accepts, axis)
        have = getattr(given, axis)
        if wanted is not None and wanted != have:
            parts.append(f"needs {axis} {wanted}, got {axis} {have}")
    return "; ".join(parts) if parts else None
