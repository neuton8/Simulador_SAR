import { useEffect, useState } from "react";
import { runNodePhase, type ProcessingRequest } from "@/lib/api/client";

export interface NodePhase {
  /** PNG data URL; the previous image while a new one loads. */
  png: string | undefined;
  error: string | undefined;
  loading: boolean;
}

interface PhaseState {
  key: string | null;
  png?: string;
  error?: string;
}

/** Phase PNG of one node of the last run, fetched only while `enabled` (the node is done and no run is pending). */
export function useNodePhase(runKey: string | undefined, nodeId: string, enabled: boolean): NodePhase {
  const key = enabled && runKey !== undefined ? JSON.stringify([runKey, nodeId]) : null;
  const [state, setState] = useState<PhaseState>({ key: null });

  useEffect(() => {
    if (key === null || runKey === undefined) return;
    const controller = new AbortController();
    const request = JSON.parse(runKey) as ProcessingRequest;
    runNodePhase({ ...request, node: nodeId }, controller.signal)
      .then((out) => setState({ key, png: out.phase_png }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setState({ key, error: err instanceof Error ? err.message : "Request failed." });
      });
    return () => controller.abort();
  }, [key, runKey, nodeId]);

  return { png: state.png, error: state.error, loading: key !== null && state.key !== key };
}
