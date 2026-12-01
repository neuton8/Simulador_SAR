import type { Hardware, LinkBudgetParams, RawDataParams } from "@/lib/api/client";
import { toAntennaBody, type AntennaUiParams } from "@/lib/scenario/antennaParams";
import { toPlatformBody, type SceneUiParams } from "@/lib/scenario/sceneParams";
import { toChirpBody, type SignalUiParams } from "@/lib/scenario/signalParams";
import { DEFAULT_RCS_DBSM, dbsmToSquareMeters, RCS_RANGE_DBSM } from "@/lib/scenario/targets";
import { toTrajectoryBody, type TrajectoryUi } from "@/lib/scenario/trajectory";
import { toSI } from "@/lib/units";

export type Radiometry = NonNullable<RawDataParams["radiometry"]>;
export const RADIOMETRIES: readonly Radiometry[] = ["radar_equation", "normalized"];

/** Transmitter, receiver and propagation of the link budget in UI units (W, dB, dB/km, K, dBsm). */
export interface LinkBudgetUi {
  radiometry: Radiometry;
  /** Peak transmit power. */
  transmitPowerW: number;
  systemLossDb: number;
  /** One-way atmospheric attenuation. */
  attenuationDbPerKm: number;
  noiseFigureDb: number;
  antennaTemperatureK: number;
  /** RCS of the card's reference target at the scene centre. */
  referenceRcsDbsm: number;
}

/** The API defaults (Hardware) in the radar-equation radiometry; σ_ref matches the default target. */
export const DEFAULT_LINK_BUDGET: LinkBudgetUi = {
  radiometry: "radar_equation",
  transmitPowerW: 1000,
  systemLossDb: 3,
  attenuationDbPerKm: 0.013,
  noiseFigureDb: 3,
  antennaTemperatureK: 290,
  referenceRcsDbsm: DEFAULT_RCS_DBSM,
};

/** Accepted UI ranges, those of the API's Hardware in UI units. */
export const LINK_RANGES = {
  transmitPowerW: [1e-3, 1e7],
  systemLossDb: [0, 60],
  attenuationDbPerKm: [0, 10],
  noiseFigureDb: [0, 30],
  antennaTemperatureK: [0, 1e4],
  referenceRcsDbsm: RCS_RANGE_DBSM,
} as const satisfies Record<string, readonly [number, number]>;

type NumericKey = keyof typeof LINK_RANGES;
const NUMERIC_KEYS = Object.keys(LINK_RANGES) as NumericKey[];

/** A stored link budget. A scenario without one (v7 or older, or a saved preset) keeps the unitless amplitudes. */
export function parseLinkBudget(stored: unknown): LinkBudgetUi {
  if (typeof stored !== "object" || stored === null) {
    return { ...DEFAULT_LINK_BUDGET, radiometry: "normalized" };
  }
  const source = stored as Record<string, unknown>;
  const link: LinkBudgetUi = { ...DEFAULT_LINK_BUDGET };
  if (RADIOMETRIES.includes(source.radiometry as Radiometry)) link.radiometry = source.radiometry as Radiometry;
  for (const key of NUMERIC_KEYS) {
    const value = source[key];
    const [low, high] = LINK_RANGES[key];
    if (typeof value === "number" && Number.isFinite(value) && value >= low && value <= high) {
      link[key] = value;
    }
  }
  return link;
}

/** The five hardware fields of the raw data and link budget requests (SI). */
export function toHardwareBody(link: LinkBudgetUi): Hardware {
  return {
    transmit_power: link.transmitPowerW,
    system_loss: link.systemLossDb,
    atmospheric_attenuation: toSI("attenuation", link.attenuationDbPerKm),
    noise_figure: link.noiseFigureDb,
    antenna_temperature: link.antennaTemperatureK,
  };
}

/** The link budget request: platform, antenna, chirp, hardware, the reference RCS and the trajectory (SI; the key is left out when `trajectory` is undefined). */
export function toLinkBudgetBody(
  scene: SceneUiParams,
  antenna: AntennaUiParams,
  signal: SignalUiParams,
  link: LinkBudgetUi,
  trajectory?: TrajectoryUi,
): LinkBudgetParams {
  return {
    platform: toPlatformBody(scene),
    antenna: toAntennaBody(antenna),
    chirp: toChirpBody(signal),
    hardware: toHardwareBody(link),
    rcs: dbsmToSquareMeters(link.referenceRcsDbsm),
    ...(trajectory === undefined ? {} : { trajectory: toTrajectoryBody(trajectory) }),
  };
}
