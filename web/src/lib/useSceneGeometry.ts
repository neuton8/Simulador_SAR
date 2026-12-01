import { runPointTarget, runSceneGeometry, type SceneGeometryOut } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toSceneGeometryBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import { toPointTargetBody, type SignalUiParams } from "@/lib/scenario/signalParams";
import type { TrajectoryUi } from "@/lib/scenario/trajectory";
import { useApiResult } from "@/lib/useApiResult";

interface SceneGeometryInput {
  signal: SignalUiParams;
  scene: SceneUiParams;
  antenna: AntennaUiParams;
  trajectory: TrajectoryUi;
}

interface SceneGeometryResult {
  geometry: SceneGeometryOut;
  /** Range IRW broadening γ_w measured on the Signal workspace's point target. */
  broadening: number;
  /** The scene parameters that produced `geometry`. */
  scene: SceneUiParams;
}

/** The point-target analysis (for γ_w), then `scene_geometry` with that broadening. */
async function fetchSceneGeometry(
  { signal, scene, antenna, trajectory }: SceneGeometryInput,
  abort: AbortSignal,
): Promise<SceneGeometryResult> {
  const pointTarget = await runPointTarget(toPointTargetBody(signal), abort);
  const broadening = pointTarget.irw_broadening;
  const geometry = await runSceneGeometry(toSceneGeometryBody(scene, antenna, signal, broadening, trajectory), abort);
  return { geometry, broadening, scene };
}

/**
 * Runs `scene_geometry` for the given parameters. The range-compression broadening γ_w comes
 * from the Signal point-target analysis (an API cache hit when the Signal tab ran it). Keeps the
 * last good result when a request fails.
 */
export function useSceneGeometry(
  signal: SignalUiParams,
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  trajectory: TrajectoryUi,
) {
  const { data, error, loading } = useApiResult({ signal, scene, antenna, trajectory }, fetchSceneGeometry);
  return {
    geometry: data?.geometry,
    broadening: data?.broadening,
    applied: data?.scene,
    error,
    loading,
  };
}
