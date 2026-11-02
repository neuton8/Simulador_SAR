/** Engineering units shown in the UI and their scale to SI. */
export const UNITS = {
  pulse_duration: { label: "µs", scale: 1e-6 },
  chirp_rate: { label: "MHz/µs", scale: 1e12 },
  sampling_rate: { label: "MHz", scale: 1e6 },
  target_delay: { label: "ns", scale: 1e-9 },
  altitude: { label: "km", scale: 1e3 },
  angle: { label: "°", scale: Math.PI / 180 },
  carrier_frequency: { label: "GHz", scale: 1e9 },
  spacing: { label: "mm", scale: 1e-3 },
  along_track: { label: "km", scale: 1e3 },
  attenuation: { label: "dB/km", scale: 1e-3 },
} as const;

export type UnitKey = keyof typeof UNITS;

export function toSI(key: UnitKey, value: number): number {
  return value * UNITS[key].scale;
}

/** Formats an SI value in a display unit (e.g. `scale = 1e-9` for ns). */
export function formatValue(value: number, scale: number, digits = 4): string {
  return Number((value / scale).toPrecision(digits)).toString();
}

/** A sample count: "2^24" for a power of two, else the number with thousands separators. */
export function formatSamples(n: number): string {
  const exponent = Math.log2(n);
  return Number.isInteger(exponent) && n > 1 ? `2^${exponent}` : n.toLocaleString("en-US");
}

/** A power in W and dBW, e.g. "7.989e-13 W (-121.0 dBW)". */
export function formatWatts(power: number): string {
  return `${power.toExponential(3)} W (${(10 * Math.log10(power)).toFixed(1)} dBW)`;
}

/** Bytes in GiB, one decimal under 10 ("7.0 GiB", "117 GiB"); MiB under 1 GiB. */
export function formatBytes(n: number): string {
  const gib = n / 2 ** 30;
  if (gib < 1) return `${Math.round(n / 2 ** 20)} MiB`;
  return `${gib < 10 ? gib.toFixed(1) : Math.round(gib)} GiB`;
}

/** Phase in radians as a multiple of pi. */
export function formatPhase(radians: number): string {
  return `${(radians / Math.PI).toFixed(3)}π rad`;
}

/** "m:ss" for a duration in seconds (negative clamps to 0:00). */
export function formatClock(seconds: number): string {
  const whole = Math.max(0, Math.floor(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}
