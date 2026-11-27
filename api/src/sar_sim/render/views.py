"""Rendering of processing results: node views, component images and analysis reports."""

from dataclasses import asdict

import numpy as np

from sar_sim.core.blocks import AxisState, ProcessingData
from sar_sim.render.colormaps import VIRIDIS
from sar_sim.render.profiles import magnitude_db
from sar_sim.render.raster import (
    DYNAMIC_RANGE_DB,
    abs_max,
    apply_colormap,
    block_max_bands,
    db_gray,
    decimation_stride,
    png_data_url,
    to_gray,
)
from sar_sim.schemas.catalog import DomainsOut
from sar_sim.schemas.processing import (
    AxisOut,
    ChipAxisOut,
    GroundGridOut,
    ImageComponent,
    ImageOut,
    NodeView,
    PointTargetAnalysisOut,
    TargetQualityOut,
)
from sar_sim.stages.point_target_analysis_2d import PointTargetReport

_QUALITY_FIELDS: tuple[str, ...] = (
    "index",
    "error",
    "expected_along_track",
    "expected_range",
    "peak_along_track",
    "peak_range",
    "azimuth_error",
    "range_error",
    "peak_magnitude",
    "peak_phase",
    "irw_azimuth",
    "irw_range",
    "pslr_azimuth",
    "pslr_range",
    "islr_azimuth",
    "islr_range",
    "islr_2d",
    "measured_snr",
    "expected_irw_azimuth",
    "expected_irw_range",
    "expected_pslr_azimuth",
    "expected_pslr_range",
)
CUT_FLOOR_DB = -80.0


def axis_out(a: AxisState) -> AxisOut:
    """Start, step and count of a matrix axis: s, Hz, or m for a ground axis (rate in pixels/m)."""
    if a.domain in ("time", "ground"):
        return AxisOut(
            domain=a.domain, start=a.first_index / a.rate, step=1 / a.rate, count=a.length
        )
    return AxisOut(
        domain="frequency",
        start=(a.center_bin - a.length // 2) * a.rate / a.length,
        step=a.rate / a.length,
        count=a.length,
    )


def render_node_view(data: ProcessingData) -> NodeView:
    """Viridis dB magnitude PNG of a matrix, decimated by block maximum."""
    rows, cols = data.data.shape
    row_stride = decimation_stride(rows)
    col_stride = decimation_stride(cols)
    image = block_max_bands(data.data, row_stride, col_stride)
    peak = float(image.max())  # the block maxima hold the maximum of the whole matrix
    return NodeView(
        domains=DomainsOut(range=data.range.domain, azimuth=data.azimuth.domain),
        num_rows=rows,
        num_cols=cols,
        azimuth_axis=axis_out(data.azimuth),
        range_axis=axis_out(data.range),
        row_stride=row_stride,
        col_stride=col_stride,
        image_width=image.shape[1],
        image_height=image.shape[0],
        peak_magnitude=peak,
        dynamic_range_db=DYNAMIC_RANGE_DB,
        magnitude_png=png_data_url(apply_colormap(db_gray(image, peak), VIRIDIS)),
        ground_grid=(
            None if data.ground_grid is None else GroundGridOut(**asdict(data.ground_grid))
        ),
    )


def render_image(
    data: ProcessingData, component: ImageComponent, rows: tuple[int, int], cols: tuple[int, int]
) -> ImageOut:
    """PNG of one component of a window: block maximum for magnitude, subsampling otherwise."""
    (r0, r1), (c0, c1) = rows, cols
    row_stride = decimation_stride(r1 - r0)
    col_stride = decimation_stride(c1 - c0)
    window = data.data[r0:r1, c0:c1]
    if component == "magnitude":
        limit = abs_max(data.data)
        block = block_max_bands(window, row_stride, col_stride)
        pixels = apply_colormap(db_gray(block, limit), VIRIDIS)
    elif component == "phase":
        limit = float(np.pi)
        pixels = to_gray(np.angle(window[::row_stride, ::col_stride]), -np.pi, np.pi)
    else:
        limit = abs_max(data.data, "real")
        part = window[::row_stride, ::col_stride].real
        if limit > 0:
            pixels = to_gray(part, -limit, limit)
        else:
            pixels = np.full(part.shape, 128, dtype=np.uint8)
    return ImageOut(
        png=png_data_url(pixels),
        row_start=r0,
        row_stop=r1,
        col_start=c0,
        col_stop=c1,
        row_stride=row_stride,
        col_stride=col_stride,
        image_width=pixels.shape[1],
        image_height=pixels.shape[0],
        limit=limit,
    )


def _chip_axis(axis: np.ndarray) -> ChipAxisOut:
    return ChipAxisOut(start=float(axis[0]), step=float(axis[1] - axis[0]), count=len(axis))


def render_analysis(report: PointTargetReport) -> PointTargetAnalysisOut:
    """Viridis dB PNG of each chip (0 to -40 dB from its peak), dB cuts and the metrics."""
    targets = []
    for t in report.targets:
        fields = {name: getattr(t, name) for name in _QUALITY_FIELDS}
        if t.chip is None:
            targets.append(TargetQualityOut(**fields))
            continue
        magnitude = np.abs(t.chip)
        targets.append(
            TargetQualityOut(
                **fields,
                chip_png=png_data_url(
                    apply_colormap(db_gray(magnitude, float(magnitude.max())), VIRIDIS)
                ),
                chip_azimuth_axis=_chip_axis(t.chip_along_track),
                chip_range_axis=_chip_axis(t.chip_range),
                cut_azimuth_db=magnitude_db(t.cut_azimuth, floor_db=CUT_FLOOR_DB),
                cut_range_db=magnitude_db(t.cut_range, floor_db=CUT_FLOOR_DB),
            )
        )
    return PointTargetAnalysisOut(
        range_resolution=report.range_resolution,
        azimuth_resolution=report.azimuth_resolution,
        dynamic_range_db=DYNAMIC_RANGE_DB,
        range_snr_loss=report.range_snr_loss,
        azimuth_snr_loss=report.azimuth_snr_loss,
        grid=report.grid,
        targets=targets,
    )
