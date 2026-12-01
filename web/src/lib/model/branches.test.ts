import { describe, expect, it } from "vitest";
import { addBlockNode, connect, DEFAULT_GRAPH as D, SQUINT_GRAPH, updateInstance } from "@/lib/processing/graph";
import { DEFAULT_ANTENNA_PARAMS } from "@/lib/scenario/antennaParams";
import { DEFAULT_FLIGHT } from "@/lib/scenario/flight";
import { DEFAULT_LINK_BUDGET } from "@/lib/scenario/linkBudget";
import { testScenario } from "@/test/scenario";
import { allActive, isActive, sameOptions, scenarioBranches } from "./branches";

const DEFAULT_ACTIVE: Record<string, string[]> = {
  antenna: ["ideal"],
  radiometry: ["radar_equation"],
  noise: ["on"],
  presum: ["off"],
  flight: ["auto"],
  window: ["kaiser"],
  filter_design: ["replica"],
  squint: ["off"],
  azimuth_window: ["kaiser"],
  rcmc_reference: ["per_bin"],
  azimuth_reference: ["per_bin"],
  trajectory: ["straight"],
};

describe("scenarioBranches", () => {
  it("selects the default options for the default scenario", () => {
    expect(scenarioBranches(testScenario())).toEqual(DEFAULT_ACTIVE);
  });

  it("is always on the straight trajectory, as the browser scenario has none yet (R-MDL-89)", () => {
    expect(scenarioBranches(testScenario()).trajectory).toEqual(["straight"]);
  });

  it("selects the helical option for a helical trajectory (R-MDL-89)", () => {
    const helix = { kind: "helical", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 };
    expect(scenarioBranches(testScenario({ trajectory: helix } as never)).trajectory).toEqual(["helical"]);
  });

  it("turns squint on when the graph holds a squint correction", () => {
    expect(scenarioBranches(testScenario({ graph: SQUINT_GRAPH })).squint).toEqual(["on"]);
  });

  it("adds the window and filter design of a block that does not follow the Signal", () => {
    const graph = updateInstance(D, "rda-1", (i) => ({
      ...i,
      followSignal: false,
      params: { ...i.params, window: "hann", filter_design: "analytic" },
    }));
    expect(scenarioBranches(testScenario({ graph }))).toEqual({
      ...DEFAULT_ACTIVE,
      window: ["kaiser", "hann"],
      filter_design: ["replica", "analytic"],
    });
  });

  it("leaves out the block branches of blocks that are absent", () => {
    const active = scenarioBranches(testScenario({ graph: { nodes: [D.nodes[0]], nextId: 1 } }));
    const blockBranches = ["azimuth_window", "rcmc_reference", "azimuth_reference"];
    expect(active).toEqual(Object.fromEntries(Object.entries(DEFAULT_ACTIVE).filter(([key]) => !blockBranches.includes(key))));
  });

  it("follows the antenna, radiometry, presum and flight settings", () => {
    const graph = updateInstance(D, "raw", (i) => ({ ...i, params: { ...i.params, presum: 4 } }));
    const scenario = testScenario({
      graph,
      link: { ...DEFAULT_LINK_BUDGET, radiometry: "normalized" },
      flight: { ...DEFAULT_FLIGHT, auto: false },
      antenna: { ...DEFAULT_ANTENNA_PARAMS, mode: "array" },
    });
    expect(scenarioBranches(scenario)).toEqual({
      ...DEFAULT_ACTIVE,
      antenna: ["array"],
      radiometry: ["normalized"],
      noise: ["off"],
      presum: ["on"],
      flight: ["manual"],
    });
  });

  it("reads the noise from the defaults when there is no raw data block", () => {
    const graph = { nodes: D.nodes.slice(1), nextId: 1 };
    expect(scenarioBranches(testScenario({ graph })).noise).toEqual(["on"]);
  });

  it("turns the noise off when the raw data noise is off", () => {
    const graph = updateInstance(D, "raw", (i) => ({ ...i, params: { ...i.params, noise: "none" } }));
    expect(scenarioBranches(testScenario({ graph })).noise).toEqual(["off"]);
  });

  it("lists the reference ranges of every RCMC block", () => {
    const graph = connect(
      updateInstance(addBlockNode(D, "rcmc", { x: 0, y: 0 }), "n1", (i) => ({
        ...i,
        params: { reference_range: "scene_centre" },
      })),
      "raw",
      "n1",
    );
    expect(scenarioBranches(testScenario({ graph })).rcmc_reference).toEqual(["per_bin", "scene_centre"]);
  });
});

describe("isActive", () => {
  it("is true without a tag", () => {
    expect(isActive(null, {})).toBe(true);
  });

  it("is false for an option that is not active", () => {
    expect(isActive({ branch: "window", option: "hann" }, { window: ["kaiser"] })).toBe(false);
  });

  it("is true when the branch is missing or the option is active", () => {
    expect(isActive({ branch: "window", option: "hann" }, {})).toBe(true);
    expect(isActive({ branch: "window", option: "hann" }, { window: ["hann", "kaiser"] })).toBe(true);
  });
});

describe("allActive", () => {
  it("is true without tags", () => {
    expect(allActive([], {})).toBe(true);
  });

  it("needs every tag to be active", () => {
    const tags = [
      { branch: "window", option: "kaiser" },
      { branch: "noise", option: "on" },
    ];
    expect(allActive(tags, { window: ["kaiser"], noise: ["off"] })).toBe(false);
    expect(allActive(tags, { window: ["kaiser"], noise: ["on"] })).toBe(true);
  });
});

describe("sameOptions", () => {
  it("compares option lists regardless of order", () => {
    expect(sameOptions(undefined, undefined)).toBe(true);
    expect(sameOptions(["a"], undefined)).toBe(false);
    expect(sameOptions(["a", "b"], ["b", "a"])).toBe(true);
    expect(sameOptions(["a"], ["a", "b"])).toBe(false);
  });
});
