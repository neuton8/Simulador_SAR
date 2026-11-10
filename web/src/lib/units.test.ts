import { describe, expect, it } from "vitest";
import { formatBytes, formatClock, formatPhase, formatSamples, formatValue, formatWatts, toSI } from "./units";

describe("toSI", () => {
  it("scales a display value to SI", () => {
    expect(toSI("altitude", 3)).toBe(3000);
    expect(toSI("chirp_rate", 10)).toBe(1e13);
    expect(toSI("angle", 180)).toBeCloseTo(Math.PI, 15);
    expect(toSI("pulse_duration", 10)).toBeCloseTo(1e-5, 15);
  });
});

describe("formatValue", () => {
  it.each([
    [2.5e-6, 1e-6, undefined, "2.5"],
    [1 / 3, 1, undefined, "0.3333"],
    [123456, 1e3, undefined, "123.5"],
    [7e-9, 1e-9, undefined, "7"],
    [0.000123456, 1, 2, "0.00012"],
  ])("formats %d by %d with %s digits as %s", (value, scale, digits, expected) => {
    expect(formatValue(value, scale, digits)).toBe(expected);
  });
});

describe("formatSamples", () => {
  it.each([
    [2 ** 24, "2^24"],
    [2, "2^1"],
    [1, "1"],
    [1000, "1,000"],
    [12345, "12,345"],
  ])("formats %d as %s", (n, expected) => {
    expect(formatSamples(n)).toBe(expected);
  });
});

describe("formatWatts", () => {
  it("gives watts and dBW", () => {
    expect(formatWatts(7.989e-13)).toBe("7.989e-13 W (-121.0 dBW)");
    expect(formatWatts(1)).toBe("1.000e+0 W (0.0 dBW)");
  });
});

describe("formatBytes", () => {
  it.each([
    [0, "0 MiB"],
    [512 * 2 ** 20, "512 MiB"],
    [2 ** 30, "1.0 GiB"],
    [7 * 2 ** 30, "7.0 GiB"],
    [10 * 2 ** 30, "10 GiB"],
    [117 * 2 ** 30, "117 GiB"],
  ])("formats %d bytes as %s", (n, expected) => {
    expect(formatBytes(n)).toBe(expected);
  });
});

describe("formatPhase", () => {
  it("writes a multiple of pi", () => {
    expect(formatPhase(Math.PI / 2)).toBe("0.500π rad");
    expect(formatPhase(-Math.PI)).toBe("-1.000π rad");
  });
});

describe("formatClock", () => {
  it.each([
    [0, "0:00"],
    [59.9, "0:59"],
    [61, "1:01"],
    [600, "10:00"],
    [-5, "0:00"],
  ])("formats %d s as %s", (seconds, expected) => {
    expect(formatClock(seconds)).toBe(expected);
  });
});
