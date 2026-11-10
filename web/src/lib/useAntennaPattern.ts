import { runAntennaPattern } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toAntennaPatternBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import { useApiResult } from "@/lib/useApiResult";

/** Runs `antenna_pattern` for the scene and antenna parameters; keeps the last good result when a request fails. */
export function useAntennaPattern(scene: SceneUiParams, antenna: AntennaUiParams) {
  const { data, error, loading } = useApiResult(toAntennaPatternBody(scene, antenna), runAntennaPattern);
  return { pattern: data, error, loading };
}
