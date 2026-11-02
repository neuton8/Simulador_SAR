import type { RawDataParams } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toAcquisitionBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import type { FlightUi } from "@/lib/scenario/flight";
import type { TargetUi } from "@/lib/scenario/targets";
import { toSI } from "@/lib/units";

/** Scenario part of the processing request: the raw data model (SI). */
export function toRawDataParams(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  targets: TargetUi[],
  flight: FlightUi,
): RawDataParams {
  return {
    ...toAcquisitionBody(scene, antenna, signal),
    // The API defaults of the link budget; its fields and card come with plan A2.
    radiometry: "normalized",
    transmit_power: 1000,
    system_loss: 3,
    atmospheric_attenuation: 1.3e-5,
    noise_figure: 3,
    antenna_temperature: 290,
    targets: targets.map((target) => ({
      along_track: target.alongTrackM,
      cross_track: target.crossTrackM,
      amplitude: target.amplitude,
      rcs: 10,
    })),
    ...(flight.auto
      ? {}
      : {
          flight_start: toSI("along_track", flight.startKm),
          flight_stop: toSI("along_track", flight.stopKm),
        }),
  };
}
