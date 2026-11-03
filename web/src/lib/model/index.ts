import type {
  ModelEdgeOut,
  ModelNodeKind,
  ModelNodeOut,
  ModelNoteOut,
  ModelOut,
  ReviewStatus,
} from "@/lib/api/client";

/** Lookups of the equation model built once per catalog. */
export interface ModelIndex {
  nodes: Map<string, ModelNodeOut>;
  /** Edges into / out of each node id, in model order. */
  incoming: Map<string, ModelEdgeOut[]>;
  outgoing: Map<string, ModelEdgeOut[]>;
  /** Lane id -> position left to right. */
  laneIndex: Map<string, number>;
  /** Lane id -> its nodes sorted by `order`. */
  laneNodes: Map<string, ModelNodeOut[]>;
  /** Node id -> index of the first chapter that lists it (every node is in one, validate_model). */
  chapterOf: Map<string, number>;
  /** Note id -> the note. */
  notes: Map<string, ModelNoteOut>;
  /** Primitive name -> its first node id (primitive nodes only; the FFT/IFFT have one node per block). */
  primitiveNode: Map<string, string>;
}

export function indexModel(model: ModelOut): ModelIndex {
  const nodes = new Map(model.nodes.map((node) => [node.id, node]));
  const incoming = new Map<string, ModelEdgeOut[]>();
  const outgoing = new Map<string, ModelEdgeOut[]>();
  for (const node of model.nodes) {
    incoming.set(node.id, []);
    outgoing.set(node.id, []);
  }
  for (const edge of model.edges) {
    incoming.get(edge.target)?.push(edge);
    outgoing.get(edge.source)?.push(edge);
  }
  const laneIndex = new Map(model.lanes.map((lane, i) => [lane.id, i]));
  const laneNodes = new Map<string, ModelNodeOut[]>(model.lanes.map((lane) => [lane.id, []]));
  for (const node of model.nodes) laneNodes.get(node.lane)?.push(node);
  for (const list of laneNodes.values()) list.sort((a, b) => a.order - b.order);
  const chapterOf = new Map<string, number>();
  model.chapters.forEach((chapter, i) => {
    for (const id of chapter.nodes) if (!chapterOf.has(id)) chapterOf.set(id, i);
  });
  const primitiveNode = new Map<string, string>();
  for (const node of model.nodes) {
    if (node.kind === "primitive" && node.primitive && !primitiveNode.has(node.primitive)) primitiveNode.set(node.primitive, node.id);
  }
  return {
    nodes,
    incoming,
    outgoing,
    laneIndex,
    laneNodes,
    chapterOf,
    notes: new Map(model.notes.map((note) => [note.id, note])),
    primitiveNode,
  };
}

function reach(next: Map<string, ModelEdgeOut[]>, pick: (edge: ModelEdgeOut) => string, id: string): Set<string> {
  const seen = new Set<string>();
  const queue = [id];
  for (let head = 0; head < queue.length; head++) {
    for (const edge of next.get(queue[head]) ?? []) {
      const other = pick(edge);
      if (other === id || seen.has(other)) continue;
      seen.add(other);
      queue.push(other);
    }
  }
  return seen;
}

/** Ids of every node `id` depends on, transitively (excludes `id`). Breadth-first over `incoming`. */
export function upstream(index: ModelIndex, id: string): Set<string> {
  return reach(index.incoming, (edge) => edge.source, id);
}

/** Ids of every node that depends on `id`, transitively (excludes `id`). Breadth-first over `outgoing`. */
export function downstream(index: ModelIndex, id: string): Set<string> {
  return reach(index.outgoing, (edge) => edge.target, id);
}

/** Case-insensitive substring match of the trimmed query on title, id, primitive, param and role; an empty query matches nothing. */
export function matchesSearch(node: ModelNodeOut, query: string): boolean {
  const needle = query.trim().toLowerCase();
  if (needle === "") return false;
  return [node.title, node.id, node.primitive, node.param, node.role].some(
    (text) => text != null && text.toLowerCase().includes(needle),
  );
}

export interface ExploreFilters {
  review: ReviewStatus | "any";
  kind: ModelNodeKind | "any";
  notesOnly: boolean;
}
export const NO_FILTERS: ExploreFilters = { review: "any", kind: "any", notesOnly: false };

/** True when any field differs from NO_FILTERS. */
export function filtersActive(filters: ExploreFilters): boolean {
  return filters.review !== NO_FILTERS.review || filters.kind !== NO_FILTERS.kind || filters.notesOnly;
}

/** Review and kind equal (or "any"), and at least one note when notesOnly. */
export function matchesFilters(node: ModelNodeOut, filters: ExploreFilters): boolean {
  if (filters.review !== "any" && node.review.status !== filters.review) return false;
  if (filters.kind !== "any" && node.kind !== filters.kind) return false;
  if (filters.notesOnly && node.notes.length === 0) return false;
  return true;
}

/** True when the edge leaves an input node. */
export function isInputEdge(index: ModelIndex, edge: ModelEdgeOut): boolean {
  return index.nodes.get(edge.source)?.kind === "input";
}

/** Edges into `id` that come from input nodes, in model order. */
export function inputEdges(index: ModelIndex, id: string): ModelEdgeOut[] {
  return (index.incoming.get(id) ?? []).filter((edge) => isInputEdge(index, edge));
}
