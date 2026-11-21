import { describe, expect, it } from "vitest";
import { modelFixture } from "@/test/modelFixture";
import { chapterGraph } from "./chapterGraph";
import { indexModel } from "./index";
import { notebookCells } from "./notebook";

const model = modelFixture();
const index = indexModel(model);
const cellsOf = (chapterId: string) => notebookCells(model, index, chapterGraph(model, index, chapterId));
const cell = (chapterId: string, id: string) => {
  const found = cellsOf(chapterId).find((c) => c.id === id);
  if (!found) throw new Error(`no cell ${id}`);
  return found;
};

describe("notebookCells (S2)", () => {
  it("N1: c2 cells and steps", () => {
    expect(cellsOf("c2").map((c) => [c.id, c.step])).toEqual([
      ["p.window", 0],
      ["p.mf", 1],
      ["p.filter", 2],
    ]);
  });

  it("N2: the window cell", () => {
    const c = cell("c2", "p.window");
    expect(c.uses).toHaveLength(1);
    expect(c.uses[0]).toMatchObject({ id: "i.beta", tex: "\\beta" });
    expect(c.fedBy).toHaveLength(1);
    expect(c.fedBy[0]).toMatchObject({ kind: "chapter", chapter: 0, quantities: ["t_n"] });
    expect(c.feeds).toHaveLength(1);
    expect(c.feeds[0]).toMatchObject({ kind: "cell", id: "p.mf", step: 1, quantities: ["w"] });
  });

  it("N3: the matched filter cell", () => {
    const c = cell("c2", "p.mf");
    expect(c.uses).toHaveLength(0);
    expect(c.fedBy).toHaveLength(2);
    expect(c.fedBy[0]).toMatchObject({ kind: "chapter", chapter: 0, quantities: ["s(t)"] });
    expect(c.fedBy[1]).toMatchObject({ kind: "cell", id: "p.window", step: 0, quantities: ["w"] });
    expect(c.feeds).toHaveLength(2);
    expect(c.feeds[0]).toMatchObject({ kind: "cell", id: "p.filter", step: 2, quantities: ["H"] });
    expect(c.feeds[1]).toMatchObject({ kind: "chapter", chapter: 2, quantities: ["H"] });
  });

  it("N4: the range filtering cell", () => {
    const c = cell("c2", "p.filter");
    expect(c.uses).toHaveLength(1);
    expect(c.uses[0]).toMatchObject({ id: "i.fs", tex: "f_s" });
    expect(c.fedBy).toHaveLength(1);
    expect(c.fedBy[0]).toMatchObject({ kind: "cell", id: "p.mf", step: 1, quantities: ["H"] });
    expect(c.feeds).toHaveLength(1);
    expect(c.feeds[0]).toMatchObject({ kind: "chapter", chapter: 2, quantities: ["S_{rc}"] });
  });

  it("N5: the chirp cell of c3", () => {
    const c = cell("c3", "p.chirp");
    expect(c.uses).toHaveLength(1);
    expect(c.uses[0]).toMatchObject({ id: "i.tau", tex: "\\tau" });
    expect(c.fedBy).toHaveLength(1);
    expect(c.fedBy[0]).toMatchObject({ kind: "chapter", chapter: 0, quantities: ["t_n"] });
    expect(c.feeds).toHaveLength(1);
    expect(c.feeds[0]).toMatchObject({ kind: "chapter", chapter: 1, quantities: ["s(t)"] });
  });
});
