import { useEffect, useState } from "react";
import { runPointTarget, runSceneGeometry, type SceneGeometryOut } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toSceneGeometryBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import { toPointTargetBody, type SignalUiParams } from "@/lib/scenario/signalParams";

interface GeometryState {
  key: string | null;
  geometry?: SceneGeometryOut;
  /** The scene parameters that produced `geometry`. */
  scene?: SceneUiParams;
  /** The antenna parameters that produced `geometry`. */
  antenna?: AntennaUiParams;
  /** Range IRW broadening γ_w measured on the Signal workspace's point target. */
  broadening?: number;
  error?: string;
}

/**
 * Runs `scene_geometry` for the given parameters. The range-compression broadening γ_w comes
 * from the Signal point-target analysis (an API cache hit when the Signal tab ran it). Keeps the
 * last good result when a request fails.
 */
export function useSceneGeometry(signal: SignalUiParams, scene: SceneUiParams, antenna: AntennaUiParams) {
  const key = JSON.stringify([toPointTargetBody(signal), scene, antenna]);
  const [state, setState] = useState<GeometryState>({ key: null });

  useEffect(() => {
    const controller = new AbortController();
    runPointTarget(toPointTargetBody(signal), controller.signal)
      .then(async (pointTarget) => {
        const broadening = pointTarget.irw_broadening;
        const geometry = await runSceneGeometry(
          toSceneGeometryBody(scene, antenna, signal, broadening),
          controller.signal,
        );
        setState({ key, geometry, broadening, scene, antenna });
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        const message = err instanceof Error ? err.message : "Request failed.";
        setState((previous) => ({ ...previous, key, error: message }));
      });
    return () => controller.abort();
    // `key` identifies `signal`, `scene` and `antenna` by value.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return {
    geometry: state.geometry,
    broadening: state.broadening,
    applied: state.scene,
    error: state.error,
    loading: state.key !== key,
  };
}
