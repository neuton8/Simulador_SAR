import { describe, expect, it } from "vitest";
import { modelFixture } from "@/test/modelFixture";
import { chapterGraph } from "./chapterGraph";
import { indexModel } from "./index";
import { nextStep, topoOrder } from "./storySteps";

const model = modelFixture();
const index = indexModel(model);
const COUNTS = [4, 4, 2];

describe("topoOrder (S1)", () => {
  it("O1: c2 cells follow the dataflow, not the declared order", () => {
    expect(topoOrder(chapterGraph(model, index, "c2"))).toEqual(["p.window", "p.mf", "p.filter"]);
  });

  it("O2: c3 has no edge between its cells, so the declared order stays", () => {
    expect(topoOrder(chapterGraph(model, index, "c3"))).toEqual(["p.image", "p.chirp"]);
  });

  it("O3: c1 cells", () => {
    expect(topoOrder(chapterGraph(model, index, "c1"))).toEqual(["p.time", "p.chirp"]);
  });
});

describe("nextStep (S4)", () => {
  it("S4.2: → from the overview opens step 1", () => {
    expect(nextStep({ chapter: 1, step: null }, 1, COUNTS)).toEqual({ chapter: 1, step: 0 });
  });

  it("S4.3: → after the last step opens the next chapter's overview", () => {
    expect(nextStep({ chapter: 1, step: 3 }, 1, COUNTS)).toEqual({ chapter: 2, step: null });
  });

  it("S4.4: ← from step 1 returns to the overview", () => {
    expect(nextStep({ chapter: 1, step: 0 }, -1, COUNTS)).toEqual({ chapter: 1, step: null });
  });

  it("S4.5: ← from an overview opens the previous chapter's last step", () => {
    expect(nextStep({ chapter: 1, step: null }, -1, COUNTS)).toEqual({ chapter: 0, step: 3 });
  });

  it("S4.6: the ends clamp", () => {
    expect(nextStep({ chapter: 2, step: 1 }, 1, COUNTS)).toEqual({ chapter: 2, step: 1 });
    expect(nextStep({ chapter: 0, step: null }, -1, COUNTS)).toEqual({ chapter: 0, step: null });
  });
});
