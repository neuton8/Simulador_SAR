import type { ChapterGraph } from "./chapterGraph";

export interface StoryPosition {
  chapter: number;
  step: number | null;
}

/** The chapter's cells in topological order of graph.edges; among ready nodes, the one earliest in graph.nodes first; nodes left over by a cycle follow in declared order. */
export function topoOrder(graph: ChapterGraph): string[] {
  const waiting = new Map<string, number>(graph.nodes.map((node) => [node.id, 0]));
  for (const edge of graph.edges) waiting.set(edge.target, (waiting.get(edge.target) ?? 0) + 1);
  const remaining = new Set(graph.nodes.map((node) => node.id));
  const order: string[] = [];
  while (remaining.size > 0) {
    let next: string | null = null;
    for (const node of graph.nodes) {
      if (remaining.has(node.id) && waiting.get(node.id) === 0) {
        next = node.id;
        break;
      }
    }
    if (next === null) break;
    remaining.delete(next);
    order.push(next);
    for (const edge of graph.edges) {
      if (edge.source === next) waiting.set(edge.target, (waiting.get(edge.target) ?? 0) - 1);
    }
  }
  if (remaining.size > 0) {
    order.push(...graph.nodes.filter((node) => remaining.has(node.id)).map((node) => node.id));
  }
  return order;
}

/** One keypress: dir +1 (→) or -1 (←); counts[i] = number of steps of chapter i. */
export function nextStep(position: StoryPosition, dir: 1 | -1, counts: readonly number[]): StoryPosition {
  const { chapter, step } = position;
  const n = counts[chapter];
  const last = counts.length - 1;
  if (dir === 1) {
    if (step === null) return { chapter, step: n > 0 ? 0 : null };
    if (step < n - 1) return { chapter, step: step + 1 };
    return chapter < last ? { chapter: chapter + 1, step: null } : { chapter, step };
  }
  if (step !== null && step > 0) return { chapter, step: step - 1 };
  if (step === 0) return { chapter, step: null };
  if (chapter > 0) {
    const before = counts[chapter - 1];
    return { chapter: chapter - 1, step: before > 0 ? before - 1 : null };
  }
  return { chapter, step };
}
