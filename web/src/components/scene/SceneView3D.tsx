"use client";

import { CameraControls, Grid, Line } from "@react-three/drei";
import { Canvas, type ThreeEvent } from "@react-three/fiber";
import { Fragment, useEffect, useMemo, useRef, useState, type ComponentRef, type ReactNode } from "react";
import * as THREE from "three";
import type { SceneGeometryOut, SceneTrackOut } from "@/lib/api/client";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import type { TargetUi } from "@/lib/scenario/targets";
import { buildCurvedModel, type CurvedModel } from "@/lib/scene/curvedModel";
import {
  arcPoints,
  autoAzimuthScale,
  bounds,
  buildModel,
  curvedFramePoints,
  curvedPresetView,
  length,
  lerp,
  presetView,
  sub,
  toThree,
  type CurvedPreset,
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
  curvedSceneElements,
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
  preset: Preset | CurvedPreset | "fit";
  nonce: number;
}

interface Framing {
  /** Largest extent of the drawing, m; a change by a factor of 3 or more re-frames the camera. */
  span: number;
  /** Points the "Fit" button brings into view. */
  fitPoints: Vec3[];
  view: (preset: Preset | CurvedPreset) => { position: Vec3; target: Vec3 };
}

/** Camera: frames the scene on load and when its size changes a lot, plus the preset buttons. */
function Rig({ framing, request }: { framing: Framing; request: ViewRequest }) {
  const controls = useRef<ComponentRef<typeof CameraControls>>(null);
  const framingRef = useRef(framing);
  const lastSpan = useRef<number | null>(null);

  useEffect(() => {
    framingRef.current = framing;
  }, [framing]);

  useEffect(() => {
    const camera = controls.current;
    if (!camera) return;
    const previous = lastSpan.current;
    if (previous !== null && framing.span / previous < 3 && previous / framing.span < 3) return;
    const view = framing.view("three-quarter");
    camera.setLookAt(...view.position, ...view.target, previous !== null);
    lastSpan.current = framing.span;
  }, [framing]);

  useEffect(() => {
    const camera = controls.current;
    if (!camera || request.nonce === 0) return;
    const current = framingRef.current;
    if (request.preset === "fit") {
      const box = new THREE.Box3().setFromPoints(
        current.fitPoints.map((point) => new THREE.Vector3(...toThree(point))),
      );
      camera.fitToBox(box, true, { paddingTop: 0.5, paddingBottom: 0.5, paddingLeft: 0.5, paddingRight: 0.5 });
      return;
    }
    const view = current.view(request.preset);
    camera.setLookAt(...view.position, ...view.target, true);
  }, [request]);

  return <CameraControls ref={controls} makeDefault minDistance={0.05} maxDistance={500} />;
}

/** Faint ground grid whose cell follows the size of the scene. */
function GroundGrid({ spanKm }: { spanKm: number }) {
  const step = 10 ** Math.floor(Math.log10(Math.max(spanKm / 10, 1e-3)));
  return (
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
  );
}

/** Thin vertical line from a target above or below the ground down to z = 0 (R-SCN-39). */
function TargetDrop({ point, ctx }: { point: Vec3; ctx: DrawContext }) {
  if (point[2] === 0) return null;
  return <Seg id="target" points={[point, [point[0], point[1], 0]]} color={ROSE} width={1} dashed ctx={ctx} />;
}

/** Everything drawn in the 3D view, from the (possibly exaggerated) drawing model. */
function GeometryScene({ model, ctx }: { model: SceneModel; ctx: DrawContext }) {
  const { p1, p2, nadir1, nadir2, target, footprint, near, far } = model;
  const spanKm = model.span / 1e3;
  const radius = spanKm * 0.012;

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
      <GroundGrid spanKm={spanKm} />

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
        <Fragment key={index}>
          <Dot id="target" at={point} color={ROSE} radius={radius * 0.8} ctx={ctx} />
          <TargetDrop point={point} ctx={ctx} />
        </Fragment>
      ))}
    </>
  );
}

/** Ground-plane ring of the placement disc. */
function discRing(model: CurvedModel): Vec3[] {
  const [cx, cy] = model.centre;
  return Array.from({ length: 65 }, (_, i): Vec3 => {
    const angle = (2 * Math.PI * i) / 64;
    return [cx + model.discRadius * Math.cos(angle), cy + model.discRadius * Math.sin(angle), 0];
  });
}

/** Points of the depression arc at the scene centre, between the ground and the beam line (empty when the platform is straight above). */
function depressionArcPoints(model: CurvedModel): Vec3[] {
  const toMid = sub(model.mid, model.centre);
  const ground: Vec3 = [toMid[0], toMid[1], 0];
  if (length(ground) < 1e-6 || length(toMid) < 1e-6) return [];
  return arcPoints(model.centre, ground, toMid, 0.3 * length(toMid));
}

/** Where each short symbol of the curved scene sits and how far it is nudged on screen (px). */
function curvedTags(model: CurvedModel): TagSpec[] {
  const groundMid: Vec3 = [model.mid[0], model.mid[1], 0];
  const arc = depressionArcPoints(model);
  const ring = discRing(model);
  return [
    { id: "start", at: model.start, dx: 0, dy: -16 },
    { id: "centreRange", at: lerp(model.mid, model.centre, 0.6), dx: 0, dy: -14 },
    ...(arc.length > 0 ? [{ id: "depression" as const, at: arc[16], dx: 14, dy: 10 }] : []),
    { id: "altitude", at: lerp(model.mid, groundMid, 0.5), dx: 14, dy: 0 },
    { id: "trackRadius", at: model.groundTrack[Math.floor(model.groundTrack.length / 4)], dx: 0, dy: 14 },
    { id: "placementRadius", at: ring[0], dx: 22, dy: 0 },
  ];
}

/** Everything drawn in the curved 3D view, at true scale (R-SCN-64). */
function CurvedScene({ model, ctx }: { model: CurvedModel; ctx: DrawContext }) {
  const { track, groundTrack, centre, start, mid, discRadius } = model;
  const spanKm = bounds(curvedFramePoints(model)).span / 1e3;
  const radius = spanKm * 0.012;
  const groundMid: Vec3 = [mid[0], mid[1], 0];
  const arc = depressionArcPoints(model);
  const ring = discRing(model);

  const firstSegment = track.length > 1 ? toThree(sub(track[1], track[0])) : null;
  const coneDirection = firstSegment ? new THREE.Vector3(...firstSegment) : null;
  const coneQuaternion = new THREE.Quaternion();
  if (coneDirection && coneDirection.lengthSq() > 0) {
    coneQuaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), coneDirection.normalize());
  }

  return (
    <>
      <GroundGrid spanKm={spanKm} />

      {/* Track, its start and its ground projection */}
      <Seg id="start" points={track} color={SKY} width={2.5} ctx={ctx} />
      <mesh position={toThree(start)} quaternion={coneQuaternion} {...hover("start", ctx)}>
        <coneGeometry args={[radius * 1.4, radius * 4.5, 20]} />
        <meshBasicMaterial color={SKY} transparent opacity={lit("start", ctx) ? 1 : 0.25} />
      </mesh>
      <Seg id="trackRadius" points={groundTrack} color={SLATE} dashed ctx={ctx} />

      {/* Scene centre and the placement disc */}
      <mesh position={toThree(centre)} rotation={[-Math.PI / 2, 0, 0]} {...hover("placementRadius", ctx)}>
        <circleGeometry args={[discRadius / 1e3, 64]} />
        <meshBasicMaterial
          color={ROSE}
          transparent
          opacity={surfaceOpacity("placementRadius", ctx, 0.16)}
          depthWrite={false}
          side={THREE.DoubleSide}
        />
      </mesh>
      <Seg id="placementRadius" points={ring} color={ROSE} width={1.5} ctx={ctx} />
      <Dot id="centreRange" at={centre} color={AMBER} radius={radius} ctx={ctx} />

      {/* Beam line from the middle of the arc, depression arc and altitude */}
      <Dot id="centreRange" at={mid} color={AMBER} radius={radius} ctx={ctx} />
      <Seg id="centreRange" points={[mid, centre]} color={AMBER} width={2.5} ctx={ctx} />
      {arc.length > 0 && <Seg id="depression" points={arc} color={GREEN} width={3} ctx={ctx} />}
      <Seg id="altitude" points={[mid, groundMid]} color={VIOLET} dashed width={2} ctx={ctx} />

      {model.targets.map((point, index) => (
        <Fragment key={index}>
          <Dot id="target" at={point} color={ROSE} radius={radius * 0.8} ctx={ctx} />
          <TargetDrop point={point} ctx={ctx} />
        </Fragment>
      ))}
    </>
  );
}

const STRAIGHT_PRESETS: { id: Preset | "fit"; label: string }[] = [
  { id: "three-quarter", label: "3/4 view" },
  { id: "cross-track", label: "Cross-track" },
  { id: "footprint", label: "Footprint" },
  { id: "fit", label: "Fit" },
];

const CURVED_PRESETS: { id: CurvedPreset | "fit"; label: string }[] = [
  { id: "three-quarter", label: "3/4 view" },
  { id: "top", label: "Top" },
  { id: "side", label: "Side" },
  { id: "fit", label: "Fit" },
];

interface SceneFrameProps {
  framing: Framing;
  presets: { id: ViewRequest["preset"]; label: string }[];
  elements: SceneElement[];
  tags: TagSpec[];
  /** Controls and badges over the top-left corner of the canvas. */
  toolbar?: ReactNode;
  /** The 3D content of the canvas. */
  children: (ctx: DrawContext) => ReactNode;
}

/** Canvas, tags, camera presets and legend shared by the straight and the curved figure. */
function SceneFrame({ framing, presets, elements, tags, toolbar, children }: SceneFrameProps) {
  const [highlight, setHighlight] = useState<ElementId | null>(null);
  const [request, setRequest] = useState<ViewRequest>({ preset: "three-quarter", nonce: 0 });
  const labelElements = useRef(new Map<string, HTMLElement>());
  const anchors = useMemo(() => tags.map((tag) => ({ key: tag.id, position: toThree(tag.at) })), [tags]);
  // Only the first framing sets the starting camera; later framing is handled by `Rig`.
  const [initialPosition] = useState(() => framing.view("three-quarter").position);

  const ctx: DrawContext = {
    elements,
    highlight,
    onHover: setHighlight,
    dash: (framing.span / 1e3) * 0.012,
  };

  return (
    <section className="grid overflow-visible rounded-2xl border border-white/10 bg-[var(--color-canvas)] xl:grid-cols-[1fr_320px]">
      <div className="relative isolate h-[640px]">
        <div className="absolute inset-0 overflow-hidden rounded-2xl">
          <Canvas camera={{ fov: 40, near: 0.01, far: 5000, position: initialPosition }} dpr={[1, 2]}>
            <Rig framing={framing} request={request} />
            {children(ctx)}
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

        {toolbar}

        <div className="absolute top-3 right-3 z-40 flex gap-1.5">
          {presets.map(({ id, label }) => (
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
        <SceneLegend elements={elements} highlight={highlight} onHighlight={(id) => ctx.onHover(id)} />
      </div>
    </section>
  );
}

const isStraightPreset = (preset: Preset | CurvedPreset): preset is Preset =>
  preset === "three-quarter" || preset === "cross-track" || preset === "footprint";

interface SceneView3DProps {
  geometry: SceneGeometryOut;
  /** The scene parameters that produced `geometry`. */
  scene: SceneUiParams;
  /** Point targets drawn at their height (on the ground at z = 0). */
  targets: TargetUi[];
}

/** The schematic figure of a straight track: azimuth stretched, small squints enlarged. */
function StraightSceneView({ geometry, scene, targets }: SceneView3DProps) {
  const [azimuthMode, setAzimuthMode] = useState<"auto" | number>("auto");

  const azimuthScale = azimuthMode === "auto" ? autoAzimuthScale(geometry) : azimuthMode;
  const model = useMemo(() => buildModel(geometry, azimuthScale, targets), [geometry, azimuthScale, targets]);
  const elements = useMemo(() => sceneElements(geometry, scene), [geometry, scene]);
  const tags = useMemo(() => sceneTags(model), [model]);
  const framing = useMemo<Framing>(
    () => ({
      span: model.span,
      fitPoints: [model.p1, model.p2, model.target, model.near, model.far, ...model.footprint],
      view: (preset) => presetView(isStraightPreset(preset) ? preset : "three-quarter", model),
    }),
    [model],
  );

  const toolbar = (
    <>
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
    </>
  );

  return (
    <SceneFrame framing={framing} presets={STRAIGHT_PRESETS} elements={elements} tags={tags} toolbar={toolbar}>
      {(ctx) => <GeometryScene model={model} ctx={ctx} />}
    </SceneFrame>
  );
}

/** The true-scale figure of a circular or helical track (R-SCN-64, R-SCN-65, R-SCN-66, R-SCN-67). */
function CurvedSceneView({ track, targets }: { track: SceneTrackOut; targets: TargetUi[] }) {
  const model = useMemo(() => buildCurvedModel(track, targets), [track, targets]);
  const elements = useMemo(() => curvedSceneElements(track), [track]);
  const tags = useMemo(() => curvedTags(model), [model]);
  const framing = useMemo<Framing>(() => {
    const points = curvedFramePoints(model);
    return {
      span: bounds(points).span,
      fitPoints: points,
      view: (preset) => curvedPresetView(preset === "top" || preset === "side" ? preset : "three-quarter", model),
    };
  }, [model]);

  return (
    <SceneFrame framing={framing} presets={CURVED_PRESETS} elements={elements} tags={tags}>
      {(ctx) => <CurvedScene model={model} ctx={ctx} />}
    </SceneFrame>
  );
}

/**
 * Interactive 3D figure of the acquisition geometry. A straight track follows Cumming & Wong
 * Fig. 4.1 and is schematic by default (azimuth stretched, small squints enlarged); a curved track
 * is drawn at true scale. The legend always shows the true values.
 */
export function SceneView3D({ geometry, scene, targets }: SceneView3DProps) {
  return geometry.track ? (
    <CurvedSceneView track={geometry.track} targets={targets} />
  ) : (
    <StraightSceneView geometry={geometry} scene={scene} targets={targets} />
  );
}

// Requirements: R-SCN-38, R-SCN-51, R-SCN-64, R-SCN-65, R-SCN-66, R-SCN-67.
