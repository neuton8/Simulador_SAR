import type { ModelEdgeOut, ModelOut } from "@/lib/api/client";
import { isActive, type ActiveBranches } from "./branches";
import {
  downstream,
  filtersActive,
  matchesFilters,
  matchesSearch,
  upstream,
  type ExploreFilters,
  type ModelIndex,
} from "./index";
import type { ModelMode } from "./urlState";

export type Level = "lit" | "normal" | "half" | "faint";
export type Tone = "none" | "selected" | "upstream" | "downstream" | "note";
export interface NodeLook {
  level: Level;
  tone: Tone;
  inactive: boolean;
}
export interface EdgeLook {
  level: Level;
  tone: Tone;
  label: boolean;
  inactive: boolean;
}
export interface LightInput {
  mode: ModelMode;
  chapter: number; // index into model.chapters
  note: string | null; // focused Be aware note (Story)
  selected: string | null;
  hovered: string | null; // ignored in Story
  query: string;
  filters: ExploreFilters;
  active: ActiveBranches;
}
export interface Lights {
  nodes: Map<string, NodeLook>;
  edges: EdgeLook[]; // in model.edges order
}

/** lit / normal -> half, half / faint -> faint. */
export function dim(level: Level): Level {
  return level === "lit" || level === "normal" ? "half" : "faint";
}

type Draft = { level: Level; tone: Tone; label: boolean };

function story(model: ModelOut, index: ModelIndex, input: LightInput) {
  const chapter = model.chapters[input.chapter];
  const current = new Set(chapter?.nodes ?? []);
  const isEarlier = (id: string) => !current.has(id) && (index.chapterOf.get(id) ?? Infinity) < input.chapter;
  const nodes = new Map<string, Draft>();
  for (const node of model.nodes) {
    const level: Level = current.has(node.id) ? "lit" : isEarlier(node.id) ? "half" : "faint";
    const focused = input.note !== null && node.notes.includes(input.note);
    nodes.set(node.id, focused ? { level: "lit", tone: "note", label: false } : { level, tone: "none", label: false });
  }
  const edges: Draft[] = model.edges.map((edge) => {
    const sourceCurrent = current.has(edge.source);
    const targetCurrent = current.has(edge.target);
    if (sourceCurrent && targetCurrent) return { level: "lit", tone: "none", label: true };
    const sourceOk = sourceCurrent || isEarlier(edge.source);
    const targetOk = targetCurrent || isEarlier(edge.target);
    return { level: sourceOk && targetOk ? "half" : "faint", tone: "none", label: false };
  });
  return { nodes, edges };
}

function exploreIdle(model: ModelOut, index: ModelIndex, input: LightInput) {
  const searching = input.query.trim() !== "";
  const filtering = filtersActive(input.filters);
  const matches = (id: string) => {
    const node = index.nodes.get(id);
    if (!node) return false;
    return (!searching || matchesSearch(node, input.query)) && matchesFilters(node, input.filters);
  };
  const narrowed = searching || filtering;
  const nodes = new Map<string, Draft>();
  for (const node of model.nodes) {
    const level: Level = narrowed && !matches(node.id) ? "faint" : "normal";
    nodes.set(node.id, { level, tone: "none", label: false });
  }
  const edges: Draft[] = model.edges.map((edge) => ({
    level: narrowed && !(matches(edge.source) && matches(edge.target)) ? "faint" : "normal",
    tone: "none",
    label: false,
  }));
  const hovered = input.hovered;
  if (hovered !== null && index.nodes.has(hovered)) {
    const neighbours = new Set<string>([hovered]);
    for (const edge of index.incoming.get(hovered) ?? []) neighbours.add(edge.source);
    for (const edge of index.outgoing.get(hovered) ?? []) neighbours.add(edge.target);
    for (const [id, draft] of nodes) {
      draft.level = neighbours.has(id) ? "lit" : draft.level === "normal" ? "half" : draft.level;
    }
    model.edges.forEach((edge: ModelEdgeOut, i) => {
      const touches = edge.source === hovered || edge.target === hovered;
      edges[i] = { level: touches ? "lit" : "faint", tone: "none", label: touches };
    });
  }
  return { nodes, edges };
}

function exploreSelected(model: ModelOut, index: ModelIndex, selected: string) {
  const up = upstream(index, selected);
  const down = downstream(index, selected);
  const nodes = new Map<string, Draft>();
  for (const node of model.nodes) {
    const tone: Tone = up.has(node.id) ? "upstream" : down.has(node.id) ? "downstream" : "none";
    nodes.set(node.id, { level: node.id === selected || tone !== "none" ? "lit" : "faint", tone, label: false });
  }
  const upTargets = new Set([selected, ...up]);
  const downSources = new Set([selected, ...down]);
  const edges: Draft[] = model.edges.map((edge) => {
    const touches = edge.source === selected || edge.target === selected;
    if (upTargets.has(edge.target) && up.has(edge.source)) return { level: "lit", tone: "upstream", label: touches };
    if (downSources.has(edge.source) && down.has(edge.target)) {
      return { level: "lit", tone: "downstream", label: touches };
    }
    return { level: "faint", tone: "none", label: false };
  });
  return { nodes, edges };
}

export function lightModel(model: ModelOut, index: ModelIndex, input: LightInput): Lights {
  const selected = input.selected !== null && index.nodes.has(input.selected) ? input.selected : null;
  const drafts =
    input.mode === "story"
      ? story(model, index, input)
      : selected !== null
        ? exploreSelected(model, index, selected)
        : exploreIdle(model, index, input);
  if (selected !== null) {
    const draft = drafts.nodes.get(selected);
    if (draft) {
      draft.level = "lit";
      draft.tone = "selected";
    }
  }
  const nodes = new Map<string, NodeLook>();
  for (const node of model.nodes) {
    const draft = drafts.nodes.get(node.id) ?? { level: "normal" as Level, tone: "none" as Tone, label: false };
    const inactive = !isActive(node.branch, input.active);
    nodes.set(node.id, { level: inactive ? dim(draft.level) : draft.level, tone: draft.tone, inactive });
  }
  const edges = model.edges.map((edge, i): EdgeLook => {
    const draft = drafts.edges[i];
    const inactive = !isActive(edge.branch, input.active);
    return {
      level: inactive ? dim(draft.level) : draft.level,
      tone: draft.tone,
      label: draft.label,
      inactive,
    };
  });
  return { nodes, edges };
}
