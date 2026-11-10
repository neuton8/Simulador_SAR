import type { AntennaPatternParams, Platform, SceneGeometryParams } from "@/lib/api/client";
import { toAntennaBody, type AntennaUiParams } from "@/lib/scenario/antennaParams";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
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

/** The platform group of the raw data request: altitude, pointing, velocity and PRF (SI). */
export function toPlatformBody(scene: SceneUiParams): Platform {
  return {
    altitude: toSI("altitude", scene.altitudeKm),
    look_angle: toSI("angle", scene.lookAngleDeg),
    squint: toSI("angle", scene.squintDeg),
    velocity: scene.velocityMps,
    prf: scene.prfHz,
  };
}

/** Platform, pointing and antenna fields shared by the Scene and antenna pattern stages. */
export function toPlatformAntennaBody(scene: SceneUiParams, antenna: AntennaUiParams) {
  return {
    altitude: toSI("altitude", scene.altitudeKm),
    look_angle: toSI("angle", scene.lookAngleDeg),
    squint: toSI("angle", scene.squintDeg),
    velocity: scene.velocityMps,
    ...toAntennaBody(antenna),
  };
}

/** The acquisition fields: platform, antenna, PRF and the transmitted chirp from Signal. */
export function toAcquisitionBody(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
): Omit<SceneGeometryParams, "broadening_factor"> {
  return {
    ...toPlatformAntennaBody(scene, antenna),
    prf: scene.prfHz,
    pulse_duration: toSI("pulse_duration", signal.pulseDurationUs),
    chirp_rate: toSI("chirp_rate", signal.chirpRateMHzPerUs),
    sampling_rate: toSI("sampling_rate", signal.samplingRateMHz),
  };
}

/** The Scene stage also needs the chirp and the range-compression broadening γ_w from Signal. */
export function toSceneGeometryBody(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  broadeningFactor: number,
): SceneGeometryParams {
  return {
    ...toAcquisitionBody(scene, antenna, signal),
    broadening_factor: broadeningFactor,
  };
}

export function toAntennaPatternBody(scene: SceneUiParams, antenna: AntennaUiParams): AntennaPatternParams {
  return toPlatformAntennaBody(scene, antenna);
}
