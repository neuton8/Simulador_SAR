import type { ModelEdgeOut, ModelNodeKind, ModelNodeOut, ModelOut } from "@/lib/api/client";

function node(id: string, title: string, kind: ModelNodeKind, lane: string, order: number): ModelNodeOut {
  return {
    id,
    title,
    kind,
    lane,
    order,
    branch: null,
    group: null,
    notes: [],
    param: null,
    primitive: null,
    stage: null,
    step: null,
    role: "",
    review: { status: "unreviewed", date: "", note: "" },
  };
}

function edge(source: string, target: string, quantity: string): ModelEdgeOut {
  return { source, target, quantity, branches: [] };
}

/** A small hand-built equation model (3 chapters, 9 nodes, 11 edges) for the Story tests. */
export function modelFixture(): ModelOut {
  return {
    lanes: [
      { id: "inputs", title: "Inputs" },
      { id: "signal", title: "Signal" },
    ],
    branches: [],
    notes: [],
    unplaced: [],
    unused: [],
    nodes: [
      node("i.fs", "Sampling rate", "input", "inputs", 0),
      node("i.tau", "Pulse duration", "input", "inputs", 1),
      node("i.beta", "Kaiser beta", "input", "inputs", 2),
      node("p.time", "Time axis", "primitive", "signal", 0),
      node("p.chirp", "Chirp", "primitive", "signal", 1),
      node("p.window", "Window", "primitive", "signal", 2),
      node("p.mf", "Matched filter", "primitive", "signal", 3),
      node("p.filter", "Range filtering", "primitive", "signal", 4),
      node("p.image", "Image", "primitive", "signal", 5),
    ],
    edges: [
      edge("i.fs", "p.time", "t_n"),
      edge("i.tau", "p.chirp", "\\tau"),
      edge("p.time", "p.chirp", "t_n"),
      edge("p.time", "p.window", "t_n"),
      edge("i.beta", "p.window", "\\beta"),
      edge("p.chirp", "p.mf", "s(t)"),
      edge("p.window", "p.mf", "w"),
      edge("p.mf", "p.filter", "H"),
      edge("i.fs", "p.filter", "f_s"),
      edge("p.filter", "p.image", "S_{rc}"),
      edge("p.mf", "p.image", "H"),
    ],
    chapters: [
      { id: "c1", title: "Waveform", decide: "", notes: [], nodes: ["i.fs", "i.tau", "p.time", "p.chirp"] },
      { id: "c2", title: "Compression", decide: "", notes: [], nodes: ["p.mf", "i.beta", "p.window", "p.filter"] },
      { id: "c3", title: "Image", decide: "", notes: [], nodes: ["p.image", "p.chirp"] },
    ],
  };
}

/** Node id -> LaTeX for the fixture: "x" for every primitive, "" for every input. */
export const FIXTURE_EQUATIONS: ReadonlyMap<string, string> = new Map(
  modelFixture().nodes.map((n) => [n.id, n.id.startsWith("p.") ? "x" : ""]),
);
