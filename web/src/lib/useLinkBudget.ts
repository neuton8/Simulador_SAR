import { useEffect, useState } from "react";
import { runLinkBudget, type LinkBudgetOut } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toLinkBudgetBody, type LinkBudgetUi } from "@/lib/scenario/linkBudget";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";

interface BudgetState {
  key: string | null;
  budget?: LinkBudgetOut;
  error?: string;
}

/** Runs `link_budget` for the scene, antenna, chirp and hardware; keeps the last good result when a request fails. */
export function useLinkBudget(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  link: LinkBudgetUi,
) {
  const body = toLinkBudgetBody(scene, antenna, signal, link);
  const key = JSON.stringify(body);
  const [state, setState] = useState<BudgetState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    runLinkBudget(body, controller.signal)
      .then((budget) => setState({ key, budget }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `body` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return { budget: state.budget, error: state.error, loading: state.key !== key };
}
