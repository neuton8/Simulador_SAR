import type { ModelOut } from "@/lib/api/client";

export type ModelMode = "story" | "explore";
export interface ModelUrlState {
  mode: ModelMode;
  chapter: string;
  node: string | null;
}

/** mode: "explore" only when the param says so, else "story"; chapter: a known chapter id, else the first chapter's id ("" without chapters); node: a known node id, else null. */
export function parseModelUrl(params: { get(name: string): string | null }, model: ModelOut): ModelUrlState {
  const mode: ModelMode = params.get("mode") === "explore" ? "explore" : "story";
  const chapterParam = params.get("chapter");
  const chapter =
    model.chapters.find((c) => c.id === chapterParam)?.id ?? model.chapters[0]?.id ?? "";
  const nodeParam = params.get("node");
  const node = nodeParam !== null && model.nodes.some((n) => n.id === nodeParam) ? nodeParam : null;
  return { mode, chapter, node };
}

/** "/model?mode=…&chapter=…" plus "&node=…" when a node is set (URLSearchParams order: mode, chapter, node). */
export function modelUrl(state: ModelUrlState): string {
  const query = new URLSearchParams();
  query.set("mode", state.mode);
  query.set("chapter", state.chapter);
  if (state.node !== null) query.set("node", state.node);
  return `/model?${query.toString()}`;
}
