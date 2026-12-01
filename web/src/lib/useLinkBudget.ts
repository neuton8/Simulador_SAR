import { runLinkBudget } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toLinkBudgetBody, type LinkBudgetUi } from "@/lib/scenario/linkBudget";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import type { TrajectoryUi } from "@/lib/scenario/trajectory";
import { useApiResult } from "@/lib/useApiResult";

/** Runs `link_budget` for the scene, antenna, chirp and hardware; keeps the last good result when a request fails. */
export function useLinkBudget(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  link: LinkBudgetUi,
  trajectory: TrajectoryUi,
) {
  const { data, error, loading } = useApiResult(toLinkBudgetBody(scene, antenna, signal, link, trajectory), runLinkBudget);
  return { budget: data, error, loading };
}
