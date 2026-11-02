"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { cancelBackgroundJob, jobCounts, useJob } from "@/lib/jobStore";
import { formatClock } from "@/lib/units";
import { GlassPanel } from "./GlassPanel";

const BUTTON =
  "rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]";

const DISMISSED_KEY = "sar-sim:dismissed-job";

function readDismissed(): string | null {
  try {
    return localStorage.getItem(DISMISSED_KEY);
  } catch {
    return null;
  }
}

/** Fixed pill at the bottom of every page: the running background job (parameters locked) and, until dismissed, its outcome. */
export function JobPill() {
  const job = useJob();
  const pathname = usePathname();
  const [dismissed, setDismissed] = useState(() => readDismissed());
  const [now, setNow] = useState(() => Date.now());
  const [error, setError] = useState<string>();

  const running = job?.state === "running";
  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [running]);

  if (!job || job.state === "idle" || (!running && job.id === dismissed)) return null;

  const onProcessing = pathname === "/processing";
  const { finished, total } = jobCounts(job);
  const elapsed = job.started_at ? (now - job.started_at * 1000) / 1000 : 0;
  const duration = job.finished_at && job.started_at ? job.finished_at - job.started_at : 0;
  const failed = Object.keys(job.errors ?? {}).length;

  const cancel = () => {
    if (!window.confirm("Cancel the running simulation? Finished blocks stay stored.")) return;
    setError(undefined);
    cancelBackgroundJob().catch((err: unknown) => setError(err instanceof Error ? err.message : "Request failed."));
  };

  const dismiss = () => {
    setDismissed(job.id ?? null);
    try {
      if (job.id) localStorage.setItem(DISMISSED_KEY, job.id);
    } catch {
      // Storage can be blocked; the pill is dismissed for this page load only.
    }
  };

  return (
    <>
      <div aria-hidden className="h-28" />
      <div className="fixed bottom-4 left-1/2 z-50 w-[min(36rem,calc(100vw-2rem))] -translate-x-1/2">
        <GlassPanel radius={20} className="space-y-2 px-4 py-3 text-sm">
          {running ? (
            <>
              <div className="flex items-center gap-2">
                <span className="h-2 w-2 animate-pulse rounded-full bg-sky-400" />
                <span className="font-medium">Simulation running</span>
                <span className="text-xs text-[var(--color-muted)]">· parameters are locked until it ends</span>
              </div>
              <div className="h-1.5 rounded-full bg-white/10">
                <div
                  className="h-full rounded-full bg-sky-400"
                  style={{
                    width: `${total === 0 ? 0 : 100 * Math.min(1, (finished + (job.progress ?? 0)) / total)}%`,
                  }}
                />
              </div>
              <div className="flex flex-wrap items-center gap-3">
                <span className="text-xs tabular-nums">
                  Block {Math.min(finished + 1, total)}/{total}: {job.current_title ?? "…"}
                  {job.progress != null && ` ${Math.round(100 * job.progress)} %`} · {formatClock(elapsed)}
                </span>
                <span className="ml-auto flex items-center gap-2">
                  {!onProcessing && (
                    <Link href="/processing" className={BUTTON}>
                      Open Processing
                    </Link>
                  )}
                  <button type="button" onClick={cancel} className={BUTTON}>
                    Cancel
                  </button>
                </span>
              </div>
              {error && <p className="text-xs text-amber-300">{error}</p>}
            </>
          ) : (
            <div className="flex flex-wrap items-center gap-3">
              {job.state === "done" && (
                <span className="text-xs">
                  Simulation finished in {formatClock(duration)}
                  {failed > 0 && ` · ${failed} ${failed === 1 ? "block" : "blocks"} failed`}
                </span>
              )}
              {job.state === "error" && (
                <span className="text-xs text-amber-300">Simulation failed: {job.error ?? "unknown error"}</span>
              )}
              {job.state === "cancelled" && (
                <span className="text-xs">Simulation cancelled after {formatClock(duration)}.</span>
              )}
              <span className="ml-auto flex items-center gap-2">
                {!onProcessing && (
                  <Link href="/processing" className={BUTTON}>
                    Open Processing
                  </Link>
                )}
                <button type="button" aria-label="Dismiss" onClick={dismiss} className={BUTTON}>
                  ✕
                </button>
              </span>
            </div>
          )}
        </GlassPanel>
      </div>
    </>
  );
}
