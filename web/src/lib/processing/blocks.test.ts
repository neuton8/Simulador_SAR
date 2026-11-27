import { describe, expect, it } from "vitest";
import { DEFAULT_SIGNAL_PARAMS as S } from "@/lib/scenario/signalParams";
import {
  DEFAULT_PARAMS,
  FIELDS,
  isSink,
  isValidParam,
  isVisible,
  linkedValues,
  newInstance,
  resolveParams,
  SIGNAL_LINKED,
  signalValues,
  visibleBackprojectionFields,
  type BlockName,
} from "./blocks";

const BLOCKS = Object.keys(DEFAULT_PARAMS) as BlockName[];

describe("newInstance", () => {
  it("gives back-projection its defaults and follows the Signal window", () => {
    const instance = newInstance("backprojection");
    expect(instance.params).toEqual({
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
    });
    expect(instance.followSignal).toBe(true);
  });

  it("copies the default params of a block", () => {
    const instance = newInstance("range_compression");
    expect(instance.params).toEqual(DEFAULT_PARAMS.range_compression);
    expect(instance.params).not.toBe(DEFAULT_PARAMS.range_compression);
    expect(instance.followSignal).toBe(true);
  });

  it("does not follow the Signal for a block without the switch", () => {
    expect(newInstance("rcmc").followSignal).toBe(false);
  });

  it("starts raw data with the receiver noise on", () => {
    expect(newInstance("raw_data").params).toEqual({ presum: 1, noise: "gaussian", noise_seed: 1 });
  });
});

describe("block tables", () => {
  it.each(BLOCKS)("%s: fields, defaults and linked keys agree", (block) => {
    const defaults = DEFAULT_PARAMS[block] as Record<string, unknown>;
    expect(FIELDS[block].map((f) => f.key).sort()).toEqual(Object.keys(defaults).sort());
    for (const [key, value] of Object.entries(defaults)) {
      expect(isValidParam(block, key, value)).toBe(true);
    }
    for (const key of SIGNAL_LINKED[block] ?? []) {
      expect(key in defaults).toBe(true);
    }
  });
});

describe("signalValues", () => {
  it("maps the Signal workspace to API param names", () => {
    expect(signalValues(S)).toEqual({
      window: "kaiser",
      kaiser_beta: 2.5,
      taylor_nbar: 4,
      taylor_sidelobe_level: 30,
      filter_design: "replica",
    });
  });
});

describe("linkedValues", () => {
  it("is empty for a block without the switch", () => {
    expect(linkedValues("rcmc", S)).toEqual({});
  });

  it("returns the window keys of a correlation block", () => {
    expect(linkedValues("range_correlation", { ...S, window: "taylor" })).toEqual({
      window: "taylor",
      kaiser_beta: 2.5,
      taylor_nbar: 4,
      taylor_sidelobe_level: 30,
    });
  });

  it("returns the window keys of back-projection", () => {
    expect(Object.keys(linkedValues("backprojection", S))).toEqual([
      "window",
      "kaiser_beta",
      "taylor_nbar",
      "taylor_sidelobe_level",
    ]);
  });

  it("includes the filter design for the range matched filter", () => {
    expect(linkedValues("range_compression", { ...S, filterDesign: "analytic" }).filter_design).toBe("analytic");
  });
});

describe("resolveParams", () => {
  it("puts the Signal values over the params while following", () => {
    const params = resolveParams(newInstance("range_compression"), { ...S, window: "taylor", filterDesign: "analytic" });
    expect(params.window).toBe("taylor");
    expect(params.filter_design).toBe("analytic");
  });

  it("returns the block's own params when not following", () => {
    const instance = { ...newInstance("range_compression"), followSignal: false };
    expect(resolveParams(instance, { ...S, window: "taylor" })).toBe(instance.params);
  });

  it("returns the block's own params for a block without the switch", () => {
    const instance = { ...newInstance("rcmc"), followSignal: true };
    expect(resolveParams(instance, S)).toBe(instance.params);
  });
});

describe("isValidParam", () => {
  it.each([
    ["range_compression", "kaiser_beta", 3, true],
    ["range_compression", "kaiser_beta", 25, false],
    ["range_compression", "kaiser_beta", "3", false],
    ["range_compression", "kaiser_beta", NaN, false],
    ["range_compression", "kaiser_beta", Infinity, false],
    ["range_compression", "window", "taylor", true],
    ["range_compression", "window", "blackman", false],
    ["raw_data", "presum", 2.5, false],
    ["raw_data", "noise_seed", 2 ** 32 - 1, true],
    ["raw_data", "noise_seed", 2 ** 32, false],
    ["raw_data", "noise_seed", 1.5, false],
    ["raw_data", "unknown", 1, false],
    ["range_fft", "zero_padding", false, true],
    ["range_fft", "zero_padding", "yes", false],
    ["point_target_analysis_2d", "chip_size", 64, true],
    ["point_target_analysis_2d", "chip_size", 48, false],
    ["azimuth_correlation", "replica", "hyperbolic", true],
  ] as const)("%s.%s = %j is %s", (block, key, value, expected) => {
    expect(isValidParam(block, key, value)).toBe(expected);
  });
});

describe("isSink", () => {
  it("is true only for the point-target analysis", () => {
    expect(isSink("point_target_analysis_2d")).toBe(true);
    expect(isSink("rcmc")).toBe(false);
  });
});

describe("isVisible", () => {
  const field = (block: BlockName, key: string) => {
    const spec = FIELDS[block].find((f) => f.key === key);
    if (!spec) throw new Error(`no field ${key}`);
    return spec;
  };

  it("shows the Kaiser beta only for the Kaiser window", () => {
    const beta = field("range_compression", "kaiser_beta");
    expect(isVisible(beta, { window: "kaiser" })).toBe(true);
    expect(isVisible(beta, { window: "hann" })).toBe(false);
  });

  it("hides the noise seed when the noise is off", () => {
    const seed = field("raw_data", "noise_seed");
    expect(isVisible(seed, { noise: "gaussian" })).toBe(true);
    expect(isVisible(seed, { noise: "none" })).toBe(false);
  });

  it("always shows a field without a condition", () => {
    expect(isVisible(field("range_compression", "window"), {})).toBe(true);
  });
});

describe("visibleBackprojectionFields (R-PRC-84)", () => {
  const GROUND_FIELDS = ["subaperture_center", "subaperture_span", "focus_height", "pixel_spacing"];

  it("shows the four ground fields on a curved track with grid = ground (S8.1)", () => {
    const shown = visibleBackprojectionFields({ grid: "ground" }, true);
    for (const key of GROUND_FIELDS) expect(shown).toContain(key);
  });

  it("hides the sub-aperture fields on a straight track (S8.2)", () => {
    const shown = visibleBackprojectionFields({ grid: "ground" }, false);
    expect(shown).toContain("focus_height");
    expect(shown).toContain("pixel_spacing");
    expect(shown).not.toContain("subaperture_center");
    expect(shown).not.toContain("subaperture_span");
  });

  it("shows none of the four with grid = zero_doppler (S8.3)", () => {
    const shown = visibleBackprojectionFields({ grid: "zero_doppler" }, true);
    for (const key of GROUND_FIELDS) expect(shown).not.toContain(key);
  });
});
