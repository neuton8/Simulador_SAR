"use client";

import * as d3 from "d3";
import { useEffect, useMemo, useRef, useState, type KeyboardEvent, type PointerEvent } from "react";
import type { SceneGeometryOut } from "@/lib/api/client";
import { useScenarioLocked } from "@/lib/jobStore";
import { DEFAULT_RCS_DBSM, MAX_TARGETS, type TargetUi } from "@/lib/scenario/targets";

const MARGIN = { top: 12, right: 16, bottom: 44, left: 62 };
const GRID = "rgba(255,255,255,0.07)";
const AXIS = "rgba(255,255,255,0.28)";
const MUTED = "#8b97ab";
const AMBER = "#fbbf24";
const ROSE = "#f472b6";
const SLATE = "#94a3b8";
const SKY = "#38bdf8";
const GREEN = "#34d399";
const RADIUS = 7;
const formatKm = d3.format(".4~g");

interface Draft {
  index: number;
  alongTrackM: number;
  crossTrackM: number;
}

interface FlightDraft {
  start: number;
  stop: number;
  /** The line being dragged. */
  end: "start" | "stop";
}

interface TargetMapProps {
  targets: TargetUi[];
  geometry: SceneGeometryOut;
  selected: number | null;
  onSelect: (index: number | null) => void;
  onChange: (next: TargetUi[]) => void;
  /** Recorded interval of the platform (m); null hides the lines. */
  flight: { start: number; stop: number } | null;
  /** Manual flight: the Start/Stop lines can be dragged; only the drop commits. */
  flightEditable: boolean;
  onFlightChange: (start: number, stop: number) => void;
  /** Platform x interval that sees each target in the azimuth main lobe, by target index. */
  illumination?: ({ start: number; end: number } | undefined)[];
  /** A change of this number resets the zoom. */
  resetToken: number;
  height?: number;
}

function styleAxis(g: d3.Selection<SVGGElement, unknown, null, undefined>) {
  g.selectAll("line").attr("stroke", GRID);
  g.selectAll("text").attr("fill", MUTED).attr("font-size", 11);
  g.select(".domain").attr("stroke", AXIS);
}

/**
 * Top view of the scene at true scale (along-track horizontal, ground range vertical, far at the
 * top). The footprint's Near and Far edges bound the allowed band; targets move by dragging and
 * only the drop commits. Double-click inside the band adds a target, Delete removes the selected
 * one, scroll zooms and dragging the background pans. While a simulation runs, targets and flight
 * lines only select.
 */
export function TargetMap({
  targets,
  geometry,
  selected,
  onSelect,
  onChange,
  flight,
  flightEditable,
  onFlightChange,
  illumination,
  resetToken,
  height = 380,
}: TargetMapProps) {
  const locked = useScenarioLocked();
  const containerRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const svgRef = useRef<SVGSVGElement>(null);
  const gxRef = useRef<SVGGElement>(null);
  const gyRef = useRef<SVGGElement>(null);
  const zoomRef = useRef<d3.ZoomBehavior<SVGSVGElement, unknown> | null>(null);
  const draftRef = useRef<Draft | null>(null);
  const [width, setWidth] = useState(0);
  const [transform, setTransform] = useState<d3.ZoomTransform>(d3.zoomIdentity);
  const [draft, setDraftState] = useState<Draft | null>(null);
  const [hovered, setHovered] = useState<number | null>(null);
  const [flightDraft, setFlightDraft] = useState<FlightDraft | null>(null);

  const setDraft = (next: Draft | null) => {
    draftRef.current = next;
    setDraftState(next);
  };

  const shownFlight = flightDraft ?? flight;

  const near = geometry.near_ground_range;
  const far = geometry.far_ground_range;
  const centre = geometry.ground_range;
  // Whole-metre offsets that stay inside the band after rounding.
  const offsetMin = Math.ceil(near - centre);
  const offsetMax = Math.floor(far - centre);

  const innerW = Math.max(0, width - MARGIN.left - MARGIN.right);
  const innerH = height - MARGIN.top - MARGIN.bottom;

  const [baseX, baseY] = useMemo(() => {
    const swath = far - near;
    const low = near - 0.2 * swath;
    const high = far + 0.2 * swath;
    const pixelsPerMetre = innerH / (high - low);
    const half = innerW > 0 ? innerW / (2 * pixelsPerMetre) : 1;
    return [
      d3.scaleLinear().domain([-half, half]).range([0, innerW]),
      d3.scaleLinear().domain([low, high]).range([innerH, 0]),
    ];
  }, [near, far, innerW, innerH]);
  const xs = useMemo(() => transform.rescaleX(baseX), [transform, baseX]);
  const ys = useMemo(() => transform.rescaleY(baseY), [transform, baseY]);

  useEffect(() => {
    const node = containerRef.current;
    if (!node) return;
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width));
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  // Wheel zooms and the background pans (uniform scale keeps the map at true scale).
  useEffect(() => {
    const svgNode = svgRef.current;
    if (!svgNode || innerW <= 0) return;
    const svg = d3.select(svgNode);
    const zoom = d3
      .zoom<SVGSVGElement, unknown>()
      .scaleExtent([1, 200])
      .filter(
        (event: Event) =>
          (event.type === "wheel" || !(event.target as Element).closest("[data-target],[data-flight]")) &&
          !(event as MouseEvent).button,
      )
      .on("zoom", (event: d3.D3ZoomEvent<SVGSVGElement, unknown>) => setTransform(event.transform));
    zoomRef.current = zoom;
    svg.call(zoom).on("dblclick.zoom", null);
    svg.call(zoom.transform, d3.zoomIdentity);
    return () => {
      svg.on(".zoom", null);
    };
  }, [innerW, innerH]);

  useEffect(() => {
    const svgNode = svgRef.current;
    const zoom = zoomRef.current;
    if (!svgNode || !zoom || resetToken === 0) return;
    d3.select(svgNode).call(zoom.transform, d3.zoomIdentity);
  }, [resetToken]);

  useEffect(() => {
    if (!gxRef.current || !gyRef.current || innerW <= 0) return;
    const gx = d3.select(gxRef.current);
    gx.call(
      d3
        .axisBottom(xs)
        .ticks(Math.max(2, Math.floor(innerW / 90)))
        .tickSize(-innerH)
        .tickFormat((value) => formatKm(Number(value) / 1e3))
        .tickPadding(8),
    );
    styleAxis(gx);
    const gy = d3.select(gyRef.current);
    gy.call(
      d3
        .axisLeft(ys)
        .ticks(Math.max(2, Math.floor(innerH / 36)))
        .tickSize(-innerW)
        .tickFormat((value) => formatKm(Number(value) / 1e3))
        .tickPadding(8),
    );
    styleAxis(gy);
  }, [xs, ys, innerW, innerH]);

  // Canvas layer: dimmed plot, the allowed band between Near and Far, and the footprint outline.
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
    ctx.fillStyle = "rgba(0,0,0,0.35)";
    ctx.fillRect(0, 0, innerW, innerH);
    const top = ys(far);
    ctx.fillStyle = "rgba(251,191,36,0.09)";
    ctx.fillRect(0, top, innerW, ys(near) - top);
    if (shownFlight) {
      ctx.fillStyle = "rgba(56,189,248,0.07)";
      ctx.fillRect(xs(shownFlight.start), 0, xs(shownFlight.stop) - xs(shownFlight.start), innerH);
    }
    ctx.strokeStyle = "rgba(251,191,36,0.7)";
    ctx.lineWidth = 1.2;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    geometry.footprint_x.forEach((x, i) => {
      const px = xs(x);
      const py = ys(geometry.footprint_y[i]);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.closePath();
    ctx.stroke();
    ctx.restore();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [xs, ys, geometry, near, far, width, height, innerW, innerH, shownFlight?.start, shownFlight?.stop]);

  /** Data coordinates (m) of a pointer position. */
  const toData = (event: { clientX: number; clientY: number }) => {
    const rect = svgRef.current!.getBoundingClientRect();
    return {
      x: xs.invert(event.clientX - rect.left - MARGIN.left),
      y: ys.invert(event.clientY - rect.top - MARGIN.top),
    };
  };

  const clampOffset = (value: number) => Math.min(offsetMax, Math.max(offsetMin, Math.round(value)));
  const clampAlong = (value: number) => Math.min(1e5, Math.max(-1e5, Math.round(value)));

  const startDrag = (event: PointerEvent<SVGCircleElement>, index: number) => {
    if (locked) {
      event.stopPropagation();
      onSelect(index);
      return;
    }
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    containerRef.current?.focus();
    onSelect(index);
    setDraft({ index, alongTrackM: targets[index].alongTrackM, crossTrackM: targets[index].crossTrackM });
  };

  const moveDrag = (event: PointerEvent<SVGCircleElement>) => {
    const current = draftRef.current;
    if (!current) return;
    const point = toData(event);
    setDraft({
      index: current.index,
      alongTrackM: clampAlong(point.x),
      crossTrackM: clampOffset(point.y - centre),
    });
  };

  const endDrag = (event: PointerEvent<SVGCircleElement>) => {
    const current = draftRef.current;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    if (!current) return;
    setDraft(null);
    onChange(
      targets.map((target, i) =>
        i === current.index
          ? { ...target, alongTrackM: current.alongTrackM, crossTrackM: current.crossTrackM }
          : target,
      ),
    );
  };

  const startFlightDrag = (event: PointerEvent<SVGLineElement>, end: "start" | "stop") => {
    if (!flight || locked) return;
    event.stopPropagation();
    event.currentTarget.setPointerCapture(event.pointerId);
    event.currentTarget.closest<HTMLElement>("[tabindex]")?.focus();
    setFlightDraft({ ...flight, end });
  };

  const moveFlightDrag = (event: PointerEvent<SVGLineElement>) => {
    const current = flightDraft;
    if (!current) return;
    const value = Math.round(toData(event).x);
    setFlightDraft(
      current.end === "start"
        ? { ...current, start: Math.max(-1e6, Math.min(value, current.stop - 1)) }
        : { ...current, stop: Math.min(1e6, Math.max(value, current.start + 1)) },
    );
  };

  const endFlightDrag = (event: PointerEvent<SVGLineElement>) => {
    const current = flightDraft;
    if (event.currentTarget.hasPointerCapture(event.pointerId)) {
      event.currentTarget.releasePointerCapture(event.pointerId);
    }
    if (!current) return;
    setFlightDraft(null);
    onFlightChange(current.start, current.stop);
  };

  const addAt = (event: React.MouseEvent<SVGSVGElement>) => {
    if ((event.target as Element).closest("[data-target],[data-flight]") || locked || targets.length >= MAX_TARGETS) return;
    const point = toData(event);
    if (point.y <= near || point.y >= far) return;
    onChange([
      ...targets,
      {
        alongTrackM: clampAlong(point.x),
        crossTrackM: clampOffset(point.y - centre),
        amplitude: 1,
        rcsDbsm: DEFAULT_RCS_DBSM,
      },
    ]);
    onSelect(targets.length);
  };

  const onKeyDown = (event: KeyboardEvent<HTMLDivElement>) => {
    if (event.key === "Escape" && flightDraft) {
      setFlightDraft(null);
      return;
    }
    if (event.key === "Escape" && draftRef.current) {
      setDraft(null);
      return;
    }
    if ((event.key === "Delete" || event.key === "Backspace") && selected !== null && !locked && targets.length > 1) {
      event.preventDefault();
      onChange(targets.filter((_, i) => i !== selected));
      onSelect(null);
    }
  };

  const positions = targets.map((target, i) => {
    const shown = draft?.index === i ? draft : target;
    return { index: i, x: shown.alongTrackM, y: centre + shown.crossTrackM, offset: shown.crossTrackM };
  });
  const readoutIndex = draft?.index ?? hovered;
  const readout = readoutIndex !== null ? positions[readoutIndex] : undefined;
  const readoutText = readout
    ? `#${readout.index + 1} · x = ${readout.x} m · Δy = ${readout.offset} m`
    : "";

  return (
    <div>
      <div
        ref={containerRef}
        tabIndex={0}
        onKeyDown={onKeyDown}
        aria-label="Target placement map"
        className="relative w-full rounded-xl outline-none focus-visible:ring-1 focus-visible:ring-white/30"
        style={{ height }}
      >
        <canvas ref={canvasRef} className="absolute inset-0" />
        <svg
          ref={svgRef}
          width={width}
          height={height}
          className="absolute inset-0 touch-none select-none"
          onDoubleClick={addAt}
          onPointerDown={(event) => {
            if (!(event.target as Element).closest("[data-target],[data-flight]")) onSelect(null);
          }}
        >
          <g transform={`translate(${MARGIN.left},${MARGIN.top + innerH})`} ref={gxRef} />
          <g transform={`translate(${MARGIN.left},${MARGIN.top})`} ref={gyRef} />
          <text
            x={MARGIN.left + innerW / 2}
            y={height - 6}
            textAnchor="middle"
            fill={MUTED}
            fontSize={11}
          >
            Along-track x (km) · flight direction →
          </text>
          <text
            transform={`translate(14,${MARGIN.top + innerH / 2}) rotate(-90)`}
            textAnchor="middle"
            fill={MUTED}
            fontSize={11}
          >
            Ground range y (km)
          </text>
          <g transform={`translate(${MARGIN.left},${MARGIN.top})`}>
            <clipPath id="target-map-clip">
              <rect x={0} y={0} width={innerW} height={innerH} />
            </clipPath>
            <g clipPath="url(#target-map-clip)">
              {([[far, "Far"], [near, "Near"]] as const).map(([value, label]) => (
                <g key={label} pointerEvents="none">
                  <line x1={0} x2={innerW} y1={ys(value)} y2={ys(value)} stroke={AMBER} strokeWidth={2} />
                  <text x={6} y={ys(value) + (label === "Far" ? -6 : 14)} fill={AMBER} fontSize={11} fontWeight={600}>
                    {`${label} · ${formatKm(value / 1e3)} km`}
                  </text>
                </g>
              ))}
              <g pointerEvents="none">
                <line
                  x1={0}
                  x2={innerW}
                  y1={ys(centre)}
                  y2={ys(centre)}
                  stroke={SLATE}
                  strokeDasharray="4 4"
                  opacity={0.7}
                />
                <path
                  d={`M${xs(0) - 6},${ys(centre)}H${xs(0) + 6}M${xs(0)},${ys(centre) - 6}V${ys(centre) + 6}`}
                  stroke={SLATE}
                />
                <text x={xs(0) + 9} y={ys(centre) - 7} fill={SLATE} fontSize={11}>
                  G
                </text>
              </g>
              {shownFlight &&
                (["start", "stop"] as const).map((end) => {
                  const value = shownFlight[end];
                  const px = xs(value);
                  return (
                    <g key={end}>
                      <line
                        x1={px}
                        x2={px}
                        y1={0}
                        y2={innerH}
                        stroke={SKY}
                        strokeWidth={2}
                        strokeDasharray={flightEditable ? undefined : "6 4"}
                        pointerEvents="none"
                      />
                      <text
                        x={end === "start" ? px - 6 : px + 6}
                        y={14}
                        textAnchor={end === "start" ? "end" : "start"}
                        fill={SKY}
                        fontSize={11}
                        fontWeight={600}
                        pointerEvents="none"
                      >
                        {`${end === "start" ? "Start" : "Stop"} · ${formatKm(value / 1e3)} km`}
                      </text>
                      {flightEditable && (
                        <line
                          data-flight={end}
                          x1={px}
                          x2={px}
                          y1={0}
                          y2={innerH}
                          stroke="transparent"
                          strokeWidth={12}
                          className={locked ? undefined : "cursor-ew-resize"}
                          onPointerDown={(event) => startFlightDrag(event, end)}
                          onPointerMove={moveFlightDrag}
                          onPointerUp={endFlightDrag}
                          onPointerCancel={endFlightDrag}
                        />
                      )}
                    </g>
                  );
                })}
              {positions.map(({ index, x, y }) => {
                const outside = y < near || y > far;
                const px = xs(x);
                const py = ys(y);
                const bar = illumination?.[index];
                const barColor =
                  !shownFlight || (bar && bar.start >= shownFlight.start && bar.end <= shownFlight.stop)
                    ? GREEN
                    : bar && (bar.end <= shownFlight.start || bar.start >= shownFlight.stop)
                      ? SLATE
                      : AMBER;
                return (
                  <g key={index}>
                    {bar && draft?.index !== index && (
                      <line
                        x1={xs(bar.start)}
                        x2={xs(bar.end)}
                        y1={py + RADIUS + 5}
                        y2={py + RADIUS + 5}
                        stroke={barColor}
                        strokeWidth={3}
                        strokeLinecap="round"
                        opacity={0.85}
                        pointerEvents="none"
                      />
                    )}
                    {selected === index && <circle cx={px} cy={py} r={RADIUS + 4} fill="none" stroke="#fff" strokeWidth={2} />}
                    <circle
                      data-target={index}
                      cx={px}
                      cy={py}
                      r={RADIUS}
                      fill={outside ? "none" : ROSE}
                      stroke={outside ? AMBER : "#0b0f17"}
                      strokeWidth={outside ? 2 : 1.5}
                      className={locked ? "cursor-default" : "cursor-grab active:cursor-grabbing"}
                      onPointerDown={(event) => startDrag(event, index)}
                      onPointerMove={moveDrag}
                      onPointerUp={endDrag}
                      onPointerCancel={endDrag}
                      onPointerEnter={() => setHovered(index)}
                      onPointerLeave={() => setHovered(null)}
                    >
                      {outside && <title>Outside the footprint</title>}
                    </circle>
                    <text
                      x={px + RADIUS + 3}
                      y={py + 4}
                      fill="#e2e8f0"
                      fontSize={11}
                      fontWeight={600}
                      pointerEvents="none"
                      style={{ textShadow: "0 0 3px #000" }}
                    >
                      {index + 1}
                    </text>
                  </g>
                );
              })}
              {readout && (
                <g transform={`translate(${Math.min(xs(readout.x) + 14, innerW - 210)},${ys(readout.y) - 30})`} pointerEvents="none">
                  <rect width={206} height={20} rx={10} fill="#080b12" opacity={0.92} stroke="rgba(255,255,255,0.15)" />
                  <text x={10} y={14} fill="#e2e8f0" fontSize={11}>
                    {readoutText}
                  </text>
                </g>
              )}
            </g>
          </g>
        </svg>
      </div>
      <p className="mt-1 text-[11px] text-[var(--color-muted)]">
        Drag to move · double-click inside the band to add · Delete removes the selected target · drag the Start/Stop lines (Manual flight) · scroll to zoom ·
        drag the background to pan
      </p>
    </div>
  );
}
