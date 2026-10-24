"use client";

import { CameraControls, Grid, Html, Line } from "@react-three/drei";
import { Canvas, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState, type ComponentRef, type RefObject } from "react";
import * as d3 from "d3";
import * as THREE from "three";
import type { AntennaPatternOut, SceneGeometryOut } from "@/lib/api/client";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import type { TargetUi } from "@/lib/scenario/targets";
import {
  arcPoints,
  autoAzimuthScale,
  buildModel,
  length,
  lerp,
  presetView,
  sub,
  toThree,
  type Preset,
  type SceneModel,
  type Vec3,
} from "./geometry3d";
import { SceneLegend } from "./SceneLegend";
import {
  AMBER,
  GREEN,
  ROSE,
  SKY,
  SLATE,
  VIOLET,
  WHITE,
  isLit,
  sceneElements,
  type ElementId,
  type SceneElement,
} from "./sceneElements";

interface DrawContext {
  elements: SceneElement[];
  highlight: ElementId | null;
  onHover: (id: ElementId | null) => void;
  portal: RefObject<HTMLDivElement | null>;
  /** Dash length in km. */
  dash: number;
}

const lit = (id: ElementId, ctx: DrawContext) => isLit(id, ctx.highlight, ctx.elements);
const focused = (id: ElementId, ctx: DrawContext) => ctx.highlight !== null && lit(id, ctx);

/** Pointer handlers that highlight an element from the 3D view. */
function hover(id: ElementId, ctx: DrawContext) {
  return {
    onPointerOver: (event: ThreeEvent<PointerEvent>) => {
      event.stopPropagation();
      ctx.onHover(id);
    },
    onPointerOut: () => ctx.onHover(null),
  };
}

/** Short symbol next to an element; values and equations live in the legend. */
function Tag({ id, at, ctx, dx = 0, dy = 0 }: { id: ElementId; at: Vec3; ctx: DrawContext; dx?: number; dy?: number }) {
  const element = ctx.elements.find((candidate) => candidate.id === id);
  if (!element?.tag) return null;
  return (
    <Html position={toThree(at)} center zIndexRange={[30, 0]} portal={ctx.portal as RefObject<HTMLElement>}>
      <span
        style={{
          transform: `translate(${dx}px, ${dy}px)`,
          color: element.color,
          textShadow: "0 0 4px #000, 0 0 2px #000",
          opacity: lit(id, ctx) ? 1 : 0.3,
        }}
        className="pointer-events-none block text-[12px] font-semibold whitespace-nowrap"
      >
        {element.tag}
      </span>
    </Html>
  );
}

function Seg({
  id,
  points,
  color,
  ctx,
  width = 2,
  dashed = false,
}: {
  id: ElementId;
  points: Vec3[];
  color: string;
  ctx: DrawContext;
  width?: number;
  dashed?: boolean;
}) {
  return (
    <Line
      points={points.map(toThree)}
      color={color}
      lineWidth={focused(id, ctx) ? width * 2 : width}
      transparent
      opacity={lit(id, ctx) ? 1 : 0.15}
      dashed={dashed}
      dashSize={ctx.dash}
      gapSize={ctx.dash * 0.7}
      {...hover(id, ctx)}
    />
  );
}

function Dot({ id, at, color, radius, ctx }: { id: ElementId; at: Vec3; color: string; radius: number; ctx: DrawContext }) {
  return (
    <mesh position={toThree(at)} {...hover(id, ctx)}>
      <sphereGeometry args={[focused(id, ctx) ? radius * 1.4 : radius, 20, 20]} />
      <meshBasicMaterial color={color} transparent opacity={lit(id, ctx) ? 1 : 0.25} />
    </mesh>
  );
}

/** Opacity of a translucent surface: stronger when highlighted, faint when dimmed. */
const surfaceOpacity = (id: ElementId, ctx: DrawContext, base: number) =>
  focused(id, ctx) ? Math.min(base * 3, 0.5) : lit(id, ctx) ? base : base * 0.25;

/** Translucent triangle fan from an apex over a closed ring of points. */
function Fan({ id, apex, ring, color, base, ctx }: { id: ElementId; apex: Vec3; ring: Vec3[]; color: string; base: number; ctx: DrawContext }) {
  const geometry = useMemo(() => {
    const positions = [...toThree(apex), ...ring.flatMap(toThree)];
    const indices: number[] = [];
    for (let i = 0; i < ring.length; i += 1) indices.push(0, 1 + i, 1 + ((i + 1) % ring.length));
    const result = new THREE.BufferGeometry();
    result.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
    result.setIndex(indices);
    return result;
  }, [apex, ring]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return (
    <mesh geometry={geometry} {...hover(id, ctx)}>
      <meshBasicMaterial
        color={color}
        transparent
        opacity={surfaceOpacity(id, ctx, base)}
        depthWrite={false}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
}

/** dB below which the illumination is drawn fully transparent. */
const ILLUMINATION_FLOOR_DB = -40;

/**
 * Two-way beam pattern projected on the ground (as seen from P1), drawn as a heat-map texture.
 * `ground_x` is stretched like the rest of the scene, so it stays under the footprint.
 */
function Illumination({
  pattern,
  azimuthScale,
  ctx,
}: {
  pattern: AntennaPatternOut;
  azimuthScale: number;
  ctx: DrawContext;
}) {
  const texture = useMemo(() => {
    const height = pattern.ground_y.length;
    const width = pattern.ground_x.length;
    const data = new Uint8Array(width * height * 4);
    for (let row = 0; row < height; row += 1) {
      for (let column = 0; column < width; column += 1) {
        const weight = pattern.ground_pattern[row][column];
        const level = weight > 0 ? (20 * Math.log10(weight) - ILLUMINATION_FLOOR_DB) / -ILLUMINATION_FLOOR_DB : 0;
        const v = Math.min(1, Math.max(0, level));
        const color = d3.rgb(d3.interpolateInferno(v));
        const offset = (row * width + column) * 4;
        data[offset] = color.r;
        data[offset + 1] = color.g;
        data[offset + 2] = color.b;
        data[offset + 3] = weight > 0 ? Math.round(255 * (0.25 + 0.6 * v)) : 0;
      }
    }
    const result = new THREE.DataTexture(data, width, height, THREE.RGBAFormat);
    result.colorSpace = THREE.SRGBColorSpace;
    result.magFilter = THREE.LinearFilter;
    result.minFilter = THREE.LinearFilter;
    result.needsUpdate = true;
    return result;
  }, [pattern]);
  useEffect(() => () => texture.dispose(), [texture]);

  const xs = pattern.ground_x;
  const ys = pattern.ground_y;
  const width = ((xs[xs.length - 1] - xs[0]) * azimuthScale) / 1e3;
  const depth = (ys[ys.length - 1] - ys[0]) / 1e3;
  const center = toThree([((xs[0] + xs[xs.length - 1]) / 2) * azimuthScale, (ys[0] + ys[ys.length - 1]) / 2, 0]);
  return (
    // Rotated so the plane's local +y is the SAR +y; hover is left to the legend (the plane is wide).
    <mesh position={[center[0], 0.0015, center[2]]} rotation={[-Math.PI / 2, 0, 0]} raycast={() => null}>
      <planeGeometry args={[width, depth]} />
      <meshBasicMaterial
        map={texture}
        transparent
        opacity={lit("illumination", ctx) ? 1 : 0.15}
        depthWrite={false}
        side={THREE.DoubleSide}
      />
    </mesh>
  );
}

interface ViewRequest {
  preset: Preset | "fit";
  nonce: number;
}

/** Camera: frames the scene on load and when its size changes a lot, plus the preset buttons. */
function Rig({ model, request }: { model: SceneModel; request: ViewRequest }) {
  const controls = useRef<ComponentRef<typeof CameraControls>>(null);
  const modelRef = useRef(model);
  const lastSpan = useRef<number | null>(null);

  useEffect(() => {
    modelRef.current = model;
  }, [model]);

  useEffect(() => {
    const camera = controls.current;
    if (!camera) return;
    const previous = lastSpan.current;
    if (previous !== null && model.span / previous < 3 && previous / model.span < 3) return;
    const view = presetView("three-quarter", model);
    camera.setLookAt(...view.position, ...view.target, previous !== null);
    lastSpan.current = model.span;
  }, [model]);

  useEffect(() => {
    const camera = controls.current;
    if (!camera || request.nonce === 0) return;
    const current = modelRef.current;
    if (request.preset === "fit") {
      const box = new THREE.Box3().setFromPoints(
        [current.p1, current.p2, current.target, current.near, current.far, ...current.footprint].map(
          (point) => new THREE.Vector3(...toThree(point)),
        ),
      );
      camera.fitToBox(box, true, { paddingTop: 0.5, paddingBottom: 0.5, paddingLeft: 0.5, paddingRight: 0.5 });
      return;
    }
    const view = presetView(request.preset, current);
    camera.setLookAt(...view.position, ...view.target, true);
  }, [request]);

  return <CameraControls ref={controls} makeDefault minDistance={0.05} maxDistance={500} />;
}

/** Everything drawn in the 3D view, from the (possibly exaggerated) drawing model. */
function GeometryScene({
  model,
  ctx,
  pattern,
  azimuthScale,
}: {
  model: SceneModel;
  ctx: DrawContext;
  pattern?: AntennaPatternOut;
  azimuthScale: number;
}) {
  const { p1, p2, nadir1, nadir2, target, footprint, near, far } = model;
  const spanKm = model.span / 1e3;
  const radius = spanKm * 0.012;
  const step = 10 ** Math.floor(Math.log10(Math.max(spanKm / 10, 1e-3)));

  const pathHalf = Math.max(model.span * 0.3, Math.abs(model.apertureStart[0]) * 1.3, Math.abs(p1[0]) * 1.5);
  const pathStart = (z: number): Vec3 => [-pathHalf, 0, z];
  const pathEnd = (z: number): Vec3 => [pathHalf, 0, z];
  const altitude = p2[2];

  const arcRadius = (segment: Vec3) =>
    Math.min(Math.max(0.35 * model.span, 0.4 * length(segment)), 0.8 * length(segment));
  const toTarget1 = sub(target, p1);
  const toTarget2 = sub(target, p2);
  // Zero-Doppler direction from P1 (parallel to R0, as in Fig. 4.1): the squint is measured from it.
  const zeroDopplerFoot: Vec3 = [p1[0], target[1], 0];
  const squintArc = arcPoints(p1, sub(zeroDopplerFoot, p1), toTarget1, 0.25 * length(toTarget1));
  const lookArc = arcPoints(p2, [0, 0, -1], toTarget2, arcRadius(toTarget2));

  const n = footprint.length;
  const edgeIndices = [0, n / 4, n / 2, (3 * n) / 4];
  const footprintLoop = [...footprint, footprint[0]];

  return (
    <>
      <Grid
        args={[10, 10]}
        position={[0, -0.002, 0]}
        cellSize={step}
        sectionSize={step * 5}
        cellThickness={0.6}
        sectionThickness={1}
        cellColor="#1e293b"
        sectionColor="#334155"
        fadeDistance={spanKm * 2.5}
        fadeStrength={1.5}
        infiniteGrid
      />

      {/* Sensor path and radar track */}
      <Seg id="sensorPath" points={[pathStart(altitude), pathEnd(altitude)]} color={SKY} width={2.5} ctx={ctx} />
      <mesh position={toThree(pathEnd(altitude))} rotation={[0, 0, -Math.PI / 2]} {...hover("sensorPath", ctx)}>
        <coneGeometry args={[radius * 1.4, radius * 4.5, 20]} />
        <meshBasicMaterial color={SKY} transparent opacity={lit("sensorPath", ctx) ? 1 : 0.25} />
      </mesh>
      <Seg id="radarTrack" points={[pathStart(0), pathEnd(0)]} color={SLATE} ctx={ctx} />

      {/* Synthetic aperture along the path */}
      <Seg id="aperture" points={[model.apertureStart, model.apertureEnd]} color={WHITE} width={5} ctx={ctx} />
      <Tag id="aperture" at={lerp(model.apertureStart, model.apertureEnd, 0.5)} ctx={ctx} dy={-16} />

      {/* Platform positions and nadir */}
      <Dot id="p1" at={p1} color={VIOLET} radius={radius} ctx={ctx} />
      <Dot id="p2" at={p2} color={GREEN} radius={radius} ctx={ctx} />
      <Tag id="p1" at={p1} ctx={ctx} dx={-18} dy={-16} />
      <Tag id="p2" at={p2} ctx={ctx} dx={18} dy={-16} />
      <Seg id="nadir" points={[p1, nadir1]} color={SLATE} dashed ctx={ctx} />
      <Seg id="nadir" points={[p2, nadir2]} color={SLATE} dashed ctx={ctx} />
      <Tag id="nadir" at={lerp(p2, nadir2, 0.5)} ctx={ctx} dx={14} />

      {/* Slant ranges and angles */}
      <Seg id="slantRange" points={[p1, target]} color={VIOLET} dashed width={2.5} ctx={ctx} />
      <Seg id="closestRange" points={[p2, target]} color={GREEN} width={2.5} ctx={ctx} />
      <Tag id="slantRange" at={lerp(p1, target, 0.6)} ctx={ctx} dy={-14} />
      <Tag id="closestRange" at={lerp(p2, target, 0.6)} ctx={ctx} dy={14} />
      <Seg id="squint" points={[p1, zeroDopplerFoot]} color={VIOLET} dashed width={1.5} ctx={ctx} />
      <Seg id="squint" points={squintArc} color={VIOLET} width={3} ctx={ctx} />
      <Seg id="lookAngle" points={lookArc} color={GREEN} width={3} ctx={ctx} />
      <Tag id="lookAngle" at={lookArc[16]} ctx={ctx} dx={14} dy={10} />

      {/* Plane of zero Doppler */}
      <mesh position={toThree([0, far[1] / 2, altitude / 2])} rotation={[0, Math.PI / 2, 0]} {...hover("zeroDoppler", ctx)}>
        <planeGeometry args={[far[1] / 1e3, altitude / 1e3]} />
        <meshBasicMaterial
          color={GREEN}
          transparent
          opacity={surfaceOpacity("zeroDoppler", ctx, 0.05)}
          depthWrite={false}
          side={THREE.DoubleSide}
        />
      </mesh>

      {/* Ground range and along-track offset */}
      <Seg id="groundRange" points={[nadir2, target]} color={GREEN} width={2.5} ctx={ctx} />
      <Tag id="groundRange" at={lerp(nadir2, target, 0.45)} ctx={ctx} dy={14} />
      <Seg id="alongTrack" points={[nadir1, nadir2]} color={VIOLET} width={3} ctx={ctx} />
      <Tag id="alongTrack" at={lerp(nadir1, nadir2, 0.5)} ctx={ctx} dy={14} />

      {/* Beam and footprint */}
      <Fan id="beam" apex={p1} ring={footprint} color={AMBER} base={0.05} ctx={ctx} />
      {edgeIndices.map((i) => (
        <Seg key={i} id="beam" points={[p1, footprint[i]]} color={AMBER} width={1.2} ctx={ctx} />
      ))}
      <Fan id="footprint" apex={model.footprintCenter} ring={footprint} color={AMBER} base={0.16} ctx={ctx} />
      <Seg id="footprint" points={footprintLoop} color={AMBER} width={2.5} ctx={ctx} />

      {/* Near and far edges, swath */}
      <Seg id="swath" points={[near, far]} color={AMBER} width={4} ctx={ctx} />
      <Dot id="near" at={near} color={AMBER} radius={radius * 0.8} ctx={ctx} />
      <Dot id="far" at={far} color={AMBER} radius={radius * 0.8} ctx={ctx} />
      <Tag id="near" at={near} ctx={ctx} dx={-26} />
      <Tag id="far" at={far} ctx={ctx} dx={22} />

      <Dot id="target" at={target} color={ROSE} radius={radius * 1.2} ctx={ctx} />
      {model.targets.map((point, index) => (
        <Dot key={index} id="target" at={point} color={ROSE} radius={radius * 0.8} ctx={ctx} />
      ))}
      {pattern && <Illumination pattern={pattern} azimuthScale={azimuthScale} ctx={ctx} />}
    </>
  );
}

const PRESETS: { id: Preset | "fit"; label: string }[] = [
  { id: "three-quarter", label: "3/4 view" },
  { id: "cross-track", label: "Cross-track" },
  { id: "footprint", label: "Footprint" },
  { id: "fit", label: "Fit" },
];

interface SceneView3DProps {
  geometry: SceneGeometryOut;
  /** The scene parameters that produced `geometry`. */
  scene: SceneUiParams;
  /** Point targets drawn on the ground. */
  targets: TargetUi[];
  /** Two-way beam pattern projected on the ground; no illumination is drawn without it. */
  pattern?: AntennaPatternOut;
}

/**
 * Interactive 3D figure of the acquisition geometry in the style of Cumming & Wong Fig. 4.1.
 * The drawing is schematic by default (azimuth stretched, small squints enlarged); the legend
 * always shows the true values.
 */
export function SceneView3D({ geometry, scene, targets, pattern }: SceneView3DProps) {
  const [azimuthMode, setAzimuthMode] = useState<"auto" | number>("auto");
  const [highlight, setHighlight] = useState<ElementId | null>(null);
  const [showIllumination, setShowIllumination] = useState(true);
  const [request, setRequest] = useState<ViewRequest>({ preset: "three-quarter", nonce: 0 });
  const portal = useRef<HTMLDivElement>(null);

  const azimuthScale = azimuthMode === "auto" ? autoAzimuthScale(geometry) : azimuthMode;
  const model = useMemo(() => buildModel(geometry, azimuthScale, targets), [geometry, azimuthScale, targets]);
  const elements = useMemo(() => sceneElements(geometry, scene), [geometry, scene]);
  // Only the first model sets the starting camera; later framing is handled by `Rig`.
  const [initialPosition] = useState(() => presetView("three-quarter", model).position);

  const ctx: DrawContext = {
    elements,
    highlight,
    onHover: setHighlight,
    portal,
    dash: (model.span / 1e3) * 0.012,
  };

  return (
    <section className="grid overflow-visible rounded-2xl border border-white/10 bg-[var(--color-canvas)] xl:grid-cols-[1fr_320px]">
      <div className="relative isolate h-[640px]">
        <div className="absolute inset-0 overflow-hidden rounded-2xl">
          <Canvas camera={{ fov: 40, near: 0.01, far: 5000, position: initialPosition }} dpr={[1, 2]}>
            <Rig model={model} request={request} />
            <GeometryScene
              model={model}
              ctx={ctx}
              pattern={showIllumination ? pattern : undefined}
              azimuthScale={azimuthScale}
            />
          </Canvas>
        </div>
        <div ref={portal} className="pointer-events-none absolute inset-0" />

        <div className="absolute top-3 left-3 z-40 flex flex-wrap items-center gap-2 rounded-full border border-white/15 bg-[#080b12]/80 px-3 py-1 text-xs">
          <span className="text-[var(--color-muted)]">Azimuth ×</span>
          <input
            type="range"
            min={1}
            max={50}
            step={1}
            value={azimuthScale}
            onChange={(event) => setAzimuthMode(Number(event.target.value))}
            aria-label="Azimuth exaggeration"
            className="w-24 accent-amber-300"
          />
          <span className="w-6 tabular-nums">{azimuthScale}</span>
          <button
            type="button"
            onClick={() => setAzimuthMode("auto")}
            className={azimuthMode === "auto" ? "text-white" : "text-[var(--color-muted)] hover:text-white"}
          >
            Auto
          </button>
          <button
            type="button"
            onClick={() => setAzimuthMode(1)}
            className={azimuthMode === 1 ? "text-white" : "text-[var(--color-muted)] hover:text-white"}
          >
            True scale
          </button>
          <button
            type="button"
            onClick={() => setShowIllumination((value) => !value)}
            aria-pressed={showIllumination}
            className={showIllumination ? "text-white" : "text-[var(--color-muted)] hover:text-white"}
          >
            Illumination
          </button>
        </div>
        {model.exaggerated && (
          <span className="absolute top-12 left-3 z-40 rounded-full bg-amber-400/15 px-2.5 py-0.5 text-[11px] text-amber-300">
            Not to scale · azimuth ×{azimuthScale}
            {Math.abs(model.p1[0]) > Math.abs(geometry.p1[0]) * azimuthScale + 1e-6 && " · squint enlarged"}
          </span>
        )}

        <div className="absolute top-3 right-3 z-40 flex gap-1.5">
          {PRESETS.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              onClick={() => setRequest((previous) => ({ preset: id, nonce: previous.nonce + 1 }))}
              className="rounded-full border border-white/15 bg-[#080b12]/80 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white"
            >
              {label}
            </button>
          ))}
        </div>
        <p className="pointer-events-none absolute bottom-3 left-4 z-40 text-[11px] text-[var(--color-muted)]">
          Drag to rotate · scroll to zoom · right-drag to pan · hover the legend to highlight
        </p>
      </div>
      <div className="border-t border-white/10 xl:border-t-0 xl:border-l">
        <SceneLegend elements={elements} highlight={highlight} onHighlight={setHighlight} />
      </div>
    </section>
  );
}
