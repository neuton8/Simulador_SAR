"use client";

import type { NodeProps } from "@xyflow/react";
import { useContext } from "react";
import { Tex } from "@/components/equation/Tex";
import { BranchBadge, NoteBadge, ReviewDot } from "./Badges";
import { FitTex } from "./FitTex";
import type { EquationFlowNode } from "./flow";
import { ModelActions } from "./ModelActions";
import { lookClass, lookOpacity, NodeHandles } from "./NodeParts";

/** A primitive or a stage step: title with badges, its equation in small KaTeX and a chip per input it uses. */
export function EquationNode({ data }: NodeProps<EquationFlowNode>) {
  const actions = useContext(ModelActions);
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
      {data.inputs.length > 0 && (
        <div className="mt-1 flex h-[18px] items-center gap-1 overflow-hidden">
          {data.inputs.map((chip) => (
            <button
              key={chip.id}
              type="button"
              title={chip.title}
              onClick={(event) => {
                event.stopPropagation();
                actions?.selectNode(chip.id);
              }}
              className={`flex h-[18px] shrink-0 items-center rounded-full border px-1.5 text-[10px] text-sky-200 transition-colors hover:border-white/50 ${
                chip.inactive ? "border-dashed border-white/20 opacity-60" : "border-white/20"
              }`}
            >
              <Tex tex={chip.tex} />
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
