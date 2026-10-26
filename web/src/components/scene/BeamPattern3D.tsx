"use client";

import { CameraControls, Line } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import * as d3 from "d3";
import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import type { AntennaPatternOut } from "@/lib/api/client";
import { LabelProjector, labelRef } from "./ProjectedLabels";

export type PatternScale = "db" | "linear";

/** Lowest level of the dB surface: it is clipped here so the main lobe fills the plot. */
const FLOOR_DB = -40;

const DEG = 180 / Math.PI;

/** Height of the surface at a pattern weight w in [0, 1], in [0, 1]. */
function height(weight: number, scale: PatternScale): number {
  if (scale === "linear") return weight;
  if (weight <= 0) return 0;
  return Math.min(1, Math.max(0, (20 * Math.log10(weight) - FLOOR_DB) / -FLOOR_DB));
}

/** Surface mesh data: u = θaz / (1.5 θs,az) along x, v = θel / (1.5 θs,el) along −z, height up. */
function buildSurface(pattern: AntennaPatternOut, scale: PatternScale): THREE.BufferGeometry {
  const rows = pattern.elevation_angles.length;
  const columns = pattern.azimuth_angles.length;
  const positions = new Float32Array(rows * columns * 3);
  const colors = new Float32Array(rows * columns * 3);
  const color = new THREE.Color();
  for (let i = 0; i < rows; i += 1) {
    for (let j = 0; j < columns; j += 1) {
      const h = height(pattern.pattern[i][j], scale);
      const index = (i * columns + j) * 3;
      positions[index] = pattern.azimuth_angles[j] / (1.5 * pattern.azimuth_support);
      positions[index + 1] = h;
      positions[index + 2] = -pattern.elevation_angles[i] / (1.5 * pattern.elevation_support);
      color.set(d3.interpolateInferno(h));
      colors[index] = color.r;
      colors[index + 1] = color.g;
      colors[index + 2] = color.b;
    }
  }
  const indices: number[] = [];
  for (let i = 0; i < rows - 1; i += 1) {
    for (let j = 0; j < columns - 1; j += 1) {
      const a = i * columns + j;
      const b = a + 1;
      const c = a + columns;
      const d = c + 1;
      indices.push(a, c, b, b, c, d);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute("color", new THREE.BufferAttribute(colors, 3));
  geometry.setIndex(indices);
  return geometry;
}

const LABEL = "pointer-events-none whitespace-nowrap text-[10px] text-[#8b97ab]";
const TITLE = "pointer-events-none whitespace-nowrap text-[11px] font-semibold text-slate-200";

interface SurfaceLabel {
  key: string;
  position: [number, number, number];
  text: string;
  title: boolean;
}

/** Tick, level and axis labels of the surface, in world coordinates. */
function surfaceLabels(pattern: AntennaPatternOut, scale: PatternScale): SurfaceLabel[] {
  const azimuthTicks = [-1, -2 / 3, 0, 2 / 3, 1];
  const elevationTicks = [-1, -2 / 3, 0, 2 / 3, 1];
  const levels =
    scale === "db"
      ? [0, -10, -20, -30, -40].map((db) => ({ h: (db - FLOOR_DB) / -FLOOR_DB, text: `${db} dB` }))
      : [0, 0.5, 1].map((h) => ({ h, text: h.toString() }));
  return [
    ...azimuthTicks.map((u) => ({
      key: `az${u}`,
      position: [u, 0, 1.22] as [number, number, number],
      text: `${(u * 1.5 * pattern.azimuth_support * DEG).toFixed(2)}°`,
      title: false,
    })),
    ...elevationTicks.map((v) => ({
      key: `el${v}`,
      position: [-1.28, 0, -v] as [number, number, number],
      text: `${(v * 1.5 * pattern.elevation_support * DEG).toFixed(2)}°`,
      title: false,
    })),
    ...levels.map(({ h, text }) => ({
      key: `level${text}`,
      position: [-1.08, h, 1.2] as [number, number, number],
      text,
      title: false,
    })),
    { key: "azimuth", position: [0, 0, 1.42], text: "θaz (azimuth angle)", title: true },
    { key: "elevation", position: [-1.62, 0, 0], text: "θel", title: true },
    { key: "weight", position: [-1.08, 1.12, 1.08], text: scale === "db" ? "w (dB)" : "w", title: true },
  ];
}

function Surface({ pattern, scale }: { pattern: AntennaPatternOut; scale: PatternScale }) {
  const geometry = useMemo(() => buildSurface(pattern, scale), [pattern, scale]);
  useEffect(() => () => geometry.dispose(), [geometry]);

  return (
    <>
      <mesh geometry={geometry}>
        <meshBasicMaterial vertexColors side={THREE.DoubleSide} />
      </mesh>
      <mesh geometry={geometry}>
        <meshBasicMaterial color="#ffffff" wireframe transparent opacity={0.1} />
      </mesh>

      {/* Base axes: azimuth along the front edge, elevation along the left edge */}
      <Line points={[[-1, 0, 1.08], [1, 0, 1.08]]} color="#64748b" lineWidth={1} />
      <Line points={[[-1.08, 0, 1], [-1.08, 0, -1]]} color="#64748b" lineWidth={1} />
      <Line points={[[-1.08, 0, 1.08], [-1.08, 1, 1.08]]} color="#64748b" lineWidth={1} />
    </>
  );
}

/** Rotatable 3D surface of the two-way beam pattern w(θaz, θel), the weight applied to the echo. */
export function BeamPattern3D({ pattern, scale }: { pattern: AntennaPatternOut; scale: PatternScale }) {
  const labels = useMemo(() => surfaceLabels(pattern, scale), [pattern, scale]);
  const elements = useRef(new Map<string, HTMLElement>());
  return (
    <div className="relative h-[360px] overflow-hidden rounded-xl border border-white/10 bg-[var(--color-canvas)]">
      <Canvas camera={{ fov: 40, near: 0.05, far: 100, position: [2.6, 1.9, 2.8] }} dpr={[1, 2]}>
        <CameraControls makeDefault minDistance={1.2} maxDistance={12} />
        <Surface pattern={pattern} scale={scale} />
        <LabelProjector anchors={labels} elements={elements} />
      </Canvas>
      <div className="pointer-events-none absolute inset-0">
        {labels.map(({ key, text, title }) => (
          <span
            key={key}
            ref={labelRef(elements, key)}
            className={`invisible absolute top-0 left-0 ${title ? TITLE : LABEL}`}
          >
            {text}
          </span>
        ))}
      </div>
      <p className="pointer-events-none absolute bottom-2 left-3 text-[11px] text-[var(--color-muted)]">
        Drag to rotate · scroll to zoom
      </p>
    </div>
  );
}
