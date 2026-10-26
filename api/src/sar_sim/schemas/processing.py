"""Request and response models of the processing graph."""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator

from sar_sim.schemas.catalog import DomainsOut
from sar_sim.schemas.raw_data import RawDataParams, RawTargetOut
from sar_sim.schemas.signal import FilterDesign, WindowName

NodeId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
ReferenceRange = Literal["per_bin", "scene_centre"]
ImageComponent = Literal["magnitude", "phase", "real"]


class RawDataNode(BaseModel, frozen=True):
    """The source: the raw data of the scenario, optionally presummed in azimuth."""

    id: NodeId
    block: Literal["raw_data"]
    input: None = None
    presum: int = Field(1, ge=1, le=16)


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


class SquintCorrectionNode(BaseModel, frozen=True):
    """Removes the linear range walk and the Doppler centroid (range frequency, slow time)."""

    id: NodeId
    block: Literal["squint_correction"]
    input: NodeId


class RcmcNode(BaseModel, frozen=True):
    """Range cell migration correction in the range-Doppler domain."""

    id: NodeId
    block: Literal["rcmc"]
    input: NodeId
    reference_range: ReferenceRange = "per_bin"


class AzimuthCompressionNode(BaseModel, frozen=True):
    """Azimuth matched filtering in the range-Doppler domain."""

    id: NodeId
    block: Literal["azimuth_compression"]
    input: NodeId
    window: WindowName = "kaiser"
    kaiser_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    taylor_nbar: int = Field(4, ge=1, le=20)
    taylor_sidelobe_level: float = Field(30.0, gt=0, le=120, allow_inf_nan=False)
    reference_range: ReferenceRange = "per_bin"


class PointTargetAnalysis2dNode(BaseModel, frozen=True):
    """Quality of every focused point target (a sink: nothing reads it)."""

    id: NodeId
    block: Literal["point_target_analysis_2d"]
    input: NodeId
    chip_size: int = Field(32, ge=8, le=64)
    upsample_factor: int = Field(16, ge=1, le=16)
    main_lobe_factor: float = Field(2.8, gt=0, le=10, allow_inf_nan=False)


ProcessingNode = Annotated[
    RawDataNode
    | RangeFftNode
    | RangeIfftNode
    | AzimuthFftNode
    | AzimuthIfftNode
    | RangeCompressionNode
    | SquintCorrectionNode
    | RcmcNode
    | AzimuthCompressionNode
    | PointTargetAnalysis2dNode,
    Field(discriminator="block"),
]


class ProcessingRequest(BaseModel, frozen=True):
    """A scenario (the raw data model) and the processing graph run on it."""

    scenario: RawDataParams
    nodes: list[ProcessingNode] = Field(min_length=1, max_length=32)


class ImageRequest(ProcessingRequest, frozen=True):
    """A processing request plus the node, component and sample window of the image wanted."""

    node: NodeId
    component: ImageComponent = "magnitude"
    rows: tuple[int, int] | None = None  # half-open [start, stop) pulse indices; None = all
    cols: tuple[int, int] | None = None  # half-open [start, stop) range-sample indices; None = all

    @field_validator("rows", "cols")
    @classmethod
    def _check_window(cls, value: tuple[int, int] | None) -> tuple[int, int] | None:
        if value is not None and not 0 <= value[0] < value[1]:
            raise ValueError("A window must satisfy 0 <= start < stop.")
        return value


class ImageOut(BaseModel):
    """PNG data URL of one component of a window of a node's matrix and how it was sampled."""

    png: str
    row_start: int
    row_stop: int
    col_start: int
    col_stop: int
    row_stride: int
    col_stride: int
    image_width: int
    image_height: int
    limit: float  # colour scale: matrix peak (magnitude), pi (phase) or max |real part| (real)


class AxisOut(BaseModel):
    """Axis of a node's matrix: ``count`` samples from ``start`` every ``step`` (s or Hz)."""

    domain: Literal["time", "frequency"]
    start: float
    step: float
    count: int


class NodeView(BaseModel):
    """Static dB-magnitude PNG (data URL) of a node's matrix and the sampling of its axes."""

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


class ChipAxisOut(BaseModel):
    """Chip axis: ``count`` samples from ``start`` every ``step`` (m)."""

    start: float
    step: float
    count: int


class TargetQualityOut(BaseModel):
    """Quality of one target (m, dB, rad); measured fields are None when not measurable."""

    index: int
    error: str | None = None
    expected_along_track: float
    expected_range: float
    peak_along_track: float | None = None
    peak_range: float | None = None
    azimuth_error: float | None = None
    range_error: float | None = None
    peak_magnitude: float | None = None
    peak_phase: float | None = None
    irw_azimuth: float | None = None
    irw_range: float | None = None
    pslr_azimuth: float | None = None
    pslr_range: float | None = None
    islr_azimuth: float | None = None
    islr_range: float | None = None
    islr_2d: float | None = None
    chip_png: str | None = None
    chip_azimuth_axis: ChipAxisOut | None = None
    chip_range_axis: ChipAxisOut | None = None
    cut_azimuth_db: list[float] | None = None
    cut_range_db: list[float] | None = None


class PointTargetAnalysisOut(BaseModel):
    """Result of an analysis node: the unweighted resolutions and one entry per target."""

    range_resolution: float
    azimuth_resolution: float
    dynamic_range_db: float
    targets: list[TargetQualityOut]


class NodeResultOut(BaseModel):
    """Outcome of one node: its views (or analysis, for a sink), or the error that stopped it."""

    id: str
    status: Literal["done", "error", "blocked"]
    error: str | None = None
    view: NodeView | None = None
    analysis: PointTargetAnalysisOut | None = None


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
