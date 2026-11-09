"use client";

import { getBezierPath, Handle, Position, useUpdateNodeInternals, type ConnectionLineComponentProps } from "@xyflow/react";
import { useEffect } from "react";
import type { DropState } from "./flow";

interface PortProps {
  /** NodeProps.isConnectable: false inside an expanded group and while a job locks the scenario. */
  connectable: boolean;
  /** A 6 px dot for blocks inside an expanded group (only the group frame is wired). */
  muted: boolean;
}

function Chevron() {
  return (
    <svg viewBox="0 0 8 8" width="8" height="8" aria-hidden="true" className="pointer-events-none">
      <path d="M3 1.5 5.5 4 3 6.5" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** Left strip (full card height) where the card's single input wire ends; pressing it drags a wire back to a feeding block (handle id "in"). */
export function InPort({ connectable, muted }: PortProps) {
  return (
    <Handle id="in" type="target" position={Position.Left} isConnectable={connectable} className={muted ? "sar-port-muted" : "sar-port"}>
      {!muted && (
        <span className="sar-port-dot">
          <Chevron />
        </span>
      )}
    </Handle>
  );
}

/** Right strip (full card height) where the card's output wires start; pressing anywhere on it starts a wire (handle id "out"). */
export function OutPort({ connectable, muted }: PortProps) {
  return (
    <Handle id="out" type="source" position={Position.Right} isConnectable={connectable} className={muted ? "sar-port-muted" : "sar-port"}>
      {!muted && (
        <span className="sar-port-dot">
          <Chevron />
        </span>
      )}
    </Handle>
  );
}

/**
 * While a wire is dragged, a handle covering the whole card so the wire can be dropped anywhere on it.
 * It is measured into the node's handle bounds (updateNodeInternals), so a refused drop still reports
 * this card (toNode) and shows the hint instead of counting as a drop on the canvas.
 */
export function DropZone({ nodeId, drop, connectable }: { nodeId: string; drop: DropState | null; connectable: boolean }) {
  const updateNodeInternals = useUpdateNodeInternals();
  const as = drop?.as ?? null;
  useEffect(() => {
    updateNodeInternals(nodeId);
  }, [nodeId, as, updateNodeInternals]);
  if (as === null) return null;
  return (
    <Handle
      id="drop"
      type={as}
      position={as === "target" ? Position.Left : Position.Right}
      isConnectable={connectable}
      isConnectableStart={false}
      className="sar-drop-zone"
    />
  );
}

/**
 * The wire being dragged. Over a valid DropZone it ends at that card's real port ("in" for a wire
 * from an output, "out" for one from an input), where the finished wire will attach. React Flow
 * would aim at the zone's centre, the middle of the card. Elsewhere it ends where React Flow puts
 * it (the pointer, or a port).
 */
export function WireLine({
  fromX,
  fromY,
  fromPosition,
  toX,
  toY,
  toPosition,
  toNode,
  toHandle,
  connectionStatus,
  connectionLineStyle,
}: ConnectionLineComponentProps) {
  let targetX = toX;
  let targetY = toY;
  if (toHandle?.id === "drop" && toNode !== null && connectionStatus === "valid") {
    const portId = toHandle.type === "target" ? "in" : "out";
    const port = toNode.internals.handleBounds?.[toHandle.type]?.find((h) => h.id === portId);
    if (port) {
      const origin = toNode.internals.positionAbsolute;
      // Same point as a finished wire: the strip's outer side, at mid-height.
      targetX = origin.x + port.x + (toHandle.type === "target" ? 0 : port.width);
      targetY = origin.y + port.y + port.height / 2;
    }
  }
  const [path] = getBezierPath({
    sourceX: fromX,
    sourceY: fromY,
    sourcePosition: fromPosition,
    targetX,
    targetY,
    targetPosition: toPosition,
  });
  return <path d={path} fill="none" className="react-flow__connection-path" style={connectionLineStyle} />;
}
