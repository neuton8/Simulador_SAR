import type { RawDataParams } from "@/lib/api/client";
import { toAntennaBody, type AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toPlatformBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import { toChirpBody, type SignalUiParams } from "@/lib/scenario/signalParams";
import type { FlightUi } from "@/lib/scenario/flight";
import { toHardwareBody, type LinkBudgetUi } from "@/lib/scenario/linkBudget";
import { dbsmToSquareMeters, type TargetUi } from "@/lib/scenario/targets";
import { toTrajectoryBody, type TrajectoryUi } from "@/lib/scenario/trajectory";
import { toSI } from "@/lib/units";

/** Scenario part of the processing request: the raw data model (SI); the `trajectory` key is left out when `trajectory` is undefined. */
export function toRawDataParams(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  targets: TargetUi[],
  flight: FlightUi,
  link: LinkBudgetUi,
  trajectory?: TrajectoryUi,
): RawDataParams {
  return {
    platform: toPlatformBody(scene),
    antenna: toAntennaBody(antenna),
    chirp: toChirpBody(signal),
    hardware: toHardwareBody(link),
    radiometry: link.radiometry,
    targets: targets.map((target) => ({
      along_track: target.alongTrackM,
      cross_track: target.crossTrackM,
      amplitude: target.amplitude,
      rcs: dbsmToSquareMeters(target.rcsDbsm),
      height: target.heightM,
    })),
    flight: flight.auto
      ? null
      : { start: toSI("along_track", flight.startKm), stop: toSI("along_track", flight.stopKm) },
    ...(trajectory === undefined ? {} : { trajectory: toTrajectoryBody(trajectory) }),
  };
}
