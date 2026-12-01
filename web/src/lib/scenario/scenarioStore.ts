import { useSyncExternalStore } from "react";
import { DEFAULT_FLIGHT, parseFlight, type FlightUi } from "./flight";
import { DEFAULT_LINK_BUDGET, parseLinkBudget, type LinkBudgetUi } from "./linkBudget";
import { isScenarioLocked } from "@/lib/jobStore";
import { DEFAULT_GRAPH, parseGraph, type ProcessingGraph } from "@/lib/processing/graph";
import {
  DEFAULT_ANTENNA_PARAMS,
  DEFAULT_AZIMUTH_PLANE,
  DEFAULT_ELEVATION_PLANE,
  parsePlane,
  type AntennaUiParams,
} from "./antennaParams";
import { toProcessingRequest } from "@/lib/processing/request";
import { DEFAULT_TRAJECTORY, parseTrajectory, type TrajectoryUi } from "./trajectory";
import { DEFAULT_SCENE_PARAMS, type SceneUiParams } from "./sceneParams";
import {
  CHIP_SIZES,
  DEFAULT_SIGNAL_PARAMS,
  FILTER_DESIGNS,
  UPSAMPLE_FACTORS,
  WINDOW_NAMES,
  type SignalUiParams,
} from "./signalParams";
import { DEFAULT_TARGETS, parseTargets, type TargetUi } from "./targets";

/** Everything the workspaces design; each workspace reads what the previous ones produced. */
export interface Scenario {
  signal: SignalUiParams;
  scene: SceneUiParams;
  /** Antenna and carrier designed in Antenna, used by Scene and Processing. */
  antenna: AntennaUiParams;
  /** Point targets placed in Scene and simulated in Processing. */
  targets: TargetUi[];
  /** Recording interval of the platform (Target placement). */
  flight: FlightUi;
  /** Platform path (Scene); kept while straight so switching back restores it. */
  trajectory: TrajectoryUi;
  /** Transmitter, receiver and radiometry of the Link budget card (Scene). */
  link: LinkBudgetUi;
  /** Processing graph of the canvas. */
  graph: ProcessingGraph;
  /** Signal, scene and antenna from before a dataset was picked as the source; null while the source is simulated. */
  simulatedBackup: SimulatedBackup | null;
}

/** The parts of the scenario a dataset replaces; "Simulated" puts them back. */
export interface SimulatedBackup {
  signal: SignalUiParams;
  scene: SceneUiParams;
  antenna: AntennaUiParams;
  trajectory: TrajectoryUi;
}

/** Bump the version suffix whenever `Scenario` changes shape. */
export const STORAGE_KEY = "sar-sim:scenario:v10";
/** v9 had no trajectory and no target heights, v8 had no simulated backup (it loads with none), v7 had no link budget (it loads with the unitless amplitudes), v6 had no custom weights, v5 kept the antenna in the scene, v4 had no flight, v3 no graph and v2 no targets; the newest one present is read once when v10 is missing. */
export const LEGACY_KEYS = [
  "sar-sim:scenario:v9",
  "sar-sim:scenario:v8",
  "sar-sim:scenario:v7",
  "sar-sim:scenario:v6",
  "sar-sim:scenario:v5",
  "sar-sim:scenario:v4",
  "sar-sim:scenario:v3",
  "sar-sim:scenario:v2",
];
const DEFAULT_SCENARIO: Scenario = {
  signal: DEFAULT_SIGNAL_PARAMS,
  scene: DEFAULT_SCENE_PARAMS,
  antenna: DEFAULT_ANTENNA_PARAMS,
  targets: DEFAULT_TARGETS,
  flight: DEFAULT_FLIGHT,
  trajectory: DEFAULT_TRAJECTORY,
  link: DEFAULT_LINK_BUDGET,
  graph: DEFAULT_GRAPH,
  simulatedBackup: null,
};

let current: Scenario | null = null;
const listeners = new Set<() => void>();

/** Copies each default key; keeps the stored value only when its type matches (finite for numbers). */
function pick<T extends object>(defaults: T, stored: unknown): T {
  const source = (typeof stored === "object" && stored !== null ? stored : {}) as Record<string, unknown>;
  const result: Record<string, unknown> = { ...(defaults as Record<string, unknown>) };
  for (const [key, fallback] of Object.entries(defaults)) {
    const value = source[key];
    if (typeof value !== typeof fallback) continue;
    if (typeof value === "number" && !Number.isFinite(value)) continue;
    result[key] = value;
  }
  return result as T;
}

/** A scenario from stored or imported JSON; each invalid or missing part falls back to its default. */
export function parseScenario(stored: unknown): Scenario {
  const body = (typeof stored === "object" && stored !== null ? stored : {}) as {
    signal?: unknown;
    scene?: unknown;
    antenna?: unknown;
    targets?: unknown;
    flight?: unknown;
    trajectory?: unknown;
    link?: unknown;
    graph?: unknown;
    simulatedBackup?: unknown;
  };
  const signal = pick(DEFAULT_SIGNAL_PARAMS, body.signal);
  if (!WINDOW_NAMES.includes(signal.window)) signal.window = DEFAULT_SIGNAL_PARAMS.window;
  if (!FILTER_DESIGNS.includes(signal.filterDesign)) signal.filterDesign = DEFAULT_SIGNAL_PARAMS.filterDesign;
  if (!CHIP_SIZES.includes(signal.chipSize)) signal.chipSize = DEFAULT_SIGNAL_PARAMS.chipSize;
  if (!UPSAMPLE_FACTORS.includes(signal.upsampleFactor)) {
    signal.upsampleFactor = DEFAULT_SIGNAL_PARAMS.upsampleFactor;
  }
  const scene = pick(DEFAULT_SCENE_PARAMS, body.scene);
  const storedAntenna = typeof body.antenna === "object" && body.antenna !== null ? body.antenna : null;
  // v5 and older kept the carrier and the ideal aperture in the scene
  const antenna = pick(DEFAULT_ANTENNA_PARAMS, storedAntenna ?? body.scene);
  if (antenna.mode !== "ideal" && antenna.mode !== "array") antenna.mode = "ideal";
  const source = (storedAntenna ?? {}) as { azimuth?: unknown; elevation?: unknown };
  antenna.azimuth = parsePlane(source.azimuth, DEFAULT_AZIMUTH_PLANE);
  antenna.elevation = parsePlane(source.elevation, DEFAULT_ELEVATION_PLANE);
  return {
    signal,
    scene,
    antenna,
    targets: parseTargets(body.targets),
    flight: parseFlight(body.flight),
    trajectory: parseTrajectory(body.trajectory),
    link: parseLinkBudget(body.link),
    graph: parseGraph(body.graph),
    simulatedBackup: parseBackup(body.simulatedBackup),
  };
}

/** A stored backup; null unless it holds the signal, scene and antenna (each one is validated like the scenario's own). */
function parseBackup(stored: unknown): SimulatedBackup | null {
  if (typeof stored !== "object" || stored === null) return null;
  const { signal, scene, antenna, trajectory } = stored as {
    signal?: unknown;
    scene?: unknown;
    antenna?: unknown;
    trajectory?: unknown;
  };
  if (!signal || !scene || !antenna) return null;
  const parsed = parseScenario({ signal, scene, antenna });
  return { signal: parsed.signal, scene: parsed.scene, antenna: parsed.antenna, trajectory: parseTrajectory(trajectory) };
}

function load(): Scenario {
  try {
    const raw = [STORAGE_KEY, ...LEGACY_KEYS]
      .map((key) => localStorage.getItem(key))
      .find((value) => value !== null);
    return raw === undefined ? DEFAULT_SCENARIO : parseScenario(JSON.parse(raw));
  } catch {
    return DEFAULT_SCENARIO;
  }
}

function getSnapshot(): Scenario {
  current ??= load();
  return current;
}

function getServerSnapshot(): Scenario {
  return DEFAULT_SCENARIO;
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** True while a background job runs and `next` would change the request it computes (block positions and expanded groups do not). */
function lockedOut(next: Scenario): boolean {
  if (!isScenarioLocked()) return false;
  return JSON.stringify(toProcessingRequest(next)) !== JSON.stringify(toProcessingRequest(getSnapshot()));
}

function commit(next: Scenario): void {
  if (lockedOut(next)) return;
  current = next;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
  } catch {
    // Storage can be blocked or full; the scenario still lives in memory.
  }
  listeners.forEach((listener) => listener());
}

export function setSignalParams(signal: SignalUiParams): void {
  commit({ ...getSnapshot(), signal });
}

export function setSceneParams(scene: SceneUiParams): void {
  commit({ ...getSnapshot(), scene });
}

export function setAntennaParams(antenna: AntennaUiParams): void {
  commit({ ...getSnapshot(), antenna });
}

export function setTargets(targets: TargetUi[]): void {
  commit({ ...getSnapshot(), targets });
}

export function setFlight(flight: FlightUi): void {
  commit({ ...getSnapshot(), flight });
}

export function setTrajectory(trajectory: TrajectoryUi): void {
  commit({ ...getSnapshot(), trajectory });
}

export function setLinkBudget(link: LinkBudgetUi): void {
  commit({ ...getSnapshot(), link });
}

export function setGraph(graph: ProcessingGraph): void {
  commit({ ...getSnapshot(), graph });
}

let revision = 0;

/** Replaces the whole scenario (a preset) and remounts the forms so they show its values. */
export function setScenario(next: Scenario): void {
  if (lockedOut(next)) return;
  revision += 1;
  commit(next);
}

function getRevision(): number {
  return revision;
}

function getServerRevision(): number {
  return 0;
}

/** Counts whole-scenario replacements; forms add it to their key. */
export function useScenarioRevision(): number {
  return useSyncExternalStore(subscribe, getRevision, getServerRevision);
}

/** The browser scenario; the server and the first client render see the defaults. */
export function useScenario(): Scenario {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}

/** False during SSR and hydration, true afterwards. */
export function useHydrated(): boolean {
  return useSyncExternalStore(
    () => () => {},
    () => true,
    () => false,
  );
}
