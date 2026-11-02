"use client";

import type { NodeProps } from "@xyflow/react";
import { Tex } from "@/components/equation/Tex";
import { BranchBadge, NoteBadge, ReviewDot } from "./Badges";
import type { InputFlowNode } from "./flow";
import { lookClass, lookOpacity, NodeHandles } from "./NodeParts";

/** A scenario input as a compact chip: symbol, title and unit. */
export function InputNode({ data }: NodeProps<InputFlowNode>) {
  return (
    <div
      className={`flex h-full w-full items-center gap-1.5 rounded-full border border-white/15 bg-[#101622] px-3 text-xs ${lookClass(data.look)}`}
      style={{ opacity: lookOpacity(data.look) }}
    >
      <NodeHandles />
      {data.symbol && (
        <>
          <span className="shrink-0">
            <Tex tex={data.symbol} />
          </span>
          <span className="shrink-0 text-[var(--color-muted)]">·</span>
        </>
      )}
      <span className="truncate">{data.title}</span>
      {data.unit && (
        <>
          <span className="shrink-0 text-[var(--color-muted)]">·</span>
          <span className="shrink-0 text-[var(--color-muted)]">{data.unit}</span>
        </>
      )}
      <span className="ml-auto flex shrink-0 items-center gap-1.5">
        {data.branch && <BranchBadge title={data.branch} />}
        <NoteBadge count={data.notes} />
        <ReviewDot status={data.review} />
      </span>
    </div>
  );
}
