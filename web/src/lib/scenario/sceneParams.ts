import type { AntennaPatternParams, BeamPattern, SceneGeometryParams } from "@/lib/api/client";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import { toSI } from "@/lib/units";

/** Scene workspace parameters in engineering units (km, m/s, GHz, m, Hz, degrees). */
export interface SceneUiParams {
  altitudeKm: number;
  velocityMps: number;
  carrierFrequencyGHz: number;
  prfHz: number;
  antennaLengthM: number;
  antennaHeightM: number;
  /** Off-nadir angle of the beam centre in the zero-Doppler plane. */
  lookAngleDeg: number;
  /** Squint angle at the beam centre; positive looks forward. */
  squintDeg: number;
  /** Name of the one-way beam pattern used by the raw data and the 3D views. */
  beamPattern: BeamPattern;
}

/** Beam patterns the API knows; a new pattern is one more entry here and in the API schema. */
export const BEAM_PATTERNS: { value: BeamPattern; label: string }[] = [
  { value: "sinc2", label: "sinc² (uniform aperture)" },
];

/** Initial form state: the airborne X-band column of the handout's Table 2, squint 1°. */
export const DEFAULT_SCENE_PARAMS: SceneUiParams = {
  altitudeKm: 10,
  velocityMps: 250,
  carrierFrequencyGHz: 9.4,
  prfHz: 600,
  antennaLengthM: 1,
  // Gives the 10 km slant swath of Table 2.
  antennaHeightM: 0.24,
  // R(η_c) = 30 km at H = 10 km.
  lookAngleDeg: 70.5,
  squintDeg: 1,
  beamPattern: "sinc2",
};

/** Platform, antenna and pointing fields shared by the Scene and antenna pattern stages. */
export function toPlatformAntennaBody(scene: SceneUiParams) {
  return {
    altitude: toSI("altitude", scene.altitudeKm),
    look_angle: toSI("angle", scene.lookAngleDeg),
    squint: toSI("angle", scene.squintDeg),
    velocity: scene.velocityMps,
    carrier_frequency: toSI("carrier_frequency", scene.carrierFrequencyGHz),
    antenna_length: scene.antennaLengthM,
    antenna_height: scene.antennaHeightM,
  };
}

/** The 11 acquisition fields: platform, antenna, PRF and the transmitted chirp from Signal. */
export function toAcquisitionBody(
  scene: SceneUiParams,
  signal: SignalUiParams,
): Omit<SceneGeometryParams, "broadening_factor" | "beam_pattern"> {
  return {
    ...toPlatformAntennaBody(scene),
    prf: scene.prfHz,
    pulse_duration: toSI("pulse_duration", signal.pulseDurationUs),
    chirp_rate: toSI("chirp_rate", signal.chirpRateMHzPerUs),
    sampling_rate: toSI("sampling_rate", signal.samplingRateMHz),
  };
}

/** The Scene stage also needs the chirp and the range-compression broadening γ_w from Signal. */
export function toSceneGeometryBody(
  scene: SceneUiParams,
  signal: SignalUiParams,
  broadeningFactor: number,
): SceneGeometryParams {
  return {
    ...toAcquisitionBody(scene, signal),
    beam_pattern: "sinc2",
    broadening_factor: broadeningFactor,
  };
}

export function toAntennaPatternBody(scene: SceneUiParams): AntennaPatternParams {
  return { ...toPlatformAntennaBody(scene), beam_pattern: scene.beamPattern };
}
