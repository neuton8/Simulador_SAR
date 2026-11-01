"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import * as d3 from "d3";

interface WeightBarsProps {
  /** Amplitude a_m of each element. */
  weights: number[];
  color: string;
  height?: number;
}

const MARGIN = { top: 12, right: 16, bottom: 44, left: 58 };
const GRID = "rgba(255,255,255,0.07)";
const AXIS = "rgba(255,255,255,0.28)";
const MUTED = "#8b97ab";
const format = d3.format(".4~g");
const MAX_TICKS = 8;

function styleAxis(g: d3.Selection<SVGGElement, unknown, null, undefined>) {
  g.selectAll("line").attr("stroke", GRID);
  g.selectAll("text").attr("fill", MUTED).attr("font-size", 11);
  g.select(".domain").attr("stroke", AXIS);
}

/** Opaque Canvas bar chart of the element weights with D3 axes and a hover readout; read-only. */
export function WeightBars({ weights, color, height = 140 }: WeightBarsProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const gxRef = useRef<SVGGElement>(null);
  const gyRef = useRef<SVGGElement>(null);
  const [width, setWidth] = useState(0);
  const [hover, setHover] = useState<number | null>(null);

  const count = weights.length;
  const innerW = Math.max(0, width - MARGIN.left - MARGIN.right);
  const innerH = height - MARGIN.top - MARGIN.bottom;

  const xs = useMemo(
    () =>
      d3
        .scaleBand<number>()
        .domain(d3.range(count))
        .range([0, innerW])
        .padding(count <= 128 ? 0.15 : 0),
    [count, innerW],
  );
  const ys = useMemo(() => d3.scaleLinear().domain([0, 1.05]).range([innerH, 0]), [innerH]);

  useEffect(() => {
    const node = containerRef.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!gxRef.current || !gyRef.current || innerW <= 0) return;
    const step = Math.max(1, Math.ceil(count / MAX_TICKS));
    const gx = d3.select(gxRef.current);
    gx.call(
      d3
        .axisBottom(xs)
        .tickValues(xs.domain().filter((m) => m % step === 0))
        .tickSize(-innerH)
        .tickPadding(8),
    );
    styleAxis(gx);
    const gy = d3.select(gyRef.current);
    gy.call(
      d3
        .axisLeft(ys)
        .ticks(Math.max(2, Math.floor(innerH / 36)))
        .tickSize(-innerW)
        .tickFormat((value) => format(Number(value)))
        .tickPadding(8),
    );
    styleAxis(gy);
  }, [xs, ys, count, innerW, innerH]);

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
    ctx.translate(MARGIN.left, MARGIN.top);
    ctx.fillStyle = color;
    const bandwidth = xs.bandwidth();
    weights.forEach((weight, m) => {
      const top = ys(Math.max(0, weight));
      ctx.fillRect(xs(m) ?? 0, top, Math.max(bandwidth, 1), innerH - top);
    });
  }, [weights, color, xs, ys, width, height, innerW, innerH]);

  const handleMove = (event: React.MouseEvent<SVGSVGElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const px = event.clientX - rect.left - MARGIN.left;
    if (px < 0 || px > innerW || count === 0) {
      setHover(null);
      return;
    }
    setHover(Math.min(count - 1, Math.floor((px / innerW) * count)));
  };

  return (
    <div ref={containerRef} className="w-full">
      <div className="mb-1 flex min-h-5 items-center gap-x-4 text-xs text-[var(--color-muted)]">
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block h-2 w-4" style={{ background: color }} />
          weights a_m
        </span>
      </div>
      <div className="relative" style={{ height }}>
        <canvas ref={canvasRef} className="absolute inset-0" />
        <svg
          width={width}
          height={height}
          className="absolute inset-0 cursor-crosshair"
          onMouseMove={handleMove}
          onMouseLeave={() => setHover(null)}
        >
          <g transform={`translate(${MARGIN.left},${MARGIN.top + innerH})`} ref={gxRef} />
          <g transform={`translate(${MARGIN.left},${MARGIN.top})`} ref={gyRef} />
          {hover !== null && weights[hover] !== undefined && (
            <text
              x={MARGIN.left + innerW - 6}
              y={MARGIN.top + 14}
              fill="#e5e7eb"
              fontSize={11}
              textAnchor="end"
              pointerEvents="none"
            >
              m = {hover} · a = {weights[hover].toFixed(3)}
            </text>
          )}
          <text x={MARGIN.left + innerW / 2} y={height - 6} fill={MUTED} fontSize={11} textAnchor="middle">
            Element m
          </text>
          <text
            transform={`translate(14,${MARGIN.top + innerH / 2}) rotate(-90)`}
            fill={MUTED}
            fontSize={11}
            textAnchor="middle"
          >
            a_m
          </text>
        </svg>
      </div>
    </div>
  );
}
