import { describe, expect, it } from "vitest";
import { testScenario } from "@/test/scenario";
import { parsePresets } from "./presetStore";

describe("parsePresets (S7.3, R-API-32)", () => {
  it("loads a saved preset without a trajectory as straight", () => {
    const scenario: Record<string, unknown> = { ...testScenario() };
    delete scenario.trajectory;
    const [preset] = parsePresets([{ name: "Old preset", savedAt: "2026-01-01T00:00:00Z", scenario }]);
    expect(preset).toBeDefined();
    expect((preset.scenario as unknown as { trajectory?: { kind: string } }).trajectory?.kind).toBe("straight");
  });
});
