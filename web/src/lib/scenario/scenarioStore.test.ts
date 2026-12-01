import { describe, expect, it } from "vitest";
import { testScenario } from "@/test/scenario";
import * as store from "./scenarioStore";

const CIRCLE = { kind: "circular", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 };
const HELIX = { ...CIRCLE, kind: "helical" };

const STRAIGHT = { kind: "straight", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 };
// `parseScenario` returns a Scenario with `trajectory` only once the store carries it; read it loosely.
type Loose = { trajectory: { kind: string }; targets: { heightM?: number }[] };
const parse = (value: unknown) => store.parseScenario(value) as unknown as Loose;
const { STORAGE_KEY, LEGACY_KEYS } = store as unknown as { STORAGE_KEY?: string; LEGACY_KEYS?: string[] };

describe("parseScenario trajectory (S7.1, R-API-32)", () => {
  it("loads the straight default and zero target heights from an empty object", () => {
    const parsed = parse({});
    expect(parsed.trajectory).toEqual(STRAIGHT);
    for (const target of parsed.targets) expect(target.heightM).toBe(0);
  });

  it("loads the straight default from a v9 scenario without a trajectory", () => {
    const v9: Record<string, unknown> = { ...testScenario() };
    delete v9.trajectory;
    const parsed = parse(v9);
    expect(parsed.trajectory).toEqual(STRAIGHT);
    for (const target of parsed.targets) expect(target.heightM).toBe(0);
  });

  it("keeps a stored helical trajectory", () => {
    expect(parse({ trajectory: HELIX }).trajectory.kind).toBe("helical");
  });
});

describe("scenario storage keys (S7.2, R-API-21, R-API-22)", () => {
  it("writes v10 and reads v9 first as a legacy key", () => {
    expect(STORAGE_KEY).toBe("sar-sim:scenario:v10");
    expect(LEGACY_KEYS?.[0]).toBe("sar-sim:scenario:v9");
  });
});

describe("simulated backup trajectory (R-API-21, R-API-32)", () => {
  const base = testScenario();
  const backup = { signal: base.signal, scene: base.scene, antenna: base.antenna };

  it("keeps the trajectory of a backup that has one", () => {
    const parsed = store.parseScenario({ simulatedBackup: { ...backup, trajectory: CIRCLE } });
    expect((parsed.simulatedBackup as unknown as Loose).trajectory.kind).toBe("circular");
  });

  it("gives a backup without a trajectory the straight default", () => {
    const parsed = store.parseScenario({ simulatedBackup: backup });
    expect((parsed.simulatedBackup as unknown as Loose | null)?.trajectory?.kind).toBe("straight");
  });
});
