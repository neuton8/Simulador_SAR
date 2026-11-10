import { describe, expect, it } from "vitest";
import type { ArgumentOut, PrimitiveOut } from "@/lib/api/client";
import { testScenario } from "@/test/scenario";
import {
  arrayArguments,
  CLOSE_RELATIVE,
  compareExpected,
  initialFields,
  isTryable,
  parseFields,
  scenarioValues,
  unitLabel,
} from "./tryEquation";

function arg(name: string, kind: ArgumentOut["kind"], extra: Partial<ArgumentOut> = {}): ArgumentOut {
  return { name, kind, symbol: name, unit: null, default: null, from_scenario: false, ...extra };
}

function primitive(args: ArgumentOut[]): PrimitiveOut {
  return {
    name: "p",
    summary: "",
    equation: "",
    symbols: {},
    group: "",
    module: "",
    params: [],
    reference: "",
    source: "",
    arguments: args,
  };
}

describe("arrayArguments and isTryable", () => {
  it("lists the array arguments and refuses to try a primitive with one", () => {
    const p = primitive([arg("a", "float"), arg("s", "array"), arg("t", "array")]);
    expect(arrayArguments(p)).toEqual(["s", "t"]);
    expect(isTryable(p)).toBe(false);
  });

  it("accepts number and bool arguments, and no arguments", () => {
    expect(isTryable(primitive([arg("a", "float"), arg("b", "bool")]))).toBe(true);
    expect(isTryable(primitive([]))).toBe(true);
  });
});

describe("scenarioValues", () => {
  const values = scenarioValues(testScenario());

  it("holds the finite SI numbers of the scenario request fields", () => {
    expect(Object.keys(values).sort()).toEqual([
      "altitude",
      "antenna_height",
      "antenna_length",
      "antenna_temperature",
      "atmospheric_attenuation",
      "carrier_frequency",
      "chip_size",
      "chirp_rate",
      "chirp_rate_error",
      "kaiser_beta",
      "look_angle",
      "main_lobe_factor",
      "noise_figure",
      "prf",
      "pulse_duration",
      "rcs",
      "sampling_rate",
      "squint",
      "system_loss",
      "target_delay",
      "taylor_nbar",
      "taylor_sidelobe_level",
      "transmit_power",
      "upsample_factor",
      "velocity",
    ]);
    for (const value of Object.values(values)) expect(Number.isFinite(value)).toBe(true);
  });

  it("converts the default values to SI", () => {
    expect(values.prf).toBe(600);
    expect(values.transmit_power).toBe(1000);
    expect(values.rcs).toBe(10);
    expect(values.chirp_rate).toBe(1e13);
    expect(values.chirp_rate_error).toBe(2e10);
    expect(values.altitude).toBe(10000);
    expect(values.pulse_duration).toBeCloseTo(1e-5, 15);
  });

  it("leaves out the text fields", () => {
    expect("window" in values).toBe(false);
    expect("filter_design" in values).toBe(false);
  });
});

describe("initialFields", () => {
  it("fills bools, scenario values, defaults and blanks", () => {
    const p = primitive([
      arg("b1", "bool", { default: true }),
      arg("b2", "bool"),
      arg("x", "float", { from_scenario: true }),
      arg("y", "float", { from_scenario: true, default: 3 }),
      arg("z", "int"),
      arg("w", "float", { default: 7 }),
    ]);
    expect(initialFields(p, { x: 2.5, w: 1 })).toEqual({ b1: true, b2: false, x: "2.5", y: "3", z: "", w: "7" });
  });
});

describe("unitLabel", () => {
  it("says SI, nothing or the unit", () => {
    expect(unitLabel(arg("a", "float"))).toBe("SI");
    expect(unitLabel(arg("a", "float", { unit: "" }))).toBe("");
    expect(unitLabel(arg("a", "float", { unit: "Hz" }))).toBe("Hz");
  });
});

describe("parseFields", () => {
  const P = primitive([arg("x", "float"), arg("flag", "bool"), arg("n", "int")]);

  it("trims number text and passes bools through", () => {
    expect(parseFields(P, { x: " 3.5 ", flag: true, n: "2" })).toEqual({ arguments: { x: 3.5, flag: true, n: 2 } });
  });

  it("takes a missing bool as false", () => {
    expect(parseFields(P, { x: "1", n: "2" })).toEqual({ arguments: { x: 1, flag: false, n: 2 } });
  });

  it("reports the first error", () => {
    expect(parseFields(P, { x: "", n: "abc" })).toEqual({ error: "Enter a value for x." });
    expect(parseFields(P, { x: "1", n: "abc" })).toEqual({ error: "n must be a number." });
    expect(parseFields(P, { x: "Infinity", n: "1" })).toEqual({ error: "x must be a number." });
    expect(parseFields(P, { x: true, n: "1" })).toEqual({ error: "Enter a value for x." });
  });
});

describe("compareExpected", () => {
  it("is null for blank or non-numeric text", () => {
    expect(compareExpected(1, "")).toBeNull();
    expect(compareExpected(1, "   ")).toBeNull();
    expect(compareExpected(1, "abc")).toBeNull();
  });

  it("gives the absolute and relative difference", () => {
    expect(compareExpected(2, "1")).toEqual({ absolute: 1, relative: 1, close: false });
  });

  it("uses the absolute difference when the expected value is 0", () => {
    expect(compareExpected(0.5, "0")).toEqual({ absolute: 0.5, relative: 0.5, close: false });
  });

  it("trims the expected text", () => {
    expect(compareExpected(1, " 1 ")).toEqual({ absolute: 0, relative: 0, close: true });
  });

  it("calls a relative difference below the limit close", () => {
    const near = compareExpected(1.0000001, "1");
    expect(near?.close).toBe(true);
    expect(near?.relative).toBeCloseTo(1e-7, 12);
    expect(compareExpected(1.00001, "1")?.close).toBe(false);
    expect(CLOSE_RELATIVE).toBe(1e-6);
  });
});
