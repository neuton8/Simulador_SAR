import type { Edge, Node } from "@xyflow/react";
import type { NodeView } from "@/lib/api/client";
import type { ProcessingCatalog } from "@/lib/api/CatalogProvider";
import { isSource, type BlockInstance } from "@/lib/processing/blocks";
import { connectionProblem } from "@/lib/processing/domains";
import { childId, SOURCE_ID, type ProcessingGraph, type XY } from "@/lib/processing/graph";
import { isConnected } from "@/lib/processing/request";
import { BLOCK_H, BLOCK_W, childPosition, nodeSize, type Size } from "@/lib/processing/layout";
import {
  branchEnds,
  formatPerPixel,
  formatPixels,
  formatSeconds,
  formatTotal,
  fullImageSeconds,
  pathTotal,
  type ApiNodeRef,
} from "@/lib/processing/timing";
import { nodeError, nodeStatus, nodeTiming, type NodeStatus, type ProcessingRun } from "@/lib/useProcessingRun";

// Node data must be type aliases (React Flow requires Record<string, unknown>).
export type BlockNodeData = {
  title: string;
  category: string;
  status: NodeStatus;
  thumbnail: string | null;
  caption: string;
  isSource: boolean;
  isSink: boolean;
  inGroup: boolean;
  drop: DropState | null;
  /** "2.31 s" or "cached · 2.31 s"; empty when hidden. */
  timing: string;
  /** Path total ("total 9.84 s ..."), on the last image node of each branch; empty when hidden. */
  total: string;
  /** Back-projection pixels, time per pixel and full-image estimate; empty when hidden. */
  bpLine: string;
  /** The block's warning from the API (R-PRC-83); empty when none. */
  warning: string;
};
export type AlgorithmNodeData = {
  title: string;
  custom: boolean;
  expanded: boolean;
  count: number;
  status: NodeStatus;
  thumbnail: string | null;
  caption: string;
  drop: DropState | null;
  timing: string;
  total: string;
  bpLine: string;
};
export type BlockFlowNode = Node<BlockNodeData, "block">;
// "group" is a built-in React Flow node type, so a group of blocks is an "algorithm" node.
export type AlgorithmFlowNode = Node<AlgorithmNodeData, "algorithm">;
export type FlowNode = BlockFlowNode | AlgorithmFlowNode;

/** A wire being dragged: the node it starts from and the kind of handle it starts at. */
export interface WireDrag {
  fromId: string;
  fromType: "source" | "target";
}

/** How a card answers the wire being dragged. */
export interface DropState {
  /** "valid": sky ring; "refused": the card fades (the drop then shows connectionProblem's hint). */
  hint: "valid" | "refused";
  /** Handle kind the whole card offers: "target" for a wire from an output, "source" for one from an input; null inside an expanded group. */
  as: "source" | "target" | null;
}

/** How the top-level node `nodeId` answers `drag`; null when no wire is dragged or the wire starts at this node. */
export function dropState(
  graph: ProcessingGraph,
  catalog: ProcessingCatalog | null,
  drag: WireDrag | null,
  nodeId: string,
): DropState | null {
  if (drag === null || drag.fromId === nodeId) return null;
  const forward = drag.fromType === "source";
  const problem = forward
    ? connectionProblem(graph, catalog, drag.fromId, nodeId)
    : connectionProblem(graph, catalog, nodeId, drag.fromId);
  return { hint: problem === null ? "valid" : "refused", as: forward ? "target" : "source" };
}

/** Classes for a card while a wire is dragged (Tailwind; the card root is ours, not xyflow's). */
export function dropClass(drop: DropState | null): string {
  if (drop === null) return "";
  return drop.hint === "valid" ? "ring-2 ring-sky-400/70" : "opacity-40";
}

export interface FlowState {
  catalog: ProcessingCatalog | null;
  run: ProcessingRun;
  /** The API nodes of the request, for the path totals. */
  requestNodes: readonly ApiNodeRef[];
  connected: ReadonlySet<string>;
  selectedId: string | null;
  measured: Readonly<Record<string, Size>>;
  dragged: Readonly<Record<string, XY>>;
  /** The wire being dragged, or null. */
  drag: WireDrag | null;
}

export function aggregateStatus(statuses: NodeStatus[]): NodeStatus {
  if (statuses.includes("running")) return "running";
  if (statuses.includes("queued")) return "queued";
  if (statuses.includes("error")) return "error";
  if (statuses.includes("blocked")) return "blocked";
  if (statuses.length > 0 && statuses.every((s) => s === "done")) return "done";
  if (statuses.includes("pending")) return "pending";
  return "idle";
}

function domainLetter(domain: "time" | "frequency" | "ground" | null): string {
  return domain === "time" ? "t" : domain === "frequency" ? "f" : domain === "ground" ? "g" : "–";
}

function viewCaption(view: NodeView): string {
  return `${view.num_rows}×${view.num_cols} · rg ${domainLetter(view.domains.range)} · az ${domainLetter(view.domains.azimuth)}`;
}

/** "2.31 s", "cached · 2.31 s" or "cached" (stored time unknown). */
function timingText(seconds: number | null | undefined, cached: boolean): string {
  const time = seconds == null ? "" : formatSeconds(seconds);
  if (!cached) return time;
  return time ? `cached · ${time}` : "cached";
}

export function blockData(instance: BlockInstance, flowId: string, inGroup: boolean, state: FlowState): BlockNodeData {
  const meta = state.catalog?.blocks.get(instance.block);
  const connected = isConnected(state.connected, flowId);
  const status = nodeStatus(state.run, flowId, connected);
  const good = state.run.lastGood[flowId];
  let caption = "";
  if (!connected) caption = "Not connected";
  else if (status === "error") caption = nodeError(state.run, flowId) ?? "Error";
  else if (status === "queued") caption = "Queued";
  else if (status === "pending") caption = "Not run";
  else if (status === "blocked") caption = "Blocked by an upstream error";
  else if (good?.view) caption = viewCaption(good.view);
  else if (good?.analysis) {
    const n = good.analysis.targets.length;
    caption = `${n} target${n === 1 ? "" : "s"}`;
  }
  let timing = "";
  let total = "";
  let bpLine = "";
  if (status === "done") {
    const own = nodeTiming(state.run, flowId);
    if (own) timing = timingText(own.compute_seconds, own.cached ?? false);
    const isSink = (block: string) => state.catalog?.blocks.get(block)?.sink ?? false;
    if (branchEnds(state.requestNodes, isSink).includes(flowId)) {
      const timings = Object.fromEntries(state.requestNodes.map((n) => [n.id, nodeTiming(state.run, n.id)]));
      total = formatTotal(pathTotal(state.requestNodes, flowId, timings));
    }
    const pixels = own?.pixels_summed;
    const view = good?.view;
    if (instance.block === "backprojection" && pixels && view && own?.compute_seconds != null) {
      const seconds = own.compute_seconds;
      bpLine = `${formatPixels(pixels)} · ${formatPerPixel(seconds, pixels)}`;
      if (pixels < view.num_rows * view.num_cols) {
        bpLine += ` · full ≈ ${formatSeconds(fullImageSeconds(seconds, pixels, view.num_rows, view.num_cols))}`;
      }
    }
  }
  return {
    title: meta?.title ?? instance.block,
    category: meta?.category ?? "transform",
    status,
    thumbnail: good?.view?.magnitude_png ?? good?.analysis?.targets.find((t) => t.chip_png)?.chip_png ?? null,
    caption,
    isSource: isSource(instance.block),
    isSink: meta?.sink ?? false,
    inGroup,
    drop: null,
    timing,
    total,
    bpLine,
    warning: good?.warning ?? "",
  };
}

/** Sum of the block times of a collapsed group, "cached · " when every block is cached; empty when none is known. */
function groupTiming(groupId: string, count: number, state: FlowState): string {
  const timings = Array.from({ length: count }, (_, i) => nodeTiming(state.run, childId(groupId, i)));
  const known = timings.filter((t) => t?.compute_seconds != null);
  if (known.length === 0) return "";
  const seconds = known.reduce((sum, t) => sum + (t?.compute_seconds ?? 0), 0);
  return timingText(seconds, timings.every((t) => t?.cached));
}

export function toFlowNodes(graph: ProcessingGraph, state: FlowState): FlowNode[] {
  const nodes: FlowNode[] = [];
  for (const node of graph.nodes) {
    const size = nodeSize(node);
    const common = {
      id: node.id,
      position: state.dragged[node.id] ?? node.position,
      width: size.width,
      height: size.height,
      measured: state.measured[node.id],
      selected: node.id === state.selectedId,
    };
    if (node.kind === "block") {
      nodes.push({
        ...common,
        type: "block",
        deletable: node.id !== SOURCE_ID,
        data: { ...blockData(node.instance, node.id, false, state), drop: dropState(graph, state.catalog, state.drag, node.id) },
      });
      continue;
    }
    const inner = node.blocks.map((b, i) => blockData(b, childId(node.id, i), true, state));
    const failed = inner.find((d) => d.status === "error");
    const drop = dropState(graph, state.catalog, state.drag, node.id);
    const last = inner[inner.length - 1];
    const status = aggregateStatus(inner.map((d) => d.status));
    nodes.push({
      ...common,
      type: "algorithm",
      data: {
        title: node.title,
        custom: node.custom,
        expanded: node.expanded,
        count: node.blocks.length,
        status,
        thumbnail: last.thumbnail,
        caption: failed ? `${failed.title}: ${failed.caption}` : `${node.blocks.length} blocks`,
        drop,
        timing: status === "done" ? groupTiming(node.id, node.blocks.length, state) : "",
        total: last.total,
        bpLine: last.bpLine,
      },
    });
    if (!node.expanded) continue;
    node.blocks.forEach((_, i) => {
      const id = childId(node.id, i);
      nodes.push({
        id,
        type: "block",
        parentId: node.id,
        extent: "parent",
        position: childPosition(i),
        width: BLOCK_W,
        height: BLOCK_H,
        measured: state.measured[id],
        selected: id === state.selectedId,
        draggable: false,
        deletable: false,
        connectable: false,
        style: state.drag ? { pointerEvents: "none" } : undefined,
        data: { ...inner[i], drop: drop && { hint: drop.hint, as: null } },
      });
    });
  }
  return nodes;
}

export function toFlowEdges(graph: ProcessingGraph, selectedEdgeId: string | null, locked: boolean): Edge[] {
  const edges: Edge[] = [];
  for (const node of graph.nodes) {
    if (node.input !== null) {
      const id = `e:${node.input}:${node.id}`;
      const selected = id === selectedEdgeId;
      edges.push({
        id,
        source: node.input,
        target: node.id,
        sourceHandle: "out",
        targetHandle: "in",
        selected,
        reconnectable: selected && !locked,
      });
    }
  }
  for (const node of graph.nodes) {
    if (node.kind !== "group" || !node.expanded) continue;
    for (let i = 1; i < node.blocks.length; i++) {
      const source = childId(node.id, i - 1);
      const target = childId(node.id, i);
      edges.push({
        id: `e:${source}:${target}`,
        source,
        target,
        sourceHandle: "out",
        targetHandle: "in",
        reconnectable: false,
        deletable: false,
        selectable: false,
        focusable: false,
      });
    }
  }
  return edges;
}
