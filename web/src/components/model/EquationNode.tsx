"use client";

import type { NodeProps } from "@xyflow/react";
import { BranchBadge, NoteBadge, ReviewDot } from "./Badges";
import { FitTex } from "./FitTex";
import type { EquationFlowNode } from "./flow";
import { lookClass, lookOpacity, NodeHandles } from "./NodeParts";

/** A primitive or a stage step: title with badges, and its equation in small KaTeX. */
export function EquationNode({ data }: NodeProps<EquationFlowNode>) {
  return (
    <div
      className={`h-full w-full rounded-xl border border-white/15 bg-[#101622] px-2.5 py-2 text-xs ${lookClass(data.look)}`}
      style={{ opacity: lookOpacity(data.look) }}
    >
      <NodeHandles />
      <div className="flex items-center gap-1.5">
        <span className="truncate font-semibold">{data.title}</span>
        <span className="ml-auto flex shrink-0 items-center gap-1.5">
          {data.kind === "step" && <span className="text-[10px] text-sky-300">step</span>}
          {data.branch && <BranchBadge title={data.branch} />}
          <NoteBadge count={data.notes} />
          <ReviewDot status={data.review} />
        </span>
      </div>
      <div className="mt-1">
        <FitTex tex={data.equation} height={40} />
      </div>
    </div>
  );
}
