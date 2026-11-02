"use client";

import {
  BaseEdge,
  EdgeLabelRenderer,
  getBezierPath,
  getSmoothStepPath,
  type EdgeProps,
} from "@xyflow/react";
import { Tex } from "@/components/equation/Tex";
import type { Level, Tone } from "@/lib/model/lighting";
import type { ModelFlowEdge } from "./flow";

const STROKE: Record<Level, { alpha: number; width: number }> = {
  lit: { alpha: 0.9, width: 2 },
  normal: { alpha: 0.28, width: 1.25 },
  half: { alpha: 0.14, width: 1.25 },
  faint: { alpha: 0.05, width: 1 },
};

const COLOR: Record<Tone, string> = {
  none: "255,255,255",
  selected: "255,255,255",
  upstream: "45,212,191",
  downstream: "167,139,250",
  note: "255,255,255",
};

/** A quantity flowing between two equations: a bezier, or a bracket in the gutter within a lane; the lit ones carry the quantity. */
export function ModelEdge({
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
}: EdgeProps<ModelFlowEdge>) {
  if (!data) return null;
  const params = { sourceX, sourceY, sourcePosition, targetX, targetY, targetPosition };
  const [path, labelX, labelY] =
    data.route === "same"
      ? getSmoothStepPath({ ...params, offset: data.offset, borderRadius: 8 })
      : getBezierPath(params);
  const { alpha, width } = STROKE[data.look.level];
  return (
    <>
      <BaseEdge
        path={path}
        style={{
          stroke: `rgba(${COLOR[data.look.tone]},${alpha})`,
          strokeWidth: width,
          strokeDasharray: data.look.inactive ? "4 4" : undefined,
        }}
      />
      {data.look.label && (
        <EdgeLabelRenderer>
          <div
            className="pointer-events-none absolute rounded bg-[#0b0f17]/90 px-1 text-[11px] ring-1 ring-white/15"
            style={{ transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)`, zIndex: 1000 }}
          >
            <Tex tex={data.quantity} />
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
