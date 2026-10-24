"use client";

import { GlassPanel } from "@/components/glass/GlassPanel";
import { RawDataView } from "./RawDataView";

/** Processing workspace: the stepper of the chain, starting with the raw data. */
export function ProcessingWorkspace() {
  return (
    <div className="grid gap-6 px-6 pt-24 pb-10 lg:grid-cols-[240px_1fr]">
      <div className="self-start lg:sticky lg:top-24">
        <GlassPanel as="aside" radius={24} className="p-5">
          <h2 className="mb-3 text-[11px] font-semibold tracking-wider text-[var(--color-muted)] uppercase">
            Steps
          </h2>
          <ol className="space-y-2 text-sm">
            <li className="rounded-lg bg-white/10 px-3 py-1.5 font-medium">1 · Raw data</li>
            <li className="px-3 py-1.5 text-[var(--color-muted)]">Range compression</li>
            <li className="px-3 py-1.5 text-[var(--color-muted)]">Azimuth compression</li>
          </ol>
          <p className="mt-3 text-xs text-[var(--color-muted)]">Algorithm undecided.</p>
        </GlassPanel>
      </div>
      <RawDataView />
    </div>
  );
}
