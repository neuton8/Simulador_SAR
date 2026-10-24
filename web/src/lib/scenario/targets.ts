/** A point target as offsets from the scene centre (0, G), meters, and its echo amplitude. */
export interface TargetUi {
  alongTrackM: number;
  crossTrackM: number;
  amplitude: number;
}

export const MAX_TARGETS = 16;

export const DEFAULT_TARGETS: TargetUi[] = [{ alongTrackM: 0, crossTrackM: 0, amplitude: 1 }];

/** Keeps the stored targets that have three finite numbers and a positive amplitude (at most 16). */
export function parseTargets(stored: unknown): TargetUi[] {
  if (!Array.isArray(stored)) return DEFAULT_TARGETS;
  const targets: TargetUi[] = [];
  for (const item of stored) {
    if (typeof item !== "object" || item === null) continue;
    const { alongTrackM, crossTrackM, amplitude } = item as Record<string, unknown>;
    if (
      typeof alongTrackM === "number" &&
      typeof crossTrackM === "number" &&
      typeof amplitude === "number" &&
      Number.isFinite(alongTrackM) &&
      Number.isFinite(crossTrackM) &&
      Number.isFinite(amplitude) &&
      amplitude > 0
    ) {
      targets.push({ alongTrackM, crossTrackM, amplitude });
    }
  }
  return targets.length > 0 ? targets.slice(0, MAX_TARGETS) : DEFAULT_TARGETS;
}
