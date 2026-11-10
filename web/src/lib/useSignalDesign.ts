import { runSignalDesign } from "@/lib/api/client";
import { toSignalDesignBody, type SignalUiParams } from "@/lib/scenario/signalParams";
import { useApiResult } from "@/lib/useApiResult";

/** Runs `signal_design` for the given parameters; keeps the last good result when a request fails. */
export function useSignalDesign(ui: SignalUiParams) {
  const { data, error, loading } = useApiResult(toSignalDesignBody(ui), runSignalDesign);
  return { signal: data, error, loading };
}
