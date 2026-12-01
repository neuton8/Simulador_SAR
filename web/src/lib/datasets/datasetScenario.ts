import type { DatasetOut } from "@/lib/api/client";
import { DEFAULT_GRAPH, findNode, hasRealSource, realDataGraph, SOURCE_ID } from "@/lib/processing/graph";
import type { Scenario } from "@/lib/scenario/scenarioStore";
import { UNITS } from "@/lib/units";

/** Scenario fields a dataset fixes while it is the source (acquisition values the data were recorded with). */
export const LOCKED_FIELDS = { scene: ["prfHz", "altitudeKm", "lookAngleDeg"], signal: ["samplingRateMHz"] } as const;

/** The graph a dataset gives: a graph that already reads a dataset keeps its blocks and changes the dataset, else the default real graph. */
function datasetGraph(scenario: Scenario, id: string): Scenario["graph"] {
  const source = findNode(scenario.graph, SOURCE_ID);
  if (!hasRealSource(scenario.graph) || source?.kind !== "block") return realDataGraph(id);
  return {
    ...scenario.graph,
    nodes: scenario.graph.nodes.map((node) =>
      node.id === SOURCE_ID && node.kind === "block"
        ? { ...node, instance: { ...node.instance, params: { ...node.instance.params, dataset: id } } }
        : node,
    ),
  };
}

/**
 * Scenario with the dataset's values applied (SI to the UI units); `simulatedBackup` keeps the signal,
 * scene and antenna from before the first dataset, so picking Simulated can put them back.
 *
 * @throws Error when the dataset is invalid (it has no scenario).
 */
export function applyDataset(scenario: Scenario, dataset: DatasetOut): Scenario {
  if (!dataset.valid || dataset.scenario === null || dataset.scenario === undefined) {
    throw new Error(`Dataset ${dataset.id} is not valid: ${dataset.reason ?? "no scenario"}.`);
  }
  const { platform, antenna, chirp } = dataset.scenario;
  return {
    ...scenario,
    signal: {
      ...scenario.signal,
      pulseDurationUs: chirp.pulse_duration / UNITS.pulse_duration.scale,
      chirpRateMHzPerUs: chirp.chirp_rate / UNITS.chirp_rate.scale,
      samplingRateMHz: chirp.sampling_rate / UNITS.sampling_rate.scale,
    },
    scene: {
      altitudeKm: platform.altitude / UNITS.altitude.scale,
      velocityMps: platform.velocity,
      prfHz: platform.prf,
      lookAngleDeg: platform.look_angle / UNITS.angle.scale,
      squintDeg: platform.squint / UNITS.angle.scale,
    },
    antenna: {
      ...scenario.antenna,
      carrierFrequencyGHz: antenna.carrier_frequency / UNITS.carrier_frequency.scale,
      mode: "ideal",
      antennaLengthM: antenna.antenna_length,
      antennaHeightM: antenna.antenna_height,
    },
    trajectory: { ...scenario.trajectory, kind: "straight" },
    graph: datasetGraph(scenario, dataset.id),
    simulatedBackup: scenario.simulatedBackup ?? {
      signal: scenario.signal,
      scene: scenario.scene,
      antenna: scenario.antenna,
      trajectory: scenario.trajectory,
    },
  };
}

/** The scenario before applyDataset (from simulatedBackup), with the default simulated graph. */
export function restoreSimulated(scenario: Scenario): Scenario {
  return { ...scenario, ...scenario.simulatedBackup, graph: DEFAULT_GRAPH, simulatedBackup: null };
}

/** Field is locked because a dataset is the source. */
export function isLocked(scenario: Scenario, group: "scene" | "signal", field: string): boolean {
  return hasRealSource(scenario.graph) && (LOCKED_FIELDS[group] as readonly string[]).includes(field);
}
