import { describe, expect, it } from "vitest";
import { DEFAULT_ANTENNA_PARAMS } from "@/lib/scenario/antennaParams";
import { DEFAULT_FLIGHT } from "@/lib/scenario/flight";
import { DEFAULT_LINK_BUDGET } from "@/lib/scenario/linkBudget";
import { toRawDataParams } from "@/lib/scenario/rawDataParams";
import { DEFAULT_SCENE_PARAMS } from "@/lib/scenario/sceneParams";
import { DEFAULT_SIGNAL_PARAMS as S } from "@/lib/scenario/signalParams";
import { DEFAULT_TARGETS } from "@/lib/scenario/targets";
import { testScenario } from "@/test/scenario";
import { addBlockNode, connect, DEFAULT_GRAPH as D, updateInstance } from "./graph";
import { connectedIds, flattenGraph, isConnected, noiseSeed, toProcessingRequest } from "./request";

const POS = { x: 0, y: 0 };

describe("connectedIds", () => {
  it("holds the nodes reachable from the source", () => {
    expect(connectedIds(D)).toEqual(new Set(["raw", "rda", "pta"]));
  });

  it("leaves out an unconnected node", () => {
    expect(connectedIds(addBlockNode(D, "range_fft", POS))).toEqual(new Set(["raw", "rda", "pta"]));
  });

  it("is empty without a source", () => {
    expect(connectedIds({ nodes: D.nodes.slice(1), nextId: 1 }).size).toBe(0);
  });
});

describe("isConnected", () => {
  it("checks the group of a group block", () => {
    const connected = connectedIds(D);
    expect(isConnected(connected, "rda-3")).toBe(true);
    expect(isConnected(connected, "pta")).toBe(true);
    expect(isConnected(connected, "n1-0")).toBe(false);
  });
});

describe("flattenGraph", () => {
  const nodes = flattenGraph(D, S);

  it("expands the group into chained blocks", () => {
    expect(nodes).toHaveLength(9);
    expect(nodes.map((n) => [n.id, n.block, "input" in n ? n.input : "-"])).toEqual([
      ["raw", "raw_data", "-"],
      ["rda-0", "range_fft", "raw"],
      ["rda-1", "range_compression", "rda-0"],
      ["rda-2", "range_ifft", "rda-1"],
      ["rda-3", "azimuth_fft", "rda-2"],
      ["rda-4", "rcmc", "rda-3"],
      ["rda-5", "azimuth_compression", "rda-4"],
      ["rda-6", "azimuth_ifft", "rda-5"],
      ["pta", "point_target_analysis_2d", "rda-6"],
    ]);
  });

  it("gives the source no input key", () => {
    expect("input" in nodes[0]).toBe(false);
    expect(nodes[0]).toEqual({ id: "raw", block: "raw_data", presum: 1, noise: "gaussian", noise_seed: 1 });
  });

  it("flattens the params of a block", () => {
    expect(nodes[2]).toEqual({
      id: "rda-1",
      block: "range_compression",
      input: "rda-0",
      window: "kaiser",
      kaiser_beta: 2.5,
      taylor_nbar: 4,
      taylor_sidelobe_level: 30,
      filter_design: "replica",
    });
  });

  it("puts the Signal values on the blocks that follow it", () => {
    const linked = flattenGraph(D, { ...S, window: "taylor", filterDesign: "analytic" });
    expect(linked[2]).toMatchObject({ window: "taylor", filter_design: "analytic" });
    expect(linked[6]).toMatchObject({ window: "taylor" });
    expect(linked[5]).toEqual({ id: "rda-4", block: "rcmc", input: "rda-3", reference_range: "per_bin" });
  });

  it("walks the graph breadth first and skips unconnected nodes", () => {
    const wired = connect(addBlockNode(D, "range_fft", POS), "raw", "n1");
    expect(flattenGraph(wired, S).map((n) => `${n.id}${"input" in n ? `<${n.input}` : "<-"}`)).toEqual([
      "raw<-",
      "rda-0<raw",
      "rda-1<rda-0",
      "rda-2<rda-1",
      "rda-3<rda-2",
      "rda-4<rda-3",
      "rda-5<rda-4",
      "rda-6<rda-5",
      "n1<raw",
      "pta<rda-6",
    ]);
    expect(flattenGraph(addBlockNode(D, "range_fft", POS), S)).toHaveLength(9);
  });
});

describe("noiseSeed", () => {
  it("is the seed of the default scenario", () => {
    expect(noiseSeed(testScenario())).toBe(1);
  });

  it("is null in the normalized amplitude model", () => {
    expect(noiseSeed(testScenario({ link: { ...DEFAULT_LINK_BUDGET, radiometry: "normalized" } }))).toBeNull();
  });

  it("is null when the raw data noise is off", () => {
    const graph = updateInstance(D, "raw", (i) => ({ ...i, params: { ...i.params, noise: "none" } }));
    expect(noiseSeed(testScenario({ graph }))).toBeNull();
  });

  it("follows the seed of the raw data block", () => {
    const graph = updateInstance(D, "raw", (i) => ({ ...i, params: { ...i.params, noise_seed: 7 } }));
    expect(noiseSeed(testScenario({ graph }))).toBe(7);
  });

  it("is null without a raw data block", () => {
    expect(noiseSeed(testScenario({ graph: { nodes: D.nodes.slice(1), nextId: 1 } }))).toBeNull();
  });
});

describe("toProcessingRequest", () => {
  it("builds the scenario and the flattened nodes", () => {
    const request = toProcessingRequest(testScenario());
    expect(request.scenario).toEqual(
      toRawDataParams(DEFAULT_SCENE_PARAMS, DEFAULT_ANTENNA_PARAMS, S, DEFAULT_TARGETS, DEFAULT_FLIGHT, DEFAULT_LINK_BUDGET),
    );
    expect(request.nodes).toEqual(flattenGraph(D, S));
  });

  it("turns the noise off for the API in the normalized model without changing the graph", () => {
    const scenario = testScenario({ link: { ...DEFAULT_LINK_BUDGET, radiometry: "normalized" } });
    const request = toProcessingRequest(scenario);
    expect(request.nodes[0]).toEqual({ id: "raw", block: "raw_data", presum: 1, noise: "none", noise_seed: 1 });
    const raw = D.nodes[0];
    expect(raw.kind === "block" && raw.instance.params.noise).toBe("gaussian");
  });
});
