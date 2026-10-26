/** Engineering units shown in the UI and their scale to SI. */
export const UNITS = {
  pulse_duration: { label: "µs", scale: 1e-6 },
  chirp_rate: { label: "MHz/µs", scale: 1e12 },
  sampling_rate: { label: "MHz", scale: 1e6 },
  target_delay: { label: "ns", scale: 1e-9 },
  altitude: { label: "km", scale: 1e3 },
  angle: { label: "°", scale: Math.PI / 180 },
  carrier_frequency: { label: "GHz", scale: 1e9 },
  along_track: { label: "km", scale: 1e3 },
} as const;

export type UnitKey = keyof typeof UNITS;

export function toSI(key: UnitKey, value: number): number {
  return value * UNITS[key].scale;
}

/** Formats an SI value in a display unit (e.g. `scale = 1e-9` for ns). */
export function formatValue(value: number, scale: number, digits = 4): string {
  return Number((value / scale).toPrecision(digits)).toString();
}

/** Phase in radians as a multiple of pi. */
export function formatPhase(radians: number): string {
  return `${(radians / Math.PI).toFixed(3)}π rad`;
}
