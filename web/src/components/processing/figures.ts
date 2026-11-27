import * as d3 from "d3";
import { renderLineFigure, renderRasterFigure, saveFigure, type RasterFigureSpec } from "@/components/plots/figure";
import type { ColorbarSpec } from "@/components/plots/RasterPlot";
import type { ImageOut, NodeView, PointTargetAnalysisOut, TargetQualityOut } from "@/lib/api/client";
import type { ProcessingCatalog } from "@/lib/api/CatalogProvider";
import { fileStamp } from "@/lib/download";
import { instanceOf, instanceRef, type ProcessingGraph } from "@/lib/processing/graph";
import type { ProcessingRun } from "@/lib/useProcessingRun";
import { axisDisplay, chipAxis } from "./axes";

export const GRAY = d3.interpolateRgb("black", "white");

const PI_LABELS = new Map([
  [-Math.PI, "−π"],
  [-Math.PI / 2, "−π/2"],
  [0, "0"],
  [Math.PI / 2, "π/2"],
  [Math.PI, "π"],
]);

export const PHASE_COLORBAR: ColorbarSpec = {
  domain: [-Math.PI, Math.PI],
  interpolate: GRAY,
  label: "rad",
  ticks: [...PI_LABELS.keys()],
  tickFormat: (value) => PI_LABELS.get(value) ?? String(value),
};

/** dB colorbar of the magnitude images: 0 dB at the top, a tick every 5 dB. */
export function magnitudeColorbar(dynamicRangeDb: number): ColorbarSpec {
  return {
    domain: [-dynamicRangeDb, 0],
    interpolate: d3.interpolateViridis,
    label: "dB",
    ticks: d3.range(-dynamicRangeDb, 1, 5),
  };
}

/** Symmetric amplitude colorbar of the real part. */
export function realColorbar(limit: number): ColorbarSpec {
  return { domain: [-limit, limit], interpolate: GRAY, label: "Amplitude" };
}

/** dB colorbar of the analysis chip: a tick every 10 dB. */
export function chipColorbar(dynamicRangeDb: number): ColorbarSpec {
  return {
    domain: [-dynamicRangeDb, 0],
    interpolate: d3.interpolateViridis,
    label: "dB",
    ticks: d3.range(-dynamicRangeDb, 1, 10),
  };
}

export const CUT_Y_DOMAIN: [number, number] = [-60, 3];
export const CUT_LINES = [{ y: -3.01, label: "−3 dB" }];
export const CUT_PRINT_COLOR = { azimuth: "#0369a1", range: "#be185d" } as const;

export type ViewComponent = "magnitude" | "phase" | "real";
export const COMPONENT_TITLE: Record<ViewComponent, string> = {
  magnitude: "Magnitude (dB)",
  phase: "Phase",
  real: "Real part",
};

export interface FigureSource {
  nodeId: string; // flow id ("n3", or "n5-2" inside a group)
  block: string; // block id, e.g. "range_compression"
  blockTitle: string; // catalog title, e.g. "Range matched filter"
  /** JSON of the ProcessingRequest that produced the image; undefined when unknown. */
  requestKey: string | undefined;
}

type Grid = PointTargetAnalysisOut["grid"];

/** Axis labels of the chip and the cuts: the time image's, or the ground image's (R-PRC-86). */
const CHIP_LABELS = {
  time: { range: "Slant range R − R₀ (m)", azimuth: "Along-track x − x₀ (m)" },
  ground: { range: "Ground range u − u₀ (m)", azimuth: "Cross-range v − v₀ (m)" },
} as const;
const CUT_NAME = {
  time: { azimuth: "Azimuth", range: "Range" },
  ground: { azimuth: "Cross-range", range: "Ground range" },
} as const;

/** Chip and cut axis labels of an analysis grid. */
export function chipLabels(grid: Grid): { range: string; azimuth: string } {
  return CHIP_LABELS[grid];
}

/** Cut names of an analysis grid, "Azimuth" / "Range" on a time image. */
export function cutNames(grid: Grid): { range: string; azimuth: string } {
  return CUT_NAME[grid];
}

/** Magnitude image of the whole matrix that comes with the run. */
export function fullMagnitude(view: NodeView): ImageOut {
  return {
    png: view.magnitude_png,
    row_start: 0,
    row_stop: view.num_rows,
    col_start: 0,
    col_stop: view.num_cols,
    row_stride: view.row_stride,
    col_stride: view.col_stride,
    image_width: view.image_width,
    image_height: view.image_height,
    limit: view.peak_magnitude,
  };
}

/** Raster spec of one image of a node: its PNG over the displayed ranges of its sample window. */
export function viewFigure(
  view: NodeView,
  image: ImageOut,
  velocity: number,
  colorbar: ColorbarSpec,
): RasterFigureSpec {
  const x = axisDisplay(view.range_axis, "range", velocity, [image.col_start, image.col_stop]);
  const y = axisDisplay(view.azimuth_axis, "azimuth", velocity, [image.row_start, image.row_stop]);
  return { src: image.png, xDomain: x.domain, yDomain: y.domain, xLabel: x.label, yLabel: y.label, colorbar };
}

/** Chip spec of an analysed target (axes relative to the expected position); null without a chip. */
export function chipFigure(analysis: PointTargetAnalysisOut, target: TargetQualityOut): RasterFigureSpec | null {
  if (!target.chip_png || !target.chip_azimuth_axis || !target.chip_range_axis) return null;
  const azimuth = chipAxis(target.chip_azimuth_axis, target.expected_along_track);
  const range = chipAxis(target.chip_range_axis, target.expected_range);
  return {
    src: target.chip_png,
    xDomain: range.domain,
    yDomain: azimuth.domain,
    xLabel: CHIP_LABELS[analysis.grid].range,
    yLabel: CHIP_LABELS[analysis.grid].azimuth,
    colorbar: chipColorbar(analysis.dynamic_range_db),
  };
}

function fileName(source: FigureSource, parts: string[], now: Date): string {
  return `sar-sim_${[source.block, ...parts].join("_")}_${fileStamp(now)}.png`;
}

function metadata(
  source: FigureSource,
  title: string,
  description: string,
  figure: Record<string, unknown>,
  now: Date,
): Record<string, string> {
  const where = `${source.blockTitle} (${source.block}), node ${source.nodeId}`;
  return {
    Title: `${source.blockTitle} · ${title}`,
    Software: "SAR Simulator",
    "Creation Time": now.toISOString(),
    Description: `${where}: ${description}`,
    "sar-sim:figure": JSON.stringify({ node: source.nodeId, block: source.block, ...figure }),
    ...(source.requestKey !== undefined ? { "sar-sim:request": source.requestKey } : {}),
  };
}

/** Renders and downloads one image of a node as shown (zoom window included). */
export async function saveViewImage(args: {
  source: FigureSource;
  view: NodeView;
  image: ImageOut;
  component: ViewComponent;
  colorbar: ColorbarSpec;
  velocity: number;
}): Promise<void> {
  const { source, view, image, component, colorbar, velocity } = args;
  const now = new Date();
  const zoomed =
    image.row_start !== 0 ||
    image.row_stop !== view.num_rows ||
    image.col_start !== 0 ||
    image.col_stop !== view.num_cols;
  const png = await renderRasterFigure(viewFigure(view, image, velocity, colorbar));
  const name = COMPONENT_TITLE[component];
  const description =
    `${name}, rows ${image.row_start}-${image.row_stop} of ${view.num_rows}, ` +
    `columns ${image.col_start}-${image.col_stop} of ${view.num_cols} ` +
    `(half-open sample windows; image ${image.image_height} x ${image.image_width} px, ` +
    `stride ${image.row_stride} x ${image.col_stride}).`;
  await saveFigure(
    png,
    fileName(source, zoomed ? [component, "zoom"] : [component], now),
    metadata(
      source,
      name,
      description,
      {
        component,
        rows: [image.row_start, image.row_stop],
        cols: [image.col_start, image.col_stop],
        num_rows: view.num_rows,
        num_cols: view.num_cols,
        row_stride: image.row_stride,
        col_stride: image.col_stride,
      },
      now,
    ),
  );
}

/** Renders and downloads the chip of an analysed target. */
export async function saveChipImage(args: {
  source: FigureSource;
  analysis: PointTargetAnalysisOut;
  target: TargetQualityOut;
}): Promise<void> {
  const { source, analysis, target } = args;
  const spec = chipFigure(analysis, target);
  if (!spec) return;
  const now = new Date();
  const n = target.index + 1;
  const png = await renderRasterFigure(spec);
  await saveFigure(
    png,
    fileName(source, [`target${n}`, "chip"], now),
    metadata(
      source,
      `Target ${n} chip`,
      `chip of target ${n}, centred on its expected position.`,
      { component: "chip", target: n },
      now,
    ),
  );
}

/** Renders and downloads one cut of an analysed target over `xDomain` (the whole chip when null). */
export async function saveCutImage(args: {
  source: FigureSource;
  target: TargetQualityOut;
  axis: "azimuth" | "range";
  xDomain: [number, number] | null;
  /** Grid of the analysis; a time image when left out. */
  grid?: Grid;
}): Promise<void> {
  const { source, target, axis, xDomain, grid = "time" } = args;
  const chip = axis === "azimuth" ? target.chip_azimuth_axis : target.chip_range_axis;
  const cut = axis === "azimuth" ? target.cut_azimuth_db : target.cut_range_db;
  if (!chip || !cut) return;
  const { values } = chipAxis(chip, axis === "azimuth" ? target.expected_along_track : target.expected_range);
  const whole: [number, number] = [values[0], values[values.length - 1]];
  const domain = xDomain ?? whole;
  const tolerance = 1e-9 * (whole[1] - whole[0]);
  const zoomed = Math.abs(domain[0] - whole[0]) > tolerance || Math.abs(domain[1] - whole[1]) > tolerance;
  const now = new Date();
  const n = target.index + 1;
  const png = await renderLineFigure({
    series: [{ label: CUT_NAME[grid][axis], color: CUT_PRINT_COLOR[axis], x: values, y: cut }],
    xDomain: domain,
    yDomain: CUT_Y_DOMAIN,
    xLabel: CHIP_LABELS[grid][axis],
    yLabel: "Magnitude (dB)",
    hLines: CUT_LINES,
  });
  await saveFigure(
    png,
    fileName(source, zoomed ? [`target${n}`, `${axis}-cut`, "zoom"] : [`target${n}`, `${axis}-cut`], now),
    metadata(
      source,
      `Target ${n} ${axis} cut`,
      `${axis} cut of target ${n} in dB, x from ${domain[0].toFixed(3)} to ${domain[1].toFixed(3)} m.`,
      { component: `${axis}-cut`, target: n, x_domain: domain },
      now,
    ),
  );
}

/** What a canvas card shows: the full magnitude view, or the chip of the first target with one. Does nothing without a result. */
export async function saveNodeImage(args: {
  flowId: string;
  graph: ProcessingGraph;
  catalog: ProcessingCatalog | null;
  run: ProcessingRun;
  velocity: number;
}): Promise<void> {
  const { flowId, graph, catalog, run, velocity } = args;
  const ref = instanceRef(graph, flowId);
  const instance = ref ? instanceOf(ref) : null;
  const good = run.lastGood[flowId];
  if (!instance || !good) return;
  const source: FigureSource = {
    nodeId: flowId,
    block: instance.block,
    blockTitle: catalog?.blocks.get(instance.block)?.title ?? instance.block,
    requestKey: run.lastGoodKey[flowId],
  };
  if (good.view) {
    await saveViewImage({
      source,
      view: good.view,
      image: fullMagnitude(good.view),
      component: "magnitude",
      colorbar: magnitudeColorbar(good.view.dynamic_range_db),
      velocity,
    });
    return;
  }
  const target = good.analysis?.targets.find((t) => t.chip_png);
  if (good.analysis && target) await saveChipImage({ source, analysis: good.analysis, target });
}
