import { useEffect, useState } from "react";
import {
  runProcessing,
  type JobOut,
  type NodeResultOut,
  type ProcessingOut,
  type ProcessingRequest,
} from "@/lib/api/client";
import { errorMessage } from "@/lib/apiResult";
import { useDebouncedValue } from "@/lib/useDebouncedValue";

export type NodeStatus = "idle" | "running" | "queued" | "pending" | "done" | "error" | "blocked";

export interface ProcessingRun {
  out: ProcessingOut | undefined;
  error: string | undefined;
  /** A change is waiting for the debounce or its request is in flight. */
  running: boolean;
  /** Request (JSON) whose result is `out`; node phases are fetched for it. */
  outKey: string | undefined;
  /** Latest `done` result of every node id run so far: the last good image while running or on error. */
  lastGood: Record<string, NodeResultOut>;
  /** Request (JSON) whose run produced each lastGood entry. */
  lastGoodKey: Record<string, string>;
  /** Background job (set by the workspace); its node statuses count only when its request matches `out`. */
  job?: JobOut;
}

interface RunState {
  key: string | null;
  outKey?: string;
  out?: ProcessingOut;
  error?: string;
  lastGood: Record<string, NodeResultOut>;
  lastGoodKey: Record<string, string>;
}

/**
 * Runs the graph 300 ms after the request stops changing; one request in flight, aborted on change; null runs nothing.
 * `refresh` refetches the same request (background mode: after the job stores nodes).
 */
export function useProcessingRun(request: ProcessingRequest | null, refresh = ""): ProcessingRun {
  const key = request ? JSON.stringify(request) : null;
  const debounced = useDebouncedValue(key, 300);
  const [state, setState] = useState<RunState>({ key: null, lastGood: {}, lastGoodKey: {} });

  useEffect(() => {
    if (debounced === null) return;
    const controller = new AbortController();
    runProcessing(JSON.parse(debounced) as ProcessingRequest, controller.signal)
      .then((out) => {
        if (controller.signal.aborted) return;
        setState((previous) => ({
          key: debounced,
          outKey: debounced,
          out,
          lastGood: {
            ...previous.lastGood,
            ...Object.fromEntries(out.nodes.filter((n) => n.status === "done").map((n) => [n.id, n])),
          },
          lastGoodKey: {
            ...previous.lastGoodKey,
            ...Object.fromEntries(out.nodes.filter((n) => n.status === "done").map((n) => [n.id, debounced])),
          },
        }));
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setState((previous) => ({ ...previous, key: debounced, error: errorMessage(err) }));
      });
    return () => controller.abort();
  }, [debounced, refresh]);

  return {
    out: state.out,
    outKey: state.outKey,
    error: state.error,
    running: key !== null && state.key !== key,
    lastGood: state.lastGood,
    lastGoodKey: state.lastGoodKey,
  };
}

export function currentResult(run: ProcessingRun, id: string): NodeResultOut | undefined {
  return run.out?.nodes.find((node) => node.id === id);
}

/** The job of the shown result: it ran the same request (a changed graph has another key). */
function matchingJob(run: ProcessingRun): JobOut | undefined {
  return run.job && run.out && run.job.request_key === run.out.request_key ? run.job : undefined;
}

export function nodeStatus(run: ProcessingRun, id: string, connected: boolean): NodeStatus {
  if (!connected) return "idle";
  if (run.running) return "running";
  const job = matchingJob(run);
  const jobStatus = job?.nodes?.[id];
  if (job?.state === "running" && jobStatus) return jobStatus;
  if (job && (jobStatus === "error" || jobStatus === "blocked")) return jobStatus;
  return currentResult(run, id)?.status ?? "idle";
}

/** The message of a failed node: the job's when it ran this request, else the run's. */
export function nodeError(run: ProcessingRun, id: string): string | undefined {
  return matchingJob(run)?.errors?.[id] ?? currentResult(run, id)?.error ?? undefined;
}
