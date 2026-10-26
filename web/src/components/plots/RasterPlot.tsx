"use client";

import { useEffect, useMemo, useRef, useState, type PointerEvent } from "react";
import * as d3 from "d3";

interface RasterPlotProps {
  /** PNG data URL stretched over the plot area. */
  src: string;
  /** Displayed range of the horizontal axis. */
  xDomain: [number, number];
  /** Displayed range of the vertical axis; it grows downward (azimuth time, handout Fig. 51). */
  yDomain: [number, number];
  xLabel: string;
  yLabel: string;
  height?: number;
  /** Called with the dragged rectangle, in displayed units (each pair sorted). */
  onSelect?: (x: [number, number], y: [number, number]) => void;
  /** Colour scale drawn beside the raster. */
  colorbar?: ColorbarSpec;
}

export interface ColorbarSpec {
  /** Values at the bottom and the top of the bar. */
  domain: [number, number];
  /** Colour at t in [0, 1] (0 = bottom): the same map the API used for the PNG. */
  interpolate: (t: number) => string;
  label: string;
  ticks?: number[];
  tickFormat?: (value: number) => string;
}

const MARGIN = { top: 12, right: 16, bottom: 44, left: 62 };
const MARGIN_RIGHT_BAR = 76;
const BAR_WIDTH = 12;
const BAR_GAP = 16;
const GRID = "rgba(255,255,255,0.12)";
const AXIS = "rgba(255,255,255,0.28)";
const MUTED = "#8b97ab";
const formatExp = d3.format(".2~e");
const formatFull = d3.format(".7~g");

function formatTick(value: number): string {
  const magnitude = Math.abs(value);
  return magnitude !== 0 && (magnitude < 1e-3 || magnitude >= 1e7) ? formatExp(value) : formatFull(value);
}

function styleAxis(g: d3.Selection<SVGGElement, unknown, null, undefined>) {
  g.selectAll("line").attr("stroke", GRID);
  g.selectAll("text").attr("fill", MUTED).attr("font-size", 11);
  g.select(".domain").attr("stroke", AXIS);
}

interface Rectangle {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

/** Opaque Canvas raster with D3 axes; drag a rectangle to ask for a zoomed re-render. */
export function RasterPlot({
  src,
  xDomain,
  yDomain,
  xLabel,
  yLabel,
  height = 320,
  onSelect,
  colorbar,
}: RasterPlotProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const gxRef = useRef<SVGGElement>(null);
  const gyRef = useRef<SVGGElement>(null);
  const gbRef = useRef<SVGGElement>(null);
  const [width, setWidth] = useState(0);
  const [image, setImage] = useState<HTMLImageElement | null>(null);
  const [drag, setDrag] = useState<Rectangle | null>(null);

  const marginRight = colorbar ? MARGIN_RIGHT_BAR : MARGIN.right;
  const innerW = Math.max(0, width - MARGIN.left - marginRight);
  const innerH = height - MARGIN.top - MARGIN.bottom;

  const xs = useMemo(() => d3.scaleLinear().domain(xDomain).range([0, innerW]), [xDomain, innerW]);
  const ys = useMemo(() => d3.scaleLinear().domain(yDomain).range([0, innerH]), [yDomain, innerH]);

  useEffect(() => {
    const node = containerRef.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    let cancelled = false;
    const loaded = new Image();
    loaded.onload = () => {
      if (!cancelled) setImage(loaded);
    };
    loaded.src = src;
    return () => {
      cancelled = true;
    };
  }, [src]);

  useEffect(() => {
    if (!gxRef.current || !gyRef.current || innerW <= 0) return;
    const gx = d3.select(gxRef.current);
    gx.call(
      d3
        .axisBottom(xs)
        .ticks(Math.max(2, Math.floor(innerW / 90)))
        .tickSize(5)
        .tickFormat((value) => formatTick(Number(value)))
        .tickPadding(8),
    );
    styleAxis(gx);
    const gy = d3.select(gyRef.current);
    gy.call(
      d3
        .axisLeft(ys)
        .ticks(Math.max(2, Math.floor(innerH / 36)))
        .tickSize(5)
        .tickFormat((value) => formatTick(Number(value)))
        .tickPadding(8),
    );
    styleAxis(gy);
  }, [xs, ys, innerW, innerH]);

  useEffect(() => {
    if (!gbRef.current || !colorbar) return;
    const scale = d3.scaleLinear().domain(colorbar.domain).range([innerH, 0]);
    const axis = d3.axisRight(scale).tickSize(4).tickPadding(4);
    if (colorbar.ticks) axis.tickValues(colorbar.ticks);
    else axis.ticks(Math.max(2, Math.floor(innerH / 36)));
    const tickFormat = colorbar.tickFormat;
    axis.tickFormat((value) => (tickFormat ? tickFormat(Number(value)) : formatTick(Number(value))));
    const gb = d3.select(gbRef.current);
    gb.call(axis);
    styleAxis(gb);
  }, [colorbar, innerH]);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || innerW <= 0) return;
    const dpr = window.devicePixelRatio || 1;
    canvas.width = width * dpr;
    canvas.height = height * dpr;
    canvas.style.width = `${width}px`;
    canvas.style.height = `${height}px`;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, width, height);
    if (image) {
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(image, MARGIN.left, MARGIN.top, innerW, innerH);
    }
    if (colorbar) {
      const barX = MARGIN.left + innerW + BAR_GAP;
      const rows = Math.max(1, Math.round(innerH));
      for (let i = 0; i < rows; i++) {
        ctx.fillStyle = colorbar.interpolate(1 - (i + 0.5) / rows);
        ctx.fillRect(barX, MARGIN.top + (i * innerH) / rows, BAR_WIDTH, innerH / rows + 0.5);
      }
      ctx.strokeStyle = AXIS;
      ctx.lineWidth = 1;
      ctx.strokeRect(barX + 0.5, MARGIN.top + 0.5, BAR_WIDTH - 1, innerH - 1);
    }
  }, [image, colorbar, width, height, innerW, innerH]);

  const local = (event: PointerEvent<SVGRectElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    return {
      x: Math.min(innerW, Math.max(0, event.clientX - rect.left)),
      y: Math.min(innerH, Math.max(0, event.clientY - rect.top)),
    };
  };

  const finish = (event: PointerEvent<SVGRectElement>) => {
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    const rectangle = drag;
    setDrag(null);
    if (!rectangle || !onSelect) return;
    if (Math.abs(rectangle.x1 - rectangle.x0) <= 4 || Math.abs(rectangle.y1 - rectangle.y0) <= 4) return;
    const xa = xs.invert(rectangle.x0);
    const xb = xs.invert(rectangle.x1);
    const ya = ys.invert(rectangle.y0);
    const yb = ys.invert(rectangle.y1);
    onSelect([Math.min(xa, xb), Math.max(xa, xb)], [Math.min(ya, yb), Math.max(ya, yb)]);
  };

  return (
    <div ref={containerRef} className="w-full">
      <div className="relative" style={{ height }}>
        <canvas ref={canvasRef} className="absolute inset-0" />
        <svg width={width} height={height} className="absolute inset-0 select-none">
          <g transform={`translate(${MARGIN.left},${MARGIN.top + innerH})`} ref={gxRef} />
          <g transform={`translate(${MARGIN.left},${MARGIN.top})`} ref={gyRef} />
          {colorbar && (
            <>
              <g transform={`translate(${MARGIN.left + innerW + BAR_GAP + BAR_WIDTH},${MARGIN.top})`} ref={gbRef} />
              <text
                transform={`translate(${width - 8},${MARGIN.top + innerH / 2}) rotate(90)`}
                textAnchor="middle"
                fill={MUTED}
                fontSize={11}
              >
                {colorbar.label}
              </text>
            </>
          )}
          <text x={MARGIN.left + innerW / 2} y={height - 6} textAnchor="middle" fill={MUTED} fontSize={11}>
            {xLabel}
          </text>
          <text
            transform={`translate(14,${MARGIN.top + innerH / 2}) rotate(-90)`}
            textAnchor="middle"
            fill={MUTED}
            fontSize={11}
          >
            {yLabel}
          </text>
          <g transform={`translate(${MARGIN.left},${MARGIN.top})`}>
            <rect
              width={innerW}
              height={innerH}
              fill="transparent"
              className={onSelect ? "cursor-crosshair" : undefined}
              onPointerDown={(event) => {
                if (!onSelect) return;
                event.currentTarget.setPointerCapture(event.pointerId);
                const point = local(event);
                setDrag({ x0: point.x, y0: point.y, x1: point.x, y1: point.y });
              }}
              onPointerMove={(event) => {
                if (!drag) return;
                const point = local(event);
                setDrag({ ...drag, x1: point.x, y1: point.y });
              }}
              onPointerUp={finish}
              onPointerCancel={finish}
            />
            {drag && (
              <rect
                x={Math.min(drag.x0, drag.x1)}
                y={Math.min(drag.y0, drag.y1)}
                width={Math.abs(drag.x1 - drag.x0)}
                height={Math.abs(drag.y1 - drag.y0)}
                fill="rgba(255,255,255,0.08)"
                stroke="#fff"
                strokeDasharray="4 3"
                pointerEvents="none"
              />
            )}
          </g>
        </svg>
      </div>
      {onSelect && <p className="mt-1 text-[11px] text-[var(--color-muted)]">Drag to zoom</p>}
    </div>
  );
}
