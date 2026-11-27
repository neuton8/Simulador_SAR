import type { ProcessingNode } from "@/lib/api/client";
import type { SignalUiParams } from "@/lib/scenario/signalParams";

export type BlockName = ProcessingNode["block"];
type NodeOf<B extends BlockName> = Extract<ProcessingNode, { block: B }>;
/** Params of a block as the API takes them, every field required. */
export type BlockParams<B extends BlockName> = Required<Omit<NodeOf<B>, "id" | "block" | "input">>;
/** A form value; null is a blank optional field (pixel spacing: auto, sub-aperture: the default). */
export type ParamValue = number | string | boolean | null;

/** The simulated source; the graph's default one. */
export const SOURCE_BLOCK: BlockName = "raw_data";
/** Every block that takes no input: the simulated echo or a stored dataset. */
export const SOURCE_BLOCKS: readonly BlockName[] = ["raw_data", "real_data"];
export const SINK_BLOCKS: readonly BlockName[] = ["point_target_analysis_2d"];

/** Ids the API accepts for a dataset (the file stem). */
const DATASET_ID = /^[a-z0-9][a-z0-9-]{0,63}$/;

export const MAX_NOISE_SEED = 2 ** 32 - 1;
/** Seed of new scenarios, reset and presets: everyone sees the same noise. */
export const DEFAULT_NOISE_SEED = 1;
export type NoiseModel = BlockParams<"raw_data">["noise"];
export const NOISE_LABELS: Record<NoiseModel, string> = { gaussian: "Complex Gaussian (thermal)", none: "Off" };
/** Raw data params that only the radar-equation amplitude model uses. */
export const NOISE_KEYS: readonly string[] = ["noise", "noise_seed"];

/** Defaults of every block's params; the compiler checks them against the generated API schema. */
export const DEFAULT_PARAMS: { [B in BlockName]: BlockParams<B> } = {
  // The web turns the receiver noise on (the API default is "none").
  raw_data: { presum: 1, noise: "gaussian", noise_seed: DEFAULT_NOISE_SEED },
  real_data: { dataset: "" },
  range_fft: { zero_padding: true },
  range_ifft: {},
  azimuth_fft: { zero_padding: true },
  azimuth_ifft: {},
  range_compression: {
    window: "kaiser",
    kaiser_beta: 2.5,
    taylor_nbar: 4,
    taylor_sidelobe_level: 30,
    filter_design: "replica",
  },
  range_correlation: { window: "kaiser", kaiser_beta: 2.5, taylor_nbar: 4, taylor_sidelobe_level: 30 },
  squint_correction: {},
  rcmc: { reference_range: "per_bin" },
  azimuth_compression: {
    window: "kaiser",
    kaiser_beta: 2.5,
    taylor_nbar: 4,
    taylor_sidelobe_level: 30,
    reference_range: "per_bin",
  },
  azimuth_correlation: {
    window: "kaiser",
    kaiser_beta: 2.5,
    taylor_nbar: 4,
    taylor_sidelobe_level: 30,
    reference_range: "per_bin",
    replica: "parabolic",
  },
  backprojection: {
    window: "kaiser",
    kaiser_beta: 2.5,
    taylor_nbar: 4,
    taylor_sidelobe_level: 30,
    region: "targets",
    patch_size: 128,
    interpolation_taps: 8,
    interpolation_beta: 2.5,
    grid: "zero_doppler",
    focus_height: 0,
    pixel_spacing: null,
    subaperture_center: null,
    subaperture_span: null,
  },
  point_target_analysis_2d: { chip_size: 32, upsample_factor: 16, main_lobe_factor: 2.8 },
};

interface FieldBase {
  key: string;
  label: string;
  when?: { key: string; equals: ParamValue } | { key: string; notEquals: ParamValue };
}
export type FieldSpec =
  | (FieldBase & {
      kind: "number";
      /** Limits of the stored value (rad for an angle shown in degrees). */
      range: [number, number];
      integer?: boolean;
      unit?: string;
      /** Blank means null: the API picks the value. */
      optional?: boolean;
      /** Stored in rad, shown and typed in degrees. */
      degrees?: boolean;
    })
  | (FieldBase & {
      kind: "select";
      options: readonly (string | number)[];
      labels?: Record<string, string>;
    })
  | (FieldBase & { kind: "seed"; range: [number, number] })
  | (FieldBase & { kind: "toggle" })
  /** The id of a stored dataset, picked in the source node's Source selector, not in the generic form. */
  | (FieldBase & { kind: "dataset" });

const WINDOW_FIELDS: FieldSpec[] = [
  {
    key: "window",
    label: "Window",
    kind: "select",
    options: ["rectangular", "kaiser", "hamming", "hann", "taylor"],
  },
  {
    key: "kaiser_beta",
    label: "Kaiser roll-off β",
    kind: "number",
    range: [0, 20],
    when: { key: "window", equals: "kaiser" },
  },
  {
    key: "taylor_nbar",
    label: "Taylor n̄",
    kind: "number",
    range: [1, 20],
    integer: true,
    when: { key: "window", equals: "taylor" },
  },
  {
    key: "taylor_sidelobe_level",
    label: "Taylor sidelobe level",
    kind: "number",
    range: [1, 120],
    unit: "dB",
    when: { key: "window", equals: "taylor" },
  },
];
const ZERO_PADDING: FieldSpec = {
  key: "zero_padding",
  label: "Zero-pad to N ≥ 2n (off shows the circular wrap)",
  kind: "toggle",
};
const REFERENCE_RANGE: FieldSpec = {
  key: "reference_range",
  label: "Reference range R₀",
  kind: "select",
  options: ["per_bin", "scene_centre"],
  labels: { per_bin: "Per range bin", scene_centre: "Scene centre only" },
};
const AZIMUTH_REPLICA: FieldSpec = {
  key: "replica",
  label: "Azimuth replica",
  kind: "select",
  options: ["parabolic", "hyperbolic"],
  labels: { parabolic: "Parabolic (as the matched filter)", hyperbolic: "Hyperbolic (exact range history)" },
};

/** Form fields of each block's parameter panel, in display order. */
export const FIELDS: Record<BlockName, FieldSpec[]> = {
  raw_data: [
    { key: "presum", label: "Azimuth presum factor k", kind: "number", range: [1, 16], integer: true },
    { key: "noise", label: "Receiver noise", kind: "select", options: ["gaussian", "none"], labels: NOISE_LABELS },
    {
      key: "noise_seed",
      label: "Noise seed",
      kind: "seed",
      range: [0, MAX_NOISE_SEED],
      when: { key: "noise", notEquals: "none" },
    },
  ],
  real_data: [{ key: "dataset", label: "Dataset", kind: "dataset" }],
  range_fft: [ZERO_PADDING],
  range_ifft: [],
  azimuth_fft: [ZERO_PADDING],
  azimuth_ifft: [],
  range_compression: [
    ...WINDOW_FIELDS,
    { key: "filter_design", label: "Matched filter design", kind: "select", options: ["replica", "analytic"] },
  ],
  range_correlation: [...WINDOW_FIELDS],
  squint_correction: [],
  rcmc: [REFERENCE_RANGE],
  azimuth_compression: [...WINDOW_FIELDS, REFERENCE_RANGE],
  azimuth_correlation: [...WINDOW_FIELDS, REFERENCE_RANGE, AZIMUTH_REPLICA],
  backprojection: [
    ...WINDOW_FIELDS,
    {
      key: "region",
      label: "Region",
      kind: "select",
      options: ["targets", "full"],
      labels: { targets: "Target patches", full: "Full image (background job)" },
    },
    {
      key: "patch_size",
      label: "Patch size (pixels)",
      kind: "select",
      options: [64, 128, 256],
      when: { key: "region", equals: "targets" },
    },
    { key: "interpolation_taps", label: "Interpolation taps", kind: "select", options: [4, 8, 16] },
    { key: "interpolation_beta", label: "Interpolation Kaiser β", kind: "number", range: [0, 20] },
    {
      key: "grid",
      label: "Image grid",
      kind: "select",
      options: ["zero_doppler", "ground"],
      labels: { zero_doppler: "Zero-Doppler", ground: "Ground" },
    },
    {
      key: "subaperture_center",
      label: "Sub-aperture centre φ_s (blank = whole track)",
      kind: "number",
      range: [-4 * Math.PI, 24 * Math.PI],
      unit: "°",
      optional: true,
      degrees: true,
      when: { key: "grid", equals: "ground" },
    },
    {
      key: "subaperture_span",
      label: "Sub-aperture span Δφ_s (blank = auto)",
      kind: "number",
      range: [1e-6, 20 * Math.PI],
      unit: "°",
      optional: true,
      degrees: true,
      when: { key: "grid", equals: "ground" },
    },
    {
      key: "focus_height",
      label: "Focus height z_f",
      kind: "number",
      range: [-1e4, 1e4],
      unit: "m",
      when: { key: "grid", equals: "ground" },
    },
    {
      key: "pixel_spacing",
      label: "Pixel spacing (blank = auto)",
      kind: "number",
      range: [1e-4, 10],
      unit: "m",
      optional: true,
      when: { key: "grid", equals: "ground" },
    },
  ],
  point_target_analysis_2d: [
    { key: "chip_size", label: "Chip size (samples)", kind: "select", options: [16, 32, 64] },
    { key: "upsample_factor", label: "Interpolation factor", kind: "select", options: [4, 8, 16] },
    { key: "main_lobe_factor", label: "Main-lobe width α (× IRW, for ISLR)", kind: "number", range: [0.1, 10] },
  ],
};

/** Back-projection fields of the sub-aperture, shown on a curved track only (R-PRC-84). */
const SUBAPERTURE_KEYS = ["subaperture_center", "subaperture_span"];

/** Params that follow the Signal workspace while a block's 'Same as Signal' switch is on. */
export const SIGNAL_LINKED: Partial<Record<BlockName, readonly string[]>> = {
  range_compression: ["window", "kaiser_beta", "taylor_nbar", "taylor_sidelobe_level", "filter_design"],
  range_correlation: ["window", "kaiser_beta", "taylor_nbar", "taylor_sidelobe_level"],
  azimuth_compression: ["window", "kaiser_beta", "taylor_nbar", "taylor_sidelobe_level"],
  azimuth_correlation: ["window", "kaiser_beta", "taylor_nbar", "taylor_sidelobe_level"],
  backprojection: ["window", "kaiser_beta", "taylor_nbar", "taylor_sidelobe_level"],
};

/** One block in the graph: its params as the user set them and its 'Same as Signal' switch. */
export interface BlockInstance {
  block: BlockName;
  params: Record<string, ParamValue>;
  /** Only used by blocks in SIGNAL_LINKED. */
  followSignal: boolean;
}

export function newInstance(block: BlockName): BlockInstance {
  return { block, params: { ...DEFAULT_PARAMS[block] }, followSignal: block in SIGNAL_LINKED };
}

export function signalValues(signal: SignalUiParams): Record<string, ParamValue> {
  return {
    window: signal.window,
    kaiser_beta: signal.kaiserBeta,
    taylor_nbar: signal.taylorNbar,
    taylor_sidelobe_level: signal.taylorSidelobeLevel,
    filter_design: signal.filterDesign,
  };
}

/** The Signal values a block follows; empty for a block with no 'Same as Signal' switch. */
export function linkedValues(block: BlockName, signal: SignalUiParams): Record<string, ParamValue> {
  const keys = SIGNAL_LINKED[block];
  if (!keys) return {};
  const values = signalValues(signal);
  return Object.fromEntries(keys.map((key) => [key, values[key]]));
}

/** The params sent to the API: the block's own, with the Signal values over them while following. */
export function resolveParams(instance: BlockInstance, signal: SignalUiParams): Record<string, ParamValue> {
  return instance.followSignal && instance.block in SIGNAL_LINKED
    ? { ...instance.params, ...linkedValues(instance.block, signal) }
    : instance.params;
}

/** True when `value` has the type of the block's default for `key` and passes its field limits. */
export function isValidParam(block: BlockName, key: string, value: unknown): value is ParamValue {
  const defaults = DEFAULT_PARAMS[block] as Record<string, ParamValue>;
  if (!(key in defaults)) return false;
  // A null default is an optional number: blank (null) or a number.
  if (value === null) return defaults[key] === null;
  if (typeof value !== (defaults[key] === null ? "number" : typeof defaults[key])) return false;
  if (typeof value === "number" && !Number.isFinite(value)) return false;
  const field = FIELDS[block].find((spec) => spec.key === key);
  if (field?.kind === "dataset") return value === "" || DATASET_ID.test(value as string);
  if (field?.kind === "select") return field.options.includes(value as string | number);
  if (field?.kind === "number" || field?.kind === "seed") {
    const number = value as number;
    if (number < field.range[0] || number > field.range[1]) return false;
    if ((field.kind === "seed" || field.integer) && !Number.isInteger(number)) return false;
  }
  return true;
}

export function isSource(block: BlockName): boolean {
  return SOURCE_BLOCKS.includes(block);
}

export function isSink(block: BlockName): boolean {
  return SINK_BLOCKS.includes(block);
}

/** Keys of the Back-projection fields shown for `params`: those whose `when` holds, without the sub-aperture ones
 *  on a straight track. */
export function visibleBackprojectionFields(params: Record<string, unknown>, curved: boolean): string[] {
  return FIELDS.backprojection
    .filter((field) => isVisible(field, params as Record<string, ParamValue>))
    .filter((field) => curved || !SUBAPERTURE_KEYS.includes(field.key))
    .map((field) => field.key);
}

/** The params as the API takes them: a blank optional field (null) is left out. */
export function apiParams(params: Record<string, ParamValue>): Record<string, ParamValue> {
  return Object.fromEntries(Object.entries(params).filter(([, value]) => value !== null));
}

export function isVisible(field: FieldSpec, params: Record<string, ParamValue>): boolean {
  if (!field.when) return true;
  const value = params[field.when.key];
  return "equals" in field.when ? value === field.when.equals : value !== field.when.notEquals;
}
