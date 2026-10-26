/** Recording interval of the platform along track, km; Auto covers every target's azimuth main lobe. */
export interface FlightUi {
  auto: boolean;
  /** Platform along-track position where recording starts. */
  startKm: number;
  /** Where it stops; greater than `startKm`. */
  stopKm: number;
}

/** Auto by default; the manual values cover the default centre target (main lobe -1.479 to 0.433 km). */
export const DEFAULT_FLIGHT: FlightUi = { auto: true, startKm: -1.5, stopKm: 0.5 };

/** Keeps a stored flight with a boolean `auto` and finite km values with stop > start. */
export function parseFlight(stored: unknown): FlightUi {
  if (typeof stored !== "object" || stored === null) return DEFAULT_FLIGHT;
  const { auto, startKm, stopKm } = stored as Record<string, unknown>;
  if (
    typeof auto !== "boolean" ||
    typeof startKm !== "number" ||
    typeof stopKm !== "number" ||
    !Number.isFinite(startKm) ||
    !Number.isFinite(stopKm) ||
    stopKm <= startKm
  ) {
    return DEFAULT_FLIGHT;
  }
  return { auto, startKm, stopKm };
}
