import type { components } from "@/lib/api/schema";
import { toSI } from "@/lib/units";

type Trajectory = components["schemas"]["Trajectory"];

export type TrajectoryKind = "straight" | "circular" | "helical";

/** The trajectory as the UI edits it: meters and degrees. */
export interface TrajectoryUi {
  kind: TrajectoryKind;
  radiusM: number;
  startAngleDeg: number;
  arcSpanDeg: number;
  pitchM: number;
}

export const DEFAULT_TRAJECTORY: TrajectoryUi = {
  kind: "straight",
  radiusM: 300,
  startAngleDeg: 0,
  arcSpanDeg: 360,
  pitchM: 20,
};

/** True for a circular or helical trajectory. */
export function isCurved(t: TrajectoryUi): boolean {
  return t.kind !== "straight";
}

/** Reads a stored trajectory; every missing or invalid field takes its default (docs/theory/curved-trajectories.md eq. (1)). */
export function parseTrajectory(stored: unknown): TrajectoryUi {
  const source = typeof stored === "object" && stored !== null ? (stored as Record<string, unknown>) : {};
  const number = (value: unknown, fallback: number): number =>
    typeof value === "number" && Number.isFinite(value) ? value : fallback;
  const kind = (["straight", "circular", "helical"] as const).find((k) => k === source.kind);
  return {
    kind: kind ?? DEFAULT_TRAJECTORY.kind,
    radiusM: number(source.radiusM, DEFAULT_TRAJECTORY.radiusM),
    startAngleDeg: number(source.startAngleDeg, DEFAULT_TRAJECTORY.startAngleDeg),
    arcSpanDeg: number(source.arcSpanDeg, DEFAULT_TRAJECTORY.arcSpanDeg),
    pitchM: number(source.pitchM, DEFAULT_TRAJECTORY.pitchM),
  };
}

/** The API body in SI (radians); null on a straight track, and no `pitch` unless helical (R-API-29). */
export function toTrajectoryBody(t: TrajectoryUi): Trajectory | null {
  if (t.kind === "straight") return null;
  const body: Trajectory = {
    kind: t.kind,
    radius: t.radiusM,
    start_angle: toSI("angle", t.startAngleDeg),
    arc_span: toSI("angle", t.arcSpanDeg),
  };
  if (t.kind === "helical") body.pitch = t.pitchM;
  return body;
}

export type TrajectoryField = "radiusM" | "startAngleDeg" | "arcSpanDeg" | "pitchM";

/** One message per out-of-bound field of a curved trajectory (bounds of R-RAW-60 in UI units); {} when straight. */
export function trajectoryIssues(t: TrajectoryUi): Partial<Record<TrajectoryField, string>> {
  const issues: Partial<Record<TrajectoryField, string>> = {};
  if (t.kind === "straight") return issues;
  if (!(t.radiusM >= 10 && t.radiusM <= 1e6)) issues.radiusM = "Radius must be 10 m to 1000 km.";
  if (!(t.startAngleDeg >= -360 && t.startAngleDeg <= 360)) issues.startAngleDeg = "Start angle must be −360° to 360°.";
  if (!(t.arcSpanDeg > 0 && t.arcSpanDeg <= 3600)) issues.arcSpanDeg = "Arc span must be above 0° and at most 3600°.";
  if (t.kind === "helical" && !(t.pitchM > 0 && t.pitchM <= 1e4)) issues.pitchM = "Pitch must be above 0 m and at most 10 km.";
  return issues;
}
