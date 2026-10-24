import type { RawDataRequest, RawDataView } from "@/lib/api/client";
import { toAcquisitionBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import type { TargetUi } from "@/lib/scenario/targets";

/** Request body of the raw data stage; `view` is the sample window to render (null = all). */
export function toRawDataBody(
  scene: SceneUiParams,
  signal: SignalUiParams,
  targets: TargetUi[],
  view: RawDataView | null,
): RawDataRequest {
  return {
    ...toAcquisitionBody(scene, signal),
    beam_pattern: scene.beamPattern,
    targets: targets.map((target) => ({
      along_track: target.alongTrackM,
      cross_track: target.crossTrackM,
      amplitude: target.amplitude,
    })),
    view,
  };
}
