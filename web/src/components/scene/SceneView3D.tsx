"use client";

import { CameraControls, Grid, Html, Line } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import {
  useEffect,
  useMemo,
  useRef,
  useState,
  type ComponentRef,
  type ReactNode,
  type RefObject,
} from "react";
import * as THREE from "three";
import { EquationButton } from "@/components/equation/EquationButton";
import type { PrimitiveOut, SceneGeometryOut } from "@/lib/api/client";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import {
  arcPoints,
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

const SKY = "#38bdf8";
const VIOLET = "#a78bfa";
const GREEN = "#34d399";
const AMBER = "#fbbf24";
const ROSE = "#f472b6";
const SLATE = "#94a3b8";

const km = (meters: number, digits = 2) => `${(meters / 1e3).toFixed(digits)} km`;
const m = (meters: number, digits = 1) => `${meters.toFixed(digits)} m`;
const deg = (radians: number, digits = 2) => `${((radians * 180) / Math.PI).toFixed(digits)}°`;

interface LabelContext {
  /** The label content renders in a separate React root, so the catalog is passed explicitly. */
  catalog: Map<string, PrimitiveOut> | null;
  portal: RefObject<HTMLDivElement | null>;
}

interface TagProps {
  at: Vec3;
  color: string;
  ctx: LabelContext;
  primitives: string[];
  title: string;
  children: ReactNode;
  /** Pixel offset of the chip from its anchor, to keep overlapping labels apart. */
  dx?: number;
  dy?: number;
}

/** Label chip anchored to a 3D point, with the "?" button that opens its equations. */
function Tag({ at, color, ctx, primitives, title, children, dx = 0, dy = 0 }: TagProps) {
  return (
    <Html
      position={toThree(at)}
      center
      zIndexRange={[30, 0]}
      portal={ctx.portal as RefObject<HTMLElement>}
    >
      <div
        style={{ transform: `translate(${dx}px, ${dy}px)`, borderColor: color }}
        className="pointer-events-auto flex items-center gap-1.5 rounded-full border bg-[#080b12]/85 py-0.5 pr-1 pl-2 text-[11px] whitespace-nowrap backdrop-blur-sm"
      >
        <span>{children}</span>
        <EquationButton primitives={primitives} title={title} catalog={ctx.catalog} compact />
      </div>
    </Html>
  );
}

function Seg({
  points,
  color,
  width = 1.5,
  dashed = false,
  unit,
}: {
  points: Vec3[];
  color: string;
  width?: number;
  dashed?: boolean;
  /** Dash length in km. */
  unit: number;
}) {
  return (
    <Line
      points={points.map(toThree)}
      color={color}
      lineWidth={width}
      dashed={dashed}
      dashSize={unit}
      gapSize={unit * 0.7}
    />
  );
}

function Dot({ at, color, radius }: { at: Vec3; color: string; radius: number }) {
  return (
    <mesh position={toThree(at)}>
      <sphereGeometry args={[radius, 16, 16]} />
      <meshBasicMaterial color={color} />
    </mesh>
  );
}

/** Translucent triangle fan from an apex over a closed ring of points. */
function Fan({ apex, ring, color, opacity }: { apex: Vec3; ring: Vec3[]; color: string; opacity: number }) {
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
    <mesh geometry={geometry}>
      <meshBasicMaterial color={color} transparent opacity={opacity} depthWrite={false} side={THREE.DoubleSide} />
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

interface GeometrySceneProps {
  model: SceneModel;
  g: SceneGeometryOut;
  scene: SceneUiParams;
  ctx: LabelContext;
}

/** Everything drawn in the 3D view; positions are in the SAR frame (m) and drawn to scale. */
function GeometryScene({ model, g, scene, ctx }: GeometrySceneProps) {
  const { p1, p2, nadir1, nadir2, target, footprint, near, far } = model;
  const spanKm = model.span / 1e3;
  const radius = spanKm * 0.006;
  const dash = spanKm * 0.012;
  const step = 10 ** Math.floor(Math.log10(Math.max(spanKm / 10, 1e-3)));

  const pathHalf = Math.max(model.span * 0.25, Math.abs(p1[0]) * 1.5, 1000);
  const pathStart = (z: number): Vec3 => [-pathHalf, 0, z];
  const pathEnd = (z: number): Vec3 => [pathHalf, 0, z];
  const altitude = p2[2];

  const toTarget1 = sub(target, p1);
  const toTarget2 = sub(target, p2);
  const squintArc = arcPoints(p1, [0, target[1] - p1[1], target[2] - p1[2]], toTarget1, 0.6 * length(toTarget1));
  const lookArc = arcPoints(p2, [0, 0, -1], toTarget2, 0.4 * length(toTarget2));

  const n = footprint.length;
  const edgeIndices = [0, n / 4, n / 2, (3 * n) / 4];
  const footprintLoop = [...footprint, footprint[0]];
  const azimuthLeft = footprint[0];
  const azimuthRight = footprint[n / 2];
  const centerAbove = (z: number): Vec3 => [model.footprintCenter[0], model.footprintCenter[1], z];

  const fits = g.swath_samples <= g.max_samples;
  const badge = (ok: boolean, text: string) => (
    <span
      className={`ml-1 rounded-full px-1.5 py-px text-[10px] ${ok ? "bg-emerald-400/15 text-emerald-300" : "bg-red-400/15 text-red-300"}`}
    >
      {text}
    </span>
  );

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
      <Seg points={[pathStart(altitude), pathEnd(altitude)]} color={SKY} width={2} unit={dash} />
      <mesh position={toThree(pathEnd(altitude))} rotation={[0, 0, -Math.PI / 2]}>
        <coneGeometry args={[radius * 1.6, radius * 5, 16]} />
        <meshBasicMaterial color={SKY} />
      </mesh>
      <Seg points={[pathStart(0), pathEnd(0)]} color={SLATE} unit={dash} />
      <Tag at={pathEnd(altitude)} color={SKY} ctx={ctx} primitives={["platform_position"]} title="Sensor path" dy={-16}>
        Sensor path · V<sub>r</sub> = {scene.velocityMps} m/s
      </Tag>
      <Tag at={pathEnd(0)} color={SLATE} ctx={ctx} primitives={["nadir_point"]} title="Radar track" dy={-16}>
        Radar track
      </Tag>

      {/* Platform positions */}
      <Dot at={p1} color={VIOLET} radius={radius} />
      <Dot at={p2} color={GREEN} radius={radius} />
      <Tag at={p1} color={VIOLET} ctx={ctx} primitives={["beam_center_crossing_time", "platform_position"]} title="P1" dx={-48} dy={-14}>
        P1 · η<sub>c</sub> = {g.beam_center_time.toFixed(3)} s
      </Tag>
      <Tag at={p2} color={GREEN} ctx={ctx} primitives={["platform_position", "closest_approach_range"]} title="P2" dx={44} dy={-14}>
        P2 · closest approach
      </Tag>

      {/* Nadir lines and altitude */}
      <Seg points={[p1, nadir1]} color={SLATE} dashed unit={dash} />
      <Seg points={[p2, nadir2]} color={SLATE} dashed unit={dash} />
      <Tag at={lerp(p2, nadir2, 0.5)} color={SLATE} ctx={ctx} primitives={["nadir_point"]} title="Nadir" dx={-40}>
        Nadir · H = {km(altitude, 1)}
      </Tag>

      {/* Slant ranges */}
      <Seg points={[p1, target]} color={VIOLET} dashed unit={dash} />
      <Seg points={[p2, target]} color={GREEN} width={2} unit={dash} />
      <Tag at={lerp(p1, target, 0.55)} color={VIOLET} ctx={ctx} primitives={["beam_center_range", "range_equation"]} title="Slant range R" dy={-14}>
        R(η<sub>c</sub>) = {km(g.beam_center_range)}
      </Tag>
      <Tag at={lerp(p2, target, 0.4)} color={GREEN} ctx={ctx} primitives={["closest_approach_range"]} title="Closest-approach range R0" dy={14}>
        R<sub>0</sub> = {km(g.closest_range)}
      </Tag>

      {/* Angles */}
      <Seg points={squintArc} color={VIOLET} width={2} unit={dash} />
      <Tag at={squintArc[16]} color={VIOLET} ctx={ctx} primitives={["beam_center_range", "beam_center_crossing_time"]} title="Squint angle" dx={36} dy={-14}>
        θ<sub>r,c</sub> = {scene.squintDeg.toFixed(2)}°
      </Tag>
      <Seg points={lookArc} color={GREEN} width={2} unit={dash} />
      <Tag at={lookArc[16]} color={GREEN} ctx={ctx} primitives={["closest_approach_range", "ground_range"]} title="Look angle" dx={-40}>
        θ<sub>l</sub> = {scene.lookAngleDeg.toFixed(2)}°
      </Tag>

      {/* Zero-Doppler plane */}
      <mesh position={toThree([0, far[1] / 2, altitude / 2])} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[far[1] / 1e3, altitude / 1e3]} />
        <meshBasicMaterial color={GREEN} transparent opacity={0.06} depthWrite={false} side={THREE.DoubleSide} />
      </mesh>
      <Seg
        points={[[0, 0, 0], [0, far[1], 0], [0, far[1], altitude], [0, 0, altitude], [0, 0, 0]]}
        color={GREEN}
        unit={dash}
      />
      <Tag at={[0, far[1], altitude]} color={GREEN} ctx={ctx} primitives={["doppler_centroid"]} title="Plane of zero Doppler" dx={-70}>
        Plane of zero Doppler
      </Tag>

      {/* Ground range and along-track offset */}
      <Seg points={[nadir2, target]} color={GREEN} width={2} unit={dash} />
      <Tag at={lerp(nadir2, target, 0.5)} color={GREEN} ctx={ctx} primitives={["ground_range"]} title="Ground range G" dy={14}>
        G = {km(g.ground_range)}
      </Tag>
      <Seg points={[nadir1, nadir2]} color={VIOLET} width={2} unit={dash} />
      <Tag at={lerp(nadir1, nadir2, 0.5)} color={VIOLET} ctx={ctx} primitives={["beam_center_crossing_time"]} title="Along-track offset X" dx={-36} dy={14}>
        X = {m(Math.abs(p1[0]), 0)}
      </Tag>

      {/* Beam */}
      <Fan apex={p1} ring={footprint} color={AMBER} opacity={0.06} />
      {edgeIndices.map((i) => (
        <Seg key={i} points={[p1, footprint[i]]} color={AMBER} unit={dash} />
      ))}
      <Tag at={lerp(p1, footprint[n / 4], 0.5)} color={AMBER} ctx={ctx} primitives={["beamwidth", "beam_edge_angles"]} title="Beam" dx={50}>
        θ<sub>az</sub> = {deg(g.azimuth_beamwidth)}, θ<sub>el</sub> = {deg(g.elevation_beamwidth)}
      </Tag>

      {/* Footprint */}
      <Fan apex={model.footprintCenter} ring={footprint} color={AMBER} opacity={0.18} />
      <Seg points={footprintLoop} color={AMBER} width={2} unit={dash} />
      <Tag at={footprint[(3 * n) / 4]} color={AMBER} ctx={ctx} primitives={["footprint_boundary"]} title="Beam footprint" dx={-56}>
        Beam footprint
      </Tag>
      <Seg points={[azimuthLeft, azimuthRight]} color={AMBER} unit={dash} />
      <Tag at={lerp(azimuthLeft, azimuthRight, 0.5)} color={AMBER} ctx={ctx} primitives={["real_aperture_resolution"]} title="Azimuth footprint" dy={-16}>
        Azimuth footprint {m(g.real_aperture_resolution, 0)}
      </Tag>

      {/* Near and far edges, swath */}
      <Dot at={near} color={AMBER} radius={radius} />
      <Dot at={far} color={AMBER} radius={radius} />
      <Seg points={[near, far]} color={AMBER} width={3} unit={dash} />
      <Tag at={near} color={AMBER} ctx={ctx} primitives={["beam_edge_angles", "ground_range", "beam_center_range"]} title="Near edge" dx={-60}>
        Near · G {km(g.near_ground_range)} · R {km(g.near_beam_center_range)}
      </Tag>
      <Tag at={far} color={AMBER} ctx={ctx} primitives={["beam_edge_angles", "ground_range", "beam_center_range"]} title="Far edge" dx={-60}>
        Far · G {km(g.far_ground_range)} · R {km(g.far_beam_center_range)}
      </Tag>
      <Tag at={lerp(near, far, 0.8)} color={AMBER} ctx={ctx} primitives={["swath_width"]} title="Swath" dx={64}>
        Swath · ground {km(g.ground_swath)} · slant {km(g.slant_swath)}
      </Tag>

      {/* Range samples and resolutions of the footprint */}
      <Seg points={[centerAbove(0), centerAbove(model.span * 0.16)]} color={SLATE} dashed unit={dash} />
      <Tag
        at={centerAbove(model.span * 0.16)}
        color={AMBER}
        ctx={ctx}
        primitives={["receive_window", "samples_in_window", "swath_samples", "echo_duration"]}
        title="Range samples"
      >
        Range samples {g.swath_samples} needed / {g.max_samples} in window
        {badge(fits, fits ? "fits" : "exceeds")}
      </Tag>
      <Tag
        at={centerAbove(model.span * 0.1)}
        color={ROSE}
        ctx={ctx}
        primitives={["slant_range_resolution", "ground_range_resolution", "azimuth_resolution"]}
        title="Resolutions"
      >
        ρ<sub>r</sub> {m(g.slant_resolution, 2)} · ρ<sub>g</sub> {m(g.ground_resolution_far, 2)}–{m(g.ground_resolution_near, 2)} ·
        ρ<sub>a</sub> {m(g.azimuth_resolution, 2)}
      </Tag>

      {/* Synthetic aperture and target */}
      <Seg points={[model.apertureStart, model.apertureEnd]} color="#ffffff" width={4} unit={dash} />
      <Tag
        at={lerp(model.apertureStart, model.apertureEnd, 0.5)}
        color="#ffffff"
        ctx={ctx}
        primitives={["synthetic_aperture_length", "exposure_time"]}
        title="Synthetic aperture"
        dy={-18}
      >
        L<sub>s</sub> = {m(g.synthetic_aperture)} · T<sub>a</sub> = {g.exposure_time.toFixed(3)} s
      </Tag>
      <Dot at={target} color={ROSE} radius={radius * 1.4} />
      <Tag at={target} color={ROSE} ctx={ctx} primitives={["ground_range"]} title="Target" dy={16}>
        Target
      </Tag>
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
  catalog: Map<string, PrimitiveOut> | null;
}

/** Interactive, true-scale 3D figure of the acquisition geometry (Cumming & Wong Fig. 4.1). */
export function SceneView3D({ geometry, scene, catalog }: SceneView3DProps) {
  const model = useMemo(() => buildModel(geometry), [geometry]);
  const portal = useRef<HTMLDivElement>(null);
  const [request, setRequest] = useState<ViewRequest>({ preset: "three-quarter", nonce: 0 });
  // Only the first model sets the starting camera; later framing is handled by `Rig`.
  const [initialPosition] = useState(() => presetView("three-quarter", model).position);
  const ctx = useMemo(() => ({ catalog, portal }), [catalog]);

  return (
    <section className="relative isolate h-[640px] rounded-2xl border border-white/10 bg-[var(--color-canvas)]">
      <div className="absolute inset-0 overflow-hidden rounded-2xl">
        <Canvas camera={{ fov: 40, near: 0.01, far: 5000, position: initialPosition }} dpr={[1, 2]}>
          <Rig model={model} request={request} />
          <GeometryScene model={model} g={geometry} scene={scene} ctx={ctx} />
        </Canvas>
      </div>
      <div ref={portal} className="pointer-events-none absolute inset-0" />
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
        Drag to rotate · scroll to zoom · right-drag to pan · drawn to scale
      </p>
    </section>
  );
}
