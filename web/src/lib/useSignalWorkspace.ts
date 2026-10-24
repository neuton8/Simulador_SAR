import { useEffect, useState } from "react";
import {
  runPhaseError,
  runPointTarget,
  runSignalDesign,
  type PhaseErrorOut,
  type PointTargetOut,
  type SignalDesignOut,
} from "@/lib/api/client";
import {
  toPhaseErrorBody,
  toPointTargetBody,
  toSignalDesignBody,
  type SignalUiParams,
} from "@/lib/scenario/signalParams";

interface WorkspaceState {
  key: string | null;
  signal?: SignalDesignOut;
  pointTarget?: PointTargetOut;
  phaseError?: PhaseErrorOut;
  error?: string;
}

/** Runs the three stages for the given parameters; keeps the last good result when a request fails. */
export function useSignalWorkspace(ui: SignalUiParams) {
  const key = JSON.stringify(ui);
  const [state, setState] = useState<WorkspaceState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    Promise.all([
      runSignalDesign(toSignalDesignBody(ui), controller.signal),
      runPointTarget(toPointTargetBody(ui), controller.signal),
      runPhaseError(toPhaseErrorBody(ui), controller.signal),
    ])
      .then(([signal, pointTarget, phaseError]) =>
        setState({ key, signal, pointTarget, phaseError }),
      )
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `ui` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return {
    signal: state.signal,
    pointTarget: state.pointTarget,
    phaseError: state.phaseError,
    error: state.error,
    loading: state.key !== key,
  };
}
