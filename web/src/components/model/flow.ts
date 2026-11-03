import type { Edge, Node } from "@xyflow/react";
import type {
  ModelOut,
  PrimitiveOut,
  ReviewStatus,
  StageOut,
} from "@/lib/api/client";
import { inputEdges, type ModelIndex } from "@/lib/model/index";
import {
  bracketOffset,
  edgeRoute,
  GROUP_LABEL_H,
  NODE_W,
  type EdgeRoute,
  type LaneState,
  type ModelLayout,
} from "@/lib/model/layout";
import type { EdgeLook, Level, Lights, NodeLook, Tone } from "@/lib/model/lighting";

/** An input an equation card uses; a click selects the input node. */
export type InputChip = { id: string; title: string; tex: string; inactive: boolean };

// Node data must be type aliases (React Flow requires Record<string, unknown>), as in components/processing/flow.ts.
export type EquationNodeData = {
  title: string;
  kind: "primitive" | "step";
  equation: string;
  inputs: InputChip[];
  review: ReviewStatus;
  notes: number;
  branch: string | null;
  look: NodeLook;
};
export type InputNodeData = {
  title: string;
  symbol: string;
  unit: string;
  review: ReviewStatus;
  notes: number;
  branch: string | null;
  look: NodeLook;
};
export type LaneNodeData = { title: string; count: number; state: LaneState; collapsible: boolean };
export type GroupLabelNodeData = { title: string };
export type ModelEdgeData = { route: EdgeRoute; offset: number; quantity: string; look: EdgeLook };
export type EquationFlowNode = Node<EquationNodeData, "equation">;
export type InputFlowNode = Node<InputNodeData, "input">;
export type LaneFlowNode = Node<LaneNodeData, "lane">;
export type GroupLabelFlowNode = Node<GroupLabelNodeData, "groupLabel">;
export type ModelFlowNode = EquationFlowNode | InputFlowNode | LaneFlowNode | GroupLabelFlowNode;
export type ModelFlowEdge = Edge<ModelEdgeData, "model">;

export const LANE_PREFIX = "lane:";

export interface ModelFlowInput {
  model: ModelOut;
  index: ModelIndex;
  layout: ModelLayout;
  lights: Lights;
  catalog: Map<string, PrimitiveOut> | null;
  stages: Map<string, StageOut> | null;
  collapsible: boolean; // Explore
}

const LEVEL_RANK: Record<Level, number> = { lit: 3, normal: 2, half: 1, faint: 0 };

const FIXED = { draggable: false, selectable: false, connectable: false } as const;

export function toModelFlow({
  model,
  index,
  layout,
  lights,
  catalog,
  stages,
  collapsible,
}: ModelFlowInput): { nodes: ModelFlowNode[]; edges: ModelFlowEdge[] } {
  const nodes: ModelFlowNode[] = [];
  for (const lane of layout.lanes) {
    nodes.push({
      id: `${LANE_PREFIX}${lane.id}`,
      type: "lane",
      position: { x: lane.x, y: 0 },
      width: lane.width,
      height: layout.height,
      zIndex: 0,
      ...FIXED,
      data: { title: lane.title, count: lane.count, state: lane.state, collapsible },
    });
  }
  for (const label of layout.groupLabels) {
    nodes.push({
      id: label.id,
      type: "groupLabel",
      position: { x: label.x, y: label.y },
      width: NODE_W,
      height: GROUP_LABEL_H,
      zIndex: 1,
      ...FIXED,
      data: { title: label.title },
    });
  }
  const branchTitle = (node: { branch: { branch: string; option: string } | null }): string | null => {
    if (!node.branch) return null;
    const branch = model.branches.find((b) => b.id === node.branch?.branch);
    return branch?.options.find((o) => o.id === node.branch?.option)?.title ?? null;
  };
  const edgeIndex = new Map(model.edges.map((edge, i) => [edge, i]));
  const fallbackLook: NodeLook = { level: "normal", tone: "none", inactive: false };
  for (const [id, box] of layout.nodes) {
    const node = index.nodes.get(id);
    if (!node) continue;
    const common = {
      position: { x: box.x, y: box.y },
      width: box.width,
      height: box.height,
      zIndex: 1,
      ...FIXED,
    };
    const look = lights.nodes.get(id) ?? fallbackLook;
    if (node.kind === "input") {
      const param = node.stage ? stages?.get(node.stage)?.params.find((p) => p.name === node.param) : undefined;
      nodes.push({
        id,
        type: "input",
        ...common,
        data: {
          title: node.title,
          symbol: param?.symbol ?? "",
          unit: param?.unit ?? "",
          review: node.review.status,
          notes: node.notes.length,
          branch: branchTitle(node),
          look,
        },
      });
    } else {
      const equation =
        node.kind === "primitive"
          ? ((node.primitive ? catalog?.get(node.primitive)?.equation : undefined) ?? "")
          : ((node.stage
              ? stages?.get(node.stage)?.steps.find((s) => s.title === node.step)?.equation
              : undefined) ?? "");
      nodes.push({
        id,
        type: "equation",
        ...common,
        data: {
          title: node.title,
          kind: node.kind,
          equation,
          inputs: inputEdges(index, id).map((edge) => ({
            id: edge.source,
            title: index.nodes.get(edge.source)?.title ?? edge.source,
            tex: edge.quantity,
            inactive: Boolean(
              lights.edges[edgeIndex.get(edge) ?? -1]?.inactive || lights.nodes.get(edge.source)?.inactive,
            ),
          })),
          review: node.review.status,
          notes: node.notes.length,
          branch: branchTitle(node),
          look,
        },
      });
    }
  }

  const drawn = (id: string): string => {
    const node = index.nodes.get(id);
    return node && !layout.nodes.has(id) ? `${LANE_PREFIX}${node.lane}` : id;
  };
  const laneOf = (id: string): string => {
    if (id.startsWith(LANE_PREFIX)) return id.slice(LANE_PREFIX.length);
    return index.nodes.get(id)?.lane ?? "";
  };
  interface Group {
    source: string;
    target: string;
    quantities: string[];
    look: EdgeLook;
    allInactive: boolean;
    anyLabel: boolean;
    sourceOrder: number;
    targetOrder: number;
  }
  const groups = new Map<string, Group>();
  model.edges.forEach((edge, i) => {
    const look = lights.edges[i];
    if (!look.shown) return;
    const source = drawn(edge.source);
    const target = drawn(edge.target);
    if (source === target) return;
    const key = `${source}->${target}`;
    const group = groups.get(key);
    if (!group) {
      groups.set(key, {
        source,
        target,
        quantities: [edge.quantity],
        look: { ...look },
        allInactive: look.inactive,
        anyLabel: look.label,
        sourceOrder: index.nodes.get(edge.source)?.order ?? 0,
        targetOrder: index.nodes.get(edge.target)?.order ?? 0,
      });
      return;
    }
    if (!group.quantities.includes(edge.quantity)) group.quantities.push(edge.quantity);
    if (LEVEL_RANK[look.level] > LEVEL_RANK[group.look.level]) group.look = { ...look };
    group.allInactive &&= look.inactive;
    group.anyLabel ||= look.label;
  });

  const edges: ModelFlowEdge[] = [];
  for (const group of groups.values()) {
    const route = edgeRoute(
      index.laneIndex.get(laneOf(group.source)) ?? 0,
      index.laneIndex.get(laneOf(group.target)) ?? 0,
    );
    const handles =
      route === "forward"
        ? { sourceHandle: "out-right", targetHandle: "in-left" }
        : route === "backward"
          ? { sourceHandle: "out-left", targetHandle: "in-right" }
          : { sourceHandle: "out-right", targetHandle: "in-right" };
    const tone: Tone = group.look.tone;
    const look: EdgeLook = { level: group.look.level, tone, label: group.anyLabel, inactive: group.allInactive, shown: true };
    edges.push({
      id: `e:${group.source}->${group.target}`,
      type: "model",
      source: group.source,
      target: group.target,
      ...handles,
      selectable: false,
      focusable: false,
      zIndex: look.level === "lit" ? 2 : 0,
      data: {
        route,
        offset: route === "same" ? bracketOffset(group.sourceOrder, group.targetOrder) : 0,
        quantity: group.quantities.join(",\\ "),
        look,
      },
    });
  }
  return { nodes, edges };
}
