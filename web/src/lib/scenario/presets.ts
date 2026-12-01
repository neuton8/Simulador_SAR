import { DEFAULT_GRAPH, GROUND_BP_GRAPH, SQUINT_GRAPH, type ProcessingGraph } from "@/lib/processing/graph";
import {
  DEFAULT_ANTENNA_PARAMS,
  DEFAULT_AZIMUTH_PLANE,
  DEFAULT_ELEVATION_PLANE,
  type AntennaUiParams,
} from "./antennaParams";
import { DEFAULT_FLIGHT } from "./flight";
import { DEFAULT_LINK_BUDGET, type LinkBudgetUi } from "./linkBudget";
import type { Scenario } from "./scenarioStore";
import { DEFAULT_SCENE_PARAMS, type SceneUiParams } from "./sceneParams";
import { DEFAULT_SIGNAL_PARAMS, type SignalUiParams } from "./signalParams";
import { DEFAULT_RCS_DBSM, DEFAULT_TARGETS, type TargetUi } from "./targets";
import { DEFAULT_TRAJECTORY, type TrajectoryUi } from "./trajectory";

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
  {
    graph = DEFAULT_GRAPH,
    targets = DEFAULT_TARGETS,
    link = DEFAULT_LINK_BUDGET,
    trajectory = DEFAULT_TRAJECTORY,
  }: { graph?: ProcessingGraph; targets?: TargetUi[]; link?: LinkBudgetUi; trajectory?: TrajectoryUi } = {},
): ScenarioPreset {
  return {
    name,
    description,
    scenario: {
      signal: { ...DEFAULT_SIGNAL_PARAMS, ...chirp },
      scene,
      antenna,
      targets,
      trajectory,
      flight: DEFAULT_FLIGHT,
      link,
      graph,
      simulatedBackup: null,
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
      trajectory: DEFAULT_TRAJECTORY,
      flight: DEFAULT_FLIGHT,
      link: DEFAULT_LINK_BUDGET,
      graph: DEFAULT_GRAPH,
      simulatedBackup: null,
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
      trajectory: DEFAULT_TRAJECTORY,
      flight: DEFAULT_FLIGHT,
      link: DEFAULT_LINK_BUDGET,
      graph: DEFAULT_GRAPH,
      simulatedBackup: null,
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
        { alongTrackM: 0, crossTrackM: 0, heightM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM },
        { alongTrackM: -20, crossTrackM: -30, heightM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM },
        { alongTrackM: 25, crossTrackM: 40, heightM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM },
      ],
    },
  ),
  preset(
    "Circular drone (X-band)",
    "9.6 GHz drone at 200 m circling the scene centre (r_c = 300 m, 15 m/s): one full turn, 50 266 pulses, focused by ground Back-projection; the response is the J0 cone (IRW 6.73 mm, PSLR −7.9 dB).",
    chirp(2, 50, 120, 1),
    geometry(0.2, 15, 9.6, 400, 0.1, 0.1, 45, 0),
    {
      graph: GROUND_BP_GRAPH,
      targets: [{ alongTrackM: 0, crossTrackM: 0, heightM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM }],
      trajectory: { kind: "circular", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 },
    },
  ),
  preset(
    "Helical drone, one turn (X-band)",
    "The circular drone climbing 20 m in one turn (200 m to 220 m), focused the same way.",
    chirp(2, 50, 120, 1),
    geometry(0.2, 15, 9.6, 400, 0.1, 0.1, 45, 0),
    {
      graph: GROUND_BP_GRAPH,
      targets: [{ alongTrackM: 0, crossTrackM: 0, heightM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM }],
      trajectory: { kind: "helical", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 },
    },
  ),
  preset(
    "ERS-1/2 (C-band satellite)",
    "Spaceborne on the flat-Earth model: 790 km, 7030 m/s, 10 m antenna, squint 0, 4.8 kW peak.",
    chirp(37.12, 0.41891, 18.96, 0.3465),
    geometry(790, 7030, 5.3, 1679.9, 10, 1, 20.3, 0),
    {
      // 4.8 kW peak (ESA AMI SAR; radartutorial.eu card index). F, L_s and T_ant are not published: generic.
      // alpha: 2 alpha R = 0.10 dB over 842 km, the clear-air C-band two-way slant loss (0.013 dB/km would give 22 dB).
      link: { ...DEFAULT_LINK_BUDGET, transmitPowerW: 4800, attenuationDbPerKm: 6e-5 },
    },
  ),
  preset(
    "RADARSAT-1 (Cumming & Wong data set)",
    "Squint −1.584°: Doppler centroid −6902 Hz, about 5.5 PRFs. Uses the Squinted RDA. Flat-Earth approximation. 5 kW peak.",
    chirp(41.75, 0.72135, 32.317, 0.1591),
    geometry(798, 7062, 5.3, 1256.98, 15, 1.5, 37.8, -1.584),
    {
      graph: SQUINT_GRAPH,
      // 5 kW peak (CRISP RADARSAT tutorial; JPL Mission and Spacecraft Library). F, L_s, T_ant generic.
      // alpha: 2 alpha R = 0.10 dB over 1010 km.
      link: { ...DEFAULT_LINK_BUDGET, transmitPowerW: 5000, attenuationDbPerKm: 5e-5 },
    },
  ),
  preset(
    "UAVSAR (L-band airborne)",
    "1.2575 GHz, 80 MHz, 1.6 m antenna at 8 km (PRF and f_s assumed), 3.1 kW peak, F = 2.25 dB. Slow: about 60 s and 2 GiB per run.",
    chirp(30, 2.6667, 100, 0.08333),
    geometry(8, 230, 1.2575, 320, 1.6, 0.5, 45, 0),
    {
      // 3.1 kW peak (JPL UAVSAR L-band instrument infographic); F = 2.25 dB, T/R module receiver with front-end losses
      // (Chamberlain and Sadowy, The UAVSAR Transmit/Receive Module, IEEE Aerospace Conf. 2008); alpha 0.006 dB/km, L-band clear air.
      link: { ...DEFAULT_LINK_BUDGET, transmitPowerW: 3100, noiseFigureDb: 2.25, attenuationDbPerKm: 0.006 },
    },
  ),
];
