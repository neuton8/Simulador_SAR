import type { ModelEdgeOut, ModelNodeOut, ModelOut } from "@/lib/api/client";
import type { ChapterGraph, InputChip } from "./chapterGraph";
import type { ModelIndex } from "./index";
import { topoOrder } from "./storySteps";

export type CellLink =
  | { kind: "cell"; id: string; step: number; title: string; quantities: string[] }
  | { kind: "chapter"; chapter: number; title: string; quantities: string[] };
export interface NotebookCell {
  id: string;
  step: number;
  node: ModelNodeOut;
  uses: InputChip[];
  fedBy: CellLink[];
  feeds: CellLink[];
}

/** Cells in topoOrder; uses from graph.inputs; fedBy/feeds group non-input edges per in-chapter cell or per first chapter (index.chapterOf), in edge order, quantities deduplicated. Chapter link title: `Ch ${i+1} · ${chapter title}`; cell link title: the node title. */
export function notebookCells(model: ModelOut, index: ModelIndex, graph: ChapterGraph): NotebookCell[] {
  const order = topoOrder(graph);
  const steps = new Map(order.map((id, step) => [id, step]));
  const links = (edges: ModelEdgeOut[], pick: (edge: ModelEdgeOut) => string): CellLink[] => {
    const byKey = new Map<string, CellLink>();
    for (const edge of edges) {
      const other = pick(edge);
      if (index.nodes.get(other)?.kind === "input") continue;
      const step = steps.get(other);
      let key: string;
      let make: () => CellLink;
      if (step !== undefined) {
        key = `cell:${other}`;
        make = () => ({ kind: "cell", id: other, step, title: index.nodes.get(other)?.title ?? other, quantities: [] });
      } else {
        const chapter = index.chapterOf.get(other) ?? 0;
        key = `chapter:${chapter}`;
        make = () => ({
          kind: "chapter",
          chapter,
          title: `Ch ${chapter + 1} · ${model.chapters[chapter].title}`,
          quantities: [],
        });
      }
      let link = byKey.get(key);
      if (!link) {
        link = make();
        byKey.set(key, link);
      }
      if (!link.quantities.includes(edge.quantity)) link.quantities.push(edge.quantity);
    }
    return [...byKey.values()];
  };
  const cells: NotebookCell[] = [];
  for (const id of order) {
    const node = index.nodes.get(id);
    if (!node) continue;
    cells.push({
      id,
      step: steps.get(id) ?? 0,
      node,
      uses: graph.inputs.get(id) ?? [],
      fedBy: links(index.incoming.get(id) ?? [], (edge) => edge.source),
      feeds: links(index.outgoing.get(id) ?? [], (edge) => edge.target),
    });
  }
  return cells;
}
