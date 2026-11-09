import * as d3 from "d3";
import { downloadBlob } from "@/lib/download";
import { withTextChunks } from "@/lib/pngText";
import type { Series } from "./LinePlot";
import type { ColorbarSpec } from "./RasterPlot";
import { formatLineTick, formatRasterTick } from "./ticks";

/** Logical figure size; the PNG is FIGURE_SCALE times larger: 1920 × 1200 px. */
export const FIGURE_WIDTH = 640;
export const FIGURE_HEIGHT = 400;
export const FIGURE_SCALE = 3;

export interface RasterFigureSpec {
  src: string; // PNG data URL
  xDomain: [number, number];
  yDomain: [number, number]; // grows downward, as RasterPlot
  xLabel: string;
  yLabel: string;
  colorbar?: ColorbarSpec;
}
export interface LineFigureSpec {
  series: Series[]; // values already in displayed units
  xDomain: [number, number];
  yDomain: [number, number];
  xLabel: string;
  yLabel: string;
  hLines?: { y: number; label: string }[];
}

const BACKGROUND = "#ffffff";
const INK = "#000000";
const GRID = "#d4d4d8";
const HLINE = "#e11d48";
const TICK_FONT = "12px sans-serif";
const LABEL_FONT = "13px sans-serif";
const NOTE_FONT = "11px sans-serif";
const TICK = 5;
const MARGIN = { top: 16, right: 20, bottom: 52, left: 84 };
const MARGIN_RIGHT_BAR = 108;
const BAR_GAP = 16;
const BAR_WIDTH = 14;

interface Frame {
  left: number;
  top: number;
  width: number;
  height: number;
}

function newCanvas(): { canvas: HTMLCanvasElement; ctx: CanvasRenderingContext2D } {
  const canvas = document.createElement("canvas");
  canvas.width = FIGURE_WIDTH * FIGURE_SCALE;
  canvas.height = FIGURE_HEIGHT * FIGURE_SCALE;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("The browser could not create a 2D canvas.");
  ctx.scale(FIGURE_SCALE, FIGURE_SCALE);
  ctx.fillStyle = BACKGROUND;
  ctx.fillRect(0, 0, FIGURE_WIDTH, FIGURE_HEIGHT);
  return { canvas, ctx };
}

function frameOf(marginRight: number): Frame {
  return {
    left: MARGIN.left,
    top: MARGIN.top,
    width: FIGURE_WIDTH - MARGIN.left - marginRight,
    height: FIGURE_HEIGHT - MARGIN.top - MARGIN.bottom,
  };
}

/** Framed axes with outward ticks, tick labels and axis labels (drawn last). */
function drawAxes(
  ctx: CanvasRenderingContext2D,
  frame: Frame,
  xs: d3.ScaleLinear<number, number>,
  ys: d3.ScaleLinear<number, number>,
  formatTick: (value: number) => string,
  xLabel: string,
  yLabel: string,
): void {
  const { left, top, width, height } = frame;
  ctx.save();
  ctx.translate(left, top);
  ctx.strokeStyle = INK;
  ctx.fillStyle = INK;
  ctx.lineWidth = 1;
  ctx.setLineDash([]);
  ctx.strokeRect(0, 0, width, height);
  ctx.font = TICK_FONT;
  ctx.textAlign = "center";
  ctx.textBaseline = "top";
  for (const value of xs.ticks(Math.max(2, Math.floor(width / 90)))) {
    const px = xs(value);
    ctx.beginPath();
    ctx.moveTo(px, height);
    ctx.lineTo(px, height + TICK);
    ctx.stroke();
    ctx.fillText(formatTick(value), px, height + TICK + 3);
  }
  ctx.textAlign = "right";
  ctx.textBaseline = "middle";
  for (const value of ys.ticks(Math.max(2, Math.floor(height / 40)))) {
    const py = ys(value);
    ctx.beginPath();
    ctx.moveTo(0, py);
    ctx.lineTo(-TICK, py);
    ctx.stroke();
    ctx.fillText(formatTick(value), -TICK - 3, py);
  }
  ctx.font = LABEL_FONT;
  ctx.textAlign = "center";
  ctx.textBaseline = "alphabetic";
  ctx.fillText(xLabel, width / 2, height + 44);
  ctx.save();
  ctx.translate(16 - left, height / 2);
  ctx.rotate(-Math.PI / 2);
  ctx.textBaseline = "middle";
  ctx.fillText(yLabel, 0, 0);
  ctx.restore();
  ctx.restore();
}

function drawColorbar(ctx: CanvasRenderingContext2D, frame: Frame, colorbar: ColorbarSpec): void {
  const { left, top, width, height } = frame;
  const x0 = left + width + BAR_GAP;
  const rows = Math.max(1, Math.round(height * FIGURE_SCALE));
  for (let i = 0; i < rows; i++) {
    ctx.fillStyle = colorbar.interpolate(1 - (i + 0.5) / rows);
    ctx.fillRect(x0, top + (i * height) / rows, BAR_WIDTH, height / rows + 1 / FIGURE_SCALE);
  }
  ctx.strokeStyle = INK;
  ctx.fillStyle = INK;
  ctx.lineWidth = 1;
  ctx.setLineDash([]);
  ctx.strokeRect(x0, top, BAR_WIDTH, height);
  const scale = d3.scaleLinear(colorbar.domain, [top + height, top]);
  const ticks = colorbar.ticks ?? scale.ticks(Math.max(2, Math.floor(height / 40)));
  const format = colorbar.tickFormat ?? formatRasterTick;
  ctx.font = TICK_FONT;
  ctx.textAlign = "left";
  ctx.textBaseline = "middle";
  for (const value of ticks) {
    const py = scale(value);
    ctx.beginPath();
    ctx.moveTo(x0 + BAR_WIDTH, py);
    ctx.lineTo(x0 + BAR_WIDTH + 4, py);
    ctx.stroke();
    ctx.fillText(format(value), x0 + BAR_WIDTH + 7, py);
  }
  ctx.font = LABEL_FONT;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.save();
  ctx.translate(FIGURE_WIDTH - 8, top + height / 2);
  ctx.rotate(Math.PI / 2);
  ctx.fillText(colorbar.label, 0, 0);
  ctx.restore();
}

function encode(canvas: HTMLCanvasElement): Promise<Blob> {
  return new Promise((resolve, reject) => {
    canvas.toBlob((blob) => {
      if (blob) resolve(blob);
      else reject(new Error("The browser could not encode the PNG."));
    }, "image/png");
  });
}

/** Light print figure of a raster: image (nearest neighbour), framed axes, outward ticks, labels, optional colorbar. */
export async function renderRasterFigure(spec: RasterFigureSpec): Promise<Blob> {
  const { canvas, ctx } = newCanvas();
  const frame = frameOf(spec.colorbar ? MARGIN_RIGHT_BAR : MARGIN.right);
  const xs = d3.scaleLinear(spec.xDomain, [0, frame.width]);
  const ys = d3.scaleLinear(spec.yDomain, [0, frame.height]);
  const image = new Image();
  image.src = spec.src;
  await image.decode();
  ctx.imageSmoothingEnabled = false;
  ctx.drawImage(image, frame.left, frame.top, frame.width, frame.height);
  if (spec.colorbar) drawColorbar(ctx, frame, spec.colorbar);
  drawAxes(ctx, frame, xs, ys, formatRasterTick, spec.xLabel, spec.yLabel);
  return encode(canvas);
}

/** Light print figure of line series: grid, clipped series, dashed horizontal lines with labels, framed axes. */
export async function renderLineFigure(spec: LineFigureSpec): Promise<Blob> {
  const { canvas, ctx } = newCanvas();
  const frame = frameOf(MARGIN.right);
  const xs = d3.scaleLinear(spec.xDomain, [0, frame.width]);
  const ys = d3.scaleLinear(spec.yDomain, [frame.height, 0]);
  ctx.save();
  ctx.translate(frame.left, frame.top);
  ctx.strokeStyle = GRID;
  ctx.lineWidth = 0.75;
  ctx.setLineDash([]);
  for (const value of xs.ticks(Math.max(2, Math.floor(frame.width / 90)))) {
    ctx.beginPath();
    ctx.moveTo(xs(value), 0);
    ctx.lineTo(xs(value), frame.height);
    ctx.stroke();
  }
  for (const value of ys.ticks(Math.max(2, Math.floor(frame.height / 40)))) {
    ctx.beginPath();
    ctx.moveTo(0, ys(value));
    ctx.lineTo(frame.width, ys(value));
    ctx.stroke();
  }
  ctx.save();
  ctx.beginPath();
  ctx.rect(0, 0, frame.width, frame.height);
  ctx.clip();
  ctx.lineWidth = 1.5;
  ctx.lineJoin = "round";
  for (const s of spec.series) {
    ctx.strokeStyle = s.color;
    ctx.setLineDash(s.dashed ? [6, 4] : []);
    ctx.beginPath();
    let pen = false;
    for (let i = 0; i < s.x.length; i++) {
      const v = s.y[i];
      if (v === null || v === undefined || !Number.isFinite(v)) {
        pen = false;
        continue;
      }
      if (pen) ctx.lineTo(xs(s.x[i]), ys(v));
      else ctx.moveTo(xs(s.x[i]), ys(v));
      pen = true;
    }
    ctx.stroke();
  }
  ctx.setLineDash([]);
  ctx.restore();
  for (const line of spec.hLines ?? []) {
    const py = ys(line.y);
    ctx.strokeStyle = HLINE;
    ctx.fillStyle = HLINE;
    ctx.lineWidth = 1;
    ctx.setLineDash([6, 4]);
    ctx.beginPath();
    ctx.moveTo(0, py);
    ctx.lineTo(frame.width, py);
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = NOTE_FONT;
    ctx.textAlign = "right";
    ctx.textBaseline = "bottom";
    ctx.fillText(line.label, frame.width - 4, py - 3);
  }
  ctx.restore();
  drawAxes(ctx, frame, xs, ys, formatLineTick, spec.xLabel, spec.yLabel);
  return encode(canvas);
}

/** Adds `metadata` as iTXt chunks (withTextChunks) and downloads the PNG as `filename`. */
export async function saveFigure(png: Blob, filename: string, metadata: Record<string, string>): Promise<void> {
  const bytes = withTextChunks(new Uint8Array(await png.arrayBuffer()), metadata);
  downloadBlob(new Blob([bytes], { type: "image/png" }), filename);
}
