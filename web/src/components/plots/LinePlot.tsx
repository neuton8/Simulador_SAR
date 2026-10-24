"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import * as d3 from "d3";

export interface Series {
  label: string;
  color: string;
  x: number[];
  y: (number | null)[];
  dashed?: boolean;
}

interface LinePlotProps {
  series: Series[];
  xLabel: string;
  yLabel: string;
  /** Multiplier from data x to displayed x (e.g. 1e6 for seconds -> µs). */
  xScale?: number;
  /** Multiplier from data y to displayed y. */
  yScale?: number;
  /** Displayed y range; defaults to the data extent. */
  yDomain?: [number, number];
  vLines?: { x: number; label: string }[];
  hLines?: { y: number; label: string }[];
  height?: number;
}

const MARGIN = { top: 12, right: 16, bottom: 44, left: 58 };
const GRID = "rgba(255,255,255,0.07)";
const AXIS = "rgba(255,255,255,0.28)";
const MUTED = "#8b97ab";
const format = d3.format(".4~g");
const formatExp = d3.format(".2~e");

/** Compact tick labels: scientific notation for very small or very large magnitudes. */
function formatTick(value: number): string {
  const magnitude = Math.abs(value);
  return magnitude !== 0 && (magnitude < 1e-3 || magnitude >= 1e5) ? formatExp(value) : format(value);
}

interface Hover {
  px: number;
  xValue: number;
  items: { label: string; color: string; y: number | null }[];
}

function styleAxis(g: d3.Selection<SVGGElement, unknown, null, undefined>) {
  g.selectAll("line").attr("stroke", GRID);
  g.selectAll("text").attr("fill", MUTED).attr("font-size", 11);
  g.select(".domain").attr("stroke", AXIS);
}

/** Opaque Canvas line plot with D3 axes, x-only zoom (Ctrl+wheel, drag to pan) and a hover readout. */
export function LinePlot({
  series,
  xLabel,
  yLabel,
  xScale = 1,
  yScale = 1,
  yDomain,
  vLines = [],
  hLines = [],
  height = 220,
}: LinePlotProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const gxRef = useRef<SVGGElement>(null);
  const gyRef = useRef<SVGGElement>(null);
  const [width, setWidth] = useState(0);
  const [transform, setTransform] = useState<d3.ZoomTransform>(d3.zoomIdentity);
  const [hover, setHover] = useState<Hover | null>(null);

  const innerW = Math.max(0, width - MARGIN.left - MARGIN.right);
  const innerH = height - MARGIN.top - MARGIN.bottom;

  const [xMin, xMax] = useMemo(() => {
    let lo = Infinity;
    let hi = -Infinity;
    for (const s of series) {
      if (s.x.length === 0) continue;
      lo = Math.min(lo, s.x[0] * xScale);
      hi = Math.max(hi, s.x[s.x.length - 1] * xScale);
    }
    return Number.isFinite(lo) && lo < hi ? [lo, hi] : [0, 1];
  }, [series, xScale]);

  const [yMin, yMax] = useMemo(() => {
    if (yDomain) return yDomain;
    let lo = Infinity;
    let hi = -Infinity;
    for (const s of series) {
      for (const v of s.y) {
        if (v === null || !Number.isFinite(v)) continue;
        lo = Math.min(lo, v * yScale);
        hi = Math.max(hi, v * yScale);
      }
    }
    if (!Number.isFinite(lo)) return [0, 1];
    if (lo === hi) return [lo - 1, hi + 1];
    const pad = (hi - lo) * 0.06;
    return [lo - pad, hi + pad];
  }, [series, yScale, yDomain]);

  const baseX = useMemo(
    () => d3.scaleLinear().domain([xMin, xMax]).range([0, innerW]),
    [xMin, xMax, innerW],
  );
  const xs = useMemo(() => transform.rescaleX(baseX), [transform, baseX]);
  const ys = useMemo(
    () => d3.scaleLinear().domain([yMin, yMax]).range([innerH, 0]),
    [yMin, yMax, innerH],
  );

  useEffect(() => {
    const node = containerRef.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  // Zoom on x only. Plain wheel scrolls the page; Ctrl/Cmd+wheel zooms.
  useEffect(() => {
    const svgNode = svgRef.current;
    if (!svgNode || innerW <= 0) return;
    const svg = d3.select(svgNode);
    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([1, 200])
      .extent([
        [0, 0],
        [innerW, innerH],
      ])
      .translateExtent([
        [0, 0],
        [innerW, innerH],
      ])
      .filter((event: Event) => {
        const e = event as MouseEvent & WheelEvent;
        return (e.type !== "wheel" || e.ctrlKey || e.metaKey) && !e.button;
      })
      .on("zoom", (event: d3.D3ZoomEvent<SVGSVGElement, unknown>) => setTransform(event.transform));
    svg.call(zoom).on("dblclick.zoom", null);
    svg.on("dblclick", () => svg.call(zoom.transform, d3.zoomIdentity));
    svg.call(zoom.transform, d3.zoomIdentity);
    return () => {
      svg.on(".zoom", null).on("dblclick", null);
    };
  }, [innerW, innerH, xMin, xMax]);

  useEffect(() => {
    if (!gxRef.current || !gyRef.current || innerW <= 0) return;
    const gx = d3.select(gxRef.current);
    gx.call(
      d3
        .axisBottom(xs)
        .ticks(Math.max(2, Math.floor(innerW / 90)))
        .tickSize(-innerH)
        .tickFormat((value) => formatTick(Number(value)))
        .tickPadding(8),
    );
    styleAxis(gx);
    const gy = d3.select(gyRef.current);
    gy.call(
      d3
        .axisLeft(ys)
        .ticks(Math.max(2, Math.floor(innerH / 36)))
        .tickSize(-innerW)
        .tickFormat((value) => formatTick(Number(value)))
        .tickPadding(8),
    );
    styleAxis(gy);
  }, [xs, ys, innerW, innerH]);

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
    ctx.save();
    ctx.beginPath();
    ctx.rect(MARGIN.left, MARGIN.top, innerW, innerH);
    ctx.clip();
    ctx.translate(MARGIN.left, MARGIN.top);
    ctx.lineWidth = 1.5;
    ctx.lineJoin = "round";
    for (const s of series) {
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
        const px = xs(s.x[i] * xScale);
        const py = ys(v * yScale);
        if (pen) ctx.lineTo(px, py);
        else ctx.moveTo(px, py);
        pen = true;
      }
      ctx.stroke();
    }
    ctx.restore();
  }, [series, xs, ys, xScale, yScale, width, height, innerW, innerH]);

  const handleMove = (event: React.MouseEvent<SVGSVGElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const px = event.clientX - rect.left - MARGIN.left;
    if (px < 0 || px > innerW) {
      setHover(null);
      return;
    }
    const xValue = xs.invert(px);
    const items = series.map((s) => {
      if (s.x.length === 0) return { label: s.label, color: s.color, y: null };
      const target = xValue / xScale;
      const i = d3.bisector((v: number) => v).center(s.x, target);
      const y = s.y[i];
      return { label: s.label, color: s.color, y: y === null || y === undefined ? null : y * yScale };
    });
    setHover({ px, xValue, items });
  };

  return (
    <div ref={containerRef} className="w-full">
      <div className="mb-1 flex min-h-5 flex-wrap items-center gap-x-4 gap-y-1 text-xs text-[var(--color-muted)]">
        {series.map((s) => (
          <span key={s.label} className="inline-flex items-center gap-1.5">
            <span
              className="inline-block h-0.5 w-4"
              style={{
                background: s.dashed
                  ? `repeating-linear-gradient(90deg, ${s.color} 0 4px, transparent 4px 7px)`
                  : s.color,
              }}
            />
            {s.label}
          </span>
        ))}
        {hover && (
          <span className="ml-auto tabular-nums">
            {format(hover.xValue)}
            {hover.items.map((item) => (
              <span key={item.label} className="ml-3" style={{ color: item.color }}>
                {item.y === null ? "–" : format(item.y)}
              </span>
            ))}
          </span>
        )}
      </div>
      <div className="relative" style={{ height }} title="Ctrl+scroll to zoom, drag to pan, double-click to reset">
        <canvas ref={canvasRef} className="absolute inset-0" />
        <svg
          ref={svgRef}
          width={width}
          height={height}
          className="absolute inset-0 cursor-crosshair"
          onMouseMove={handleMove}
          onMouseLeave={() => setHover(null)}
        >
          <g transform={`translate(${MARGIN.left},${MARGIN.top + innerH})`} ref={gxRef} />
          <g transform={`translate(${MARGIN.left},${MARGIN.top})`} ref={gyRef} />
          <g transform={`translate(${MARGIN.left},${MARGIN.top})`} pointerEvents="none">
            {vLines.map((line) => {
              const px = xs(line.x * xScale);
              if (px < 0 || px > innerW) return null;
              return (
                <g key={line.label}>
                  <line x1={px} x2={px} y1={0} y2={innerH} stroke="#f59e0b" strokeDasharray="4 3" opacity={0.8} />
                  <text x={px + 4} y={10} fill="#f59e0b" fontSize={10}>
                    {line.label}
                  </text>
                </g>
              );
            })}
            {hLines.map((line) => {
              const py = ys(line.y * yScale);
              if (py < 0 || py > innerH) return null;
              return (
                <g key={line.label}>
                  <line x1={0} x2={innerW} y1={py} y2={py} stroke="#f43f5e" strokeDasharray="4 3" opacity={0.8} />
                  <text x={innerW - 4} y={py - 4} fill="#f43f5e" fontSize={10} textAnchor="end">
                    {line.label}
                  </text>
                </g>
              );
            })}
            {hover && <line x1={hover.px} x2={hover.px} y1={0} y2={innerH} stroke="rgba(255,255,255,0.35)" />}
          </g>
          <text x={MARGIN.left + innerW / 2} y={height - 6} fill={MUTED} fontSize={11} textAnchor="middle">
            {xLabel}
          </text>
          <text
            transform={`translate(14,${MARGIN.top + innerH / 2}) rotate(-90)`}
            fill={MUTED}
            fontSize={11}
            textAnchor="middle"
          >
            {yLabel}
          </text>
        </svg>
      </div>
    </div>
  );
}
