import type { RawDataParams } from "@/lib/api/client";
import { toAcquisitionBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import type { TargetUi } from "@/lib/scenario/targets";

/** Scenario part of the processing request: the raw data model (SI). */
export function toRawDataParams(
  scene: SceneUiParams,
  signal: SignalUiParams,
  targets: TargetUi[],
): RawDataParams {
  return {
    ...toAcquisitionBody(scene, signal),
    beam_pattern: scene.beamPattern,
    targets: targets.map((target) => ({
      along_track: target.alongTrackM,
      cross_track: target.crossTrackM,
      amplitude: target.amplitude,
    })),
  };
}
