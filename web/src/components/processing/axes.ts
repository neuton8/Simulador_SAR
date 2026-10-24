import type { AxisOut, ChipAxisOut } from "@/lib/api/client";

/** Plot domain and label of a node's matrix axis (µs or MHz for range, s or Hz for azimuth). */
export function axisDisplay(axis: AxisOut, kind: "range" | "azimuth"): { domain: [number, number]; label: string } {
  let scale = 1;
  let label: string;
  if (kind === "range") {
    scale = axis.domain === "time" ? 1e6 : 1e-6;
    label = axis.domain === "time" ? "Fast time τ (µs)" : "Range frequency f_τ (MHz)";
  } else {
    label = axis.domain === "time" ? "Slow time η (s)" : "Doppler frequency f_η (Hz)";
  }
  return {
    domain: [axis.start * scale, (axis.start + axis.count * axis.step) * scale],
    label,
  };
}

/** Chip axis relative to the expected position `origin`. */
export function chipAxis(axis: ChipAxisOut, origin: number): { values: number[]; domain: [number, number] } {
  return {
    values: Array.from({ length: axis.count }, (_, k) => axis.start + k * axis.step - origin),
    domain: [axis.start - origin, axis.start + axis.count * axis.step - origin],
  };
}
