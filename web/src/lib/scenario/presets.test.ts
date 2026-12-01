import { describe, expect, it } from "vitest";
import { BUILT_IN_PRESETS } from "./presets";

type Node = { kind: string; id: string; input: string | null; instance?: { block: string; params: Record<string, unknown> } };
type Loose = {
  trajectory?: { kind: string; radiusM: number; startAngleDeg: number; arcSpanDeg: number; pitchM: number };
  targets: { alongTrackM: number; crossTrackM: number; heightM?: number }[];
  graph: { nodes: Node[] };
};

const CIRCULAR = 7;
const HELICAL = 8;
const at = (index: number) => BUILT_IN_PRESETS[index];
const loose = (index: number) => at(index).scenario as unknown as Loose;

describe("built-in presets (R-PRE-03, R-PRE-06)", () => {
  it("lists twelve presets with the curved drones right after the wide-beam drone", () => {
    expect(BUILT_IN_PRESETS.length).toBe(12);
    expect(at(6).name).toBe("Drone, wide beam (X-band)");
    expect(at(CIRCULAR).name).toBe("Circular drone (X-band)");
    expect(at(HELICAL).name).toBe("Helical drone, one turn (X-band)");
  });

  it("keeps every other preset on the straight trajectory", () => {
    BUILT_IN_PRESETS.forEach((preset, index) => {
      if (index === CIRCULAR || index === HELICAL) return;
      expect((preset.scenario as unknown as Loose).trajectory?.kind).toBe("straight");
    });
  });
});

describe.each([
  ["circular", CIRCULAR, "circular"],
  ["helical", HELICAL, "helical"],
] as const)("the %s drone preset (R-PRE-23, R-PRE-24, R-PRE-06)", (_label, index, kind) => {
  it("sets the acquisition values", () => {
    const { scene, antenna, signal, link } = at(index).scenario;
    expect(scene).toMatchObject({ altitudeKm: 0.2, velocityMps: 15, prfHz: 400 });
    expect(antenna).toMatchObject({ carrierFrequencyGHz: 9.6, antennaLengthM: 0.1, antennaHeightM: 0.1 });
    expect(signal).toMatchObject({ pulseDurationUs: 2, chirpRateMHzPerUs: 50, samplingRateMHz: 120 });
    expect(link.radiometry).toBe("radar_equation");
  });

  it("flies the trajectory of one turn", () => {
    expect(loose(index).trajectory).toMatchObject({
      kind,
      radiusM: 300,
      startAngleDeg: 0,
      arcSpanDeg: 360,
      ...(kind === "helical" ? { pitchM: 20 } : {}),
    });
  });

  it("has one target at the scene centre, on the ground", () => {
    const { targets } = loose(index);
    expect(targets.length).toBe(1);
    expect(targets[0]).toMatchObject({ alongTrackM: 0, crossTrackM: 0, heightM: 0 });
  });

  it("runs the raw data into the Back-projection group (range correlation, ground Back-projection) and a 2-D point target analysis", () => {
    const { nodes } = loose(index).graph;
    expect(nodes[0].id).toBe("raw");
    const bp = nodes[1] as unknown as {
      id: string;
      kind: string;
      input: string;
      pipeline: string;
      blocks: { block: string; params: Record<string, unknown> }[];
    };
    expect(bp.kind).toBe("group");
    expect(bp.input).toBe("raw");
    expect(bp.pipeline).toBe("backprojection");
    expect(bp.blocks.map((b) => b.block)).toEqual(["range_correlation", "backprojection"]);
    expect(bp.blocks[1].params).toMatchObject({
      grid: "ground",
      region: "targets",
      patch_size: 48,
      window: "rectangular",
    });
    const analysis = nodes[2];
    expect(analysis.kind).toBe("block");
    expect(analysis.input).toBe(bp.id);
    expect(analysis.instance?.block).toBe("point_target_analysis_2d");
  });
});
