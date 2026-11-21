"use client";

import { type NodeProps } from "@xyflow/react";
import { useContext } from "react";
import { SaveButton } from "@/components/plots/SaveButton";
import { childId } from "@/lib/processing/graph";
import { CanvasActions } from "./CanvasActions";
import { Thumbnail, TimingLines } from "./BlockNode";
import { dropClass, type AlgorithmFlowNode } from "./flow";
import { DropZone, InPort, OutPort } from "./Ports";
import { StatusDot } from "./StatusDot";

/** A group of blocks (an algorithm): a card when collapsed, a frame around its blocks when expanded. */
export function AlgorithmNode({ id, data, selected, isConnectable }: NodeProps<AlgorithmFlowNode>) {
  const actions = useContext(CanvasActions);
  const toggle = (
    <button
      type="button"
      onClick={(event) => {
        event.stopPropagation();
        actions?.toggleGroup(id);
      }}
      className="nodrag nopan rounded-full border border-white/20 px-2 py-0.5 text-[11px] text-[var(--color-muted)] transition-colors hover:border-white/50 hover:text-white"
    >
      {data.expanded ? "Collapse" : "Expand"}
    </button>
  );
  const badge = data.custom && (
    <span className="rounded-full bg-violet-400/20 px-1.5 text-[10px] text-violet-200">custom</span>
  );
  return (
    <div
      className={`flex h-full w-full flex-col rounded-2xl border border-dashed ${
        data.expanded ? "bg-white/[0.03]" : "bg-[#101622] p-2"
      } ${selected ? "border-sky-400" : "border-white/25"} text-xs transition-opacity ${dropClass(data.drop)}`}
    >
      <InPort connectable={isConnectable} muted={false} />
      {data.expanded ? (
        <div className="flex h-[44px] items-center justify-between gap-2 px-4">
          <span className="flex min-w-0 items-center gap-2">
            <span className="truncate font-semibold">{data.title}</span>
            {badge}
            <StatusDot status={data.status} />
          </span>
          {toggle}
        </div>
      ) : (
        <>
          <div className="flex items-center justify-between gap-2">
            <span className="flex min-w-0 items-center gap-1.5">
              <span className="truncate font-semibold">{data.title}</span>
              {badge}
            </span>
            <span className="flex shrink-0 items-center gap-1.5">
              {data.thumbnail && actions && (
                <SaveButton
                  compact
                  label={`Save ${data.title} as PNG`}
                  onSave={() => actions.saveImage(childId(id, data.count - 1))}
                />
              )}
              <StatusDot status={data.status} />
            </span>
          </div>
          <Thumbnail src={data.thumbnail} status={data.status} />
          <div className="mt-1 flex items-center justify-between gap-2">
            <p
              title={data.caption}
              className={`line-clamp-1 ${data.status === "error" ? "text-amber-300" : "text-[var(--color-muted)]"}`}
            >
              {data.caption}
            </p>
            {toggle}
          </div>
          <TimingLines timing={data.timing} total={data.total} bpLine={data.bpLine} />
        </>
      )}
      <OutPort connectable={isConnectable} muted={false} />
      <DropZone nodeId={id} drop={data.drop} connectable={isConnectable} />
    </div>
  );
}
