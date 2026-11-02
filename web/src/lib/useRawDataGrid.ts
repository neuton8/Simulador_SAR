import { useEffect, useState } from "react";
import { runRawDataGrid, type RawDataGridOut } from "@/lib/api/client";
import { toRawDataParams } from "@/lib/scenario/rawDataParams";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import type { FlightUi } from "@/lib/scenario/flight";
import type { LinkBudgetUi } from "@/lib/scenario/linkBudget";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import type { TargetUi } from "@/lib/scenario/targets";

interface GridState {
  key: string | null;
  grid?: RawDataGridOut;
  error?: string;
}

/** Runs `raw_data_grid` (sizes and checks, no samples) for the scenario; keeps the last good result when a request fails. */
export function useRawDataGrid(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  targets: TargetUi[],
  flight: FlightUi,
  link: LinkBudgetUi,
) {
  const body = toRawDataParams(scene, antenna, signal, targets, flight, link);
  const key = JSON.stringify(body);
  const [state, setState] = useState<GridState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    runRawDataGrid(body, controller.signal)
      .then((grid) => setState({ key, grid }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `body` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return { grid: state.grid, error: state.error, loading: state.key !== key };
}
