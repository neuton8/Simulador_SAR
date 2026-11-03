import type { ModelBranchTagOut } from "@/lib/api/client";
import { DEFAULT_PARAMS } from "@/lib/processing/blocks";
import { SOURCE_ID } from "@/lib/processing/graph";
import type { Scenario } from "@/lib/scenario/scenarioStore";

/** Branch id -> active option id. A branch missing here lights every option. */
export type ActiveBranches = Readonly<Record<string, string>>;

/**
 * The options the scenario selects:
 * - antenna: `antenna.mode` ("ideal" | "array");
 * - radiometry: `link.radiometry`;
 * - noise: "on" when `link.radiometry === "radar_equation"` and the Raw data block's `noise !== "none"`, else "off" (as Processing's NodeDetails);
 * - presum: "on" when the Raw data block's `presum` > 1, else "off";
 * - flight: `flight.auto ? "auto" : "manual"`;
 * - window: `signal.window`;
 * - filter_design: `signal.filterDesign`.
 * The Raw data block is `graph.nodes.find(n => n.kind === "block" && n.id === SOURCE_ID)`; when it is missing, noise and presum come from `DEFAULT_PARAMS.raw_data`.
 * A new branch in the model (Plan 4: RDA / Squinted RDA) needs a line here.
 */
export function scenarioBranches(scenario: Scenario): ActiveBranches {
  const raw = scenario.graph.nodes.find((n) => n.kind === "block" && n.id === SOURCE_ID);
  const params = raw && raw.kind === "block" ? raw.instance.params : DEFAULT_PARAMS.raw_data;
  const noiseOn = scenario.link.radiometry === "radar_equation" && params.noise !== "none";
  return {
    antenna: scenario.antenna.mode,
    radiometry: scenario.link.radiometry,
    noise: noiseOn ? "on" : "off",
    presum: Number(params.presum ?? 1) > 1 ? "on" : "off",
    flight: scenario.flight.auto ? "auto" : "manual",
    window: scenario.signal.window,
    filter_design: scenario.signal.filterDesign,
  };
}

/** True when the tag is null, its branch is not in `active`, or its option is the active one. */
export function isActive(tag: ModelBranchTagOut | null, active: ActiveBranches): boolean {
  if (tag === null) return true;
  const option = active[tag.branch];
  return option === undefined || option === tag.option;
}
