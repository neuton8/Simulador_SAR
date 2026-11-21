import { describe, expect, it } from "vitest";
import { modelFixture } from "@/test/modelFixture";
import { chapterGraph } from "./chapterGraph";
import { indexModel } from "./index";

const model = modelFixture();
const index = indexModel(model);

describe("chapterGraph nodes and edges (S1)", () => {
  it("S1.1: c2 draws exactly its listed nodes in declared order", () => {
    expect(chapterGraph(model, index, "c2").nodes.map((n) => n.id)).toEqual(["p.mf", "p.window", "p.filter"]);
  });

  it("S1.2: a shared node is drawn in every chapter that lists it", () => {
    expect(chapterGraph(model, index, "c3").nodes.map((n) => n.id)).toEqual(["p.image", "p.chirp"]);
  });

  it("S1.3: c2 keeps only the edges between its own nodes, in edge order", () => {
    expect(chapterGraph(model, index, "c2").edges.map((e) => `${e.source}→${e.target}`)).toEqual([
      "p.window→p.mf",
      "p.mf→p.filter",
    ]);
  });
});

describe("chapterGraph chips (S2)", () => {
  it("S2.1: c2 has one entry chip, for chapter 1; inputs make no chip", () => {
    const { entry } = chapterGraph(model, index, "c2");
    expect(entry).toHaveLength(1);
    expect(entry[0]).toMatchObject({ kind: "chapter", chapter: 0, chapters: [0], quantities: ["t_n", "s(t)"] });
  });

  it("S2.2: c2 has one merged exit chip, used later in chapter 3", () => {
    const { exit } = chapterGraph(model, index, "c2");
    expect(exit).toHaveLength(1);
    expect(exit[0]).toMatchObject({ id: "exit", kind: "later", chapter: null, chapters: [2], quantities: ["S_{rc}", "H"] });
  });

  it("S2.3: a later chapter can feed an earlier one (c3 exits to chapter 2)", () => {
    const { exit } = chapterGraph(model, index, "c3");
    expect(exit).toHaveLength(1);
    expect(exit[0]).toMatchObject({ id: "exit", kind: "later", chapters: [1], quantities: ["s(t)"] });
  });

  it("S2.4: c2 chip edges list entry chips, then the exit chip, each in chapter node order", () => {
    const { chipEdges } = chapterGraph(model, index, "c2");
    expect(chipEdges.map((e) => `${e.source}→${e.target} ${e.quantities.join(",")}`)).toEqual([
      "entry:0→p.mf s(t)",
      "entry:0→p.window t_n",
      "p.mf→exit H",
      "p.filter→exit S_{rc}",
    ]);
  });
});

describe("chapterGraph inputs (S2.5)", () => {
  it("S2.5: input nodes become chips of the cards that use them", () => {
    const c2 = chapterGraph(model, index, "c2");
    expect(c2.inputs.get("p.window")).toMatchObject([{ id: "i.beta", tex: "\\beta" }]);
    expect(c2.inputs.get("p.filter")).toMatchObject([{ id: "i.fs", tex: "f_s" }]);
    expect(c2.inputs.get("p.mf")).toEqual([]);
    const c1 = chapterGraph(model, index, "c1");
    expect(c1.nodes.map((n) => n.id)).toEqual(["p.time", "p.chirp"]);
    expect(c1.inputs.get("p.chirp")).toMatchObject([{ id: "i.tau", tex: "\\tau" }]);
  });
});
