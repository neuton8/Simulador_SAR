import type { RawDataParams } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toAcquisitionBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import type { FlightUi } from "@/lib/scenario/flight";
import { toHardwareBody, type LinkBudgetUi } from "@/lib/scenario/linkBudget";
import { dbsmToSquareMeters, type TargetUi } from "@/lib/scenario/targets";
import { toSI } from "@/lib/units";

/** Scenario part of the processing request: the raw data model (SI). */
export function toRawDataParams(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  targets: TargetUi[],
  flight: FlightUi,
  link: LinkBudgetUi,
): RawDataParams {
  return {
    ...toAcquisitionBody(scene, antenna, signal),
    radiometry: link.radiometry,
    ...toHardwareBody(link),
    targets: targets.map((target) => ({
      along_track: target.alongTrackM,
      cross_track: target.crossTrackM,
      amplitude: target.amplitude,
      rcs: dbsmToSquareMeters(target.rcsDbsm),
    })),
    ...(flight.auto
      ? {}
      : {
          flight_start: toSI("along_track", flight.startKm),
          flight_stop: toSI("along_track", flight.stopKm),
        }),
  };
}
