"use client";

import {
  Background,
  BackgroundVariant,
  Controls,
  ReactFlow,
  ReactFlowProvider,
  useNodesInitialized,
  useReactFlow,
} from "@xyflow/react";
import { useCallback, useEffect, useMemo, useRef } from "react";
import type { ModelMode } from "@/lib/model/urlState";
import { EquationNode } from "./EquationNode";
import type { ModelFlowEdge, ModelFlowNode } from "./flow";
import { InputNode } from "./InputNode";
import { GroupLabelNode, LaneNode } from "./LaneNode";
import { ModelActions } from "./ModelActions";
import { ModelEdge } from "./ModelEdge";

export interface ModelCanvasProps {
  nodes: ModelFlowNode[];
  edges: ModelFlowEdge[];
  mode: ModelMode;
  /** Ids to fit in Story. */
  chapterNodes: string[];
  /** `${mode}:${chapterId}`: a change refits in Story. */
  chapterKey: string;
  /** Center this node when key changes. */
  pan: { id: string; key: number } | null;
  /** Refit the whole graph when it changes. */
  fitAllKey: number;
  /** Right fit padding 420px instead of 24px. */
  detailsOpen: boolean;
  /** Only equation and input nodes. */
  onNodeClick: (id: string) => void;
  onNodeHover: (id: string | null) => void;
  /** Pane or lane background. */
  onPaneClick: () => void;
  onToggleLane: (laneId: string) => void;
  /** A click on an input chip of a card. */
  onChipClick: (id: string) => void;
}

const NODE_TYPES = { equation: EquationNode, input: InputNode, lane: LaneNode, groupLabel: GroupLabelNode };
const EDGE_TYPES = { model: ModelEdge };

function Canvas({
  nodes,
  edges,
  mode,
  chapterNodes,
  chapterKey,
  pan,
  fitAllKey,
  detailsOpen,
  onNodeClick,
  onNodeHover,
  onPaneClick,
  onToggleLane,
  onChipClick,
}: ModelCanvasProps) {
  const { fitView, setCenter, getZoom, getInternalNode } = useReactFlow();
  const initialized = useNodesInitialized();
  const fittedChapter = useRef<string | null>(null);
  const fittedAll = useRef(0);
  const pannedKey = useRef(0);

  const padding = useCallback(
    () => ({ left: "360px", right: detailsOpen ? "420px" : "24px", top: "24px", bottom: "24px" }) as const,
    [detailsOpen],
  );

  // Story: fit the chapter's nodes whenever the chapter (or the mode) changes.
  useEffect(() => {
    if (!initialized || mode !== "story" || fittedChapter.current === chapterKey) return;
    const frame = window.requestAnimationFrame(() => {
      const first = fittedChapter.current === null;
      fittedChapter.current = chapterKey;
      void fitView({
        nodes: chapterNodes.map((id) => ({ id })),
        padding: padding(),
        duration: first ? 0 : 400,
        maxZoom: 1.1,
      });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [initialized, mode, chapterKey, chapterNodes, fitView, padding]);

  // Refit the whole graph.
  useEffect(() => {
    if (!initialized || fitAllKey === fittedAll.current) return;
    const frame = window.requestAnimationFrame(() => {
      fittedAll.current = fitAllKey;
      void fitView({ padding: padding(), duration: 400 });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [initialized, fitAllKey, fitView, padding]);

  // Center a node: the free area between the left panel (360 px) and the details panel (420 px) sits 30 px left of the centre.
  useEffect(() => {
    if (!initialized || !pan || pan.key === pannedKey.current) return;
    const frame = window.requestAnimationFrame(() => {
      const node = getInternalNode(pan.id);
      if (!node) return;
      pannedKey.current = pan.key;
      const zoom = Math.max(getZoom(), 0.9);
      const width = node.measured.width ?? 0;
      const height = node.measured.height ?? 0;
      const { x, y } = node.internals.positionAbsolute;
      void setCenter(x + width / 2 + 30 / zoom, y + height / 2, { zoom, duration: 400 });
    });
    return () => window.cancelAnimationFrame(frame);
  }, [initialized, pan, getInternalNode, getZoom, setCenter]);

  const actions = useMemo(
    () => ({ toggleLane: onToggleLane, selectNode: onChipClick }),
    [onToggleLane, onChipClick],
  );

  return (
    <ModelActions.Provider value={actions}>
      <ReactFlow
        nodes={nodes}
        edges={edges}
        nodeTypes={NODE_TYPES}
        edgeTypes={EDGE_TYPES}
        nodesDraggable={false}
        nodesConnectable={false}
        elementsSelectable={false}
        onNodeClick={(_event, node) => {
          if (node.type === "equation" || node.type === "input") onNodeClick(node.id);
          else onPaneClick();
        }}
        onNodeMouseEnter={(_event, node) => {
          if (node.type === "equation" || node.type === "input") onNodeHover(node.id);
        }}
        onNodeMouseLeave={(_event, node) => {
          if (node.type === "equation" || node.type === "input") onNodeHover(null);
        }}
        onPaneClick={onPaneClick}
        colorMode="dark"
        minZoom={0.1}
        maxZoom={2}
        style={{ backgroundColor: "transparent" }}
      >
        <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="rgba(255,255,255,0.12)" />
        <Controls
          position="bottom-right"
          showInteractive={false}
          style={detailsOpen ? { marginRight: "25.5rem" } : undefined}
        />
      </ReactFlow>
    </ModelActions.Provider>
  );
}

export function ModelCanvas(props: ModelCanvasProps) {
  return (
    <ReactFlowProvider>
      <Canvas {...props} />
    </ReactFlowProvider>
  );
}
