import { useEffect, useState } from "react";
import { runAntennaPattern, type AntennaPatternOut } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toAntennaPatternBody, type SceneUiParams } from "@/lib/scenario/sceneParams";

interface PatternState {
  key: string | null;
  pattern?: AntennaPatternOut;
  error?: string;
}

/** Runs `antenna_pattern` for the scene and antenna parameters; keeps the last good result when a request fails. */
export function useAntennaPattern(scene: SceneUiParams, antenna: AntennaUiParams) {
  const body = toAntennaPatternBody(scene, antenna);
  const key = JSON.stringify(body);
  const [state, setState] = useState<PatternState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    runAntennaPattern(body, controller.signal)
      .then((pattern) => setState({ key, pattern }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `body` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return { pattern: state.pattern, error: state.error, loading: state.key !== key };
}
