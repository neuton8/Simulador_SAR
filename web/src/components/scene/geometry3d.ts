import type { SceneGeometryOut } from "@/lib/api/client";

/** A point in the SAR frame, meters: x azimuth, y ground range, z up, ground at z = 0. */
export type Vec3 = [number, number, number];

/** Three.js position in km, Y up. The mapping (x, y, z) -> (x, z, -y) keeps the frame right-handed. */
export function toThree([x, y, z]: Vec3): Vec3 {
  return [x / 1e3, z / 1e3, -y / 1e3];
}

export const add = (a: Vec3, b: Vec3): Vec3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a: Vec3, b: Vec3): Vec3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const scale = (a: Vec3, k: number): Vec3 => [a[0] * k, a[1] * k, a[2] * k];
export const lerp = (a: Vec3, b: Vec3, t: number): Vec3 => add(a, scale(sub(b, a), t));
export const length = (a: Vec3): number => Math.hypot(a[0], a[1], a[2]);

const dot = (a: Vec3, b: Vec3): number => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

/** Centre and largest extent of a set of points. */
export function bounds(points: Vec3[]): { center: Vec3; span: number; min: Vec3; max: Vec3 } {
  const min: Vec3 = [Infinity, Infinity, Infinity];
  const max: Vec3 = [-Infinity, -Infinity, -Infinity];
  for (const point of points) {
    for (let axis = 0; axis < 3; axis += 1) {
      min[axis] = Math.min(min[axis], point[axis]);
      max[axis] = Math.max(max[axis], point[axis]);
    }
  }
  const center = scale(add(min, max), 0.5);
  const span = Math.max(max[0] - min[0], max[1] - min[1], max[2] - min[2], 1);
  return { center, span, min, max };
}

/** Points of an arc of the given radius around `center`, between two directions (slerp). */
export function arcPoints(center: Vec3, from: Vec3, to: Vec3, radius: number, segments = 32): Vec3[] {
  const a = scale(from, 1 / length(from));
  const b = scale(to, 1 / length(to));
  const omega = Math.acos(Math.min(1, Math.max(-1, dot(a, b))));
  const points: Vec3[] = [];
  for (let i = 0; i <= segments; i += 1) {
    const t = i / segments;
    const direction: Vec3 =
      omega < 1e-9
        ? a
        : add(scale(a, Math.sin((1 - t) * omega) / Math.sin(omega)), scale(b, Math.sin(t * omega) / Math.sin(omega)));
    points.push(add(center, scale(direction, radius)));
  }
  return points;
}

/** The geometry of one scene reshaped for drawing; all points are in the SAR frame (m). */
export interface SceneModel {
  p1: Vec3;
  p2: Vec3;
  nadir1: Vec3;
  nadir2: Vec3;
  target: Vec3;
  apertureStart: Vec3;
  apertureEnd: Vec3;
  footprint: Vec3[];
  footprintCenter: Vec3;
  footprintSpan: number;
  near: Vec3;
  far: Vec3;
  /** Centre and largest extent of everything drawn. */
  center: Vec3;
  span: number;
}

const vec = (values: number[]): Vec3 => [values[0], values[1], values[2]];

export function buildModel(g: SceneGeometryOut): SceneModel {
  const footprint = g.footprint_x.map((x, i): Vec3 => [x, g.footprint_y[i], 0]);
  const near: Vec3 = [0, g.near_ground_range, 0];
  const far: Vec3 = [0, g.far_ground_range, 0];
  const p1 = vec(g.p1);
  const p2 = vec(g.p2);
  const apertureStart = vec(g.aperture_start);
  const apertureEnd = vec(g.aperture_end);
  const ground = bounds(footprint);
  const all = bounds([
    p1,
    p2,
    vec(g.target),
    apertureStart,
    apertureEnd,
    near,
    far,
    [0, 0, 0],
    ...footprint,
  ]);
  return {
    p1,
    p2,
    nadir1: vec(g.nadir_p1),
    nadir2: vec(g.nadir_p2),
    target: vec(g.target),
    apertureStart,
    apertureEnd,
    footprint,
    footprintCenter: ground.center,
    footprintSpan: ground.span,
    near,
    far,
    center: all.center,
    span: all.span,
  };
}

export type Preset = "three-quarter" | "cross-track" | "footprint";

/** Camera position and look-at target, in Three.js coordinates (km), for a preset view. */
export function presetView(preset: Preset, model: SceneModel): { position: Vec3; target: Vec3 } {
  const { center, span, footprintCenter, footprintSpan } = model;
  switch (preset) {
    case "three-quarter":
      // Like Cumming & Wong Fig. 4.1: from behind the track, on the nadir side, above the ground.
      return { position: toThree(add(center, scale([-1.1, -0.9, 0.8], span))), target: toThree(center) };
    case "cross-track":
      return { position: toThree(add(center, scale([-2, 0, 0.3], span))), target: toThree(center) };
    case "footprint":
      return {
        position: toThree(add(footprintCenter, scale([-0.1, -0.25, 1], 1.5 * footprintSpan))),
        target: toThree(footprintCenter),
      };
  }
}
