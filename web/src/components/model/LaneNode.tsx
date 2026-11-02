"use client";

import type { NodeProps } from "@xyflow/react";
import { useContext } from "react";
import type { GroupLabelFlowNode, LaneFlowNode } from "./flow";
import { ModelActions } from "./ModelActions";
import { NodeHandles } from "./NodeParts";

/** A lane: background and header; an empty lane is a dashed column and a collapsed one a thin bar. */
export function LaneNode({ id, data }: NodeProps<LaneFlowNode>) {
  const actions = useContext(ModelActions);
  const laneId = id.slice("lane:".length);
  const toggle = (event: { stopPropagation: () => void }) => {
    event.stopPropagation();
    actions?.toggleLane(laneId);
  };

  if (data.state === "collapsed") {
    return (
      <div className="relative flex h-full w-full flex-col items-center gap-2 rounded-2xl border border-white/10 bg-white/[0.05] py-3 text-xs">
        <NodeHandles />
        <button
          type="button"
          title="Expand lane"
          aria-label={`Expand lane ${data.title}`}
          onClick={toggle}
          className="flex flex-col items-center gap-2 text-[var(--color-muted)] hover:text-white"
        >
          <span className="font-semibold" style={{ writingMode: "vertical-rl" }}>
            {data.title}
          </span>
          <span className="tabular-nums">{data.count}</span>
        </button>
      </div>
    );
  }

  const header = (
    <>
      <span className="text-sm leading-tight font-semibold">{data.title}</span>
      <span className="text-xs text-[var(--color-muted)]">{data.count}</span>
    </>
  );
  const headerClass = "flex h-[52px] w-full items-center justify-between gap-2 px-4 text-left";
  return (
    <div
      className={`h-full w-full rounded-2xl border bg-white/[0.02] ${
        data.state === "empty" ? "border-dashed border-white/15" : "border-white/5"
      }`}
    >
      {data.collapsible && data.state === "full" ? (
        <button
          type="button"
          title="Collapse lane"
          aria-label={`Collapse lane ${data.title}`}
          onClick={toggle}
          className={`${headerClass} rounded-t-2xl hover:bg-white/5`}
        >
          {header}
        </button>
      ) : (
        <div className={headerClass}>{header}</div>
      )}
      {data.state === "empty" && <p className="px-4 text-xs text-[var(--color-muted)]">No nodes yet</p>}
    </div>
  );
}

/** Small caption above a group of input chips. */
export function GroupLabelNode({ data }: NodeProps<GroupLabelFlowNode>) {
  return (
    <div className="flex h-full w-full items-end text-[11px] tracking-wide text-[var(--color-muted)] uppercase">
      {data.title}
    </div>
  );
}
