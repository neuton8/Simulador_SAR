import { beforeAll, describe, expect, it } from "vitest";
import type { Scenario } from "@/lib/scenario/scenarioStore";
import { DEFAULT_GRAPH, findNode, SOURCE_ID } from "@/lib/processing/graph";
import { ERS1 } from "@/test/datasets";
import { testScenario } from "@/test/scenario";
import { applyDataset, isLocked, restoreSimulated } from "./datasetScenario";

const C = 299_792_458;
const TO_DEG = 180 / Math.PI;

/** Equal within a relative 1e-9. */
function close(actual: number, expected: number) {
  expect(Math.abs(actual - expected)).toBeLessThanOrEqual(1e-9 * Math.abs(expected));
}

describe("applyDataset (S6.1)", () => {
  let applied: Scenario;
  beforeAll(() => {
    applied = applyDataset(testScenario(), ERS1);
  });

  it("takes the acquisition values of the dataset", () => {
    close(applied.scene.prfHz, 1679.902);
    close(applied.signal.samplingRateMHz, 18.962468);
    close(applied.signal.pulseDurationUs, 37.12);
    close(applied.signal.chirpRateMHzPerUs, 15.5083 / 37.12);
    close(applied.antenna.carrierFrequencyGHz, C / 0.056666 / 1e9);
  });

  it("takes the processing values of the dataset", () => {
    close(applied.scene.velocityMps, 7120.7327);
    expect(applied.antenna.antennaLengthM).toBe(12);
    close(applied.scene.squintDeg, Math.asin((490.51826 * 0.056666) / (2 * 7120.7327)) * TO_DEG);
    close(applied.scene.altitudeKm, 785);
  });

  it("makes the source node a real_data block of the dataset", () => {
    const source = findNode(applied.graph, SOURCE_ID);
    expect(source?.kind).toBe("block");
    if (source?.kind !== "block") return;
    expect(source.instance.block).toBe("real_data");
    expect(source.instance.params.dataset).toBe("ers1");
  });
});

describe("isLocked (S6.2)", () => {
  let applied: Scenario;
  beforeAll(() => {
    applied = applyDataset(testScenario(), ERS1);
  });

  it.each([
    ["scene", "prfHz"],
    ["signal", "samplingRateMHz"],
    ["scene", "altitudeKm"],
    ["scene", "lookAngleDeg"],
  ] as const)("locks %s.%s while a dataset is the source", (group, field) => {
    expect(isLocked(applied, group, field)).toBe(true);
  });

  it.each([
    ["scene", "velocityMps"],
    ["scene", "squintDeg"],
    ["signal", "chirpRateMHzPerUs"],
    ["signal", "pulseDurationUs"],
  ] as const)("leaves %s.%s editable", (group, field) => {
    expect(isLocked(applied, group, field)).toBe(false);
  });

  it("locks nothing in a simulated scenario", () => {
    const simulated = testScenario();
    for (const [group, field] of [
      ["scene", "prfHz"],
      ["signal", "samplingRateMHz"],
      ["scene", "altitudeKm"],
      ["scene", "lookAngleDeg"],
    ] as const) {
      expect(isLocked(simulated, group, field)).toBe(false);
    }
  });
});

const CIRCLE = { kind: "circular", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 };

describe("trajectory of a dataset scenario (S10.1, R-DAT-46, R-DAT-47)", () => {
  type Loose = { trajectory?: { kind: string }; simulatedBackup: { trajectory?: { kind: string } } | null };
  const before = testScenario({ trajectory: CIRCLE } as never);

  it("is straight while the dataset is the source, kept in the backup and back after the restore", () => {
    const applied = applyDataset(before, ERS1) as unknown as Loose;
    expect(applied.trajectory?.kind).toBe("straight");
    expect(applied.simulatedBackup?.trajectory?.kind).toBe("circular");
    const restored = restoreSimulated(applied as unknown as Scenario) as unknown as Loose;
    expect(restored.trajectory?.kind).toBe("circular");
  });
});

describe("restoreSimulated (S6.3)", () => {
  it("returns the scenario that was there before the dataset", () => {
    const before = testScenario({ graph: DEFAULT_GRAPH });
    expect(restoreSimulated(applyDataset(before, ERS1))).toEqual(before);
  });

  it("keeps the first backup when another dataset is picked", () => {
    const before = testScenario({ graph: DEFAULT_GRAPH });
    expect(restoreSimulated(applyDataset(applyDataset(before, ERS1), ERS1))).toEqual(before);
  });
});
