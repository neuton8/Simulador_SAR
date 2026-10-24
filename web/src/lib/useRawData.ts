import { useEffect, useState } from "react";
import { runRawData, type RawDataOut, type RawDataRequest } from "@/lib/api/client";

interface RawState {
  key: string | null;
  raw?: RawDataOut;
  error?: string;
}

/** Runs `raw_data` for the given body; keeps the last good result when a request fails. */
export function useRawData(body: RawDataRequest) {
  const key = JSON.stringify(body);
  const [state, setState] = useState<RawState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    runRawData(body, controller.signal)
      .then((raw) => setState({ key, raw }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `body` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return { raw: state.raw, error: state.error, loading: state.key !== key };
}
