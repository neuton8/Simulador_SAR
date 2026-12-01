import type { ModelBranchTagOut } from "@/lib/api/client";
import { DEFAULT_PARAMS, resolveParams, type BlockInstance, type BlockName } from "@/lib/processing/blocks";
import { SOURCE_ID } from "@/lib/processing/graph";
import type { Scenario } from "@/lib/scenario/scenarioStore";

/** Branch id -> the active option ids. A branch missing here lights every option. */
export type ActiveBranches = Readonly<Record<string, readonly string[]>>;

/** Branches lit from blocks that may be absent from the graph: branch id, block, param. */
const BLOCK_BRANCHES: readonly (readonly [string, BlockName, string])[] = [
  ["azimuth_window", "azimuth_compression", "window"],
  ["rcmc_reference", "rcmc", "reference_range"],
  ["azimuth_reference", "azimuth_compression", "reference_range"],
  ["backprojection_grid", "backprojection", "grid"],
];

/** Every block instance of the processing graph, the blocks inside groups included. */
function blockInstances(scenario: Scenario): BlockInstance[] {
  return scenario.graph.nodes.flatMap((node) => (node.kind === "block" ? [node.instance] : node.blocks));
}

/** Distinct values of `key` over the blocks of one kind, as sent to the API (Signal's while following). */
function blockValues(scenario: Scenario, instances: readonly BlockInstance[], block: BlockName, key: string): string[] {
  const values = instances
    .filter((instance) => instance.block === block)
    .map((instance) => String(resolveParams(instance, scenario.signal)[key]));
  return [...new Set(values)];
}

/**
 * The options the scenario selects:
 * - antenna: `antenna.mode` ("ideal" | "array");
 * - radiometry: `link.radiometry`;
 * - noise: "on" when `link.radiometry === "radar_equation"` and the Raw data block's `noise !== "none"`, else "off" (as Processing's NodeDetails);
 * - presum: "on" when the Raw data block's `presum` > 1, else "off";
 * - flight: `flight.auto ? "auto" : "manual"`;
 * - window: `signal.window` plus the window of every Range matched filter block;
 * - filter_design: `signal.filterDesign` plus the filter design of every Range matched filter block;
 * - squint: "on" when the graph holds a Squint correction block, else "off";
 * - trajectory: `trajectory.kind` ("straight" | "circular" | "helical", R-MDL-89);
 * - azimuth_window, rcmc_reference, azimuth_reference, backprojection_grid (BLOCK_BRANCHES): the value of every block of that kind, left out when there is none, so every option is lit.
 * Blocks count wherever they are, inside groups too, with their params as sent to the API (`resolveParams`: Signal's values while "Same as Signal" is on).
 * The Raw data block is `graph.nodes.find(n => n.kind === "block" && n.id === SOURCE_ID)`; when it is missing, noise and presum come from `DEFAULT_PARAMS.raw_data`.
 * A new model branch needs a line here.
 */
export function scenarioBranches(scenario: Scenario): ActiveBranches {
  const raw = scenario.graph.nodes.find((n) => n.kind === "block" && n.id === SOURCE_ID);
  const params =
    raw && raw.kind === "block" && raw.instance.block === "raw_data" ? raw.instance.params : DEFAULT_PARAMS.raw_data;
  const noiseOn = scenario.link.radiometry === "radar_equation" && params.noise !== "none";
  const instances = blockInstances(scenario);
  const rangeWindows = blockValues(scenario, instances, "range_compression", "window");
  const rangeFilters = blockValues(scenario, instances, "range_compression", "filter_design");
  const active: Record<string, readonly string[]> = {
    antenna: [scenario.antenna.mode],
    radiometry: [scenario.link.radiometry],
    noise: [noiseOn ? "on" : "off"],
    presum: [Number(params.presum ?? 1) > 1 ? "on" : "off"],
    flight: [scenario.flight.auto ? "auto" : "manual"],
    window: [...new Set([scenario.signal.window, ...rangeWindows])],
    filter_design: [...new Set([scenario.signal.filterDesign, ...rangeFilters])],
    squint: [instances.some((instance) => instance.block === "squint_correction") ? "on" : "off"],
    trajectory: [scenario.trajectory.kind],
  };
  for (const [branch, block, key] of BLOCK_BRANCHES) {
    const values = blockValues(scenario, instances, block, key);
    if (values.length > 0) active[branch] = values;
  }
  return active;
}

/** True when the tag is null, its branch is not in `active`, or its option is one of the active ones. */
export function isActive(tag: ModelBranchTagOut | null, active: ActiveBranches): boolean {
  if (tag === null) return true;
  const options = active[tag.branch];
  return options === undefined || options.includes(tag.option);
}

/** True when every tag of an edge is active. */
export function allActive(tags: readonly ModelBranchTagOut[], active: ActiveBranches): boolean {
  return tags.every((tag) => isActive(tag, active));
}

/** True when both lists hold the same options, or both are missing. */
export function sameOptions(a: readonly string[] | undefined, b: readonly string[] | undefined): boolean {
  if (a === undefined || b === undefined) return a === b;
  return a.length === b.length && a.every((option) => b.includes(option));
}
