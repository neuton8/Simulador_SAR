import type { GraphNodeModel, XY } from "./graph";

export const BLOCK_W = 184;
export const BLOCK_H = 180;
/** Collapsed group. */
export const GROUP_W = 208;
export const GROUP_H = 180;
/** Between top-level nodes of the default graph. */
export const COLUMN_GAP = 72;
/** Between blocks of an expanded group (and of an ungrouped row). */
export const CHILD_GAP = 40;
export const FRAME_PAD = 16;
export const FRAME_HEADER = 44;

export interface Size {
  width: number;
  height: number;
}

/** Frame of an expanded group of `count` blocks. */
export function expandedSize(count: number): Size {
  return {
    width: 2 * FRAME_PAD + count * BLOCK_W + (count - 1) * CHILD_GAP,
    height: FRAME_HEADER + BLOCK_H + FRAME_PAD,
  };
}

/** Position of block `index` inside its expanded group, relative to the group. */
export function childPosition(index: number): XY {
  return { x: FRAME_PAD + index * (BLOCK_W + CHILD_GAP), y: FRAME_HEADER };
}

export function nodeSize(node: GraphNodeModel): Size {
  if (node.kind === "block") return { width: BLOCK_W, height: BLOCK_H };
  return node.expanded ? expandedSize(node.blocks.length) : { width: GROUP_W, height: GROUP_H };
}
