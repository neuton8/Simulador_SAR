import { DEFAULT_GRAPH, SQUINT_GRAPH, type ProcessingGraph } from "@/lib/processing/graph";
import {
  DEFAULT_ANTENNA_PARAMS,
  DEFAULT_AZIMUTH_PLANE,
  DEFAULT_ELEVATION_PLANE,
  type AntennaUiParams,
} from "./antennaParams";
import { DEFAULT_FLIGHT } from "./flight";
import type { Scenario } from "./scenarioStore";
import { DEFAULT_SCENE_PARAMS, type SceneUiParams } from "./sceneParams";
import { DEFAULT_SIGNAL_PARAMS, type SignalUiParams } from "./signalParams";
import { DEFAULT_TARGETS, type TargetUi } from "./targets";

/** A named whole-scenario configuration. */
export interface ScenarioPreset {
  name: string;
  description: string;
  scenario: Scenario;
}

/** The chirp fields a preset sets; dK/K = 200/(K T²) % keeps QPE = 0.5π, as the default's 0.2. */
type Chirp = Pick<
  SignalUiParams,
  "pulseDurationUs" | "chirpRateMHzPerUs" | "samplingRateMHz" | "chirpRateErrorPercent"
>;

function preset(
  name: string,
  description: string,
  chirp: Chirp,
  { scene, antenna }: { scene: SceneUiParams; antenna: AntennaUiParams },
  { graph = DEFAULT_GRAPH, targets = DEFAULT_TARGETS }: { graph?: ProcessingGraph; targets?: TargetUi[] } = {},
): ScenarioPreset {
  return {
    name,
    description,
    scenario: {
      signal: { ...DEFAULT_SIGNAL_PARAMS, ...chirp },
      scene,
      antenna,
      targets,
      flight: DEFAULT_FLIGHT,
      graph,
    },
  };
}

/** Units: T µs, K MHz/µs, f_s MHz, dK/K %; H km, V m/s, f_0 GHz, PRF Hz, L_a and W_a m, angles deg. */
function geometry(
  altitudeKm: number,
  velocityMps: number,
  carrierFrequencyGHz: number,
  prfHz: number,
  antennaLengthM: number,
  antennaHeightM: number,
  lookAngleDeg: number,
  squintDeg: number,
): { scene: SceneUiParams; antenna: AntennaUiParams } {
  return {
    scene: { altitudeKm, velocityMps, prfHz, lookAngleDeg, squintDeg },
    antenna: { ...DEFAULT_ANTENNA_PARAMS, carrierFrequencyGHz, antennaLengthM, antennaHeightM },
  };
}

function chirp(
  pulseDurationUs: number,
  chirpRateMHzPerUs: number,
  samplingRateMHz: number,
  chirpRateErrorPercent: number,
): Chirp {
  return { pulseDurationUs, chirpRateMHzPerUs, samplingRateMHz, chirpRateErrorPercent };
}

/** Pinned by api/tests/routers/test_presets.py; keep both in sync. */
export const BUILT_IN_PRESETS: readonly ScenarioPreset[] = [
  {
    name: "Airborne X-band (handout Table 2)",
    description: "The defaults: X-band aircraft at R(η_c) = 30 km, squint 1°, B = 100 MHz.",
    scenario: {
      signal: DEFAULT_SIGNAL_PARAMS,
      scene: DEFAULT_SCENE_PARAMS,
      antenna: DEFAULT_ANTENNA_PARAMS,
      targets: DEFAULT_TARGETS,
      flight: DEFAULT_FLIGHT,
      graph: DEFAULT_GRAPH,
    },
  },
  {
    name: "X-band phased array, Taylor −30 dB",
    description:
      "The default scene with a 64 × 15 element array, Taylor −30 dB in both planes: the beam widens 1.27×, so ρ_a ≈ 0.39 m; the PRF is raised to 750 Hz to keep α_os,a ≈ 1.33.",
    scenario: {
      signal: DEFAULT_SIGNAL_PARAMS,
      scene: { ...DEFAULT_SCENE_PARAMS, prfHz: 750 },
      antenna: {
        ...DEFAULT_ANTENNA_PARAMS,
        mode: "array",
        azimuth: { ...DEFAULT_AZIMUTH_PLANE, taper: "taylor" },
        elevation: { ...DEFAULT_ELEVATION_PLANE, taper: "taylor" },
      },
      targets: DEFAULT_TARGETS,
      flight: DEFAULT_FLIGHT,
      graph: DEFAULT_GRAPH,
    },
  },
  preset(
    "C-band airborne, squint 0° (handout Table 5)",
    "Narrow band (B = 6.25 MHz) at R_0 = 20 km; H, L_a and W_a assumed.",
    chirp(25, 0.25, 7.5, 1.28),
    geometry(10, 150, 5.3, 104, 3.32, 0.3, 60, 0),
  ),
  preset(
    "C-band airborne, squint 22.8° (handout Table 5)",
    "High squint: Doppler centroid 2055 Hz, about 20 PRFs. Uses the Squinted RDA.",
    chirp(25, 0.25, 7.5, 1.28),
    geometry(10, 150, 5.3, 104, 3.32, 0.3, 57.2, 22.8),
    { graph: SQUINT_GRAPH },
  ),
  preset(
    "C-band airborne, squint 3.5° (handout Table 6)",
    "B = 50 MHz; the squint is wider than the beam (0.98° to the first null), so the plain RDA misses the target. Uses the Squinted RDA.",
    chirp(2.5, 20, 60, 1.6),
    geometry(10, 150, 5.3, 100, 3.32, 0.3, 59.9, 3.5),
    { graph: SQUINT_GRAPH },
  ),
  preset(
    "C-band airborne, squint 21.9° (handout Table 6)",
    "High squint with B = 50 MHz: Doppler centroid 1978 Hz. Uses the Squinted RDA.",
    chirp(2.5, 20, 60, 1.6),
    geometry(10, 150, 5.3, 100, 3.32, 0.3, 57.4, 21.9),
    { graph: SQUINT_GRAPH },
  ),
  preset(
    "Drone, wide beam (X-band)",
    "500 m altitude, 0.1 m antenna: each target's migration spans about 58 range cells. The plain RDA's parabolic model defocuses here; the Squinted RDA's models are exact.",
    chirp(1, 200, 240, 1),
    geometry(0.5, 20, 9.6, 500, 0.1, 0.1, 45, 0),
    {
      graph: SQUINT_GRAPH,
      targets: [
        { alongTrackM: 0, crossTrackM: 0, amplitude: 1 },
        { alongTrackM: -20, crossTrackM: -30, amplitude: 1 },
        { alongTrackM: 25, crossTrackM: 40, amplitude: 1 },
      ],
    },
  ),
  preset(
    "ERS-1/2 (C-band satellite)",
    "Spaceborne on the flat-Earth model: 790 km, 7030 m/s, 10 m antenna, squint 0.",
    chirp(37.12, 0.41891, 18.96, 0.3465),
    geometry(790, 7030, 5.3, 1679.9, 10, 1, 20.3, 0),
  ),
  preset(
    "RADARSAT-1 (Cumming & Wong data set)",
    "Squint −1.584°: Doppler centroid −6902 Hz, about 5.5 PRFs. Uses the Squinted RDA. Flat-Earth approximation.",
    chirp(41.75, 0.72135, 32.317, 0.1591),
    geometry(798, 7062, 5.3, 1256.98, 15, 1.5, 37.8, -1.584),
    { graph: SQUINT_GRAPH },
  ),
  preset(
    "UAVSAR (L-band airborne)",
    "1.2575 GHz, 80 MHz, 1.6 m antenna at 8 km (PRF and f_s assumed). Slow: about 60 s and 2 GiB per run.",
    chirp(30, 2.6667, 100, 0.08333),
    geometry(8, 230, 1.2575, 320, 1.6, 0.5, 45, 0),
  ),
];
