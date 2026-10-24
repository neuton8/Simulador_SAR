import { useEffect, useState } from "react";
import { runSignalDesign, type SignalDesignOut } from "@/lib/api/client";
import { toSignalDesignBody, type SignalUiParams } from "@/lib/scenario/signalParams";

interface DesignState {
  key: string | null;
  signal?: SignalDesignOut;
  error?: string;
}

/** Runs `signal_design` for the given parameters; keeps the last good result when a request fails. */
export function useSignalDesign(ui: SignalUiParams) {
  const body = toSignalDesignBody(ui);
  const key = JSON.stringify(body);
  const [state, setState] = useState<DesignState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    runSignalDesign(body, controller.signal)
      .then((signal) => setState({ key, signal }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `body` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return { signal: state.signal, error: state.error, loading: state.key !== key };
}
