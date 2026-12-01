import { runRawDataGrid } from "@/lib/api/client";
import { toRawDataParams } from "@/lib/scenario/rawDataParams";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import type { FlightUi } from "@/lib/scenario/flight";
import type { LinkBudgetUi } from "@/lib/scenario/linkBudget";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import type { TargetUi } from "@/lib/scenario/targets";
import type { TrajectoryUi } from "@/lib/scenario/trajectory";
import { useApiResult } from "@/lib/useApiResult";

/** Runs `raw_data_grid` (sizes and checks, no samples) for the scenario; keeps the last good result when a request fails. */
export function useRawDataGrid(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  targets: TargetUi[],
  flight: FlightUi,
  link: LinkBudgetUi,
  trajectory: TrajectoryUi,
) {
  const { data, error, loading } = useApiResult(
    toRawDataParams(scene, antenna, signal, targets, flight, link, trajectory),
    runRawDataGrid,
  );
  return { grid: data, error, loading };
}
