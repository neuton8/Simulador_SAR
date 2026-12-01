import type { SceneGeometryOut } from "@/lib/api/client";
import type { TargetUi } from "@/lib/scenario/targets";
import { targetPoint, type CurvedModel } from "@/lib/scene/curvedModel";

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

/** The geometry of one scene reshaped for drawing; points are in the SAR frame (m), stretched in x. */
export interface SceneModel {
  p1: Vec3;
  p2: Vec3;
  nadir1: Vec3;
  nadir2: Vec3;
  target: Vec3;
  /** Point targets placed by the user, at their height (z = 0 on the ground). */
  targets: Vec3[];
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
  /** True when the drawing is not to scale (azimuth stretch or minimum visual squint). */
  exaggerated: boolean;
}

/** Smallest squint drawn on screen when the squint is not zero (drawing only). */
export const MIN_VISUAL_SQUINT = (6 * Math.PI) / 180;

/** Azimuth stretch that makes the footprint as wide in azimuth as it is in ground range. */
export function autoAzimuthScale(g: SceneGeometryOut): number {
  const ratio = Math.round(g.ground_swath / g.real_aperture_resolution);
  return Math.min(50, Math.max(1, ratio));
}

const vec = (values: number[]): Vec3 => [values[0], values[1], values[2]];

/**
 * Drawing model. The x (azimuth) axis is stretched by `azimuthScale`; a nonzero squint that would
 * still look smaller than `MIN_VISUAL_SQUINT` moves P1 (and its nadir and aperture) further back.
 * Values shown to the user always come from `g`, never from this model.
 */
export function buildModel(g: SceneGeometryOut, azimuthScale = 1, targets: TargetUi[] = []): SceneModel {
  const stretch = ([x, y, z]: Vec3): Vec3 => [x * azimuthScale, y, z];
  const p1True = vec(g.p1);
  let squintBoost = 1;
  const p1x = Math.abs(p1True[0]) * azimuthScale;
  if (p1x > 0 && Math.atan(p1x / g.closest_range) < MIN_VISUAL_SQUINT) {
    squintBoost = (g.closest_range * Math.tan(MIN_VISUAL_SQUINT)) / p1x;
  }
  // P1 moves by the boost; the aperture keeps its stretched length around it.
  const p1 = stretch(p1True);
  p1[0] *= squintBoost;
  const aroundP1 = (point: Vec3): Vec3 => {
    const stretched = stretch(point);
    return [p1[0] + (stretched[0] - p1True[0] * azimuthScale), stretched[1], stretched[2]];
  };

  const footprint = g.footprint_x.map((x, i): Vec3 => stretch([x, g.footprint_y[i], 0]));
  const near: Vec3 = [0, g.near_ground_range, 0];
  const far: Vec3 = [0, g.far_ground_range, 0];
  const p2 = stretch(vec(g.p2));
  const apertureStart = aroundP1(vec(g.aperture_start));
  const apertureEnd = aroundP1(vec(g.aperture_end));
  const target = stretch(vec(g.target));
  const targetPoints = targets.map((t): Vec3 => stretch(targetPoint(t, g.ground_range)));
  const ground = bounds(footprint);
  const all = bounds([
    p1,
    p2,
    target,
    apertureStart,
    apertureEnd,
    near,
    far,
    [0, 0, 0],
    ...footprint,
    ...targetPoints,
  ]);
  return {
    p1,
    p2,
    nadir1: [p1[0], p1[1], 0],
    nadir2: stretch(vec(g.nadir_p2)),
    target,
    targets: targetPoints,
    apertureStart,
    apertureEnd,
    footprint,
    footprintCenter: ground.center,
    footprintSpan: ground.span,
    near,
    far,
    center: all.center,
    span: all.span,
    exaggerated: azimuthScale !== 1 || squintBoost !== 1,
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

/** Camera views of the curved scene (R-SCN-67). */
export type CurvedPreset = "three-quarter" | "top" | "side";

/** Points that frame the curved scene: the track, the scene centre, the targets and the placement disc. */
export function curvedFramePoints(model: CurvedModel): Vec3[] {
  const [cx, cy] = model.centre;
  const r = model.discRadius;
  return [
    ...model.track,
    ...model.groundTrack,
    model.centre,
    ...model.targets,
    [cx - r, cy, 0],
    [cx + r, cy, 0],
    [cx, cy - r, 0],
    [cx, cy + r, 0],
  ];
}

/** Camera position and look-at target, in Three.js coordinates (km), for a view of the curved scene. */
export function curvedPresetView(preset: CurvedPreset, model: CurvedModel): { position: Vec3; target: Vec3 } {
  const { center, span } = bounds(curvedFramePoints(model));
  switch (preset) {
    case "three-quarter":
      return { position: toThree(add(center, scale([-1.1, -0.9, 0.8], span))), target: toThree(center) };
    case "top":
      // Looking down z; the tiny offset in -y keeps +y up on the screen.
      return { position: toThree(add(center, scale([0, -1e-3, 1.7], span))), target: toThree(center) };
    case "side":
      // Looking along +x; y runs across the screen and z up.
      return { position: toThree(add(center, scale([-1.7, 0, 0], span))), target: toThree(center) };
  }
}
