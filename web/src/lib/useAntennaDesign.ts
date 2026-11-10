import { useEffect, useState } from "react";
import { runAntennaDesign, type AntennaDesignOut } from "@/lib/api/client";
import { toAntennaDesignBody, type AntennaUiParams } from "@/lib/scenario/antennaParams";

interface DesignState {
  key: string | null;
  design?: AntennaDesignOut;
  error?: string;
}

/** Runs `antenna_design` for the antenna parameters; keeps the last good result when a request fails. */
export function useAntennaDesign(antenna: AntennaUiParams) {
  const body = toAntennaDesignBody(antenna);
  const key = JSON.stringify(body);
  const [state, setState] = useState<DesignState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    runAntennaDesign(body, controller.signal)
      .then((design) => setState({ key, design }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `body` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return { design: state.design, error: state.error, loading: state.key !== key };
}
