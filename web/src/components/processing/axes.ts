import type { AxisOut, ChipAxisOut } from "@/lib/api/client";
import type { components } from "@/lib/api/schema";

export type GroundGridOut = components["schemas"]["GroundGridOut"];

export const SPEED_OF_LIGHT = 299_792_458; // m/s, as api/src/sar_sim/core/constants.py

/** Displayed-unit scale and label: range time → slant range R = cτ/2 (m), range frequency → MHz,
 *  slow time → azimuth position x = V_r η (m), Doppler → Hz. */
export function axisScale(
  axis: AxisOut,
  kind: "range" | "azimuth",
  velocity: number,
): { scale: number; label: string } {
  if (axis.domain === "ground") return { scale: 1, label: groundAxisLabel(kind) };
  if (kind === "range") {
    return axis.domain === "time"
      ? { scale: SPEED_OF_LIGHT / 2, label: "Slant range R (m)" }
      : { scale: 1e-6, label: "Range frequency f_τ (MHz)" };
  }
  return axis.domain === "time"
    ? { scale: velocity, label: "Azimuth position x = V_r η (m)" }
    : { scale: 1, label: "Doppler frequency f_η (Hz)" };
}

/** Axis label of a ground image: range → "Ground range u (m)", azimuth → "Cross-range v (m)" (R-PRC-85). */
export function groundAxisLabel(kind: "range" | "azimuth"): string {
  return kind === "range" ? "Ground range u (m)" : "Cross-range v (m)";
}

/** Header of a ground view, "φ_c = …°, Δφ_s = …°, z_f = … m"; the Δφ_s part only on a curved track (R-PRC-85). */
export function groundHeader(grid: GroundGridOut): string {
  const toDegrees = 180 / Math.PI;
  const parts = [`φ_c = ${signed(grid.angle * toDegrees, 1)}°`];
  if (grid.span !== null) parts.push(`Δφ_s = ${signed(grid.span * toDegrees, 1)}°`);
  parts.push(`z_f = ${signed(grid.focus_height, 2)} m`);
  return parts.join(", ");
}

/** `value` with `digits` decimals and a true minus sign; a negative that rounds to zero shows as 0. */
function signed(value: number, digits: number): string {
  const text = value.toFixed(digits);
  return Number(text) === 0 ? (0).toFixed(digits) : text.replace("-", "−");
}

/** Displayed domain of samples [k0, k1) (the whole axis by default). */
export function axisDisplay(
  axis: AxisOut,
  kind: "range" | "azimuth",
  velocity: number,
  window?: [number, number],
): { domain: [number, number]; label: string } {
  const { scale, label } = axisScale(axis, kind, velocity);
  const [k0, k1] = window ?? [0, axis.count];
  return {
    domain: [(axis.start + k0 * axis.step) * scale, (axis.start + k1 * axis.step) * scale],
    label,
  };
}

/** Sample index of a displayed value, floor((value / scale − start) / step), clamped to [0, count]. */
export function sampleIndex(axis: AxisOut, kind: "range" | "azimuth", velocity: number, value: number): number {
  const { scale } = axisScale(axis, kind, velocity);
  const index = Math.floor((value / scale - axis.start) / axis.step);
  return Math.min(axis.count, Math.max(0, index));
}

/** Chip axis relative to the expected position `origin`. */
export function chipAxis(axis: ChipAxisOut, origin: number): { values: number[]; domain: [number, number] } {
  return {
    values: Array.from({ length: axis.count }, (_, k) => axis.start + k * axis.step - origin),
    domain: [axis.start - origin, axis.start + axis.count * axis.step - origin],
  };
}
