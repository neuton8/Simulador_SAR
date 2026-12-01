import type { AntennaPatternParams, Platform, SceneGeometryParams } from "@/lib/api/client";
import { toAntennaBody, type AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toChirpBody, type SignalUiParams } from "@/lib/scenario/signalParams";
import { toTrajectoryBody, type TrajectoryUi } from "@/lib/scenario/trajectory";
import { toSI } from "@/lib/units";

/** Scene workspace parameters in engineering units (km, m/s, Hz, degrees); the antenna comes from Antenna. */
export interface SceneUiParams {
  altitudeKm: number;
  velocityMps: number;
  prfHz: number;
  /** Off-nadir angle of the beam centre in the zero-Doppler plane. */
  lookAngleDeg: number;
  /** Squint angle at the beam centre; positive looks forward. */
  squintDeg: number;
}

/** Initial form state: the airborne X-band column of the handout's Table 2, squint 1°. */
export const DEFAULT_SCENE_PARAMS: SceneUiParams = {
  altitudeKm: 10,
  velocityMps: 250,
  prfHz: 600,
  // R(η_c) = 30 km at H = 10 km.
  lookAngleDeg: 70.5,
  squintDeg: 1,
};

/** The platform group: altitude, pointing, velocity and PRF (SI). */
export function toPlatformBody(scene: SceneUiParams): Platform {
  return {
    altitude: toSI("altitude", scene.altitudeKm),
    look_angle: toSI("angle", scene.lookAngleDeg),
    squint: toSI("angle", scene.squintDeg),
    velocity: scene.velocityMps,
    prf: scene.prfHz,
  };
}

/** The Scene stage: platform, antenna, the chirp from Signal, the range-compression broadening γ_w and the trajectory (the key is left out when `trajectory` is undefined). */
export function toSceneGeometryBody(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  broadeningFactor: number,
  trajectory?: TrajectoryUi,
): SceneGeometryParams {
  return {
    platform: toPlatformBody(scene),
    antenna: toAntennaBody(antenna),
    chirp: toChirpBody(signal),
    broadening_factor: broadeningFactor,
    ...(trajectory === undefined ? {} : { trajectory: toTrajectoryBody(trajectory) }),
  };
}

/** The antenna pattern stage: platform and antenna (the stage does not use the PRF). */
export function toAntennaPatternBody(scene: SceneUiParams, antenna: AntennaUiParams): AntennaPatternParams {
  return { platform: toPlatformBody(scene), antenna: toAntennaBody(antenna) };
}
