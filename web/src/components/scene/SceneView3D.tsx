"use client";

import { CameraControls, Grid, Line } from "@react-three/drei";
import { Canvas, type ThreeEvent } from "@react-three/fiber";
import { useEffect, useMemo, useRef, useState, type ComponentRef } from "react";
import * as THREE from "three";
import type { SceneGeometryOut } from "@/lib/api/client";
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
import { LabelProjector, labelRef } from "./ProjectedLabels";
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

/** Arc radius for an angle drawn between a segment and a reference direction. */
function arcRadius(span: number, segment: Vec3): number {
  return Math.min(Math.max(0.35 * span, 0.4 * length(segment)), 0.8 * length(segment));
}

/** Points of the look-angle arc at P2, between the vertical and the line to the target. */
function lookArcPoints(model: SceneModel): Vec3[] {
  const toTarget = sub(model.target, model.p2);
  return arcPoints(model.p2, [0, 0, -1], toTarget, arcRadius(model.span, toTarget));
}

interface TagSpec {
  id: ElementId;
  at: Vec3;
  dx: number;
  dy: number;
}

/** Where each short symbol sits and how far it is nudged on screen (px). */
function sceneTags(model: SceneModel): TagSpec[] {
  const { p1, p2, nadir1, nadir2, target, near, far } = model;
  return [
    { id: "aperture", at: lerp(model.apertureStart, model.apertureEnd, 0.5), dx: 0, dy: -16 },
    { id: "p1", at: p1, dx: -18, dy: -16 },
    { id: "p2", at: p2, dx: 18, dy: -16 },
    { id: "nadir", at: lerp(p2, nadir2, 0.5), dx: 14, dy: 0 },
    { id: "slantRange", at: lerp(p1, target, 0.6), dx: 0, dy: -14 },
    { id: "closestRange", at: lerp(p2, target, 0.6), dx: 0, dy: 14 },
    { id: "lookAngle", at: lookArcPoints(model)[16], dx: 14, dy: 10 },
    { id: "groundRange", at: lerp(nadir2, target, 0.45), dx: 0, dy: 14 },
    { id: "alongTrack", at: lerp(nadir1, nadir2, 0.5), dx: 0, dy: 14 },
    { id: "near", at: near, dx: -26, dy: 0 },
    { id: "far", at: far, dx: 22, dy: 0 },
  ];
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
function GeometryScene({ model, ctx }: { model: SceneModel; ctx: DrawContext }) {
  const { p1, p2, nadir1, nadir2, target, footprint, near, far } = model;
  const spanKm = model.span / 1e3;
  const radius = spanKm * 0.012;
  const step = 10 ** Math.floor(Math.log10(Math.max(spanKm / 10, 1e-3)));

  const pathHalf = Math.max(model.span * 0.3, Math.abs(model.apertureStart[0]) * 1.3, Math.abs(p1[0]) * 1.5);
  const pathStart = (z: number): Vec3 => [-pathHalf, 0, z];
  const pathEnd = (z: number): Vec3 => [pathHalf, 0, z];
  const altitude = p2[2];

  const toTarget1 = sub(target, p1);
  // Zero-Doppler direction from P1 (parallel to R0, as in Fig. 4.1): the squint is measured from it.
  const zeroDopplerFoot: Vec3 = [p1[0], target[1], 0];
  const squintArc = arcPoints(p1, sub(zeroDopplerFoot, p1), toTarget1, 0.25 * length(toTarget1));
  const lookArc = lookArcPoints(model);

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

      {/* Platform positions and nadir */}
      <Dot id="p1" at={p1} color={VIOLET} radius={radius} ctx={ctx} />
      <Dot id="p2" at={p2} color={GREEN} radius={radius} ctx={ctx} />
      <Seg id="nadir" points={[p1, nadir1]} color={SLATE} dashed ctx={ctx} />
      <Seg id="nadir" points={[p2, nadir2]} color={SLATE} dashed ctx={ctx} />

      {/* Slant ranges and angles */}
      <Seg id="slantRange" points={[p1, target]} color={VIOLET} dashed width={2.5} ctx={ctx} />
      <Seg id="closestRange" points={[p2, target]} color={GREEN} width={2.5} ctx={ctx} />
      <Seg id="squint" points={[p1, zeroDopplerFoot]} color={VIOLET} dashed width={1.5} ctx={ctx} />
      <Seg id="squint" points={squintArc} color={VIOLET} width={3} ctx={ctx} />
      <Seg id="lookAngle" points={lookArc} color={GREEN} width={3} ctx={ctx} />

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
      <Seg id="alongTrack" points={[nadir1, nadir2]} color={VIOLET} width={3} ctx={ctx} />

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

      <Dot id="target" at={target} color={ROSE} radius={radius * 1.2} ctx={ctx} />
      {model.targets.map((point, index) => (
        <Dot key={index} id="target" at={point} color={ROSE} radius={radius * 0.8} ctx={ctx} />
      ))}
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
}

/**
 * Interactive 3D figure of the acquisition geometry in the style of Cumming & Wong Fig. 4.1.
 * The drawing is schematic by default (azimuth stretched, small squints enlarged); the legend
 * always shows the true values.
 */
export function SceneView3D({ geometry, scene, targets }: SceneView3DProps) {
  const [azimuthMode, setAzimuthMode] = useState<"auto" | number>("auto");
  const [highlight, setHighlight] = useState<ElementId | null>(null);
  const [request, setRequest] = useState<ViewRequest>({ preset: "three-quarter", nonce: 0 });
  const labelElements = useRef(new Map<string, HTMLElement>());

  const azimuthScale = azimuthMode === "auto" ? autoAzimuthScale(geometry) : azimuthMode;
  const model = useMemo(() => buildModel(geometry, azimuthScale, targets), [geometry, azimuthScale, targets]);
  const elements = useMemo(() => sceneElements(geometry, scene), [geometry, scene]);
  const tags = useMemo(() => sceneTags(model), [model]);
  const anchors = useMemo(() => tags.map((tag) => ({ key: tag.id, position: toThree(tag.at) })), [tags]);
  // Only the first model sets the starting camera; later framing is handled by `Rig`.
  const [initialPosition] = useState(() => presetView("three-quarter", model).position);

  const ctx: DrawContext = {
    elements,
    highlight,
    onHover: setHighlight,
    dash: (model.span / 1e3) * 0.012,
  };

  return (
    <section className="grid overflow-visible rounded-2xl border border-white/10 bg-[var(--color-canvas)] xl:grid-cols-[1fr_320px]">
      <div className="relative isolate h-[640px]">
        <div className="absolute inset-0 overflow-hidden rounded-2xl">
          <Canvas camera={{ fov: 40, near: 0.01, far: 5000, position: initialPosition }} dpr={[1, 2]}>
            <Rig model={model} request={request} />
            <GeometryScene model={model} ctx={ctx} />
            <LabelProjector anchors={anchors} elements={labelElements} />
          </Canvas>
        </div>
        <div className="pointer-events-none absolute inset-0 z-30 overflow-hidden rounded-2xl">
          {tags.map(({ id, dx, dy }) => {
            const element = elements.find((candidate) => candidate.id === id);
            if (!element?.tag) return null;
            return (
              <div key={id} ref={labelRef(labelElements, id)} className="invisible absolute top-0 left-0">
                <span
                  style={{
                    transform: `translate(${dx}px, ${dy}px)`,
                    color: element.color,
                    textShadow: "0 0 4px #000, 0 0 2px #000",
                    opacity: isLit(id, highlight, elements) ? 1 : 0.3,
                  }}
                  className="block text-[12px] font-semibold whitespace-nowrap"
                >
                  {element.tag}
                </span>
              </div>
            );
          })}
        </div>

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
      <div className="border-t border-white/10 xl:h-[640px] xl:overflow-y-auto xl:rounded-r-2xl xl:border-t-0 xl:border-l [scrollbar-width:thin] [scrollbar-color:rgba(255,255,255,0.2)_transparent]">
        <SceneLegend elements={elements} highlight={highlight} onHighlight={setHighlight} />
      </div>
    </section>
  );
}
