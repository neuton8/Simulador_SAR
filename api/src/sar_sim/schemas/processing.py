"""Request and response models of the processing graph."""

import hashlib
import math
from typing import Annotated, Any, Literal, NamedTuple, Self

from pydantic import (
    BaseModel,
    Field,
    StringConstraints,
    field_validator,
    model_serializer,
    model_validator,
)

from sar_sim.core.graph import NodeSpec, node_keys, order_graph
from sar_sim.datasets.store import get_dataset
from sar_sim.primitives.echo.noise import MAX_NOISE_SEED
from sar_sim.schemas.catalog import DomainsOut
from sar_sim.schemas.raw_data import RawDataParams, RawTargetOut, scenario_groups, simulated_targets
from sar_sim.schemas.signal import FilterDesign, WindowName
from sar_sim.stages.raw_data import raw_data_grid
from sar_sim.stages.real_data import check_acquisition, first_sample_index

NodeId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
ReferenceRange = Literal["per_bin", "scene_centre"]
AzimuthReplica = Literal[
    "parabolic", "hyperbolic"
]  # AZIMUTH_REPLICAS of primitives/processing/correlation.py
ImageComponent = Literal["magnitude", "phase", "real"]
JobState = Literal["idle", "running", "done", "error", "cancelled"]
JobNodeStatus = Literal["queued", "running", "done", "error", "blocked"]
NoiseModel = Literal["none", "gaussian"]  # NOISE_MODELS of primitives/echo/noise.py


class RawDataNode(BaseModel, frozen=True):
    """The source: raw data of the scenario, optionally presummed, with optional receiver noise."""

    id: NodeId
    block: Literal["raw_data"]
    input: None = None
    presum: int = Field(1, ge=1, le=16)
    noise: NoiseModel = "none"
    noise_seed: int = Field(0, ge=0, le=MAX_NOISE_SEED)


class RealDataNode(BaseModel, frozen=True):
    """The source: the samples of a stored real data set (``sar-sim-raw/1``)."""

    id: NodeId
    block: Literal["real_data"]
    input: None = None
    dataset: Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,63}$")]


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


class RangeCorrelationNode(BaseModel, frozen=True):
    """Time-domain range compression: correlation of every range line with the chirp replica."""

    id: NodeId
    block: Literal["range_correlation"]
    input: NodeId
    window: WindowName = "kaiser"
    kaiser_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    taylor_nbar: int = Field(4, ge=1, le=20)
    taylor_sidelobe_level: float = Field(30.0, gt=0, le=120, allow_inf_nan=False)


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


class AzimuthCorrelationNode(BaseModel, frozen=True):
    """Time-domain azimuth compression: correlation of every range column with its replica."""

    id: NodeId
    block: Literal["azimuth_correlation"]
    input: NodeId
    window: WindowName = "kaiser"
    kaiser_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    taylor_nbar: int = Field(4, ge=1, le=20)
    taylor_sidelobe_level: float = Field(30.0, gt=0, le=120, allow_inf_nan=False)
    reference_range: ReferenceRange = "per_bin"
    replica: AzimuthReplica = "parabolic"


class BackprojectionNode(BaseModel, frozen=True):
    """Time-domain back-projection of range-compressed data: no FFT, exact range history."""

    id: NodeId
    block: Literal["backprojection"]
    input: NodeId
    window: WindowName = "kaiser"
    kaiser_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    taylor_nbar: int = Field(4, ge=1, le=20)
    taylor_sidelobe_level: float = Field(30.0, gt=0, le=120, allow_inf_nan=False)
    region: Literal["targets", "full"] = "targets"
    patch_size: int = Field(128, ge=16, le=512)
    interpolation_taps: int = Field(8, ge=2, le=16, multiple_of=2)
    interpolation_beta: float = Field(2.5, ge=0, le=20, allow_inf_nan=False)
    grid: Literal["zero_doppler", "ground"] = "zero_doppler"
    subaperture_center: float | None = Field(
        None, ge=-4 * math.pi, le=24 * math.pi, allow_inf_nan=False
    )
    subaperture_span: float | None = Field(None, gt=0, le=20 * math.pi, allow_inf_nan=False)
    focus_height: float = Field(0.0, ge=-1e4, le=1e4, allow_inf_nan=False)
    pixel_spacing: float | None = Field(None, ge=1e-4, le=10, allow_inf_nan=False)

    @model_serializer(mode="wrap")
    def _drop_defaults(self, handler: Any) -> dict[str, Any]:
        """Leave out the ground-grid fields while they hold their defaults, so a graph of
        the zero-Doppler grid keeps its key."""
        data = handler(self)
        if data.get("grid") == "zero_doppler":
            data.pop("grid", None)
        for name in ("subaperture_center", "subaperture_span", "pixel_spacing"):
            if data.get(name) is None:
                data.pop(name, None)
        if data.get("focus_height") == 0.0:
            data.pop("focus_height", None)
        return data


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
    | RealDataNode
    | RangeFftNode
    | RangeIfftNode
    | AzimuthFftNode
    | AzimuthIfftNode
    | RangeCompressionNode
    | RangeCorrelationNode
    | SquintCorrectionNode
    | RcmcNode
    | AzimuthCompressionNode
    | AzimuthCorrelationNode
    | BackprojectionNode
    | PointTargetAnalysis2dNode,
    Field(discriminator="block"),
]


class ProcessingRequest(BaseModel, frozen=True):
    """A scenario (the raw data model) and the processing graph run on it."""

    scenario: RawDataParams
    nodes: list[ProcessingNode] = Field(min_length=1, max_length=32)

    @model_validator(mode="after")
    def _check_noise(self) -> Self:
        noisy = any(isinstance(n, RawDataNode) and n.noise != "none" for n in self.nodes)
        if noisy and self.scenario.radiometry != "radar_equation":
            raise ValueError(
                "Receiver noise needs the radar_equation radiometry; "
                "set the Raw data noise to 'none'."
            )
        return self

    @model_validator(mode="after")
    def _check_real_source(self) -> Self:
        sources = [n for n in self.nodes if isinstance(n, RealDataNode)]
        if not sources:
            return self
        for source in sources:
            meta = get_dataset(source.dataset)  # ValueError: unknown or invalid data set
            check_acquisition(
                meta.prf,
                self.scenario.platform.prf,
                meta.sampling_rate,
                self.scenario.chirp.sampling_rate,
                source.dataset,
            )
        for node in self.nodes:
            if isinstance(node, PointTargetAnalysis2dNode):
                raise ValueError(
                    "point-target analysis needs simulated targets; remove it with a real "
                    "data source."
                )
            if isinstance(node, BackprojectionNode) and node.region == "targets":
                raise ValueError(
                    "Back-projection region targets needs simulated targets; use region full "
                    "with a real data source."
                )
        return self


class SourceExtent(NamedTuple):
    """What the graph's source says about its output matrix, simulated or stored."""

    first_pulse: int
    num_pulses: int
    first_sample: int
    num_samples: int
    noise_power: float | None  # W, N = k T_sys B; None for a real source or normalized radiometry
    targets: list[RawTargetOut]  # empty for a real source
    dataset: str | None  # id of the real data set; None for the simulated source


def source_extent(request: ProcessingRequest) -> SourceExtent:
    """Size and targets of the graph's source: the raw data grid or the stored data set.

    Raises
    ------
    ValueError
        For the errors of ``raw_data_grid``, or an unknown or invalid data set.
    """
    real = next((n for n in request.nodes if isinstance(n, RealDataNode)), None)
    if real is None:
        grid = raw_data_grid(**scenario_groups(request.scenario))
        return SourceExtent(
            grid.first_pulse,
            grid.num_pulses,
            grid.first_sample,
            grid.num_samples,
            grid.noise_power,
            simulated_targets(grid),
            None,
        )
    meta = get_dataset(real.dataset)
    return SourceExtent(
        0, meta.shape[0], first_sample_index(meta), meta.shape[1], None, [], real.dataset
    )


def graph_order(request: ProcessingRequest) -> tuple[list[NodeSpec], dict[str, str]]:
    """Nodes in evaluation order and the hash of each node's upstream (raises ValueError)."""
    specs = [
        NodeSpec(n.id, n.block, n.input, n.model_dump(exclude={"id", "block", "input"}))
        for n in request.nodes
    ]
    order = order_graph(specs)
    scenario_key = hashlib.sha256(request.scenario.model_dump_json().encode()).hexdigest()
    return order, node_keys(order, scenario_key)


def request_key(request: ProcessingRequest) -> str:
    """sha256 of the canonical JSON of the scenario and the nodes (ignores ImageRequest fields)."""
    plain = ProcessingRequest(scenario=request.scenario, nodes=request.nodes)
    return hashlib.sha256(plain.model_dump_json().encode()).hexdigest()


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

    domain: Literal["time", "frequency", "ground"]
    start: float
    step: float
    count: int


class GroundGridOut(BaseModel):
    """Ground image frame of a node (see ``GroundGrid``): angles in rad, lengths in m."""

    origin: tuple[float, float, float]
    angle: float
    span: float | None
    focus_height: float
    depression: float
    mean_wavenumber: tuple[float, float]
    curved: bool
    window: tuple[str, float, int, float]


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
    ground_grid: GroundGridOut | None = None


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
    expected_irw_azimuth: float | None = None
    expected_irw_range: float | None = None
    expected_pslr_azimuth: float | None = None
    expected_pslr_range: float | None = None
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
    measured_snr: float | None = None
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
    range_snr_loss: float | None = None  # dB
    azimuth_snr_loss: float | None = None
    grid: Literal["time", "ground"] = "time"
    targets: list[TargetQualityOut]


class NodeTimingOut(BaseModel):
    """Block computation time of a node: measured now, or stored with a cached result."""

    compute_seconds: float | None = None  # wall time of the block call; None when unknown
    cached: bool = False  # True when this run did not compute the node
    measured_in: Literal["live", "job"] | None = None  # where compute_seconds was measured
    pixels_summed: int | None = None  # Back-projection only: pixels actually summed


class NodeResultOut(BaseModel):
    """Outcome of one node: its views (or analysis, for a sink), the error that stopped it, or
    ``pending`` (background mode, not stored yet)."""

    id: str
    status: Literal["done", "error", "blocked", "pending"]
    error: str | None = None
    view: NodeView | None = None
    analysis: PointTargetAnalysisOut | None = None
    timing: NodeTimingOut | None = None
    warning: str | None = None  # a done node that assumes a straight track on a curved one


class ProcessingOut(BaseModel):
    """Per-node results plus the raw data grid and the simulated targets.

    With a real data source ``dataset`` is its id, ``targets`` is empty and ``noise_power`` None.
    """

    nodes: list[NodeResultOut]
    targets: list[RawTargetOut]
    num_pulses: int
    num_samples: int
    first_pulse: int
    first_sample: int
    prf: float
    sampling_rate: float
    dataset: str | None = None  # id of the real data set that is the source; None = simulated
    noise_power: float | None  # W, N = k T_sys B (radar_equation); None in normalized
    mode: Literal["live", "background"]  # background: over live_limit, nothing computed here
    # Why the graph is a background job: "samples" = the raw data are over live_limit,
    # "full_backprojection" = a Back-projection node has region "full"; None in live mode.
    background_reason: Literal["samples", "full_backprojection", "long_backprojection"] | None = (
        None
    )
    request_key: str  # sha256 of the request; a job with the same key ran this graph
    raw_samples: int  # samples of the Raw data output (after presum)
    live_limit: int
    background_limit: int


class JobOut(BaseModel):
    """State of the background job: per-node status in evaluation order."""

    state: JobState
    id: str | None = None
    request_key: str | None = None
    nodes: dict[str, JobNodeStatus] = Field(default_factory=dict)
    errors: dict[str, str] = Field(default_factory=dict)  # node id -> message
    timings: dict[str, NodeTimingOut] = Field(default_factory=dict)  # node id -> timing
    current_title: str | None = None  # title of the block running now
    progress: float | None = None  # fraction of the running block's chunks done
    started_at: float | None = None  # Unix time, s
    finished_at: float | None = None
    error: str | None = None  # the job itself failed (worker crash, killed)


class StoreOut(BaseModel):
    """The on-disk store of background results."""

    path: str
    num_nodes: int
    total_bytes: int
    max_bytes: int


class MachineOut(BaseModel):
    """Resources of the API machine and the limits derived from them."""

    physical_cores: int
    total_ram: int
    available_ram: int
    disk_free: int  # at the store root
    live_samples: int
    background_samples: int
    store_bytes: int
    job_threads: int
    job_ram_bytes: int
