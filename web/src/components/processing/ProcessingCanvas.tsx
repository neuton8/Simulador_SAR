"use client";

import {
  Background,
  BackgroundVariant,
  Controls,
  ReactFlow,
  ReactFlowProvider,
  useConnection,
  useReactFlow,
  type Connection,
  type Edge,
  type EdgeChange,
  type FinalConnectionState,
  type HandleType,
  type NodeChange,
} from "@xyflow/react";
import { useEffect, useMemo, useState, type DragEvent } from "react";
import type { ProcessingCatalog } from "@/lib/api/CatalogProvider";
import { useScenarioLocked } from "@/lib/jobStore";
import { connectionProblem } from "@/lib/processing/domains";
import {
  addBlockNode,
  addGroupNode,
  blockDisabledReason,
  blockCount,
  connect,
  disconnect,
  MAX_BLOCKS,
  moveNodes,
  removeNodes,
  SOURCE_ID,
  toggleGroupExpanded,
  type ProcessingGraph,
  type XY,
} from "@/lib/processing/graph";
import { BLOCK_H, BLOCK_W, GROUP_H, GROUP_W, type Size } from "@/lib/processing/layout";
import type { ApiNodeRef } from "@/lib/processing/timing";
import type { ProcessingRun } from "@/lib/useProcessingRun";
import { AlgorithmNode } from "./AlgorithmNode";
import { BlockNode } from "./BlockNode";
import { CanvasActions } from "./CanvasActions";
import { toFlowEdges, toFlowNodes, type FlowNode, type WireDrag } from "./flow";
import { DRAG_TYPE, Palette, type PaletteItem } from "./Palette";
import { WireLine } from "./Ports";

export interface ProcessingCanvasProps {
  graph: ProcessingGraph;
  catalog: ProcessingCatalog | null;
  run: ProcessingRun;
  /** The API nodes of the request, for the path totals on the cards. */
  requestNodes: readonly ApiNodeRef[];
  connected: ReadonlySet<string>;
  selectedId: string | null;
  onSelect: (id: string | null) => void;
  onGraphChange: (graph: ProcessingGraph) => void;
  onReset: () => void;
  /** Saves the image of a card (block id or group child id) as a PNG. */
  onSaveImage: (flowId: string) => Promise<void>;
}

const NODE_TYPES = { block: BlockNode, algorithm: AlgorithmNode };

function Canvas({
  graph,
  catalog,
  run,
  requestNodes,
  connected,
  selectedId,
  onSelect,
  onGraphChange,
  onReset,
  onSaveImage,
}: ProcessingCanvasProps) {
  const { screenToFlowPosition, fitView } = useReactFlow();
  const locked = useScenarioLocked();
  const [measured, setMeasured] = useState<Record<string, Size>>({});
  const [dragged, setDragged] = useState<Record<string, XY>>({});
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);
  const [hint, setHint] = useState<{ text: string; key: number } | null>(null);

  useEffect(() => {
    if (!hint) return;
    const id = window.setTimeout(() => setHint(null), 4000);
    return () => window.clearTimeout(id);
  }, [hint]);

  const showHint = (text: string) => setHint({ text, key: Date.now() });

  // Only the start of a drag matters (not every pointer move), so select a string key.
  const dragKey = useConnection((c) => (c.inProgress ? `${c.fromNode.id}|${c.fromHandle.type}` : null));
  const drag = useMemo<WireDrag | null>(() => {
    if (dragKey === null) return null;
    const [fromId, fromType] = dragKey.split("|");
    return { fromId, fromType: fromType === "target" ? "target" : "source" };
  }, [dragKey]);

  const nodes = useMemo(
    () => toFlowNodes(graph, { catalog, run, requestNodes, connected, selectedId, measured, dragged, drag }),
    [graph, catalog, run, requestNodes, connected, selectedId, measured, dragged, drag],
  );
  const edges = useMemo(() => toFlowEdges(graph, selectedEdgeId, locked), [graph, selectedEdgeId, locked]);

  const onNodesChange = (changes: NodeChange<FlowNode>[]) => {
    const nextMeasured: Record<string, Size> = {};
    const nextDragged: Record<string, XY> = {};
    const finished: Record<string, XY> = {};
    let next = selectedId;
    for (const change of changes) {
      if (change.type === "dimensions" && change.dimensions) {
        nextMeasured[change.id] = change.dimensions;
      } else if (change.type === "position" && change.position) {
        if (change.dragging) nextDragged[change.id] = change.position;
        else finished[change.id] = change.position;
      } else if (change.type === "select") {
        if (change.selected) next = change.id;
        else if (change.id === next) next = null;
      }
    }
    const finishedIds = Object.keys(finished);
    if (Object.keys(nextMeasured).length > 0) setMeasured((previous) => ({ ...previous, ...nextMeasured }));
    if (Object.keys(nextDragged).length > 0 || finishedIds.length > 0) {
      setDragged((previous) => {
        const merged = { ...previous, ...nextDragged };
        for (const id of finishedIds) delete merged[id];
        return merged;
      });
    }
    if (finishedIds.length > 0) onGraphChange(moveNodes(graph, finished));
    if (next !== selectedId) onSelect(next);
  };

  const onEdgesChange = (changes: EdgeChange[]) => {
    let next = selectedEdgeId;
    for (const change of changes) {
      if (change.type !== "select") continue;
      if (change.selected) next = change.id;
      else if (change.id === next) next = null;
    }
    if (next !== selectedEdgeId) setSelectedEdgeId(next);
  };

  const isValidConnection = (c: { source: string; target: string }) =>
    connectionProblem(graph, catalog, c.source, c.target) === null;

  const onConnect = (c: Connection) => {
    if (connectionProblem(graph, catalog, c.source, c.target) === null) {
      onGraphChange(connect(graph, c.source, c.target));
    }
  };

  const onConnectEnd = (_event: MouseEvent | TouchEvent, state: FinalConnectionState) => {
    if (state.isValid !== false || !state.fromNode || !state.toNode) return;
    const [source, target] =
      state.fromHandle?.type === "target"
        ? [state.toNode.id, state.fromNode.id]
        : [state.fromNode.id, state.toNode.id];
    const problem = connectionProblem(graph, catalog, source, target);
    if (problem) showHint(problem);
  };

  /** Moves one end of a wire; the dragged end lands on another card (validity as for a new wire). */
  const onReconnect = (oldEdge: Edge, c: Connection) => {
    if (c.source === oldEdge.source && c.target === oldEdge.target) return;
    if (connectionProblem(graph, catalog, c.source, c.target) !== null) return;
    const base = c.target === oldEdge.target ? graph : disconnect(graph, oldEdge.target);
    onGraphChange(connect(base, c.source, c.target));
    setSelectedEdgeId(`e:${c.source}:${c.target}`);
  };

  /** A wire end dropped off every card (no toNode) removes the wire; a refused card keeps it (onConnectEnd shows why). */
  const onReconnectEnd = (_event: MouseEvent | TouchEvent, edge: Edge, _handleType: HandleType, state: FinalConnectionState) => {
    if (state.toNode !== null) return;
    onGraphChange(disconnect(graph, edge.target));
    setSelectedEdgeId(null);
  };

  const onDelete = ({ nodes: deleted, edges: removedEdges }: { nodes: { id: string }[]; edges: { source: string; target: string }[] }) => {
    const removed = deleted.map((n) => n.id).filter((id) => !id.includes("-") && id !== SOURCE_ID);
    let next = removed.length > 0 ? removeNodes(graph, removed) : graph;
    for (const edge of removedEdges) {
      if (!removed.includes(edge.source) && !removed.includes(edge.target)) next = disconnect(next, edge.target);
    }
    if (next !== graph) onGraphChange(next);
    if (selectedId !== null && removed.includes(selectedId)) onSelect(null);
  };

  const onDragOver = (event: DragEvent) => {
    if (!locked && event.dataTransfer.types.includes(DRAG_TYPE)) {
      event.preventDefault();
      event.dataTransfer.dropEffect = "move";
    }
  };

  const onDrop = (event: DragEvent) => {
    if (locked) return;
    const raw = event.dataTransfer.getData(DRAG_TYPE);
    if (!raw) return;
    event.preventDefault();
    const item = JSON.parse(raw) as PaletteItem;
    const refused = (item.kind === "block" ? [item.block] : item.blocks)
      .map((block) => blockDisabledReason(graph, block))
      .find((reason) => reason !== null);
    if (refused) {
      showHint(refused);
      return;
    }
    const count = item.kind === "block" ? 1 : item.blocks.length;
    if (blockCount(graph) + count > MAX_BLOCKS) {
      showHint(`At most ${MAX_BLOCKS} blocks; a group counts each of its blocks.`);
      return;
    }
    const point = screenToFlowPosition({ x: event.clientX, y: event.clientY });
    const size = item.kind === "block" ? { width: BLOCK_W, height: BLOCK_H } : { width: GROUP_W, height: GROUP_H };
    const position = {
      x: Math.round(point.x - size.width / 2),
      y: Math.round(point.y - size.height / 2),
    };
    const id = `n${graph.nextId}`;
    onGraphChange(
      item.kind === "block"
        ? addBlockNode(graph, item.block, position)
        : addGroupNode(graph, { name: item.pipeline, title: item.title, blocks: item.blocks }, position),
    );
    onSelect(id);
  };

  const toggleGroup = (id: string) => {
    setMeasured((previous) => Object.fromEntries(Object.entries(previous).filter(([key]) => key !== id)));
    onGraphChange(toggleGroupExpanded(graph, id));
    window.requestAnimationFrame(() => void fitView({ padding: 0.15, duration: 300 }));
  };

  return (
    <div className="relative h-[560px] overflow-hidden rounded-2xl border border-white/10 bg-[var(--color-canvas)]">
      <CanvasActions.Provider value={{ toggleGroup, saveImage: onSaveImage }}>
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={NODE_TYPES}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onConnectEnd={onConnectEnd}
          onReconnect={onReconnect}
          onReconnectEnd={onReconnectEnd}
          className="processing-flow"
          elevateEdgesOnSelect
          connectionLineStyle={{ stroke: "#38bdf8", strokeWidth: 2 }}
          connectionLineComponent={WireLine}
          isValidConnection={isValidConnection}
          onDelete={onDelete}
          onDragOver={onDragOver}
          onDrop={onDrop}
          colorMode="dark"
          style={{ backgroundColor: "transparent" }}
          nodesConnectable={!locked}
          deleteKeyCode={locked ? null : ["Backspace", "Delete"]}
          multiSelectionKeyCode={null}
          selectionKeyCode={null}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          minZoom={0.15}
          maxZoom={2}
        >
          <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="rgba(255,255,255,0.12)" />
          <Controls position="bottom-left" showInteractive={false} />
        </ReactFlow>
      </CanvasActions.Provider>
      <div className="absolute top-3 left-3 z-10">
        <Palette catalog={catalog} graph={graph} onReset={onReset} />
      </div>
      {hint && (
        <div
          key={hint.key}
          className="pointer-events-none absolute top-3 left-1/2 z-10 -translate-x-1/2 rounded-full bg-[#080b12]/92 px-4 py-1.5 text-xs text-amber-300 ring-1 ring-amber-300/40"
        >
          {hint.text}
        </div>
      )}
    </div>
  );
}

export function ProcessingCanvas(props: ProcessingCanvasProps) {
  return (
    <ReactFlowProvider>
      <Canvas {...props} />
    </ReactFlowProvider>
  );
}
