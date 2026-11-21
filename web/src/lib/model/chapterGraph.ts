import type { ModelEdgeOut, ModelNodeOut, ModelOut } from "@/lib/api/client";
import type { ModelIndex } from "./index";

export type ChipKind = "chapter" | "later";
export interface Chip {
  id: string;
  side: "entry" | "exit";
  kind: ChipKind;
  /** The chapter an entry chip stands for; null on the exit chip. */
  chapter: number | null;
  title: string;
  /** Chapter indexes the chip stands for, ascending: [chapter] for an entry chip, every consuming chapter for the exit chip. */
  chapters: number[];
  quantities: string[];
}
export interface ChipEdge {
  source: string;
  target: string;
  quantities: string[];
}
export interface InputChip {
  id: string;
  title: string;
  tex: string;
}
export interface ChapterGraph {
  chapter: number;
  /** The chapter's listed nodes that are not inputs, in declared order. */
  nodes: ModelNodeOut[];
  /** Model edges between those nodes, in model order. */
  edges: ModelEdgeOut[];
  entry: Chip[];
  exit: Chip[];
  chipEdges: ChipEdge[];
  /** Per node of `nodes`: the input nodes feeding it (model order); every node has an entry. */
  inputs: Map<string, InputChip[]>;
}

/** The chapter's own nodes and edges, the inputs shown on its cards, and its entry chips plus one "Used later in" exit chip. Chip ids: "entry:<chapterIndex>", "exit". */
export function chapterGraph(model: ModelOut, index: ModelIndex, chapterId: string): ChapterGraph {
  const chapter = model.chapters.findIndex((c) => c.id === chapterId);
  const listed = model.chapters[chapter].nodes;
  const nodes: ModelNodeOut[] = [];
  for (const id of listed) {
    const node = index.nodes.get(id);
    if (node && node.kind !== "input") nodes.push(node);
  }
  const members = new Set(nodes.map((node) => node.id));
  const edges = model.edges.filter((e) => members.has(e.source) && members.has(e.target));

  const inputs = new Map<string, InputChip[]>(nodes.map((node) => [node.id, []]));
  for (const edge of model.edges) {
    const source = index.nodes.get(edge.source);
    if (source?.kind === "input" && members.has(edge.target)) {
      inputs.get(edge.target)?.push({ id: source.id, title: source.title, tex: edge.quantity });
    }
  }

  const entryChips = new Map<number, Chip>();
  const entryEdges = new Map<string, ChipEdge>();
  const exitEdges = new Map<string, ChipEdge>();
  const exitChip: Chip = {
    id: "exit",
    side: "exit",
    kind: "later",
    chapter: null,
    title: "Used later in",
    chapters: [],
    quantities: [],
  };
  const addUnique = <T,>(list: T[], value: T) => {
    if (!list.includes(value)) list.push(value);
  };
  const chipEdgeFor = (map: Map<string, ChipEdge>, source: string, target: string): ChipEdge => {
    const key = `${source}\u0000${target}`;
    let chipEdge = map.get(key);
    if (!chipEdge) {
      chipEdge = { source, target, quantities: [] };
      map.set(key, chipEdge);
    }
    return chipEdge;
  };

  for (const edge of model.edges) {
    const sourceIn = members.has(edge.source);
    const targetIn = members.has(edge.target);
    if (targetIn && !sourceIn) {
      if (index.nodes.get(edge.source)?.kind === "input") continue;
      const i = index.chapterOf.get(edge.source) ?? 0;
      let chip = entryChips.get(i);
      if (!chip) {
        chip = {
          id: `entry:${i}`,
          side: "entry",
          kind: "chapter",
          chapter: i,
          title: `Ch ${i + 1} · ${model.chapters[i].title}`,
          chapters: [i],
          quantities: [],
        };
        entryChips.set(i, chip);
      }
      addUnique(chip.quantities, edge.quantity);
      addUnique(chipEdgeFor(entryEdges, chip.id, edge.target).quantities, edge.quantity);
    } else if (sourceIn && !targetIn) {
      addUnique(exitChip.chapters, index.chapterOf.get(edge.target) ?? 0);
      addUnique(exitChip.quantities, edge.quantity);
      addUnique(chipEdgeFor(exitEdges, edge.source, exitChip.id).quantities, edge.quantity);
    }
  }
  exitChip.chapters.sort((a, b) => a - b);

  const entry = [...entryChips.values()].sort((a, b) => (a.chapter ?? 0) - (b.chapter ?? 0));
  const exit = exitChip.chapters.length > 0 ? [exitChip] : [];
  const position = (id: string) => listed.indexOf(id);
  const chipEdges: ChipEdge[] = [];
  for (const chip of entry) {
    chipEdges.push(
      ...[...entryEdges.values()]
        .filter((e) => e.source === chip.id)
        .sort((a, b) => position(a.target) - position(b.target)),
    );
  }
  chipEdges.push(...[...exitEdges.values()].sort((a, b) => position(a.source) - position(b.source)));
  return { chapter, nodes, edges, entry, exit, chipEdges, inputs };
}
