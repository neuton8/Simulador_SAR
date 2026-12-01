"use client";

import { useEffect, useState } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import type { ProcessingOut, ProcessingRequest } from "@/lib/api/client";
import { jobCounts } from "@/lib/jobStore";
import { formatBytes, formatClock, formatSamples } from "@/lib/units";
import type { BackgroundJob } from "@/lib/useBackgroundJob";

interface BackgroundBarProps {
  /** Result of a graph over the live cap (`mode === "background"`). */
  out: ProcessingOut;
  request: ProcessingRequest;
  background: BackgroundJob;
}

const BUTTON =
  "rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]";

/** Run, progress and store of a graph that runs in the background: the bar under the Processing header. */
export function BackgroundBar({ out, request, background }: BackgroundBarProps) {
  const { job, store, machine, error } = background;
  const running = job?.state === "running";
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [running]);

  const hasPending = out.nodes.some((node) => node.status === "pending");
  const matches = job?.request_key === out.request_key;
  const { finished, total } = job ? jobCounts(job) : { finished: 0, total: 0 };
  const elapsed = job?.started_at ? (now - job.started_at * 1000) / 1000 : 0;

  return (
    <GlassPanel radius={16} className="space-y-2 px-4 py-3 text-sm">
      <p className="text-xs text-[var(--color-muted)]">
        {out.background_reason === "full_backprojection"
          ? "Background mode · Back-projection on the full image always runs as a job:"
          : out.background_reason === "long_backprojection"
          ? "Background mode · Ground back-projection over the live work cap (2^27 pixel-pulses):"
          : `Background mode · ${formatSamples(out.raw_samples)} samples, over the live cap of ${formatSamples(out.live_limit)}:`}{" "}
        the graph runs only when you press Run, and its views are static.
      </p>
      {machine && (
        <p className="text-xs text-[var(--color-muted)] tabular-nums">
          {machine.physical_cores} cores · {formatBytes(machine.total_ram)} RAM · store {formatBytes(machine.store_bytes)}{" "}
          · live ≤ {formatSamples(machine.live_samples)} · background ≤ {formatSamples(machine.background_samples)} ·{" "}
          {machine.job_threads} threads
        </p>
      )}
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          disabled={running || !hasPending}
          onClick={() => background.start(request)}
          className={BUTTON}
        >
          Run in background
        </button>
        {running &&
          (matches ? (
            <span className="text-xs tabular-nums">
              Block {Math.min(finished + 1, total)}/{total}: {job?.current_title ?? "…"}
              {job?.progress != null && ` ${Math.round(100 * job.progress)} %`} · {formatClock(elapsed)}
            </span>
          ) : (
            <span className="text-xs text-amber-300">A job for an earlier version of the graph is running</span>
          ))}
        {running && (
          <button type="button" onClick={background.cancel} className={BUTTON}>
            Cancel
          </button>
        )}
        {job?.state === "error" && <span className="text-xs text-amber-300">{job.error}</span>}
        {job?.state === "cancelled" && <span className="text-xs text-[var(--color-muted)]">Cancelled.</span>}
        <span className="ml-auto flex items-center gap-3 text-xs text-[var(--color-muted)] tabular-nums">
          {store && (
            <span>
              Stored {formatBytes(store.total_bytes)} of {formatBytes(store.max_bytes)}
            </span>
          )}
          <button
            type="button"
            disabled={running}
            onClick={() => {
              if (window.confirm("Delete every stored background result?")) background.clear();
            }}
            className={BUTTON}
          >
            Clear stored data
          </button>
        </span>
      </div>
      {error && <p className="text-xs text-amber-300">{error}</p>}
    </GlassPanel>
  );
}

// Requirements: R-BG-88, R-BG-90.
