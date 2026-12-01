/** A point target as offsets from the scene centre, meters, and its strength in each radiometry. */
export interface TargetUi {
  alongTrackM: number;
  crossTrackM: number;
  /** Height z above the ground plane, m, whole metres. */
  heightM: number;
  /** Unitless echo amplitude A0 (normalized radiometry). */
  amplitude: number;
  /** Radar cross section σ in dBsm (radar-equation radiometry). */
  rcsDbsm: number;
}

export const MAX_TARGETS = 16;

export const DEFAULT_RCS_DBSM = 10;

/** Accepted σ: 1e-4 to 1e6 m² (the API takes 0 < σ <= 1e6 m²). */
export const RCS_RANGE_DBSM: [number, number] = [-40, 60];

export function dbsmToSquareMeters(dbsm: number): number {
  return 10 ** (dbsm / 10);
}

export const DEFAULT_TARGETS: TargetUi[] = [
  { alongTrackM: 0, crossTrackM: 0, heightM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM },
];

/**
 * Keeps the stored targets that have three finite numbers and a positive amplitude (at most 16).
 * The RCS is kept when it is finite and inside `RCS_RANGE_DBSM`, otherwise it becomes 10 dBsm (v7 targets have none).
 * The height is kept rounded to whole metres when it is finite with |z| <= 1e4, otherwise it becomes 0 (v9 targets have none; R-TGT-39, R-API-32).
 */
export function parseTargets(stored: unknown): TargetUi[] {
  if (!Array.isArray(stored)) return DEFAULT_TARGETS;
  const targets: TargetUi[] = [];
  for (const item of stored) {
    if (typeof item !== "object" || item === null) continue;
    const { alongTrackM, crossTrackM, heightM, amplitude, rcsDbsm } = item as Record<string, unknown>;
    if (
      typeof alongTrackM === "number" &&
      typeof crossTrackM === "number" &&
      typeof amplitude === "number" &&
      Number.isFinite(alongTrackM) &&
      Number.isFinite(crossTrackM) &&
      Number.isFinite(amplitude) &&
      amplitude > 0
    ) {
      const validRcs =
        typeof rcsDbsm === "number" &&
        Number.isFinite(rcsDbsm) &&
        rcsDbsm >= RCS_RANGE_DBSM[0] &&
        rcsDbsm <= RCS_RANGE_DBSM[1];
      const validHeight = typeof heightM === "number" && Number.isFinite(heightM) && Math.abs(heightM) <= 1e4;
      targets.push({
        alongTrackM,
        crossTrackM,
        heightM: validHeight ? Math.round(heightM) : 0,
        amplitude,
        rcsDbsm: validRcs ? rcsDbsm : DEFAULT_RCS_DBSM,
      });
    }
  }
  return targets.length > 0 ? targets.slice(0, MAX_TARGETS) : DEFAULT_TARGETS;
}
