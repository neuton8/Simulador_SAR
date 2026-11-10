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
import { useApiResult } from "@/lib/useApiResult";

interface SignalWorkspaceResult {
  signal: SignalDesignOut;
  pointTarget: PointTargetOut;
  phaseError: PhaseErrorOut;
}

/** The three Signal stages for `ui`, in parallel. */
async function fetchSignalWorkspace(ui: SignalUiParams, signal: AbortSignal): Promise<SignalWorkspaceResult> {
  const [design, pointTarget, phaseError] = await Promise.all([
    runSignalDesign(toSignalDesignBody(ui), signal),
    runPointTarget(toPointTargetBody(ui), signal),
    runPhaseError(toPhaseErrorBody(ui), signal),
  ]);
  return { signal: design, pointTarget, phaseError };
}

/** Runs the three stages for the given parameters; keeps the last good result when a request fails. */
export function useSignalWorkspace(ui: SignalUiParams) {
  const { data, error, loading } = useApiResult(ui, fetchSignalWorkspace);
  return {
    signal: data?.signal,
    pointTarget: data?.pointTarget,
    phaseError: data?.phaseError,
    error,
    loading,
  };
}
