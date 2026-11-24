"use client";

import type { DragEvent } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import type { ProcessingCatalog } from "@/lib/api/CatalogProvider";
import { useScenarioLocked } from "@/lib/jobStore";
import { DEFAULT_PARAMS, type BlockName } from "@/lib/processing/blocks";
import { blockDisabledReason, hasRealSource, type ProcessingGraph } from "@/lib/processing/graph";

export const DRAG_TYPE = "application/x-sar-block";

export type PaletteItem =
  | { kind: "block"; block: BlockName }
  | { kind: "group"; pipeline: string; title: string; blocks: BlockName[] };

const SECTIONS = [
  ["transform", "Transforms"],
  ["range", "Range"],
  ["azimuth", "Azimuth"],
  ["analysis", "Analysis"],
] as const;

function PaletteButton({
  item,
  label,
  disabled,
  reason,
}: {
  item: PaletteItem;
  label: string;
  disabled: boolean;
  /** Why the item is off for this graph; shown as the tooltip and disables it. */
  reason?: string | null;
}) {
  const start = (event: DragEvent<HTMLButtonElement>) => {
    event.dataTransfer.setData(DRAG_TYPE, JSON.stringify(item));
    event.dataTransfer.effectAllowed = "move";
  };
  return (
    <button
      type="button"
      draggable={!disabled && !reason}
      disabled={disabled || Boolean(reason)}
      title={reason ?? undefined}
      onDragStart={start}
      className={`w-full rounded-lg bg-white/5 px-2.5 py-1.5 text-left text-xs ${
        disabled || reason ? "cursor-not-allowed opacity-40" : "cursor-grab hover:bg-white/10"
      }`}
    >
      {label}
    </button>
  );
}

const HEADING = "mb-1 text-[11px] font-semibold tracking-wider text-[var(--color-muted)] uppercase";

/** Floating palette: drag a block or an algorithm onto the canvas. */
export function Palette({
  catalog,
  graph,
  onReset,
}: {
  catalog: ProcessingCatalog | null;
  graph: ProcessingGraph;
  onReset: () => void;
}) {
  const locked = useScenarioLocked();
  const blocks = catalog ? [...catalog.blocks.values()] : [];
  const pipelines = catalog
    ? [...catalog.pipelines.values()].filter((p) => p.blocks.every((b) => b in DEFAULT_PARAMS))
    : [];
  return (
    <GlassPanel radius={20} className="w-[200px] p-3">
      <div className="max-h-[520px] space-y-3 overflow-auto">
        <div>
          <h2 className={HEADING}>Blocks</h2>
          <p className="text-[11px] text-[var(--color-muted)]">
            {locked
              ? "Locked while a simulation runs."
              : "Drag onto the canvas, then wire an output (right) to an input (left)."}
          </p>
        </div>
        {catalog === null && <p className="text-xs text-[var(--color-muted)]">Loading blocks…</p>}
        {SECTIONS.map(([category, title]) => {
          const items = blocks.filter((b) => b.category === category);
          return (
            items.length > 0 && (
              <div key={category} className="space-y-1">
                <h3 className={HEADING}>{title}</h3>
                {items.map((b) => (
                  <PaletteButton
                    key={b.name}
                    item={{ kind: "block", block: b.name as BlockName }}
                    label={b.title}
                    disabled={locked}
                    reason={blockDisabledReason(graph, b.name as BlockName)}
                  />
                ))}
              </div>
            )
          );
        })}
        {pipelines.length > 0 && (
          <div className="space-y-1">
            <h3 className={HEADING}>Algorithms</h3>
            {pipelines.map((p) => (
              <PaletteButton
                key={p.name}
                item={{ kind: "group", pipeline: p.name, title: p.title, blocks: p.blocks as BlockName[] }}
                label={p.title}
                disabled={locked}
                reason={
                  p.blocks.map((b) => blockDisabledReason(graph, b as BlockName)).find((reason) => reason !== null) ??
                  null
                }
              />
            ))}
          </div>
        )}
        <button
          type="button"
          onClick={() => {
            if (
              window.confirm(
                hasRealSource(graph)
                  ? "Replace the graph with the default Real data → Range-Doppler algorithm?"
                  : "Replace the graph with the default Raw data → Range-Doppler algorithm → Point-target analysis?",
              )
            ) {
              onReset();
            }
          }}
          disabled={locked}
          className="w-full rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]"
        >
          Reset to default
        </button>
      </div>
    </GlassPanel>
  );
}
