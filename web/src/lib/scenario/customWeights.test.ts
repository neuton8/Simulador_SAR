import { describe, expect, it } from "vitest";
import {
  formatWeightList,
  isWeightList,
  paintStroke,
  parseWeightList,
  resampleWeights,
  seedWeights,
} from "./customWeights";

describe("isWeightList", () => {
  it("accepts count weights in [0, 1] with one positive", () => {
    expect(isWeightList([0, 0.5, 1], 3)).toBe(true);
  });

  it.each([
    [[0.5, 1], 3],
    [[0, 0, 0], 3],
    [[1.2], 1],
    [[NaN], 1],
    [[-0.1, 1], 2],
    ["abc", 3],
  ])("rejects %j for count %d", (value, count) => {
    expect(isWeightList(value, count)).toBe(false);
  });
});

describe("seedWeights", () => {
  it("is all ones without a usable shown list", () => {
    expect(seedWeights(3)).toEqual([1, 1, 1]);
    expect(seedWeights(2, null)).toEqual([1, 1]);
    expect(seedWeights(3, [1, 2])).toEqual([1, 1, 1]);
  });

  it("copies the shown list when it has the right length", () => {
    const shown = [0.1, 0.2, 0.3];
    const seeded = seedWeights(3, shown);
    expect(seeded).toEqual(shown);
    expect(seeded).not.toBe(shown);
  });
});

describe("resampleWeights", () => {
  it.each([
    [[0, 1], 3, [0, 0.5, 1]],
    [[0.7], 4, [0.7, 0.7, 0.7, 0.7]],
    [[0, 1, 0], 1, [1]],
    [[0, 0], 3, [1, 1, 1]],
    [[1, 0, 1], 5, [1, 0.5, 0, 0.5, 1]],
  ])("resamples %j onto %d elements", (weights, count, expected) => {
    expect(resampleWeights(weights, count)).toEqual(expected);
  });

  it("copies the weights when the count is unchanged", () => {
    const w = [0.2, 0.4];
    const out = resampleWeights(w, 2);
    expect(out).toEqual(w);
    expect(out).not.toBe(w);
  });
});

describe("paintStroke", () => {
  it("paints the line between two points", () => {
    const weights = [0, 0, 0, 0, 0];
    expect(paintStroke(weights, { m: 1, a: 0 }, { m: 3, a: 1 }, false)).toEqual([0, 0, 0.5, 1, 0]);
    expect(paintStroke(weights, { m: 3, a: 1 }, { m: 1, a: 0 }, false)).toEqual([0, 0, 0.5, 1, 0]);
    expect(weights).toEqual([0, 0, 0, 0, 0]);
  });

  it("mirrors the stroke about the array centre", () => {
    expect(paintStroke([0, 0, 0, 0, 0], { m: 0, a: 1 }, { m: 1, a: 1 }, true)).toEqual([1, 1, 0, 1, 1]);
  });

  it("clamps the amplitude to [0, 1]", () => {
    expect(paintStroke([0, 0, 0], { m: 0, a: -1 }, { m: 0, a: 2 }, false)).toEqual([1, 0, 0]);
    expect(paintStroke([0.5, 0.5, 0.5], { m: 1, a: -3 }, { m: 2, a: -3 }, false)).toEqual([0.5, 0, 0]);
  });
});

describe("parseWeightList", () => {
  it("splits on commas, semicolons and whitespace and divides by the peak", () => {
    expect(parseWeightList("1, 2;4\n0", 8)).toEqual({ weights: [0.25, 0.5, 1, 0] });
    expect(parseWeightList("1,5", 8)).toEqual({ weights: [0.2, 1] });
  });

  it.each([
    ["   ", 8, "Paste at least one value."],
    ["1 2 3", 2, "At most 2 values; got 3."],
    ["1, x", 8, 'Value 2 ("x") is not a number ≥ 0; use a point for decimals.'],
    ["1;-2", 8, 'Value 2 ("-2") is not a number ≥ 0; use a point for decimals.'],
    ["Infinity", 8, 'Value 1 ("Infinity") is not a number ≥ 0; use a point for decimals.'],
    ["0 0", 8, "At least one value must be > 0."],
  ])("reports %j with max %d", (text, max, error) => {
    expect(parseWeightList(text, max)).toEqual({ error });
  });
});

describe("formatWeightList", () => {
  it("writes four decimals", () => {
    expect(formatWeightList([0.5, 1, 0.25])).toBe("0.5000, 1.0000, 0.2500");
    expect(formatWeightList([])).toBe("");
  });

  it("is read back by parseWeightList", () => {
    expect(parseWeightList(formatWeightList([0.5, 1, 0.25]), 3)).toEqual({ weights: [0.5, 1, 0.25] });
  });
});
