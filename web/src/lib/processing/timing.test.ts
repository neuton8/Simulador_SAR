import { describe, expect, it } from "vitest";
import {
  branchEnds,
  formatPerPixel,
  formatPixels,
  formatSeconds,
  formatTotal,
  fullImageSeconds,
  pathTotal,
  type ApiNodeRef,
  type NodeTiming,
} from "./timing";

const isSink = (b: string) => b === "point_target_analysis_2d";
const RAW: ApiNodeRef = { id: "raw", block: "raw_data" };

describe("formatSeconds", () => {
  it("S7.1 prints milliseconds under one second", () => {
    expect(formatSeconds(0.34)).toBe("340 ms");
    expect(formatSeconds(0.0124)).toBe("12.4 ms");
  });

  it("S7.2 prints seconds under a minute", () => {
    expect(formatSeconds(2.314)).toBe("2.31 s");
    expect(formatSeconds(59.99)).toBe("59.99 s");
  });

  it("S7.3 prints minutes and hours", () => {
    expect(formatSeconds(2280)).toBe("38.0 min");
    expect(formatSeconds(7560)).toBe("2.1 h");
  });
});

describe("formatPerPixel", () => {
  it("S7.4 prints microseconds per pixel", () => {
    expect(formatPerPixel(3.54, 65536)).toBe("54.0 µs/px");
  });
});

describe("fullImageSeconds", () => {
  it("S7.5 scales the per-pixel time to the full image", () => {
    const v = fullImageSeconds(3.54, 65536, 1000, 700);
    const expected = (3.54 * 700000) / 65536;
    expect(Math.abs(v / expected - 1)).toBeLessThan(1e-9);
  });
});

describe("formatPixels", () => {
  it("S7.11 groups the pixel count", () => {
    expect(formatPixels(65536)).toBe("65,536 px");
  });
});

describe("branchEnds", () => {
  it("S7.6 lists the last non-sink node of each branch", () => {
    const nodes: ApiNodeRef[] = [
      RAW,
      { id: "a", block: "x", input: "raw" },
      { id: "b", block: "x", input: "a" },
      { id: "pta", block: "point_target_analysis_2d", input: "b" },
      { id: "c", block: "x", input: "a" },
    ];
    expect(branchEnds(nodes, isSink)).toEqual(["b", "c"]);
  });
});

describe("pathTotal", () => {
  const chain: ApiNodeRef[] = [
    RAW,
    { id: "a", block: "x", input: "raw" },
    { id: "b", block: "x", input: "a" },
  ];

  it("S7.7 sums the chain and counts the cached nodes", () => {
    const timings: Record<string, NodeTiming> = {
      a: { compute_seconds: 1.0, cached: true, measured_in: "live" },
      b: { compute_seconds: 2.5, cached: false, measured_in: "live" },
    };
    expect(pathTotal(chain, "b", timings)).toEqual({
      seconds: 3.5,
      cached: 1,
      unknown: 0,
      mixed: false,
    });
  });

  it("S7.8 sums the known times and counts the unknown ones", () => {
    const timings: Record<string, NodeTiming> = {
      a: { compute_seconds: null, cached: true, measured_in: null },
      b: { compute_seconds: 2.5, cached: false, measured_in: "live" },
    };
    const total = pathTotal(chain, "b", timings);
    expect(total.seconds).toBe(2.5);
    expect(total.unknown).toBe(1);
  });

  it("S7.9 flags a path mixing live and job times", () => {
    const timings: Record<string, NodeTiming> = {
      a: { compute_seconds: 1.0, cached: false, measured_in: "live" },
      b: { compute_seconds: 2.5, cached: false, measured_in: "job" },
    };
    expect(pathTotal(chain, "b", timings).mixed).toBe(true);
  });

  it("S7.10 leaves the source out of the total", () => {
    const nodes: ApiNodeRef[] = [RAW, { id: "a", block: "x", input: "raw" }];
    const timings: Record<string, NodeTiming> = {
      raw: { compute_seconds: 9, cached: false, measured_in: "live" },
      a: { compute_seconds: 1, cached: false, measured_in: "live" },
    };
    expect(pathTotal(nodes, "a", timings).seconds).toBe(1.0);
  });
});

describe("formatTotal", () => {
  it("prints the total with the cached and mixed notes", () => {
    expect(formatTotal({ seconds: 9.84, cached: 2, unknown: 0, mixed: true })).toBe(
      "total 9.84 s · includes 2 cached · mixed live/job",
    );
  });
});
