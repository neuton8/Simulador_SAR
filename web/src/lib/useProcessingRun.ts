import { useEffect, useRef, useState } from "react";
import {
  runProcessing,
  type JobOut,
  type NodeResultOut,
  type ProcessingOut,
  type ProcessingRequest,
} from "@/lib/api/client";
import { errorMessage } from "@/lib/apiResult";
import type { NodeTiming } from "@/lib/processing/timing";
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
  /** Runs the same request again with `fresh=true`: every node except Raw data is recomputed (live mode). */
  rerunFresh: () => void;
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
 * `refresh` refetches the same request (background mode: after the job stores nodes); `rerunFresh` refetches it with
 * `fresh=true` (once: the next change or refresh is a plain run again).
 */
export function useProcessingRun(request: ProcessingRequest | null, refresh = ""): ProcessingRun {
  const key = request ? JSON.stringify(request) : null;
  const debounced = useDebouncedValue(key, 300);
  const [state, setState] = useState<RunState>({ key: null, lastGood: {}, lastGoodKey: {} });
  const [freshToken, setFreshToken] = useState(0);
  const usedFresh = useRef(0);

  useEffect(() => {
    if (debounced === null) return;
    const fresh = freshToken > usedFresh.current;
    usedFresh.current = freshToken;
    const controller = new AbortController();
    runProcessing(JSON.parse(debounced) as ProcessingRequest, controller.signal, fresh)
      .then((response) => {
        if (controller.signal.aborted) return;
        // openapi-fetch reads the ground grid's tuples as number[]; the schema's ProcessingOut keeps them.
        const out = response as ProcessingOut;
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
  }, [debounced, refresh, freshToken]);

  return {
    out: state.out,
    outKey: state.outKey,
    error: state.error,
    running: key !== null && state.key !== key,
    lastGood: state.lastGood,
    lastGoodKey: state.lastGoodKey,
    rerunFresh: () => setFreshToken((token) => token + 1),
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

/** Block timing of a node: the matching job's, else the shown result's, else the last good result's. */
export function nodeTiming(run: ProcessingRun, id: string): NodeTiming | undefined {
  return matchingJob(run)?.timings?.[id] ?? currentResult(run, id)?.timing ?? run.lastGood[id]?.timing ?? undefined;
}
