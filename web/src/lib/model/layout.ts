import type { ModelOut } from "@/lib/api/client";
import { inputEdges, type ModelIndex } from "./index";

export const LANE_W = 300; // lane with nodes
export const EMPTY_LANE_W = 120; // lane without nodes
export const COLLAPSED_LANE_W = 44; // collapsed lane bar
export const LANE_GAP = 80; // gutter between lanes (brackets and cross-lane edges)
export const LANE_PAD_X = 20; // NODE_W = LANE_W - 2 * LANE_PAD_X = 260
export const NODE_W = 260;
export const HEADER_H = 52; // lane header band; first node at HEADER_H + 12
export const EQUATION_NODE_H = 78;
export const INPUT_ROW_H = 22; // input chip row of an equation node that has inputs
export const INPUT_NODE_H = 34;
export const ROW_GAP = 14;
export const GROUP_LABEL_H = 24; // Inputs lane group label, followed by ROW_GAP / 2
export const LANE_BOTTOM_PAD = 24;

const MIN_HEIGHT = HEADER_H + 160;

export type LaneState = "full" | "empty" | "collapsed";
export interface LaneBox {
  id: string;
  title: string;
  x: number;
  width: number;
  count: number;
  state: LaneState;
}
export interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}
export interface GroupLabelBox {
  id: string;
  title: string;
  x: number;
  y: number;
}
export interface ModelLayout {
  lanes: LaneBox[];
  /** Height shared by every lane background (the tallest lane). */
  height: number;
  /** Boxes of the nodes that are drawn (nodes of collapsed lanes are absent). */
  nodes: Map<string, Box>;
  groupLabels: GroupLabelBox[];
}

/**
 * Lanes left to right in model order; x accumulates the widths (LANE_W / EMPTY_LANE_W / COLLAPSED_LANE_W) plus LANE_GAP.
 * In a full lane, nodes stack by `order` from y = HEADER_H + 12 at x = lane.x + LANE_PAD_X, with height INPUT_NODE_H (inputs) or EQUATION_NODE_H, plus INPUT_ROW_H when the node has input edges, separated by ROW_GAP.
 * In the Inputs lane, a group label (id `group:<title>`) is placed before the first input of each group (its `group` differs from the previous input's) and takes GROUP_LABEL_H + ROW_GAP / 2.
 * height = max over lanes of the content bottom + LANE_BOTTOM_PAD (at least HEADER_H + 160).
 */
export function layoutModel(model: ModelOut, index: ModelIndex, collapsed: ReadonlySet<string>): ModelLayout {
  const lanes: LaneBox[] = [];
  const nodes = new Map<string, Box>();
  const groupLabels: GroupLabelBox[] = [];
  let x = 0;
  let bottom = MIN_HEIGHT - LANE_BOTTOM_PAD;
  for (const lane of model.lanes) {
    const members = index.laneNodes.get(lane.id) ?? [];
    const state: LaneState =
      members.length === 0 ? "empty" : collapsed.has(lane.id) ? "collapsed" : "full";
    const width = state === "empty" ? EMPTY_LANE_W : state === "collapsed" ? COLLAPSED_LANE_W : LANE_W;
    lanes.push({ id: lane.id, title: lane.title, x, width, count: members.length, state });
    if (state === "full") {
      let y = HEADER_H + 12;
      let previousGroup: string | null | undefined;
      for (const node of members) {
        if (node.kind === "input" && node.group && node.group !== previousGroup) {
          groupLabels.push({ id: `group:${node.group}`, title: node.group, x: x + LANE_PAD_X, y });
          y += GROUP_LABEL_H + ROW_GAP / 2;
        }
        if (node.kind === "input") previousGroup = node.group;
        const height =
          node.kind === "input"
            ? INPUT_NODE_H
            : EQUATION_NODE_H + (inputEdges(index, node.id).length > 0 ? INPUT_ROW_H : 0);
        nodes.set(node.id, { x: x + LANE_PAD_X, y, width: NODE_W, height });
        y += height + ROW_GAP;
      }
      bottom = Math.max(bottom, y - ROW_GAP);
    }
    x += width + LANE_GAP;
  }
  return { lanes, height: bottom + LANE_BOTTOM_PAD, nodes, groupLabels };
}

export type EdgeRoute = "forward" | "backward" | "same";

/** `<` forward, `>` backward, `=` same. */
export function edgeRoute(sourceLane: number, targetLane: number): EdgeRoute {
  if (sourceLane < targetLane) return "forward";
  if (sourceLane > targetLane) return "backward";
  return "same";
}

/** Gutter offset of a same-lane bracket: 14 + 6 * min(|Δorder| - 1, 8), so longer brackets nest outside shorter ones (max 62 < LANE_GAP). */
export function bracketOffset(sourceOrder: number, targetOrder: number): number {
  return 14 + 6 * Math.min(Math.max(Math.abs(targetOrder - sourceOrder) - 1, 0), 8);
}
