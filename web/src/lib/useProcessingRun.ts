import { useEffect, useState } from "react";
import { runProcessing, type NodeResultOut, type ProcessingOut, type ProcessingRequest } from "@/lib/api/client";
import { useDebouncedValue } from "@/lib/useDebouncedValue";

export type NodeStatus = "idle" | "running" | "done" | "error" | "blocked";

export interface ProcessingRun {
  out: ProcessingOut | undefined;
  error: string | undefined;
  /** A change is waiting for the debounce or its request is in flight. */
  running: boolean;
  /** Request (JSON) whose result is `out`; node phases are fetched for it. */
  outKey: string | undefined;
  /** Latest `done` result of every node id run so far: the last good image while running or on error. */
  lastGood: Record<string, NodeResultOut>;
}

interface RunState {
  key: string | null;
  outKey?: string;
  out?: ProcessingOut;
  error?: string;
  lastGood: Record<string, NodeResultOut>;
}

/** Runs the graph 300 ms after the request stops changing; one request in flight, aborted on change; null runs nothing. */
export function useProcessingRun(request: ProcessingRequest | null): ProcessingRun {
  const key = request ? JSON.stringify(request) : null;
  const debounced = useDebouncedValue(key, 300);
  const [state, setState] = useState<RunState>({ key: null, lastGood: {} });

  useEffect(() => {
    if (debounced === null) return;
    const controller = new AbortController();
    runProcessing(JSON.parse(debounced) as ProcessingRequest, controller.signal)
      .then((out) =>
        setState((previous) => ({
          key: debounced,
          outKey: debounced,
          out,
          lastGood: {
            ...previous.lastGood,
            ...Object.fromEntries(out.nodes.filter((n) => n.status === "done").map((n) => [n.id, n])),
          },
        })),
      )
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key: debounced, error: message }));
      });
    return () => controller.abort();
  }, [debounced]);

  return {
    out: state.out,
    outKey: state.outKey,
    error: state.error,
    running: key !== null && state.key !== key,
    lastGood: state.lastGood,
  };
}

export function currentResult(run: ProcessingRun, id: string): NodeResultOut | undefined {
  return run.out?.nodes.find((node) => node.id === id);
}

export function nodeStatus(run: ProcessingRun, id: string, connected: boolean): NodeStatus {
  if (!connected) return "idle";
  if (run.running) return "running";
  return currentResult(run, id)?.status ?? "idle";
}
