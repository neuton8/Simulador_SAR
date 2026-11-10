import type { Antenna, AntennaDesignParams, ArrayPlane, ArrayTaper } from "@/lib/api/client";
import { toSI } from "@/lib/units";
import { isWeightList, resampleWeights, seedWeights } from "./customWeights";

export type AntennaMode = "ideal" | "array";
/** Tapers set by a formula; "custom" holds painted or pasted weights. */
export type FormulaTaper = Exclude<ArrayTaper, "custom">;
export const FORMULA_TAPERS: readonly FormulaTaper[] = ["uniform", "taylor", "chebyshev", "kaiser", "hamming", "hann"];
/** Every taper the panel offers. */
export const ARRAY_TAPERS_UI: readonly ArrayTaper[] = [...FORMULA_TAPERS, "custom"];
export const MAX_ARRAY_ELEMENTS = 1024;
const SPEED_OF_LIGHT = 299_792_458;

/** One plane of the phased array in UI units (spacing in mm, sidelobe level in dB below the peak). */
export interface ArrayPlaneUi {
  numElements: number;
  spacingMm: number;
  taper: ArrayTaper;
  kaiserBeta: number;
  taylorNbar: number;
  sidelobeLevelDb: number;
  /** Custom weights a_m: N values in [0, 1], at least one > 0; null unless taper is "custom". */
  weights: number[] | null;
  /** Formula taper the custom weights started from; "Reset to <taper>" restores it. */
  resetTaper: FormulaTaper;
}

/** The Antenna workspace: carrier, mode, the ideal aperture and the phased array (both kept). */
export interface AntennaUiParams {
  carrierFrequencyGHz: number;
  mode: AntennaMode;
  antennaLengthM: number;
  antennaHeightM: number;
  azimuth: ArrayPlaneUi;
  elevation: ArrayPlaneUi;
}

/** Uniform plane; 64 × 15.625 mm = 1 m and 15 × 16 mm = 0.24 m match the default ideal aperture. */
export const DEFAULT_AZIMUTH_PLANE: ArrayPlaneUi = {
  numElements: 64,
  spacingMm: 15.625,
  taper: "uniform",
  kaiserBeta: 2.5,
  taylorNbar: 4,
  sidelobeLevelDb: 30,
  weights: null,
  resetTaper: "uniform",
};
export const DEFAULT_ELEVATION_PLANE: ArrayPlaneUi = {
  ...DEFAULT_AZIMUTH_PLANE,
  numElements: 15,
  spacingMm: 16,
};
/** Defaults: the airborne X-band column of the handout's Table 2, ideal aperture. */
export const DEFAULT_ANTENNA_PARAMS: AntennaUiParams = {
  carrierFrequencyGHz: 9.4,
  mode: "ideal",
  antennaLengthM: 1,
  // Gives the 10 km slant swath of Table 2.
  antennaHeightM: 0.24,
  azimuth: DEFAULT_AZIMUTH_PLANE,
  elevation: DEFAULT_ELEVATION_PLANE,
};

/** Physical length N d of a plane in m. */
export function planeLengthM(plane: ArrayPlaneUi): number {
  return (plane.numElements * plane.spacingMm) / 1000;
}

/** The plane as Custom with `weights` (N = weights.length, d kept); a formula taper becomes the Reset target. */
export function toCustomPlane(plane: ArrayPlaneUi, weights: number[]): ArrayPlaneUi {
  return {
    ...plane,
    numElements: weights.length,
    taper: "custom",
    weights,
    resetTaper: plane.taper === "custom" ? plane.resetTaper : plane.taper,
  };
}

/** Back to the formula taper the custom weights started from; the painted weights are dropped. */
export function resetPlane(plane: ArrayPlaneUi): ArrayPlaneUi {
  return { ...plane, taper: plane.resetTaper, weights: null };
}

/** N changed (d kept, so L = N d changes); custom weights are resampled to the new count. */
export function withElementCount(plane: ArrayPlaneUi, numElements: number): ArrayPlaneUi {
  return {
    ...plane,
    numElements,
    weights: plane.weights === null ? null : resampleWeights(plane.weights, numElements),
  };
}

/** The taper picked in the select: "custom" starts from the shown weights (`seedWeights`); any other taper drops the custom weights. */
export function selectTaper(plane: ArrayPlaneUi, taper: ArrayTaper, shown?: number[] | null): ArrayPlaneUi {
  if (taper !== "custom") return { ...plane, taper, weights: null };
  if (plane.taper === "custom") return plane;
  return toCustomPlane(plane, seedWeights(plane.numElements, shown));
}

/** "Uniform", "Taylor −30 dB, n̄ 4", "Chebyshev −30 dB", "Kaiser β 2.5", "Hamming", "Hann", "Custom". */
export function taperLabel(plane: ArrayPlaneUi): string {
  switch (plane.taper) {
    case "taylor":
      return `Taylor −${plane.sidelobeLevelDb} dB, n̄ ${plane.taylorNbar}`;
    case "chebyshev":
      return `Chebyshev −${plane.sidelobeLevelDb} dB`;
    case "kaiser":
      return `Kaiser β ${plane.kaiserBeta}`;
    case "custom":
      return "Custom";
    default:
      return plane.taper.charAt(0).toUpperCase() + plane.taper.slice(1);
  }
}

/** "sinc² (ideal aperture)" or "Phased array 64 × 15 (Taylor −30 dB, n̄ 4 / Uniform)". */
export function antennaLabel(antenna: AntennaUiParams): string {
  if (antenna.mode === "ideal") return "sinc² (ideal aperture)";
  const { azimuth, elevation } = antenna;
  return `Phased array ${azimuth.numElements} × ${elevation.numElements} (${taperLabel(azimuth)} / ${taperLabel(elevation)})`;
}

/** Both planes resized so N d equals the ideal L_a and W_a: N = clamp(round(2L/λ), 1, MAX), d = L/N. */
export function matchIdealAperture(antenna: AntennaUiParams): AntennaUiParams {
  const wavelength = SPEED_OF_LIGHT / (antenna.carrierFrequencyGHz * 1e9);
  const resize = (plane: ArrayPlaneUi, lengthM: number): ArrayPlaneUi => {
    const numElements = Math.min(MAX_ARRAY_ELEMENTS, Math.max(1, Math.round((2 * lengthM) / wavelength)));
    return { ...withElementCount(plane, numElements), spacingMm: (lengthM / numElements) * 1000 };
  };
  return {
    ...antenna,
    azimuth: resize(antenna.azimuth, antenna.antennaLengthM),
    elevation: resize(antenna.elevation, antenna.antennaHeightM),
  };
}

/** API plane body (SI): every field, because the generated type requires the defaulted ones. */
function toPlaneBody(plane: ArrayPlaneUi): ArrayPlane {
  return {
    num_elements: plane.numElements,
    spacing: toSI("spacing", plane.spacingMm),
    taper: plane.taper,
    kaiser_beta: plane.kaiserBeta,
    taylor_nbar: plane.taylorNbar,
    sidelobe_level: plane.sidelobeLevelDb,
    weights: plane.taper === "custom" ? plane.weights : null,
  };
}

/** The antenna group (SI): the ideal aperture, or the phased array with L = N d. */
export function toAntennaBody(antenna: AntennaUiParams): Antenna {
  const carrier_frequency = toSI("carrier_frequency", antenna.carrierFrequencyGHz);
  if (antenna.mode === "ideal") {
    return {
      carrier_frequency,
      antenna_length: antenna.antennaLengthM,
      antenna_height: antenna.antennaHeightM,
      beam_pattern: "sinc2",
      array: null,
    };
  }
  return {
    carrier_frequency,
    antenna_length: planeLengthM(antenna.azimuth),
    antenna_height: planeLengthM(antenna.elevation),
    beam_pattern: "array",
    array: { azimuth: toPlaneBody(antenna.azimuth), elevation: toPlaneBody(antenna.elevation) },
  };
}

/** The antenna_design request: the antenna group. */
export function toAntennaDesignBody(antenna: AntennaUiParams): AntennaDesignParams {
  return { antenna: toAntennaBody(antenna) };
}

/** A stored plane; each invalid field falls back to `fallback` (taper in ARRAY_TAPERS_UI, N integer 1..MAX, custom weights valid for N or the plane returns to resetTaper). */
export function parsePlane(stored: unknown, fallback: ArrayPlaneUi): ArrayPlaneUi {
  const source = (typeof stored === "object" && stored !== null ? stored : {}) as Record<string, unknown>;
  const finite = (value: unknown, valid: (n: number) => boolean, otherwise: number): number =>
    typeof value === "number" && Number.isFinite(value) && valid(value) ? value : otherwise;
  const numElements = finite(
    source.numElements,
    (n) => Number.isInteger(n) && n >= 1 && n <= MAX_ARRAY_ELEMENTS,
    fallback.numElements,
  );
  const taper = ARRAY_TAPERS_UI.find((name) => name === source.taper) ?? fallback.taper;
  const resetTaper = FORMULA_TAPERS.find((name) => name === source.resetTaper) ?? fallback.resetTaper;
  const weights = taper === "custom" && isWeightList(source.weights, numElements) ? [...source.weights] : null;
  return {
    numElements,
    spacingMm: finite(source.spacingMm, (n) => n > 0, fallback.spacingMm),
    // A custom plane without valid weights falls back to its reset taper.
    taper: taper === "custom" && weights === null ? resetTaper : taper,
    kaiserBeta: finite(source.kaiserBeta, (n) => n >= 0, fallback.kaiserBeta),
    taylorNbar: finite(source.taylorNbar, (n) => Number.isInteger(n) && n >= 1, fallback.taylorNbar),
    sidelobeLevelDb: finite(source.sidelobeLevelDb, (n) => n > 0, fallback.sidelobeLevelDb),
    weights,
    resetTaper,
  };
}
