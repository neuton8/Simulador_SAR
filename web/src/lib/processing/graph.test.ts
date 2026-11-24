import { beforeAll, describe, expect, it } from "vitest";
import { DEFAULT_PARAMS, newInstance } from "./blocks";
import {
  addBlockNode,
  addGroupNode,
  blockCount,
  blockDisabledReason,
  childId,
  connect,
  DEFAULT_GRAPH as D,
  defaultParamsFor,
  disconnect,
  instanceOf,
  instanceRef,
  moveNodes,
  outputId,
  parseGraph,
  type ProcessingGraph,
  RDA_BLOCKS,
  realDataGraph,
  RDA_SQUINT_BLOCKS,
  removeNodes,
  restoreGroup,
  SQUINT_GRAPH,
  toggleGroupExpanded,
  ungroup,
  updateInstance,
} from "./graph";

/** The default graph as it comes back from storage: plain JSON that a test can mutate. */
function stored() {
  return JSON.parse(JSON.stringify(D));
}

function rawNode(): Record<string, unknown> {
  return { kind: "block", id: "raw", input: null, position: { x: 0, y: 0 }, instance: { block: "raw_data", params: {} } };
}

function fftNode(id: string, input: string | null): Record<string, unknown> {
  return { kind: "block", id, input, position: { x: 0, y: 0 }, instance: { block: "range_fft", params: {} } };
}

/** A raw node followed by a chain of k range_fft nodes. */
function chain(k: number) {
  const nodes = [rawNode()];
  for (let i = 1; i <= k; i += 1) nodes.push(fftNode(`n${i}`, i === 1 ? "raw" : `n${i - 1}`));
  return { nodes, nextId: 1 };
}

function withN5(nextId: unknown) {
  return { nodes: [rawNode(), fftNode("n5", "raw")], nextId };
}

describe("default graphs", () => {
  it("lays out raw data, the RDA group and the point-target analysis in a row", () => {
    expect(D.nodes.map((n) => [n.id, n.input, n.position])).toEqual([
      ["raw", null, { x: 0, y: 0 }],
      ["rda", "raw", { x: 256, y: 0 }],
      ["pta", "rda", { x: 536, y: 0 }],
    ]);
    expect(D.nextId).toBe(1);
  });

  it("swaps the RDA for the Squinted RDA in the squint graph", () => {
    const group = SQUINT_GRAPH.nodes[1];
    expect(group.kind).toBe("group");
    if (group.kind !== "group") return;
    expect(group.pipeline).toBe("rda_squint");
    expect(group.title).toBe("Squinted RDA");
    expect(group.blocks.map((b) => b.block)).toEqual(RDA_SQUINT_BLOCKS);
    expect(SQUINT_GRAPH.nodes[0]).toBe(D.nodes[0]);
    expect(SQUINT_GRAPH.nodes[2]).toBe(D.nodes[2]);
  });
});

describe("ids and counts", () => {
  it("childId joins the group id and the block index", () => {
    expect(childId("rda", 2)).toBe("rda-2");
  });

  it("outputId is the node itself or the last block of a group", () => {
    expect(outputId(D.nodes[0])).toBe("raw");
    expect(outputId(D.nodes[1])).toBe("rda-6");
  });

  it("blockCount counts the blocks inside groups", () => {
    expect(blockCount(D)).toBe(9);
    expect(blockCount(SQUINT_GRAPH)).toBe(10);
  });
});

describe("instanceRef", () => {
  it.each([
    ["raw", ["raw", null]],
    ["rda-3", ["rda", 3]],
  ])("resolves %s", (id, expected) => {
    const ref = instanceRef(D, id);
    expect(ref && [ref.node.id, ref.index]).toEqual(expected);
  });

  it.each(["rda-7", "rda-x", "raw-0", "nope", "rda--1"])("returns null for %s", (id) => {
    expect(instanceRef(D, id)).toBeNull();
  });
});

describe("instanceOf", () => {
  it("returns the instance of a block node", () => {
    expect(instanceOf({ node: D.nodes[0], index: null })).toBe((D.nodes[0] as { instance: unknown }).instance);
  });

  it("returns the indexed block of a group", () => {
    const group = D.nodes[1];
    if (group.kind !== "group") throw new Error("expected a group");
    expect(instanceOf({ node: group, index: 0 })).toBe(group.blocks[0]);
  });

  it("returns null for a whole group", () => {
    expect(instanceOf({ node: D.nodes[1], index: null })).toBeNull();
  });
});

describe("addBlockNode", () => {
  it("appends an unconnected block with the next id", () => {
    const graph = addBlockNode(D, "range_fft", { x: 10, y: 20 });
    expect(graph.nodes).toHaveLength(4);
    expect(graph.nodes[3]).toEqual({
      kind: "block",
      id: "n1",
      input: null,
      position: { x: 10, y: 20 },
      instance: { block: "range_fft", params: { zero_padding: true }, followSignal: false },
    });
    expect(graph.nextId).toBe(2);
    expect(D.nodes).toHaveLength(3);
  });
});

describe("addGroupNode", () => {
  it("appends a collapsed group of fresh blocks", () => {
    const graph = addGroupNode(D, { name: "rda", title: "RDA", blocks: RDA_BLOCKS }, { x: 1, y: 2 });
    const node = graph.nodes[3];
    expect(node.kind).toBe("group");
    if (node.kind !== "group") return;
    expect(node.id).toBe("n1");
    expect(node.input).toBeNull();
    expect(node.position).toEqual({ x: 1, y: 2 });
    expect(node.pipeline).toBe("rda");
    expect(node.title).toBe("RDA");
    expect(node.expanded).toBe(false);
    expect(node.custom).toBe(false);
    expect(node.blocks.map((b) => b.block)).toEqual(RDA_BLOCKS);
    expect(graph.nextId).toBe(2);
  });
});

describe("connect and disconnect", () => {
  it("connect sets the input of the target", () => {
    const graph = connect(addBlockNode(D, "range_fft", { x: 0, y: 0 }), "raw", "n1");
    expect(graph.nodes.find((n) => n.id === "n1")?.input).toBe("raw");
  });

  it("disconnect clears the input without touching the original", () => {
    const graph = disconnect(D, "rda");
    expect(graph.nodes[1].input).toBeNull();
    expect(D.nodes[1].input).toBe("raw");
  });
});

describe("removeNodes", () => {
  it("removes a node and disconnects its readers", () => {
    expect(removeNodes(D, ["rda"]).nodes.map((n) => [n.id, n.input])).toEqual([
      ["raw", null],
      ["pta", null],
    ]);
  });

  it("never removes the source", () => {
    expect(removeNodes(D, ["raw"]).nodes.map((n) => n.id)).toEqual(["raw", "rda", "pta"]);
  });
});

describe("moveNodes", () => {
  it("moves the named nodes to rounded positions", () => {
    const graph = moveNodes(D, { pta: { x: 10.4, y: -3.6 } });
    expect(graph.nodes[2].position).toEqual({ x: 10, y: -4 });
    expect(graph.nodes[0].position).toEqual(D.nodes[0].position);
    expect(graph.nodes[1].position).toEqual(D.nodes[1].position);
  });
});

describe("toggleGroupExpanded", () => {
  it("expands the group and pushes the nodes to its right", () => {
    const graph = toggleGroupExpanded(D, "rda");
    expect(graph.nodes.map((n) => [n.id, n.position.x])).toEqual([
      ["raw", 0],
      ["rda", 256],
      ["pta", 1888],
    ]);
    const group = graph.nodes[1];
    expect(group.kind === "group" && group.expanded).toBe(true);
  });

  it("toggling twice restores the graph", () => {
    expect(toggleGroupExpanded(toggleGroupExpanded(D, "rda"), "rda")).toEqual(D);
  });

  it("ignores a block and an unknown id", () => {
    expect(toggleGroupExpanded(D, "raw")).toBe(D);
    expect(toggleGroupExpanded(D, "nope")).toBe(D);
  });
});

describe("ungroup", () => {
  it("replaces the group with wired blocks in a row", () => {
    const graph = ungroup(D, "rda");
    expect(
      graph.nodes.map((n) => [n.id, n.input, n.position.x, n.kind === "block" ? n.instance.block : null]),
    ).toEqual([
      ["raw", null, 0, "raw_data"],
      ["n1", "raw", 256, "range_fft"],
      ["n2", "n1", 480, "range_compression"],
      ["n3", "n2", 704, "range_ifft"],
      ["n4", "n3", 928, "azimuth_fft"],
      ["n5", "n4", 1152, "rcmc"],
      ["n6", "n5", 1376, "azimuth_compression"],
      ["n7", "n6", 1600, "azimuth_ifft"],
      ["pta", "n7", 1856, "point_target_analysis_2d"],
    ]);
    expect(graph.nextId).toBe(8);
  });

  it("copies the params of the blocks", () => {
    const group = D.nodes[1];
    const created = ungroup(D, "rda").nodes[1];
    if (group.kind !== "group" || created.kind !== "block") throw new Error("unexpected node kinds");
    expect(created.instance.params).toEqual(group.blocks[0].params);
    expect(created.instance.params).not.toBe(group.blocks[0].params);
  });

  it("ignores a block", () => {
    expect(ungroup(D, "raw")).toBe(D);
  });
});

describe("updateInstance", () => {
  const setBeta = (i: ReturnType<typeof newInstance>) => ({ ...i, params: { ...i.params, kaiser_beta: 5 } });

  it("marks the group custom when a group block is edited", () => {
    const graph = updateInstance(D, "rda-1", setBeta);
    const group = graph.nodes[1];
    const original = D.nodes[1];
    if (group.kind !== "group" || original.kind !== "group") throw new Error("expected groups");
    expect(group.custom).toBe(true);
    expect(group.blocks[1].params.kaiser_beta).toBe(5);
    expect(group.blocks[0]).toBe(original.blocks[0]);
  });

  it("returns the same graph for an unknown id", () => {
    expect(updateInstance(D, "zzz", (i) => i)).toBe(D);
  });

  it("does not mark the group custom when it addresses the whole group", () => {
    const group = updateInstance(D, "rda", (i) => i).nodes[1];
    expect(group.kind === "group" && group.custom).toBe(false);
  });

  it("edits a block node in place", () => {
    const graph = updateInstance(D, "raw", (i) => ({ ...i, params: { ...i.params, noise_seed: 7 } }));
    const raw = graph.nodes[0];
    expect(raw.kind === "block" && raw.instance.params.noise_seed).toBe(7);
  });
});

describe("restoreGroup", () => {
  it("resets the blocks and clears the custom flag", () => {
    const edited = updateInstance(D, "rda-1", (i) => ({ ...i, params: { ...i.params, kaiser_beta: 5 } }));
    const group = restoreGroup(edited, "rda").nodes[1];
    if (group.kind !== "group") throw new Error("expected a group");
    expect(group.custom).toBe(false);
    expect(group.blocks[1].params.kaiser_beta).toBe(2.5);
  });
});

describe("parseGraph", () => {
  it("round-trips the default graph", () => {
    expect(parseGraph(stored())).toEqual(D);
  });

  it.each([
    ["null", null],
    ["an empty object", {}],
    ["nodes that are not a list", { nodes: "x" }],
  ])("falls back to the default for %s", (_, value) => {
    expect(parseGraph(value)).toBe(D);
  });

  it("replaces invalid params by their defaults", () => {
    const graph = stored();
    graph.nodes[0].instance.params.presum = 99;
    graph.nodes[0].instance.params.noise = "bogus";
    delete graph.nodes[0].instance.followSignal;
    const raw = parseGraph(graph).nodes[0];
    expect(raw.kind === "block" && raw.instance).toEqual({
      block: "raw_data",
      params: { presum: 1, noise: "gaussian", noise_seed: 1 },
      followSignal: false,
    });
  });

  it("keeps valid params, drops unknown keys and fills missing ones", () => {
    const graph = stored();
    const block = graph.nodes[1].blocks[1];
    block.followSignal = false;
    block.params.window = "hann";
    delete block.params.taylor_nbar;
    block.params.extra = 1;
    const group = parseGraph(graph).nodes[1];
    if (group.kind !== "group") throw new Error("expected a group");
    expect(group.blocks[1]).toEqual({
      block: "range_compression",
      params: {
        window: "hann",
        kaiser_beta: 2.5,
        taylor_nbar: 4,
        taylor_sidelobe_level: 30,
        filter_design: "replica",
      },
      followSignal: false,
    });
  });

  it.each([
    [
      "an unknown block",
      (g: ReturnType<typeof stored>) => {
        g.nodes[2].instance.block = "nope";
      },
    ],
    [
      "a duplicate id",
      (g: ReturnType<typeof stored>) => {
        g.nodes[2].id = "rda";
      },
    ],
    [
      "no source",
      (g: ReturnType<typeof stored>) => {
        g.nodes.shift();
        g.nodes[0].input = null;
      },
    ],
    [
      "a source that has an input",
      (g: ReturnType<typeof stored>) => {
        g.nodes[0].input = "pta";
      },
    ],
    [
      "a source that is not called raw",
      (g: ReturnType<typeof stored>) => {
        g.nodes[0].id = "src";
        g.nodes[1].input = "src";
      },
    ],
    [
      "an input from the sink",
      (g: ReturnType<typeof stored>) => {
        g.nodes.push(fftNode("n1", "pta"));
      },
    ],
    [
      "an unknown input",
      (g: ReturnType<typeof stored>) => {
        g.nodes[2].input = "ghost";
      },
    ],
    [
      "a loop",
      (g: ReturnType<typeof stored>) => {
        g.nodes.push(fftNode("n1", "n2"), fftNode("n2", "n1"));
      },
    ],
    [
      "a sink inside a group",
      (g: ReturnType<typeof stored>) => {
        g.nodes[1].blocks.push({ block: "point_target_analysis_2d", params: {} });
      },
    ],
    [
      "a source inside a group",
      (g: ReturnType<typeof stored>) => {
        g.nodes[1].blocks.unshift({ block: "raw_data", params: {} });
      },
    ],
    [
      "an empty group",
      (g: ReturnType<typeof stored>) => {
        g.nodes[1].blocks = [];
      },
    ],
    [
      "an id with a dash",
      (g: ReturnType<typeof stored>) => {
        g.nodes[2].id = "a-b";
      },
    ],
    [
      "an id of 41 characters",
      (g: ReturnType<typeof stored>) => {
        g.nodes[2].id = "a".repeat(41);
      },
    ],
    [
      "a non-numeric position",
      (g: ReturnType<typeof stored>) => {
        g.nodes[2].position = { x: "1", y: 0 };
      },
    ],
  ])("falls back to the default for %s", (_, mutate) => {
    const graph = stored();
    mutate(graph);
    expect(parseGraph(graph)).toBe(D);
  });

  it("accepts 32 blocks and refuses 33", () => {
    const accepted = parseGraph(chain(31));
    expect(blockCount(accepted)).toBe(32);
    expect(accepted.nextId).toBe(32);
    expect(parseGraph(chain(32))).toBe(D);
  });

  it.each([
    [1, 6],
    [9, 9],
    [-3, 6],
    ["x", 6],
    [2.5, 6],
  ])("derives nextId %s -> %s from the node ids", (nextId, expected) => {
    expect(parseGraph(withN5(nextId)).nextId).toBe(expected);
  });

  it("takes nextId 1 for a graph with only the source", () => {
    const only = (nextId: unknown) => ({ nodes: [rawNode()], nextId });
    expect(parseGraph(only("x")).nextId).toBe(1);
    expect(parseGraph(only(2.5)).nextId).toBe(1);
  });
});


describe("graph with a real data source (S5.3)", () => {
  let real: ProcessingGraph;
  beforeAll(() => {
    real = realDataGraph("ers1");
  });

  it("disables the point-target analysis with the reason", () => {
    expect(blockDisabledReason(real, "point_target_analysis_2d")).toBe("point-target analysis needs simulated targets");
  });

  it("allows every other block, and every block on the simulated graph", () => {
    expect(blockDisabledReason(real, "backprojection")).toBeNull();
    expect(blockDisabledReason(real, "range_fft")).toBeNull();
    for (const block of Object.keys(DEFAULT_PARAMS) as (keyof typeof DEFAULT_PARAMS)[]) {
      expect(blockDisabledReason(D, block)).toBeNull();
    }
  });

  it("defaults new back-projection nodes to the full region", () => {
    expect(defaultParamsFor(real, "backprojection").region).toBe("full");
    expect(defaultParamsFor(real, "range_fft")).toEqual(DEFAULT_PARAMS.range_fft);
    expect(defaultParamsFor(D, "backprojection")).toEqual(DEFAULT_PARAMS.backprojection);
  });

  it("is the dataset, the RDA group and nothing else", () => {
    expect(real.nodes.map((n) => [n.id, n.input])).toEqual([
      ["raw", null],
      ["rda", "raw"],
    ]);
    const source = real.nodes[0];
    expect(source.kind === "block" && [source.instance.block, source.instance.params]).toEqual([
      "real_data",
      { dataset: "ers1" },
    ]);
  });

  it("round-trips through parseGraph", () => {
    const parsed = parseGraph(JSON.parse(JSON.stringify(real)));
    expect(parsed).toEqual(real);
    expect(parsed).not.toEqual(D);
  });
});
