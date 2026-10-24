"""Request and response models of the processing graph."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

from sar_sim.schemas.catalog import DomainsOut
from sar_sim.schemas.raw_data import RawDataParams, RawTargetOut
from sar_sim.schemas.signal import FilterDesign, WindowName

NodeId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]


class RawDataNode(BaseModel, frozen=True):
    """The source: the raw data of the scenario."""

    id: NodeId
    block: Literal["raw_data"]
    input: None = None


class RangeFftNode(BaseModel, frozen=True):
    """Fourier transform along fast time."""

    id: NodeId
    block: Literal["range_fft"]
    input: NodeId
    zero_padding: bool = True


class RangeIfftNode(BaseModel, frozen=True):
    """Inverse Fourier transform along fast time."""

    id: NodeId
    block: Literal["range_ifft"]
    input: NodeId


class AzimuthFftNode(BaseModel, frozen=True):
    """Fourier transform along slow time."""

    id: NodeId
    block: Literal["azimuth_fft"]
    input: NodeId
    zero_padding: bool = True


class AzimuthIfftNode(BaseModel, frozen=True):
    """Inverse Fourier transform along slow time."""

    id: NodeId
    block: Literal["azimuth_ifft"]
    input: NodeId


class RangeCompressionNode(BaseModel, frozen=True):
    """Matched filtering of every range line."""

    id: NodeId
    block: Literal["range_compression"]
    input: NodeId
    window: WindowName = "kaiser"
    kaiser_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    taylor_nbar: int = Field(4, ge=1, le=20)
    taylor_sidelobe_level: float = Field(30.0, gt=0, le=120, allow_inf_nan=False)
    filter_design: FilterDesign = "replica"


ProcessingNode = Annotated[
    RawDataNode
    | RangeFftNode
    | RangeIfftNode
    | AzimuthFftNode
    | AzimuthIfftNode
    | RangeCompressionNode,
    Field(discriminator="block"),
]


class ProcessingRequest(BaseModel, frozen=True):
    """A scenario (the raw data model) and the processing graph run on it."""

    scenario: RawDataParams
    nodes: list[ProcessingNode] = Field(min_length=1, max_length=32)


class AxisOut(BaseModel):
    """Axis of a node's matrix: ``count`` samples from ``start`` every ``step`` (s or Hz)."""

    domain: Literal["time", "frequency"]
    start: float
    step: float
    count: int


class NodeView(BaseModel):
    """Static PNG views (data URLs) of a node's matrix and the sampling of its axes."""

    domains: DomainsOut
    num_rows: int
    num_cols: int
    azimuth_axis: AxisOut
    range_axis: AxisOut
    row_stride: int
    col_stride: int
    image_width: int
    image_height: int
    peak_magnitude: float
    dynamic_range_db: float
    magnitude_png: str
    phase_png: str


class NodeResultOut(BaseModel):
    """Outcome of one node: its views, or the error that stopped it (or its parent)."""

    id: str
    status: Literal["done", "error", "blocked"]
    error: str | None = None
    view: NodeView | None = None


class ProcessingOut(BaseModel):
    """Per-node results plus the raw data grid and the simulated targets."""

    nodes: list[NodeResultOut]
    targets: list[RawTargetOut]
    num_pulses: int
    num_samples: int
    first_pulse: int
    first_sample: int
    prf: float
    sampling_rate: float
