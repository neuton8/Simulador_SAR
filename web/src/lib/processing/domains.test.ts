import { describe, expect, it } from "vitest";
import type { DomainsOut } from "@/lib/api/client";
import { testCatalog } from "@/test/catalog";
import { newInstance } from "./blocks";
import {
  acceptedDomains,
  applyProduces,
  connectionProblem,
  domainMismatch,
  fixHint,
  outputDomains,
} from "./domains";
import { addBlockNode, addGroupNode, connect, DEFAULT_GRAPH as D, RDA_BLOCKS } from "./graph";

const C = testCatalog();

function d(range: DomainsOut["range"], azimuth: DomainsOut["azimuth"]): DomainsOut {
  return { range, azimuth };
}

const POS = { x: 0, y: 0 };
/** The default graph plus an unconnected range_fft (n1). */
const a = addBlockNode(D, "range_fft", POS);

describe("acceptedDomains", () => {
  it("is null for the source", () => {
    expect(acceptedDomains(D.nodes[0], C)).toBeNull();
  });

  it("takes the pipeline's domains for a group", () => {
    expect(acceptedDomains(D.nodes[1], C)).toEqual({ range: "time", azimuth: "time" });
  });

  it("takes the first block's domains for a group of an unknown pipeline", () => {
    const group = { ...D.nodes[1], pipeline: "nope", blocks: [newInstance("range_fft")] };
    expect(acceptedDomains(group as typeof D.nodes[1], C)).toEqual({ range: "time", azimuth: null });
  });

  it("is null while the catalog has no entry", () => {
    expect(acceptedDomains(D.nodes[2], { blocks: new Map(), pipelines: new Map() })).toBeNull();
  });
});

describe("applyProduces", () => {
  it("keeps the given domain on an axis the block leaves unchanged", () => {
    expect(applyProduces(d("frequency", null), d("time", "time"))).toEqual(d("frequency", "time"));
  });
});

describe("applyProduces with produces_when (R-PRC-84)", () => {
  it("produces ground on both axes when the param has the named value (S7.1)", () => {
    expect(
      applyProduces(d(null, null), d("time", "time"), {
        produces_when: { param: "grid", value: "ground", produces: { range: "ground", azimuth: "ground" } },
        params: { grid: "ground" },
      }),
    ).toEqual(d("ground", "ground"));
  });
});

describe("outputDomains", () => {
  it.each(["raw", "rda", "pta"])("is time/time for %s in the default graph", (id) => {
    expect(outputDomains(D, id, C)).toEqual(d("time", "time"));
  });

  it("starts from 'any' when the first node of the chain has no input", () => {
    expect(outputDomains(a, "n1", C)).toEqual(d("frequency", null));
  });

  it("is null when the chain does not end at the source", () => {
    const orphan = { ...D, nodes: D.nodes.map((n) => (n.id === "pta" ? { ...n, input: "ghost" } : n)) };
    expect(outputDomains(orphan, "pta", C)).toBeNull();
  });

  it("is null for a loop", () => {
    const looped = connect(connect(addBlockNode(addBlockNode(D, "range_fft", POS), "range_fft", POS), "n2", "n1"), "n1", "n2");
    expect(outputDomains(looped, "n1", C)).toBeNull();
  });

  it("is null when a block of the chain is missing from the catalog", () => {
    expect(outputDomains(D, "rda", testCatalog(["rcmc"]))).toBeNull();
  });

  it("does not need the catalog entry of blocks after the node", () => {
    expect(outputDomains(D, "raw", testCatalog(["rcmc"]))).toEqual(d("time", "time"));
  });
});

describe("domainMismatch", () => {
  it("describes one wrong axis", () => {
    expect(domainMismatch(d("frequency", null), d("time", "time"))).toBe("needs range frequency, got range time");
  });

  it("describes both axes and says 'any' for an unknown one", () => {
    expect(domainMismatch(d("time", "frequency"), d("frequency", null))).toBe(
      "needs range time, got range frequency; needs azimuth frequency, got azimuth any",
    );
  });

  it("is null when everything is accepted", () => {
    expect(domainMismatch(d(null, null), d("frequency", "frequency"))).toBeNull();
    expect(domainMismatch(d("time", "time"), d("time", "time"))).toBeNull();
  });
});

describe("domainMismatch with a ground image (S7.1)", () => {
  it("refuses a time-domain block after a ground image", () => {
    expect(domainMismatch(d("time", "time"), d("ground", "ground"))).toBe(
      "needs range time, got range ground; needs azimuth time, got azimuth ground",
    );
  });

  it("accepts a ground image when the block accepts ground", () => {
    expect(domainMismatch(d("time", "time"), d("ground", "ground"), true)).toBeNull();
  });
});

describe("fixHint", () => {
  it.each([
    [d("frequency", null), d("time", "time"), "Add a Range FFT before it."],
    [d("time", null), d("frequency", "time"), "Add a Range IFFT before it."],
    [d(null, "frequency"), d("time", "time"), "Add an Azimuth FFT before it."],
    [d(null, "time"), d("time", "frequency"), "Add an Azimuth IFFT before it."],
    [d("time", "time"), d("time", "time"), ""],
    [d("frequency", "frequency"), d("time", "time"), "Add a Range FFT before it."],
  ])("accepts %j given %j: %j", (accepts, given, expected) => {
    expect(fixHint(accepts, given)).toBe(expected);
  });
});

describe("connectionProblem", () => {
  it("refuses while the catalog is loading", () => {
    expect(connectionProblem(D, null, "raw", "rda")).toBe("The block catalog is still loading.");
  });

  it("refuses a self-loop, unknown blocks, a wire into raw data and a wire out of the sink", () => {
    expect(connectionProblem(D, C, "rda", "rda")).toBe("A block cannot read its own output.");
    expect(connectionProblem(D, C, "raw", "ghost")).toBe("Unknown block.");
    expect(connectionProblem(D, C, "rda", "raw")).toBe("Raw data has no input.");
    expect(connectionProblem(D, C, "pta", "rda")).toBe("Point-target analysis has no output.");
  });

  it("refuses a wire that would make a loop", () => {
    const graph = connect(addBlockNode(D, "range_fft", POS), "rda", "n1");
    expect(connectionProblem(graph, C, "n1", "rda")).toBe("That wire would make a loop.");
  });

  it("names the target and the fix on a domain mismatch", () => {
    const graph = addBlockNode(D, "range_compression", POS);
    expect(connectionProblem(graph, C, "raw", "n1")).toBe(
      "Range matched filter needs range frequency, got range time. Add a Range FFT before it.",
    );
  });

  it("uses the group title for a group target", () => {
    const graph = addGroupNode(
      connect(addBlockNode(D, "range_fft", POS), "raw", "n1"),
      { name: "rda", title: "RDA", blocks: RDA_BLOCKS },
      POS,
    );
    expect(connectionProblem(graph, C, "n1", "n2")).toBe(
      "RDA needs range time, got range frequency. Add a Range IFFT before it.",
    );
  });

  it("explains an unconnected source with 'any' domains", () => {
    expect(connectionProblem(a, C, "n1", "pta")).toBe(
      "Point-target analysis needs range time, got range frequency; needs azimuth time, got azimuth any. Add a Range IFFT before it.",
    );
  });

  it("allows a wire whose domains match or are unknown", () => {
    expect(connectionProblem(a, C, "raw", "n1")).toBeNull();
    expect(connectionProblem(D, C, "raw", "pta")).toBeNull();
    const ghost = { ...a, nodes: a.nodes.map((n) => (n.id === "n1" ? { ...n, input: "ghost" } : n)) };
    expect(connectionProblem(ghost, C, "n1", "pta")).toBeNull();
    const target = addBlockNode(D, "range_compression", POS);
    expect(connectionProblem(target, testCatalog(["range_compression"]), "raw", "n1")).toBeNull();
  });
});
