import { Handle, Position } from "@xyflow/react";
import type { Level, NodeLook, Tone } from "@/lib/model/lighting";

/** The four invisible handles every equation, input and collapsed-lane node renders (routes in flow.ts). */
export function NodeHandles() {
  return (
    <>
      <Handle type="target" id="in-left" position={Position.Left} isConnectable={false} className="!opacity-0" />
      <Handle type="source" id="out-left" position={Position.Left} isConnectable={false} className="!opacity-0" />
      <Handle type="source" id="out-right" position={Position.Right} isConnectable={false} className="!opacity-0" />
      <Handle type="target" id="in-right" position={Position.Right} isConnectable={false} className="!opacity-0" />
    </>
  );
}

const OPACITY: Record<Level, number> = { lit: 1, normal: 1, half: 0.45, faint: 0.15 };

const RING: Record<Tone, string> = {
  none: "ring-white/60",
  selected: "ring-sky-400",
  upstream: "ring-teal-400",
  downstream: "ring-violet-400",
  note: "ring-amber-400",
};

/** Opacity of a node at its light level. */
export function lookOpacity(look: NodeLook): number {
  return OPACITY[look.level];
}

/** Ring of a lit node (or one with a tone), dashed border of an inactive branch option. */
export function lookClass(look: NodeLook): string {
  const ring = look.level === "lit" || look.tone !== "none" ? `ring-2 ${RING[look.tone]}` : "";
  return `${ring} ${look.inactive ? "border-dashed" : ""}`;
}
